#!/usr/bin/env python3
"""Enforce Gate G7 structural safety rules on changed non-gate workflows.

Gate G7 (docs/agents/factory-merge-autonomy.md "Merge autonomy" G7) checks
changed files under .github/workflows/ in a pull_request or merge_group diff.
Human-reserved workflows always fail closed so they route to Hari. Non-gate
workflows must use workflow_dispatch only, SHA-pinned allowlisted actions, and
for any Azure-reaching job, a strict authorize job, step-0 refs/heads/main
guard, and unconditional ephemeral/cluster teardown.

This script makes zero network calls and writes nothing to GitHub. PyYAML is
imported lazily inside runtime functions so stdlib-only tests can import
FAILURE_NAMES and RULE_POINTERS.
"""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

PREFIX = "workflow-gate: "
DEFAULT_ALLOWLIST = Path(__file__).resolve().parent / "workflow-action-allowlist.txt"

FAILURE_NAMES = (
    "invalid-diff-path",
    "binding-parents",
    "reserved-workflow",
    "unreadable-workflow",
    "forbidden-trigger",
    "unpinned-action",
    "disallowed-action",
    "missing-dispatch-budget",
    "missing-main-ref-guard",
    "missing-teardown-guard",
)

RESERVED_WORKFLOWS = frozenset(
    (
        "b10-offline-image.yml",
        "cleanup-wip-branches.yml",
        "docs-advisory.yml",
        "dotnet-verification.yml",
        "factory-queue.yml",
        "sweeper.yml",
        "verifier-c5-mutation-scoped.yml",
        "verifier-c5-mutation.yml",
        "verifier-c5-sizing.yml",
        "wait-timer-test.yml",
    )
)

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

WORKFLOW_BASENAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*\.ya?ml$", re.IGNORECASE)
ACTION_PIN_RE = re.compile(
    r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_./-]+)?@[0-9a-f]{40}$"
)
LOGIN_ACTION_RE = re.compile(r"^azure/login(@|/|$)", re.IGNORECASE)
AZURE_SECRET_RE = re.compile(r"secrets\s*(\.\s*|\[\s*['\"])(azure|arm)_", re.IGNORECASE)
ENV_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
QUOTED_SIMPLE_VAR_RE = re.compile(r'^"\$[A-Z_][A-Z0-9_]*"$')
PLAIN_LITERAL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
PHASE_SH_RE = re.compile(r"\bphase\.sh\s+([A-Za-z0-9._-]+)")
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
ALWAYS_CALL_RE = re.compile(r"\balways\s*\(", re.IGNORECASE)
STATUS_OVERRIDE_FUNC_RE = re.compile(r"\b(always|failure|cancelled|success)\s*\(", re.IGNORECASE)
STANDALONE_ALWAYS_RE = re.compile(r"^always\s*\(\s*\)$", re.IGNORECASE)
PRE_WORKLOAD_OUTCOME_RE = re.compile(r"^steps\.([A-Za-z0-9_-]+)\.outcome\s*==\s*'success'$")
PRE_STEP_GATE_OUTPUT_RE = re.compile(
    r"^steps\.([A-Za-z0-9_-]+)\.outputs\.[A-Za-z0-9_-]+\s*==\s*'[A-Za-z0-9._-]+'$"
)
ATTEMPTED_OUTPUT_RE = re.compile(r"^steps\.([A-Za-z0-9_-]+)\.outputs\.attempted\s*==\s*'true'$")
ATTEMPTED_CLUSTER_RUNS = frozenset(
    (
        'set -euo pipefail\nprintf \'attempted=true\\n\' >> "$GITHUB_OUTPUT"\nbash infra/scripts/lifecycle/lifecycle.sh start-cluster',
        'set -euo pipefail\nprintf \'attempted=true\\n\' >> "$GITHUB_OUTPUT"\nbash infra/scripts/lifecycle/lifecycle.sh apply-cluster',
    )
)
STOP_JOB_NEEDS_RESULT_RE = re.compile(r"^needs\.([A-Za-z0-9_-]+)\.result\s*==\s*'success'$")
STOP_JOB_NEEDS_OUTPUT_RE = re.compile(
    r"^needs\.([A-Za-z0-9_-]+)\.outputs\.([A-Za-z0-9_-]+)\s*==\s*('[A-Za-z0-9._-]+')$"
)
SETUP_PHASE_SUBCOMMANDS = frozenset(("allow-final", "use-images"))
ALWAYS_OK_PHASE_SUBCOMMANDS = frozenset(("judge", "candidate", "archive", "delete-workload"))
RESOLVE_GUARD_RUN = 'set -euo pipefail\ntest "$GITHUB_REF" = refs/heads/main'
RESOLVE_DISPATCH_RUN = 'python3 -I infra/scripts/phase/phase.py resolve-dispatch --github-output "$GITHUB_OUTPUT"'
NON_LF_LINE_SEPARATORS = ("\r", "\x0b", "\x0c", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029")

AUTHORIZE_STEP_ENV_KEYS = frozenset(
    ("GITHUB_TOKEN", "ISSUE_NUMBER", "SMOKE_TARGET", "SCENARIO", "RUN_KIND")
)
AUTHORIZE_OPTIONAL_FLAGS = frozenset(
    ("--issue-number", "--target", "--scenario", "--run-kind")
)
SHELL_METACHAR_TOKENS = (";", "&", "|", "<", ">", "`", "$(", "#")
BASE_ENV_HIJACK_KEYS = frozenset(("PATH", "BASH_ENV", "ENV", "IFS", "SHELLOPTS", "BASHOPTS", "GITHUB_OUTPUT"))
POST_DESTROY_PHASE_SUBCOMMANDS = frozenset(
    ("report", "disable-dns-logging", "delete-policies")
)
STOP_CLUSTER_COMMANDS = frozenset(
    (
        "bash infra/scripts/lifecycle/lifecycle.sh stop-cluster",
        'PARCHWELL_PRIVATE_DIRECTORY="$STOP_PRIVATE_DIRECTORY" bash infra/scripts/lifecycle/lifecycle.sh stop-cluster',
    )
)
DESTROY_EPHEMERAL_COMMAND = "bash infra/scripts/lifecycle/lifecycle.sh destroy-ephemeral"
VALID_GIT_MODES = frozenset(("000000", "100644", "100755"))

_G7 = ("docs/agents/factory-merge-autonomy.md", "Merge autonomy", "G7")
RULE_POINTERS = {
    "invalid-diff-path": _G7
    + ("use plain UTF-8 relative paths without backslashes, empty segments, or dot segments",),
    "binding-parents": _G7
    + ("run on a two-parent merge_group commit, or rerun the merge queue check",),
    "reserved-workflow": _G7
    + ("changes to human-reserved CI, mutation, offline-image, or scheduled workflows require Hari's approval",),
    "unreadable-workflow": _G7
    + (
        "make the workflow a regular top-level .yml or .yaml file with valid basename and plain YAML "
        "without duplicate keys, << merge keys, or invalid field types",
    ),
    "forbidden-trigger": _G7
    + ("keep workflow_dispatch as the sole trigger on non-gate workflows",),
    "unpinned-action": _G7
    + ("pin every external action reference to a full 40-character lowercase hex commit SHA",),
    "disallowed-action": _G7
    + (
        "use only SHA-pinned step actions in scripts/workflow-action-allowlist.txt and avoid job-level "
        "reusable workflow calls, or request Hari's approval",
    ),
    "missing-dispatch-budget": _G7
    + (
        "add the standard authorize job running python3 -I scripts/dispatch-budget-gate.py for this "
        "workflow and gate every Azure-reaching job on needs.authorize.outputs.authorized_attempt == github.run_attempt",
    ),
    "missing-main-ref-guard": _G7
    + (
        "place an unconditional bash step at index 0 of every Azure-reaching job running "
        "set -euo pipefail and test \"$GITHUB_REF\" = refs/heads/main without container or env overrides",
    ),
    "missing-teardown-guard": _G7
    + (
        "preserve unconditional if: always() destroy-ephemeral and stop-cluster lifecycle teardown "
        "steps without container, working-directory, or env overrides, or request Hari's approval",
    ),
    "usage": _G7
    + (
        "run as workflow-gate.py check on merge_group, pull_request, push, or workflow_dispatch, "
        "or pass --base and --head, or --root and --files",
    ),
    "error": _G7
    + ("ensure PyYAML is installed, the allowlist is valid, and git commands succeed on this checkout",),
}


def pointer_text(codes):
    """Return rule and fix lines for each distinct code in order of first appearance."""
    lines = []
    for code in dict.fromkeys(codes):
        entry = RULE_POINTERS.get(code)
        if entry is None:
            continue
        path, heading, qualifier, fix = entry
        where = f'{path} "{heading}"' + (f" {qualifier}" if qualifier else "")
        lines.append(f"{PREFIX}rule {code}: {where}\n")
        lines.append(f"{PREFIX}fix {code}: {fix}\n")
    return "".join(lines)


class UnreadableWorkflow(Exception):
    """A workflow cannot be parsed or validated safely."""


class GateError(Exception):
    """Exit-2 operational or usage error."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


class GateParser(argparse.ArgumentParser):
    def error(self, message):
        raise GateError("usage", message)


def make_loader(yaml_module):
    class StrictBaseLoader(yaml_module.BaseLoader):
        """BaseLoader preserving `on` as string and rejecting duplicate, non-string, and `<<` keys."""

        def construct_mapping(self, node, deep=False):
            if not isinstance(node, yaml_module.MappingNode):
                raise yaml_module.constructor.ConstructorError(
                    None, None, f"expected a mapping node, but found {node.id}", node.start_mark
                )
            mapping = {}
            for key_node, value_node in node.value:
                key = self.construct_object(key_node, deep=True)
                if not isinstance(key, str):
                    raise UnreadableWorkflow("a mapping key is not a string")
                if key == "<<":
                    raise UnreadableWorkflow("a merge key `<<` is not supported")
                if key in mapping:
                    raise UnreadableWorkflow(f"duplicate key `{key}`")
                mapping[key] = self.construct_object(value_node, deep=deep)
            return mapping

    return StrictBaseLoader


def load_allowlist(path):
    try:
        raw = Path(path).read_bytes()
        text = raw.decode("utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise GateError("error", f"cannot read allowlist {path}: {type(error).__name__}") from error
    entries = set()
    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if ACTION_PIN_RE.fullmatch(line) is None:
            raise GateError("error", f"invalid allowlist entry at {path}:{line_no}: {line}")
        entries.add(line)
    if not entries:
        raise GateError("error", f"allowlist {path} is empty")
    return frozenset(entries)


def is_valid_diff_path(path):
    if not path or "\x00" in path or "\\" in path or "//" in path:
        return False
    if path.startswith("/") or path.endswith("/"):
        return False
    segments = path.split("/")
    return all(segment not in ("", ".", "..") for segment in segments)


def run_git(args, cwd):
    try:
        completed = subprocess.run(
            ["git", *args],
            cwd=cwd,
            capture_output=True,
            check=False,
        )
    except OSError as error:
        raise GateError("error", f"cannot run git: {error}") from error
    if completed.returncode != 0:
        detail = completed.stderr.decode("utf-8", errors="replace").strip() or f"exit {completed.returncode}"
        raise GateError("error", f"git {' '.join(args)} failed: {detail}")
    return completed.stdout


def parse_raw_diff(raw_bytes):
    """Parse `git diff --raw --no-renames --no-ext-diff -z` into (entries, invalid_paths)."""
    entries = []
    invalid_paths = []
    if not raw_bytes:
        return entries, invalid_paths
    tokens = raw_bytes.split(b"\x00")
    if tokens and tokens[-1] == b"":
        tokens.pop()
    if len(tokens) % 2 != 0:
        raise GateError("error", "unexpected git diff --raw -z output")
    for idx in range(0, len(tokens), 2):
        meta_bytes = tokens[idx]
        path_bytes = tokens[idx + 1]
        try:
            meta = meta_bytes.decode("ascii")
        except UnicodeDecodeError as error:
            raise GateError("error", "non-ASCII git diff metadata") from error
        if not meta.startswith(":"):
            raise GateError("error", f"malformed git diff metadata: {meta}")
        parts = meta[1:].split(" ")
        if len(parts) < 5:
            raise GateError("error", f"malformed git diff metadata: {meta}")
        new_mode = parts[1]
        status = parts[4]
        try:
            path = path_bytes.decode("utf-8")
        except UnicodeDecodeError:
            invalid_paths.append(repr(path_bytes))
            continue
        if not is_valid_diff_path(path):
            invalid_paths.append(path)
            continue
        entries.append((path, status, new_mode))
    return entries, invalid_paths


def check_defaults_schema(holder, where):
    if "defaults" not in holder:
        return
    defaults = holder["defaults"]
    if not isinstance(defaults, dict):
        raise UnreadableWorkflow(f"`defaults` of {where} is not a mapping")
    if "run" in defaults:
        run_defaults = defaults["run"]
        if not isinstance(run_defaults, dict):
            raise UnreadableWorkflow(f"`defaults.run` of {where} is not a mapping")
        if "shell" in run_defaults and not isinstance(run_defaults["shell"], str):
            raise UnreadableWorkflow(f"`defaults.run.shell` of {where} is not a string")
        if "working-directory" in run_defaults and not isinstance(run_defaults["working-directory"], str):
            raise UnreadableWorkflow(f"`defaults.run.working-directory` of {where} is not a string")


def check_continue_on_error_schema(holder, where):
    if "continue-on-error" in holder and not isinstance(holder["continue-on-error"], (str, bool)):
        raise UnreadableWorkflow(f"`continue-on-error` of {where} is not a string or boolean")


def check_permissions_schema(holder, where):
    if "permissions" in holder and not isinstance(holder["permissions"], (str, dict)):
        raise UnreadableWorkflow(f"`permissions` of {where} is neither a string nor a mapping")


def check_env_schema(holder, where):
    if "env" in holder and not isinstance(holder["env"], dict):
        raise UnreadableWorkflow(f"`env` of {where} is not a mapping")


def validate_document(document):
    if not isinstance(document, dict):
        raise UnreadableWorkflow("the document is not a mapping")
    if "on" not in document:
        raise UnreadableWorkflow("no `on` key")
    triggers = document["on"]
    if isinstance(triggers, str):
        events = [triggers]
    elif isinstance(triggers, list) and all(isinstance(item, str) for item in triggers):
        events = list(triggers)
    elif isinstance(triggers, dict):
        events = list(triggers)
    else:
        raise UnreadableWorkflow("`on` is not a string, a list of strings, or a mapping")
    check_permissions_schema(document, "the workflow")
    check_env_schema(document, "the workflow")
    check_defaults_schema(document, "the workflow")
    jobs = document.get("jobs")
    if not isinstance(jobs, dict) or not jobs:
        raise UnreadableWorkflow("`jobs` is missing, empty, or not a mapping")
    for job_name, job in jobs.items():
        if not isinstance(job, dict):
            raise UnreadableWorkflow(f"job `{job_name}` is not a mapping")
        check_permissions_schema(job, f"job `{job_name}`")
        check_env_schema(job, f"job `{job_name}`")
        check_defaults_schema(job, f"job `{job_name}`")
        check_continue_on_error_schema(job, f"job `{job_name}`")
        if "if" in job and not isinstance(job["if"], str):
            raise UnreadableWorkflow(f"`if` of job `{job_name}` is not a string")
        if "outputs" in job and not isinstance(job["outputs"], dict):
            raise UnreadableWorkflow(f"`outputs` of job `{job_name}` is not a mapping")
        if "uses" in job and not isinstance(job["uses"], str):
            raise UnreadableWorkflow(f"`uses` of job `{job_name}` is not a string")
        if "needs" in job:
            needs = job["needs"]
            if not isinstance(needs, str) and not (
                isinstance(needs, list) and all(isinstance(item, str) for item in needs)
            ):
                raise UnreadableWorkflow(f"`needs` of job `{job_name}` is not a string or list of strings")
        if "environment" in job:
            environment = job["environment"]
            if not isinstance(environment, str) and not (
                isinstance(environment, dict) and isinstance(environment.get("name"), str)
            ):
                raise UnreadableWorkflow(
                    f"`environment` of job `{job_name}` is neither a string nor a mapping with a string `name`"
                )
        if "runs-on" in job:
            runner = job["runs-on"]
            valid_runner = (
                isinstance(runner, str)
                or (isinstance(runner, list) and bool(runner) and all(isinstance(item, str) for item in runner))
                or (isinstance(runner, dict) and bool(runner))
            )
            if not valid_runner:
                raise UnreadableWorkflow(
                    f"`runs-on` of job `{job_name}` is not a string, a non-empty list of strings, or a non-empty mapping"
                )
        if "steps" in job:
            steps = job["steps"]
            if not isinstance(steps, list) or not all(isinstance(step, dict) for step in steps):
                raise UnreadableWorkflow(f"`steps` of job `{job_name}` is not a list of mappings")
            for idx, step in enumerate(steps):
                where = f"step {idx} of job `{job_name}`"
                if "id" in step and not isinstance(step["id"], str):
                    raise UnreadableWorkflow(f"`id` of {where} is not a string")
                if "uses" in step and not isinstance(step["uses"], str):
                    raise UnreadableWorkflow(f"`uses` of {where} is not a string")
                if "with" in step and not isinstance(step["with"], dict):
                    raise UnreadableWorkflow(f"`with` of {where} is not a mapping")
                if "shell" in step and not isinstance(step["shell"], str):
                    raise UnreadableWorkflow(f"`shell` of {where} is not a string")
                if "run" in step and not isinstance(step["run"], str):
                    raise UnreadableWorkflow(f"`run` of {where} is not a string")
                if "working-directory" in step and not isinstance(step["working-directory"], str):
                    raise UnreadableWorkflow(f"`working-directory` of {where} is not a string")
                if "if" in step and not isinstance(step["if"], str):
                    raise UnreadableWorkflow(f"`if` of {where} is not a string")
                check_env_schema(step, where)
                check_continue_on_error_schema(step, where)
    return [event.lower() for event in events], jobs


def is_continue_on_error_safe(holder):
    if "continue-on-error" not in holder:
        return True
    value = holder["continue-on-error"]
    if isinstance(value, bool):
        return value is False
    return isinstance(value, str) and value.strip().lower() == "false"


def grants_id_token(holder):
    permissions = holder.get("permissions")
    if isinstance(permissions, str):
        return permissions.strip().lower() == "write-all"
    if isinstance(permissions, dict):
        value = permissions.get("id-token")
        return isinstance(value, str) and value.strip().lower() == "write"
    return False


def environment_name(job):
    environment = job.get("environment")
    if isinstance(environment, dict):
        return environment.get("name")
    return environment


def has_azure_runner_marker(job):
    runner = job.get("runs-on")
    if runner is None:
        return "uses" not in job
    if isinstance(runner, dict):
        return True
    labels = [runner] if isinstance(runner, str) else runner
    for label in labels:
        if "${{" in label or label not in HOSTED_LABELS:
            return True
    return False


def value_has_azure_secret(value):
    if isinstance(value, str):
        return AZURE_SECRET_RE.search(value) is not None
    if isinstance(value, dict):
        return any(value_has_azure_secret(v) for v in value.values())
    if isinstance(value, list):
        return any(value_has_azure_secret(item) for item in value)
    return False


def is_azure_reaching(document, job):
    env_name = environment_name(job)
    if isinstance(env_name, str) and env_name.strip():
        return True
    if grants_id_token(document) or grants_id_token(job):
        return True
    if has_azure_runner_marker(job):
        return True
    if value_has_azure_secret(job.get("env")):
        return True
    for step in job.get("steps", []):
        uses = step.get("uses")
        if isinstance(uses, str) and LOGIN_ACTION_RE.match(uses):
            return True
        if value_has_azure_secret(step.get("run")):
            return True
        if value_has_azure_secret(step.get("env")):
            return True
        if value_has_azure_secret(step.get("with")):
            return True
    return False


def defaults_shell_and_wd_ok(holder):
    defaults = holder.get("defaults")
    if not isinstance(defaults, dict):
        return True
    run_defaults = defaults.get("run")
    if not isinstance(run_defaults, dict):
        return True
    shell = run_defaults.get("shell")
    if shell is not None and shell != "bash":
        return False
    if "working-directory" in run_defaults:
        return False
    return True


def step_shell_and_wd_ok(step):
    shell = step.get("shell")
    if shell is not None and shell != "bash":
        return False
    if "working-directory" in step:
        return False
    return True


def is_hijack_env_key(key, *, block_github_ref=False, block_authorize_extra=False):
    if ENV_KEY_RE.fullmatch(key) is None:
        return True
    upper = key.upper()
    if upper in BASE_ENV_HIJACK_KEYS or upper.startswith("LD_") or upper.startswith("BASH_FUNC_"):
        return True
    if block_github_ref and upper == "GITHUB_REF":
        return True
    if block_authorize_extra:
        if upper.endswith("_PROXY") or upper.startswith("SSL_"):
            return True
        if upper.startswith("GITHUB_") and upper != "GITHUB_TOKEN":
            return True
    return False


def env_has_forbidden_key(env_map, *, block_github_ref=False, block_authorize_extra=False):
    if not isinstance(env_map, dict):
        return None
    for key in env_map:
        if is_hijack_env_key(
            key,
            block_github_ref=block_github_ref,
            block_authorize_extra=block_authorize_extra,
        ):
            return key
    return None


def normalized_needs(job):
    needs = job.get("needs")
    if needs is None:
        return []
    if isinstance(needs, str):
        return [needs]
    return list(needs)


def split_top_level_and_conjuncts(expr):
    """Strip optional exact outer ${{ ... }}, reject partial interpolation and top-level ||, return top-level && conjuncts."""
    if not isinstance(expr, str):
        return None
    if not expr.strip():
        return None
    if "${{" in expr or "}}" in expr:
        if not (expr.startswith("${{") and expr.endswith("}}")):
            return None
        inner = expr[3:-2]
        if "${{" in inner or "}}" in inner:
            return None
        text = inner.strip()
    else:
        text = expr.strip()
    if not text:
        return None
    conjuncts = []
    start = 0
    depth = 0
    in_single = False
    i = 0
    length = len(text)
    while i < length:
        ch = text[i]
        if in_single:
            if ch == "'":
                if i + 1 < length and text[i + 1] == "'":
                    i += 2
                    continue
                in_single = False
            i += 1
            continue
        if ch == "'":
            in_single = True
            i += 1
            continue
        if ch == "(":
            depth += 1
            i += 1
            continue
        if ch == ")":
            depth -= 1
            if depth < 0:
                return None
            i += 1
            continue
        if depth == 0 and text[i : i + 2] == "||":
            return None
        if depth == 0 and text[i : i + 2] == "&&":
            piece = text[start:i].strip()
            if not piece:
                return None
            conjuncts.append(piece)
            i += 2
            start = i
            continue
        i += 1
    if in_single or depth != 0:
        return None
    tail = text[start:].strip()
    if not tail:
        return None
    conjuncts.append(tail)
    return conjuncts


def strip_balanced_outer_parens(text):
    value = text.strip()
    while value.startswith("(") and value.endswith(")"):
        depth = 0
        in_single = False
        wraps_all = True
        i = 0
        length = len(value)
        while i < length:
            ch = value[i]
            if in_single:
                if ch == "'":
                    if i + 1 < length and value[i + 1] == "'":
                        i += 2
                        continue
                    in_single = False
                i += 1
                continue
            if ch == "'":
                in_single = True
            elif ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0 and i < length - 1:
                    wraps_all = False
                    break
            i += 1
        if not wraps_all:
            break
        value = value[1:-1].strip()
    return value


def contains_always_call(conjuncts):
    return any(ALWAYS_CALL_RE.search(c) is not None for c in conjuncts)


def has_standalone_always_conjunct(conjuncts):
    return any(STANDALONE_ALWAYS_RE.fullmatch(c.strip()) is not None for c in conjuncts)


def normalize_eq_conjunct(conjunct):
    return " ".join(conjunct.split())


def validate_authorize_run(run_text, basename):
    if not isinstance(run_text, str):
        return "authorize step 1 has no `run` command"
    stripped = run_text.strip()
    if not stripped:
        return "authorize step 1 `run` is empty"
    if "\n" in stripped or "\r" in stripped:
        return "authorize step 1 `run` must be a single line"
    if "${{" in stripped:
        return "authorize step 1 `run` must not contain `${{`"
    for token in SHELL_METACHAR_TOKENS:
        if token in stripped:
            return f"authorize step 1 `run` contains forbidden shell token `{token}`"
    tokens = stripped.split()
    if tokens[:3] != ["python3", "-I", "scripts/dispatch-budget-gate.py"]:
        return "authorize step 1 must run `python3 -I scripts/dispatch-budget-gate.py`"
    rest = tokens[3:]
    if len(rest) % 2 != 0:
        return "authorize step 1 arguments must be strict `--flag value` pairs"
    seen = set()
    workflow_val = None
    output_val = None
    for idx in range(0, len(rest), 2):
        flag = rest[idx]
        value = rest[idx + 1]
        if not flag.startswith("--") or "=" in flag:
            return f"invalid flag `{flag}` in authorize step 1"
        if flag in seen:
            return f"duplicate flag `{flag}` in authorize step 1"
        seen.add(flag)
        if flag == "--workflow":
            if value != basename:
                return f"`--workflow` must equal `{basename}`, got `{value}`"
            workflow_val = value
        elif flag == "--github-output":
            if value != '"$GITHUB_OUTPUT"':
                return '`--github-output` must equal `"$GITHUB_OUTPUT"`'
            output_val = value
        elif flag == "--step-summary":
            if value != '"$GITHUB_STEP_SUMMARY"':
                return '`--step-summary` must equal `"$GITHUB_STEP_SUMMARY"`'
        elif flag in AUTHORIZE_OPTIONAL_FLAGS:
            if QUOTED_SIMPLE_VAR_RE.fullmatch(value) is None and PLAIN_LITERAL_RE.fullmatch(value) is None:
                return f"invalid value `{value}` for `{flag}` in authorize step 1"
        else:
            return f"disallowed flag `{flag}` in authorize step 1"
    if workflow_val is None:
        return "authorize step 1 missing `--workflow`"
    if output_val is None:
        return "authorize step 1 missing `--github-output`"
    return None


def check_dispatch_budget(document, jobs, azure_jobs, basename, allowlist):
    errors = []
    if "env" in document:
        errors.append("workflow-level `env` is forbidden on workflows with Azure-reaching jobs")
    if not defaults_shell_and_wd_ok(document):
        errors.append("workflow-level `defaults.run` overrides shell or working-directory")
    authorize = jobs.get("authorize")
    if authorize is None:
        errors.append("missing `authorize` job")
        return errors
    if "authorize" in azure_jobs:
        errors.append("`authorize` job must not be Azure-reaching")
    if "if" in authorize:
        errors.append("`authorize` job must not define `if`")
    if "container" in authorize:
        errors.append("`authorize` job must not define `container`")
    if not is_continue_on_error_safe(authorize):
        errors.append("`authorize` job must not set `continue-on-error`")
    if not defaults_shell_and_wd_ok(authorize):
        errors.append("`authorize` job `defaults.run` overrides shell or working-directory")
    if "env" in authorize:
        errors.append("`authorize` job must not define job-level `env`")
    steps = authorize.get("steps")
    if not isinstance(steps, list) or len(steps) != 2:
        errors.append("`authorize` job must have exactly 2 steps")
    else:
        step0, step1 = steps[0], steps[1]
        uses0 = step0.get("uses")
        if not isinstance(uses0, str) or not uses0.startswith("actions/checkout@") or uses0 not in allowlist:
            errors.append("`authorize` step 0 must use allowlisted `actions/checkout`")
        with0 = step0.get("with")
        if not isinstance(with0, dict) or with0.get("ref") != "${{ github.sha }}":
            errors.append("`authorize` step 0 must set `with.ref` to `${{ github.sha }}`")
        if isinstance(with0, dict) and ("path" in with0 or "repository" in with0):
            errors.append("`authorize` step 0 must not set `with.path` or `with.repository`")
        if "env" in step0 or "run" in step0 or "if" in step0:
            errors.append("`authorize` step 0 must not define `env`, `run`, or `if`")
        if not is_continue_on_error_safe(step0):
            errors.append("`authorize` step 0 must not set `continue-on-error`")

        bid = step1.get("id")
        if not isinstance(bid, str) or not bid.strip():
            errors.append("`authorize` step 1 must have a non-empty `id`")
        if "if" in step1:
            errors.append("`authorize` step 1 must not define `if`")
        if not is_continue_on_error_safe(step1):
            errors.append("`authorize` step 1 must not set `continue-on-error`")
        if not step_shell_and_wd_ok(step1):
            errors.append("`authorize` step 1 overrides `shell` or `working-directory`")
        env1 = step1.get("env")
        if env1 is not None:
            for key in env1:
                if ENV_KEY_RE.fullmatch(key) is None or key not in AUTHORIZE_STEP_ENV_KEYS:
                    errors.append(f"`authorize` step 1 `env` key `{key}` is not allowlisted")
        run_err = validate_authorize_run(step1.get("run"), basename)
        if run_err:
            errors.append(run_err)
        outputs = authorize.get("outputs")
        if isinstance(bid, str) and bid.strip():
            expected_output = f"${{{{ steps.{bid}.outputs.authorized_attempt }}}}"
            actual_output = outputs.get("authorized_attempt") if isinstance(outputs, dict) else None
            if not isinstance(actual_output, str) or actual_output.strip() != expected_output:
                errors.append(
                    f"`authorize.outputs.authorized_attempt` must equal `{expected_output}`"
                )
        else:
            errors.append("`authorize.outputs.authorized_attempt` cannot bind without step 1 `id`")

    for job_name in azure_jobs:
        job = jobs[job_name]
        if "authorize" not in normalized_needs(job):
            errors.append(f"Azure-reaching job `{job_name}` must include `authorize` in `needs`")
        conjuncts = split_top_level_and_conjuncts(job.get("if"))
        if conjuncts is None:
            errors.append(f"Azure-reaching job `{job_name}` must have a top-level `&&` `if` guard")
            continue
        normalized = [normalize_eq_conjunct(c) for c in conjuncts]
        if "needs.authorize.outputs.authorized_attempt == github.run_attempt" not in normalized:
            errors.append(
                f"Azure-reaching job `{job_name}` `if` must require "
                "`needs.authorize.outputs.authorized_attempt == github.run_attempt`"
            )
        if contains_always_call(conjuncts) and "needs.authorize.result == 'success'" not in normalized:
            errors.append(
                f"Azure-reaching job `{job_name}` with `always()` must also require "
                "`needs.authorize.result == 'success'`"
            )
    return errors


def check_main_ref_guard(document, jobs, azure_jobs):
    errors = []
    if "env" in document:
        errors.append("workflow-level `env` is forbidden on workflows with Azure-reaching jobs")
    if not defaults_shell_and_wd_ok(document):
        errors.append("workflow-level `defaults.run` overrides shell or working-directory")
    for job_name in azure_jobs:
        job = jobs[job_name]
        if "container" in job:
            errors.append(f"job `{job_name}` must not define `container`")
        if not defaults_shell_and_wd_ok(job):
            errors.append(f"job `{job_name}` `defaults.run` overrides shell or working-directory")
        bad_job_env = env_has_forbidden_key(job.get("env"), block_github_ref=True)
        if bad_job_env is not None:
            errors.append(f"job `{job_name}` `env` contains forbidden key `{bad_job_env}`")
        steps = job.get("steps", [])
        for idx, step in enumerate(steps):
            bad_step_env = env_has_forbidden_key(step.get("env"), block_github_ref=True)
            if bad_step_env is not None:
                errors.append(f"job `{job_name}` step {idx} `env` contains forbidden key `{bad_step_env}`")
        if not steps:
            errors.append(f"job `{job_name}` has no steps for step-0 refs/heads/main guard")
            continue
        step0 = steps[0]
        if "if" in step0:
            errors.append(f"job `{job_name}` step 0 guard must not define `if`")
        if not is_continue_on_error_safe(step0):
            errors.append(f"job `{job_name}` step 0 guard must not set `continue-on-error`")
        if not step_shell_and_wd_ok(step0):
            errors.append(f"job `{job_name}` step 0 guard overrides `shell` or `working-directory`")
        run0 = step0.get("run")
        if not isinstance(run0, str) or any(sep in run0 for sep in NON_LF_LINE_SEPARATORS):
            errors.append(
                f"job `{job_name}` step 0 must start with `set -euo pipefail` and `test \"$GITHUB_REF\" = refs/heads/main`"
            )
            continue
        non_empty_lines = [line.strip(" \t") for line in run0.split("\n") if line.strip(" \t")]
        if len(non_empty_lines) < 2 or non_empty_lines[0] != "set -euo pipefail" or non_empty_lines[1] != 'test "$GITHUB_REF" = refs/heads/main':
            errors.append(
                f"job `{job_name}` step 0 must start with `set -euo pipefail` and `test \"$GITHUB_REF\" = refs/heads/main`"
            )
    return errors


def unique_step_id_indices(steps):
    """Return {step_id: index} for step IDs that appear exactly once in `steps`."""
    counts = {}
    indices = {}
    for idx, step in enumerate(steps):
        sid = step.get("id")
        if sid:
            counts[sid] = counts.get(sid, 0) + 1
            indices[sid] = idx
    return {sid: indices[sid] for sid, count in counts.items() if count == 1}


def non_setup_phase_subcommands(step):
    run_text = step.get("run")
    if not isinstance(run_text, str):
        return ()
    return tuple(
        match.group(1)
        for match in PHASE_SH_RE.finditer(run_text)
        if not match.group(1).startswith("prepare")
        and match.group(1) not in SETUP_PHASE_SUBCOMMANDS
        and match.group(1) not in POST_DESTROY_PHASE_SUBCOMMANDS
        and not match.group(1).startswith("cleanup-")
    )


def pre_workload_step_ids(steps, limit_index):
    """Return unique, unskippable step IDs strictly before the earliest infra/workload step."""
    id_to_index = unique_step_id_indices(steps)
    primary_infra = [
        idx
        for idx, step in enumerate(steps[:limit_index])
        if isinstance(step.get("run"), str)
        and (
            "apply-ephemeral" in step["run"]
            or "start-cluster" in step["run"]
            or "apply-cluster" in step["run"]
        )
    ]
    workload_cutoffs = [
        idx for idx, step in enumerate(steps[:limit_index]) if non_setup_phase_subcommands(step)
    ]
    all_cutoffs = sorted(set(primary_infra) | set(workload_cutoffs))
    status_checked = sorted(
        set(primary_infra)
        | {
            idx
            for idx in workload_cutoffs
            if any(
                sub not in ALWAYS_OK_PHASE_SUBCOMMANDS and not sub.startswith("collect-")
                for sub in non_setup_phase_subcommands(steps[idx])
            )
        }
    )
    for idx in status_checked:
        infra_if = steps[idx].get("if")
        if isinstance(infra_if, str) and STATUS_OVERRIDE_FUNC_RE.search(infra_if) is not None:
            return frozenset()
    cutoff = all_cutoffs[0] if all_cutoffs else limit_index
    infra_ifs = {steps[idx].get("if") for idx in status_checked}
    allowed = set()
    for idx, step in enumerate(steps[:cutoff]):
        sid = step.get("id")
        if sid not in id_to_index:
            continue
        if not is_continue_on_error_safe(step):
            continue
        if "if" not in step:
            allowed.add(sid)
            continue
        step_if = step["if"]
        if infra_ifs == {step_if}:
            gate_match = PRE_STEP_GATE_OUTPUT_RE.fullmatch(step_if.strip())
            if gate_match is not None:
                gate_idx = id_to_index.get(gate_match.group(1))
                if gate_idx is not None and gate_idx < idx:
                    allowed.add(sid)
    return frozenset(allowed)


def step_writes_attempted_before_lifecycle(step):
    if not step_shell_and_wd_ok(step):
        return False
    run_text = step.get("run")
    if not isinstance(run_text, str):
        return False
    return run_text.strip(" \t\n") in ATTEMPTED_CLUSTER_RUNS


def is_valid_attempted_flag_group(conjunct, steps, stop_index, start_indices):
    inner = strip_balanced_outer_parens(conjunct)
    id_to_index = unique_step_id_indices(steps)
    ref_ids = set()
    for part in inner.split("||"):
        match = ATTEMPTED_OUTPUT_RE.fullmatch(part.strip())
        if match is None:
            return False
        sid = match.group(1)
        idx = id_to_index.get(sid)
        if idx is None or idx >= stop_index:
            return False
        if not step_writes_attempted_before_lifecycle(steps[idx]):
            return False
        ref_ids.add(sid)
    for start_idx in start_indices:
        if steps[start_idx].get("id") not in ref_ids:
            return False
    return True


def is_valid_always_step(
    step,
    expected_runs,
    *,
    pre_workload_ids=frozenset(),
    steps=(),
    step_index=0,
    start_indices=(),
    allow_attempted_flags=False,
):
    conjuncts = split_top_level_and_conjuncts(step.get("if"))
    if conjuncts is None or not has_standalone_always_conjunct(conjuncts):
        return False
    for conjunct in conjuncts:
        stripped = conjunct.strip()
        if STANDALONE_ALWAYS_RE.fullmatch(stripped) is not None:
            continue
        outcome_match = PRE_WORKLOAD_OUTCOME_RE.fullmatch(stripped)
        if outcome_match is not None and outcome_match.group(1) in pre_workload_ids:
            continue
        if allow_attempted_flags and is_valid_attempted_flag_group(stripped, steps, step_index, start_indices):
            continue
        return False
    if not is_continue_on_error_safe(step):
        return False
    if not step_shell_and_wd_ok(step):
        return False
    run_text = step.get("run")
    if not isinstance(run_text, str):
        return False
    return run_text.strip() in expected_runs


def resolve_dispatch_step_id(job):
    """Return the dispatch step ID if `job` is the exact 3-step resolve-dispatch job, else None."""
    if "container" in job or not defaults_shell_and_wd_ok(job):
        return None
    if env_has_forbidden_key(job.get("env"), block_github_ref=True) is not None:
        return None
    steps = job.get("steps", [])
    if len(steps) != 3:
        return None
    for step in steps:
        if "if" in step or not is_continue_on_error_safe(step):
            return None
        if env_has_forbidden_key(step.get("env"), block_github_ref=True) is not None:
            return None
    step0, step1, step2 = steps
    if (
        "uses" in step0
        or not step_shell_and_wd_ok(step0)
        or not isinstance(step0.get("run"), str)
        or step0["run"].strip() != RESOLVE_GUARD_RUN
    ):
        return None
    uses1 = step1.get("uses")
    with1 = step1.get("with")
    if (
        "run" in step1
        or not isinstance(uses1, str)
        or not uses1.startswith("actions/checkout@")
        or not isinstance(with1, dict)
        or with1.get("ref") != "${{ github.sha }}"
        or "path" in with1
        or "repository" in with1
    ):
        return None
    rid = step2.get("id")
    if (
        not isinstance(rid, str)
        or not rid.strip()
        or rid not in unique_step_id_indices(steps)
        or not step_shell_and_wd_ok(step2)
        or not isinstance(step2.get("run"), str)
        or step2["run"].strip() != RESOLVE_DISPATCH_RUN
    ):
        return None
    return rid.strip()


def resolve_output_bound(prereq_job, rid, key):
    val = prereq_job["outputs"].get(key)
    return isinstance(val, str) and val.strip() == f"${{{{ steps.{rid}.outputs.{key} }}}}"


def job_has_matching_output_gate(job, prereq_id, prereq_job, out_key, out_val):
    conjuncts = split_top_level_and_conjuncts(job.get("if"))
    if conjuncts is None:
        return False
    accepted_pairs = {(out_key, out_val)}
    rid = resolve_dispatch_step_id(prereq_job)
    if rid is not None and resolve_output_bound(prereq_job, rid, out_key):
        if (out_key, out_val) == ("run_batch_stop", "'true'") and resolve_output_bound(prereq_job, rid, "run_batch"):
            accepted_pairs.add(("run_batch", "'true'"))
        elif (out_key, out_val) == ("run_full_c3", "'true'"):
            if resolve_output_bound(prereq_job, rid, "run_probe"):
                accepted_pairs.add(("run_probe", "'true'"))
            if resolve_output_bound(prereq_job, rid, "run_full_c0"):
                accepted_pairs.add(("run_full_c0", "'true'"))
    for conjunct in conjuncts:
        match = STOP_JOB_NEEDS_OUTPUT_RE.fullmatch(normalize_eq_conjunct(conjunct))
        if match is not None and match.group(1) == prereq_id and (match.group(2), match.group(3)) in accepted_pairs:
            return True
    return False


def is_unskippable_non_azure_prereq(job_id, jobs, azure_set, azure_needed_by_stop):
    if job_id not in jobs or job_id in azure_set:
        return False
    job = jobs[job_id]
    if not (set(normalized_needs(job)) <= {"authorize"}):
        return False
    if job_id != "authorize":
        if not azure_needed_by_stop:
            return False
        if not all(job_id in normalized_needs(jobs[aj]) for aj in azure_needed_by_stop):
            return False
        if any(STATUS_OVERRIDE_FUNC_RE.search(jobs[aj].get("if") or "") is not None for aj in azure_needed_by_stop):
            return False
    if "if" not in job:
        return True
    conjuncts = split_top_level_and_conjuncts(job["if"])
    if conjuncts is None:
        return False
    normalized = [normalize_eq_conjunct(c) for c in conjuncts]
    return normalized == ["needs.authorize.outputs.authorized_attempt == github.run_attempt"]


def is_valid_stop_job_if(stop_job, jobs, azure_jobs):
    conjuncts = split_top_level_and_conjuncts(stop_job.get("if"))
    if conjuncts is None or not has_standalone_always_conjunct(conjuncts):
        return False
    azure_set = frozenset(azure_jobs)
    stop_needs = frozenset(normalized_needs(stop_job))
    azure_needed_by_stop = stop_needs & azure_set
    eligible_prereqs = frozenset(
        jid
        for jid in stop_needs
        if is_unskippable_non_azure_prereq(jid, jobs, azure_set, azure_needed_by_stop)
    )
    for conjunct in conjuncts:
        normalized = normalize_eq_conjunct(conjunct)
        if STANDALONE_ALWAYS_RE.fullmatch(normalized) is not None:
            continue
        if normalized == "needs.authorize.outputs.authorized_attempt == github.run_attempt":
            continue
        result_match = STOP_JOB_NEEDS_RESULT_RE.fullmatch(normalized)
        if result_match is not None and result_match.group(1) in eligible_prereqs:
            continue
        output_match = STOP_JOB_NEEDS_OUTPUT_RE.fullmatch(normalized)
        if output_match is not None:
            jid, out_key, out_val = output_match.group(1), output_match.group(2), output_match.group(3)
            if jid in eligible_prereqs and jid != "authorize":
                prereq_job = jobs[jid]
                outputs = prereq_job.get("outputs")
                if (
                    isinstance(outputs, dict)
                    and out_key in outputs
                    and all(
                        job_has_matching_output_gate(jobs[aj], jid, prereq_job, out_key, out_val)
                        for aj in azure_needed_by_stop
                    )
                ):
                    continue
        return False
    return True


def job_env_and_defaults_ok_for_teardown(job):
    if "container" in job:
        return False
    if not defaults_shell_and_wd_ok(job):
        return False
    if env_has_forbidden_key(job.get("env")) is not None:
        return False
    for step in job.get("steps", []):
        if env_has_forbidden_key(step.get("env")) is not None:
            return False
    return True


def is_workload_phase_step(step):
    run_text = step.get("run")
    if not isinstance(run_text, str):
        return False
    if "apply-ephemeral" in run_text:
        return True
    for match in PHASE_SH_RE.finditer(run_text):
        subcommand = match.group(1)
        if subcommand not in POST_DESTROY_PHASE_SUBCOMMANDS and not subcommand.startswith("cleanup-"):
            return True
    return False


def check_teardown_guard(document, jobs, azure_jobs):
    errors = []
    if "env" in document:
        errors.append("workflow-level `env` is forbidden on workflows with Azure-reaching jobs")
    if not defaults_shell_and_wd_ok(document):
        errors.append("workflow-level `defaults.run` overrides shell or working-directory")
    for job_name in azure_jobs:
        job = jobs[job_name]
        if "container" in job:
            errors.append(f"job `{job_name}` must not define `container`")
        if not defaults_shell_and_wd_ok(job):
            errors.append(f"job `{job_name}` `defaults.run` overrides shell or working-directory")
        bad_job_env = env_has_forbidden_key(job.get("env"))
        if bad_job_env is not None:
            errors.append(f"job `{job_name}` `env` contains forbidden key `{bad_job_env}`")
        steps = job.get("steps", [])
        for idx, step in enumerate(steps):
            bad_step_env = env_has_forbidden_key(step.get("env"))
            if bad_step_env is not None:
                errors.append(f"job `{job_name}` step {idx} `env` contains forbidden key `{bad_step_env}`")

        env_name = environment_name(job)
        is_stop_job = isinstance(env_name, str) and env_name.strip().lower() == "parchwell-sweeper"
        if is_stop_job:
            if any(isinstance(s.get("run"), str) and "apply-ephemeral" in s["run"] for s in steps):
                errors.append(f"stop job `{job_name}` must not invoke `apply-ephemeral`")
            if not is_valid_stop_job_if(job, jobs, azure_jobs):
                errors.append(
                    f"stop job `{job_name}` `if` must include `always()` with only allowed cleanup prerequisites and no `false` or `||`"
                )
            if not any(
                is_valid_always_step(
                    step,
                    STOP_CLUSTER_COMMANDS,
                    pre_workload_ids=pre_workload_step_ids(steps, idx),
                )
                for idx, step in enumerate(steps)
            ):
                errors.append(f"stop job `{job_name}` must have an unconditional `always()` `stop-cluster` step")
            continue

        destroy_indices = [
            idx
            for idx, step in enumerate(steps)
            if is_valid_always_step(
                step,
                frozenset((DESTROY_EPHEMERAL_COMMAND,)),
                pre_workload_ids=pre_workload_step_ids(steps, idx),
                steps=steps,
                step_index=idx,
            )
        ]
        if not destroy_indices:
            errors.append(f"job `{job_name}` must have an unconditional `always()` `destroy-ephemeral` step")
        else:
            last_destroy = max(destroy_indices)
            late_work = [idx for idx, step in enumerate(steps) if is_workload_phase_step(step) and idx >= last_destroy]
            if late_work:
                errors.append(
                    f"job `{job_name}` `destroy-ephemeral` must appear after all `apply-ephemeral` and workload `phase.sh` steps"
                )

        start_indices = [
            idx
            for idx, step in enumerate(steps)
            if isinstance(step.get("run"), str)
            and ("start-cluster" in step["run"] or "apply-cluster" in step["run"])
        ]
        if start_indices:
            stop_after = max(start_indices + destroy_indices)
            same_job_stop = any(
                idx > stop_after
                and is_valid_always_step(
                    step,
                    STOP_CLUSTER_COMMANDS,
                    pre_workload_ids=pre_workload_step_ids(steps, idx),
                    steps=steps,
                    step_index=idx,
                    start_indices=start_indices,
                    allow_attempted_flags=True,
                )
                for idx, step in enumerate(steps)
            )
            downstream_stop = False
            for other_name, other_job in jobs.items():
                if other_name == job_name:
                    continue
                if job_name not in normalized_needs(other_job):
                    continue
                if not job_env_and_defaults_ok_for_teardown(other_job):
                    continue
                if not is_valid_stop_job_if(other_job, jobs, azure_jobs):
                    continue
                other_steps = other_job.get("steps", [])
                if any(
                    is_valid_always_step(
                        step,
                        STOP_CLUSTER_COMMANDS,
                        pre_workload_ids=pre_workload_step_ids(other_steps, oidx),
                    )
                    for oidx, step in enumerate(other_steps)
                ):
                    downstream_stop = True
                    break
            if not same_job_stop and not downstream_stop:
                errors.append(
                    f"job `{job_name}` invokes `start-cluster` or `apply-cluster` without an unconditional `always()` `stop-cluster` step after teardown or downstream stop job"
                )
    return errors


def check_workflow_file(root, relative, allowlist, yaml_module, loader, new_mode=None, head_rev=None):
    """Return a list of (code, relative, detail) findings for one non-deleted workflow file."""
    findings = []
    if new_mode is not None and new_mode not in VALID_GIT_MODES:
        findings.append(("unreadable-workflow", relative, f"unsupported git mode `{new_mode}`"))
        return findings
    parts = relative.split("/")
    if len(parts) != 3 or parts[0] != ".github" or parts[1] != "workflows":
        findings.append(("unreadable-workflow", relative, "workflow must be directly under `.github/workflows/`"))
        return findings
    basename = parts[2]
    if WORKFLOW_BASENAME_RE.fullmatch(basename) is None:
        findings.append(("unreadable-workflow", relative, f"invalid workflow basename `{basename}`"))
        return findings
    if head_rev is not None:
        try:
            raw_bytes = run_git(["cat-file", "blob", f"{head_rev}:{relative}"], root)
            text = raw_bytes.decode("utf-8")
        except (GateError, UnicodeDecodeError) as error:
            findings.append(("unreadable-workflow", relative, f"cannot read blob at `{head_rev}`: {type(error).__name__}"))
            return findings
    else:
        full_path = os.path.join(root, *parts)
        if os.path.islink(full_path) or not os.path.isfile(full_path):
            findings.append(("unreadable-workflow", relative, "workflow path is not a regular file"))
            return findings
        try:
            text = Path(full_path).read_bytes().decode("utf-8")
        except (OSError, UnicodeDecodeError) as error:
            findings.append(("unreadable-workflow", relative, f"cannot read file: {type(error).__name__}"))
            return findings
    try:
        document = yaml_module.load(text, Loader=loader)
        events, jobs = validate_document(document)
    except UnreadableWorkflow as error:
        findings.append(("unreadable-workflow", relative, str(error)))
        return findings
    except RecursionError:
        findings.append(("unreadable-workflow", relative, "YAML nesting is too deep"))
        return findings
    except yaml_module.YAMLError as error:
        reason = " ".join(str(error).split()) or "invalid YAML"
        findings.append(("unreadable-workflow", relative, f"invalid YAML: {reason}"))
        return findings

    if events != ["workflow_dispatch"]:
        findings.append(("forbidden-trigger", relative, f"triggers must be `workflow_dispatch` only, got {events}"))

    for job_name, job in jobs.items():
        job_uses = job.get("uses")
        if job_uses is not None:
            if ACTION_PIN_RE.fullmatch(job_uses) is None:
                findings.append(("unpinned-action", relative, f"job `{job_name}` uses unpinned `{job_uses}`"))
            else:
                findings.append(
                    ("disallowed-action", relative, f"job `{job_name}` reusable workflow call `{job_uses}` is disallowed")
                )
        for idx, step in enumerate(job.get("steps", [])):
            uses = step.get("uses")
            if uses is None:
                continue
            if ACTION_PIN_RE.fullmatch(uses) is None:
                findings.append(("unpinned-action", relative, f"job `{job_name}` step {idx} uses unpinned `{uses}`"))
            elif uses not in allowlist:
                findings.append(("disallowed-action", relative, f"job `{job_name}` step {idx} action `{uses}` is not allowlisted"))

    azure_jobs = [job_name for job_name, job in jobs.items() if is_azure_reaching(document, job)]
    if azure_jobs:
        for detail in check_dispatch_budget(document, jobs, azure_jobs, basename, allowlist):
            findings.append(("missing-dispatch-budget", relative, detail))
        for detail in check_main_ref_guard(document, jobs, azure_jobs):
            findings.append(("missing-main-ref-guard", relative, detail))
        for detail in check_teardown_guard(document, jobs, azure_jobs):
            findings.append(("missing-teardown-guard", relative, detail))
    return findings


def resolve_event_diff_revisions(env, root):
    event_name = env.get("GITHUB_EVENT_NAME")
    if event_name in ("push", "workflow_dispatch"):
        return ("skip", event_name, None)
    if event_name == "pull_request":
        event_path = env.get("GITHUB_EVENT_PATH")
        if not event_path:
            raise GateError("usage", "GITHUB_EVENT_PATH is not set")
        try:
            payload = json.loads(Path(event_path).read_text(encoding="utf-8"))
            pr = payload["pull_request"]
            head_sha = pr["head"]["sha"]
            base_ref = pr["base"]["ref"]
            base_sha = pr["base"]["sha"]
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise GateError("usage", f"cannot read pull_request event payload: {type(error).__name__}") from error
        if not isinstance(head_sha, str) or not SHA_RE.fullmatch(head_sha):
            raise GateError("usage", "pull_request.head.sha is missing or invalid")
        if not isinstance(base_sha, str) or not SHA_RE.fullmatch(base_sha):
            raise GateError("usage", "pull_request.base.sha is missing or invalid")
        if not isinstance(base_ref, str) or not base_ref:
            raise GateError("usage", "pull_request.base.ref is missing or invalid")
        local_head = run_git(["rev-parse", "HEAD"], root).decode("ascii", errors="replace").strip()
        if local_head != head_sha:
            raise GateError("error", f"local HEAD {local_head} does not match pull_request.head.sha {head_sha}")
        base_target = base_sha
        if base_ref == "main":
            verify = subprocess.run(
                ["git", "rev-parse", "--verify", "refs/remotes/origin/main"],
                cwd=root,
                capture_output=True,
                check=False,
            )
            if verify.returncode == 0:
                base_target = "refs/remotes/origin/main"
        merge_base = run_git(["merge-base", base_target, head_sha], root).decode("ascii", errors="replace").strip()
        return ("diff", merge_base, head_sha)
    if event_name == "merge_group":
        commit_sha = env.get("GITHUB_SHA")
        if not commit_sha or not SHA_RE.fullmatch(commit_sha):
            raise GateError("usage", "GITHUB_SHA is missing or invalid")
        parents_line = run_git(["rev-list", "--parents", "-n", "1", commit_sha], root).decode("ascii", errors="replace").strip()
        parts = parents_line.split()
        parents = parts[1:]
        if len(parents) != 2:
            return ("binding-parents", commit_sha, len(parents))
        return ("diff", parents[0], commit_sha)
    raise GateError("usage", f"unsupported GITHUB_EVENT_NAME {event_name!r}")


def parse_arguments(argv):
    parser = GateParser(prog="workflow-gate.py", allow_abbrev=False, add_help=False)
    subparsers = parser.add_subparsers(dest="command")
    check_parser = subparsers.add_parser("check", allow_abbrev=False, add_help=False)
    check_parser.add_argument("--base")
    check_parser.add_argument("--head")
    check_parser.add_argument("--root", default=".")
    check_parser.add_argument("--files", nargs="+")
    check_parser.add_argument("--allowlist", default=str(DEFAULT_ALLOWLIST))
    args = parser.parse_args(argv)
    if args.command != "check":
        raise GateError("usage", "expected subcommand `check`")
    if (args.base is None) != (args.head is None):
        raise GateError("usage", "--base and --head must be passed together")
    if args.base is not None and args.files is not None:
        raise GateError("usage", "--base/--head and --files are mutually exclusive")
    return args


def emit_findings(findings):
    lines = [f"{PREFIX}{code}: {path}: {detail}\n" for code, path, detail in findings]
    codes = [code for code, _, _ in findings]
    sys.stderr.write("".join(lines) + pointer_text(codes))


def main(argv, env=None):
    environ = os.environ if env is None else env
    try:
        args = parse_arguments(argv)
        if args.base is None and args.files is None:
            mode, first, second = resolve_event_diff_revisions(environ, args.root)
            if mode == "skip":
                sys.stdout.write(f"{PREFIX}skipped event={first}\n")
                return 0
            if mode == "binding-parents":
                emit_findings(
                    [("binding-parents", first, f"merge_group commit has {second} parent(s), expected 2")]
                )
                return 1
            base_rev, head_rev = first, second
        elif args.base is not None:
            mode, base_rev, head_rev = "diff", args.base, args.head
        else:
            mode, base_rev, head_rev = "files", None, None

        try:
            import yaml as yaml_module
        except ImportError as error:
            raise GateError("error", "PyYAML is not importable") from error

        allowlist = load_allowlist(args.allowlist)
        loader = make_loader(yaml_module)

        findings = []
        workflow_entries = []
        if mode == "diff":
            raw = run_git(["diff", "--raw", "--no-renames", "--no-ext-diff", "-z", base_rev, head_rev], args.root)
            entries, invalid_paths = parse_raw_diff(raw)
            for bad in invalid_paths:
                findings.append(("invalid-diff-path", bad, "changed path is invalid UTF-8 or fails path hygiene"))
            for path, status, new_mode in entries:
                if path.startswith(".github/workflows/"):
                    workflow_entries.append((path, status, new_mode))
        else:
            for path in args.files:
                if not is_valid_diff_path(path):
                    findings.append(("invalid-diff-path", path, "path fails path hygiene"))
                    continue
                if path.startswith(".github/workflows/"):
                    workflow_entries.append((path, "M", None))

        if findings:
            emit_findings(findings)
            return 1

        if not workflow_entries:
            sys.stdout.write(f"{PREFIX}PASS no workflow files changed\n")
            return 0

        checked_count = 0
        for path, status, new_mode in workflow_entries:
            parts = path.split("/")
            if len(parts) == 3 and parts[2] in RESERVED_WORKFLOWS:
                findings.append(("reserved-workflow", path, f"workflow `{parts[2]}` is human-reserved"))
                continue
            if status == "D":
                continue
            checked_count += 1
            findings.extend(
                check_workflow_file(
                    args.root,
                    path,
                    allowlist,
                    yaml_module,
                    loader,
                    new_mode=new_mode,
                    head_rev=head_rev if mode == "diff" else None,
                )
            )

        if findings:
            emit_findings(findings)
            return 1

        sys.stdout.write(f"{PREFIX}PASS {checked_count} workflow file(s) checked\n")
        return 0
    except GateError as error:
        sys.stderr.write(f"{PREFIX}{error.code}: {error.message}\n" + pointer_text([error.code]))
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
