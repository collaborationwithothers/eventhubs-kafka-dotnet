#!/usr/bin/env python3
"""Gate G6 of docs/agents/factory-merge-autonomy.md "Merge autonomy": plan scope and provenance.

Usage:
  python3 -I scripts/plan-scope-gate.py check

When a pull request diff touches any admitted gated path class (A1 to A4 after H1
to H4 and H-unmatched first-match precedence), this gate verifies:
  1. valid UTF-8 and well-formed changed paths,
  2. merge-group commit binding (on merge_group),
  3. every GitHub API read succeeds within page caps,
  4. an unambiguous **Approved plan/specification:** link in the PR body,
  5. Hari's active ready-for-agent authorization on the plan issue (and for a child issue with Parent items:, on every listed parent plus either the child issue itself or an unquoted top-level Authorized child: line in an immutable Hari-authored comment on a listed parent linking the child),
  6. the linked contract-grade plan comment is current and its file is readable at plan_sha,
  7. a valid ```reading-list block with a base commit and at least one change path,
  8. recognized plan approval (Route A hari, Route B control-session, or Route C standing),
  9. every changed file in the PR diff belongs to the plan's change list,
 10. no non-merge PR commit carries a Co-Authored-By: Codex trailer,
 11. every non-merge PR commit not authored by Hari carries a Claude or Antigravity trailer,
 12. Codex code and security reviews pass via scripts/codex-review-gate.py (on merge_group).

It uses only the Python standard library and writes nothing to GitHub.
Every output line starts with "plan-scope-gate: ".
Exit codes: 0 passed or skipped, 1 rejected, 2 usage or git/CLI error.
"""
import base64
import binascii
from datetime import datetime
import fnmatch
import http.client
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

PREFIX = "plan-scope-gate: "
HARI_ID = 32069184
HARI_TYPE = "User"
BOT_ID = 303996504
BOT_TYPE = "User"
CODEX_ID = 199175422
CODEX_TYPE = "Bot"
TRUSTED_ASSOCIATIONS = frozenset(("OWNER", "MEMBER", "COLLABORATOR"))
ISOLATION_BRANCHES = {
    "Isolation: codex-exec-v1": "codex",
    "Isolation: antigravity-research-v1": "antigravity",
}
PAGE_SIZE = 100
MAX_PAGES = 50
MAX_PARENTS = 20
GIT_ENV = {
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_CONFIG_GLOBAL": "/dev/null",
    "GIT_LITERAL_PATHSPECS": "1",
}

FAILURE_NAMES = (
    "invalid-diff-path",
    "binding-parents",
    "binding-pull-request",
    "api-error",
    "plan-link-missing",
    "issue-not-authorized",
    "plan-not-current",
    "plan-not-approved",
    "plan-reading-list-invalid",
    "out-of-plan-scope",
    "same-vendor-trailer",
    "missing-tool-trailer",
    "codex-review-incomplete",
)

OPS_FIX = (
    "not caused by the change; rerun the check, and if it fails again hand off to Hari "
    'under AGENTS.md GOVERNANCE "Handoffs" with this output'
)
_G6 = ("docs/agents/factory-merge-autonomy.md", "Merge autonomy", "G6")
RULE_POINTERS = {
    "invalid-diff-path": _G6 + (
        "ensure every changed file path is valid UTF-8 and well-formed, or ask Hari to approve this head commit",
    ),
    "binding-parents": _G6 + (OPS_FIX,),
    "binding-pull-request": _G6 + (
        "make sure exactly one open pull request into main has this head commit, then rerun",
    ),
    "api-error": _G6 + (OPS_FIX,),
    "plan-link-missing": _G6 + (
        "add exactly one **Approved plan/specification:** line linking the contract-grade plan blob commit "
        "and its plan comment on the same issue",
    ),
    "issue-not-authorized": _G6 + (
        "ask Hari to apply the ready-for-agent label on the plan issue "
        "(and every Parent items parent, or add an unquoted top-level Authorized child: line "
        "in a Hari-authored comment on an authorized parent), or to approve this head commit",
    ),
    "plan-not-current": _G6 + (
        "link the newest trusted non-Codex contract-grade plan comment for this plan file and ensure its "
        "blob commit SHA matches the readable plan file",
    ),
    "plan-not-approved": _G6 + (
        "obtain recognized approval for this plan commit (direct Hari ## Approval with any required thumbs-up, "
        "bot-authored ## Approval with Hari's +1 reaction, eligible control-session ## Control action, or "
        "eligible Standing Approval check authored by Hari or haripraghash-bot), or ask Hari to approve this "
        "head commit",
    ),
    "plan-reading-list-invalid": _G6 + (
        "ensure the approved plan commit has exactly one valid reading-list block with a 40-hex base commit "
        "and at least one valid change entry",
    ),
    "out-of-plan-scope": _G6 + (
        "keep changes inside the approved plan reading-list change entries, or amend and re-approve the plan, "
        "or ask Hari to approve this head commit",
    ),
    "same-vendor-trailer": _G6 + (
        "replace or remove Codex Co-Authored-By trailers on PR commits, or ask Hari to approve this head commit",
    ),
    "missing-tool-trailer": _G6 + (
        "add a Co-Authored-By trailer for Claude or Antigravity on each non-merge commit not authored by Hari, "
        "or ask Hari to approve this head commit",
    ),
    "codex-review-incomplete": _G6 + (
        "complete Codex code and security reviews on this head commit and resolve blocking findings before "
        "entering the merge queue",
    ),
    "usage": _G6 + (
        "run as plan-scope-gate.py check on push, workflow_dispatch, pull_request or merge_group with required "
        "GitHub environment variables set",
    ),
    "error": _G6 + (
        "fix the repository or git error shown above and rerun the check",
    ),
}

ADMITTED_CLASSES = frozenset(("A1", "A2", "A3", "A4"))
RESERVED_CLASSES = frozenset(("H1", "H2", "H3", "H4", "H-unmatched"))
H1_PREFIXES = ("results/", "docs/traces/", "docs/research/")
H2_EXACT = frozenset(("AGENTS.md", "CLAUDE.md", "docs/blueprint.md", "skills-lock.json"))
H2_PREFIXES = ("docs/agents/", "docs/engineering/", "docs/adr/", "scripts/")
H2_BUILD_PROP_BASENAMES = frozenset((
    "Directory.Build.props",
    "Directory.Build.targets",
    "Directory.Packages.props",
))
VALID_DIFF_STATUSES = frozenset(("A", "M", "D", "T"))

SHA_RE = re.compile(r"[0-9a-f]{40}")
REPO_RE = re.compile(r"[^/\s]+/[^/\s]+")
BASE_RE = re.compile(r"base ([0-9a-f]{40})")
CHANGE_RE = re.compile(r"change (\S+)")
SECTION_RE = re.compile(r"section (\S+) (heading|symbol|lines|line) (.+)")
PLAN_HEADING_RE = re.compile(r"^#{1,6}\s+.+ contract-grade plan$")
OPEN_QUESTIONS_HEADING_RE = re.compile(r"^## (?:\d+[A-Za-z]?\.\s+)?Open questions for Hari\s*$")
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
CO_AUTHOR_RE = re.compile(r"(?i)^[ \t]*co-authored-by:[ \t]*(.+?)[ \t]*$")
ALLOWED_TOOL_TRAILER_RE = re.compile(r"(?i)^[ \t]*co-authored-by:[ \t]*(claude|antigravity)\b")
ISO_TIME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$")
PLAN_CHECK_COMMIT_RE = re.compile(
    r"(?im)^[ \t]*(?:[-*][ \t]+)?(?:\*\*Commit SHA:\*\*|Commit SHA:)[ \t]*`?([0-9a-f]{40})`?[ \t]*$"
)

READING_LIST_OPENER = "```reading-list"
READING_LIST_CLOSER = "```"

PLAN_APPROVAL_LINE = "Plan approval: decided by the control session"
OTHER_CONTROL_LINES = (
    "Engineering choice: decided by the control session",
    "Check cap extension: decided by the control session",
)
THUMBS_UP_LINE = "Confirmation: thumbs-up required"
APPROVED_PLAN_PREFIX = "**Approved plan/specification:**"
PARENT_ITEMS_PREFIX = "Parent items:"
AUTHORIZED_CHILD_PREFIX = "Authorized child:"
POSITIVE_INT_RE = re.compile(r"#?([1-9][0-9]*)")


class ApiError(Exception):
    """A GitHub API read failed or returned an unexpected shape."""


class UsageError(Exception):
    """The CLI arguments or environment variables are invalid."""


class GitError(Exception):
    """A git command failed."""


def pointer_lines(codes):
    """Return rule and fix lines for each distinct code in order of first appearance."""
    lines = []
    for code in dict.fromkeys(codes):
        entry = RULE_POINTERS.get(code)
        if entry is None:
            continue
        path, heading, qualifier, fix = entry
        where = f'{path} "{heading}"' + (f" {qualifier}" if qualifier else "")
        lines.append(f"{PREFIX}rule {code}: {where}")
        lines.append(f"{PREFIX}fix {code}: {fix}")
    return lines


def is_valid_path(path):
    """True when path satisfies E2 path validation rules."""
    if not isinstance(path, str) or not path:
        return False
    if "\0" in path or "\\" in path or "//" in path:
        return False
    if path.startswith("/") or path.endswith("/"):
        return False
    segments = path.split("/")
    return all(seg not in ("", ".", "..") for seg in segments)


def classify_path(path):
    """Return the first matching class for a valid repository-relative path (E2)."""
    parts = path.split("/")
    basename = parts[-1]
    lower_name = basename.lower()
    if path.startswith(H1_PREFIXES) or basename == "expected.yaml" or path == "README.md":
        return "H1"
    if (
        path in H2_EXACT
        or path.startswith(H2_PREFIXES)
        or (len(parts) >= 2 and parts[0].startswith(".") and parts[0] not in (".", ".."))
        or basename in H2_BUILD_PROP_BASENAMES
    ):
        return "H2"
    if path.startswith("infra/persistent/") or (
        len(parts) == 3
        and parts[0] == "infra"
        and parts[1] == "ephemeral"
        and (fnmatch.fnmatchcase(parts[2], "identity*.tf") or fnmatch.fnmatchcase(parts[2], "network*.tf"))
    ):
        return "H3"
    if len(parts) >= 3 and parts[0] == "src" and parts[1].startswith("Parchwell.Verifier"):
        return "H4"
    if (
        (path.startswith("docs/") and not path.startswith(("docs/operations/", "docs/networking/")))
        or (len(parts) == 1 and path.endswith(".md") and path != "CONTEXT.md")
    ):
        return "H-unmatched"
    if (
        lower_name.endswith(".csproj")
        or fnmatch.fnmatchcase(lower_name, "*.sln*")
        or lower_name == "packages.lock.json"
        or fnmatch.fnmatchcase(lower_name, "packages.*.lock.json")
    ):
        return "A1"
    if path.startswith("tests/Parchwell.Verifier.Tests/Mutation/"):
        return "A2"
    if len(parts) >= 3 and parts[0] == "tests" and parts[1].startswith("Parchwell.Verifier"):
        return "A3"
    if path.startswith("docs/networking/") or path == "CONTEXT.md":
        return "A4"
    return "unprotected"


def default_git_runner(args):
    """Run git with isolated config and literal pathspecs, returning (returncode, stdout, stderr)."""
    env = dict(os.environ)
    env.update(GIT_ENV)
    try:
        proc = subprocess.run(["git"] + list(args), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except OSError as error:
        raise GitError(f"git command could not start: {error}")
    return proc.returncode, proc.stdout, proc.stderr


def make_transport(env):
    """Return (get, post) functions talking to GitHub with GH_TOKEN."""
    rest_url = env.get("GITHUB_API_URL", "https://api.github.com").rstrip("/")
    graphql_url = env.get("GITHUB_GRAPHQL_URL", "https://api.github.com/graphql")
    headers = {
        "Authorization": "Bearer " + env["GH_TOKEN"],
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "parchwell-plan-scope-gate",
    }

    def send(request):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                status, raw = response.status, response.read()
        except urllib.error.HTTPError as error:
            return error.code, None
        except (urllib.error.URLError, http.client.HTTPException, OSError, TimeoutError):
            return 0, None
        try:
            return status, json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return status, None

    def get(path):
        return send(urllib.request.Request(rest_url + path, headers=headers))

    def post(query, variables):
        payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
        request = urllib.request.Request(
            graphql_url,
            data=payload,
            headers=dict(headers, **{"Content-Type": "application/json"}),
            method="POST",
        )
        return send(request)

    return get, post


def read_object(get, path):
    status, body = get(path)
    if status != 200 or not isinstance(body, dict):
        raise ApiError(path.split("?")[0])
    return body


def read_list_single(get, path):
    status, body = get(path)
    if status != 200 or not isinstance(body, list) or not all(isinstance(item, dict) for item in body):
        raise ApiError(path.split("?")[0])
    return body


def read_list_all(get, path):
    """Fetch every page of a REST list endpoint; a full MAX_PAGES-th page raises ApiError."""
    items = []
    for page in range(1, MAX_PAGES + 1):
        sep = "&" if "?" in path else "?"
        body = read_list_single(get, f"{path}{sep}per_page={PAGE_SIZE}&page={page}")
        items.extend(body)
        if len(body) < PAGE_SIZE:
            return items
    raise ApiError(path.split("?")[0])


def parse_diff_name_status(raw):
    """Parse NUL-delimited --name-status --no-renames output into (valid_paths, invalid_details)."""
    if not raw:
        return [], []
    if not raw.endswith(b"\0"):
        return [], ["diff output is missing trailing NUL byte"]
    fields = raw[:-1].split(b"\0")
    if len(fields) % 2 != 0:
        return [], ["diff output has odd number of NUL-delimited fields"]
    valid = []
    invalid = []
    for index in range(0, len(fields), 2):
        status_b, path_b = fields[index], fields[index + 1]
        try:
            status = status_b.decode("ascii")
        except UnicodeDecodeError:
            invalid.append(f"non-ASCII diff status {status_b!r}")
            continue
        if status not in VALID_DIFF_STATUSES:
            invalid.append(f"unsupported diff status {status!r}")
            continue
        try:
            path = path_b.decode("utf-8")
        except UnicodeDecodeError:
            safe = path_b.decode("utf-8", "backslashreplace")
            invalid.append(f"non-UTF-8 diff path {safe}")
            continue
        if not is_valid_path(path):
            invalid.append(f"invalid diff path {path!r}")
            continue
        valid.append(path)
    return list(dict.fromkeys(valid)), invalid


def first_non_empty_line(body):
    for line in str(body or "").splitlines():
        stripped = line.strip()
        if stripped:
            return stripped
    return ""


def is_trusted_non_codex(comment):
    if comment.get("author_association") not in TRUSTED_ASSOCIATIONS:
        return False
    user = comment.get("user")
    if not isinstance(user, dict):
        return False
    if user.get("id") == CODEX_ID and user.get("type") == CODEX_TYPE:
        return False
    return True


def is_plan_comment(comment):
    return is_trusted_non_codex(comment) and PLAN_HEADING_RE.match(first_non_empty_line(comment.get("body"))) is not None


def is_hari_author(comment):
    user = comment.get("user")
    return isinstance(user, dict) and user.get("id") == HARI_ID and user.get("type") == HARI_TYPE


def is_bot_author(comment):
    user = comment.get("user")
    return isinstance(user, dict) and user.get("id") == BOT_ID and user.get("type") == BOT_TYPE


def is_recognized_author(comment):
    return is_hari_author(comment) or is_bot_author(comment)


def comment_sort_key(comment):
    cid = comment.get("id")
    if isinstance(cid, bool) or not isinstance(cid, int):
        raise ApiError("comment missing integer id")
    return (str(comment.get("created_at") or ""), cid)


def has_comment_ref(body, comment_id):
    return re.search(rf"#issuecomment-{comment_id}(?![0-9])", body) is not None


def has_sha_ref(body, sha):
    return re.search(rf"(?<![0-9a-f]){re.escape(sha)}(?![0-9a-f])", body) is not None


PATH_AFTER = r"(?!\.[A-Za-z0-9_-]|[A-Za-z0-9_/-])"


def has_path_ref(body, path):
    pattern = rf"(?:(?<![A-Za-z0-9._/-])|blob/[0-9a-f]{{40}}/){re.escape(path)}{PATH_AFTER}"
    return re.search(pattern, body) is not None


def find_all_shas(body):
    return set(re.findall(r"(?<![0-9a-f])([0-9a-f]{40})(?![0-9a-f])", body))


def parse_timestamp(value):
    if not isinstance(value, str) or not ISO_TIME_RE.match(value):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def iter_top_level_lines(text):
    """Yield lines outside fenced code blocks (backtick or tilde fences)."""
    fence_char = None
    fence_len = 0
    for line in text.splitlines():
        if fence_char is None:
            match = FENCE_RE.match(line)
            if match:
                token = match.group(1)
                fence_char = token[0]
                fence_len = len(token)
                continue
            yield line
        else:
            if re.match(rf"^ {{0,3}}{re.escape(fence_char)}{{{fence_len},}}\s*$", line):
                fence_char = None
                fence_len = 0


def open_questions_is_none(plan_text):
    """True when the plan has exactly one top-level Open questions for Hari section equal to None."""
    fence_char = None
    fence_len = 0
    lines = plan_text.splitlines()
    matches = []
    for index, line in enumerate(lines):
        if fence_char is None:
            fence = FENCE_RE.match(line)
            if fence:
                fence_char = fence.group(1)[0]
                fence_len = len(fence.group(1))
                continue
            if OPEN_QUESTIONS_HEADING_RE.match(line):
                matches.append(index)
        else:
            if re.match(rf"^ {{0,3}}{re.escape(fence_char)}{{{fence_len},}}\s*$", line):
                fence_char = None
                fence_len = 0
    if len(matches) != 1:
        return False
    body_lines = []
    fence_char = None
    fence_len = 0
    for line in lines[matches[0] + 1 :]:
        if fence_char is None:
            fence = FENCE_RE.match(line)
            if fence:
                fence_char = fence.group(1)[0]
                fence_len = len(fence.group(1))
                body_lines.append(line.strip())
                continue
            if line.startswith("## "):
                break
            stripped = line.strip()
            if stripped:
                body_lines.append(stripped)
        else:
            body_lines.append(line.strip())
            if re.match(rf"^ {{0,3}}{re.escape(fence_char)}{{{fence_len},}}\s*$", line):
                fence_char = None
                fence_len = 0
    return body_lines in (["None"], ["None."])


def parse_reading_list(plan_text):
    """Parse the single ```reading-list block using scripts/plan-reading.py grammar.

    Returns (allowed_paths_set, error_detail_or_None).
    """
    lines = plan_text.splitlines()
    blocks = []
    opened = None
    for index, line in enumerate(lines):
        if opened is None and line == READING_LIST_OPENER:
            opened = index
        elif opened is not None and line == READING_LIST_CLOSER:
            blocks.append((opened, index))
            opened = None
    if len(blocks) != 1:
        return set(), f"expected exactly 1 reading-list block, found {len(blocks)}"
    start, end = blocks[0]
    entries = [lines[number].rstrip() for number in range(start + 1, end)]
    entries = [text for text in entries if text]
    if not entries or BASE_RE.fullmatch(entries[0]) is None:
        return set(), 'reading-list block must start with "base <40-hex SHA>"'
    allowed = set()
    for text in entries[1:]:
        if "\0" in text:
            return set(), f"reading-list entry contains NUL byte: {text!r}"
        change = CHANGE_RE.fullmatch(text)
        section = SECTION_RE.fullmatch(text)
        if change is not None:
            path = change.group(1)
            if not is_valid_path(path):
                return set(), f"invalid change path in reading-list: {path!r}"
            allowed.add(path)
        elif section is None:
            return set(), f"malformed reading-list entry: {text!r}"
    if not allowed:
        return set(), "reading-list block contains no change entries"
    return allowed, None


def extract_plan_link(pr_body, repo):
    """Return ((plan_sha, plan_path, plan_issue, comment_ids), error_or_None)."""
    if not isinstance(pr_body, str):
        return None, "pull request body is missing"
    lines = [line.strip() for line in pr_body.splitlines() if line.strip().startswith(APPROVED_PLAN_PREFIX)]
    if len(lines) != 1:
        return None, f"expected exactly 1 {APPROVED_PLAN_PREFIX} line, found {len(lines)}"
    line = lines[0]
    escaped_repo = re.escape(repo)
    blob_pattern = re.compile(
        rf"https://github\.com/{escaped_repo}/blob/([0-9a-f]{{40}})/(items/([1-9][0-9]*)/plan-[A-Za-z0-9._-]+\.md){PATH_AFTER}"
    )
    blobs = list(dict.fromkeys(blob_pattern.findall(line)))
    if len(blobs) != 1:
        return None, f"expected exactly 1 unique contract-grade plan blob link, found {len(blobs)}"
    plan_sha, plan_path, issue_str = blobs[0]
    plan_issue = int(issue_str)
    comment_pattern = re.compile(
        rf"https://github\.com/{escaped_repo}/issues/([1-9][0-9]*)#issuecomment-([1-9][0-9]*)(?![0-9])"
    )
    comment_ids = []
    for match_issue, match_cid in dict.fromkeys(comment_pattern.findall(line)):
        if int(match_issue) == plan_issue:
            comment_ids.append(int(match_cid))
    if not comment_ids:
        return None, f"no plan comment link for issue #{plan_issue} on {APPROVED_PLAN_PREFIX} line"
    return (plan_sha, plan_path, plan_issue, comment_ids), None


def iter_uncommented_unquoted_lines(text):
    for _, visible in iter_visible_lines(text):
        yield visible


def iter_visible_lines(text):
    """Yield original and comment-stripped lines outside fences and blockquotes.

    An unclosed HTML comment consumes the rest of the text (fails closed).
    """
    in_comment = False
    for line in iter_top_level_lines(text):
        if line.lstrip().startswith(">"):
            continue
        out = []
        pos = 0
        while pos < len(line):
            if in_comment:
                end = line.find("-->", pos)
                if end == -1:
                    pos = len(line)
                else:
                    in_comment = False
                    pos = end + 3
            else:
                start = line.find("<!--", pos)
                if start == -1:
                    out.append(line[pos:])
                    pos = len(line)
                else:
                    out.append(line[pos:start])
                    in_comment = True
                    pos = start + 4
        yield line, "".join(out)


def comment_links_child_issue(comment, repo, plan_issue):
    """True when comment is immutably authored by Hari with an unquoted top-level Authorized child: link."""
    if not is_hari_author(comment):
        return False
    body = comment.get("body")
    if not isinstance(body, str):
        return False
    short_re = re.compile(rf"(?<![A-Za-z0-9_/#-])#{plan_issue}(?![0-9])")
    url_re = re.compile(
        rf"(?<![A-Za-z0-9._/-])https://github\.com/{re.escape(repo)}/issues/{plan_issue}(?![0-9A-Za-z_/-])"
    )
    for line in iter_uncommented_unquoted_lines(body):
        stripped = line.strip()
        if not stripped or stripped.startswith(">") or not stripped.startswith(AUTHORIZED_CHILD_PREFIX):
            continue
        remainder = stripped[len(AUTHORIZED_CHILD_PREFIX) :]
        if short_re.search(remainder) or url_re.search(remainder):
            return True
    return False


def is_issue_authorized(get, repo, issue_number, issue=None):
    """Verify a single issue carries Hari's active ready-for-agent label authorization."""
    if issue is None:
        issue = read_object(get, f"/repos/{repo}/issues/{issue_number}")
    if "pull_request" in issue:
        return False, f"#{issue_number} is a pull request, not an issue"
    labels = issue.get("labels")
    if not isinstance(labels, list):
        raise ApiError(f"/repos/{repo}/issues/{issue_number}")
    has_label = any(isinstance(label, dict) and label.get("name") == "ready-for-agent" for label in labels)
    if not has_label:
        return False, f"#{issue_number} does not currently have label ready-for-agent"
    events = read_list_all(get, f"/repos/{repo}/issues/{issue_number}/events")
    hari_events = []
    for event in events:
        if event.get("event") not in ("labeled", "unlabeled"):
            continue
        label = event.get("label")
        actor = event.get("actor")
        if (
            isinstance(label, dict)
            and label.get("name") == "ready-for-agent"
            and isinstance(actor, dict)
            and actor.get("id") == HARI_ID
            and actor.get("type") == HARI_TYPE
        ):
            hari_events.append(event["event"])
    if not hari_events or hari_events[-1] != "labeled":
        return False, f"#{issue_number} lacks active ready-for-agent authorization by Hari"
    return True, None


def verify_issue_authorization(get, repo, plan_issue):
    """Verify plan_issue, requiring every Parent items: parent and an authenticated child link."""
    issue = read_object(get, f"/repos/{repo}/issues/{plan_issue}")
    if "pull_request" in issue:
        return f"#{plan_issue} is a pull request, not an issue"
    body = issue.get("body") or ""
    if not isinstance(body, str):
        raise ApiError(f"/repos/{repo}/issues/{plan_issue}")
    parent_lines = [line.strip() for line in body.splitlines() if line.strip().startswith(PARENT_ITEMS_PREFIX)]
    if parent_lines:
        parents = []
        for line in parent_lines:
            remainder = line[len(PARENT_ITEMS_PREFIX) :]
            for match in POSITIVE_INT_RE.findall(remainder):
                num = int(match)
                if num not in parents:
                    parents.append(num)
        if not parents:
            return f"child issue #{plan_issue} has empty {PARENT_ITEMS_PREFIX} list"
        if len(parents) > MAX_PARENTS:
            return f"child issue #{plan_issue} lists {len(parents)} parent items (max {MAX_PARENTS})"
        for parent in parents:
            ok, detail = is_issue_authorized(get, repo, parent)
            if not ok:
                return f"parent {detail}"
        child_ok, _ = is_issue_authorized(get, repo, plan_issue, issue)
        if child_ok:
            return None
        for parent in parents:
            parent_comments = read_list_all(get, f"/repos/{repo}/issues/{parent}/comments")
            if any(comment_links_child_issue(comment, repo, plan_issue) for comment in parent_comments):
                return None
        return (
            f"child issue #{plan_issue} lacks Hari's active ready-for-agent label and no listed "
            f"authorized parent has a Hari-authored comment linking #{plan_issue}"
        )
    ok, detail = is_issue_authorized(get, repo, plan_issue, issue)
    return None if ok else detail


def verify_plan_comment_and_file(get, repo, plan_issue, plan_path, plan_sha, linked_comment_ids, trusted_comments, all_comments=()):
    """Return (plan_text, error_code, error_detail)."""
    by_id = {c["id"]: c for c in trusted_comments}
    all_by_id = {c.get("id"): c for c in all_comments}
    matched_plan_comments = [by_id[cid] for cid in linked_comment_ids if cid in by_id and is_plan_comment(by_id[cid])]
    if len(matched_plan_comments) > 1:
        return None, "plan-link-missing", (
            f"expected exactly 1 linked trusted contract-grade plan comment on #{plan_issue}, "
            f"found {len(matched_plan_comments)}"
        )
    if not matched_plan_comments:
        existing_bad = [cid for cid in linked_comment_ids if cid in all_by_id]
        if existing_bad:
            return None, "plan-not-current", (
                f"linked comment {existing_bad[0]} on #{plan_issue} is untrusted, authored by Codex, "
                "or lacks a contract-grade plan heading"
            )
        return None, "plan-link-missing", (
            f"expected exactly 1 linked trusted contract-grade plan comment on #{plan_issue}, found 0"
        )
    plan_comment = matched_plan_comments[0]
    body = str(plan_comment.get("body") or "")
    blob_shas = list(dict.fromkeys(
        re.findall(rf"(?<![A-Za-z0-9._-])blob/([0-9a-f]{{40}})/{re.escape(plan_path)}{PATH_AFTER}", body)
    ))
    if len(blob_shas) != 1 or blob_shas[0] != plan_sha:
        return None, "plan-not-current", (
            f"plan comment {plan_comment['id']} does not uniquely link {plan_path} at {plan_sha}"
        )
    plan_index = trusted_comments.index(plan_comment)
    for later in trusted_comments[plan_index + 1 :]:
        if is_plan_comment(later) and has_path_ref(str(later.get("body") or ""), plan_path):
            return None, "plan-not-current", (
                f"plan comment {plan_comment['id']} is superseded by later plan comment {later['id']}"
            )
    encoded_path = urllib.parse.quote(plan_path, safe="/")
    commit_status, commit_body = get(f"/repos/{repo}/commits/{plan_sha}")
    if commit_status == 404:
        return None, "plan-not-current", f"plan commit {plan_sha} not found"
    if commit_status != 200 or not isinstance(commit_body, dict):
        raise ApiError(f"/repos/{repo}/commits/{plan_sha}")
    file_status, file_body = get(f"/repos/{repo}/contents/{encoded_path}?ref={plan_sha}")
    if file_status == 404:
        return None, "plan-not-current", f"plan file {plan_path} not found at {plan_sha}"
    if file_status != 200 or not isinstance(file_body, dict):
        raise ApiError(f"/repos/{repo}/contents/{encoded_path}")
    if file_body.get("type") != "file" or file_body.get("encoding") != "base64" or not isinstance(file_body.get("content"), str):
        return None, "plan-not-current", f"plan file {plan_path} at {plan_sha} is not a base64 file"
    try:
        raw = base64.b64decode(file_body["content"], validate=False)
        plan_text = raw.decode("utf-8")
    except (binascii.Error, ValueError, UnicodeDecodeError):
        return None, "plan-not-current", f"plan file {plan_path} at {plan_sha} is not valid UTF-8"
    return plan_text, None, None


def is_passing_plan_check(comment, plan_comment_id, plan_path, sha):
    body = str(comment.get("body") or "")
    if not first_non_empty_line(body).startswith("## Plan check"):
        return False
    if not (has_comment_ref(body, plan_comment_id) or has_path_ref(body, plan_path)):
        return False
    if not (has_path_ref(body, plan_path) and has_sha_ref(body, sha)):
        return False
    top_level = [line.strip() for line in iter_top_level_lines(body)]
    if "Blocking findings:" in top_level:
        return False
    return "Blocking findings: none" in top_level


def is_standing_check(comment):
    return "standing approval" in str(comment.get("body") or "").lower()


def extract_plan_check_shas(body, plan_path):
    shas = set(PLAN_CHECK_COMMIT_RE.findall(body))
    shas.update(
        re.findall(rf"(?<![A-Za-z0-9._-])blob/([0-9a-f]{{40}})/{re.escape(plan_path)}{PATH_AFTER}", body)
    )
    return shas


def check_references_different_sha(comment, plan_path, plan_sha):
    body = str(comment.get("body") or "")
    explicit = extract_plan_check_shas(body, plan_path)
    if explicit:
        return any(s != plan_sha for s in explicit)
    all_shas = find_all_shas(body)
    return bool(all_shas) and not has_sha_ref(body, plan_sha)


def check_branch_qualified(get, repo, plan_issue, plan_path, plan_sha, check):
    # An unmarked check retains only the original Claude route. Never try
    # another branch if a declaration is invalid or its comparison fails.
    declarations = [
        line for line, visible in iter_visible_lines(check["body"])
        if re.match(r"^\s*Isolation\b", visible, re.IGNORECASE)
    ]
    if not declarations:
        prefix = "claude"
    elif len(declarations) == 1 and declarations[0] in ISOLATION_BRANCHES:
        # The quoted prompt can contain the right SHA even when the report
        # identifies a different revision.
        if check_references_different_sha(check, plan_path, plan_sha):
            return False
        prefix = ISOLATION_BRANCHES[declarations[0]]
    else:
        return False

    branch = f"{prefix}/{plan_issue}-plan"
    path = f"/repos/{repo}/compare/{plan_sha}...{branch}"
    status, body = get(path)
    if status == 404:
        return False
    if status != 200 or not isinstance(body, dict):
        raise ApiError(path)
    return body.get("status") in ("identical", "ahead")


def has_hari_thumbs_up(get, repo, comment):
    comment_id = comment["id"]
    updated_at = parse_timestamp(comment.get("updated_at"))
    if updated_at is None:
        return False
    reactions = read_list_all(get, f"/repos/{repo}/issues/comments/{comment_id}/reactions")
    for reaction in reactions:
        user = reaction.get("user")
        created_at = parse_timestamp(reaction.get("created_at"))
        if (
            reaction.get("content") == "+1"
            and isinstance(user, dict)
            and user.get("id") == HARI_ID
            and user.get("type") == HARI_TYPE
            and created_at is not None
            and created_at >= updated_at
        ):
            return True
    return False


def verify_plan_approval(get, repo, plan_issue, plan_comment_id, plan_path, plan_sha, plan_text, allowed_paths, pr_labels, trusted_comments):
    """Return (approval_route_or_None, error_detail_or_None)."""
    # Route A: Hari ## Approval (bot-authored approvals always require Hari's +1 reaction).
    for comment in trusted_comments:
        if not is_recognized_author(comment):
            continue
        body = str(comment.get("body") or "")
        if not first_non_empty_line(body).startswith("## Approval"):
            continue
        if not (has_comment_ref(body, plan_comment_id) and has_sha_ref(body, plan_sha)):
            continue
        needs_thumbs = is_bot_author(comment) or any(line.strip() == THUMBS_UP_LINE for line in body.splitlines())
        if not needs_thumbs or has_hari_thumbs_up(get, repo, comment):
            return "hari", None

    # Common eligibility checks for Route B (control-session) and Route C (standing).
    plan_checks = [
        c
        for c in trusted_comments
        if first_non_empty_line(c.get("body")).startswith("## Plan check")
        and (has_comment_ref(str(c.get("body") or ""), plan_comment_id) or has_path_ref(str(c.get("body") or ""), plan_path))
    ]
    if not plan_checks:
        return None, "no matching ## Approval or passing ## Plan check found for plan commit"
    newest_check = plan_checks[-1]
    if not is_passing_plan_check(newest_check, plan_comment_id, plan_path, plan_sha):
        return None, f"newest ## Plan check comment {newest_check['id']} does not pass for {plan_path} at {plan_sha}"
    if not is_recognized_author(newest_check):
        return None, f"newest ## Plan check comment {newest_check['id']} is not authored by an approved Hari or bot account"

    non_reserved = (
        not any(classify_path(p) in RESERVED_CLASSES or p.startswith("scenarios/") for p in allowed_paths)
        and "verdict" not in pr_labels
        and open_questions_is_none(plan_text)
    )
    if not non_reserved:
        return None, "plan is reserved or has non-None open questions and lacks Hari ## Approval"

    if not check_branch_qualified(get, repo, plan_issue, plan_path, plan_sha, newest_check):
        return None, f"plan commit {plan_sha} is not on a qualified plan branch for issue #{plan_issue}"

    earlier_checks = plan_checks[:-1]
    earlier_hari_approval = any(
        is_recognized_author(c)
        and first_non_empty_line(c.get("body")).startswith("## Approval")
        and (has_comment_ref(str(c.get("body") or ""), plan_comment_id) or has_path_ref(str(c.get("body") or ""), plan_path))
        and any(sha != plan_sha for sha in find_all_shas(str(c.get("body") or "")))
        for c in trusted_comments
    )
    earlier_passing_standing = any(
        is_standing_check(c)
        and "Blocking findings:" not in [line.strip() for line in iter_top_level_lines(str(c.get("body") or ""))]
        and "Blocking findings: none" in [line.strip() for line in iter_top_level_lines(str(c.get("body") or ""))]
        and check_references_different_sha(c, plan_path, plan_sha)
        for c in earlier_checks
    )

    # Route B: control-session ## Control action
    if not earlier_hari_approval and not earlier_passing_standing:
        for comment in trusted_comments:
            if not is_recognized_author(comment):
                continue
            body = str(comment.get("body") or "")
            if not first_non_empty_line(body).startswith("## Control action"):
                continue
            stripped_lines = [line.strip() for line in body.splitlines()]
            if PLAN_APPROVAL_LINE not in stripped_lines:
                continue
            if any(other in stripped_lines for other in OTHER_CONTROL_LINES):
                continue
            if (
                has_comment_ref(body, plan_comment_id)
                and has_sha_ref(body, plan_sha)
                and has_comment_ref(body, newest_check["id"])
            ):
                return "control-session", None

    # Route C: standing approval
    if is_standing_check(newest_check):
        earlier_control_action = any(
            is_recognized_author(c)
            and first_non_empty_line(c.get("body")).startswith("## Control action")
            and PLAN_APPROVAL_LINE in [line.strip() for line in str(c.get("body") or "").splitlines()]
            and (has_comment_ref(str(c.get("body") or ""), plan_comment_id) or has_path_ref(str(c.get("body") or ""), plan_path))
            and any(sha != plan_sha for sha in find_all_shas(str(c.get("body") or "")))
            for c in trusted_comments
        )
        earlier_any_passing_check = any(
            "Blocking findings:" not in [line.strip() for line in iter_top_level_lines(str(c.get("body") or ""))]
            and "Blocking findings: none" in [line.strip() for line in iter_top_level_lines(str(c.get("body") or ""))]
            and check_references_different_sha(c, plan_path, plan_sha)
            for c in earlier_checks
        )
        if not earlier_hari_approval and not earlier_control_action and not earlier_any_passing_check:
            return "standing", None
        return None, "plan revised after earlier approval requires Hari ## Approval"

    return None, "no eligible approval route matched (Hari ## Approval, control-session, or standing approval)"


def check_commit_trailers(get, repo, pr_number, findings):
    commits = read_list_all(get, f"/repos/{repo}/pulls/{pr_number}/commits")
    if not commits:
        findings.append(("missing-tool-trailer", f"pull request #{pr_number} has no commits"))
        return
    for item in commits:
        parents = item.get("parents")
        if not isinstance(parents, list):
            raise ApiError(f"/repos/{repo}/pulls/{pr_number}/commits")
        if len(parents) >= 2:
            continue
        commit_obj = item.get("commit")
        if not isinstance(commit_obj, dict) or not isinstance(commit_obj.get("message"), str):
            raise ApiError(f"/repos/{repo}/pulls/{pr_number}/commits")
        sha = str(item.get("sha") or "unknown")
        message = commit_obj["message"]
        has_codex = False
        for line in message.splitlines():
            match = CO_AUTHOR_RE.match(line)
            if match and match.group(1).lower().startswith("codex"):
                has_codex = True
                break
        if has_codex:
            findings.append(("same-vendor-trailer", f"commit {sha} carries a Codex Co-Authored-By trailer"))
            continue
        author = item.get("author")
        is_hari = isinstance(author, dict) and author.get("id") == HARI_ID and author.get("type") == HARI_TYPE
        if is_hari:
            continue
        lines = message.splitlines()
        while lines and not lines[-1].strip():
            lines.pop()
        trailing = []
        for line in reversed(lines):
            if not line.strip():
                break
            trailing.append(line)
        if not any(ALLOWED_TOOL_TRAILER_RE.match(line) for line in trailing):
            findings.append(("missing-tool-trailer", f"commit {sha} lacks a Claude or Antigravity Co-Authored-By trailer"))


def load_codex_gate_module():
    script_path = Path(__file__).resolve().parent / "codex-review-gate.py"
    spec = importlib.util.spec_from_file_location("codex_review_gate_for_g6", script_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check_codex_reviews(get, post, env, repo, findings):
    codex_mod = load_codex_gate_module()
    codex_client = codex_mod.Client(get, post, repo)
    codex_result = codex_mod.Result()
    codex_known = {"number": None, "head": None}
    try:
        codex_mod.check(codex_client, "enforce", env, None, codex_result, codex_known)
    except codex_mod.ApiError as error:
        raise ApiError(str(error))
    if codex_result.failures:
        findings.append(("codex-review-incomplete", ",".join(codex_result.names())))


def read_pull_request_event(env):
    try:
        with open(env["GITHUB_EVENT_PATH"], encoding="utf-8") as handle:
            pull = json.load(handle)["pull_request"]
        number = pull["number"]
        head = pull["head"]["sha"]
        base_ref = pull["base"]["ref"]
        base_sha = pull["base"]["sha"]
    except (OSError, ValueError, KeyError, TypeError):
        raise UsageError("the pull_request event file lacks number, head.sha, base.ref, or base.sha")
    if (
        isinstance(number, bool)
        or not isinstance(number, int)
        or not isinstance(head, str)
        or not SHA_RE.fullmatch(head)
        or not isinstance(base_ref, str)
        or not isinstance(base_sha, str)
        or not SHA_RE.fullmatch(base_sha)
    ):
        raise UsageError("the pull_request event file has invalid pull_request fields")
    return number, head, base_ref, base_sha


def emit_rejection(findings, out):
    ordered = sorted(findings, key=lambda pair: (FAILURE_NAMES.index(pair[0]), pair[1]))
    for code, detail in ordered:
        out(f"{PREFIX}FAIL {code}: {detail}")
    for line in pointer_lines([code for code, _ in ordered]):
        out(line)
    out(f"{PREFIX}rejected: findings {len(ordered)}")
    return 1


def emit_error(code, detail, out):
    for line in pointer_lines([code]):
        out(line)
    out(f"{PREFIX}error: {detail}")
    return 2


def git_rev_parse(git_runner, rev):
    rc, stdout, _ = git_runner(["rev-parse", "--verify", "--quiet", "--end-of-options", f"{rev}^{{commit}}"])
    if rc != 0:
        return None
    sha = stdout.decode("ascii", "replace").strip()
    return sha if SHA_RE.fullmatch(sha) else None


def git_diff_paths(git_runner, base, target):
    rc, stdout, stderr = git_runner([
        "-c", "core.quotePath=false", "diff", "--name-status", "--no-renames", "--no-ext-diff", "-z", base, target
    ])
    if rc != 0:
        raise GitError(f"git diff failed: {stderr.decode('utf-8', 'replace').strip()}")
    return parse_diff_name_status(stdout)


def run(env, argv, get=None, post=None, out=print, git_runner=None):
    """Execute plan-scope-gate and return exit status (0, 1, or 2)."""
    git_runner = git_runner or default_git_runner
    try:
        event = env.get("GITHUB_EVENT_NAME")
        if event in ("push", "workflow_dispatch"):
            if argv != ["check"]:
                raise UsageError("expected subcommand 'check'")
            out(f"{PREFIX}skipped event={event}")
            return 0
        if event not in ("pull_request", "merge_group"):
            raise UsageError(f"unsupported event {event!r}")
        if argv != ["check"]:
            raise UsageError("expected subcommand 'check'")
        required = (
            ("GITHUB_EVENT_PATH", "GITHUB_REPOSITORY", "GH_TOKEN")
            if event == "pull_request"
            else ("GITHUB_REPOSITORY", "GITHUB_SHA", "GH_TOKEN")
        )
        for key in required:
            if not env.get(key):
                raise UsageError(f"{key} is not set")
        repo = env["GITHUB_REPOSITORY"]
        if not REPO_RE.fullmatch(repo):
            raise UsageError(f"invalid GITHUB_REPOSITORY {repo!r}")
        if event == "merge_group":
            commit_sha = env["GITHUB_SHA"]
            if not SHA_RE.fullmatch(commit_sha):
                raise UsageError(f"invalid GITHUB_SHA {commit_sha!r}")
            pr_event = None
        else:
            pr_event = read_pull_request_event(env)
            commit_sha = None
    except UsageError as error:
        return emit_error("usage", str(error), out)

    try:
        if event == "merge_group":
            rc, stdout, _ = git_runner(["rev-list", "--parents", "-n", "1", commit_sha])
            if rc != 0:
                raise GitError(f"git rev-list failed for {commit_sha}")
            tokens = stdout.decode("ascii", "replace").strip().split()
            if len(tokens) != 3 or tokens[0] != commit_sha:
                return emit_rejection(
                    [("binding-parents", f"merge commit {commit_sha} does not have exactly 2 local parents")],
                    out,
                )
            local_p1, local_p2 = tokens[1], tokens[2]
            diff_base, diff_target = local_p1, commit_sha
        else:
            pr_number, pr_head, base_ref, base_sha = pr_event
            local_head = git_rev_parse(git_runner, "HEAD")
            if local_head != pr_head:
                raise GitError(f"local HEAD {local_head} does not match pull_request.head.sha {pr_head}")
            base_candidate = base_sha
            if base_ref == "main" and git_rev_parse(git_runner, "refs/remotes/origin/main") is not None:
                base_candidate = "refs/remotes/origin/main"
            rc, stdout, _ = git_runner(["merge-base", base_candidate, pr_head])
            if rc != 0:
                raise GitError(f"git merge-base failed for {base_candidate} and {pr_head}")
            diff_base = stdout.decode("ascii", "replace").strip()
            if not SHA_RE.fullmatch(diff_base):
                raise GitError("git merge-base returned invalid SHA")
            diff_target = pr_head

        changed_paths, invalid_paths = git_diff_paths(git_runner, diff_base, diff_target)
    except GitError as error:
        return emit_error("error", str(error), out)

    findings = [("invalid-diff-path", detail) for detail in invalid_paths]
    if findings:
        return emit_rejection(findings, out)

    admitted_paths = [p for p in changed_paths if classify_path(p) in ADMITTED_CLASSES]
    if not admitted_paths:
        out(f"{PREFIX}PASS no admitted gated paths changed")
        return 0

    if get is None or post is None:
        t_get, t_post = make_transport(env)
        get = get or t_get
        post = post or t_post

    try:
        if event == "merge_group":
            commit = read_object(get, f"/repos/{repo}/commits/{commit_sha}")
            parents = commit.get("parents")
            if not isinstance(parents, list) or len(parents) != 2:
                return emit_rejection(
                    [("binding-parents", f"commit {commit_sha} does not have exactly 2 parents on GitHub")],
                    out,
                )
            api_p1 = parents[0].get("sha") if isinstance(parents[0], dict) else None
            api_p2 = parents[1].get("sha") if isinstance(parents[1], dict) else None
            if not isinstance(api_p1, str) or not SHA_RE.fullmatch(api_p1) or not isinstance(api_p2, str) or not SHA_RE.fullmatch(api_p2):
                raise ApiError(f"/repos/{repo}/commits/{commit_sha}")
            if [api_p1, api_p2] != [local_p1, local_p2]:
                return emit_rejection(
                    [("binding-parents", f"commit {commit_sha} local parents disagree with GitHub API")],
                    out,
                )
            pulls = read_list_single(get, f"/repos/{repo}/commits/{api_p2}/pulls?per_page={PAGE_SIZE}")
            matches = [
                pull
                for pull in pulls
                if pull.get("state") == "open"
                and isinstance(pull.get("head"), dict)
                and pull["head"].get("sha") == api_p2
                and isinstance(pull.get("base"), dict)
                and pull["base"].get("ref") == "main"
            ]
            if len(matches) != 1 or isinstance(matches[0].get("number"), bool) or not isinstance(matches[0].get("number"), int):
                return emit_rejection(
                    [("binding-pull-request", f"commit {api_p2} does not bind to exactly one open PR targeting main")],
                    out,
                )
            pr_number = matches[0]["number"]

        pr_obj = read_object(get, f"/repos/{repo}/pulls/{pr_number}")
        pr_body = pr_obj.get("body")
        raw_labels = pr_obj.get("labels")
        if not isinstance(raw_labels, list):
            raise ApiError(f"/repos/{repo}/pulls/{pr_number}")
        pr_labels = {
            label["name"]
            for label in raw_labels
            if isinstance(label, dict) and isinstance(label.get("name"), str)
        }

        plan_info, link_err = extract_plan_link(pr_body, repo)
        if link_err is not None:
            findings.append(("plan-link-missing", link_err))
            return emit_rejection(findings, out)
        plan_sha, plan_path, plan_issue, linked_comment_ids = plan_info

        auth_err = verify_issue_authorization(get, repo, plan_issue)
        if auth_err is not None:
            findings.append(("issue-not-authorized", auth_err))

        all_comments = read_list_all(get, f"/repos/{repo}/issues/{plan_issue}/comments")
        trusted_comments = sorted(
            [c for c in all_comments if is_trusted_non_codex(c)],
            key=comment_sort_key,
        )

        plan_text, plan_err_code, plan_err_detail = verify_plan_comment_and_file(
            get, repo, plan_issue, plan_path, plan_sha, linked_comment_ids, trusted_comments, all_comments
        )
        if plan_err_code is not None:
            findings.append((plan_err_code, plan_err_detail))
        else:
            allowed_paths, rl_err = parse_reading_list(plan_text)
            if rl_err is not None:
                findings.append(("plan-reading-list-invalid", rl_err))
            else:
                linked_plan_comment = next(
                    c for c in trusted_comments if c["id"] in linked_comment_ids and is_plan_comment(c)
                )
                approval_route, approval_err = verify_plan_approval(
                    get,
                    repo,
                    plan_issue,
                    linked_plan_comment["id"],
                    plan_path,
                    plan_sha,
                    plan_text,
                    allowed_paths,
                    pr_labels,
                    trusted_comments,
                )
                if approval_route is None:
                    findings.append(("plan-not-approved", approval_err))
                for path in changed_paths:
                    if path not in allowed_paths:
                        findings.append((
                            "out-of-plan-scope",
                            f"{path} ({classify_path(path)}) not in approved plan reading-list",
                        ))

        check_commit_trailers(get, repo, pr_number, findings)

        if event == "merge_group":
            check_codex_reviews(get, post, env, repo, findings)
    except ApiError as error:
        findings.append(("api-error", str(error)))
        return emit_rejection(findings, out)

    if findings:
        return emit_rejection(findings, out)

    if event == "pull_request":
        out(f"{PREFIX}info codex-review deferred to merge_group")
    out(
        f"{PREFIX}PASS pr={pr_number} issue={plan_issue} plan={plan_sha} "
        f"approval={approval_route} files={len(changed_paths)}"
    )
    return 0


def main(argv=None):
    return run(dict(os.environ), list(sys.argv[1:] if argv is None else argv))


if __name__ == "__main__":
    sys.exit(main())
