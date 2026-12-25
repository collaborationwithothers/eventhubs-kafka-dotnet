#!/usr/bin/env python3
"""Print a cold review's starting rule set, bounded governance greps, and pin counts.

A reviewing subagent re-sends its whole context on every tool call, so fetching
rubric rows, origin/main rule documents, governance read-set greps, and file
pins one call at a time multiplies token use (#948). This read-only helper
prints those starting inputs in one call using only the Python standard library,
bounds rubric documents and governance greps with a combined byte budget, emits
one pin-count row per touched file by kind, and warns when output exceeds
30000 bytes. Linked plan output is not emitted. Contract: E1 to E4 of
items/948/plan-review-reading-bound-pins.md (Revision 7) on branch
antigravity/948-plan, approved in Approval 7960635114.

It also prints the decision records that the review must read, as
adr-reading.py from --main-rev lists them for the same revisions.
"""

import argparse
import fnmatch
import os
from pathlib import Path
import posixpath
import re
import subprocess
import sys
import tempfile


PREFIX = "review-reading: error: "
MAX_LINES_LIMIT = 10000
DEFAULT_MAX_LINES = 200
MIN_MAX_BYTES = 1000
MAX_MAX_BYTES = 1000000
DEFAULT_MAX_BYTES = 25000
OUTPUT_CEILING_BYTES = 30000
MAX_FALLBACK_HEADINGS = 50
MAX_GREP_LINE_CHARS = 160
DEFAULT_MAIN_REV = "origin/main"
GREP_SCOPE = ("docs/agents", ".agents/skills", ".claude", ".codex")
HEADING_RE = re.compile(r"^(#{2,3})[ \t]+(.+?)[ \t]*#*[ \t]*$")
FALLBACK_HEADING_RE = re.compile(r"^(#{1,3})[ \t]+(.+?)[ \t]*#*[ \t]*$")
DOC_SECTION_PREFIX_RE = re.compile(r"^\d+\t")
GREP_TRUNC_RE = re.compile(r"^\.\.\. truncated (\d+) lines$")
HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
FENCES = ("```", "~~~")
SIMPLE_ESCAPES = {
    "a": 0x07,
    "b": 0x08,
    "f": 0x0C,
    "n": 0x0A,
    "r": 0x0D,
    "t": 0x09,
    "v": 0x0B,
    "\\": 0x5C,
    '"': 0x22,
}

EPILOG = """\
Exit codes:
  0  success (including warnings for absent origin/main files, absent pin targets,
     git grep exit >=2, or output exceeding 30000 bytes)
  1  --diff is empty or contains no "diff --git" file header
  2  usage error, --max-lines or --max-bytes out of range, missing/conflicting
     --reviewed/--staged, or unresolvable ref
  3  not inside a git working tree, unreadable/non-UTF-8 --diff, or unexpected
     git command failure while resolving required repository state
"""


class Failure(Exception):
    def __init__(self, code, text):
        super().__init__(text)
        self.code = code


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Failure(2, message)


def parse_args(argv):
    parser = Parser(
        prog="review-reading.py",
        description="Batch starting reads for a cold review of a frozen unified diff.",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        allow_abbrev=False,
    )
    parser.add_argument("--diff", required=True, metavar="DIFF_FILE", help="path to a UTF-8 unified diff file")
    parser.add_argument("--comparison", required=True, metavar="REV", help="git revision of the comparison base")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--reviewed", metavar="REV", help="git revision of the reviewed commit")
    mode.add_argument("--staged", action="store_true", help="review the staged index instead of a commit")
    parser.add_argument("--main-rev", default=DEFAULT_MAIN_REV, metavar="REV", help=f"authoritative rules revision (default: {DEFAULT_MAIN_REV})")
    parser.add_argument(
        "--max-lines", type=int, default=DEFAULT_MAX_LINES, metavar="N",
        help=f"max lines per governance git grep command, 1 to {MAX_LINES_LIMIT} (default: {DEFAULT_MAX_LINES})",
    )
    parser.add_argument(
        "--max-bytes", type=int, default=DEFAULT_MAX_BYTES, metavar="N",
        help=f"combined byte budget across rubric documents and governance git grep, {MIN_MAX_BYTES} to {MAX_MAX_BYTES} (default: {DEFAULT_MAX_BYTES})",
    )
    args = parser.parse_args(argv)
    if not 1 <= args.max_lines <= MAX_LINES_LIMIT:
        raise Failure(2, f"--max-lines must be 1 to {MAX_LINES_LIMIT}")
    if not MIN_MAX_BYTES <= args.max_bytes <= MAX_MAX_BYTES:
        raise Failure(2, f"--max-bytes must be {MIN_MAX_BYTES} to {MAX_MAX_BYTES}")
    return args


def git(args, root=None):
    return subprocess.run(["git", *args], cwd=root, capture_output=True)


def commit_id(root, rev):
    found = git(["rev-parse", "--verify", "--quiet", "--end-of-options", f"{rev}^{{commit}}"], root)
    if found.returncode != 0:
        return None
    return found.stdout.decode("ascii").strip()


def blob_exists(root, spec):
    checked = git(["cat-file", "-t", "--end-of-options", spec], root)
    return checked.returncode == 0 and checked.stdout.strip() == b"blob"


def read_blob(root, spec):
    """Return decoded UTF-8 text if spec is a blob, else None."""
    if not blob_exists(root, spec):
        return None
    shown = git(["show", "--end-of-options", spec], root)
    if shown.returncode != 0:
        return None
    return shown.stdout.decode("utf-8", "replace")


def read_diff_file(path_text):
    try:
        raw = Path(path_text).read_bytes()
    except OSError as exc:
        raise Failure(3, f"cannot read --diff {path_text}: {exc}") from None
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        raise Failure(3, f"--diff is not valid UTF-8: {path_text}") from None


def decode_c_quoted(text, start):
    """Decode a git C-quoted path starting at text[start] == '\"'.

    Returns (decoded_path, index_after_closing_quote).
    """
    out = bytearray()
    i = start + 1
    length = len(text)
    while i < length:
        ch = text[i]
        if ch == '"':
            return out.decode("utf-8", "surrogateescape"), i + 1
        if ch == "\\" and i + 1 < length:
            nxt = text[i + 1]
            if nxt in "01234567" and i + 3 < length and all(c in "01234567" for c in text[i + 1:i + 4]):
                out.append(int(text[i + 1:i + 4], 8))
                i += 4
                continue
            if nxt in SIMPLE_ESCAPES:
                out.append(SIMPLE_ESCAPES[nxt])
                i += 2
                continue
            out.extend(nxt.encode("utf-8", "surrogateescape"))
            i += 2
            continue
        out.extend(ch.encode("utf-8", "surrogateescape"))
        i += 1
    return out.decode("utf-8", "surrogateescape"), length


def strip_diff_prefix(path, prefix):
    if path == "/dev/null":
        return None
    if path.startswith(prefix):
        return path[len(prefix):]
    return path


def parse_diff_git_header(line):
    """Parse 'diff --git <old> <new>' into (old_path, new_path) without a/ b/ prefixes."""
    rest = line[len("diff --git "):]
    if rest.startswith('"'):
        old_raw, idx = decode_c_quoted(rest, 0)
        rest_after = rest[idx:].lstrip(" ")
        if rest_after.startswith('"'):
            new_raw, _ = decode_c_quoted(rest_after, 0)
        else:
            new_raw = rest_after
    else:
        # Handle unquoted identical paths that may contain spaces ("a/x y b/x y").
        if rest.startswith("a/"):
            split_at = None
            length = len(rest)
            if length % 2 == 1 and rest[length // 2] == " ":
                left = rest[:length // 2]
                right = rest[length // 2 + 1:]
                if left.startswith("a/") and right.startswith("b/") and left[2:] == right[2:]:
                    split_at = length // 2
            if split_at is not None:
                old_raw, new_raw = rest[:split_at], rest[split_at + 1:]
            else:
                marker = rest.find(" b/")
                if marker != -1:
                    old_raw = rest[:marker]
                    rest_after = rest[marker + 1:]
                    if rest_after.startswith('"'):
                        new_raw, _ = decode_c_quoted(rest_after, 0)
                    else:
                        new_raw = rest_after
                else:
                    parts = rest.split(" ", 1)
                    old_raw = parts[0]
                    new_raw = parts[1] if len(parts) > 1 else parts[0]
        else:
            parts = rest.split(" ", 1)
            old_raw = parts[0]
            new_raw = parts[1] if len(parts) > 1 else parts[0]
    return strip_diff_prefix(old_raw, "a/"), strip_diff_prefix(new_raw, "b/")


def parse_header_path(value, prefix):
    value = value.rstrip("\r\n")
    if value.startswith('"'):
        decoded, _ = decode_c_quoted(value, 0)
        return strip_diff_prefix(decoded, prefix)
    # Strip optional trailing tab metadata (e.g. timestamps).
    value = value.split("\t", 1)[0]
    return strip_diff_prefix(value, prefix)


def parse_diff(diff_text):
    """Parse diff headers and hunk line numbers.

    Returns (touched_paths, hunks_by_file) where hunks_by_file maps each
    repo-relative path to {'old': set[int], 'new': set[int]}.
    """
    lines = diff_text.splitlines()
    blocks = []
    current = None
    for line in lines:
        if line.startswith("diff --git "):
            current = [line]
            blocks.append(current)
        elif current is not None:
            current.append(line)

    if not blocks:
        raise Failure(1, "--diff contains no 'diff --git' header")

    touched = set()
    hunks = {}

    for block in blocks:
        old_path, new_path = parse_diff_git_header(block[0])
        in_hunk = False
        old_cur = new_cur = 0
        old_start = new_start = 0
        old_count = new_count = 0
        hunk_had_body = False
        hunk_old = set()
        hunk_new = set()

        def flush_hunk():
            nonlocal hunk_had_body
            if not in_hunk:
                return
            if not hunk_had_body:
                for n in range(old_start, old_start + old_count):
                    hunk_old.add(n)
                for n in range(new_start, new_start + new_count):
                    hunk_new.add(n)
            hunk_had_body = False

        for line in block[1:]:
            if line.startswith("@@ "):
                flush_hunk()
                match = HUNK_RE.match(line)
                if match:
                    in_hunk = True
                    old_start = int(match.group(1))
                    old_count = int(match.group(2)) if match.group(2) is not None else 1
                    new_start = int(match.group(3))
                    new_count = int(match.group(4)) if match.group(4) is not None else 1
                    old_cur = old_start
                    new_cur = new_start
                    hunk_had_body = False
                continue
            if not in_hunk:
                if line.startswith("rename from "):
                    old_path = parse_header_path(line[len("rename from "):], "")
                elif line.startswith("rename to "):
                    new_path = parse_header_path(line[len("rename to "):], "")
                elif line.startswith("--- "):
                    old_path = parse_header_path(line[len("--- "):], "a/")
                elif line.startswith("+++ "):
                    new_path = parse_header_path(line[len("+++ "):], "b/")
                continue
            if line.startswith("\\"):
                continue
            if line.startswith("-"):
                hunk_had_body = True
                hunk_old.add(old_cur)
                old_cur += 1
            elif line.startswith("+"):
                hunk_had_body = True
                hunk_new.add(new_cur)
                new_cur += 1
            elif line.startswith(" "):
                hunk_had_body = True
                old_cur += 1
                new_cur += 1

        flush_hunk()

        for path in (old_path, new_path):
            if path:
                touched.add(path)
                entry = hunks.setdefault(path, {"old": set(), "new": set()})
                if path == old_path:
                    entry["old"].update(hunk_old)
                if path == new_path:
                    entry["new"].update(hunk_new)

    if not touched:
        raise Failure(1, "--diff contains no touched repository paths")
    return sorted(touched), hunks


# Rule documents a governance diff reads in full, in print order.
GOVERNANCE_FULL_READS = ("CLAUDE.md", "docs/agents/claude-operations.md")


def match_rubric(touched):
    """Return ordered list of (row_id, detail_note) matching E4."""
    rows = [("anything", "AGENTS.md, docs/agents/session-rules.md, and docs/agents/pull-requests.md are in cold-review startup reads")]
    has_governance = any(
        p in ("AGENTS.md", "CLAUDE.md")
        or p.startswith(("docs/agents/", ".agents/skills/", ".claude/", ".codex/"))
        for p in touched
    )
    if has_governance:
        rows.append(("governance", "prints CLAUDE.md and docs/agents/claude-operations.md from --main-rev and runs E5 governance read set"))
    if any(p.startswith("items/") for p in touched):
        rows.append(("items", "prints factory planning/control/implementation sections and plan-pr Plan rules"))
    if any(p.startswith("docs/engineering/") for p in touched):
        rows.append(("docs/engineering", "prints each changed document"))
    dotnet_props = any(fnmatch.fnmatchcase(posixpath.basename(p), "Directory.*.props") for p in touched)
    if any(p.endswith((".cs", ".csproj", ".sln", ".slnx")) for p in touched) or dotnet_props:
        note = "prints docs/engineering/dotnet.md and ADR summary"
        if dotnet_props:
            note += "; check .agents/skills/repo-review/SKILL.md \"Prose retirement\" manually if an analyzer rule is added or widened"
        rows.append(("dotnet", note))
    if any(p.endswith((".tf", ".tfvars", ".tftest.hcl")) for p in touched):
        rows.append(("terraform", "prints docs/engineering/terraform.md, docs/adr/ADR-011.md, and ADR summary"))
    if any(p.startswith(("scenarios/", "results/")) for p in touched):
        rows.append(("scenarios", "AGENTS.md verdict integrity applies; prints ADR summary"))
    if any(p.startswith(".github/workflows/") for p in touched):
        rows.append(("workflows", "AGENTS.md hard safety rules 8 and 9 apply; prints ADR summary"))
    if any(p.startswith(("charts/", "infra/scripts/", "scripts/")) for p in touched):
        rows.append(("scripts", "prints ADR summary"))
    if any(p.startswith("docs/adr/") for p in touched):
        rows.append(("adr", "prints docs/blueprint.md section 4. Key decisions; changed ADR files are reviewed in diff"))
    if any(
        (p.startswith("scripts/") and p.endswith((".py", ".mjs")))
        or p.startswith("tests/Parchwell.ArchitectureTests/")
        or p == ".editorconfig"
        for p in touched
    ):
        rows.append(("prose-retirement", "manual check of .agents/skills/repo-review/SKILL.md \"Prose retirement\""))
    return rows


class TrustedHelpers:
    """Extracts and runs sibling helper scripts exclusively from --main-rev."""

    def __init__(self, root, main_sha, tmp_dir):
        self.root = root
        self.main_sha = main_sha
        self.tmp_dir = Path(tmp_dir)
        self.extracted = {}

    def extract(self, script_name):
        if script_name in self.extracted:
            return self.extracted[script_name]
        spec = f"{self.main_sha}:scripts/{script_name}"
        if not blob_exists(self.root, spec):
            self.extracted[script_name] = None
            return None
        shown = git(["show", "--end-of-options", spec], self.root)
        if shown.returncode != 0:
            self.extracted[script_name] = None
            return None
        target = self.tmp_dir / script_name
        target.write_bytes(shown.stdout)
        self.extracted[script_name] = target
        return target

    def run(self, script_name, args):
        helper_path = self.extract(script_name)
        if helper_path is None:
            return subprocess.CompletedProcess(
                args=[script_name],
                returncode=3,
                stdout=b"",
                stderr=f"trusted helper scripts/{script_name} absent at {self.main_sha}\n".encode("utf-8"),
            )
        return subprocess.run(
            [sys.executable, "-I", str(helper_path), *args],
            cwd=self.root,
            capture_output=True,
        )


def first_stderr_line(completed, fallback):
    lines = completed.stderr.splitlines()
    raw = lines[0] if lines else fallback.encode("ascii")
    return raw.decode("utf-8", "replace")


def decision_records(helpers, comp_sha, reviewed_sha, main_sha, warnings):
    """Return the lines of == decision records ==.

    The byte budget does not apply to them: a cut list would hide a record.
    """
    reviewed = ["--reviewed", reviewed_sha] if reviewed_sha else ["--staged"]
    run = helpers.run("adr-reading.py", ["--comparison", comp_sha, *reviewed, "--main-rev", main_sha])
    if run.returncode == 0:
        return run.stdout.decode("utf-8", "surrogateescape").rstrip("\n").split("\n")
    err = first_stderr_line(run, f"adr-reading.py exited {run.returncode}")
    warnings.append(f"adr-reading exited {run.returncode}: {err}")
    return ["read every record in docs/adr/"]


def parse_markdown_sections(text):
    """Map each 1-based line number to its enclosing ## and ### headings.

    Ignores headings inside ``` or ~~~ fences. Returns (line_to_h2, line_to_h3)
    where values are the raw heading text (stripped of '#' prefix and trailing '#'),
    or None for preamble / lines outside a ### subsection.
    """
    fence = None
    cur_h2 = None
    cur_h3 = None
    line_to_h2 = {}
    line_to_h3 = {}
    for lineno, line in enumerate(text.splitlines(), 1):
        stripped = line.lstrip()
        if fence is not None:
            if stripped.startswith(fence):
                fence = None
            line_to_h2[lineno] = cur_h2
            line_to_h3[lineno] = cur_h3
            continue
        matched_fence = next((f for f in FENCES if stripped.startswith(f)), None)
        if matched_fence is not None:
            fence = matched_fence
            line_to_h2[lineno] = cur_h2
            line_to_h3[lineno] = cur_h3
            continue
        match = HEADING_RE.match(line)
        if match:
            level = len(match.group(1))
            heading = match.group(2).strip()
            if level == 2:
                cur_h2 = heading
                cur_h3 = None
            elif level == 3:
                cur_h3 = heading
        line_to_h2[lineno] = cur_h2
        line_to_h3[lineno] = cur_h3
    return line_to_h2, line_to_h3


def cut_heading(heading):
    return heading.split(" (", 1)[0].strip()


def heading_anchor(cut):
    chars = []
    for ch in cut.lower().replace(" ", "-"):
        if ("a" <= ch <= "z") or ("0" <= ch <= "9") or ch == "-":
            chars.append(ch)
    return "#" + "".join(chars)


def skill_or_agent_name(path):
    parts = path.split("/")
    if len(parts) >= 4 and parts[0] in (".agents", ".claude", ".codex") and parts[1] == "skills":
        return parts[2]
    if len(parts) >= 3 and parts[0] in (".claude", ".codex") and parts[1] == "agents":
        return posixpath.splitext(parts[-1])[0]
    return None


def format_grep_cmd(key, ignore_case, rev_arg):
    parts = ["git", "grep", "-n", "-F"]
    if ignore_case:
        parts.append("-i")
    shown_key = key
    if any(ch.isspace() for ch in key) and not (key.startswith('"') and key.endswith('"')):
        shown_key = f'"{key}"'
    parts.extend(["-e", shown_key, rev_arg, "--", *GREP_SCOPE])
    return " ".join(parts)


class DocCollector:
    """Collects deduplicated document/section/index/list blocks for == rubric documents ==."""

    def __init__(self, root, main_sha, reviewed_sha, staged, warnings, helpers):
        self.root = root
        self.main_sha = main_sha
        self.reviewed_sha = reviewed_sha
        self.staged = staged
        self.warnings = warnings
        self.helpers = helpers
        self.seen = set()
        self.blocks = []

    def reviewed_label(self):
        return "staged index" if self.staged else self.reviewed_sha

    def reviewed_spec(self, path):
        return f":{path}" if self.staged else f"{self.reviewed_sha}:{path}"

    def add_full_file(self, path, fallback_reason=None):
        key = ("full", path)
        if key in self.seen:
            return
        main_spec = f"{self.main_sha}:{path}"
        text = read_blob(self.root, main_spec)
        if text is not None:
            self.seen.add(key)
            if fallback_reason:
                self.warnings.append(fallback_reason)
            self.blocks.append(f"--- {path} ({self.main_sha}) ---\n{text.rstrip()}")
            return
        rev_spec = self.reviewed_spec(path)
        rev_text = read_blob(self.root, rev_spec)
        if rev_text is not None:
            self.seen.add(key)
            self.warnings.append(
                f"{path}: absent at {self.main_sha}; falling back to {self.reviewed_label()} "
                '(.agents/skills/repo-review/SKILL.md "Steps" step 2)'
            )
            self.blocks.append(f"--- {path} ({self.reviewed_label()}) ---\n{rev_text.rstrip()}")
            return
        self.warnings.append(f"{path}: absent at {self.main_sha} and {self.reviewed_label()}")

    def add_section(self, path, heading, full_file_on_missing_heading=False):
        key = ("section", path, heading)
        if key in self.seen or ("full", path) in self.seen:
            return
        main_spec = f"{self.main_sha}:{path}"
        if not blob_exists(self.root, main_spec):
            # File absent at --main-rev: fall back to reviewed revision or staged index only.
            self.add_full_file(path)
            return
        run = self.helpers.run(
            "doc-section.py", [f"--heading={heading}", f"--rev={self.main_sha}", "--", path]
        )
        if run.returncode == 0:
            self.seen.add(key)
            self.blocks.append(run.stdout.decode("utf-8", "replace").rstrip())
            return
        if full_file_on_missing_heading:
            self.add_full_file(
                path,
                fallback_reason=(
                    f"{path}: section {heading!r} cannot be located at {self.main_sha}; "
                    f"printing full file from {self.main_sha} "
                    '(.agents/skills/repo-review/SKILL.md "Governance read set")'
                ),
            )
            return
        err = first_stderr_line(run, f"doc-section.py exited {run.returncode}")
        self.warnings.append(f"{path}: section {heading!r} not printed from {self.main_sha}: {err}")

    def add_adr_index(self):
        self.add_section("docs/blueprint.md", "4. Key decisions")

    def add_adr_summary(self):
        self.add_adr_index()
        key = ("adr-list", self.main_sha)
        if key in self.seen:
            return
        listed = git(["ls-tree", "-r", "--name-only", "-z", "--full-tree", self.main_sha, "--", "docs/adr"], self.root)
        if listed.returncode != 0:
            self.warnings.append(f"docs/adr: git ls-tree failed at {self.main_sha}")
            return
        paths = sorted(
            item.decode("utf-8", "surrogateescape")
            for item in listed.stdout.split(b"\0")
            if item
        )
        adr_files = [p for p in paths if posixpath.basename(p).startswith("ADR-") and p.endswith(".md")]
        self.seen.add(key)
        body = "\n".join(adr_files) if adr_files else "(none)"
        self.blocks.append(f"--- docs/adr/ADR-*.md list ({self.main_sha}) ---\n{body}")


def build_governance_read_set(root, touched, hunks, comp_sha, reviewed_sha, staged, main_sha, max_lines, docs, warnings):
    """Run E5: print touched governance docs/sections and execute git grep searches."""
    grep_keys = []
    seen_keys = set()

    def add_key(key, ignore_case=False):
        token = (key, ignore_case)
        if token not in seen_keys:
            seen_keys.add(token)
            grep_keys.append(token)

    def rev_spec(path):
        return f":{path}" if staged else f"{reviewed_sha}:{path}"

    for path in touched:
        is_gov_md = path in ("AGENTS.md", "CLAUDE.md") or (path.startswith("docs/agents/") and path.endswith(".md"))
        if is_gov_md:
            entry = hunks.get(path, {"old": set(), "new": set()})
            touched_h2 = []
            touched_h3 = []
            preamble_touched = False

            def collect_headings(text, line_numbers):
                nonlocal preamble_touched
                if not text or not line_numbers:
                    return
                l2h2, l2h3 = parse_markdown_sections(text)
                for lineno in sorted(line_numbers):
                    h2 = l2h2.get(lineno)
                    h3 = l2h3.get(lineno)
                    if h2 is None:
                        preamble_touched = True
                    elif h2 not in touched_h2:
                        touched_h2.append(h2)
                    if h3 is not None and h3 not in touched_h3:
                        touched_h3.append(h3)

            if entry["old"]:
                old_text = read_blob(root, f"{comp_sha}:{path}")
                collect_headings(old_text, entry["old"])
            if entry["new"]:
                new_text = read_blob(root, rev_spec(path))
                collect_headings(new_text, entry["new"])

            if path.startswith("docs/agents/"):
                if touched_h2:
                    for h2 in touched_h2:
                        docs.add_section(path, h2, full_file_on_missing_heading=True)
                if preamble_touched:
                    if blob_exists(root, f"{main_sha}:{path}"):
                        docs.add_full_file(
                            path,
                            fallback_reason=(
                                f"{path}: preamble touched; printing full file from {main_sha} "
                                '(.agents/skills/repo-review/SKILL.md "Governance read set")'
                            ),
                        )
                    else:
                        docs.add_full_file(path)

            # Search keys per .agents/skills/repo-review/SKILL.md "Governance read set" (preambles have none).
            for heading in touched_h2 + touched_h3:
                cut = cut_heading(heading)
                if not cut:
                    continue
                add_key(f'"{cut}"', False)
                anchor = heading_anchor(cut)
                if len(anchor) > 1:
                    add_key(anchor, False)
                if path == "AGENTS.md" and cut == "Hard safety rules":
                    add_key("safety rule", True)
                if path in ("docs/agents/pull-requests.md", "docs/agents/session-rules.md") and cut == "Rules":
                    add_key('"Before opening a pull request"', False)

        elif path.startswith((".agents/skills/", ".claude/", ".codex/")):
            docs.add_full_file(path)
            add_key(path, False)
            name = skill_or_agent_name(path)
            if name:
                add_key(name, False)

    grep_blocks = []
    grep_commands = 0
    rev_targets = [main_sha, "--cached" if staged else reviewed_sha]
    for key, ignore_case in grep_keys:
        for rev_arg in rev_targets:
            cmd = ["git", "grep", "-n", "-F"]
            if ignore_case:
                cmd.append("-i")
            cmd.extend(["-e", key, rev_arg, "--", *GREP_SCOPE])
            shown_cmd = format_grep_cmd(key, ignore_case, rev_arg)
            grep_commands += 1
            run = subprocess.run(cmd, cwd=root, capture_output=True)
            if run.returncode == 0:
                raw_lines = run.stdout.decode("utf-8", "replace").splitlines()
                total = len(raw_lines)
                emitted = raw_lines[:max_lines]
                block = [shown_cmd, f"matches: {total}", *emitted]
                if total > max_lines:
                    block.append(f"... truncated {total - max_lines} lines")
                grep_blocks.append("\n".join(block))
            elif run.returncode == 1:
                grep_blocks.append(f"{shown_cmd}\n0 matches")
            else:
                err = first_stderr_line(run, f"git grep exited {run.returncode}")
                grep_blocks.append(f"{shown_cmd}\nerror: {err}")
                warnings.append(
                    f"git grep failed (exit {run.returncode}) for {shown_cmd}: {err}; "
                    '.agents/skills/repo-review/SKILL.md "Governance read set" full read-set fallback applies'
                )
    return grep_blocks, grep_commands


def summarize_pin_output(path, text, main_sha, warnings):
    """Parse pin-search.py rows into one per-file count line split by kind (E2)."""
    hash_count = 0
    path_count = 0
    basename_count = 0
    state = None
    files_part = None
    hits_part = None
    for line in text.splitlines():
        if not line:
            continue
        parts = line.split("\t", 3)
        if len(parts) < 3:
            continue
        kind, loc = parts[1], parts[2]
        if kind == "summary":
            summary_parts = line.split("\t")
            if len(summary_parts) >= 5:
                state = summary_parts[2]
                files_part = summary_parts[3]
                hits_part = summary_parts[4]
                if state == "absent":
                    warnings.append(f"{path}: absent at {main_sha} (pin-search reported absent)")
            continue
        if loc == "truncated":
            if len(parts) < 4:
                continue
            try:
                count = int(parts[3])
            except ValueError:
                warnings.append(f"{path}: pin-search emitted invalid truncated count for {kind}: {parts[3]!r}")
                return None
        else:
            count = 1
        if kind in ("sha256", "git-blob"):
            hash_count += count
        elif kind == "path":
            path_count += count
        elif kind == "basename":
            basename_count += count
    if state is None:
        warnings.append(f"{path}: pin-search emitted no summary row")
        return None
    return f"{path}\t{state}\thash {hash_count}\tpath {path_count}\tbasename {basename_count}\t{files_part}\t{hits_part}"


def heading_fallback(block, block_bytes, remaining):
    """Build an E3.1 heading-list fallback for a rubric document block."""
    block_lines = block.splitlines()
    header = block_lines[0] if block_lines else ""
    fence = None
    headings = []
    for raw_line in block_lines[1:]:
        content = DOC_SECTION_PREFIX_RE.sub("", raw_line, count=1)
        stripped = content.lstrip()
        if fence is not None:
            if stripped.startswith(fence):
                fence = None
            continue
        matched_fence = next((f for f in FENCES if stripped.startswith(f)), None)
        if matched_fence is not None:
            fence = matched_fence
            continue
        match = FALLBACK_HEADING_RE.match(content)
        if match:
            headings.append(f"  {match.group(1)} {match.group(2).strip()}")
    fallback_lines = [header]
    if headings:
        fallback_lines.extend(headings[:MAX_FALLBACK_HEADINGS])
        if len(headings) > MAX_FALLBACK_HEADINGS:
            fallback_lines.append(f"  ... truncated {len(headings) - MAX_FALLBACK_HEADINGS} headings")
    else:
        fallback_lines.append("  (no headings)")
    fallback_lines.append(
        f"  [omitted: {block_bytes} bytes exceeds remaining --max-bytes budget ({remaining} bytes left); read directly if needed]"
    )
    return "\n".join(fallback_lines)


def bound_rubric_docs(blocks, remaining):
    """Apply E3.1 byte budgeting to == rubric documents == blocks."""
    emitted = []
    for block in blocks:
        block_bytes = len(block.encode("utf-8")) + 1
        if block_bytes <= remaining:
            emitted.append(block)
            remaining -= block_bytes
        else:
            fallback = heading_fallback(block, block_bytes, remaining)
            emitted.append(fallback)
            remaining = max(0, remaining - (len(fallback.encode("utf-8")) + 1))
    return emitted, remaining


def bound_grep_blocks(grep_blocks, remaining):
    """Apply E3.2 line clipping and byte budgeting to == governance grep == blocks."""
    bounded = []
    for block in grep_blocks:
        block_lines = block.splitlines()
        header_lines = block_lines[:2]
        body_lines = block_lines[2:]
        out_lines = list(header_lines)
        for header_line in header_lines:
            remaining = max(0, remaining - (len(header_line.encode("utf-8")) + 1))
        tail_trunc = 0
        if body_lines:
            trunc_match = GREP_TRUNC_RE.match(body_lines[-1])
            if trunc_match:
                tail_trunc = int(trunc_match.group(1))
                body_lines = body_lines[:-1]
        clipped = [
            line[:MAX_GREP_LINE_CHARS - 3] + "..." if len(line) > MAX_GREP_LINE_CHARS else line
            for line in body_lines
        ]
        exhausted = False
        for idx, line in enumerate(clipped):
            line_bytes = len(line.encode("utf-8")) + 1
            if line_bytes <= remaining:
                out_lines.append(line)
                remaining -= line_bytes
            else:
                remaining = 0
                omitted = (len(clipped) - idx) + tail_trunc
                out_lines.append(f"... truncated {omitted} lines (--max-bytes budget)")
                exhausted = True
                break
        if not exhausted and tail_trunc > 0:
            trailer = f"... truncated {tail_trunc} lines"
            out_lines.append(trailer)
            remaining = max(0, remaining - (len(trailer.encode("utf-8")) + 1))
        bounded.append("\n".join(out_lines))
    return bounded


def render(args):
    top = git(["rev-parse", "--show-toplevel"])
    if top.returncode != 0:
        raise Failure(3, "not inside a git working tree")
    root = os.fsdecode(top.stdout.rstrip(b"\n"))

    comp_sha = commit_id(root, args.comparison)
    if comp_sha is None:
        raise Failure(2, f"--comparison does not name a commit: {args.comparison}")
    reviewed_sha = None
    if not args.staged:
        reviewed_sha = commit_id(root, args.reviewed)
        if reviewed_sha is None:
            raise Failure(2, f"--reviewed does not name a commit: {args.reviewed}")
    main_sha = commit_id(root, args.main_rev)
    if main_sha is None:
        raise Failure(2, f"--main-rev does not name a commit: {args.main_rev}")

    diff_text = read_diff_file(args.diff)
    if not diff_text.strip():
        raise Failure(1, "--diff is empty")
    touched, hunks = parse_diff(diff_text)

    rubric = match_rubric(touched)
    row_ids = [row_id for row_id, _ in rubric]
    warnings = []
    with tempfile.TemporaryDirectory(prefix="review-reading-helpers-") as tmp_dir:
        helpers = TrustedHelpers(root, main_sha, tmp_dir)
        docs = DocCollector(root, main_sha, reviewed_sha, args.staged, warnings, helpers)

        if "governance" in row_ids:
            for path in GOVERNANCE_FULL_READS:
                docs.add_full_file(path)
        if "items" in row_ids:
            for heading in ("Outcome responsibility", "Authority reads", "Decision log", "Item lifecycle"):
                docs.add_section("docs/agents/factory.md", heading)
            docs.add_full_file("docs/agents/factory-planning.md")
            docs.add_section("docs/agents/factory-control.md", "Engineering choices")
            docs.add_section("docs/agents/factory-implementation.md", "Standing approval")
            docs.add_section(".agents/skills/plan-pr/SKILL.md", "Plan rules")
        if "docs/engineering" in row_ids:
            for path in touched:
                if path.startswith("docs/engineering/"):
                    docs.add_full_file(path)
        if "dotnet" in row_ids:
            docs.add_full_file("docs/engineering/dotnet.md")
            docs.add_adr_summary()
        if "terraform" in row_ids:
            docs.add_full_file("docs/engineering/terraform.md")
            docs.add_full_file("docs/adr/ADR-011.md")
            docs.add_adr_summary()
        if "scenarios" in row_ids or "workflows" in row_ids or "scripts" in row_ids:
            docs.add_adr_summary()
        if "adr" in row_ids:
            docs.add_adr_index()

        grep_blocks = []
        grep_commands = 0
        if "governance" in row_ids:
            grep_blocks, grep_commands = build_governance_read_set(
                root, touched, hunks, comp_sha, reviewed_sha, args.staged, main_sha, args.max_lines, docs, warnings
            )

        records = decision_records(helpers, comp_sha, reviewed_sha, main_sha, warnings)

        pin_outputs = []
        for path in touched:
            run = helpers.run("pin-search.py", [f"--rev={main_sha}", "--max-lines=1", "--", path])
            if run.returncode == 0:
                text = run.stdout.decode("utf-8", "replace").rstrip("\n")
                row = summarize_pin_output(path, text, main_sha, warnings)
                if row is not None:
                    pin_outputs.append(row)
            else:
                err = first_stderr_line(run, f"pin-search.py exited {run.returncode}")
                warnings.append(f"{path}: pin-search exited {run.returncode}: {err}")

    bounded_docs, remaining = bound_rubric_docs(docs.blocks, args.max_bytes)
    bounded_grep = bound_grep_blocks(grep_blocks, remaining) if "governance" in row_ids else []

    reviewed_header = "staged" if args.staged else reviewed_sha

    def assemble_output():
        lines = [
            f"== review-reading: diff={args.diff}; comparison={comp_sha}; reviewed={reviewed_header}; main={main_sha} ==",
            "== touched files ==",
            *touched,
            "== rubric matches ==",
            *(f"{row_id}\t{note}" for row_id, note in rubric),
            "== rubric documents ==",
            *bounded_docs,
            "== decision records ==",
            *records,
        ]
        if "governance" in row_ids:
            lines.append("== governance grep ==")
            lines.extend(bounded_grep)
        lines.append("== pins ==")
        lines.extend(pin_outputs)
        lines.append("== warnings ==")
        lines.extend(warnings)
        summary = (
            f"touched {len(touched)}\trubric_rows {len(rubric)}\tdocuments {len(docs.blocks)}\t"
            f"grep_commands {grep_commands}\tpins {len(touched)}\twarnings {len(warnings)}"
        )
        lines.append("== summary ==")
        lines.append(summary)
        return ("\n".join(lines) + "\n").encode("utf-8", "replace")

    output = assemble_output()
    total_bytes = len(output)
    if total_bytes > OUTPUT_CEILING_BYTES:
        warnings.append(
            f"output size {total_bytes} bytes exceeds {OUTPUT_CEILING_BYTES}-byte target ceiling"
        )
        output = assemble_output()
    return output


def main(argv):
    try:
        output = render(parse_args(argv))
    except Failure as failure:
        message = " ".join(str(failure).splitlines())
        sys.stderr.buffer.write(f"{PREFIX}{message}\n".encode("utf-8", "backslashreplace"))
        return failure.code
    sys.stdout.buffer.write(output)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
