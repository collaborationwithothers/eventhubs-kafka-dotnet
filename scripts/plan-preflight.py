#!/usr/bin/env python3
"""Deterministic pre-check validator for contract-grade plans.

Runs all deterministic checks on a committed contract-grade plan before push
or before an AI plan check starts: readable UTF-8 blob, reading-list syntax
and completeness via scripts/plan-reading.py, applicable decision records via
scripts/adr-reading.py --paths-stdin, all 13 canonical ## sections, all 6
plan-check question answers (a)-(f), and strict single-plan documentation
checks via scripts/check-docs.mjs --frail --plan --plan-rev.

Exit codes:
  0  All deterministic checks passed.
  1  One or more plan findings failed.
  2  Operational, environment, or CLI usage error (wins over exit 1).
"""

import argparse
import os
from pathlib import Path
import re
import subprocess
import sys


PREFIX = "plan-preflight: "
HERE = Path(__file__).resolve().parent
RULE_POINTER = 'docs/agents/factory-planning.md "Item lifecycle step 1: Plan and plan check"'
OPENER = "```reading-list"
CLOSER = "```"
BASE_RE = re.compile(r"base ([0-9a-f]{40})")
CHANGE_RE = re.compile(r"change (\S+)")
ADR_ROW_RE = re.compile(r"^docs/adr/ADR-([0-9]{3})\.md\t[^\t]+\t(.*)$")
FENCE_OPEN_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
H1_RE = re.compile(r"^#[ \t]+")
H2_RE = re.compile(r"^##[ \t]+(.+?)(?:[ \t]+#+[ \t]*)?$")
SECTION_NUM_PREFIX_RE = re.compile(r"^\d+[A-Za-z]?\.\s+")
ANSWER_RE = re.compile(r"^(?:[-*]\s+|###\s+)?(?:\*\*)?\(([a-f])\)(?:\*\*)?(?:[:.\s]+(.*))?$")

CANONICAL_SECTIONS = (
    "Goal and authority",
    "Scope",
    "External contracts",
    "Requirements",
    "Invariants and safety rules",
    "Test map",
    "Deployment assumptions",
    "Acceptance commands",
    "Plan-check questions",
    "Sources",
    "Reading list",
    "Open questions for Hari",
    "Stop rule",
)
CANONICAL_BY_KEY = {name.casefold(): name for name in CANONICAL_SECTIONS}

FIX_GUIDANCE = {
    "reading-list-invalid": "fix the single ```reading-list block and its base <40-hex SHA> line so scripts/plan-reading.py exits 0",
    "reading-list-unlisted": "add a change or section entry in the ```reading-list block for each cited tracked repository file",
    "reading-list-unresolved": "fix or remove each malformed, duplicate, or unresolved entry in the ```reading-list block",
    "adr-missing": "read each applicable ADR and cite ADR-<NNN> in the plan body outside the ```reading-list block",
    "missing-section": "add each missing canonical ## section required for a contract-grade plan",
    "duplicate-section": "keep each canonical ## section heading unique in the plan",
    "empty-section": "add concrete non-empty content under each canonical ## section",
    "missing-check-answer": "add answers for all six plan-check questions (a) through (f) under ## Plan-check questions",
    "duplicate-check-answer": "keep each plan-check question label (a) through (f) unique under ## Plan-check questions",
    "empty-check-answer": "provide non-empty answer text for each plan-check question (a) through (f)",
    "docs-check-failed": "fix every documentation formatting, link, identifier, or ordered-list finding reported by scripts/check-docs.mjs",
}


class UsageError(Exception):
    pass


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise UsageError(message)


def parse_args(argv):
    parser = Parser(
        prog="plan-preflight.py",
        description="Run deterministic pre-check validation on a committed contract-grade plan.",
        epilog="Exit codes: 0 pass, 1 plan findings, 2 operational or usage error.",
        allow_abbrev=False,
    )
    parser.add_argument("plan", metavar="PLAN", help="repository-relative path of the plan file")
    parser.add_argument("--plan-rev", required=True, metavar="SHA", help="commit holding the plan file")
    parser.add_argument("--rev", metavar="REV", help="commit against which repo files and ADRs are read (default: base SHA in reading-list)")
    parser.add_argument("--docs-runner", metavar="PATH", help="executable replacing [node, scripts/check-docs.mjs]")
    return parser.parse_args(argv)


def git(args, root=None):
    return subprocess.run(["git", *args], cwd=root, capture_output=True)


def commit_id(root, rev, option):
    found = git(["rev-parse", "--verify", "--quiet", "--end-of-options", f"{rev}^{{commit}}"], root)
    if found.returncode != 0:
        raise UsageError(f"{option} does not name a commit: {rev}")
    return found.stdout.decode("ascii").strip()


def read_plan_blob(root, plan_sha, plan_path):
    if "\0" in plan_path:
        raise UsageError(f"invalid plan path: {plan_path!r}")
    spec = f"{plan_sha}:{plan_path}"
    kind = git(["cat-file", "-t", spec], root)
    if kind.returncode != 0 or kind.stdout.strip() != b"blob":
        raise UsageError(f"plan-unreadable: {plan_path} is not a file at {plan_sha}")
    shown = git(["show", spec], root)
    if shown.returncode != 0:
        raise UsageError(f"plan-unreadable: cannot read {plan_path} at {plan_sha}")
    try:
        return shown.stdout.decode("utf-8")
    except UnicodeDecodeError:
        raise UsageError(f"plan-unreadable: {plan_path} at {plan_sha} is not valid UTF-8") from None


def split_lines(text):
    return [line[:-1] if line.endswith("\r") else line for line in text.split("\n")]


def is_clean_repo_path(path):
    return (
        bool(path)
        and "\0" not in path
        and "\r" not in path
        and not path.startswith("/")
        and not path.endswith("/")
        and "//" not in path
        and "\\" not in path
        and not any(segment in (".", "..") for segment in path.split("/"))
    )


def find_reading_list_block(lines):
    blocks, opened = [], None
    for index, line in enumerate(lines):
        if opened is None and line == OPENER:
            opened = index
        elif opened is not None and line == CLOSER:
            blocks.append((opened, index))
            opened = None
    if len(blocks) != 1:
        return None
    return blocks[0]


def parse_reading_list_entries(lines, opened, closed):
    entries = [(number + 1, lines[number].rstrip()) for number in range(opened + 1, closed)]
    entries = [(number, text) for number, text in entries if text]
    if not entries:
        return None, []
    base = BASE_RE.fullmatch(entries[0][1])
    if base is None:
        return None, []
    return base.group(1), entries[1:]


def parse_plan_reading_tail(stdout_text):
    """Locate tail == unlisted ==, == unresolved ==, == summary == by reverse scan."""
    rows = split_lines(stdout_text)
    if rows and rows[-1] == "":
        rows = rows[:-1]
    summary_idx = None
    for idx in range(len(rows) - 1, -1, -1):
        if rows[idx] == "== summary ==":
            summary_idx = idx
            break
    if summary_idx is None:
        return None
    unresolved_idx = None
    for idx in range(summary_idx - 1, -1, -1):
        if rows[idx] == "== unresolved ==":
            unresolved_idx = idx
            break
    if unresolved_idx is None:
        return None
    unlisted_idx = None
    for idx in range(unresolved_idx - 1, -1, -1):
        if rows[idx] == "== unlisted ==":
            unlisted_idx = idx
            break
    if unlisted_idx is None:
        return None
    unlisted = [line for line in rows[unlisted_idx + 1 : unresolved_idx] if line]
    unresolved = [line for line in rows[unresolved_idx + 1 : summary_idx] if line]
    return unlisted, unresolved


def iter_fence_states(lines):
    """Yield (1-based line number, line, in_fence) for each line."""
    fence_char = None
    fence_len = 0
    for number, line in enumerate(lines, 1):
        if fence_char is None:
            match = FENCE_OPEN_RE.match(line)
            if match:
                marker, info = match.group(1), match.group(2)
                if marker[0] == "~" or "`" not in info:
                    fence_char = marker[0]
                    fence_len = len(marker)
                    yield number, line, True
                    continue
            yield number, line, False
        else:
            stripped = line.lstrip(" ")
            indent = len(line) - len(stripped)
            if indent <= 3 and stripped.startswith(fence_char * fence_len):
                rest = stripped.lstrip(fence_char)
                if rest.strip() == "":
                    fence_char = None
                    fence_len = 0
                    yield number, line, True
                    continue
            yield number, line, True


def parse_sections(lines):
    """Return {canonical_name: [(heading_line_no, [(line_no, line), ...]), ...]}."""
    occurrences = {name: [] for name in CANONICAL_SECTIONS}
    current_name = None
    current_body = None
    for number, line, in_fence in iter_fence_states(lines):
        if not in_fence:
            h2 = H2_RE.match(line)
            if h2:
                title = SECTION_NUM_PREFIX_RE.sub("", h2.group(1).strip()).strip()
                canonical = CANONICAL_BY_KEY.get(title.casefold())
                if canonical is not None:
                    current_name = canonical
                    current_body = []
                    occurrences[canonical].append((number, current_body))
                else:
                    current_name = None
                    current_body = None
                continue
            if H1_RE.match(line):
                current_name = None
                current_body = None
                continue
        if current_name is not None:
            current_body.append((number, line))
    return occurrences


def check_sections(occurrences):
    findings = []
    for name in CANONICAL_SECTIONS:
        occs = occurrences[name]
        if not occs:
            findings.append(("missing-section", f"## {name}"))
        elif len(occs) > 1:
            line_list = ", ".join(str(line_no) for line_no, _ in occs)
            findings.append(("duplicate-section", f"## {name} (lines {line_list})"))
        else:
            line_no, body = occs[0]
            if not any(text.strip() for _, text in body):
                findings.append(("empty-section", f"## {name} (line {line_no})"))
    return findings


def check_plan_check_answers(body):
    """Check answers (a)-(f) inside a unique Plan-check questions section body."""
    raw_lines = [text for _, text in body]
    line_nos = [line_no for line_no, _ in body]
    openers = []
    for idx, (_, line, in_fence) in enumerate(iter_fence_states(raw_lines)):
        if in_fence:
            continue
        match = ANSWER_RE.match(line)
        if match:
            openers.append((idx, line_nos[idx], match.group(1), match.group(2) or ""))

    by_letter = {letter: [] for letter in "abcdef"}
    for pos, (idx, line_no, letter, inline_text) in enumerate(openers):
        end_idx = openers[pos + 1][0] if pos + 1 < len(openers) else len(raw_lines)
        following = raw_lines[idx + 1 : end_idx]
        has_text = bool(inline_text.strip()) or any(item.strip() for item in following)
        by_letter[letter].append((line_no, has_text))

    findings = []
    for letter in "abcdef":
        occs = by_letter[letter]
        if not occs:
            findings.append(("missing-check-answer", f"({letter})"))
        elif len(occs) > 1:
            line_list = ", ".join(str(line_no) for line_no, _ in occs)
            findings.append(("duplicate-check-answer", f"({letter}) (lines {line_list})"))
        else:
            line_no, has_text = occs[0]
            if not has_text:
                findings.append(("empty-check-answer", f"({letter}) (line {line_no})"))
    return findings


def run_docs_check(root, plan_path, plan_sha, docs_runner):
    if docs_runner is not None:
        cmd = [docs_runner, "--frail", "--plan", plan_path, "--plan-rev", plan_sha]
    else:
        cmd = ["node", str(HERE / "check-docs.mjs"), "--frail", "--plan", plan_path, "--plan-rev", plan_sha]
    try:
        done = subprocess.run(cmd, cwd=root, capture_output=True)
    except OSError as exc:
        return [], [("docs-check-unavailable", f"{exc}; run `npm ci --ignore-scripts` and ensure Node is installed")]

    stdout_text = done.stdout.decode("utf-8", "replace")
    stderr_text = done.stderr.decode("utf-8", "replace")
    stdout_lines = [line for line in split_lines(stdout_text) if line.strip()]
    stderr_lines = [line for line in split_lines(stderr_text) if line.strip()]

    if done.returncode == 0:
        return [], []
    if done.returncode == 1:
        # Node exits 1 on uncaught ERR_MODULE_NOT_FOUND when node_modules is absent.
        if not stdout_lines and any(
            marker in stderr_text for marker in ("ERR_MODULE_NOT_FOUND", "Cannot find package", "Cannot find module")
        ):
            detail = stderr_lines[0] if stderr_lines else "missing Node dependencies"
            return [], [("docs-check-unavailable", f"{detail}; run `npm ci --ignore-scripts`")]
        non_pointer = [
            line for line in stdout_lines
            if not line.startswith("check-docs: rule ") and not line.startswith("check-docs: fix ")
        ]
        reported = non_pointer or stdout_lines or stderr_lines or ["check-docs exited 1"]
        return [("docs-check-failed", line) for line in reported], []

    detail = stderr_lines[0] if stderr_lines else (stdout_lines[0] if stdout_lines else f"exited {done.returncode}")
    return [], [("docs-check-unavailable", f"{detail}; run `npm ci --ignore-scripts`")]


def run_preflight(args):
    top = git(["rev-parse", "--show-toplevel"])
    if top.returncode != 0:
        raise UsageError("not inside a git working tree")
    root = os.fsdecode(top.stdout.rstrip(b"\n"))

    plan_sha = commit_id(root, args.plan_rev, "--plan-rev")
    rev_sha = commit_id(root, args.rev, "--rev") if args.rev is not None else None
    plan_text = read_plan_blob(root, plan_sha, args.plan)
    plan_lines = split_lines(plan_text)

    findings = []
    operational_errors = []
    effective_rev = rev_sha
    valid_changes = []
    adr_count = 0

    # Check 2: scripts/plan-reading.py
    pr_cmd = [sys.executable, "-I", str(HERE / "plan-reading.py"), args.plan, "--plan-rev", plan_sha]
    if rev_sha is not None:
        pr_cmd += ["--rev", rev_sha]
    pr_done = subprocess.run(pr_cmd, cwd=root, capture_output=True)
    if pr_done.returncode != 0:
        err_lines = [line for line in split_lines(pr_done.stderr.decode("utf-8", "replace")) if line.strip()]
        detail = err_lines[0] if err_lines else f"plan-reading.py exited {pr_done.returncode}"
        findings.append(("reading-list-invalid", detail))
    else:
        tail = parse_plan_reading_tail(pr_done.stdout.decode("utf-8", "surrogateescape"))
        if tail is None:
            operational_errors.append(("reading-list-parse-failed", "plan-reading.py output missing tail summary headers"))
        else:
            unlisted, unresolved = tail
            # Check 3: zero unlisted tracked files
            for row in unlisted:
                parts = row.split("\t")
                detail = f"{parts[0]} ({parts[1]})" if len(parts) == 2 else row
                findings.append(("reading-list-unlisted", detail))

            # Check 4: zero unresolved entries
            unresolved_keys = set()
            for row in unresolved:
                parts = row.split("\t")
                if len(parts) >= 3:
                    line_label, entry_text, reason = parts[0], parts[1], "\t".join(parts[2:])
                    if line_label.startswith("plan line "):
                        try:
                            unresolved_keys.add((int(line_label[len("plan line "):]), entry_text))
                        except ValueError:
                            pass
                    findings.append(("reading-list-unresolved", f"{line_label}: {entry_text} ({reason})"))
                else:
                    findings.append(("reading-list-unresolved", row))

            # Check 5: applicable ADRs for valid resolved change entries
            block = find_reading_list_block(plan_lines)
            if block is None:
                operational_errors.append(("reading-list-parse-failed", "unable to locate reading-list block after plan-reading.py succeeded"))
            else:
                opened, closed = block
                base_sha, entries = parse_reading_list_entries(plan_lines, opened, closed)
                if effective_rev is None:
                    effective_rev = base_sha
                seen_changes = set()
                for line_no, entry_text in entries:
                    match = CHANGE_RE.fullmatch(entry_text)
                    if match is None:
                        continue
                    if (line_no, entry_text) in unresolved_keys:
                        continue
                    path = match.group(1)
                    if not is_clean_repo_path(path):
                        continue
                    if path not in seen_changes:
                        seen_changes.add(path)
                        valid_changes.append(path)

                if valid_changes:
                    adr_cmd = [
                        sys.executable, "-I", str(HERE / "adr-reading.py"),
                        "--paths-stdin", "--main-rev", effective_rev,
                    ]
                    adr_input = ("\n".join(sorted(valid_changes)) + "\n").encode("utf-8")
                    adr_done = subprocess.run(adr_cmd, cwd=root, input=adr_input, capture_output=True)
                    if adr_done.returncode != 0:
                        err_lines = [line for line in split_lines(adr_done.stderr.decode("utf-8", "replace")) if line.strip()]
                        detail = err_lines[0] if err_lines else f"adr-reading.py exited {adr_done.returncode}"
                        operational_errors.append(("adr-check-failed", detail))
                    else:
                        outside_lines = [
                            line for idx, line in enumerate(plan_lines)
                            if idx < opened or idx > closed
                        ]
                        outside_text = "\n".join(outside_lines)
                        for row in split_lines(adr_done.stdout.decode("utf-8", "replace")):
                            row_match = ADR_ROW_RE.match(row)
                            if row_match is None:
                                continue
                            adr_count += 1
                            number, reason = row_match.group(1), row_match.group(2)
                            token_re = re.compile(rf"(?<![A-Za-z0-9_])ADR-{number}(?![0-9])")
                            if not token_re.search(outside_text):
                                findings.append(("adr-missing", f"docs/adr/ADR-{number}.md ({reason})"))

    # Check 6: 13 canonical sections
    occurrences = parse_sections(plan_lines)
    findings.extend(check_sections(occurrences))

    # Check 7: 6 plan-check question answers (a)-(f) when section exists uniquely
    pq_occs = occurrences["Plan-check questions"]
    if len(pq_occs) == 1:
        findings.extend(check_plan_check_answers(pq_occs[0][1]))

    # Check 8: strict docs check
    doc_findings, doc_errors = run_docs_check(root, args.plan, plan_sha, args.docs_runner)
    findings.extend(doc_findings)
    operational_errors.extend(doc_errors)

    # Emit output
    stdout_lines = []
    stderr_lines = []
    if findings:
        seen_codes = []
        for code, detail in findings:
            clean_detail = " ".join(detail.splitlines())
            stdout_lines.append(f"{PREFIX}FAIL {code}: {clean_detail}")
            if code not in seen_codes:
                seen_codes.append(code)
        for code in seen_codes:
            stdout_lines.append(f"{PREFIX}rule {code}: {RULE_POINTER}")
            stdout_lines.append(f"{PREFIX}fix {code}: {FIX_GUIDANCE[code]}")
        if not operational_errors:
            stdout_lines.append(f"{PREFIX}FAIL findings={len(findings)}")

    if operational_errors:
        for code, detail in operational_errors:
            clean_detail = " ".join(detail.splitlines())
            stderr_lines.append(f"{PREFIX}error: {code}: {clean_detail}")
        return 2, stdout_lines, stderr_lines

    if findings:
        return 1, stdout_lines, stderr_lines

    stdout_lines.append(
        f"{PREFIX}PASS plan={args.plan} rev={plan_sha} base={effective_rev} "
        f"changes={len(valid_changes)} adrs={adr_count} sections=13/13 answers=6/6 docs=ok"
    )
    return 0, stdout_lines, stderr_lines


def main(argv):
    try:
        args = parse_args(argv)
        code, stdout_lines, stderr_lines = run_preflight(args)
    except UsageError as error:
        message = " ".join(str(error).splitlines())
        sys.stderr.write(f"{PREFIX}error: {message}\n")
        return 2
    except Exception as error:
        message = " ".join(str(error).splitlines())
        sys.stderr.write(f"{PREFIX}error: {message}\n")
        return 2
    if stdout_lines:
        sys.stdout.write("\n".join(stdout_lines) + "\n")
    if stderr_lines:
        sys.stderr.write("\n".join(stderr_lines) + "\n")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
