#!/usr/bin/env python3
"""Measure factory baseline metrics over the last N merged pull requests on main.

Reads local git history and GitHub REST metadata (via `gh api` without `--paginate`
or GraphQL) to report timing, Hari touches, protected-path classes, linked-item
plan weight, an estimate of the required reading of each plan check, Codex P0/P1
findings and dispositions, and repo-wide `escape` label status. Uses only the Python 3.12 standard library and writes nothing to disk,
git, or GitHub.
"""

import argparse
import base64
from datetime import datetime, timezone
import fnmatch
import json
import math
import re
import subprocess
import sys
import urllib.parse


DEFAULT_REPO = "collaborationwithothers/eventhubs-kafka-dotnet"
DEFAULT_LIMIT = 50
MAX_LIMIT = 200
DEFAULT_MAX_PAGES = 20
MAX_PAGES_BOUND = 100
PAGE_SIZE = 100

HARI_LOGIN = "haripraghash"
BOT_LOGIN = "haripraghash-bot"
CODEX_ID = 199175422
CODEX_TYPE = "Bot"
TRUSTED_ASSOCIATIONS = frozenset({"OWNER", "MEMBER", "COLLABORATOR"})
CONFIRMATION_MARKER = "Confirmation: thumbs-up required"
SECURITY_MARKER = "<!-- codex-security-review-finding:v1 -->"
VENDOR_SPLIT_KEYS = ("hari_only", "cross_vendor", "same_vendor_or_untrailed")

REPO_RE = re.compile(r"^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$")
HTTP_404_RE = re.compile(rb"(?m)^gh: [^\r\n]* \(HTTP 404\)\r?$")
HTTP_422_RE = re.compile(rb"(?m)^gh: [^\r\n]* \(HTTP 422\)\r?$")
PR_MERGE_RE = re.compile(r"^Merge pull request #(\d+) from ")
HEAD_ISSUE_RE = re.compile(r"^(?:claude|codex|antigravity)/(?:issue-)?(\d+)(?:[-/]|$)")
TITLE_BODY_ISSUE_RE = re.compile(r"(?i)\b(?:issue\s*#?|closes\s+#|fixes\s+#|resolves\s+#)(\d+)\b")
BARE_HASH_RE = re.compile(r"(?<!\w)#(\d+)\b")
PLAN_REVISION_RE = re.compile(
    r"(?im)^(?:[-*]\s+)?(?:\*\*)?Revision(?:\s+label)?(?:\*\*)?\s*:?(?:\*\*)?\s*`?(?:Revision\s+|R)?([1-9]\d*)`?\b"
)
CO_AUTHORED_BY_RE = re.compile(r"(?im)^co-authored-by:\s*(.+)$")
P0_P1_BADGE_RE = re.compile(r"!\[P[01] Badge\]")
FIX_REPLY_RE = re.compile(r"^Fixed in `([0-9a-f]{7,40})`")
PLAN_FILE_PATH_RE = re.compile(r"items/[0-9]+/[A-Za-z0-9._/-]+\.md")
FULL_SHA_RE = re.compile(r"(?<![0-9A-Fa-f])[0-9A-Fa-f]{40}(?![0-9A-Fa-f])")
PATH_RUN_RE = re.compile(r"[A-Za-z0-9._/-]+")
READING_LABEL = (
    "estimate of required reading, not observed reading: UTF-8 bytes of each checked plan file plus "
    "every repository file it names by full path, at the checked commit; excludes directories, "
    "issue comments and external sources"
)

GOVERNANCE_EXACT_PATHS = frozenset({"AGENTS.md", "CLAUDE.md"})
GOVERNANCE_PREFIXES = (
    "docs/agents/",
    ".github/workflows/",
    ".agents/skills/",
    ".claude/skills/",
)

H2_BUILD_LOCK_BASENAMES = frozenset({
    "Directory.Build.props",
    "Directory.Build.targets",
    "Directory.Packages.props",
    "packages.lock.json",
})
H_RESERVED_CLASSES = frozenset({"H1", "H2", "H3", "H4", "unmatched_protected"})
A_ONLY_CLASSES = frozenset({"A1", "A2", "A3", "A4"})


class UsageError(Exception):
    """Raised when CLI arguments or target revision fail validation (exit 2)."""


class RuntimeFailure(Exception):
    """Raised when git, GitHub REST, or payload validation fails (exit 3)."""


class BaselineArgumentParser(argparse.ArgumentParser):
    """Ensure argparse errors follow the CLI's prefixed error format and exit 2."""

    def error(self, message):
        sys.stderr.write(f"factory-baseline: error: {message}\n")
        sys.exit(2)


def parse_args(argv):
    parser = BaselineArgumentParser(
        prog="factory-baseline",
        description="Measure factory baseline metrics over merged pull requests.",
    )
    parser.add_argument("--limit", type=int, default=DEFAULT_LIMIT, help="Merged PR limit (1..200, default 50)")
    parser.add_argument("--rev", default="HEAD", help="Git revision to inspect (default HEAD)")
    parser.add_argument("--repo", default=DEFAULT_REPO, help="GitHub repository OWNER/NAME")
    parser.add_argument("--format", choices=("json", "markdown"), default="json", help="Output format")
    parser.add_argument("--max-pages", type=int, default=DEFAULT_MAX_PAGES, help="Max REST pages (1..100, default 20)")
    args = parser.parse_args(argv)

    if not 1 <= args.limit <= MAX_LIMIT:
        raise UsageError(f"--limit must be between 1 and {MAX_LIMIT}, got {args.limit}")
    if not 1 <= args.max_pages <= MAX_PAGES_BOUND:
        raise UsageError(f"--max-pages must be between 1 and {MAX_PAGES_BOUND}, got {args.max_pages}")
    if not REPO_RE.fullmatch(args.repo):
        raise UsageError(f"invalid --repo {args.repo!r}: expected OWNER/NAME")
    owner, name = args.repo.split("/", 1)
    if owner in (".", "..") or name in (".", ".."):
        raise UsageError(f"invalid --repo {args.repo!r}: path traversal segments are not allowed")
    if not isinstance(args.rev, str) or not args.rev or args.rev.startswith("-"):
        raise UsageError(f"invalid --rev {args.rev!r}")
    return args


def run_git(git_args, *, check=True):
    try:
        result = subprocess.run(["git", *git_args], capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeFailure(f"git {' '.join(git_args)} failed: {exc}") from exc
    if check and result.returncode != 0:
        err = result.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeFailure(f"git {' '.join(git_args)} exited {result.returncode}: {err}")
    return result


def resolve_revision(rev):
    git_dir = run_git(["rev-parse", "--git-dir"], check=False)
    if git_dir.returncode != 0:
        err = git_dir.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeFailure(f"not a git repository: {err or 'rev-parse failed'}")
    resolved = run_git(["rev-parse", "--verify", "--quiet", f"{rev}^{{commit}}"], check=False)
    if resolved.returncode != 0:
        raise UsageError(f"cannot resolve revision: {rev}")
    sha = resolved.stdout.decode("utf-8", errors="replace").strip()
    if not sha:
        raise UsageError(f"cannot resolve revision: {rev}")
    return sha


def gh_api_json(route, *, allow_404=False, allow_422=False):
    try:
        result = subprocess.run(["gh", "api", route], capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeFailure(f"gh api {route} failed: {exc}") from exc
    if result.returncode != 0:
        if allow_404 and HTTP_404_RE.search(result.stderr):
            return None
        if allow_422 and HTTP_422_RE.search(result.stderr):
            return None
        err = result.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeFailure(f"gh api {route} failed (exit {result.returncode}): {err}")
    try:
        return json.loads(result.stdout.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise RuntimeFailure(f"malformed JSON from gh api {route}: {exc}") from exc


def gh_api_object(route):
    data = gh_api_json(route, allow_404=False)
    if not isinstance(data, dict):
        raise RuntimeFailure(f"expected JSON object from gh api {route}")
    return data


def gh_api_list(route, max_pages):
    items = []
    sep = "&" if "?" in route else "?"
    for page in range(1, max_pages + 1):
        paged_route = f"{route}{sep}per_page={PAGE_SIZE}&page={page}"
        data = gh_api_json(paged_route, allow_404=False)
        if not isinstance(data, list) or not all(isinstance(row, dict) for row in data):
            raise RuntimeFailure(f"expected JSON object list from gh api {paged_route}")
        if len(data) > PAGE_SIZE:
            raise RuntimeFailure(f"page size exceeded {PAGE_SIZE} from gh api {paged_route}")
        items.extend(data)
        if len(data) < PAGE_SIZE:
            return items
    raise RuntimeFailure(f"incomplete_pagination: {route} returned {PAGE_SIZE} items on page {max_pages}")


def parse_utc(iso_str):
    if not isinstance(iso_str, str) or not iso_str:
        raise RuntimeFailure(f"expected ISO-8601 timestamp string, got {iso_str!r}")
    normalized = iso_str[:-1] + "+00:00" if iso_str.endswith("Z") else iso_str
    try:
        dt = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise RuntimeFailure(f"invalid ISO-8601 timestamp {iso_str!r}: {exc}") from exc
    if dt.tzinfo is None:
        raise RuntimeFailure(f"timestamp missing timezone offset: {iso_str!r}")
    return dt.astimezone(timezone.utc)


def hours_between(start_iso, end_iso):
    if start_iso is None or end_iso is None:
        return None
    seconds = (parse_utc(end_iso) - parse_utc(start_iso)).total_seconds()
    if seconds < 0:
        return None
    return round(seconds / 3600.0, 2)


def summary_stats(values):
    nums = sorted(float(v) for v in values if v is not None)
    n = len(nums)
    if n == 0:
        return {"count": 0, "median": None, "p90": None, "mean": None, "min": None, "max": None}
    mid = n // 2
    median = nums[mid] if n % 2 == 1 else (nums[mid - 1] + nums[mid]) / 2.0
    p90 = nums[math.ceil(0.9 * n) - 1]
    mean = sum(nums) / n
    return {
        "count": n,
        "median": round(median, 2),
        "p90": round(p90, 2),
        "mean": round(mean, 2),
        "min": round(nums[0], 2),
        "max": round(nums[-1], 2),
    }


def select_merged_prs(resolved_rev, limit):
    scan_cap = max(limit * 2, 200)
    log = run_git([
        "log",
        "--first-parent",
        "--merges",
        "-n",
        str(scan_cap),
        "--format=%H%x00%P%x00%ct%x00%s",
        resolved_rev,
    ])
    stdout_text = log.stdout.decode("utf-8", errors="replace")
    selected = []
    scanned_merges = 0
    for raw_line in stdout_text.splitlines():
        if not raw_line:
            continue
        parts = raw_line.split("\x00", 3)
        if len(parts) != 4:
            raise RuntimeFailure(f"unexpected git log merge line: {raw_line!r}")
        merge_sha, parents_str, _, subject = parts
        scanned_merges += 1
        match = PR_MERGE_RE.match(subject)
        if not match:
            continue
        parents = parents_str.split()
        if len(parents) < 2:
            raise RuntimeFailure(f"merge commit {merge_sha} has fewer than 2 parents")
        selected.append((int(match.group(1)), merge_sha, parents[0]))
        if len(selected) >= limit:
            break
    capped = len(selected) < limit and scanned_merges >= scan_cap
    return selected, capped


def changed_files_for_merge(parent1, merge_sha):
    diff = run_git(["diff", "--name-only", "--no-renames", "-z", parent1, merge_sha])
    raw = diff.stdout.decode("utf-8")
    return [p for p in raw.split("\x00") if p]


def is_governance_path(path):
    return path in GOVERNANCE_EXACT_PATHS or path.startswith(GOVERNANCE_PREFIXES)


def eval_ruleset_patterns(path):
    """Evaluate the 15 live main-protection Required reviewers patterns in order."""
    parts = path.split("/")
    basename = parts[-1]
    matched = []

    def add(pattern):
        if pattern not in matched:
            matched.append(pattern)

    # 1. /docs/
    if path.startswith("docs/"):
        add("/docs/")
    # 2. !/docs/operations/ negates earlier matches (specifically /docs/).
    if path.startswith("docs/operations/"):
        matched.clear()
    # 3. /.*/ (root dot-directory with /, never root dot-files)
    if len(parts) >= 2 and parts[0].startswith(".") and parts[0] not in (".", ".."):
        add("/.*/")
    # 4. /*.md
    if len(parts) == 1 and path.endswith(".md"):
        add("/*.md")
    # 5. /skills-lock.json
    if path == "skills-lock.json":
        add("/skills-lock.json")
    # 6. /infra/persistent/
    if path.startswith("infra/persistent/"):
        add("/infra/persistent/")
    # 7. /infra/ephemeral/identity*.tf
    if len(parts) == 3 and parts[0] == "infra" and parts[1] == "ephemeral" and fnmatch.fnmatchcase(parts[2], "identity*.tf"):
        add("/infra/ephemeral/identity*.tf")
    # 8. /infra/ephemeral/network*.tf
    if len(parts) == 3 and parts[0] == "infra" and parts[1] == "ephemeral" and fnmatch.fnmatchcase(parts[2], "network*.tf"):
        add("/infra/ephemeral/network*.tf")
    # 9. /scripts/
    if path.startswith("scripts/"):
        add("/scripts/")
    # 10. /results/
    if path.startswith("results/"):
        add("/results/")
    # 11. expected.yaml
    if basename == "expected.yaml":
        add("expected.yaml")
    # 12. Parchwell.Verifier*/
    if any(seg.startswith("Parchwell.Verifier") for seg in parts[:-1]):
        add("Parchwell.Verifier*/")
    # 13. /Directory.*.props
    if len(parts) == 1 and path.startswith("Directory.") and path.endswith(".props"):
        add("/Directory.*.props")
    # 14. *.sln*
    if fnmatch.fnmatchcase(basename, "*.sln*"):
        add("*.sln*")
    # 15. *.csproj
    if basename.endswith(".csproj"):
        add("*.csproj")

    return matched


def classify_protected_path(path):
    """Apply the first-match class table from docs/agents/factory-merge-autonomy.md."""
    parts = path.split("/")
    basename = parts[-1]
    is_root_dot_dir = len(parts) >= 2 and parts[0].startswith(".") and parts[0] not in (".", "..")

    if (
        path.startswith(("results/", "docs/traces/", "docs/research/"))
        or basename == "expected.yaml"
        or path == "README.md"
    ):
        return "H1"
    if (
        path in ("AGENTS.md", "CLAUDE.md", "docs/blueprint.md", "skills-lock.json")
        or path.startswith(("docs/agents/", "docs/engineering/", "docs/adr/", "scripts/"))
        or is_root_dot_dir
        or basename in H2_BUILD_LOCK_BASENAMES
    ):
        return "H2"
    if (
        path.startswith("infra/persistent/")
        or (
            len(parts) == 3
            and parts[0] == "infra"
            and parts[1] == "ephemeral"
            and (fnmatch.fnmatchcase(parts[2], "identity*.tf") or fnmatch.fnmatchcase(parts[2], "network*.tf"))
        )
    ):
        return "H3"
    if len(parts) >= 3 and parts[0] == "src" and parts[1].startswith("Parchwell.Verifier"):
        return "H4"
    if basename.endswith(".csproj") or fnmatch.fnmatchcase(basename, "*.sln*"):
        return "A1"
    if path.startswith("tests/Parchwell.Verifier.Tests/Mutation/"):
        return "A2"
    if len(parts) >= 3 and parts[0] == "tests" and parts[1].startswith("Parchwell.Verifier"):
        return "A3"
    if path.startswith("docs/networking/") or path == "CONTEXT.md":
        return "A4"
    return "unmatched_protected"


def classify_pr_paths(paths, labels):
    matched_patterns = []
    classes = []
    has_protected_path = False
    for path in paths:
        patterns = eval_ruleset_patterns(path)
        if not patterns:
            continue
        has_protected_path = True
        for pat in patterns:
            if pat not in matched_patterns:
                matched_patterns.append(pat)
        cls = classify_protected_path(path)
        if cls not in classes:
            classes.append(cls)

    has_verdict_label = "verdict" in labels
    if has_verdict_label and "H1" not in classes:
        classes.append("H1")

    if has_verdict_label or any(c in H_RESERVED_CLASSES for c in classes):
        bucket = "h_reserved"
    elif has_protected_path and classes and all(c in A_ONLY_CLASSES for c in classes):
        bucket = "a_only"
    else:
        bucket = "unprotected"
    return matched_patterns, classes, bucket


def require_optional_str(obj, field, ctx):
    val = obj.get(field)
    if val is None:
        return ""
    if not isinstance(val, str):
        raise RuntimeFailure(f"{ctx} field {field!r} must be string or null, got {type(val).__name__}")
    return val


def require_int(obj, field, ctx):
    val = obj.get(field)
    if type(val) is not int:
        raise RuntimeFailure(f"{ctx} field {field!r} must be integer, got {type(val).__name__}")
    return val


def user_login(item):
    user = item.get("user")
    if isinstance(user, dict) and isinstance(user.get("login"), str):
        return user["login"]
    return ""


def is_codex_user(item):
    user = item.get("user")
    return (
        isinstance(user, dict)
        and type(user.get("id")) is int
        and user.get("id") == CODEX_ID
        and user.get("type") == CODEX_TYPE
    )


def is_trusted_item(item):
    return is_codex_user(item) or item.get("author_association") in TRUSTED_ASSOCIATIONS


def comment_heading(body):
    for line in body.splitlines():
        stripped = line.strip()
        if stripped:
            return stripped
    return ""


def first_non_self_candidate(pattern, text, pr_number):
    if not text:
        return None
    for match in pattern.finditer(text):
        candidate = int(match.group(1))
        if candidate != pr_number:
            return candidate
    return None


def resolve_linked_issue(repo, pr_number, pr_data, issue_cache):
    head = pr_data.get("head")
    if head is not None and not isinstance(head, dict):
        raise RuntimeFailure(f"PR #{pr_number} head must be object or null")
    head_ref = require_optional_str(head, "ref", f"PR #{pr_number} head") if isinstance(head, dict) else ""
    title = require_optional_str(pr_data, "title", f"PR #{pr_number}")
    body = require_optional_str(pr_data, "body", f"PR #{pr_number}")

    candidate = first_non_self_candidate(HEAD_ISSUE_RE, head_ref, pr_number)
    if candidate is None:
        candidate = first_non_self_candidate(TITLE_BODY_ISSUE_RE, title, pr_number)
    if candidate is None:
        candidate = first_non_self_candidate(BARE_HASH_RE, title, pr_number)
    if candidate is None:
        candidate = first_non_self_candidate(TITLE_BODY_ISSUE_RE, body, pr_number)
    if candidate is None:
        return None, None

    if candidate not in issue_cache:
        issue_obj = gh_api_object(f"repos/{repo}/issues/{candidate}")
        if not isinstance(issue_obj.get("created_at"), str) or not isinstance(issue_obj.get("state"), str):
            raise RuntimeFailure(f"issue {candidate} missing required created_at/state")
        parse_utc(issue_obj["created_at"])
        if issue_obj.get("closed_at") is not None:
            parse_utc(issue_obj["closed_at"])
        issue_cache[candidate] = issue_obj
    issue_obj = issue_cache[candidate]
    if "pull_request" in issue_obj:
        return None, None
    return candidate, issue_obj


def classify_vendor_split(commits):
    remaining_has_codex_or_untrailed = False
    remaining_count = 0
    for commit in commits:
        parents = commit.get("parents")
        if not isinstance(parents, list):
            raise RuntimeFailure("commit object missing parents array")
        if len(parents) > 1:
            continue
        commit_obj = commit.get("commit")
        if not isinstance(commit_obj, dict):
            raise RuntimeFailure("commit object missing commit field")
        message = require_optional_str(commit_obj, "message", "commit")
        trailers = [
            val
            for raw in CO_AUTHORED_BY_RE.findall(message)
            for val in (raw.strip(),)
            if val.startswith(("Claude", "Codex", "Antigravity"))
        ]
        author = commit.get("author")
        author_login = author.get("login", "") if isinstance(author, dict) and isinstance(author.get("login"), str) else ""
        if not trailers and author_login.lower() == HARI_LOGIN:
            continue
        remaining_count += 1
        if not trailers or any(t.startswith("Codex") for t in trailers):
            remaining_has_codex_or_untrailed = True

    if remaining_count == 0:
        return "hari_only"
    if remaining_has_codex_or_untrailed:
        return "same_vendor_or_untrailed"
    return "cross_vendor"


def analyze_codex_findings(pr_review_comments):
    codex_comments = [c for c in pr_review_comments if is_codex_user(c)]
    security_count = sum(
        1 for c in codex_comments if SECURITY_MARKER in require_optional_str(c, "body", "Codex review comment")
    )
    roots = [
        c
        for c in codex_comments
        if c.get("in_reply_to_id") is None and P0_P1_BADGE_RE.search(require_optional_str(c, "body", "Codex review comment"))
    ]

    counts = {
        "p0_p1_total": len(roots),
        "fixed": 0,
        "disputed_hari_replied": 0,
        "disputed_unconfirmed": 0,
        "other_or_no_reply": 0,
        "codex_security_findings_count": security_count,
    }
    for root in roots:
        root_id = require_int(root, "id", "Codex review comment")
        replies = [
            r
            for r in pr_review_comments
            if r.get("in_reply_to_id") == root_id and is_trusted_item(r) and not is_codex_user(r)
        ]
        replies.sort(key=lambda r: (parse_utc(r.get("created_at")), require_int(r, "id", "review reply")))
        first_lines = [
            lines[0] if (lines := require_optional_str(r, "body", "review reply").splitlines()) else ""
            for r in replies
        ]
        if any(FIX_REPLY_RE.match(line) for line in first_lines):
            counts["fixed"] += 1
        else:
            dispute_idx = next((idx for idx, line in enumerate(first_lines) if line.startswith("Not valid:")), None)
            if dispute_idx is not None:
                hari_after = any(
                    user_login(reply).lower() == HARI_LOGIN
                    for reply in replies[dispute_idx + 1 :]
                )
                if hari_after:
                    counts["disputed_hari_replied"] += 1
                else:
                    counts["disputed_unconfirmed"] += 1
            else:
                counts["other_or_no_reply"] += 1
    return counts


def parse_plan_comment(repo, comment, contents_cache):
    comment_id = require_int(comment, "id", "plan comment")
    body = require_optional_str(comment, "body", f"plan comment {comment_id}")
    rev_match = PLAN_REVISION_RE.search(body)
    revision = int(rev_match.group(1)) if rev_match else 1

    link_re = re.compile(
        rf"https://github\.com/{re.escape(repo)}/blob/([0-9a-fA-F]{{7,40}})/(items/[^\s)\]\"'#>?]+)"
    )
    link_match = link_re.search(body)
    if not link_match:
        return {
            "comment_id": comment_id,
            "revision": revision,
            "path": None,
            "commit": None,
            "bytes": None,
        }

    commit = link_match.group(1)
    path = link_match.group(2).rstrip(".,;:")
    cache_key = (commit, path)
    if cache_key not in contents_cache:
        encoded_path = urllib.parse.quote(path, safe="/")
        payload = gh_api_json(f"repos/{repo}/contents/{encoded_path}?ref={commit}", allow_404=True)
        if payload is None:
            contents_cache[cache_key] = None
        elif isinstance(payload, dict) and type(payload.get("size")) is int and payload["size"] >= 0:
            contents_cache[cache_key] = payload["size"]
        else:
            raise RuntimeFailure(f"malformed contents payload for {path} at {commit}")

    return {
        "comment_id": comment_id,
        "revision": revision,
        "path": path,
        "commit": commit,
        "bytes": contents_cache[cache_key],
    }


def locate_checked_plan(body):
    """Return (plan_path, commit) that a plan check comment names, or (None, None).

    The commit follows the path on its line, or sits on the next line next to the word `commit`.
    """
    lines = body.splitlines()
    for index, line in enumerate(lines):
        path_match = PLAN_FILE_PATH_RE.search(line)
        if not path_match:
            continue
        sha_match = FULL_SHA_RE.search(line, path_match.end())
        if not sha_match and index + 1 < len(lines) and "commit" in lines[index + 1].lower():
            sha_match = FULL_SHA_RE.search(lines[index + 1])
        if sha_match:
            return path_match.group(0), sha_match.group(0).lower()
    return None, None


def fetch_tree_blobs(repo, commit):
    """Return (reason, {path: (size, blob_sha)}) for the files of one commit."""
    route = f"repos/{repo}/git/trees/{commit}?recursive=1"
    # GitHub answers 422, not 404, for a commit it does not hold.
    payload = gh_api_json(route, allow_404=True, allow_422=True)
    if payload is None:
        return "commit_not_found", None
    if not isinstance(payload, dict) or not isinstance(payload.get("tree"), list):
        raise RuntimeFailure(f"malformed tree payload at {commit}")
    if not isinstance(payload.get("truncated"), bool):
        raise RuntimeFailure(f"tree truncated flag is not a boolean at {commit}")

    blobs = {}
    for entry in payload["tree"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str):
            raise RuntimeFailure(f"malformed tree entry at {commit}")
        if entry.get("type") != "blob":
            continue
        size = entry.get("size")
        sha = entry.get("sha")
        if type(size) is not int or size < 0:
            raise RuntimeFailure(f"malformed tree entry size for {entry['path']} at {commit}")
        if not isinstance(sha, str) or not FULL_SHA_RE.fullmatch(sha):
            raise RuntimeFailure(f"malformed tree entry sha for {entry['path']} at {commit}")
        blobs[entry["path"]] = (size, sha)

    if payload["truncated"]:
        return "tree_truncated", None
    return None, blobs


def fetch_plan_text(repo, blob_sha):
    """Return (reason, text) for one plan blob."""
    payload = gh_api_json(f"repos/{repo}/git/blobs/{blob_sha}", allow_404=True)
    if payload is None:
        return "plan_blob_not_found", None
    if (
        not isinstance(payload, dict)
        or payload.get("encoding") != "base64"
        or not isinstance(payload.get("content"), str)
    ):
        raise RuntimeFailure(f"malformed blob payload for {blob_sha}")
    try:
        # GitHub wraps the base64 content in newlines, which strict decoding rejects.
        data = base64.b64decode(payload["content"].replace("\n", ""), validate=True)
    except ValueError as exc:
        raise RuntimeFailure(f"malformed base64 content in blob {blob_sha}: {exc}") from exc
    try:
        return None, data.decode("utf-8")
    except UnicodeDecodeError:
        return "plan_file_not_utf8", None


def cited_paths(repo, text, plan_path, blobs):
    """Return the repository files that the plan text names by full path, sorted."""
    url_re = re.compile(
        rf"""https://github\.com/{re.escape(repo)}/(?:blob|tree)/[^/\s]+/([^\s)\]"'<>#?]+)"""
    )
    candidates = [*url_re.findall(text), *PATH_RUN_RE.findall(text)]
    cited = set()
    for candidate in candidates:
        while candidate.startswith(("./", "/")):
            candidate = candidate[2:] if candidate.startswith("./") else candidate[1:]
        candidate = candidate.rstrip(".,;:")
        if candidate != plan_path and candidate in blobs:
            cited.add(candidate)
    return sorted(cited)


def estimate_check_reading(repo, comment, body, reading_cache):
    """Estimate what one plan check had to read: its plan file and the files that plan names."""
    plan_path, commit = locate_checked_plan(body)
    record = {
        "comment_id": require_int(comment, "id", "plan check comment"),
        "created_at": comment.get("created_at"),
        "plan_path": plan_path,
        "plan_commit": commit,
        "status": "unresolved",
        "reason": "no_plan_file_and_commit_in_check_comment",
        "plan_bytes": None,
        "cited_files": None,
        "cited_files_bytes": None,
        "required_reading_bytes": None,
    }
    parse_utc(record["created_at"])
    if plan_path is None:
        return record

    trees, texts = reading_cache["trees"], reading_cache["texts"]
    if commit not in trees:
        trees[commit] = fetch_tree_blobs(repo, commit)
    reason, blobs = trees[commit]
    if reason is None and plan_path not in blobs:
        reason = "plan_file_not_in_tree"
    if reason is None:
        plan_bytes, blob_sha = blobs[plan_path]
        if blob_sha not in texts:
            texts[blob_sha] = fetch_plan_text(repo, blob_sha)
        reason, text = texts[blob_sha]
    if reason is not None:
        record.update(status="unavailable", reason=reason)
        return record

    cited = cited_paths(repo, text, plan_path, blobs)
    cited_bytes = sum(blobs[path][0] for path in cited)
    record.update(
        status="measured",
        reason=None,
        plan_bytes=plan_bytes,
        cited_files=cited,
        cited_files_bytes=cited_bytes,
        required_reading_bytes=plan_bytes + cited_bytes,
    )
    return record


def analyze_issue(repo, issue_number, issue_obj, linked_prs, max_pages, contents_cache, reading_cache):
    comments = gh_api_list(f"repos/{repo}/issues/{issue_number}/comments", max_pages)
    events = gh_api_list(f"repos/{repo}/issues/{issue_number}/events", max_pages)

    trusted_comments = [c for c in comments if is_trusted_item(c)]
    hari_direct = 0
    dec_by_hari = 0
    dec_by_bot = 0
    hari_confirmation_thumbs_up = 0
    plan_files = []
    plan_checks_count = 0
    plan_checks = []

    for comment in trusted_comments:
        login = user_login(comment).lower()
        body = require_optional_str(comment, "body", f"issue #{issue_number} comment")
        heading = comment_heading(body)
        is_decision_or_approval = heading.startswith(("## Decision", "## Approval"))

        if login == HARI_LOGIN:
            hari_direct += 1
            if is_decision_or_approval:
                dec_by_hari += 1
        elif login == BOT_LOGIN and is_decision_or_approval:
            dec_by_bot += 1

        if any(line.strip() == CONFIRMATION_MARKER for line in body.splitlines()):
            cid = require_int(comment, "id", f"issue #{issue_number} comment")
            comment_updated = parse_utc(comment.get("updated_at"))
            reactions = gh_api_list(f"repos/{repo}/issues/comments/{cid}/reactions", max_pages)
            has_valid_plus_one = any(
                r.get("content") == "+1"
                and user_login(r).lower() == HARI_LOGIN
                and parse_utc(r.get("created_at")) >= comment_updated
                for r in reactions
            )
            if has_valid_plus_one:
                hari_confirmation_thumbs_up += 1

        if heading.endswith("contract-grade plan") or "implementation-grade plan" in heading:
            plan_files.append(parse_plan_comment(repo, comment, contents_cache))
        if heading.startswith("## Plan check"):
            plan_checks_count += 1
            plan_checks.append(estimate_check_reading(repo, comment, body, reading_cache))

    hari_ready_labels = sum(
        1
        for ev in events
        if ev.get("event") == "labeled"
        and isinstance(ev.get("label"), dict)
        and ev["label"].get("name") == "ready-for-agent"
        and isinstance(ev.get("actor"), dict)
        and str(ev["actor"].get("login") or "").lower() == HARI_LOGIN
    )

    pr_numbers = sorted(pr["number"] for pr in linked_prs)
    latest_pr_merged_at = max(
        (pr["merged_at"] for pr in linked_prs),
        key=lambda ts: parse_utc(ts),
    )
    issue_created_at = issue_obj["created_at"]
    issue_state = issue_obj["state"]
    issue_closed_at = issue_obj.get("closed_at")

    plan_comments_count = len(plan_files)
    plan_revisions_recorded = sum(p["revision"] for p in plan_files) if plan_comments_count > 0 else 0
    unavailable_bytes_count = sum(1 for p in plan_files if p["bytes"] is None)
    if plan_comments_count > 0 and unavailable_bytes_count == 0:
        plan_file_bytes_total = sum(p["bytes"] for p in plan_files)
    else:
        plan_file_bytes_total = None

    total_hari_touches = (
        hari_direct
        + dec_by_bot
        + hari_ready_labels
        + hari_confirmation_thumbs_up
        + sum(pr["hari_pr_touch_total"] for pr in linked_prs)
    )

    measured_checks = sum(1 for check in plan_checks if check["status"] == "measured")
    if plan_checks and measured_checks == len(plan_checks):
        required_reading_total = sum(check["required_reading_bytes"] for check in plan_checks)
    else:
        required_reading_total = None

    return {
        "number": issue_number,
        "prs": pr_numbers,
        "prs_in_window_count": len(pr_numbers),
        "issue_state": issue_state,
        "issue_created_at": issue_created_at,
        "issue_closed_at": issue_closed_at,
        "latest_pr_merged_at": latest_pr_merged_at,
        "item_window_lead_time_hours": hours_between(issue_created_at, latest_pr_merged_at),
        "item_closed_lead_time_hours": (
            hours_between(issue_created_at, issue_closed_at) if issue_state == "closed" else None
        ),
        "hari_direct_comments": hari_direct,
        "decision_or_approval_comments_by_hari": dec_by_hari,
        "decision_or_approval_comments_by_bot": dec_by_bot,
        "decision_or_approval_comments_total": dec_by_hari + dec_by_bot,
        "hari_ready_for_agent_labels": hari_ready_labels,
        "hari_confirmation_thumbs_up": hari_confirmation_thumbs_up,
        "total_hari_touches_across_issue_and_prs": total_hari_touches,
        "plan_comments_count": plan_comments_count,
        "plan_revisions_recorded": plan_revisions_recorded,
        "plan_checks_count": plan_checks_count,
        "plan_files": plan_files,
        "plan_file_bytes_total": plan_file_bytes_total,
        "plan_file_bytes_unavailable_count": unavailable_bytes_count,
        "plan_check_reading": {
            "plan_checks": plan_checks,
            "plan_check_rounds": plan_checks_count,
            "measured_checks": measured_checks,
            "required_reading_bytes_total": required_reading_total,
        },
    }


def summarize_plan_check_reading(issues):
    items = [item["plan_check_reading"] for item in issues if item["plan_checks_count"] > 0]
    checks = [check for item in items for check in item["plan_checks"]]
    by_status = {status: 0 for status in ("measured", "unresolved", "unavailable")}
    for check in checks:
        by_status[check["status"]] += 1
    return {
        "label": READING_LABEL,
        "items_with_plan_checks": len(items),
        "plan_checks_total": len(checks),
        "plan_checks_measured": by_status["measured"],
        "plan_checks_unresolved": by_status["unresolved"],
        "plan_checks_unavailable": by_status["unavailable"],
        "required_reading_bytes_per_check": summary_stats([check["required_reading_bytes"] for check in checks]),
        "required_reading_bytes_per_item": summary_stats([item["required_reading_bytes_total"] for item in items]),
        "plan_check_rounds_per_item": summary_stats([item["plan_check_rounds"] for item in items]),
    }


def check_escape_label(repo, max_pages):
    labels = gh_api_list(f"repos/{repo}/labels", max_pages)
    has_escape = any(lbl.get("name") == "escape" for lbl in labels)
    if not has_escape:
        return {"post_merge_escape_status": "label_missing", "post_merge_escape_issues": None}
    escape_items = gh_api_list(f"repos/{repo}/issues?labels=escape&state=all", max_pages)
    count = sum(1 for item in escape_items if "pull_request" not in item)
    return {"post_merge_escape_status": "measured", "post_merge_escape_issues": count}


def build_report(args, resolved_rev):
    selected_merges, capped = select_merged_prs(resolved_rev, args.limit)
    issue_cache = {}
    contents_cache = {}
    reading_cache = {"trees": {}, "texts": {}}
    pull_requests = []
    linked_issue_prs = {}

    for pr_number, merge_sha, parent1 in selected_merges:
        pr_data = gh_api_object(f"repos/{args.repo}/pulls/{pr_number}")
        created_at = pr_data.get("created_at")
        merged_at = pr_data.get("merged_at")
        parse_utc(created_at)
        parse_utc(merged_at)

        files = changed_files_for_merge(parent1, merge_sha)
        raw_labels = pr_data.get("labels")
        if raw_labels is None:
            raw_labels = []
        if not isinstance(raw_labels, list):
            raise RuntimeFailure(f"PR #{pr_number} labels is not a list")
        labels = [lbl["name"] for lbl in raw_labels if isinstance(lbl, dict) and isinstance(lbl.get("name"), str)]

        matched_patterns, path_classes, path_bucket = classify_pr_paths(files, labels)
        touched_governance = any(is_governance_path(path) for path in files)
        linked_issue_num, linked_issue_obj = resolve_linked_issue(args.repo, pr_number, pr_data, issue_cache)

        reviews = [r for r in gh_api_list(f"repos/{args.repo}/pulls/{pr_number}/reviews", args.max_pages) if is_trusted_item(r)]
        pr_issue_comments = [c for c in gh_api_list(f"repos/{args.repo}/issues/{pr_number}/comments", args.max_pages) if is_trusted_item(c)]
        pr_review_comments = [c for c in gh_api_list(f"repos/{args.repo}/pulls/{pr_number}/comments", args.max_pages) if is_trusted_item(c)]
        pr_commits = gh_api_list(f"repos/{args.repo}/pulls/{pr_number}/commits", args.max_pages)

        hari_pr_reviews = sum(1 for r in reviews if user_login(r).lower() == HARI_LOGIN)
        hari_pr_approvals = sum(
            1 for r in reviews if user_login(r).lower() == HARI_LOGIN and r.get("state") == "APPROVED"
        )
        hari_pr_comments = sum(
            1 for c in (*pr_issue_comments, *pr_review_comments) if user_login(c).lower() == HARI_LOGIN
        )
        merged_by = pr_data.get("merged_by")
        hari_merged = isinstance(merged_by, dict) and str(merged_by.get("login") or "").lower() == HARI_LOGIN
        hari_pr_touch_total = hari_pr_reviews + hari_pr_comments + (1 if hari_merged else 0)

        vendor_split = classify_vendor_split(pr_commits)
        codex_findings = analyze_codex_findings(pr_review_comments)

        pr_record = {
            "number": pr_number,
            "merge_commit": merge_sha,
            "created_at": created_at,
            "merged_at": merged_at,
            "pr_open_to_merge_hours": hours_between(created_at, merged_at),
            "linked_issue": linked_issue_num,
            "changed_files_count": len(files),
            "touched_governance": touched_governance,
            "matched_ruleset_patterns": matched_patterns,
            "path_classes": path_classes,
            "path_bucket": path_bucket,
            "hari_pr_reviews": hari_pr_reviews,
            "hari_pr_approvals": hari_pr_approvals,
            "hari_pr_comments": hari_pr_comments,
            "hari_merged": hari_merged,
            "hari_pr_touch_total": hari_pr_touch_total,
            "vendor_split": vendor_split,
            "codex_p0_p1_findings": codex_findings,
        }
        pull_requests.append(pr_record)
        if linked_issue_num is not None:
            linked_issue_prs.setdefault(linked_issue_num, []).append(pr_record)

    issues = [
        analyze_issue(
            args.repo,
            issue_num,
            issue_cache[issue_num],
            linked_issue_prs[issue_num],
            args.max_pages,
            contents_cache,
            reading_cache,
        )
        for issue_num in sorted(linked_issue_prs)
    ]

    merged_timestamps = [pr["merged_at"] for pr in pull_requests]
    window = {
        "earliest_merged_at": min(merged_timestamps, key=parse_utc) if merged_timestamps else None,
        "latest_merged_at": max(merged_timestamps, key=parse_utc) if merged_timestamps else None,
        "governance_change_prs": [pr["number"] for pr in pull_requests if pr["touched_governance"]],
    }

    timing_summary = {
        "pr_open_to_merge_hours": summary_stats([pr["pr_open_to_merge_hours"] for pr in pull_requests]),
        "item_window_lead_time_hours": summary_stats([item["item_window_lead_time_hours"] for item in issues]),
        "item_closed_lead_time_hours": summary_stats([item["item_closed_lead_time_hours"] for item in issues]),
        "prs_per_item": summary_stats([item["prs_in_window_count"] for item in issues]),
    }

    unlinked_pr_touches = sum(pr["hari_pr_touch_total"] for pr in pull_requests if pr["linked_issue"] is None)
    hari_touches_summary = {
        "linked_items_count": len(issues),
        "unlinked_pull_requests_count": sum(1 for pr in pull_requests if pr["linked_issue"] is None),
        "total_hari_touches_across_linked_items_and_prs": sum(item["total_hari_touches_across_issue_and_prs"] for item in issues) + unlinked_pr_touches,
        "per_linked_item_touches": summary_stats([item["total_hari_touches_across_issue_and_prs"] for item in issues]),
        "per_pr_touches": summary_stats([pr["hari_pr_touch_total"] for pr in pull_requests]),
        "hari_pr_reviews": sum(pr["hari_pr_reviews"] for pr in pull_requests),
        "hari_pr_approvals": sum(pr["hari_pr_approvals"] for pr in pull_requests),
        "hari_pr_comments": sum(pr["hari_pr_comments"] for pr in pull_requests),
        "hari_merged_prs": sum(1 for pr in pull_requests if pr["hari_merged"]),
        "hari_direct_issue_comments": sum(item["hari_direct_comments"] for item in issues),
        "decision_or_approval_comments_by_hari": sum(item["decision_or_approval_comments_by_hari"] for item in issues),
        "decision_or_approval_comments_by_bot": sum(item["decision_or_approval_comments_by_bot"] for item in issues),
        "hari_ready_for_agent_labels": sum(item["hari_ready_for_agent_labels"] for item in issues),
        "hari_confirmation_thumbs_up": sum(item["hari_confirmation_thumbs_up"] for item in issues),
    }

    by_bucket = {"h_reserved": 0, "a_only": 0, "unprotected": 0}
    by_class = {}
    by_pattern = {}
    for pr in pull_requests:
        by_bucket[pr["path_bucket"]] += 1
        for cls in pr["path_classes"]:
            by_class[cls] = by_class.get(cls, 0) + 1
        for pat in pr["matched_ruleset_patterns"]:
            by_pattern[pat] = by_pattern.get(pat, 0) + 1
    path_classes_summary = {
        "total_pull_requests": len(pull_requests),
        "by_bucket": by_bucket,
        "by_class": dict(sorted(by_class.items())),
        "by_ruleset_pattern": dict(sorted(by_pattern.items())),
    }

    items_with_plan = [item for item in issues if item["plan_comments_count"] > 0]
    plan_weight_summary = {
        "items_with_plan": len(items_with_plan),
        "items_without_plan": len(issues) - len(items_with_plan),
        "items_with_unavailable_plan_bytes": sum(1 for item in items_with_plan if item["plan_file_bytes_total"] is None),
        "plan_revisions_recorded": summary_stats([item["plan_revisions_recorded"] for item in items_with_plan]),
        "plan_checks_count": summary_stats([item["plan_checks_count"] for item in items_with_plan]),
        "plan_file_bytes_total": summary_stats([item["plan_file_bytes_total"] for item in items_with_plan]),
    }

    by_vendor = {
        key: {
            "pull_requests": 0,
            "p0_p1_total": 0,
            "fixed": 0,
            "disputed_hari_replied": 0,
            "disputed_unconfirmed": 0,
            "other_or_no_reply": 0,
            "codex_security_findings_count": 0,
        }
        for key in VENDOR_SPLIT_KEYS
    }
    codex_totals = {
        "pull_requests": len(pull_requests),
        "p0_p1_total": 0,
        "fixed": 0,
        "disputed_hari_replied": 0,
        "disputed_unconfirmed": 0,
        "other_or_no_reply": 0,
        "codex_security_findings_count": 0,
    }
    for pr in pull_requests:
        bucket = by_vendor[pr["vendor_split"]]
        bucket["pull_requests"] += 1
        findings = pr["codex_p0_p1_findings"]
        for field in (
            "p0_p1_total",
            "fixed",
            "disputed_hari_replied",
            "disputed_unconfirmed",
            "other_or_no_reply",
            "codex_security_findings_count",
        ):
            bucket[field] += findings[field]
            codex_totals[field] += findings[field]

    codex_summary = {**codex_totals, "by_vendor_split": by_vendor}
    escapes_summary = check_escape_label(args.repo, args.max_pages)

    return {
        "schema": "factory-baseline-v1",
        "repository": args.repo,
        "revision": resolved_rev,
        "requested_limit": args.limit,
        "measured_pull_requests": len(pull_requests),
        "pull_request_selection_capped": capped,
        "window": window,
        "summary": {
            "timing": timing_summary,
            "hari_touches": hari_touches_summary,
            "path_classes": path_classes_summary,
            "plan_weight": plan_weight_summary,
            "plan_check_reading": summarize_plan_check_reading(issues),
            "codex_p0_p1_findings": codex_summary,
            "post_merge_escapes": escapes_summary,
        },
        "pull_requests": pull_requests,
        "issues": issues,
    }


def fmt_val(val):
    return "null" if val is None else str(val)


def render_markdown(report):
    win = report["window"]
    summary = report["summary"]
    timing = summary["timing"]
    touches = summary["hari_touches"]
    paths = summary["path_classes"]
    plan_w = summary["plan_weight"]
    reading = summary["plan_check_reading"]
    codex = summary["codex_p0_p1_findings"]
    escapes = summary["post_merge_escapes"]

    gov_prs = ", ".join(f"#{n}" for n in win["governance_change_prs"]) or "none"
    lines = [
        "# Factory Baseline",
        "",
        f"- Repository: `{report['repository']}`",
        f"- Revision: `{report['revision']}`",
        f"- Measured pull requests: `{report['measured_pull_requests']}` (requested `{report['requested_limit']}`, capped `{str(report['pull_request_selection_capped']).lower()}`)",
        f"- Window: `{fmt_val(win['earliest_merged_at'])}` to `{fmt_val(win['latest_merged_at'])}`",
        f"- Governance-change PRs: {gov_prs}",
        "",
        "## Timing",
        "",
        "| Metric | count | median | p90 | mean | min | max |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for label, key in (
        ("PR open-to-merge (h)", "pr_open_to_merge_hours"),
        ("Item window lead time (h)", "item_window_lead_time_hours"),
        ("Item closed lead time (h)", "item_closed_lead_time_hours"),
        ("PRs per linked item", "prs_per_item"),
    ):
        st = timing[key]
        lines.append(
            f"| {label} | {st['count']} | {fmt_val(st['median'])} | {fmt_val(st['p90'])} | "
            f"{fmt_val(st['mean'])} | {fmt_val(st['min'])} | {fmt_val(st['max'])} |"
        )

    lines.extend([
        "",
        "## Hari touches",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Linked items | {touches['linked_items_count']} |",
        f"| Unlinked PRs | {touches['unlinked_pull_requests_count']} |",
        f"| Total Hari touches (linked items + PRs) | {touches['total_hari_touches_across_linked_items_and_prs']} |",
        f"| Per linked item (count / median / p90 / mean) | {touches['per_linked_item_touches']['count']} / {fmt_val(touches['per_linked_item_touches']['median'])} / {fmt_val(touches['per_linked_item_touches']['p90'])} / {fmt_val(touches['per_linked_item_touches']['mean'])} |",
        f"| Per PR (count / median / p90 / mean) | {touches['per_pr_touches']['count']} / {fmt_val(touches['per_pr_touches']['median'])} / {fmt_val(touches['per_pr_touches']['p90'])} / {fmt_val(touches['per_pr_touches']['mean'])} |",
        f"| PR reviews (approvals) | {touches['hari_pr_reviews']} ({touches['hari_pr_approvals']}) |",
        f"| PR comments | {touches['hari_pr_comments']} |",
        f"| PRs merged by Hari | {touches['hari_merged_prs']} |",
        f"| Issue direct comments (Hari) | {touches['hari_direct_issue_comments']} |",
        f"| Decision/Approval comments (Hari / bot) | {touches['decision_or_approval_comments_by_hari']} / {touches['decision_or_approval_comments_by_bot']} |",
        f"| ready-for-agent labels (Hari) | {touches['hari_ready_for_agent_labels']} |",
        f"| +1 confirmation reactions (Hari) | {touches['hari_confirmation_thumbs_up']} |",
        "",
        "## Protected-path classes and patterns",
        "",
        "| Bucket | Pull requests |",
        "|---|---:|",
    ])
    for bucket_name in ("h_reserved", "a_only", "unprotected"):
        lines.append(f"| {bucket_name} | {paths['by_bucket'][bucket_name]} |")

    lines.extend(["", "| Class | Pull requests |", "|---|---:|"])
    if paths["by_class"]:
        for cls_name, count in paths["by_class"].items():
            lines.append(f"| {cls_name} | {count} |")
    else:
        lines.append("| none | 0 |")

    lines.extend(["", "| Ruleset pattern | Pull requests |", "|---|---:|"])
    if paths["by_ruleset_pattern"]:
        for pat_name, count in paths["by_ruleset_pattern"].items():
            lines.append(f"| `{pat_name}` | {count} |")
    else:
        lines.append("| none | 0 |")

    lines.extend([
        "",
        "## Plan weight (linked items)",
        "",
        f"- Items with plan: `{plan_w['items_with_plan']}`; without plan: `{plan_w['items_without_plan']}`; with unavailable plan bytes: `{plan_w['items_with_unavailable_plan_bytes']}`",
        "",
        "| Metric | count | median | p90 | mean | min | max |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ])
    for label, key in (
        ("Plan revisions recorded", "plan_revisions_recorded"),
        ("Plan checks count", "plan_checks_count"),
        ("Plan file UTF-8 bytes", "plan_file_bytes_total"),
    ):
        st = plan_w[key]
        lines.append(
            f"| {label} | {st['count']} | {fmt_val(st['median'])} | {fmt_val(st['p90'])} | "
            f"{fmt_val(st['mean'])} | {fmt_val(st['min'])} | {fmt_val(st['max'])} |"
        )

    lines.extend([
        "",
        "## Plan-check required reading (estimate)",
        "",
        f"- {reading['label']}",
        f"- Plan checks: `{reading['plan_checks_total']}` (measured `{reading['plan_checks_measured']}`, unresolved `{reading['plan_checks_unresolved']}`, unavailable `{reading['plan_checks_unavailable']}`) across `{reading['items_with_plan_checks']}` items",
        "",
        "| Metric | count | median | p90 | mean | min | max |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ])
    for label, key in (
        ("Required reading per check (bytes)", "required_reading_bytes_per_check"),
        ("Required reading per item (bytes)", "required_reading_bytes_per_item"),
        ("Plan-check rounds per item", "plan_check_rounds_per_item"),
    ):
        st = reading[key]
        lines.append(
            f"| {label} | {st['count']} | {fmt_val(st['median'])} | {fmt_val(st['p90'])} | "
            f"{fmt_val(st['mean'])} | {fmt_val(st['min'])} | {fmt_val(st['max'])} |"
        )

    lines.extend([
        "",
        "## Codex P0/P1 findings and dispositions",
        "",
        "| Vendor split | PRs | P0/P1 total | fixed | disputed_hari_replied | disputed_unconfirmed | other_or_no_reply | Security findings |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for split_key in VENDOR_SPLIT_KEYS:
        row = codex["by_vendor_split"][split_key]
        lines.append(
            f"| {split_key} | {row['pull_requests']} | {row['p0_p1_total']} | {row['fixed']} | "
            f"{row['disputed_hari_replied']} | {row['disputed_unconfirmed']} | {row['other_or_no_reply']} | {row['codex_security_findings_count']} |"
        )
    lines.append(
        f"| total | {codex['pull_requests']} | {codex['p0_p1_total']} | {codex['fixed']} | "
        f"{codex['disputed_hari_replied']} | {codex['disputed_unconfirmed']} | {codex['other_or_no_reply']} | {codex['codex_security_findings_count']} |"
    )

    lines.extend([
        "",
        "## Repo-wide post_merge_escapes",
        "",
        "| Status | Issue count |",
        "|---|---:|",
        f"| {escapes['post_merge_escape_status']} | {fmt_val(escapes['post_merge_escape_issues'])} |",
        "",
    ])

    output = "\n".join(lines)
    if not output.isascii():
        raise RuntimeFailure("generated markdown contains non-ASCII characters")
    return output


def main(argv=None):
    try:
        args = parse_args(argv)
        resolved_rev = resolve_revision(args.rev)
        report = build_report(args, resolved_rev)
        if args.format == "json":
            sys.stdout.write(json.dumps(report, indent=2, allow_nan=False) + "\n")
        else:
            sys.stdout.write(render_markdown(report))
        return 0
    except UsageError as exc:
        sys.stderr.write(f"factory-baseline: error: {exc}\n")
        return 2
    except RuntimeFailure as exc:
        sys.stderr.write(f"factory-baseline: error: {exc}\n")
        return 3


if __name__ == "__main__":
    sys.exit(main())
