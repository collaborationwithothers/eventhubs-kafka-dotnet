#!/usr/bin/env python3
"""Gate G4 of docs/agents/factory-merge-autonomy.md "Merge autonomy": judge changes to build files.

Usage:
  build-file-gate.py check --base <commit> --head <commit> [--allowlist <file>]
                     [--restore-command <command>] [--restore-timeout <seconds>]

A build file is a project file (*.csproj), a solution file (*.sln*) or a NuGet lock file
(packages.lock.json, packages.*.lock.json), matched without regard to case. `check` fails a change
to a build file unless every changed line adds or removes one allowlisted PackageReference,
ProjectReference or solution Project element, and the lock files at head equal what `dotnet restore`
writes for that change. It reads git objects only; the one place it runs a build tool is described at
regenerate_lock_files. The plan is items/730/plan-build-file-gate.md of issue #730.

Exit 0 when the change passes, 1 when it is rejected, 2 for an error. Every output line starts with
"build-file-gate: ". The last line says which of the outcomes happened. Just before it, a rejected
or failed run names the rule each failure code breaks and its fix: two lines per distinct code,
"rule <code>: <file> "<section>" G4" and "fix <code>: <text>" (issue 826, plan section 3).
"""
import argparse
import fnmatch
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import xml.parsers.expat

PREFIX = "build-file-gate: "
DEFAULT_ALLOWLIST = "scripts/build-file-allowlist.txt"
DEFAULT_RESTORE_TIMEOUT = 300

PROJECT, SOLUTION, OTHER_SOLUTION, LOCK = "project", "solution", "other-solution", "lock"

# Entry prefixes, by the kind of file that accepts them (plan E4 and R7).
REFERENCE_PREFIXES = ('<PackageReference Include="', '<ProjectReference Include="')
SOLUTION_PREFIXES = ('<Project Path="',)
ENTRY_PREFIXES = REFERENCE_PREFIXES + SOLUTION_PREFIXES

# Order of finding names, which breaks ties between findings at the same path and line (plan E6).
FINDING_NAMES = (
    "file-added", "file-deleted", "file-type-changed", "not-xml", "not-text", "unlisted-line",
    "misplaced-element", "version-override", "lock-without-reference-change", "lock-not-json",
    "lock-not-regenerated",
)

# Where each failure code's rule lives, and what fixes it. The rule pointer test in
# scripts/tests/test_gate_route.py checks that every named section exists.
_G4 = ("docs/agents/factory-merge-autonomy.md", "Merge autonomy", "G4")
RULE_POINTERS = {
    "file-added": _G4 + ("a new build file cannot pass this gate; it merges only with Hari's approval of the "
                         "head commit",),
    "file-deleted": _G4 + ("a deleted or renamed build file cannot pass this gate; it merges only with Hari's "
                           "approval of the head commit",),
    "file-type-changed": _G4 + ("restore the file mode it has on main",),
    "not-text": _G4 + ("make the file a text file",),
    "not-xml": _G4 + ("make the project or solution file well-formed XML",),
    "unlisted-line": _G4 + ("change only lines that add or remove an exact entry of scripts/build-file-allowlist.txt; "
                            "any other line needs Hari's approval of the head commit",),
    "misplaced-element": _G4 + ("put each allowlisted reference on its own line as one element inside an ItemGroup, "
                                "or inside a Folder or Solution element in a .slnx file",),
    "version-override": _G4 + ("remove every VersionOverride attribute from the project file",),
    "lock-without-reference-change": _G4 + ("change a lock file only together with the allowlisted reference change "
                                            "that causes it",),
    "lock-not-json": _G4 + ("regenerate the lock file with dotnet restore and commit it",),
    "lock-not-regenerated": _G4 + ("run dotnet restore for the change and commit exactly the lock files it writes",),
    "error": _G4 + ("fix the command line, the allowlist entry or the repository state the error names, then rerun",),
}

GIT_ENV = {"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_LITERAL_PATHSPECS": "1"}
HUNK = re.compile(rb"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


class GateError(Exception):
    """An error that ends the run with exit 2; the message is the `error:` detail."""


class GateArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        raise GateError("argument error")


class Finding:
    """One reason to reject the change. `side` orders a removed line before an added line."""

    def __init__(self, name, path, line, detail, side=1):
        self.name, self.path, self.line, self.detail, self.side = name, path, line, detail, side

    def sort_key(self):
        return (self.path.encode("utf-8", "surrogateescape"), self.line, self.side, FINDING_NAMES.index(self.name))

    def render(self):
        return f"{PREFIX}FAIL {self.name} {self.path}:{self.line}: {self.detail}"


def emit_pointers(codes):
    """Two lines per distinct code, in order of first appearance; none for an unknown code."""
    for code in dict.fromkeys(codes):
        if code in RULE_POINTERS:
            path, heading, qualifier, fix = RULE_POINTERS[code]
            emit(f'{PREFIX}rule {code}: {path} "{heading}"' + (f" {qualifier}" if qualifier else ""))
            emit(f"{PREFIX}fix {code}: {fix}")


def emit(text):
    sys.stdout.buffer.write((text + "\n").encode("utf-8", "surrogateescape"))
    sys.stdout.buffer.flush()


def subcommand(args):
    """The git subcommand of an argument list, skipping leading `-c <setting>` pairs."""
    index = 0
    while args[index] == "-c":
        index += 2
    return args[index]


def git(args, check=True):
    """Run git with the system and global configuration switched off and return stdout bytes."""
    env = dict(os.environ)
    env.update(GIT_ENV)
    try:
        result = subprocess.run(["git"] + args, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except OSError:
        raise GateError(f"git failed: git {subcommand(args)}")
    if check and result.returncode != 0:
        raise GateError(f"git failed: git {subcommand(args)}")
    return result.stdout if result.returncode == 0 else None


def resolve(commit):
    out = git(["rev-parse", "--verify", "--quiet", "--end-of-options", commit + "^{commit}"], check=False)
    if out is None or not out.strip():
        raise GateError(f"{commit} does not resolve")
    return out.decode("ascii").strip()


def kind_of(path):
    """Return the build-file kind of a path, or None when the path is not a build file (plan E2)."""
    name = path.rsplit("/", 1)[-1].lower()
    if name == "packages.lock.json" or fnmatch.fnmatchcase(name, "packages.*.lock.json"):
        return LOCK
    if name.endswith(".csproj"):
        return PROJECT
    if name.endswith(".slnx"):
        return SOLUTION
    if fnmatch.fnmatchcase(name, "*.sln*"):
        return OTHER_SOLUTION
    return None


def decode_path(raw):
    return raw.decode("utf-8", "surrogateescape")


def changed_build_files(base, head):
    """Return {path: status letter} for each build file that differs between base and head."""
    out = git(["diff", "--name-status", "--no-renames", "-z", base, head])
    fields = out.split(b"\0")
    changed = {}
    for index in range(0, len(fields) - 1, 2):
        path = decode_path(fields[index + 1])
        if kind_of(path):
            changed[path] = fields[index].decode("ascii")[:1]
    return changed


def file_modes(base, head, paths):
    """Return {path: (base mode, head mode)} from the raw diff, for the type-change rule R4."""
    out = git(["diff", "--raw", "--no-renames", "-z", base, head, "--"] + paths)
    fields = out.split(b"\0")
    modes = {}
    for index in range(0, len(fields) - 1, 2):
        meta = fields[index].decode("ascii").split()
        modes[decode_path(fields[index + 1])] = (meta[0].lstrip(":"), meta[1])
    return modes


def diff_command(base, head, paths, context, binary):
    """The E3 diff command. The gate diff and the changed-lines diff differ only in `context`."""
    args = ["-c", "core.quotePath=true", "diff", "--no-color", "--no-ext-diff", "--no-textconv", "--no-renames",
            "--full-index"]
    if binary:
        args.append("--binary")
    # --text keeps a .gitattributes `-diff` rule in the pull request from turning a project file into a binary diff.
    args += ["--text", "--diff-algorithm=myers", "--indent-heuristic", f"--unified={context}", "--src-prefix=a/",
             "--dst-prefix=b/", base, head, "--"]
    return args + paths


def changed_lines(base, head, path):
    """Return (removed, added, binary) for one file: lists of (line number, text bytes), from a zero-context diff.

    A removed line has its base line number and an added line its head line number.
    """
    data = git(diff_command(base, head, [path], 0, True))
    removed, added, binary = [], [], False
    base_line = head_line = None
    for line in data.split(b"\n"):
        hunk = HUNK.match(line)
        if hunk:
            base_line, head_line = int(hunk.group(1)), int(hunk.group(3))
        elif base_line is None:
            if line.startswith(b"GIT binary patch") or line.startswith(b"Binary files "):
                binary = True
        elif line.startswith(b"-"):
            removed.append((base_line, line[1:]))
            base_line += 1
        elif line.startswith(b"+"):
            added.append((head_line, line[1:]))
            head_line += 1
    return removed, added, binary


def blob(rev, path):
    return git(["cat-file", "blob", f"{rev}:{path}"])


def strip_line(raw):
    text = raw.decode("utf-8", "replace")
    if text.endswith("\r"):
        text = text[:-1]
    return text.strip(" \t")


def load_entries(path, valid):
    """Return the entries of the allowlist, or raise an `invalid entry` error."""
    try:
        with open(path, "rb") as handle:
            lines = handle.read().decode("utf-8").split("\n")
    except (OSError, UnicodeDecodeError):
        raise GateError(f"{path}:0: invalid entry")
    entries = []
    for number, raw in enumerate(lines, 1):
        text = raw.strip(" \t\r")
        if not text or text.startswith("#"):
            continue
        if not valid(text):
            raise GateError(f"{path}:{number}: invalid entry")
        entries.append(text)
    return entries


def valid_allowlist_entry(text):
    return text.startswith(ENTRY_PREFIXES) and text.endswith("/>") and "versionoverride" not in text.lower()


class ElementIndex:
    """Which elements start on which line of an XML file, with each element's parent (plan R8).

    expat reports no element for text inside a comment, so a commented-out reference starts nothing.
    """

    def __init__(self, data):
        self.starts = {}
        stack = []
        parser = xml.parsers.expat.ParserCreate()

        def start(name, attributes):
            self.starts.setdefault(parser.CurrentLineNumber, []).append((name, stack[-1] if stack else None))
            stack.append(name)

        parser.StartElementHandler = start
        parser.EndElementHandler = lambda name: stack.pop()
        parser.Parse(data, True)


def parse_xml(data):
    """Return an ElementIndex, or None when the bytes are not UTF-8 or not well-formed XML."""
    try:
        data.decode("utf-8")
        return ElementIndex(data)
    except (UnicodeDecodeError, xml.parsers.expat.ExpatError):
        return None


def judge_modified_file(base, head, path, kind, allowlist, findings):
    """Apply R5 to R8 to one modified project or solution file. Return True when it holds a reference change."""
    removed, added, binary = changed_lines(base, head, path)
    head_data = blob(head, path)
    if kind == PROJECT:
        first = next((n for n, text in enumerate(head_data.split(b"\n"), 1) if b"versionoverride" in text.lower()), None)
        if first:
            findings.append(Finding("version-override", path, first, "VersionOverride"))
    if binary:
        findings.append(Finding("not-text", path, 0, "binary diff"))
        return False
    indexes = {}
    if kind in (PROJECT, SOLUTION):
        for side, data in (("base", blob(base, path)), ("head", head_data)):
            indexes[side] = parse_xml(data)
            if indexes[side] is None:
                findings.append(Finding("not-xml", path, 0, f"not well-formed XML at {side}"))
                return False
    accepted = SOLUTION_PREFIXES if kind == SOLUTION else REFERENCE_PREFIXES if kind == PROJECT else ()
    entries = {entry for entry in allowlist if entry.startswith(accepted)}
    parents = {"ItemGroup"} if kind == PROJECT else {"Folder", "Solution"}
    reference_change = False
    for side, lines, label in (("base", removed, "removed"), ("head", added, "added")):
        for number, raw in lines:
            text = strip_line(raw)
            order = 0 if side == "base" else 1
            if text not in entries:
                findings.append(Finding("unlisted-line", path, number, f"{label} '{text}'", order))
                continue
            tag = re.match(r"<(\w+)", text).group(1)
            starts = indexes[side].starts.get(number, [])
            if len(starts) != 1 or starts[0][0] != tag or starts[0][1] not in parents:
                findings.append(Finding("misplaced-element", path, number, f"{label} '{text}'", order))
            elif kind == PROJECT:
                reference_change = True
    return reference_change


def run_restore(command, directory, timeout):
    """Run one restore command without a shell in `directory`, killing its process group at the timeout."""
    try:
        process = subprocess.Popen(command, cwd=directory, stdout=sys.stderr.fileno(), start_new_session=True)
    except OSError:
        raise GateError("restore command exited 127")
    try:
        code = process.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.wait()
        raise GateError(f"restore command timed out after {timeout} seconds")
    if code != 0:
        raise GateError(f"restore command exited {code}")


def tracked_lock_files(head):
    names = git(["ls-tree", "-r", "-z", "--name-only", head]).split(b"\0")
    return sorted((decode_path(n) for n in names if n and kind_of(decode_path(n)) == LOCK),
                  key=lambda p: p.encode("utf-8", "surrogateescape"))


def default_restore_plan(directory, lock_files):
    """Return (commands, lock files restore cannot produce), per plan E8."""
    commands = [["dotnet", "restore", "Parchwell.slnx", "--force-evaluate"]]
    unproducible = []
    for path in lock_files:
        folder, name = os.path.split(path)
        projects = [f for f in os.listdir(os.path.join(directory, folder)) if f.lower().endswith(".csproj")] \
            if os.path.isdir(os.path.join(directory, folder)) else []
        if name == "packages.linux-x64.lock.json" and len(projects) == 1:
            commands.append(["dotnet", "restore", os.path.join(folder, projects[0]), "-r", "linux-x64",
                             "-p:NuGetLockFilePath=packages.linux-x64.lock.json", "--force-evaluate"])
        elif name != "packages.lock.json":
            unproducible.append(path)
    return commands, unproducible


def load_json(data):
    try:
        return json.dumps(json.loads(data.decode("utf-8")), sort_keys=True)
    except (UnicodeDecodeError, ValueError):
        return None


def regenerate_lock_files(base, head, modified, custom_command, timeout, findings):
    """Plan R9b: compare every lock file at head with what restore writes on main's tree plus the head project files.

    This is the only step that runs a build tool. It runs in a throwaway git worktree of `base`, into which
    only the head content of the changed project and solution files is written. Those files passed every line
    rule first, so they differ from `base` by allowlisted lines only (plan section 9).
    """
    work = tempfile.mkdtemp(prefix="build-file-gate-")
    tree = os.path.join(work, "tree")
    try:
        git(["worktree", "add", "--detach", tree, base])
        for path in modified:
            target = os.path.join(tree, path)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "wb") as handle:
                handle.write(blob(head, path))
        lock_files = tracked_lock_files(head)
        if custom_command:
            commands, unproducible = [shlex.split(custom_command)], []
        else:
            commands, unproducible = default_restore_plan(tree, lock_files)
        for command in commands:
            run_restore(command, tree, timeout)
        for path in lock_files:
            if path in unproducible:
                findings.append(Finding("lock-not-regenerated", path, 0, "differs from restore output"))
                continue
            regenerated = os.path.join(tree, path)
            if not os.path.isfile(regenerated):
                findings.append(Finding("lock-not-regenerated", path, 0, "deleted by restore"))
                continue
            head_json = load_json(blob(head, path))
            with open(regenerated, "rb") as handle:
                after_json = load_json(handle.read())
            if head_json is None:
                findings.append(Finding("lock-not-json", path, 0, "not JSON at head"))
            elif after_json is None:
                findings.append(Finding("lock-not-json", path, 0, "not JSON after restore"))
            elif head_json != after_json:
                findings.append(Finding("lock-not-regenerated", path, 0, "differs from restore output"))
        tracked = set(lock_files)
        for folder, names, files in os.walk(tree):
            if ".git" in names:
                names.remove(".git")
            for name in files:
                relative = os.path.relpath(os.path.join(folder, name), tree).replace(os.sep, "/")
                if kind_of(relative) == LOCK and relative not in tracked:
                    findings.append(Finding("lock-not-regenerated", relative, 0, "untracked"))
    finally:
        git(["worktree", "remove", "--force", tree], check=False)
        shutil.rmtree(work, ignore_errors=True)
        git(["worktree", "prune"], check=False)


def check(arguments):
    base, head = resolve(arguments.base), resolve(arguments.head)
    changed = changed_build_files(base, head)
    if not changed:
        emit(PREFIX + "no build files changed")
        return 0
    allowlist = load_entries(arguments.allowlist, valid_allowlist_entry)

    findings = []
    modes = file_modes(base, head, list(changed))
    reference_change = False
    modified_locks, modified_sources = [], []
    for path, status in changed.items():
        kind = kind_of(path)
        if status == "A":
            findings.append(Finding("file-added", path, 0, "added"))
        elif status == "D":
            findings.append(Finding("file-deleted", path, 0, "deleted"))
        elif status == "T" or modes[path][0] != modes[path][1]:
            findings.append(Finding("file-type-changed", path, 0, f"mode {modes[path][0]} to {modes[path][1]}"))
        elif kind == LOCK:
            modified_locks.append(path)
            if changed_lines(base, head, path)[2]:
                findings.append(Finding("not-text", path, 0, "binary diff"))
        else:
            modified_sources.append(path)
            if judge_modified_file(base, head, path, kind, allowlist, findings):
                reference_change = True
    if modified_locks and not reference_change:
        for path in modified_locks:
            findings.append(Finding("lock-without-reference-change", path, 0,
                                    "no allowlisted reference change in this diff"))
    if not findings and (reference_change or modified_locks):
        regenerate_lock_files(base, head, modified_sources, arguments.restore_command,
                              arguments.restore_timeout, findings)
    if findings:
        ordered = sorted(findings, key=Finding.sort_key)
        for finding in ordered:
            emit(finding.render())
        emit_pointers(finding.name for finding in ordered)
        emit(f"{PREFIX}rejected: findings {len(findings)}")
        return 1
    emit(f"{PREFIX}passed: {len(changed)} build files checked")
    return 0


def positive_seconds(text):
    value = int(text)
    if value < 1:
        raise ValueError(text)
    return value


def main(argv):
    parser = GateArgumentParser(prog="build-file-gate.py")
    commands = parser.add_subparsers(dest="command", required=True, parser_class=GateArgumentParser)
    sub = commands.add_parser("check")
    sub.add_argument("--base", required=True)
    sub.add_argument("--head", required=True)
    sub.add_argument("--allowlist", default=DEFAULT_ALLOWLIST)
    sub.add_argument("--restore-command")
    sub.add_argument("--restore-timeout", type=positive_seconds, default=DEFAULT_RESTORE_TIMEOUT)
    try:
        arguments = parser.parse_args(argv)
        return check(arguments)
    except GateError as error:
        emit_pointers(["error"])
        emit(f"{PREFIX}error: {error}")
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
