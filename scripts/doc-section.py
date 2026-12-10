#!/usr/bin/env python3
"""Print one section of a Markdown file, or one class or function of a Python file, exactly.

A reader that needs part of a long file gets the text itself with its file and
line numbers, not a summary, so nothing is reworded on the way (#827 decision
7587253287 point 3). The script is read-only and uses only the standard library.
Contract: B-E1 to B-E5 of items/827/plan-check-reading-tools.md on the plan
branch claude/827-plan.
"""

import argparse
import ast
from pathlib import Path
import posixpath
import re
import subprocess
import sys
import warnings


PREFIX = "doc-section: error: "
HEADING_RE = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*$")
FENCES = ("```", "~~~")
LINES_RE = re.compile(r"([0-9]+)-([0-9]+)")
# The line breaks Python's parser counts: after "\n", and after a "\r" with no "\n".
PYTHON_BREAK_RE = re.compile(r"(?<=\n)|(?<=\r)(?!\n)")

EPILOG = """\
Give exactly one selector. --heading and, for the Markdown section that holds a
line, --line apply to .md files. --symbol and, for the innermost class or
function that holds a line, --line apply to .py files. --list applies to both.
--lines applies to any file.

Output: a header "== FILE lines START-END (worktree|SHA) ==", then one
"LINE<tab>TEXT" row per line. A heading inside a ``` or ~~~ fence is ignored.

Exit codes: 0 printed; 1 no such section, or more than one; 2 usage error;
3 the file could not be read.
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
        prog="doc-section.py",
        description="Print one section of a file exactly as written, with line numbers.",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        allow_abbrev=False,
    )
    parser.add_argument("file", metavar="FILE", help="repository-relative path")
    selector = parser.add_mutually_exclusive_group(required=True)
    selector.add_argument("--heading", metavar="TEXT", help="Markdown heading text, exact and case-sensitive")
    selector.add_argument("--line", metavar="N", type=int, help="the section, class or function holding line N")
    selector.add_argument("--lines", metavar="A-B", help="lines A to B, inclusive")
    selector.add_argument("--symbol", metavar="NAME", help="dotted Python class or function name")
    selector.add_argument("--list", action="store_true", help="list headings or symbols with their line ranges")
    parser.add_argument("--rev", metavar="REV", help="read the file at this commit instead of the working tree")
    return parser.parse_args(argv)


def check_selector(args):
    """Reject a selector the file type cannot answer, before anything is read."""
    markdown = args.file.endswith(".md")
    python = args.file.endswith(".py")
    # With --rev, git would resolve "./a" or "../a" from the current directory instead.
    if args.file != posixpath.normpath(args.file) or args.file.startswith("/") or args.file.split("/")[0] in (".", ".."):
        raise Failure(2, f"not a repository-relative file path: {args.file!r}")
    if args.heading is not None and not markdown:
        raise Failure(2, "--heading needs a .md file")
    if args.symbol is not None and not python:
        raise Failure(2, "--symbol needs a .py file")
    if (args.line is not None or args.list) and not (markdown or python):
        raise Failure(2, "--line and --list need a .md or .py file")
    if args.line is not None and args.line < 1:
        raise Failure(2, "--line must be 1 or more")


def git(args):
    return subprocess.run(["git", *args], capture_output=True)


def read_source(path, rev):
    """Return the file's bytes and the source label shown in the output header."""
    if rev is None:
        top = git(["rev-parse", "--show-toplevel"])
        if top.returncode != 0:
            raise Failure(3, "not inside a git working tree")
        try:
            root = Path(top.stdout.decode("utf-8", "surrogateescape").rstrip("\n"))
            return (root / path).read_bytes(), "worktree"
        except OSError as error:
            raise Failure(3, f"cannot read {path}: {error.strerror}") from None
    resolved = git(["rev-parse", "--verify", "--quiet", "--end-of-options", f"{rev}^{{commit}}"])
    if resolved.returncode != 0:
        raise Failure(2, f"--rev does not name a commit: {rev}")
    sha = resolved.stdout.decode("ascii").strip()
    spec = f"{sha}:{path}"
    # `git show` of a directory succeeds and prints a listing, so ask for the type first.
    kind = git(["cat-file", "-t", spec])
    if kind.returncode != 0 or kind.stdout.strip() != b"blob":
        raise Failure(3, f"{path} is not a file at {sha}")
    shown = git(["show", spec])
    if shown.returncode != 0:
        raise Failure(3, f"cannot read {path} at {sha}")
    return shown.stdout, sha


def split_lines(text, python):
    """Number lines as Python's parser does for a .py file, and as git does otherwise."""
    parts = PYTHON_BREAK_RE.split(text) if python else re.split(r"(?<=\n)", text)
    if parts[-1] == "":
        parts.pop()
    return [part.removesuffix("\n") for part in parts]


def markdown_headings(lines):
    """Return (line number, level, text) for every heading outside a fenced block."""
    headings = []
    fenced = False
    for number, line in enumerate(lines, 1):
        if line.strip().startswith(FENCES):
            fenced = not fenced
            continue
        match = None if fenced else HEADING_RE.match(line.rstrip("\r"))
        if match:
            headings.append((number, len(match.group(1)), match.group(2)))
    return headings


def section_end(headings, index, total):
    level = headings[index][1]
    for number, other, _ in headings[index + 1:]:
        if other <= level:
            return number - 1
    return total


def heading_row(heading):
    number, level, text = heading
    return f"line {number}: {'#' * level} {text}"


def markdown_range(args, lines):
    """Return the (start, end) line range the selector names, or None for --list output."""
    headings = markdown_headings(lines)
    total = len(lines)
    if args.list:
        return None, [
            f"{number}-{section_end(headings, i, total)}\t{'#' * level} {text}"
            for i, (number, level, text) in enumerate(headings)
        ]
    if args.heading is not None:
        found = [i for i, heading in enumerate(headings) if heading[2] == args.heading]
        if len(found) != 1:
            shown = [headings[i] for i in found] or headings
            raise Failure(1, "\n".join(
                [f"{len(found)} headings match {args.heading!r}; candidates:"]
                + [heading_row(heading) for heading in shown]
            ))
        return (headings[found[0]][0], section_end(headings, found[0], total)), None
    if args.line > total:
        raise Failure(1, f"line {args.line} is past the end of the file ({total} lines)")
    above = [i for i, heading in enumerate(headings) if heading[0] <= args.line]
    if not above:
        # The preamble: the lines before the first heading.
        return (1, headings[0][0] - 1 if headings else total), None
    index = above[-1]
    return (headings[index][0], section_end(headings, index, total)), None


def python_symbols(text, lines, path):
    """Return (start, end, dotted name) for every class and function, in source order."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            tree = ast.parse(text)
    except (SyntaxError, ValueError, RecursionError) as error:
        raise Failure(3, f"cannot parse {path} as Python: {error}") from None
    symbols = []
    # An explicit stack: a long expression nests deeper than Python's recursion limit.
    pending = [(tree, "")]
    while pending:
        node, prefix = pending.pop()
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            name = prefix + node.name
            start = min([node.lineno] + [d.lineno for d in node.decorator_list])
            # A decorator's lineno is its expression's; in "@(" over two lines the "@" is above it.
            while node.decorator_list and not lines[start - 1].lstrip().startswith("@"):
                start -= 1
            symbols.append((start, node.end_lineno, name))
            prefix = name + "."
        pending.extend((child, prefix) for child in reversed(list(ast.iter_child_nodes(node))))
    return symbols


def symbol_row(symbol):
    return f"{symbol[0]}-{symbol[1]}\t{symbol[2]}"


def python_range(args, text, lines):
    symbols = python_symbols(text, lines, args.file)
    if args.list:
        return None, [symbol_row(symbol) for symbol in symbols]
    if args.symbol is not None:
        found = [symbol for symbol in symbols if symbol[2] == args.symbol]
        if len(found) != 1:
            raise Failure(1, "\n".join(
                [f"{len(found)} symbols match {args.symbol!r}; candidates:"]
                + [symbol_row(symbol) for symbol in (found or symbols)]
            ))
        return found[0][:2], None
    holding = [symbol for symbol in symbols if symbol[0] <= args.line <= symbol[1]]
    if not holding:
        raise Failure(1, "\n".join(
            [f"no class or function holds line {args.line}; candidates:"]
            + [symbol_row(symbol) for symbol in symbols]
        ))
    return max(holding, key=lambda symbol: symbol[0])[:2], None


def explicit_range(value, total):
    match = LINES_RE.fullmatch(value)
    if not match:
        raise Failure(2, "--lines must be A-B")
    start, end = int(match.group(1)), int(match.group(2))
    if not 1 <= start <= end <= total:
        raise Failure(2, f"--lines {value} is outside 1-{total}")
    return start, end


def render(args):
    check_selector(args)
    data, source = read_source(args.file, args.rev)
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise Failure(3, f"{args.file} is not UTF-8") from None
    lines = split_lines(text, args.file.endswith(".py"))
    if args.lines is not None:
        span, listing = explicit_range(args.lines, len(lines)), None
    elif args.file.endswith(".md"):
        span, listing = markdown_range(args, lines)
    else:
        span, listing = python_range(args, text, lines)
    if listing is not None:
        return "".join(row + "\n" for row in listing)
    start, end = span
    rows = [f"== {args.file} lines {start}-{end} ({source}) =="]
    rows += [f"{number}\t{lines[number - 1]}" for number in range(start, end + 1)]
    return "".join(row + "\n" for row in rows)


def main(argv):
    try:
        output = render(parse_args(argv))
    except Failure as failure:
        sys.stderr.write(f"{PREFIX}{failure}\n")
        return failure.code
    sys.stdout.buffer.write(output.encode("utf-8", "surrogateescape"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
