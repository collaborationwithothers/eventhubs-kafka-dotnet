#!/usr/bin/env python3
"""List the decision records that a change must be read against.

docs/adr/review-map.md links each record in docs/adr/ to the files it bears
on. The table and the records are read from --main-rev, so a change cannot
shorten its own reading. The changed files are those between the merge base
with --comparison and the reviewed commit or the staged index. Where the
table does not cover a file or a record, the list is longer, never shorter.
"""

import argparse
import os
import re
import subprocess
import sys


PREFIX = "adr-reading: error: "
SUFFIX = "; read every record in docs/adr/"
DEFAULT_MAIN_REV = "origin/main"
ADR_DIR = "docs/adr/"
MAP_PATH = ADR_DIR + "review-map.md"
RECORD_HEADER = ["Record", "Links checked at version", "Scope words", "Sentence that a change could contradict"]
PATH_HEADER = ["Path", "Records", "Why"]
RECORD_FILE_RE = re.compile(r"ADR-([0-9]{3})\.md")
NAMED_RE = re.compile(r"ADR-([0-9]{3})(?![0-9])")
NUMBER_RE = re.compile(r"[0-9]{3}")
LINKED_RE = re.compile(r"([0-9]{3})(\??)")
VERSION_RE = re.compile(r"[0-9a-f]{40}")
SEPARATOR_RE = re.compile(r":?-+:?")
GITLINK_MODE = "160000"


class Failure(Exception):
    def __init__(self, code, text):
        super().__init__(text)
        self.code = code


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Failure(2, message)


def parse_args(argv):
    parser = Parser(
        prog="adr-reading.py",
        description="List the decision records that a change must be read against.",
        epilog="Exit codes: 0 success, 1 no file changed, 2 usage error or unknown revision, 3 git or table failure.",
        allow_abbrev=False,
    )
    parser.add_argument("--comparison", metavar="REV", help="revision the change is compared with")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--reviewed", metavar="REV", help="commit that holds the change")
    mode.add_argument("--staged", action="store_true", help="the change is the staged index")
    mode.add_argument("--paths-stdin", action="store_true", help="read repository-relative paths from stdin")
    parser.add_argument("--main-rev", default=DEFAULT_MAIN_REV, metavar="REV", help=f"source of the table and records (default: {DEFAULT_MAIN_REV})")
    args = parser.parse_args(argv)
    if args.paths_stdin:
        if args.comparison is not None:
            raise Failure(2, "--comparison cannot be used with --paths-stdin")
    elif args.comparison is None:
        raise Failure(2, "the following arguments are required: --comparison")
    return args


def git(args, root=None, stdin=None):
    done = subprocess.run(["git", *args], cwd=root, input=stdin, capture_output=True)
    if done.returncode != 0:
        lines = done.stderr.decode("utf-8", "replace").splitlines()
        raise Failure(3, f"git {args[0]} failed: {lines[0] if lines else done.returncode}")
    return done.stdout


def commit_id(root, rev, option):
    found = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", "--end-of-options", f"{rev}^{{commit}}"],
        cwd=root, capture_output=True,
    )
    if found.returncode != 0:
        raise Failure(2, f"{option} does not name a commit: {rev}")
    return found.stdout.decode("ascii").strip()


def changed_files(root, comparison, reviewed):
    """Map each changed path to the blob ids of its old and new text.

    reviewed is None for the staged index. A rename is a removal and an
    addition, so both of its paths are listed. An absent side is None.
    """
    head = reviewed or commit_id(root, "HEAD", "HEAD")
    merge_base = git(["merge-base", comparison, head], root).decode("ascii").strip()
    command = ["diff-tree", "-r"] if reviewed else ["diff-index", "--cached"]
    command += ["-z", "--no-renames", "--no-abbrev", merge_base]
    if reviewed:
        command.append(reviewed)
    fields = git([*command, "--"], root).split(b"\0")
    changed = {}
    for info, raw_path in zip(fields[0::2], fields[1::2]):
        old_mode, new_mode, old_id, new_id, _ = info.decode("ascii").lstrip(":").split(" ")
        # A submodule entry has no file text, and an all-zero id means no file.
        changed[raw_path.decode("utf-8", "surrogateescape")] = tuple(
            None if mode == GITLINK_MODE or not blob.strip("0") else blob
            for mode, blob in ((old_mode, old_id), (new_mode, new_id))
        )
    return changed


def read_blobs(root, ids):
    """Read every blob in one git process."""
    wanted = sorted(set(ids))
    output = git(["cat-file", "--batch"], root, stdin="".join(f"{i}\n" for i in wanted).encode("ascii"))
    blobs = {}
    position = 0
    for blob in wanted:
        end = output.index(b"\n", position)
        header = output[position:end].split(b" ")
        if len(header) != 3:
            raise Failure(3, f"git cat-file cannot read {blob}")
        size = int(header[2])
        blobs[blob] = output[end + 1:end + 1 + size]
        position = end + 2 + size
    return blobs


def main_files(root, main_sha):
    """Return the blob id of the table and of each record on main."""
    table_id = None
    records = {}
    for entry in git(["ls-tree", "-z", main_sha, "--", ADR_DIR], root).split(b"\0"):
        if not entry:
            continue
        info, raw_path = entry.split(b"\t", 1)
        _, kind, blob = info.decode("ascii").split(" ")
        path = raw_path.decode("utf-8", "surrogateescape")
        if kind != "blob":
            continue
        match = RECORD_FILE_RE.fullmatch(path.removeprefix(ADR_DIR))
        if path == MAP_PATH:
            table_id = blob
        elif match:
            records[match.group(1)] = blob
    if table_id is None:
        raise Failure(3, f"{MAP_PATH} is missing at {main_sha}")
    return table_id, records


def broken(what):
    return Failure(3, f"{MAP_PATH}: {what}")


def table_rows(text, heading, header):
    """Return the rows of the table under a "## heading", without its header.

    Every line of the section that starts with "|" is a row, so that a blank
    line inside a table cannot drop the rows below it.
    """
    inside = False
    rows = []
    for line in text.split("\n"):
        line = line.strip()
        if line.startswith("## "):
            inside = line == f"## {heading}"
        elif inside and line.startswith("|"):
            cells = [cell.strip() for cell in line[1:-1].split("|")]
            if not line.endswith("|") or len(cells) != len(header):
                raise broken(f'a row under "{heading}" does not have {len(header)} cells: {line}')
            rows.append(cells)
    if len(rows) < 2 or rows[0] != header or not all(SEPARATOR_RE.fullmatch(cell) for cell in rows[1]):
        raise broken(f'no table with the columns {", ".join(header)} under "{heading}"')
    return rows[2:]


def unquoted(cell):
    if len(cell) >= 2 and cell.startswith("`") and cell.endswith("`"):
        return cell[1:-1]
    return cell


def parse_record_rows(text, records, blobs):
    """Map each record number to its checked version and scope words."""
    rows = {}
    for number, version, words, sentence in table_rows(text, "Records", RECORD_HEADER):
        version = unquoted(version)
        if not NUMBER_RE.fullmatch(number):
            raise broken(f"record number is not three digits: {number!r}")
        if number in rows:
            raise broken(f"record {number} has two rows")
        if number not in records:
            raise broken(f"record {number} has a row and no file")
        if not VERSION_RE.fullmatch(version):
            raise broken(f"record {number}: version is not a blob id")
        scope_words = [word.strip() for word in words.split(",")] if words else []
        if any(not word or any(c.isspace() for c in word) for word in scope_words):
            raise broken(f"record {number}: scope words are not words separated by commas")
        if not sentence:
            raise broken(f"record {number}: the sentence is empty")
        # A record that changed since its links were checked may no longer hold
        # the sentence; it is listed in every run instead.
        if version == records[number] and sentence not in blobs[version].decode("utf-8", "replace"):
            raise broken(f"record {number}: the sentence is not in the record")
        rows[number] = (version, [word.casefold() for word in scope_words])
    return rows


def path_pattern(path):
    """A final "/" covers everything below; "*" stands for any characters except "/"."""
    pattern = "[^/]*".join(re.escape(part) for part in path.split("*"))
    if path.endswith("/"):
        pattern += ".*"
    return re.compile(pattern, re.DOTALL)


def parse_path_rows(text, record_rows):
    """Return (path, pattern, links, why) rows.

    links is None for "all", else (number, scoped) pairs; "none" has no pair.
    A scoped number, written with "?", counts only beside a scope word.
    """
    rows = []
    seen = set()
    for path, linked, why in table_rows(text, "Paths", PATH_HEADER):
        path = unquoted(path)
        if not path or path in seen:
            raise broken(f"path is empty or has two rows: {path!r}")
        seen.add(path)
        if not why:
            raise broken(f"path {path}: the reason is empty")
        if linked == "all":
            links = None
        elif linked == "none":
            links = []
        else:
            matches = [LINKED_RE.fullmatch(token) for token in linked.split()]
            if not matches or not all(matches):
                raise broken(f'path {path}: records are not "none", "all" or numbers: {linked!r}')
            links = [(match.group(1), bool(match.group(2))) for match in matches]
            for number, scoped in links:
                if scoped and not record_rows.get(number, ("", []))[1]:
                    raise broken(f"path {path}: {number}? needs a record with scope words")
        rows.append((path, path_pattern(path), links, why))
    return rows


def select(changed, texts, records, record_rows, path_rows):
    """Return ({record number: first reason}, rows that cover a changed path)."""
    reasons = {}
    covered = set()
    for path in sorted(changed):
        covering = [row for row in path_rows if row[1].fullmatch(path)]
        if not covering:
            for number in records:
                reasons.setdefault(number, f"{path} has no row in {MAP_PATH}")
            continue
        text = "\n".join([path, *(texts[blob] for blob in changed[path] if blob)])
        folded = text.casefold()
        for row_path, _, links, why in covering:
            covered.add(row_path)
            for number, scoped in [(n, False) for n in records] if links is None else links:
                if scoped and not any(word in folded for word in record_rows[number][1]):
                    continue
                reasons.setdefault(number, f"{path}: `{row_path}` ({why})")
        if any(links is None or links for _, _, links, _ in covering):
            for number in NAMED_RE.findall(text):
                reasons.setdefault(number, f"named in {path}")
    for number, blob in records.items():
        if record_rows.get(number, ("", []))[0] != blob:
            reasons.setdefault(number, "links not checked since this record changed")
    # A number that is not on main is a new record, which the change itself holds.
    listed = {number: reason for number, reason in reasons.items() if number in records}
    return listed, [row for row in path_rows if row[0] in covered]


def validate_stdin_path(path):
    if (
        not path
        or "\0" in path
        or "\r" in path
        or path.startswith("/")
        or path.endswith("/")
        or "//" in path
        or "\\" in path
        or any(segment in (".", "..") for segment in path.split("/"))
    ):
        raise Failure(2, f"invalid path: {path!r}")


def paths_from_stdin(root, main_sha, raw_stdin):
    """Read repository-relative paths from stdin and resolve existing blobs at main_sha."""
    try:
        text = raw_stdin.decode("utf-8")
    except UnicodeDecodeError:
        raise Failure(2, "stdin is not valid UTF-8") from None
    paths = []
    seen = set()
    for raw_line in text.split("\n"):
        line = raw_line[:-1] if raw_line.endswith("\r") else raw_line
        if not line.strip():
            continue
        validate_stdin_path(line)
        if line not in seen:
            seen.add(line)
            paths.append(line)
    if not paths:
        raise Failure(1, "no file changed")
    changed = {path: (None, None) for path in paths}
    sorted_paths = sorted(paths)
    chunk_size = 500
    for start in range(0, len(sorted_paths), chunk_size):
        chunk = sorted_paths[start:start + chunk_size]
        listed = git(["ls-tree", "-z", "--full-tree", main_sha, "--", *chunk], root)
        for entry in listed.split(b"\0"):
            if not entry:
                continue
            info, raw_path = entry.split(b"\t", 1)
            mode, kind, blob = info.decode("ascii").split(" ")
            path = raw_path.decode("utf-8", "surrogateescape")
            if path in changed and kind == "blob" and mode != GITLINK_MODE:
                changed[path] = (blob, None)
    return changed


def render(args, raw_stdin=None):
    root = os.fsdecode(git(["rev-parse", "--show-toplevel"]).rstrip(b"\n"))
    main_sha = commit_id(root, args.main_rev, "--main-rev")

    if args.paths_stdin:
        data = sys.stdin.buffer.read() if raw_stdin is None else raw_stdin
        changed = paths_from_stdin(root, main_sha, data)
    else:
        comparison = commit_id(root, args.comparison, "--comparison")
        reviewed = None if args.staged else commit_id(root, args.reviewed, "--reviewed")
        changed = changed_files(root, comparison, reviewed)
        if not changed:
            raise Failure(1, "no file changed")
    table_id, records = main_files(root, main_sha)
    changed_ids = [blob for sides in changed.values() for blob in sides if blob]
    blobs = read_blobs(root, [table_id, *records.values(), *changed_ids])
    table = blobs[table_id].decode("utf-8", "replace")
    record_rows = parse_record_rows(table, records, blobs)
    path_rows = parse_path_rows(table, record_rows)
    texts = {blob: blobs[blob].decode("utf-8", "replace") for blob in changed_ids}
    listed, covering = select(changed, texts, records, record_rows, path_rows)

    if listed:
        sizes = {number: len(blobs[records[number]]) for number in sorted(listed)}
        lines = [f"read {len(listed)} of {len(records)} records, {sum(sizes.values())} bytes, from {main_sha}"]
        lines += [f"{ADR_DIR}ADR-{number}.md\t{size} bytes\t{listed[number]}" for number, size in sizes.items()]
    else:
        lines = [f"read 0 of {len(records)} records"]
        lines += [f"none\t{path}\t{why}" for path, _, _, why in covering]
    for path in sorted(changed):
        match = RECORD_FILE_RE.fullmatch(path.removeprefix(ADR_DIR)) if path.startswith(ADR_DIR) else None
        new_id = changed[path][1]
        if match and new_id:
            lines.append(f'add or check the row for ADR-{match.group(1)} under "Records" in {MAP_PATH}, version {new_id}')
    return ("\n".join(lines) + "\n").encode("utf-8", "surrogateescape")


def main(argv):
    try:
        output = render(parse_args(argv))
    except Exception as error:
        # An unplanned error must not exit 1, which means that no file changed.
        code = error.code if isinstance(error, Failure) else 3
        message = " ".join(str(error).splitlines())
        sys.stderr.buffer.write(f"{PREFIX}{message}{SUFFIX}\n".encode("utf-8", "backslashreplace"))
        return code
    sys.stdout.buffer.write(output)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
