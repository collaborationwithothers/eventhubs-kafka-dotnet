#!/usr/bin/env python3
"""List every tracked line that pins a file: its path, its name, or a hash of its bytes.

Tests and scripts here sometimes record a file's path, step order or hash. A
change to that file then breaks them, and a plan that did not read them misses
it. This lists those lines for each file before the change is made (#827
decision 7587253287 point 3). The script is read-only and uses only the standard
library. Contract: B-E6 to B-E8 of items/827/plan-check-reading-tools.md on the
plan branch claude/827-plan.
"""

import argparse
import hashlib
import os
import posixpath
import subprocess
import sys


PREFIX = "pin-search: error: "
KINDS = ("path", "basename", "sha256", "git-blob")
# A basename hit inside a longer name, such as "mw.yml" for "w.yml", is not a pin.
NAME_BYTES = frozenset(b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789._-")
MAX_LINES_LIMIT = 10000

EPILOG = """\
Searches the files tracked at --rev, skipping binary files and PATH itself.

Pin kinds: "path" is the whole PATH; "basename" is its last segment standing
alone, on a line that is not already a "path" hit; "sha256" and "git-blob" are
the file's content hashes at --rev, matched in either case.

Output rows are PATH<tab>KIND<tab>FILE:LINE<tab>TEXT, then
PATH<tab>summary<tab>present|absent<tab>N files<tab>M hits. A kind with more
than --max-lines hits ends with PATH<tab>KIND<tab>truncated<tab>COUNT, and the
summary still counts every hit.

Exit codes: 0 searched, with or without hits; 2 usage error; 3 git failed.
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
        prog="pin-search.py",
        description="List every tracked line that names a file or holds one of its hashes.",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        allow_abbrev=False,
    )
    parser.add_argument("paths", metavar="PATH", nargs="+", help="repository-relative file path")
    parser.add_argument("--rev", default="HEAD", metavar="REV", help="commit to search (default: HEAD)")
    parser.add_argument(
        "--max-lines", type=int, default=200, metavar="N",
        help=f"lines printed per PATH and kind, 1 to {MAX_LINES_LIMIT} (default: 200)",
    )
    args = parser.parse_args(argv)
    if not 1 <= args.max_lines <= MAX_LINES_LIMIT:
        raise Failure(2, f"--max-lines must be 1 to {MAX_LINES_LIMIT}")
    for path in args.paths:
        # "./a", "a/" or "/a" would search for the wrong text and give a wrong or partial answer.
        if path != posixpath.normpath(path) or path.startswith("/") or path.split("/")[0] in (".", ".."):
            raise Failure(2, f"not a repository-relative file path: {path!r}")
    return args


class Repository:
    def __init__(self, rev):
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True)
        if top.returncode != 0:
            raise Failure(3, "not inside a git working tree")
        # `git grep` searches only below the current directory, so run it at the root.
        self.root = os.fsdecode(top.stdout.rstrip(b"\n"))
        resolved = self.run(["rev-parse", "--verify", "--quiet", "--end-of-options", f"{rev}^{{commit}}"])
        if resolved.returncode != 0:
            raise Failure(2, f"--rev does not name a commit: {rev}")
        self.sha = resolved.stdout.decode("ascii").strip()

    def run(self, args):
        return subprocess.run(["git", *args], cwd=self.root, capture_output=True)

    def read(self, args):
        result = self.run(args)
        if result.returncode != 0:
            detail = result.stderr.decode("utf-8", "replace").strip()
            raise Failure(3, f"git {args[0]} failed: {detail}")
        return result.stdout

    def blob(self, path):
        """Return (blob id, bytes) of the file at the revision, or None when it is absent."""
        # A name the revision does not hold lists nothing; a directory lists a tree entry.
        entry = self.read(["--literal-pathspecs", "ls-tree", "-z", self.sha, "--", path])
        if not entry:
            return None
        _, kind, blob_id = entry.split(b"\t", 1)[0].split(b" ")
        if kind != b"blob":
            raise Failure(2, f"not a file at {self.sha}: {path}")
        return blob_id, self.read(["cat-file", "blob", blob_id.decode("ascii")])

    def grep(self, needle, ignore_case=False):
        """Return (file, line number, line text) for every line holding the fixed string."""
        args = ["-c", "grep.column=false", "grep", "--no-color", "-z", "-n", "-I", "-F"]
        if ignore_case:
            args.append("-i")
        result = self.run([*args, "-e", needle, self.sha])
        # Git can report a file it could not read on stderr and still exit 0 or 1.
        unread = any(line.startswith((b"error:", b"fatal:")) for line in result.stderr.splitlines())
        if result.returncode not in (0, 1) or unread:
            detail = result.stderr.decode("utf-8", "replace").strip()
            raise Failure(3, f"git grep failed: {detail}")
        hits, data, at = [], result.stdout, 0
        skip = len(self.sha) + 1
        while at < len(data):
            name_end = data.index(b"\0", at)
            number_end = data.index(b"\0", name_end + 1)
            line_end = data.index(b"\n", number_end + 1)
            hits.append((
                data[at + skip:name_end],
                int(data[name_end + 1:number_end]),
                data[number_end + 1:line_end],
            ))
            at = line_end + 1
        return hits


def stands_alone(name, line):
    at = line.find(name)
    while at >= 0:
        end = at + len(name)
        if (at == 0 or line[at - 1] not in NAME_BYTES) and (end == len(line) or line[end] not in NAME_BYTES):
            return True
        at = line.find(name, at + 1)
    return False


def pins(repository, path):
    """Return whether the file exists at the revision, and its hits for each kind."""
    name = os.fsencode(path)
    base = posixpath.basename(path)
    base_bytes = os.fsencode(base)
    found = repository.blob(path)
    hits = {kind: [] for kind in KINDS}
    hits["path"] = repository.grep(path)
    # Lines that are path hits are never basename hits, printed or truncated.
    by_path = {(file, number) for file, number, _ in hits["path"]}
    hits["basename"] = [
        hit for hit in repository.grep(base)
        if (hit[0], hit[1]) not in by_path and stands_alone(base_bytes, hit[2])
    ]
    if found is not None:
        blob_id, data = found
        hits["sha256"] = repository.grep(hashlib.sha256(data).hexdigest(), ignore_case=True)
        hits["git-blob"] = repository.grep(blob_id.decode("ascii"), ignore_case=True)
    return found is not None, {
        kind: sorted(hit for hit in hits[kind] if hit[0] != name) for kind in KINDS
    }


def render(args):
    repository = Repository(args.rev)
    output = []
    for path in args.paths:
        present, hits = pins(repository, path)
        label = os.fsencode(path)
        files, total = set(), 0
        for kind in KINDS:
            head = label + b"\t" + kind.encode("ascii") + b"\t"
            for file, number, text in hits[kind][:args.max_lines]:
                output.append(head + file + b":" + str(number).encode("ascii") + b"\t" + text)
            hidden = len(hits[kind]) - args.max_lines
            if hidden > 0:
                output.append(head + b"truncated\t" + str(hidden).encode("ascii"))
            files.update(hit[0] for hit in hits[kind])
            total += len(hits[kind])
        state = "present" if present else "absent"
        output.append(label + f"\tsummary\t{state}\t{len(files)} files\t{total} hits".encode("ascii"))
    return b"".join(row + b"\n" for row in output)


def main(argv):
    try:
        output = render(parse_args(argv))
    except Failure as failure:
        sys.stderr.write(f"{PREFIX}{failure}\n")
        return failure.code
    sys.stdout.buffer.write(output)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
