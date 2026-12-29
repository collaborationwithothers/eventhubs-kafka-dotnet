#!/usr/bin/env python3
"""Measure factory baseline metrics over the last N merged pull requests on main.

Reads local git history and GitHub REST metadata (via `gh api` without `--paginate`
or GraphQL) to report timing, Hari touches, protected-path classes, linked-item
plan weight, an estimate of the required reading of each plan check, Codex P0/P1
findings and dispositions, per-layer catch rates, and repo-wide `escape` label
status. `--format rows` instead prints one row per merged pull request and per
closed issue, each with faults found after merge, Hari's actions, loops and a
size group; the constant ROW_DEFINITIONS defines each number. Uses only the
Python 3.12 standard library and writes nothing to disk, git, or GitHub.
"""

import argparse
import base64
from datetime import datetime, timezone
import fnmatch
import json
import math
from pathlib import Path
import re
import runpy
import subprocess
import sys
import urllib.parse


SETTINGS = runpy.run_path(str(Path(__file__).resolve().with_name("repository-settings.py")))["load"]()
DEFAULT_REPO = SETTINGS["repository"]
DEFAULT_LIMIT = 50
MAX_LIMIT = 200
DEFAULT_MAX_PAGES = 20
MAX_PAGES_BOUND = 100
PAGE_SIZE = 100
DEFAULT_DISPOSITION_CUTOFF = "eb0e623cf33d4f8c08300b5214bef29829c83d84"

HARI_LOGIN = SETTINGS["owner_login"]
BOT_LOGIN = SETTINGS["agent_login"]
CODEX_ID = 199175422
CODEX_TYPE = "Bot"
TRUSTED_ASSOCIATIONS = frozenset({"OWNER", "MEMBER", "COLLABORATOR"})
CONFIRMATION_MARKER = "Confirmation: thumbs-up required"
SECURITY_MARKER = "<!-- codex-security-review-finding:v1 -->"
COLD_REVIEW_MARKER = "<!-- cold-review-record:v1 -->"
COLD_REVIEW_SCHEMA = "cold-review-record-v1"
DISPOSITION_MARKER = "<!-- cold-review-disposition:v1 -->"
DISPOSITION_SCHEMA = "cold-review-disposition-v1"
VALID_DISPOSITIONS = ("fixed", "not_valid")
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
COLD_REVIEW_JSON_RE = re.compile(r"```json\r?\n(.*?)\r?\n```", re.DOTALL)
COLD_REVIEW_SHA_RE = re.compile(r"[0-9a-f]{40}")
PLAN_CHECK_CLEAN_RE = re.compile(r"^[\s#*_`-]*Blocking findings:\s*none[\s*_`.]*$", re.IGNORECASE)
PLAN_CHECK_BLOCKING_RE = re.compile(r"^[\s#*_`-]*Blocking findings:\s*$", re.IGNORECASE)
PLAN_FILE_PATH_RE = re.compile(r"items/[0-9]+/[A-Za-z0-9._/-]+\.md")
FULL_SHA_RE = re.compile(r"(?<![0-9A-Fa-f])[0-9A-Fa-f]{40}(?![0-9A-Fa-f])")
PATH_RUN_RE = re.compile(r"[A-Za-z0-9._/-]+")
READING_LABEL = (
    "estimate of required reading, not observed reading: UTF-8 bytes of each checked plan file plus "
    "every repository file it names by full path, at the checked commit; excludes directories, "
    "issue comments and external sources"
)
LAYER_REASONS = {
    "plan_check": (
        "rounds_only_no_p0_p1_schema: plan_check_rounds counts clean vs blocking-findings Plan check "
        "comments on linked issues, but Blocking findings lists mix open questions and defects without "
        "P0/P1 severity, Fixed-in/Not-valid disposition threads, or PR-revision finding IDs"
    ),
    "control_session_check": (
        "no_machine_readable_record: control-session check comments define no P0/P1 finding schema, "
        "Fixed-in/Not-valid disposition markers, or cross-layer finding IDs"
    ),
    "cold_review_pre_feature_only": (
        "pre_feature_only_unmeasured: only pre-feature PRs at or before disposition_cutoff have "
        "cold-review-record-v1 comments; pre-feature counts appear in cold_review_instrumentation"
    ),
    "cold_review_dispositions_measured": (
        "unique_valid_findings_unmeasured: post-feature cold-review dispositions are measured from "
        "cold-review-disposition-v1 comments, author not_valid answers are unconfirmed disputes rather "
        "than confirmed false alarms, and unique_valid_findings stays null without cross-layer finding IDs"
    ),
    "cold_review_unmeasured": (
        "no_instrumented_pull_requests_in_window: no PR in the window has a trusted "
        "cold-review-record-v1 comment"
    ),
    "codex_review": (
        "unique_valid_findings_unmeasured: peer PR layers either leave no machine-readable finding "
        "records (ci, merge_gate) or lack dispositions and cross-layer finding IDs (cold_review, "
        "including staged index reviews)"
    ),
    "ci": (
        "no_machine_readable_record: GitHub check runs report job conclusions and workflow-line exit "
        "codes without P0/P1 finding counts, valid-vs-flaky or Not-valid dispositions, or source finding IDs"
    ),
    "merge_gate": (
        "no_machine_readable_record: G1-G4 gates are report-only on pull_request events, enforce on "
        "ephemeral merge_group commits absent from PR commit lists, and emit no P0/P1 finding or "
        "Not-valid thread records"
    ),
}
COLD_REVIEW_CROSS_LAYER_REASON = "cold_review_record_has_no_disposition_or_cross_layer_id"
CODEX_CROSS_LAYER_REASON = "no_machine_readable_peer_finding_records_with_cross_layer_id"

FIX_TITLE_RE = re.compile(
    r"(?i)\b(?:fix|fixes|fixed|correct|corrects|corrected|repair|repairs|repaired|revert|reverts|reverted|regression)\b"
)
HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+")
BLAME_HEADER_RE = re.compile(r"^([0-9a-f]{40}|[0-9a-f]{64}) \d+ \d+")
ROWS_PLAN_CHECK_RE = re.compile(r"^## Plan check(?![^\W\d_])")
SIZE_MEDIUM_FROM = 100
SIZE_LARGE_FROM = 2000
# The one place where each number of the rows output is defined.
ROW_DEFINITIONS = {
    "row": (
        "One row per merged pull request in the window, one per closed issue that a window pull request "
        "links to, and one per other issue closed at or after the window's earliest merge. The window is "
        "the newest --limit merges on the first-parent history of --rev. A null linked_issue means that no "
        "issue is linked, and a null state_reason that GitHub gave none."
    ),
    "finished_at": (
        "A pull request's merge time. For an item, the newest merge time of its window pull requests, "
        "or its closing time when it has none."
    ),
    "size": (
        "Lines added plus lines removed by the merge (git diff --numstat, renames off); a binary file adds "
        "no lines and is counted in binary_files. For an item, the sums over its window pull requests. "
        f"small: under {SIZE_MEDIUM_FROM}; medium: {SIZE_MEDIUM_FROM} to {SIZE_LARGE_FROM - 1}; "
        f"large: {SIZE_LARGE_FROM} and over."
    ),
    "inferred_later_fixes": (
        "Inferred, not recorded: window pull requests whose title holds one of the words fix, fixes, fixed, "
        "correct, corrects, corrected, repair, repairs, repaired, revert, reverts, reverted or regression "
        "and that rewrite or remove a line that this work's merge last changed (git blame --first-parent "
        "at the fix's first parent). A pull request never counts against itself. For an item, each such "
        "fix is counted once across its window pull requests, and the item's own pull requests are left out."
    ),
    "recorded_escapes": (
        "Issues with the escape label, from a trusted author, whose body names the pull request by this "
        "repository's full pull request link or by #N. For an item, each issue that names any of its window "
        "pull requests is counted once."
    ),
    "hari_actions": (
        "The baseline report's count of Hari's touches: reviews, comments and the merge on a pull request; "
        "for an item, those of its window pull requests plus direct issue comments, decisions or approvals "
        "recorded by the agent, ready-for-agent labels and confirmation thumbs-up."
    ),
    "loops": (
        "Repeated steps: cold-review rounds after the first (highest recorded round minus 1) and re-runs of "
        "pull_request workflow runs on the final head commit only (run_attempt minus 1; a re-run on an "
        "earlier push is not counted). For an item, those two summed over its window pull requests, plus "
        "plan revisions after the first and plan checks with blocking findings."
    ),
    "tokens": "Always \"not measured\": tokens are not yet attributed to a piece of work.",
    "not_read": (
        "In an object that holds a not_read list, a null value was not read and is not zero. Reason codes: "
        "pull_requests_before_window (an earlier pull request of the item may lie outside the window: the "
        "pull request selection was capped, or older merges exist and the issue was not created after the "
        "window's earliest merge); no_pull_request (the item has no window pull request to measure or "
        "charge); escape_label_missing (the repository has no escape label); no_cold_review_record; "
        "no_head_commit (GitHub gives no head commit); no_workflow_runs (the head commit has no "
        "pull_request workflow run); plan_check_unclassified (a plan check states neither a blocking list "
        "nor none, or both); plan_revision_unlabelled (a plan comment has no revision label)."
    ),
    "provisional": (
        "Both fault counts of a row can rise after the row is first printed, because a fix or an escape "
        "issue can arrive later."
    ),
    "validity": "Rows are valid only when --rev is the current head of main.",
}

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
    parser.add_argument("--format", choices=("json", "markdown", "rows"), default="json", help="Output format")
    parser.add_argument("--max-pages", type=int, default=DEFAULT_MAX_PAGES, help="Max REST pages (1..100, default 20)")
    parser.add_argument(
        "--disposition-cutoff",
        default=DEFAULT_DISPOSITION_CUTOFF,
        help=(
            "Git commit separating pre-feature and post-feature PRs by strict ancestry "
            f"(default is this repository's PR #941 merge commit {DEFAULT_DISPOSITION_CUTOFF})"
        ),
    )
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
    if (
        not isinstance(args.disposition_cutoff, str)
        or not args.disposition_cutoff
        or args.disposition_cutoff.startswith("-")
    ):
        raise UsageError(f"invalid --disposition-cutoff {args.disposition_cutoff!r}")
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


def resolve_disposition_cutoff(cutoff):
    git_dir = run_git(["rev-parse", "--git-dir"], check=False)
    if git_dir.returncode != 0:
        err = git_dir.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeFailure(f"not a git repository: {err or 'rev-parse failed'}")
    resolved = run_git(["rev-parse", "--verify", "--quiet", f"{cutoff}^{{commit}}"], check=False)
    sha = resolved.stdout.decode("utf-8", errors="replace").strip()
    if resolved.returncode != 0 or not sha or not COLD_REVIEW_SHA_RE.fullmatch(sha):
        raise RuntimeFailure(f"disposition cutoff commit is missing or unresolvable: {cutoff}")
    return sha


def is_post_feature_merge(resolved_cutoff, merge_sha):
    if merge_sha == resolved_cutoff:
        return False
    check = run_git(["merge-base", "--is-ancestor", resolved_cutoff, merge_sha], check=False)
    if check.returncode == 0:
        return True
    if check.returncode == 1:
        return False
    err = check.stderr.decode("utf-8", errors="replace").strip()
    raise RuntimeFailure(
        f"git merge-base --is-ancestor {resolved_cutoff} {merge_sha} exited {check.returncode}: {err}"
    )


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
    older_pr_merge_seen_after_limit = False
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
        if len(selected) >= limit:
            older_pr_merge_seen_after_limit = True
            continue
        parents = parents_str.split()
        if len(parents) < 2:
            raise RuntimeFailure(f"merge commit {merge_sha} has fewer than 2 parents")
        selected.append((int(match.group(1)), merge_sha, parents[0]))
    capped = len(selected) < limit and scanned_merges >= scan_cap
    has_older_merges_beyond_limit = len(selected) == limit and (
        older_pr_merge_seen_after_limit or scanned_merges >= scan_cap
    )
    return selected, capped, has_older_merges_beyond_limit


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


def optional_int(obj, field, ctx):
    val = obj.get(field)
    if val is None:
        return None
    if type(val) is not int:
        raise RuntimeFailure(f"{ctx} field {field!r} must be integer or null, got {type(val).__name__}")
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


def make_finding_record(
    *,
    pull_request,
    issue,
    comment_id,
    layer,
    severity,
    round_num=None,
    mode=None,
    staged=None,
    revision=None,
    path=None,
    line=None,
    removed_line=None,
    disposition=None,
    valid=None,
    fix_commit=None,
    cross_layer_reason,
):
    return {
        "pull_request": pull_request,
        "issue": issue,
        "comment_id": comment_id,
        "layer": layer,
        "severity": severity,
        "round": round_num,
        "mode": mode,
        "staged": staged,
        "revision": revision,
        "path": path,
        "line": line,
        "removed_line": removed_line,
        "disposition": disposition,
        "valid": valid,
        "fix_commit": fix_commit,
        "also_raised_by_other_layer": None,
        "cross_layer_reason": cross_layer_reason,
    }


def extract_cold_review_records(pr_number, linked_issue, pr_issue_comments):
    """Parse and validate trusted cold-review-record-v1 and disposition comments for one PR."""
    parsed_rounds = []
    seen_rounds = set()
    round_p0_p1_counts = {}
    disposition_comments = []
    for comment in pr_issue_comments:
        if is_codex_user(comment):
            continue
        body = require_optional_str(comment, "body", f"PR #{pr_number} comment")
        if body.startswith(DISPOSITION_MARKER):
            disposition_comments.append((comment, body))
            continue
        if not body.startswith(COLD_REVIEW_MARKER):
            continue
        comment_id = require_int(comment, "id", f"PR #{pr_number} cold-review comment")
        ctx = f"PR #{pr_number} cold-review comment {comment_id}"
        match = COLD_REVIEW_JSON_RE.search(body)
        if not match:
            raise RuntimeFailure(f"{ctx} missing fenced JSON block")
        try:
            record = json.loads(match.group(1))
        except ValueError as exc:
            raise RuntimeFailure(f"{ctx} invalid JSON: {exc}") from exc
        if not isinstance(record, dict):
            raise RuntimeFailure(f"{ctx} JSON payload must be an object")

        if record.get("schema") != COLD_REVIEW_SCHEMA:
            raise RuntimeFailure(f"{ctx} invalid schema {record.get('schema')!r}")
        if type(record.get("pull_request")) is not int or record["pull_request"] != pr_number:
            raise RuntimeFailure(f"{ctx} pull_request mismatch: {record.get('pull_request')!r}")
        round_num = record.get("round")
        if type(round_num) is not int or round_num < 1:
            raise RuntimeFailure(f"{ctx} invalid round {round_num!r}")
        if round_num in seen_rounds:
            raise RuntimeFailure(f"{ctx} duplicate round {round_num}")
        seen_rounds.add(round_num)
        if record.get("mode") not in ("comprehensive", "focused"):
            raise RuntimeFailure(f"{ctx} invalid mode {record.get('mode')!r}")
        reviewed_revision = record.get("reviewed_revision")
        if not isinstance(reviewed_revision, str) or not COLD_REVIEW_SHA_RE.fullmatch(reviewed_revision):
            raise RuntimeFailure(f"{ctx} invalid reviewed_revision {reviewed_revision!r}")
        if type(record.get("staged")) is not bool:
            raise RuntimeFailure(f"{ctx} staged must be bool")
        p0_p1_count = record.get("p0_p1_count")
        if type(p0_p1_count) is not int or p0_p1_count < 0:
            raise RuntimeFailure(f"{ctx} invalid p0_p1_count {p0_p1_count!r}")
        findings_raw = record.get("findings")
        if not isinstance(findings_raw, list):
            raise RuntimeFailure(f"{ctx} findings must be a list")

        actual_p0_p1 = 0
        for idx, item in enumerate(findings_raw):
            f_ctx = f"{ctx} finding[{idx}]"
            if not isinstance(item, dict):
                raise RuntimeFailure(f"{f_ctx} must be an object")
            sev = item.get("severity")
            if sev not in ("P0", "P1", "P2"):
                raise RuntimeFailure(f"{f_ctx} invalid severity {sev!r}")
            path = item.get("path")
            if not isinstance(path, str) or not path:
                raise RuntimeFailure(f"{f_ctx} path must be non-empty string")
            line = item.get("line")
            if type(line) is not int or line < 1:
                raise RuntimeFailure(f"{f_ctx} line must be integer >= 1")
            if type(item.get("removed_line")) is not bool:
                raise RuntimeFailure(f"{f_ctx} removed_line must be bool")
            if sev in ("P0", "P1"):
                actual_p0_p1 += 1
        if actual_p0_p1 != p0_p1_count:
            raise RuntimeFailure(f"{ctx} p0_p1_count {p0_p1_count} != actual {actual_p0_p1}")

        round_p0_p1_counts[round_num] = p0_p1_count
        parsed_rounds.append((round_num, comment_id, record))

    dispositions_by_key = {}
    for comment, body in disposition_comments:
        comment_id = require_int(comment, "id", f"PR #{pr_number} cold-review disposition comment")
        ctx = f"PR #{pr_number} cold-review disposition comment {comment_id}"
        match = COLD_REVIEW_JSON_RE.search(body)
        if not match:
            raise RuntimeFailure(f"{ctx} missing fenced JSON block")
        try:
            record = json.loads(match.group(1))
        except ValueError as exc:
            raise RuntimeFailure(f"{ctx} invalid JSON: {exc}") from exc
        if not isinstance(record, dict):
            raise RuntimeFailure(f"{ctx} JSON payload must be an object")

        if record.get("schema") != DISPOSITION_SCHEMA:
            raise RuntimeFailure(f"{ctx} invalid schema {record.get('schema')!r}")
        if type(record.get("pull_request")) is not int or record["pull_request"] != pr_number:
            raise RuntimeFailure(f"{ctx} pull_request mismatch: {record.get('pull_request')!r}")
        round_num = record.get("round")
        if type(round_num) is not int or round_num not in round_p0_p1_counts:
            raise RuntimeFailure(f"{ctx} unknown or invalid round {round_num!r}")
        finding_index = record.get("finding_index")
        if type(finding_index) is not int or not 1 <= finding_index <= round_p0_p1_counts[round_num]:
            raise RuntimeFailure(
                f"{ctx} invalid finding_index {finding_index!r} for round {round_num}"
            )
        key = (round_num, finding_index)
        if key in dispositions_by_key:
            raise RuntimeFailure(f"{ctx} duplicate disposition for round {round_num} finding {finding_index}")
        disp = record.get("disposition")
        if disp not in VALID_DISPOSITIONS:
            raise RuntimeFailure(f"{ctx} invalid disposition {disp!r}")
        fix_commit = record.get("fix_commit")
        if disp == "fixed":
            if not isinstance(fix_commit, str) or not COLD_REVIEW_SHA_RE.fullmatch(fix_commit):
                raise RuntimeFailure(f"{ctx} invalid fix_commit {fix_commit!r} for fixed disposition")
        elif fix_commit is not None:
            raise RuntimeFailure(f"{ctx} fix_commit must be null for not_valid disposition")
        reason = record.get("reason")
        if reason is not None and not isinstance(reason, str):
            raise RuntimeFailure(f"{ctx} reason must be string or null")
        dispositions_by_key[key] = (disp, fix_commit)

    parsed_rounds.sort(key=lambda entry: (entry[0], entry[1]))
    findings = []
    rounds_with_p0_p1 = 0
    rounds_clean = 0
    p0_p1_recorded = 0
    dispositions_recorded = 0
    p0_p1_fixed = 0
    p0_p1_not_valid = 0
    for round_num, comment_id, record in parsed_rounds:
        if record["p0_p1_count"] > 0:
            rounds_with_p0_p1 += 1
        else:
            rounds_clean += 1
        p0_p1_recorded += record["p0_p1_count"]
        finding_idx = 0
        for item in record["findings"]:
            if item["severity"] not in ("P0", "P1"):
                continue
            finding_idx += 1
            disp_entry = dispositions_by_key.get((round_num, finding_idx))
            if disp_entry is None:
                disposition = None
                valid = None
                fix_commit = None
            else:
                disposition, fix_commit = disp_entry
                dispositions_recorded += 1
                if disposition == "fixed":
                    valid = True
                    p0_p1_fixed += 1
                else:
                    valid = None
                    p0_p1_not_valid += 1
            findings.append(
                make_finding_record(
                    pull_request=pr_number,
                    issue=linked_issue,
                    comment_id=comment_id,
                    layer="cold_review",
                    severity=item["severity"],
                    round_num=round_num,
                    mode=record["mode"],
                    staged=record["staged"],
                    revision=record["reviewed_revision"],
                    path=item["path"],
                    line=item["line"],
                    removed_line=item["removed_line"],
                    disposition=disposition,
                    valid=valid,
                    fix_commit=fix_commit,
                    cross_layer_reason=COLD_REVIEW_CROSS_LAYER_REASON,
                )
            )
    instrumentation = {
        "instrumented": 1 if parsed_rounds else 0,
        "highest_round": max(seen_rounds, default=None),
        "rounds_recorded": len(parsed_rounds),
        "rounds_with_p0_p1": rounds_with_p0_p1,
        "rounds_clean": rounds_clean,
        "p0_p1_findings_recorded": p0_p1_recorded,
        "dispositions_recorded": dispositions_recorded,
        "p0_p1_fixed": p0_p1_fixed,
        "p0_p1_not_valid": p0_p1_not_valid,
        "p0_p1_undisposed": p0_p1_recorded - dispositions_recorded,
    }
    return instrumentation, findings


def analyze_codex_findings(pr_review_comments, *, pr_number=None, linked_issue=None):
    codex_comments = [c for c in pr_review_comments if is_codex_user(c)]
    security_count = sum(
        1 for c in codex_comments if SECURITY_MARKER in require_optional_str(c, "body", "Codex review comment")
    )
    validated_roots = []
    for c in codex_comments:
        if c.get("in_reply_to_id") is not None:
            continue
        body = require_optional_str(c, "body", "Codex review comment")
        if not P0_P1_BADGE_RE.search(body):
            continue
        root_id = require_int(c, "id", "Codex review comment")
        ctx = f"Codex review comment {root_id}"
        created_dt = parse_utc(c.get("created_at"))
        orig_commit = require_optional_str(c, "original_commit_id", ctx)
        commit_id = require_optional_str(c, "commit_id", ctx)
        path_val = require_optional_str(c, "path", ctx)
        orig_line = optional_int(c, "original_line", ctx)
        line_val = optional_int(c, "line", ctx)
        validated_roots.append((created_dt, root_id, body, orig_commit, commit_id, path_val, orig_line, line_val))

    validated_roots.sort(key=lambda item: (item[0], item[1]))
    counts = {
        "p0_p1_total": len(validated_roots),
        "fixed": 0,
        "disputed_hari_replied": 0,
        "disputed_unconfirmed": 0,
        "other_or_no_reply": 0,
        "codex_security_findings_count": security_count,
    }
    findings = []
    for _, root_id, body, orig_commit, commit_id, path_val, orig_line, line_val in validated_roots:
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
            disposition = "fixed"
            valid = True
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
                disposition = "not_valid"
                valid = False
            else:
                counts["other_or_no_reply"] += 1
                disposition = "other_or_no_reply"
                valid = None

        findings.append(
            make_finding_record(
                pull_request=pr_number,
                issue=linked_issue,
                comment_id=root_id,
                layer="codex_review",
                severity="P0" if "![P0 Badge]" in body else "P1",
                revision=orig_commit or commit_id or None,
                path=path_val or None,
                line=orig_line if orig_line is not None else line_val,
                disposition=disposition,
                valid=valid,
                cross_layer_reason=CODEX_CROSS_LAYER_REASON,
            )
        )
    return counts, findings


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


def analyze_issue(
    repo, issue_number, issue_obj, linked_prs, max_pages, contents_cache, reading_cache, comments_read=None
):
    comments = gh_api_list(f"repos/{repo}/issues/{issue_number}/comments", max_pages)
    events = gh_api_list(f"repos/{repo}/issues/{issue_number}/events", max_pages)

    trusted_comments = [c for c in comments if is_trusted_item(c)]
    if comments_read is not None:
        comments_read[issue_number] = trusted_comments
    hari_direct = 0
    dec_by_hari = 0
    dec_by_bot = 0
    hari_confirmation_thumbs_up = 0
    plan_files = []
    plan_checks_count = 0
    plan_checks = []
    rounds_with_blocking_findings = 0
    rounds_clean = 0
    rounds_unclassified = 0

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
            lines = body.splitlines()
            has_clean = any(PLAN_CHECK_CLEAN_RE.match(line) for line in lines)
            has_blocking = any(PLAN_CHECK_BLOCKING_RE.match(line) for line in lines)
            if has_clean and not has_blocking:
                rounds_clean += 1
            elif has_blocking and not has_clean:
                rounds_with_blocking_findings += 1
            else:
                rounds_unclassified += 1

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
        default=None,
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

    issue_record = {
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
    round_counts = {
        "rounds_with_blocking_findings": rounds_with_blocking_findings,
        "rounds_clean": rounds_clean,
        "rounds_unclassified": rounds_unclassified,
    }
    return issue_record, round_counts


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


def check_escape_label(repo, max_pages, items_read=None):
    labels = gh_api_list(f"repos/{repo}/labels", max_pages)
    has_escape = any(lbl.get("name") == "escape" for lbl in labels)
    if not has_escape:
        return {"post_merge_escape_status": "label_missing", "post_merge_escape_issues": None}
    escape_items = gh_api_list(f"repos/{repo}/issues?labels=escape&state=all", max_pages)
    if items_read is not None:
        items_read.extend(escape_items)
    count = sum(1 for item in escape_items if "pull_request" not in item)
    return {"post_merge_escape_status": "measured", "post_merge_escape_issues": count}


def build_per_layer_catch_rate(
    *,
    requested_limit,
    pull_requests_read,
    linked_issues_read,
    capped,
    has_older_merges_beyond_limit,
    disposition_cutoff,
    cold_review_instrumentation,
    plan_check_rounds,
    codex_totals,
    findings,
):
    if capped:
        window_exhausted = True
        window_gap_reason = "selection_scan_capped"
    elif pull_requests_read < requested_limit:
        window_exhausted = True
        window_gap_reason = "history_shorter_than_limit"
    elif has_older_merges_beyond_limit:
        window_exhausted = True
        window_gap_reason = "limit_cap_reached"
    else:
        window_exhausted = False
        window_gap_reason = None

    def unmeasured_row(layer_name):
        return {
            "layer": layer_name,
            "measurement_status": "unmeasured",
            "p0_p1_total": None,
            "valid_findings_raised": None,
            "unique_valid_findings": None,
            "not_valid_answers": None,
            "other_or_no_reply": None,
            "reason": LAYER_REASONS[layer_name],
        }

    if cold_review_instrumentation["instrumented_pull_requests"] == 0:
        cold_review_row = {
            "layer": "cold_review",
            "measurement_status": "unmeasured",
            "p0_p1_total": None,
            "valid_findings_raised": None,
            "unique_valid_findings": None,
            "not_valid_answers": None,
            "other_or_no_reply": None,
            "reason": LAYER_REASONS["cold_review_unmeasured"],
        }
    elif cold_review_instrumentation["post_feature_instrumented_pull_requests"] == 0:
        cold_review_row = {
            "layer": "cold_review",
            "measurement_status": "unmeasured",
            "p0_p1_total": None,
            "valid_findings_raised": None,
            "unique_valid_findings": None,
            "not_valid_answers": None,
            "other_or_no_reply": None,
            "reason": LAYER_REASONS["cold_review_pre_feature_only"],
        }
    else:
        cold_review_row = {
            "layer": "cold_review",
            "measurement_status": "partial",
            "p0_p1_total": cold_review_instrumentation["post_feature_p0_p1_findings"],
            "valid_findings_raised": cold_review_instrumentation["p0_p1_fixed"],
            "unique_valid_findings": None,
            "not_valid_answers": cold_review_instrumentation["p0_p1_not_valid"],
            "other_or_no_reply": cold_review_instrumentation["p0_p1_undisposed"],
            "reason": LAYER_REASONS["cold_review_dispositions_measured"],
        }

    layers = [
        {**unmeasured_row("plan_check"), "measurement_status": "partial"},
        unmeasured_row("control_session_check"),
        cold_review_row,
        {
            "layer": "codex_review",
            "measurement_status": "partial",
            "p0_p1_total": codex_totals["p0_p1_total"],
            "valid_findings_raised": codex_totals["fixed"],
            "unique_valid_findings": None,
            "not_valid_answers": codex_totals["disputed_hari_replied"] + codex_totals["disputed_unconfirmed"],
            "other_or_no_reply": codex_totals["other_or_no_reply"],
            "reason": LAYER_REASONS["codex_review"],
        },
        unmeasured_row("ci"),
        unmeasured_row("merge_gate"),
    ]
    return {
        "requested_limit": requested_limit,
        "pull_requests_read": pull_requests_read,
        "linked_issues_read": linked_issues_read,
        "window_exhausted": window_exhausted,
        "window_gap_reason": window_gap_reason,
        "disposition_cutoff": disposition_cutoff,
        "cold_review_instrumentation": cold_review_instrumentation,
        "plan_check_rounds": plan_check_rounds,
        "layers": layers,
        "findings": findings,
    }


def build_report(args, resolved_rev, resolved_cutoff, collected=None):
    """Build the baseline report. `collected`, when given, keeps what was read so build_rows can use it."""
    selected_merges, capped, has_older_merges_beyond_limit = select_merged_prs(resolved_rev, args.limit)
    issue_cache = {}
    contents_cache = {}
    reading_cache = {"trees": {}, "texts": {}}
    pull_requests = []
    linked_issue_prs = {}
    per_layer_findings = []
    pr_inputs = {}
    issue_comments = {}
    escape_items = []
    cold_inst = {
        "instrumented_pull_requests": 0,
        "pre_feature_uninstrumented": 0,
        "post_feature_instrumented_pull_requests": 0,
        "uninstrumented_pull_requests": 0,
        "rounds_recorded": 0,
        "rounds_with_p0_p1": 0,
        "rounds_clean": 0,
        "p0_p1_findings_recorded": 0,
        "pre_feature_p0_p1_findings": 0,
        "post_feature_p0_p1_findings": 0,
        "dispositions_recorded": 0,
        "p0_p1_fixed": 0,
        "p0_p1_not_valid": 0,
        "p0_p1_undisposed": 0,
    }

    for pr_number, merge_sha, parent1 in selected_merges:
        post_feature = is_post_feature_merge(resolved_cutoff, merge_sha)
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
        pr_cold_inst, pr_cold_findings = extract_cold_review_records(pr_number, linked_issue_num, pr_issue_comments)
        codex_findings, pr_codex_findings = analyze_codex_findings(
            pr_review_comments,
            pr_number=pr_number,
            linked_issue=linked_issue_num,
        )
        cold_inst["instrumented_pull_requests"] += pr_cold_inst["instrumented"]
        cold_inst["rounds_recorded"] += pr_cold_inst["rounds_recorded"]
        cold_inst["rounds_with_p0_p1"] += pr_cold_inst["rounds_with_p0_p1"]
        cold_inst["rounds_clean"] += pr_cold_inst["rounds_clean"]
        cold_inst["p0_p1_findings_recorded"] += pr_cold_inst["p0_p1_findings_recorded"]
        if post_feature:
            cold_inst["post_feature_instrumented_pull_requests"] += pr_cold_inst["instrumented"]
            cold_inst["post_feature_p0_p1_findings"] += pr_cold_inst["p0_p1_findings_recorded"]
            cold_inst["dispositions_recorded"] += pr_cold_inst["dispositions_recorded"]
            cold_inst["p0_p1_fixed"] += pr_cold_inst["p0_p1_fixed"]
            cold_inst["p0_p1_not_valid"] += pr_cold_inst["p0_p1_not_valid"]
            cold_inst["p0_p1_undisposed"] += pr_cold_inst["p0_p1_undisposed"]
        else:
            cold_inst["pre_feature_uninstrumented"] += pr_cold_inst["instrumented"]
            cold_inst["pre_feature_p0_p1_findings"] += pr_cold_inst["p0_p1_findings_recorded"]
        per_layer_findings.extend(pr_cold_findings)
        per_layer_findings.extend(pr_codex_findings)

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
        pr_inputs[pr_number] = {
            "pr_data": pr_data,
            "parent1": parent1,
            "highest_cold_review_round": pr_cold_inst["highest_round"],
        }
        if linked_issue_num is not None:
            linked_issue_prs.setdefault(linked_issue_num, []).append(pr_record)

    cold_inst["uninstrumented_pull_requests"] = len(pull_requests) - cold_inst["instrumented_pull_requests"]

    issue_results = [
        analyze_issue(
            args.repo,
            issue_num,
            issue_cache[issue_num],
            linked_issue_prs[issue_num],
            args.max_pages,
            contents_cache,
            reading_cache,
            issue_comments,
        )
        for issue_num in sorted(linked_issue_prs)
    ]
    issues = [item for item, _ in issue_results]
    plan_check_rounds = {
        "linked_issues_with_plan_checks": sum(1 for item in issues if item["plan_checks_count"] > 0),
        "rounds_total": sum(item["plan_checks_count"] for item in issues),
        "rounds_with_blocking_findings": sum(rc["rounds_with_blocking_findings"] for _, rc in issue_results),
        "rounds_clean": sum(rc["rounds_clean"] for _, rc in issue_results),
        "rounds_unclassified": sum(rc["rounds_unclassified"] for _, rc in issue_results),
    }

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
    per_layer_summary = build_per_layer_catch_rate(
        requested_limit=args.limit,
        pull_requests_read=len(pull_requests),
        linked_issues_read=len(issues),
        capped=capped,
        has_older_merges_beyond_limit=has_older_merges_beyond_limit,
        disposition_cutoff=resolved_cutoff,
        cold_review_instrumentation=cold_inst,
        plan_check_rounds=plan_check_rounds,
        codex_totals=codex_totals,
        findings=per_layer_findings,
    )
    escapes_summary = check_escape_label(args.repo, args.max_pages, escape_items)
    if collected is not None:
        collected.update(
            has_older_merges_beyond_limit=has_older_merges_beyond_limit,
            pr_inputs=pr_inputs,
            issue_objects=issue_cache,
            linked_issue_prs=linked_issue_prs,
            issue_records={item["number"]: item for item in issues},
            issue_comments=issue_comments,
            contents_cache=contents_cache,
            reading_cache=reading_cache,
            escape_items=None if escapes_summary["post_merge_escape_status"] == "label_missing" else escape_items,
        )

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
            "per_layer_catch_rate": per_layer_summary,
            "post_merge_escapes": escapes_summary,
        },
        "pull_requests": pull_requests,
        "issues": issues,
    }


def with_not_read(obj, reasons):
    if reasons:
        obj["not_read"] = sorted(set(reasons))
    return obj


def numstat_for_merge(parent1, merge_sha):
    """Return [(added, removed, path)] for one merge; added and removed are None for a binary file."""
    diff = run_git(["diff", "--numstat", "--no-renames", "-z", parent1, merge_sha])
    entries = []
    for record in diff.stdout.decode("utf-8", errors="surrogateescape").split("\x00"):
        if not record:
            continue
        parts = record.split("\t", 2)
        if len(parts) != 3 or not all(part == "-" or part.isdigit() for part in parts[:2]):
            raise RuntimeFailure(f"unexpected git numstat record for {merge_sha}: {record!r}")
        added, removed = (None if part == "-" else int(part) for part in parts[:2])
        entries.append((added, removed, parts[2]))
    return entries


def blamed_commits_for_fix(cdup, parent1, merge_sha, numstat):
    """Return (has_old_lines, commits that last changed a line the fix removes or rewrites)."""
    has_old_lines = False
    commits = set()
    for _, removed, path in numstat:
        if not removed:
            continue
        patch = run_git([
            "-C", cdup, "diff", "-U0", "--no-renames", "--no-color", "--no-ext-diff", "--no-textconv",
            parent1, merge_sha, "--", f":(top,literal){path}",
        ])
        ranges = []
        # Only hunk headers start with "@@"; every content line starts with "-", "+" or "\".
        for line in patch.stdout.decode("utf-8", errors="replace").split("\n"):
            hunk = HUNK_RE.match(line)
            if hunk:
                count = 1 if hunk.group(2) is None else int(hunk.group(2))
                if count:
                    ranges += ["-L", f"{hunk.group(1)},+{count}"]
        if not ranges:
            continue
        has_old_lines = True
        blame = run_git(["-C", cdup, "blame", "--first-parent", "--porcelain", *ranges, parent1, "--", path])
        for line in blame.stdout.decode("utf-8", errors="replace").split("\n"):
            header = BLAME_HEADER_RE.match(line)
            if header:
                commits.add(header.group(1))
    return has_old_lines, commits


def fetch_workflow_runs(repo, head_sha, max_pages):
    route = f"repos/{repo}/actions/runs?head_sha={head_sha}"
    runs = []
    for page in range(1, max_pages + 1):
        paged_route = f"{route}&per_page={PAGE_SIZE}&page={page}"
        data = gh_api_object(paged_route)
        rows = data.get("workflow_runs")
        if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
            raise RuntimeFailure(f"expected a workflow_runs object list from gh api {paged_route}")
        if len(rows) > PAGE_SIZE:
            raise RuntimeFailure(f"page size exceeded {PAGE_SIZE} from gh api {paged_route}")
        for row in rows:
            if type(row.get("run_attempt")) is not int or row["run_attempt"] < 1:
                raise RuntimeFailure(f"invalid run_attempt {row.get('run_attempt')!r} from gh api {paged_route}")
        runs.extend(rows)
        if len(rows) < PAGE_SIZE:
            return runs
    raise RuntimeFailure(f"incomplete_pagination: {route} returned {PAGE_SIZE} items on page {max_pages}")


def pull_request_loops(repo, number, inputs, max_pages):
    source = [f"repos/{repo}/issues/{number}/comments"]
    reasons = []
    highest = inputs["highest_cold_review_round"]
    cold_rounds = None
    if highest is None:
        reasons.append("no_cold_review_record")
    else:
        cold_rounds = highest - 1

    head = inputs["pr_data"].get("head")
    head_sha = require_optional_str(head, "sha", f"PR #{number} head") if isinstance(head, dict) else ""
    reruns = None
    if not head_sha:
        reasons.append("no_head_commit")
    else:
        source.append(f"repos/{repo}/actions/runs?head_sha={head_sha}")
        attempts = [
            run["run_attempt"]
            for run in fetch_workflow_runs(repo, head_sha, max_pages)
            if run.get("event") == "pull_request"
        ]
        if attempts:
            reruns = sum(attempt - 1 for attempt in attempts)
        else:
            reasons.append("no_workflow_runs")

    parts = {"cold_review_rounds_after_first": cold_rounds, "check_reruns": reruns}
    count = None if reasons else cold_rounds + reruns
    return with_not_read({"count": count, "parts": parts, "source": source}, reasons)


def item_loops(repo, number, comments, pr_loops, incomplete_reasons):
    revisions = 0
    blocking = 0
    reasons = list(incomplete_reasons)
    for comment in comments:
        body = require_optional_str(comment, "body", f"issue #{number} comment")
        heading = comment_heading(body)
        if heading.endswith("contract-grade plan") or "implementation-grade plan" in heading:
            match = PLAN_REVISION_RE.search(body)
            if match is None:
                reasons.append("plan_revision_unlabelled")
                revisions = None
            elif revisions is not None:
                revisions += int(match.group(1)) - 1
        if ROWS_PLAN_CHECK_RE.match(heading):
            lines = body.splitlines()
            has_clean = any(PLAN_CHECK_CLEAN_RE.match(line) for line in lines)
            has_blocking = any(PLAN_CHECK_BLOCKING_RE.match(line) for line in lines)
            if has_clean == has_blocking:
                reasons.append("plan_check_unclassified")
                blocking = None
            elif blocking is not None:
                blocking += int(has_blocking)

    parts = {"plan_revisions_after_first": revisions, "blocking_plan_checks": blocking}
    for key in ("cold_review_rounds_after_first", "check_reruns"):
        values = [loops["parts"][key] for loops in pr_loops]
        parts[key] = None if None in values else sum(values)
    for loops in pr_loops:
        reasons.extend(loops.get("not_read", []))
    source = [f"repos/{repo}/issues/{number}/comments"]
    for loops in pr_loops:
        source.extend(loops["source"])
    unread = incomplete_reasons or None in parts.values()
    count = None if unread else sum(parts.values())
    return with_not_read({"count": count, "parts": parts, "source": source}, reasons)


def pull_request_routes(repo, number):
    return [
        f"repos/{repo}/pulls/{number}",
        f"repos/{repo}/pulls/{number}/reviews",
        f"repos/{repo}/issues/{number}/comments",
        f"repos/{repo}/pulls/{number}/comments",
    ]


def size_object(changed, binary, source, reasons):
    group = None
    if changed is not None:
        group = "small" if changed < SIZE_MEDIUM_FROM else "medium" if changed < SIZE_LARGE_FROM else "large"
    obj = {"changed_lines": changed, "group": group, "binary_files": binary, "source": source}
    return with_not_read(obj, reasons)


def fault_objects(repo, fixing, escapes, escape_label_missing, reasons):
    fix_obj = {
        "count": None if reasons else len(fixing),
        "fixing_pull_requests": sorted(fixing),
        "status": "inferred",
        "source": [f"repos/{repo}/pulls/{number}" for number in sorted(fixing)],
    }
    escape_reasons = list(reasons) + (["escape_label_missing"] if escape_label_missing else [])
    escape_obj = {
        "count": None if escape_reasons else len(escapes),
        "issues": sorted(escapes),
        "source": [f"repos/{repo}/issues?labels=escape&state=all"],
    }
    return {
        "inferred_later_fixes": with_not_read(fix_obj, reasons),
        "recorded_escapes": with_not_read(escape_obj, escape_reasons),
    }


def closed_issues_since(repo, since, linked, max_pages):
    """Return {number: issue} for issues closed at or after `since` that no window pull request links to."""
    found = {}
    for entry in gh_api_list(f"repos/{repo}/issues?state=closed&since={since}", max_pages):
        if "pull_request" in entry:
            continue
        number = require_int(entry, "number", "closed issue")
        if parse_utc(entry.get("closed_at")) < parse_utc(since) or number in linked:
            continue
        if not isinstance(entry.get("created_at"), str) or not isinstance(entry.get("state"), str):
            raise RuntimeFailure(f"issue {number} missing required created_at/state")
        parse_utc(entry["created_at"])
        found[number] = entry
    return found


def build_rows(args, report, collected):
    repo = args.repo
    pr_records = {record["number"]: record for record in report["pull_requests"]}
    pr_inputs = collected["pr_inputs"]
    has_older = collected["has_older_merges_beyond_limit"]
    capped = report["pull_request_selection_capped"]
    earliest = report["window"]["earliest_merged_at"]

    numstats = {
        number: numstat_for_merge(pr_inputs[number]["parent1"], record["merge_commit"])
        for number, record in pr_records.items()
    }

    merge_to_pr = {record["merge_commit"]: number for number, record in pr_records.items()}
    fixed_by = {number: set() for number in pr_records}
    later_fixes = []
    cdup = run_git(["rev-parse", "--show-cdup"]).stdout.decode("utf-8", errors="surrogateescape").rstrip("\n")
    for number in sorted(pr_records):
        title = require_optional_str(pr_inputs[number]["pr_data"], "title", f"PR #{number}")
        if not FIX_TITLE_RE.search(title):
            continue
        has_old_lines, commits = blamed_commits_for_fix(
            cdup, pr_inputs[number]["parent1"], pr_records[number]["merge_commit"], numstats[number]
        )
        charged = {merge_to_pr[sha] for sha in commits if sha in merge_to_pr} - {number}
        for target in charged:
            fixed_by[target].add(number)
        if not charged:
            reason = "outside_window" if has_old_lines else "no_old_lines"
            later_fixes.append({"pull_request": number, "reason": reason})

    label_missing = collected["escape_items"] is None
    escapes = {number: set() for number in pr_records}
    unattributed_escapes = set()
    link_re = re.compile(rf"https://github\.com/{re.escape(repo)}/pull/(\d+)")
    for item in collected["escape_items"] or []:
        if "pull_request" in item or not is_trusted_item(item):
            continue
        issue_number = require_int(item, "number", "escape issue")
        body = require_optional_str(item, "body", f"escape issue #{issue_number}")
        named = {int(n) for pattern in (link_re, BARE_HASH_RE) for n in pattern.findall(body)} & set(pr_records)
        for number in named:
            escapes[number].add(issue_number)
        if not named:
            unattributed_escapes.add(issue_number)

    rows = []
    pr_loops = {}
    for number, record in pr_records.items():
        entries = numstats[number]
        changed = sum((added or 0) + (removed or 0) for added, removed, _ in entries)
        binary = sum(1 for added, _, _ in entries if added is None)
        command = f"git diff --numstat --no-renames {pr_inputs[number]['parent1']} {record['merge_commit']}"
        pr_loops[number] = pull_request_loops(repo, number, pr_inputs[number], args.max_pages)
        rows.append({
            "kind": "pull_request",
            "number": number,
            "finished_at": record["merged_at"],
            "linked_issue": record["linked_issue"],
            "size": size_object(changed, binary, [command], []),
            "faults_after_merge": fault_objects(repo, fixed_by[number], escapes[number], label_missing, []),
            "hari_actions": {
                "count": record["hari_pr_touch_total"],
                "parts": {
                    "pr_reviews": record["hari_pr_reviews"],
                    "pr_comments": record["hari_pr_comments"],
                    "merged": int(record["hari_merged"]),
                },
                "source": pull_request_routes(repo, number),
            },
            "loops": pr_loops[number],
            "tokens": "not measured",
        })
    pr_rows = {row["number"]: row for row in rows}

    linked = collected["linked_issue_prs"]
    issue_objects = {
        number: collected["issue_objects"][number]
        for number in linked
        if collected["issue_objects"][number]["state"] == "closed"
    }
    issue_records = dict(collected["issue_records"])
    issue_comments = dict(collected["issue_comments"])
    if earliest is not None:
        unlinked = closed_issues_since(repo, earliest, linked, args.max_pages)
        for number in sorted(unlinked):
            issue_objects[number] = unlinked[number]
            issue_records[number], _ = analyze_issue(
                repo,
                number,
                unlinked[number],
                [],
                args.max_pages,
                collected["contents_cache"],
                collected["reading_cache"],
                issue_comments,
            )

    for number in sorted(issue_objects):
        issue = issue_objects[number]
        record = issue_records[number]
        closed_at = issue.get("closed_at")
        parse_utc(closed_at)
        state_reason = issue.get("state_reason")
        if state_reason is not None and not isinstance(state_reason, str):
            raise RuntimeFailure(f"issue {number} state_reason must be string or null")

        prs = sorted(pr["number"] for pr in linked.get(number, []))
        complete = not capped and (not has_older or parse_utc(issue["created_at"]) > parse_utc(earliest))
        incomplete = [] if complete else ["pull_requests_before_window"]
        unmeasured = incomplete or ([] if prs else ["no_pull_request"])

        changed = binary = None
        if not unmeasured:
            changed = sum(pr_rows[pr]["size"]["changed_lines"] for pr in prs)
            binary = sum(pr_rows[pr]["size"]["binary_files"] for pr in prs)
        commands = [command for pr in prs for command in pr_rows[pr]["size"]["source"]]
        fixing = set().union(*(fixed_by[pr] for pr in prs)) - set(prs)
        item_escapes = set().union(*(escapes[pr] for pr in prs))

        hari_source = [f"repos/{repo}/issues/{number}/comments", f"repos/{repo}/issues/{number}/events"]
        for pr in prs:
            hari_source.extend(pull_request_routes(repo, pr))
        hari = {
            "count": None if incomplete else record["total_hari_touches_across_issue_and_prs"],
            "parts": {
                "issue_comments": record["hari_direct_comments"],
                "decisions_recorded_by_agent": record["decision_or_approval_comments_by_bot"],
                "ready_for_agent_labels": record["hari_ready_for_agent_labels"],
                "confirmation_thumbs_up": record["hari_confirmation_thumbs_up"],
                "pull_request_actions": sum(pr_records[pr]["hari_pr_touch_total"] for pr in prs),
            },
            "source": hari_source,
        }

        rows.append({
            "kind": "item",
            "number": number,
            "finished_at": max((pr_records[pr]["merged_at"] for pr in prs), key=parse_utc, default=closed_at),
            "closed_at": closed_at,
            "state_reason": state_reason,
            "pull_requests": prs,
            "size": size_object(changed, binary, commands, unmeasured),
            "faults_after_merge": fault_objects(repo, fixing, item_escapes, label_missing, unmeasured),
            "hari_actions": with_not_read(hari, incomplete),
            "loops": item_loops(repo, number, issue_comments[number], [pr_loops[pr] for pr in prs], incomplete),
            "tokens": "not measured",
        })

    rows.sort(key=lambda row: (parse_utc(row["finished_at"]), row["kind"], row["number"]))
    return {
        "schema": "factory-rows-v1",
        "repository": report["repository"],
        "revision": report["revision"],
        "requested_limit": report["requested_limit"],
        "measured_pull_requests": report["measured_pull_requests"],
        "pull_request_selection_capped": capped,
        "window": {
            "earliest_merged_at": earliest,
            "latest_merged_at": report["window"]["latest_merged_at"],
            "has_older_merges_beyond_limit": has_older,
        },
        "definitions": ROW_DEFINITIONS,
        "rows": rows,
        "not_attributed": {
            "later_fixes": later_fixes,
            "escape_issues": sorted(unattributed_escapes),
        },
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

    per_layer = summary["per_layer_catch_rate"]
    cold_inst = per_layer["cold_review_instrumentation"]
    pc_rounds = per_layer["plan_check_rounds"]
    gap_text = "none" if per_layer["window_gap_reason"] is None else per_layer["window_gap_reason"]
    lines.extend([
        "",
        "## Per-layer catch rate",
        "",
        f"- Pull requests read: `{per_layer['pull_requests_read']}` (requested `{per_layer['requested_limit']}`, linked issues `{per_layer['linked_issues_read']}`, window exhausted `{str(per_layer['window_exhausted']).lower()}`, gap `{gap_text}`)",
        f"- Cold-review disposition cutoff: `{per_layer['disposition_cutoff']}`",
        f"- Cold-review instrumentation: `{cold_inst['instrumented_pull_requests']}` instrumented PRs (`{cold_inst['pre_feature_uninstrumented']}` pre-feature, `{cold_inst['post_feature_instrumented_pull_requests']}` post-feature, `{cold_inst['uninstrumented_pull_requests']}` uninstrumented), `{cold_inst['rounds_recorded']}` rounds (`{cold_inst['rounds_with_p0_p1']}` with P0/P1, `{cold_inst['rounds_clean']}` clean), `{cold_inst['p0_p1_findings_recorded']}` P0/P1 findings (`{cold_inst['pre_feature_p0_p1_findings']}` pre-feature, `{cold_inst['post_feature_p0_p1_findings']}` post-feature), `{cold_inst['dispositions_recorded']}` post-feature dispositions (`{cold_inst['p0_p1_fixed']}` fixed, `{cold_inst['p0_p1_not_valid']}` not valid, `{cold_inst['p0_p1_undisposed']}` undisposed)",
        f"- Plan-check rounds (linked issues): `{pc_rounds['rounds_total']}` rounds across `{pc_rounds['linked_issues_with_plan_checks']}` issues (`{pc_rounds['rounds_with_blocking_findings']}` with blocking findings, `{pc_rounds['rounds_clean']}` clean, `{pc_rounds['rounds_unclassified']}` unclassified)",
        "",
        "| Layer | Status | P0/P1 total | Valid (fixed) | Unique valid | Not valid | Other/no reply | Reason |",
        "|---|---|---:|---:|---:|---:|---:|---|",
    ])
    for layer_row in per_layer["layers"]:
        lines.append(
            f"| {layer_row['layer']} | {layer_row['measurement_status']} | {fmt_val(layer_row['p0_p1_total'])} | "
            f"{fmt_val(layer_row['valid_findings_raised'])} | {fmt_val(layer_row['unique_valid_findings'])} | "
            f"{fmt_val(layer_row['not_valid_answers'])} | {fmt_val(layer_row['other_or_no_reply'])} | "
            f"{layer_row['reason']} |"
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
        resolved_cutoff = resolve_disposition_cutoff(args.disposition_cutoff)
        collected = {}
        report = build_report(args, resolved_rev, resolved_cutoff, collected)
        if args.format == "rows":
            rows = build_rows(args, report, collected)
            sys.stdout.write(json.dumps(rows, indent=2, allow_nan=False) + "\n")
        elif args.format == "json":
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
