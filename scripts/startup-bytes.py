#!/usr/bin/env python3
"""Measure the bytes each session role reads at startup, and fail when a budget differs.

A "cell" is one session role (planning, plan check, implementation, cold review,
control session) under one tool (Claude Code, Codex, Antigravity). Each cell
lists the repository files that role loads or is told to read before it starts
work. The cell's measured value is the sum of those files' UTF-8 byte counts,
whole files, read as git objects at one revision.

The declared reads and the budgets live in the one ```json block of
docs/engineering/startup-budgets.md. `measure` prints the 15 measured values;
`check` fails when any measured value differs from its budget, in either
direction, so a cut lowers the budget and growth raises it in the same pull
request (#826 decision 7580792334 point 5; #821 decision 7583855694 point 1).
`check` also fails when a skill's read sentence names a file that the role's
cells do not count, so a new startup read cannot go unmeasured.

The script reads counted files only through git at the given revision, never
from the working tree. It writes nothing and uses only the standard library.
Contract: items/821/plan-startup-bytes.md on the plan branch claude/821-plan.
"""

import json
import re
import subprocess
import sys


MANIFEST_PATH = "docs/engineering/startup-budgets.md"
ROLES = ["planning", "plan-check", "implementation", "cold-review", "control-session"]
TOOLS = ["claude-code", "codex", "antigravity"]
SKILLS = {
    "planning": ".agents/skills/plan-pr/SKILL.md",
    "plan-check": ".agents/skills/plan-check/SKILL.md",
    "implementation": ".agents/skills/implement-plan/SKILL.md",
    "cold-review": ".agents/skills/repo-review/SKILL.md",
    "control-session": ".agents/skills/control-session/SKILL.md",
}
LOADING_VALUES = ("verified", "assumption")
REGULAR_FILE_MODES = ("100644", "100755")

# A repository path named in a skill's read sentence: root AGENTS.md or
# CLAUDE.md, or a Markdown file directly under docs/agents/. The look-behind and
# look-ahead stop a match inside a longer path or file name, such as
# xdocs/agents/a.md or docs/agents/b.mdx; a trailing full stop is allowed.
READ_PATH_RE = re.compile(
    r"(?<![A-Za-z0-9_./-])((?:AGENTS|CLAUDE)\.md|docs/agents/[A-Za-z0-9_.-]+\.md)(?![A-Za-z0-9_/-])"
)
COLD_REVIEW_ROW_PREFIX = "| anything |"

FIX_BUDGET_SOURCE = "(#826 decision 7580792334 point 5)"
NOTE_LINE = (
    "Whole files are counted where a role is pointed at a section of a file "
    "(#826 decision 7580792334 point 2). Unverified loads counts reads labelled assumption."
)


class UsageError(Exception):
    """A problem with the command line, the revision or the manifest: exit 2."""


def fail_usage(text):
    raise UsageError(text)


# ---------------------------------------------------------------- git access


def git(args, check=True):
    """Run git in the current directory and return its completed process (bytes)."""
    result = subprocess.run(["git", *args], capture_output=True)
    if check and result.returncode != 0:
        detail = result.stderr.decode("utf-8", "replace").strip()
        raise RuntimeError(f"git {' '.join(args)} failed: {detail}")
    return result


def resolve_commit(rev):
    result = git(["rev-parse", "--verify", "--quiet", f"{rev}^{{commit}}"], check=False)
    if result.returncode != 0:
        fail_usage(f"bad-revision {rev}")
    return result.stdout.decode("ascii").strip()


def tree_entry(commit, path):
    """Return (mode, object id) of path at commit, or None when it is absent.

    `git ls-tree` with an exact path names the entry itself, so a directory comes
    back as one tree entry rather than its children.
    """
    result = git(["ls-tree", "-z", "--full-tree", commit, "--", path])
    for record in result.stdout.split(b"\0"):
        if not record:
            continue
        meta, _, name = record.partition(b"\t")
        if name.decode("utf-8", "surrogateescape") != path:
            continue
        mode, _kind, oid = meta.decode("ascii").split(" ")
        return mode, oid
    return None


def read_blob(oid):
    return git(["cat-file", "blob", oid]).stdout


def blob_size(oid):
    return int(git(["cat-file", "-s", oid]).stdout.decode("ascii").strip())


# ---------------------------------------------------------------- manifest


def split_lines(text):
    """Split on newline and drop one trailing carriage return from each line."""
    return [line[:-1] if line.endswith("\r") else line for line in text.split("\n")]


def extract_json_block(text, label):
    lines = split_lines(text)
    openings = [index for index, line in enumerate(lines) if line == "```json"]
    closing = None
    if len(openings) == 1:
        for index in range(openings[0] + 1, len(lines)):
            if lines[index] == "```":
                closing = index
                break
    if closing is None:
        fail_usage(f"manifest-invalid {label}: expected exactly one closed ```json block")
    return "\n".join(lines[openings[0] + 1 : closing])


def reject_duplicate_keys(pairs):
    seen = {}
    for key, value in pairs:
        if key in seen:
            raise ValueError(f"duplicate key {key!r}")
        seen[key] = value
    return seen


def reject_constant(name):
    raise ValueError(f"{name} is not allowed")


def is_int(value):
    # bool is a subclass of int in Python; a budget or version of true is invalid.
    return isinstance(value, int) and not isinstance(value, bool)


def invalid(location, reason):
    fail_usage(f"manifest-invalid {location}: {reason}")


def require_exact_keys(obj, keys, location):
    if not isinstance(obj, dict):
        invalid(location, "expected an object")
    if set(obj) != set(keys):
        invalid(location, f"expected exactly the keys {sorted(keys)}")


def valid_repo_path(path):
    if not isinstance(path, str) or not path or path.startswith("/"):
        return False
    return all(segment not in ("", ".", "..") for segment in path.split("/"))


def parse_manifest(raw, label, need_budget):
    """Parse and validate the manifest page; return its cells in manifest order."""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        invalid(label, "not UTF-8")
    block = extract_json_block(text, label)
    try:
        data = json.loads(
            block, object_pairs_hook=reject_duplicate_keys, parse_constant=reject_constant
        )
    except ValueError as error:
        invalid(label, f"bad JSON: {error}")

    require_exact_keys(data, ["version", "roles", "tools", "skills", "cells"], "manifest")
    if not is_int(data["version"]) or data["version"] != 1:
        invalid("version", "expected 1")
    if data["roles"] != ROLES:
        invalid("roles", f"expected {ROLES}")
    if data["tools"] != TOOLS:
        invalid("tools", f"expected {TOOLS}")
    require_exact_keys(data["skills"], ROLES, "skills")
    for role in ROLES:
        if data["skills"][role] != SKILLS[role]:
            invalid(f"skills.{role}", f"expected {SKILLS[role]}")

    require_exact_keys(data["cells"], ROLES, "cells")
    cells = []
    for role in ROLES:
        require_exact_keys(data["cells"][role], TOOLS, f"cells.{role}")
        for tool in TOOLS:
            location = f"cells.{role}.{tool}"
            cell = data["cells"][role][tool]
            if not isinstance(cell, dict) or "reads" not in cell:
                invalid(location, "expected an object with reads")
            if not set(cell) <= {"reads", "budget"}:
                invalid(location, "only reads and budget are allowed")
            budget = cell.get("budget")
            if "budget" in cell and (not is_int(budget) or budget < 0):
                invalid(f"{location}.budget", "expected a non-negative integer")
            if need_budget and "budget" not in cell:
                invalid(location, "budget required")
            reads = cell["reads"]
            if not isinstance(reads, list) or not reads:
                invalid(f"{location}.reads", "expected a non-empty array")
            paths = []
            for index, entry in enumerate(reads):
                entry_location = f"{location}.reads[{index}]"
                require_exact_keys(entry, ["path", "loading", "basis"], entry_location)
                if not valid_repo_path(entry["path"]):
                    invalid(f"{entry_location}.path", "expected a repository-relative path")
                if entry["loading"] not in LOADING_VALUES:
                    invalid(f"{entry_location}.loading", "expected verified or assumption")
                if not isinstance(entry["basis"], str) or not entry["basis"]:
                    invalid(f"{entry_location}.basis", "expected a non-empty string")
                if entry["path"] in paths:
                    invalid(f"{entry_location}.path", f"duplicate path {entry['path']}")
                paths.append(entry["path"])
            cells.append({"role": role, "tool": tool, "reads": reads, "budget": budget})
    return cells


def load_manifest(commit, manifest_arg, need_budget):
    if manifest_arg is None:
        result = git(["show", f"{commit}:{MANIFEST_PATH}"], check=False)
        if result.returncode != 0:
            fail_usage(f"manifest-missing {commit}:{MANIFEST_PATH}")
        return parse_manifest(result.stdout, MANIFEST_PATH, need_budget)
    try:
        with open(manifest_arg, "rb") as handle:
            raw = handle.read()
    except OSError:
        fail_usage(f"manifest-missing {manifest_arg}")
    return parse_manifest(raw, manifest_arg, need_budget)


# ---------------------------------------------------------------- measurement


def measure_file(commit, path, cache):
    """Return (bytes, None) for a countable file, or (None, finding kind)."""
    if path not in cache:
        entry = tree_entry(commit, path)
        if entry is None:
            cache[path] = (None, "missing-file")
        elif entry[0] not in REGULAR_FILE_MODES:
            cache[path] = (None, "not-regular-file")
        else:
            data = read_blob(entry[1])
            try:
                data.decode("utf-8")
            except UnicodeDecodeError:
                cache[path] = (None, "not-utf8")
            else:
                cache[path] = (blob_size(entry[1]), None)
    return cache[path]


FILE_FIXES = {
    "missing-file": "correct the path in docs/engineering/startup-budgets.md or restore the file",
    "not-regular-file": "name the regular file the role reads, not a symbolic link or directory",
    "not-utf8": "save the file as UTF-8",
}


def measure_cells(commit, cells):
    """Fill each cell's measured bytes, per-read sizes and file findings."""
    cache = {}
    for cell in cells:
        cell["sizes"] = []
        cell["findings"] = []
        for entry in cell["reads"]:
            size, kind = measure_file(commit, entry["path"], cache)
            cell["sizes"].append(size)
            if kind is not None:
                cell["findings"].append(
                    f"startup-bytes: FAIL {kind} role={cell['role']} tool={cell['tool']} "
                    f"path={entry['path']} fix: {FILE_FIXES[kind]}"
                )
        cell["measured"] = sum(size for size in cell["sizes"] if size is not None)


def extraction_text(commit, role):
    """The skill lines whose paths are checked: the first body line, plus the
    cold-review rubric's `anything` row."""
    skill = SKILLS[role]
    result = git(["show", f"{commit}:{skill}"], check=False)
    if result.returncode != 0:
        fail_usage(f"extraction-failed {skill}: file not found")
    try:
        lines = split_lines(result.stdout.decode("utf-8"))
    except UnicodeDecodeError:
        fail_usage(f"extraction-failed {skill}: not UTF-8")
    if not lines or lines[0] != "---":
        fail_usage(f"extraction-failed {skill}: no YAML front matter")
    end = next((i for i in range(1, len(lines)) if lines[i] == "---"), None)
    if end is None:
        fail_usage(f"extraction-failed {skill}: front matter not closed")
    body = next((line for line in lines[end + 1 :] if line.strip()), None)
    if body is None:
        fail_usage(f"extraction-failed {skill}: no non-empty body line")
    texts = [body]
    if role == "cold-review":
        row = next((line for line in lines if line.startswith(COLD_REVIEW_ROW_PREFIX)), None)
        if row is None:
            fail_usage(f"extraction-failed {skill}: no line starting {COLD_REVIEW_ROW_PREFIX}")
        texts.append(row)
    return texts


def undeclared_reads(commit, cells):
    findings = []
    for role in ROLES:
        named = set()
        for text in extraction_text(commit, role):
            named.update(READ_PATH_RE.findall(text))
        role_cells = [cell for cell in cells if cell["role"] == role]
        for path in sorted(named):
            if not all(any(e["path"] == path for e in cell["reads"]) for cell in role_cells):
                findings.append(
                    f"startup-bytes: FAIL undeclared-read role={role} path={path} "
                    f"source={SKILLS[role]} fix: add {path} to every cell of role {role} in "
                    f"docs/engineering/startup-budgets.md and set those budgets to the new "
                    f"measured values"
                )
    return findings


def budget_findings(cells):
    findings = []
    for cell in cells:
        if cell["findings"]:
            continue
        measured, budget = cell["measured"], cell["budget"]
        where = f"role={cell['role']} tool={cell['tool']} measured={measured} budget={budget}"
        if measured > budget:
            findings.append(
                f"startup-bytes: FAIL over-budget {where} fix: remove the growth, or set this "
                f"cell's budget to {measured} in docs/engineering/startup-budgets.md in this "
                f"pull request {FIX_BUDGET_SOURCE}"
            )
        elif measured < budget:
            findings.append(
                f"startup-bytes: FAIL under-budget {where} fix: set this cell's budget to "
                f"{measured} in docs/engineering/startup-budgets.md in this pull request "
                f"{FIX_BUDGET_SOURCE}"
            )
    return findings


# ---------------------------------------------------------------- commands


def render_table(cells, details):
    lines = [
        "| Role | Tool | Bytes | Files | Unverified loads |",
        "|---|---|---|---|---|",
    ]
    for cell in cells:
        assumed = sum(1 for entry in cell["reads"] if entry["loading"] == "assumption")
        lines.append(
            f"| {cell['role']} | {cell['tool']} | {cell['measured']} | "
            f"{len(cell['reads'])} | {assumed} |"
        )
    lines += ["", NOTE_LINE]
    if details:
        lines += ["", "| Role | Tool | Path | Bytes | Loading |", "|---|---|---|---|---|"]
        for cell in cells:
            for entry, size in zip(cell["reads"], cell["sizes"]):
                lines.append(
                    f"| {cell['role']} | {cell['tool']} | {entry['path']} | {size} | "
                    f"{entry['loading']} |"
                )
    return "\n".join(lines) + "\n"


def run(command, rev, manifest_arg, details):
    commit = resolve_commit(rev)
    cells = load_manifest(commit, manifest_arg, need_budget=(command == "check"))
    undeclared = undeclared_reads(commit, cells)
    measure_cells(commit, cells)
    file_findings = [line for cell in cells for line in cell["findings"]]

    if command == "measure":
        findings = file_findings + undeclared
        if findings:
            sys.stderr.write("".join(line + "\n" for line in findings))
            return 1
        sys.stdout.write(render_table(cells, details))
        return 0

    findings = file_findings + undeclared + budget_findings(cells)
    out = [*findings]
    if findings:
        out.append(f"startup-bytes: FAIL {len(findings)} findings")
    else:
        out.append(f"startup-bytes: PASS {len(cells)} cells")
    sys.stdout.write("".join(line + "\n" for line in out))
    return 1 if findings else 0


def parse_args(argv):
    """Parse `measure|check --rev R [--manifest P] [--details]`.

    argparse is not used because its errors do not carry the contract's
    `startup-bytes: error:` prefix.
    """
    if not argv or argv[0] not in ("measure", "check"):
        fail_usage("expected a subcommand: measure or check")
    command, rest = argv[0], argv[1:]
    options = {"--rev": None, "--manifest": None}
    details = False
    index = 0
    while index < len(rest):
        arg = rest[index]
        name, has_value, value = arg.partition("=")
        if name in options:
            if not has_value:
                index += 1
                if index >= len(rest):
                    fail_usage(f"{name} needs a value")
                value = rest[index]
            if options[name] is not None:
                fail_usage(f"{name} given twice")
            options[name] = value
        elif arg == "--details" and command == "measure":
            details = True
        else:
            fail_usage(f"unknown argument {arg}")
        index += 1
    if options["--rev"] is None:
        fail_usage("--rev is required")
    return command, options["--rev"], options["--manifest"], details


def main(argv):
    try:
        command, rev, manifest_arg, details = parse_args(argv)
        return run(command, rev, manifest_arg, details)
    except UsageError as error:
        sys.stderr.write(f"startup-bytes: error: {error}\n")
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
