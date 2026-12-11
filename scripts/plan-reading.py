#!/usr/bin/env python3
"""Print everything a plan check starts reading, from one call.

A session re-sends its whole context on every request, so a check that opens
one file per request pays for the earlier files again each time (#827 decision
7599410478 point 2). A contract-grade plan lists the places it changes or
cites; this prints each of them through doc-section.py and every pin of each
changed file through pin-search.py, and reports what the list leaves out. The
script is read-only and uses only the standard library. Contract: E1 to E5 of
items/827/plan-check-batched-reading.md on the plan branch claude/827-plan.
"""

import argparse
import os
from pathlib import Path
import re
import subprocess
import sys


PREFIX = "plan-reading: error: "
HERE = Path(__file__).resolve().parent
OPENER = "```reading-list"
CLOSER = "```"
MAX_LINES_LIMIT = 10000
BASE_RE = re.compile(r"base ([0-9a-f]{40})")
CHANGE_RE = re.compile(r"change (\S+)")
SECTION_RE = re.compile(r"section (\S+) (heading|symbol|lines|line) (.+)")
# A plan names a file only where its path is not part of a longer path. A "."
# may follow it, so that a path ending a sentence still counts.
BEFORE = r"(?<![A-Za-z0-9._/-])"
AFTER = r"(?![A-Za-z0-9_/-])"

EPILOG = """\
PLAN is the repository-relative path of the plan file. It is read from the
--plan-rev commit. Every other file is read at --rev, by default the commit the
block's "base" line names.

The plan holds exactly one block, opened by a line that is exactly
```reading-list and closed by a line that is exactly ```:

  ```reading-list
  base <40 lowercase hex: the plan's base commit>
  change <path>
  section <path> heading|symbol|lines|line <value>
  ```

"change" names a file the plan changes or creates. "section" names one place,
passed to doc-section.py as --heading, --symbol, --lines or --line. A path holds
no whitespace. Trailing whitespace and empty lines are ignored.

Output, in this order: a header naming both commits; "== changed since base =="
(PATH<tab>modified|added|deleted, for named paths that differ from base); each
section as doc-section.py prints it; "== pins ==" (pin-search.py for each
"change" path); "== unlisted ==" (PATH<tab>plan line N, for tracked files the
plan names outside the block that no entry names); "== unresolved ==" (plan
line N<tab>ENTRY<tab>REASON); "== summary ==".

Exit codes: 0 the block was read, whatever is unlisted or unresolved; 1 no
block, more than one, or no valid "base" line; 2 usage error, or --plan-rev or
--rev names no commit; 3 the plan cannot be read, the base commit is not in
this repository, or git failed. On 1 to 3 stdout is empty and stderr is one line.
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
        prog="plan-reading.py",
        description="Print every section and pin a plan's reading list calls for.",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        allow_abbrev=False,
    )
    parser.add_argument("plan", metavar="PLAN", help="repository-relative path of the plan file")
    parser.add_argument("--plan-rev", required=True, metavar="SHA", help="commit that holds the plan")
    parser.add_argument("--rev", metavar="REV", help="commit whose files are read (default: the block's base)")
    parser.add_argument(
        "--max-lines", type=int, default=200, metavar="N",
        help=f"pin lines per path and kind, 1 to {MAX_LINES_LIMIT} (default: 200)",
    )
    args = parser.parse_args(argv)
    if not 1 <= args.max_lines <= MAX_LINES_LIMIT:
        raise Failure(2, f"--max-lines must be 1 to {MAX_LINES_LIMIT}")
    return args


def git(args, root=None):
    return subprocess.run(["git", *args], cwd=root, capture_output=True)


def commit_id(root, rev):
    """Return the full id of the commit rev names, or None."""
    found = git(["rev-parse", "--verify", "--quiet", "--end-of-options", f"{rev}^{{commit}}"], root)
    return found.stdout.decode("ascii").strip() if found.returncode == 0 else None


def read_plan(root, sha, path):
    # `git show` of a directory succeeds and prints a listing, so ask for the type first.
    spec = f"{sha}:{path}"
    kind = git(["cat-file", "-t", spec], root)
    if kind.returncode != 0 or kind.stdout.strip() != b"blob":
        raise Failure(3, f"{path} is not a file at {sha}")
    shown = git(["show", spec], root)
    if shown.returncode != 0:
        raise Failure(3, f"cannot read {path} at {sha}")
    try:
        return shown.stdout.decode("utf-8")
    except UnicodeDecodeError:
        raise Failure(3, f"{path} is not UTF-8") from None


def tracked_files(root, sha):
    """Return {path: blob id} for every file tracked at the commit."""
    listed = git(["ls-tree", "-r", "-z", "--full-tree", sha], root)
    if listed.returncode != 0:
        raise Failure(3, f"git ls-tree failed at {sha}")
    files = {}
    for record in listed.stdout.split(b"\0")[:-1]:
        info, name = record.split(b"\t", 1)
        files[name.decode("utf-8", "surrogateescape")] = info.split(b" ")[2]
    return files


def find_block(lines, plan):
    """Return the 0-based indices of the one block's opening and closing lines."""
    blocks, opened = [], None
    for index, line in enumerate(lines):
        if opened is None and line == OPENER:
            opened = index
        elif opened is not None and line == CLOSER:
            blocks.append((opened, index))
            opened = None
    if not blocks:
        raise Failure(1, f"no reading-list block in {plan}")
    if len(blocks) > 1:
        raise Failure(1, f"{len(blocks)} reading-list blocks in {plan}")
    return blocks[0]


def parse_block(lines, opened, closed):
    """Return the base commit and a (plan line number, entry text) list."""
    entries = [(number + 1, lines[number].rstrip()) for number in range(opened + 1, closed)]
    entries = [(number, text) for number, text in entries if text]
    base = BASE_RE.fullmatch(entries[0][1]) if entries else None
    if base is None:
        raise Failure(1, 'the reading-list block must start with "base <40-hex SHA>"')
    return base.group(1), entries[1:]


def run_reader(root, script, args):
    """Run a sibling reading script; return its stdout, or None and its first error line."""
    run = subprocess.run([sys.executable, "-I", str(HERE / script), *args], cwd=root, capture_output=True)
    if run.returncode == 0:
        return run.stdout, None
    errors = run.stderr.splitlines()
    first = errors[0] if errors else f"{script} exited {run.returncode}".encode("ascii")
    return None, first.decode("utf-8", "surrogateescape")


def unlisted_rows(lines, opened, closed, files, named):
    outside = [(number, line) for number, line in enumerate(lines, 1) if not opened < number <= closed + 1]
    text = "\n".join(line for _, line in outside)
    rows = []
    for path in sorted(files):
        # The substring test keeps the regular expression off the many files a plan never mentions.
        if path in named or path not in text:
            continue
        pattern = re.compile(BEFORE + re.escape(path) + AFTER)
        first = next((number for number, line in outside if pattern.search(line)), None)
        if first is not None:
            rows.append(f"{path}\tplan line {first}")
    return rows


def changed_rows(base_files, files, named):
    rows = []
    for path in sorted(named):
        before, after = base_files.get(path), files.get(path)
        if before == after:
            continue
        state = "added" if before is None else "deleted" if after is None else "modified"
        rows.append(f"{path}\t{state}")
    return rows


def encode(rows):
    return b"".join(row.encode("utf-8", "surrogateescape") + b"\n" for row in rows)


def render(args):
    top = git(["rev-parse", "--show-toplevel"])
    if top.returncode != 0:
        raise Failure(3, "not inside a git working tree")
    root = os.fsdecode(top.stdout.rstrip(b"\n"))
    plan_sha = commit_id(root, args.plan_rev)
    if plan_sha is None:
        raise Failure(2, f"--plan-rev does not name a commit: {args.plan_rev}")
    rev = None
    if args.rev is not None:
        rev = commit_id(root, args.rev)
        if rev is None:
            raise Failure(2, f"--rev does not name a commit: {args.rev}")

    lines = read_plan(root, plan_sha, args.plan).split("\n")
    opened, closed = find_block(lines, args.plan)
    base, entries = parse_block(lines, opened, closed)
    if commit_id(root, base) is None:
        raise Failure(3, f"the base commit is not in this repository: {base}")
    rev = rev or base
    files = tracked_files(root, rev)
    base_files = files if rev == base else tracked_files(root, base)

    seen, named, unresolved = set(), set(), []
    sections, pins = [], []
    section_entries, change_entries = 0, []
    for number, text in entries:
        change, section = CHANGE_RE.fullmatch(text), SECTION_RE.fullmatch(text)
        match = None if "\0" in text else change or section
        reason = None
        if match is None:
            reason = "malformed entry"
        else:
            # Only a line that follows the grammar names a path or is counted.
            named.add(match.group(1))
            section_entries += match is section
            if match is change:
                change_entries.append(change.group(1))
            if text in seen:
                reason = "duplicate entry"
            elif match is section:
                path, selector, value = section.groups()
                # "=value" and "--" keep a value or path that starts with "-" from being read as an option.
                output, reason = run_reader(
                    root, "doc-section.py", [f"--{selector}={value}", f"--rev={rev}", "--", path]
                )
                if output is not None:
                    sections.append(output)
            else:
                output, reason = run_reader(
                    root, "pin-search.py",
                    [f"--rev={rev}", f"--max-lines={args.max_lines}", "--", change.group(1)],
                )
                if output is not None:
                    pins.append(output)
        seen.add(text)
        if reason is not None:
            unresolved.append(f"plan line {number}\t{text}\t{reason}")

    changed = changed_rows(base_files, files, named)
    unlisted = unlisted_rows(lines, opened, closed, files, named)
    summary = (
        f"sections {len(sections)} of {section_entries}\tchanged since base {len(changed)}\t"
        f"changed files {len(change_entries)}\tunlisted {len(unlisted)}\tunresolved {len(unresolved)}"
    )
    return b"".join([
        encode([f"== plan-reading: {args.plan} at {plan_sha}; files at {rev} ==", "== changed since base =="]),
        encode(changed),
        *sections,
        encode(["== pins =="]),
        *pins,
        encode(["== unlisted ==", *unlisted, "== unresolved ==", *unresolved, "== summary ==", summary]),
    ])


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
