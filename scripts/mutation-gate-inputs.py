#!/usr/bin/env python3
"""Reject a pull request that could weaken the verifier mutation gate.

The check compares three data files in tests/Parchwell.Verifier.Tests/Mutation/
and the Verifier test project's mutation-only build list with the commit the
pull request branched from. It reads repository content only through git
objects. It never opens a path in the working tree and never imports, builds or
runs a file of the repository. M is the comparison commit and H is the head.

  python3 scripts/mutation-gate-inputs.py check --base <rev> --head <rev>
  python3 scripts/mutation-gate-inputs.py check --merge-group --head <rev>

With --base, M is the merge base of <rev> and H. With --merge-group, M is the
first parent of H, and H must be a commit with exactly two parents.

Rules. B(path) is the file at M and Hd(path) is the file at H. Strict JSON
means UTF-8 text that parses, with no duplicate object key and no NaN or
Infinity. The three data files are stryker-c5-config.json,
c5-runtime-qualification.json and c5-fast-suite-excluded.json.

R1. A data file that is absent at M is not checked by R3 to R9.
R2. A data file present at M and absent at H fails as deleted_input. A data
    file at H that is not strict JSON fails as invalid_json, and no other rule
    applies to it.
R3. The config at H must be an object whose only key is stryker-config, which
    is an object whose thresholds is an object and whose mutate is an array of
    strings. Otherwise config_shape, and R4 to R7 do not apply.
R4. Each key under thresholds at M must be present at H as a number that is not
    lower. Otherwise threshold_lowered.
R5. Each mutate entry at M must still be in mutate at H, in any order.
    Otherwise mutate_removed.
R6. A mutate entry that starts with "!" at H and is not in mutate at M fails as
    mutate_exclusion_added.
R7. Every other key of stryker-config must be equal at M and H, present or
    absent on both sides. Otherwise config_setting_changed.
R8. The qualification file at H must be an object (else qualification_shape)
    whose budget_seconds is an int, not a bool, and not greater than at M.
    Otherwise budget_raised. No other key of that file is compared.
R9. The excluded file at H must be an array of strings (else excluded_shape)
    that keeps every entry it has at M. Otherwise excluded_entry_removed.
R10. The removed patterns are the Remove values, split on ";", of the Compile
    elements inside an ItemGroup whose Condition names
    ParchwellVerifierMutationOnly and not ParchwellVerifierMutationFullSuite,
    in the Verifier test project file at M and at H. A renamed .cs file that
    git reports (50 percent similarity) and whose new path matches a removed
    pattern while its old path matches none fails as mutation_removed_test_added.
    "**/" matches zero or more whole directories and "*" matches any characters
    except "/". A new file at such a path is not a move and passes.
R11. Removed (issue #752).
R12. Removed (issue #752).
R13. These end with exit 2 and never pass: a merge base that git cannot find, a
    revision that does not resolve, --merge-group with a head that does not
    have exactly two parents, both or neither of --base and --merge-group, any
    failed git command, a data file at M that is not strict JSON or has no
    compared value of the type R4, R5, R7, R8 or R9 needs, and no removed
    pattern at M or none at H.
R14. The workflow step runs this script through scripts/gate-route.py, which
    decides the step's exit (docs/agents/factory-merge-autonomy.md "Merge autonomy").
R15. Every git diff runs with no attribute or configuration file from the work
    tree, the user or the system, and with --text, so a committed
    .gitattributes cannot change a rename. Raw blob reads apply no
    attribute.

Exit codes: 0 pass, 1 rejected, 2 error.

A rejected run names, before its last line, the rule each failure name breaks
and its fix: two lines per distinct name, "rule <name>: <file> "<section>" G3"
and "fix <name>: <text>". An error does the same after its line on standard
error, with the name "error" (issue 826, plan section 3).
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

# Where each failure name's rule lives, and what fixes it. The rule pointer test in
# scripts/tests/test_gate_route.py checks that every named section exists.
_G3 = ("docs/agents/factory-merge-autonomy.md", "Merge autonomy", "G3")
RULE_POINTERS = {
    "deleted_input": _G3 + ("restore the deleted mutation gate input file",),
    "invalid_json": _G3 + ("make the file strict JSON",),
    "config_shape": _G3 + ("restore the shape that stryker-c5-config.json has on main",),
    "threshold_lowered": _G3 + ("set each threshold to at least its value on main",),
    "mutate_removed": _G3 + ("restore the removed mutate entry",),
    "mutate_exclusion_added": _G3 + ("remove the added mutate entry that starts with !",),
    "config_setting_changed": _G3 + ("restore the setting to its value on main",),
    "qualification_shape": _G3 + ("make c5-runtime-qualification.json a JSON object",),
    "budget_raised": _G3 + ("set budget_seconds to an integer no higher than its value on main",),
    "excluded_shape": _G3 + ("make c5-fast-suite-excluded.json a JSON array of strings",),
    "excluded_entry_removed": _G3 + ("restore the removed entry of c5-fast-suite-excluded.json",),
    "mutation_removed_test_added": _G3 + ("do not move an existing .cs file into a path the mutation-only build "
                                          "removes; add a new file there instead",),
    "error": _G3 + ("fix the command line, fetch the comparison commit, or repair the input the error names, "
                    "then rerun",),
}


def pointer_lines(names):
    """Two lines per distinct name, in order of first appearance; none for an unknown name."""
    lines = []
    for name in dict.fromkeys(names):
        if name in RULE_POINTERS:
            path, heading, qualifier, fix = RULE_POINTERS[name]
            lines.append(f'mutation-gate-inputs: rule {name}: {path} "{heading}"' + (f" {qualifier}" if qualifier else ""))
            lines.append(f"mutation-gate-inputs: fix {name}: {fix}")
    return lines

CONFIG = "tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json"
QUALIFICATION = "tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json"
EXCLUDED = "tests/Parchwell.Verifier.Tests/Mutation/c5-fast-suite-excluded.json"
PROJECT = "tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj"
TEST_ROOT = "tests/Parchwell.Verifier.Tests/"


class GateError(Exception):
    """An error that fails closed with exit code 2."""


class Context:
    def __init__(self, scratch):
        self.scratch = scratch

    def diff_env(self):
        env = dict(os.environ)
        env.update(
            GIT_WORK_TREE=self.scratch,
            GIT_INDEX_FILE=os.path.join(self.scratch, "no-index"),
            GIT_ATTR_NOSYSTEM="1",
            GIT_CONFIG_NOSYSTEM="1",
            GIT_CONFIG_GLOBAL="/dev/null",
        )
        return env


def run_git(args, env=None):
    try:
        proc = subprocess.run(
            ["git"] + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env
        )
    except OSError as exc:
        raise GateError(f"cannot run git: {exc}")
    if proc.returncode != 0:
        message = proc.stderr.decode("utf-8", "replace").strip()
        raise GateError(f"git {' '.join(args[:3])} failed: {message}")
    return proc.stdout


def resolve(rev):
    out = run_git(["rev-parse", "--verify", "--quiet", rev + "^{commit}"])
    return out.decode().strip()


def parents(commit):
    return run_git(["rev-list", "--parents", "-n", "1", commit]).decode().split()[1:]


def read_blob(commit, path):
    """Return the blob bytes of path at commit, or None when it is absent."""
    listing = run_git(["ls-tree", "-z", commit, "--", path])
    if not listing:
        return None
    return run_git(["cat-file", "blob", f"{commit}:{path}"])


class StrictJsonError(ValueError):
    pass


def _no_duplicates(pairs):
    seen = {}
    for key, value in pairs:
        if key in seen:
            raise StrictJsonError(f"duplicate key {key!r}")
        seen[key] = value
    return seen


def _no_constant(name):
    raise StrictJsonError(f"constant {name} is not allowed")


def parse_strict(data):
    try:
        text = data.decode("utf-8")
        return json.loads(text, object_pairs_hook=_no_duplicates, parse_constant=_no_constant)
    except (UnicodeDecodeError, ValueError) as exc:
        raise StrictJsonError(str(exc).replace("\n", " "))


def canon(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def is_string_array(value):
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def load_base(commit, path):
    """Return (present, value) for a data file at M; error when it is unusable."""
    data = read_blob(commit, path)
    if data is None:
        return None
    try:
        return (parse_strict(data),)
    except StrictJsonError as exc:
        raise GateError(f"{path} at the comparison commit is not strict JSON: {exc}")


def pattern_regex(pattern):
    out = []
    i = 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out.append("(?:[^/]+/)*")
            i += 3
        elif pattern[i] == "*":
            out.append("[^/]*")
            i += 1
        else:
            out.append(re.escape(pattern[i]))
            i += 1
    return re.compile("".join(out))


def removed_patterns(commit):
    data = read_blob(commit, PROJECT)
    if data is None:
        raise GateError(f"{PROJECT} is absent at {commit}")
    try:
        root = ET.fromstring(data)
    except ET.ParseError as exc:
        raise GateError(f"{PROJECT} is not XML: {exc}")
    patterns = []
    for group in root.iter():
        if group.tag.rsplit("}", 1)[-1] != "ItemGroup":
            continue
        condition = group.get("Condition", "")
        if "ParchwellVerifierMutationOnly" not in condition:
            continue
        if "ParchwellVerifierMutationFullSuite" in condition:
            continue
        for element in group:
            if element.tag.rsplit("}", 1)[-1] != "Compile":
                continue
            for part in element.get("Remove", "").split(";"):
                part = part.strip()
                if part and part not in patterns:
                    patterns.append(part)
    if not patterns:
        raise GateError(f"no mutation-only Compile Remove pattern in {PROJECT} at {commit}")
    return patterns


def renames(ctx, base, head):
    out = run_git(
        [
            "-c", "core.attributesFile=/dev/null",
            "-c", "diff.renames=true",
            "diff", "--name-status", "-z", "--text", "--find-renames=50%", base, head, "--", TEST_ROOT,
        ],
        env=ctx.diff_env(),
    )
    tokens = out.decode("utf-8", "surrogateescape").split("\0")
    found = []
    i = 0
    while i < len(tokens) and tokens[i]:
        status = tokens[i]
        if status[0] in "RC":
            if status[0] == "R":
                found.append((tokens[i + 1], tokens[i + 2]))
            i += 3
        else:
            i += 2
    return found


def check_config(base, head, fails):
    path = CONFIG
    old = load_base(base, path)
    if old is None:
        return
    old = old[0]
    if not (
        isinstance(old, dict)
        and isinstance(old.get("stryker-config"), dict)
        and isinstance(old["stryker-config"].get("thresholds"), dict)
        and all(is_number(v) for v in old["stryker-config"]["thresholds"].values())
        and is_string_array(old["stryker-config"].get("mutate"))
    ):
        raise GateError(f"{path} at the comparison commit lacks thresholds or mutate of the expected type")
    raw = read_blob(head, path)
    if raw is None:
        fails.append(("deleted_input", path, "absent at head"))
        return
    try:
        new = parse_strict(raw)
    except StrictJsonError as exc:
        fails.append(("invalid_json", path, str(exc)))
        return
    shape = None
    if not isinstance(new, dict) or set(new) != {"stryker-config"}:
        shape = "top-level keys"
    elif not isinstance(new["stryker-config"], dict):
        shape = "stryker-config"
    elif not isinstance(new["stryker-config"].get("thresholds"), dict):
        shape = "thresholds"
    elif not is_string_array(new["stryker-config"].get("mutate")):
        shape = "mutate"
    if shape:
        fails.append(("config_shape", path, shape))
        return
    old_cfg, new_cfg = old["stryker-config"], new["stryker-config"]
    for key, old_value in old_cfg["thresholds"].items():
        if key not in new_cfg["thresholds"]:
            fails.append(("threshold_lowered", path, f"{key} {canon(old_value)} -> missing"))
            continue
        new_value = new_cfg["thresholds"][key]
        if not is_number(new_value) or new_value < old_value:
            fails.append(
                ("threshold_lowered", path, f"{key} {canon(old_value)} -> {canon(new_value)}")
            )
    for entry in sorted(set(old_cfg["mutate"]) - set(new_cfg["mutate"])):
        fails.append(("mutate_removed", path, entry))
    for entry in sorted(set(new_cfg["mutate"]) - set(old_cfg["mutate"])):
        if entry.startswith("!"):
            fails.append(("mutate_exclusion_added", path, entry))
    for key in sorted((set(old_cfg) | set(new_cfg)) - {"thresholds", "mutate"}):
        if (key in old_cfg) != (key in new_cfg) or canon(old_cfg.get(key)) != canon(new_cfg.get(key)):
            fails.append(("config_setting_changed", path, key))


def check_qualification(base, head, fails):
    path = QUALIFICATION
    old = load_base(base, path)
    if old is None:
        return
    old = old[0]
    if not (
        isinstance(old, dict)
        and isinstance(old.get("budget_seconds"), int)
        and not isinstance(old["budget_seconds"], bool)
    ):
        raise GateError(f"{path} at the comparison commit lacks an integer budget_seconds")
    raw = read_blob(head, path)
    if raw is None:
        fails.append(("deleted_input", path, "absent at head"))
        return
    try:
        new = parse_strict(raw)
    except StrictJsonError as exc:
        fails.append(("invalid_json", path, str(exc)))
        return
    if not isinstance(new, dict):
        fails.append(("qualification_shape", path, "not an object"))
        return
    present = "budget_seconds" in new
    value = new.get("budget_seconds")
    if (
        not present
        or isinstance(value, bool)
        or not isinstance(value, int)
        or value > old["budget_seconds"]
    ):
        shown = canon(value) if present else "missing"
        fails.append(("budget_raised", path, f"{old['budget_seconds']} -> {shown}"))


def check_excluded(base, head, fails):
    path = EXCLUDED
    old = load_base(base, path)
    if old is None:
        return
    old = old[0]
    if not is_string_array(old):
        raise GateError(f"{path} at the comparison commit is not an array of strings")
    raw = read_blob(head, path)
    if raw is None:
        fails.append(("deleted_input", path, "absent at head"))
        return
    try:
        new = parse_strict(raw)
    except StrictJsonError as exc:
        fails.append(("invalid_json", path, str(exc)))
        return
    if not is_string_array(new):
        fails.append(("excluded_shape", path, "not an array of strings"))
        return
    for entry in sorted(set(old) - set(new)):
        fails.append(("excluded_entry_removed", path, entry))


def check_moves(ctx, base, head, fails):
    patterns = removed_patterns(base)
    for pattern in removed_patterns(head):
        if pattern not in patterns:
            patterns.append(pattern)
    compiled = [(p, pattern_regex(p)) for p in patterns]

    def first_match(path):
        relative = path[len(TEST_ROOT):]
        for pattern, regex in compiled:
            if regex.fullmatch(relative):
                return pattern
        return None

    for old_path, new_path in renames(ctx, base, head):
        if not new_path.endswith(".cs"):
            continue
        pattern = first_match(new_path)
        if pattern and first_match(old_path) is None:
            fails.append(("mutation_removed_test_added", new_path, f"{pattern} from {old_path}"))


def comparison_commit(args):
    head = resolve(args.head)
    if not head:
        raise GateError(f"revision {args.head} does not resolve")
    if args.merge_group:
        found = parents(head)
        if len(found) != 2:
            raise GateError(f"{args.head} has {len(found)} parents, a merge group commit has 2")
        return found[0], head
    base = resolve(args.base)
    if not base:
        raise GateError(f"revision {args.base} does not resolve")
    merge_base = run_git(["merge-base", base, head]).decode().strip()
    if not merge_base:
        raise GateError("no merge base")
    return merge_base, head


def command_check(args, ctx):
    base, head = comparison_commit(args)
    fails = []
    check_config(base, head, fails)
    check_qualification(base, head, fails)
    check_excluded(base, head, fails)
    check_moves(ctx, base, head, fails)
    ordered = sorted(fails, key=lambda f: (f[1], f[0], f[2]))
    lines = [f"FAIL {name} {path}: {detail}" for name, path, detail in ordered]
    if lines:
        count = len(lines)
        lines += pointer_lines(name for name, _, _ in ordered)
        lines.append(f"mutation-gate-inputs: rejected ({count} failures)")
    else:
        lines.append("mutation-gate-inputs: pass")
    print("\n".join(lines))
    return 1 if fails else 0


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise GateError(message)


def main(argv):
    parser = Parser(prog="mutation-gate-inputs.py", add_help=False)
    sub = parser.add_subparsers(dest="command")
    p = sub.add_parser("check", add_help=False)
    p.add_argument("--base")
    p.add_argument("--merge-group", action="store_true")
    p.add_argument("--head", required=True)
    try:
        args = parser.parse_args(argv)
        if args.command is None:
            raise GateError("the command check is required")
        if bool(args.base) == bool(args.merge_group):
            raise GateError("give exactly one of --base and --merge-group")
        with tempfile.TemporaryDirectory(prefix="mutation-gate-inputs-") as scratch:
            ctx = Context(scratch)
            return command_check(args, ctx)
    except GateError as exc:
        print(f"mutation-gate-inputs: error: {exc}", file=sys.stderr)
        for line in pointer_lines(["error"]):
            print(line, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
