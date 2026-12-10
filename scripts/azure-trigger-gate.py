#!/usr/bin/env python3
"""Fail when a workflow that reaches Azure can run on a pull request or merge group.

AGENTS.md hard safety rule 9 bars pull_request, pull_request_target and
merge_group triggers on any workflow that reaches Azure. A workflow "reaches
Azure" when it carries at least one marker defined in markers() below.
The script reads only files under <root>/.github/workflows. It never imports,
runs or builds them, and it makes no network call.

Rule pointers. After the findings, and after an error line, the script writes
two lines to standard error for each distinct code: "rule <code>:" names the
file, the section and the rule, and "fix <code>:" says what to do next.
RULE_POINTERS holds them.
"""

import argparse
import os
import re
import sys

PREFIX = "azure-trigger-gate: "
FORBIDDEN_EVENTS = ("pull_request", "pull_request_target", "merge_group")
ENVIRONMENT_MARKERS = {
    "parchwell-scenarios": "environment:parchwell-scenarios",
    "parchwell-sweeper": "environment:parchwell-sweeper",
}
LOCAL_CALL = re.compile(r"\./\.github/workflows/[A-Za-z0-9._-]+\.ya?ml")
LOGIN_ACTION = re.compile(r"^azure/login(@|/|$)", re.IGNORECASE)
RUNNER_SELECTOR = re.compile(r"vars\s*(\.\s*|\[\s*['\"])parchwell_runner_label\b", re.IGNORECASE)
# The "Workflow label" column of "Standard GitHub-hosted runners for public repositories"
# (https://docs.github.com/en/actions/reference/runners/github-hosted-runners, read 2026-12-06).
# Adding or removing a label changes the contract of this check.
HOSTED_LABELS = frozenset(
    (
        "ubuntu-slim",
        "ubuntu-latest",
        "ubuntu-24.04",
        "ubuntu-22.04",
        "ubuntu-26.04",
        "windows-latest",
        "windows-2025",
        "windows-2025-vs2026",
        "windows-2022",
        "ubuntu-24.04-arm",
        "ubuntu-22.04-arm",
        "ubuntu-26.04-arm",
        "windows-11-arm",
        "windows-11-vs2026-arm",
        "macos-15-intel",
        "macos-26-intel",
        "macos-latest",
        "macos-15",
        "macos-26",
        "xcode-27",
    )
)
RUNNER_MARKERS = (
    "runs-on:parchwell-runner",
    "runs-on:expression",
    "runs-on:mapping",
    "runs-on:label",
    "runs-on:missing",
)
AZURE_SECRET = re.compile(r"secrets\s*(\.\s*|\[\s*['\"])(azure|arm)_", re.IGNORECASE)


_RULE_9 = ("AGENTS.md", "Hard safety rules", "rule 9")
# code -> (path, heading, qualifier, fix)
RULE_POINTERS = {
    "forbidden-trigger": _RULE_9 + (
        "undo this pull request's change to that workflow: remove the trigger or the Azure marker it added, "
        'which the markers after "with" name; an agent never changes an existing workflow\'s triggers (rule 8)',),
    "unreadable": _RULE_9 + (
        "make the workflow plain YAML the gate can read: no duplicate keys, no << merge keys, and on, jobs, "
        "steps, environment, permissions, uses and runs-on of the types it accepts",),
    "error": _RULE_9 + ("run from the repository root, or pass --root, with PyYAML installed as the workflow "
                        "step installs it",),
}


def pointer_text(codes):
    """Return the rule and fix lines of each distinct code, each ending in a newline; unknown codes get none."""
    lines = []
    for code in dict.fromkeys(codes):
        entry = RULE_POINTERS.get(code)
        if entry is None:
            continue
        path, heading, qualifier, fix = entry
        where = f'{path} "{heading}"' + (f" {qualifier}" if qualifier else "")
        lines += [f"{PREFIX}rule {code}: {where}\n", f"{PREFIX}fix {code}: {fix}\n"]
    return "".join(lines)


class Unreadable(Exception):
    """A workflow file cannot be ruled out as safe, so the check fails closed."""


class GateParser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, f"{PREFIX}error: {message}\n" + pointer_text(["error"]))


def make_loader(yaml):
    class Loader(yaml.BaseLoader):
        """BaseLoader keeps `on` a string key. Duplicate keys and `<<` are rejected."""

        def construct_mapping(self, node, deep=False):
            if not isinstance(node, yaml.MappingNode):
                raise yaml.constructor.ConstructorError(
                    None, None, f"expected a mapping node, but found {node.id}", node.start_mark
                )
            mapping = {}
            for key_node, value_node in node.value:
                key = self.construct_object(key_node, deep=True)
                if not isinstance(key, str):
                    raise Unreadable("a mapping key is not a string")
                if key == "<<":
                    raise Unreadable("a merge key `<<` is not supported")
                if key in mapping:
                    raise Unreadable(f"duplicate key `{key}`")
                mapping[key] = self.construct_object(value_node, deep=deep)
            return mapping

    return Loader


def read_document(yaml, loader, path):
    try:
        with open(path, "rb") as handle:
            text = handle.read().decode("utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise Unreadable(f"cannot read file: {type(error).__name__}") from error
    try:
        document = yaml.load(text, Loader=loader)
    except Unreadable:
        raise
    except RecursionError as error:
        raise Unreadable("YAML nesting is too deep") from error
    except yaml.YAMLError as error:
        reason = " ".join(str(error).split()) or "invalid YAML"
        raise Unreadable(f"invalid YAML: {reason}") from error
    return text, document


def validate(document):
    """Return (events, jobs) or raise Unreadable. Implements the checks of plan R2."""
    if not isinstance(document, dict):
        raise Unreadable("the document is not a mapping")
    if "on" not in document:
        raise Unreadable("no `on` key")
    triggers = document["on"]
    if isinstance(triggers, str):
        events = [triggers]
    elif isinstance(triggers, list) and all(isinstance(item, str) for item in triggers):
        events = list(triggers)
    elif isinstance(triggers, dict):
        events = list(triggers)
    else:
        raise Unreadable("`on` is not a string, a list of strings or a mapping")
    check_permissions(document, "the workflow")
    jobs = document.get("jobs")
    if not isinstance(jobs, dict):
        raise Unreadable("`jobs` is missing or not a mapping")
    for name, job in jobs.items():
        if not isinstance(job, dict):
            raise Unreadable(f"job `{name}` is not a mapping")
        if "steps" in job:
            steps = job["steps"]
            if not isinstance(steps, list) or not all(isinstance(step, dict) for step in steps):
                raise Unreadable(f"`steps` of job `{name}` is not a list of mappings")
        if "environment" in job:
            environment = job["environment"]
            if not isinstance(environment, str) and not (
                isinstance(environment, dict) and isinstance(environment.get("name"), str)
            ):
                raise Unreadable(f"`environment` of job `{name}` is neither a string nor a mapping with a string `name`")
        check_permissions(job, f"job `{name}`")
        if "uses" in job and not isinstance(job["uses"], str):
            raise Unreadable(f"`uses` of job `{name}` is not a string")
        if "runs-on" in job:
            runner = job["runs-on"]
            valid = (
                isinstance(runner, str)
                or (isinstance(runner, list) and runner and all(isinstance(item, str) for item in runner))
                or (isinstance(runner, dict) and runner)
            )
            if not valid:
                raise Unreadable(
                    f"`runs-on` of job `{name}` is not a string, a non-empty list of strings or a non-empty mapping"
                )
    return [event.lower() for event in events], jobs


def check_permissions(holder, where):
    if "permissions" in holder and not isinstance(holder["permissions"], (str, dict)):
        raise Unreadable(f"`permissions` of {where} is neither a string nor a mapping")


def grants_id_token(holder):
    permissions = holder.get("permissions")
    if isinstance(permissions, str):
        return permissions.lower() == "write-all"
    if isinstance(permissions, dict):
        value = permissions.get("id-token")
        return isinstance(value, str) and value.lower() == "write"
    return False


def environment_name(job):
    environment = job.get("environment")
    if isinstance(environment, dict):
        return environment["name"]
    return environment


def runner_markers(job):
    """The `runs-on:` markers of one job (plan R13)."""
    found = set()
    runner = job.get("runs-on")
    if runner is None:
        if "uses" not in job:
            found.add("runs-on:missing")
    elif isinstance(runner, dict):
        found.add("runs-on:mapping")
    else:
        for label in [runner] if isinstance(runner, str) else runner:
            if "${{" in label:
                found.add("runs-on:parchwell-runner" if RUNNER_SELECTOR.search(label) else "runs-on:expression")
            elif label not in HOSTED_LABELS:
                found.add("runs-on:label")
    return found


def markers(root, relative, chain, context):
    """Return (events, markers) for one workflow file, in the order plan R5 sets."""
    yaml, loader = context
    text, document = read_document(yaml, loader, os.path.join(root, *relative.split("/")))
    events, jobs = validate(document)
    environment_markers = []
    for job in jobs.values():
        name = environment_name(job)
        if name is None:
            continue
        found = ENVIRONMENT_MARKERS.get(name.lower())
        if found is None and "${{" in name:
            found = "environment:expression"
        if found is not None and found not in environment_markers:
            environment_markers.append(found)
    found_markers = list(environment_markers)
    if grants_id_token(document) or any(grants_id_token(job) for job in jobs.values()):
        found_markers.append("id-token:write")
    if any(
        isinstance(step.get("uses"), str) and LOGIN_ACTION.match(step["uses"])
        for job in jobs.values()
        for step in job.get("steps", [])
    ):
        found_markers.append("azure/login")
    if AZURE_SECRET.search(text):
        found_markers.append("secrets:azure")
    runner_found = set().union(*(runner_markers(job) for job in jobs.values()))
    found_markers.extend(marker for marker in RUNNER_MARKERS if marker in runner_found)
    for job in jobs.values():
        uses = job.get("uses")
        if uses is None:
            continue
        if LOCAL_CALL.fullmatch(uses) is None:
            found_markers.append(f"reusable:{uses}")
            continue
        callee = uses[2:]
        if callee in chain or callee == relative:
            found_markers.append(f"reusable:{uses}")
            continue
        try:
            if not os.path.isfile(os.path.join(root, *callee.split("/"))):
                raise Unreadable("callee is not a regular file")
            _, callee_markers = markers(root, callee, chain | {relative}, context)
        except (Unreadable, RecursionError):
            found_markers.append(f"reusable:{uses}")
            continue
        if callee_markers:
            found_markers.append(f"reusable:{uses}")
    return events, list(dict.fromkeys(found_markers))


def workflow_files(root):
    base = os.path.join(root, ".github", "workflows")
    selected = []
    for directory, _, names in os.walk(base):
        for name in names:
            if not name.lower().endswith((".yml", ".yaml")):
                continue
            full = os.path.join(directory, name)
            if os.path.isfile(full):
                selected.append(os.path.relpath(full, root).replace(os.sep, "/"))
    return sorted(selected)


def parse_arguments(argv):
    parser = GateParser(prog="azure-trigger-gate.py", allow_abbrev=False, add_help=False)
    parser.add_argument("--root", default=".")
    return parser.parse_args(argv)


def main(argv):
    arguments = parse_arguments(argv)
    root = arguments.root
    if not os.path.isdir(os.path.join(root, ".github", "workflows")):
        sys.stderr.write(f"{PREFIX}error: no workflow directory\n" + pointer_text(["error"]))
        return 2
    try:
        import yaml
    except ImportError:
        sys.stderr.write(f"{PREFIX}error: PyYAML is not importable\n" + pointer_text(["error"]))
        return 2
    context = (yaml, make_loader(yaml))
    files = workflow_files(root)
    findings = []
    for relative in files:
        try:
            events, found = markers(root, relative, frozenset(), context)
        except Unreadable as error:
            findings.append(f"{PREFIX}unreadable: {relative}: {error}")
            continue
        if not found:
            continue
        for event in FORBIDDEN_EVENTS:
            if event in events:
                findings.append(f"{PREFIX}forbidden-trigger: {relative}: {event} with {','.join(found)}")
    if findings:
        codes = [finding[len(PREFIX):].split(":", 1)[0] for finding in findings]
        sys.stderr.write("\n".join(findings) + "\n" + pointer_text(codes))
        return 1
    sys.stdout.write(f"{PREFIX}pass: {len(files)} workflow files checked\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
