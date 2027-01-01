#!/usr/bin/env python3
"""Load and validate the declarative scenario registry (charts/parchwell/scenario-registry.json)."""

import argparse
import json
from pathlib import Path
import re
import sys

REGISTRY_RELATIVE_PATH = "charts/parchwell/scenario-registry.json"

_TOP_LEVEL_KEYS = frozenset({"schema_version", "scenarios", "batches", "smokes"})
_SCENARIO_KEYS = frozenset({"dispatch_mode", "chart_kind", "batch_id", "phases", "consumer", "rehearsal", "workflow"})
_WORKFLOW_KEYS = frozenset({
    "probe_phase",
    "run_full_c0",
    "full_c3_phase",
    "final_workload_mode",
    "infra_flags",
    "cleanup_flags",
    "leftover_policy_run_prefix",
})
_WORKFLOW_INFRA_KEYS = frozenset({"k03_producer_topic_enabled", "eventhubs_legacy_log_format_enabled"})
_WORKFLOW_CLEANUP_KEYS = frozenset({"leftover_credentials_on_skip", "leftover_policies", "disable_dns_logging"})
_BATCH_KEYS = frozenset({
    "items",
    "allowed_run_kinds",
    "artifact_prefix",
    "selection_mode",
    "allowed_selections",
    "requires_all_items",
    "supports_auth_controls",
    "use_probe_v2_effective_scope_on_smoke",
})
_SMOKE_KEYS = frozenset({
    "scenario",
    "rehearsal_scenario",
    "phase",
    "configuration",
    "purpose",
    "module",
    "commands",
    "run_id_prefix",
    "artifact_subpath",
    "artifact_prefix",
    "infra_flags",
})
_SMOKE_COMMAND_KEYS = frozenset({"prepare", "run", "collect", "cleanup"})
_SMOKE_INFRA_KEYS = frozenset({"k03_producer_topic_enabled"})

_SCENARIO_ID_RE = re.compile(r"^[A-Z][0-9]{2}(?:-[a-z0-9]+)*$")
_BATCH_ID_RE = re.compile(r"^[a-z][a-z0-9-]*$")
_SMOKE_KEY_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
_SLUG_RE = re.compile(r"^[a-z0-9-]+$")
_PURPOSE_RE = re.compile(r"^[a-z0-9_]+$")
_MODULE_RE = re.compile(r"^[a-z0-9_]+\.py$")

_DISPATCH_MODES = frozenset({"standard", "batch"})
_STANDARD_CHART_KINDS = frozenset({"standard", "consumer", "producer-subject"})
_BATCH_CHART_KINDS = frozenset({"single-action", "idle-observation", "probe-v2", "ledger"})
_CHART_KINDS = _STANDARD_CHART_KINDS | _BATCH_CHART_KINDS
_PHASE_NAMES = frozenset({"probe", "C0", "C1", "C3"})
_CONFIG_NAMES = frozenset({"C0", "C1", "C3"})
_PROBE_PHASES = frozenset({"probe", "C0"})
_FULL_C3_PHASES = frozenset({"C1", "C3"})
_FINAL_WORKLOAD_MODES = frozenset({"allow-c3", "allow-images", "stop-only"})
_RUN_KINDS = frozenset({"smoke", "batch"})
_SELECTION_MODES = frozenset({"ordered_subset", "probe_batch_2", "explicit_list", "all_only"})


class RegistryError(ValueError):
    """Raised when the scenario registry fails schema or cross-reference validation."""


def _default_repo_root():
    return Path(__file__).resolve().parents[3]


def _resolve_root(repo_root):
    return Path(repo_root).resolve() if repo_root is not None else _default_repo_root()


def _is_bool(value):
    return type(value) is bool


def _is_int(value):
    return type(value) is int


def _is_nonempty_str(value):
    return isinstance(value, str) and bool(value)


def _require_exact_keys(mapping, expected, label):
    if not isinstance(mapping, dict):
        raise RegistryError(f"{label} must be a JSON object")
    actual = set(mapping)
    if actual != expected:
        missing = sorted(expected - actual)
        extra = sorted(actual - expected)
        raise RegistryError(f"{label} keys mismatch (missing={missing}, extra={extra})")


def _load_raw(repo_root):
    root = _resolve_root(repo_root)
    path = root / REGISTRY_RELATIVE_PATH
    if not path.is_file() or path.is_symlink():
        raise RegistryError(f"missing or non-regular registry file: {REGISTRY_RELATIVE_PATH}")
    try:
        raw = path.read_text(encoding="utf-8", errors="strict")
    except (OSError, UnicodeDecodeError) as error:
        raise RegistryError(f"cannot read registry file: {error}") from error

    def no_duplicates(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise RegistryError(f"duplicate JSON key: {key}")
            result[key] = value
        return result

    def no_constants(token):
        raise RegistryError(f"non-finite JSON constant: {token}")

    try:
        document = json.loads(raw, object_pairs_hook=no_duplicates, parse_constant=no_constants)
    except json.JSONDecodeError as error:
        raise RegistryError(f"malformed JSON: {error}") from error
    return root, document


def _validate_workflow(scenario_id, workflow, phases):
    label = f"scenarios.{scenario_id}.workflow"
    _require_exact_keys(workflow, _WORKFLOW_KEYS, label)

    probe_phase = workflow["probe_phase"]
    if not isinstance(probe_phase, str) or probe_phase not in _PROBE_PHASES or probe_phase not in phases:
        raise RegistryError(f"{label}.probe_phase must be 'probe' or 'C0' and exist in phases")

    run_full_c0 = workflow["run_full_c0"]
    if not _is_bool(run_full_c0):
        raise RegistryError(f"{label}.run_full_c0 must be a boolean")
    if run_full_c0 and "C0" not in phases:
        raise RegistryError(f"{label}.run_full_c0 requires 'C0' in phases")

    full_c3_phase = workflow["full_c3_phase"]
    if not isinstance(full_c3_phase, str) or full_c3_phase not in _FULL_C3_PHASES:
        raise RegistryError(f"{label}.full_c3_phase must be 'C1' or 'C3'")

    final_mode = workflow["final_workload_mode"]
    if not isinstance(final_mode, str) or final_mode not in _FINAL_WORKLOAD_MODES:
        raise RegistryError(f"{label}.final_workload_mode invalid: {final_mode!r}")
    if final_mode != "stop-only" and full_c3_phase not in phases:
        raise RegistryError(f"{label}.full_c3_phase {full_c3_phase!r} must exist in phases when final_workload_mode != 'stop-only'")

    infra_flags = workflow["infra_flags"]
    _require_exact_keys(infra_flags, _WORKFLOW_INFRA_KEYS, f"{label}.infra_flags")
    for flag_name, flag_value in infra_flags.items():
        if not _is_bool(flag_value):
            raise RegistryError(f"{label}.infra_flags.{flag_name} must be a boolean")

    if infra_flags["eventhubs_legacy_log_format_enabled"] and scenario_id != "H02":
        raise RegistryError(f"{label}.infra_flags.eventhubs_legacy_log_format_enabled is allowed only for H02")

    cleanup_flags = workflow["cleanup_flags"]
    _require_exact_keys(cleanup_flags, _WORKFLOW_CLEANUP_KEYS, f"{label}.cleanup_flags")
    for flag_name, flag_value in cleanup_flags.items():
        if not _is_bool(flag_value):
            raise RegistryError(f"{label}.cleanup_flags.{flag_name} must be a boolean")

    prefix = workflow["leftover_policy_run_prefix"]
    if cleanup_flags["leftover_policies"]:
        if not _is_nonempty_str(prefix) or not _SLUG_RE.fullmatch(prefix):
            raise RegistryError(f"{label}.leftover_policy_run_prefix must match ^[a-z0-9-]+$ when leftover_policies is true")
    elif prefix is not None:
        raise RegistryError(f"{label}.leftover_policy_run_prefix must be null when leftover_policies is false")


def _validate_scenarios(root, scenarios, batches):
    for scenario_id, entry in scenarios.items():
        if not isinstance(scenario_id, str) or not _SCENARIO_ID_RE.fullmatch(scenario_id):
            raise RegistryError(f"invalid scenario ID: {scenario_id!r}")
        label = f"scenarios.{scenario_id}"
        _require_exact_keys(entry, _SCENARIO_KEYS, label)

        dispatch_mode = entry["dispatch_mode"]
        chart_kind = entry["chart_kind"]
        batch_id = entry["batch_id"]
        phases = entry["phases"]
        consumer = entry["consumer"]
        rehearsal = entry["rehearsal"]
        workflow = entry["workflow"]

        if not isinstance(dispatch_mode, str) or dispatch_mode not in _DISPATCH_MODES:
            raise RegistryError(f"{label}.dispatch_mode invalid: {dispatch_mode!r}")
        if not isinstance(chart_kind, str) or chart_kind not in _CHART_KINDS:
            raise RegistryError(f"{label}.chart_kind invalid: {chart_kind!r}")
        if not _is_bool(consumer) or not _is_bool(rehearsal):
            raise RegistryError(f"{label}.consumer and rehearsal must be booleans")
        if consumer != (chart_kind == "consumer"):
            raise RegistryError(f"{label}.consumer must equal (chart_kind == 'consumer')")
        if not isinstance(phases, dict):
            raise RegistryError(f"{label}.phases must be a JSON object")

        if dispatch_mode == "standard":
            if batch_id is not None:
                raise RegistryError(f"{label}.batch_id must be null for standard scenarios")
            if chart_kind not in _STANDARD_CHART_KINDS:
                raise RegistryError(f"{label}.chart_kind {chart_kind!r} invalid for standard scenario")
            if not phases:
                raise RegistryError(f"{label}.phases must be non-empty for standard scenarios")
            for phase_name, config_id in phases.items():
                if (not isinstance(phase_name, str) or phase_name not in _PHASE_NAMES
                        or not isinstance(config_id, str) or config_id not in _CONFIG_NAMES):
                    raise RegistryError(f"{label}.phases mapping invalid: {phase_name!r} -> {config_id!r}")
            _validate_workflow(scenario_id, workflow, phases)
        else:
            if not _is_nonempty_str(batch_id) or batch_id not in batches:
                raise RegistryError(f"{label}.batch_id {batch_id!r} must reference an entry in batches")
            if chart_kind not in _BATCH_CHART_KINDS:
                raise RegistryError(f"{label}.chart_kind {chart_kind!r} invalid for batch scenario")
            if phases != {}:
                raise RegistryError(f"{label}.phases must be empty for batch scenarios")
            if rehearsal is not False:
                raise RegistryError(f"{label}.rehearsal must be false for batch scenarios")
            if workflow is not None:
                raise RegistryError(f"{label}.workflow must be null for batch scenarios")

        scenario_dir = root / "scenarios" / scenario_id
        scenario_yaml = scenario_dir / "scenario.yaml"
        if batch_id != "probe-batch-3" or scenario_dir.exists():
            # D03 has no Kafka client, so it has an expected outcome and no scenario definition.
            if not scenario_yaml.is_file() and not (scenario_id == "D03" and (scenario_dir / "expected.yaml").is_file()):
                raise RegistryError(f"{label}: missing scenarios/{scenario_id}/scenario.yaml")


def _validate_batches(batches, scenarios):
    for batch_id, entry in batches.items():
        if not isinstance(batch_id, str) or not _BATCH_ID_RE.fullmatch(batch_id):
            raise RegistryError(f"invalid batch ID: {batch_id!r}")
        if batch_id in scenarios:
            raise RegistryError(f"batch ID collides with scenario ID: {batch_id!r}")
        label = f"batches.{batch_id}"
        _require_exact_keys(entry, _BATCH_KEYS, label)

        items = entry["items"]
        if not isinstance(items, list) or not items or not all(_is_nonempty_str(item) for item in items):
            raise RegistryError(f"{label}.items must be a non-empty list of scenario IDs")
        if len(set(items)) != len(items):
            raise RegistryError(f"{label}.items contains duplicate entries")
        for item in items:
            if item not in scenarios:
                raise RegistryError(f"{label}.items references unknown scenario: {item!r}")
            item_entry = scenarios[item]
            if item_entry["dispatch_mode"] != "batch" or item_entry["batch_id"] != batch_id:
                raise RegistryError(f"{label}.items entry {item!r} does not match dispatch_mode='batch' and batch_id={batch_id!r}")

        allowed_run_kinds = entry["allowed_run_kinds"]
        if (not isinstance(allowed_run_kinds, list) or not allowed_run_kinds
                or not all(isinstance(kind, str) and kind in _RUN_KINDS for kind in allowed_run_kinds)
                or len(set(allowed_run_kinds)) != len(allowed_run_kinds)):
            raise RegistryError(f"{label}.allowed_run_kinds must be a non-empty unique subset of ['smoke', 'batch']")

        artifact_prefix = entry["artifact_prefix"]
        if not _is_nonempty_str(artifact_prefix) or not _SLUG_RE.fullmatch(artifact_prefix):
            raise RegistryError(f"{label}.artifact_prefix must match ^[a-z0-9-]+$")

        selection_mode = entry["selection_mode"]
        if not isinstance(selection_mode, str) or selection_mode not in _SELECTION_MODES:
            raise RegistryError(f"{label}.selection_mode invalid: {selection_mode!r}")

        allowed_selections = entry["allowed_selections"]
        if selection_mode == "explicit_list":
            if not isinstance(allowed_selections, list) or not allowed_selections:
                raise RegistryError(f"{label}.allowed_selections must be a non-empty list for explicit_list")
            item_set = set(items)
            for selection in allowed_selections:
                if not _is_nonempty_str(selection):
                    raise RegistryError(f"{label}.allowed_selections entry must be a non-empty string")
                parts = selection.split(",")
                if len(set(parts)) != len(parts) or not all(part in item_set for part in parts):
                    raise RegistryError(f"{label}.allowed_selections entry invalid: {selection!r}")
        elif allowed_selections is not None:
            raise RegistryError(f"{label}.allowed_selections must be null unless selection_mode is 'explicit_list'")

        for flag in ("requires_all_items", "supports_auth_controls", "use_probe_v2_effective_scope_on_smoke"):
            if not _is_bool(entry[flag]):
                raise RegistryError(f"{label}.{flag} must be a boolean")

    for scenario_id, entry in scenarios.items():
        if entry["dispatch_mode"] == "batch":
            batch_id = entry["batch_id"]
            if batch_id not in batches or scenario_id not in batches[batch_id]["items"]:
                raise RegistryError(f"scenarios.{scenario_id} is missing from batches.{batch_id}.items")


def _validate_smokes(root, smokes, scenarios):
    seen_commands = set()
    for smoke_key, entry in smokes.items():
        if not isinstance(smoke_key, str) or not _SMOKE_KEY_RE.fullmatch(smoke_key):
            raise RegistryError(f"invalid smoke key: {smoke_key!r}")
        label = f"smokes.{smoke_key}"
        _require_exact_keys(entry, _SMOKE_KEYS, label)

        scenario_id = entry["scenario"]
        if not _is_nonempty_str(scenario_id) or scenario_id not in scenarios:
            raise RegistryError(f"{label}.scenario references unknown scenario: {scenario_id!r}")
        scenario_entry = scenarios[scenario_id]
        if scenario_entry["dispatch_mode"] != "standard":
            raise RegistryError(f"{label}.scenario {scenario_id!r} must be a standard scenario")

        rehearsal_scenario = entry["rehearsal_scenario"]
        if rehearsal_scenario is not None:
            if not _is_nonempty_str(rehearsal_scenario) or rehearsal_scenario not in scenarios:
                raise RegistryError(f"{label}.rehearsal_scenario references unknown scenario: {rehearsal_scenario!r}")
            if not scenarios[rehearsal_scenario]["rehearsal"]:
                raise RegistryError(f"{label}.rehearsal_scenario {rehearsal_scenario!r} must have rehearsal=true")

        phase = entry["phase"]
        configuration = entry["configuration"]
        if not isinstance(phase, str) or phase not in scenario_entry["phases"] or configuration != scenario_entry["phases"][phase]:
            raise RegistryError(f"{label} phase/configuration {phase!r}/{configuration!r} does not match scenarios.{scenario_id}.phases")

        purpose = entry["purpose"]
        if not _is_nonempty_str(purpose) or not _PURPOSE_RE.fullmatch(purpose):
            raise RegistryError(f"{label}.purpose must match ^[a-z0-9_]+$")

        module = entry["module"]
        if not _is_nonempty_str(module) or not _MODULE_RE.fullmatch(module):
            raise RegistryError(f"{label}.module must match ^[a-z0-9_]+\\.py$")
        module_path = root / "infra/scripts/phase" / module
        if not module_path.is_file():
            raise RegistryError(f"{label}.module missing: infra/scripts/phase/{module}")

        commands = entry["commands"]
        _require_exact_keys(commands, _SMOKE_COMMAND_KEYS, f"{label}.commands")
        for command_role, command_name in commands.items():
            if command_role == "cleanup" and command_name is None:
                continue
            if not _is_nonempty_str(command_name) or not _SLUG_RE.fullmatch(command_name):
                raise RegistryError(f"{label}.commands.{command_role} must match ^[a-z0-9-]+$")
            if command_name in seen_commands:
                raise RegistryError(f"duplicate smoke command name: {command_name!r}")
            seen_commands.add(command_name)

        run_id_prefix = entry["run_id_prefix"]
        if commands["cleanup"] is not None:
            if not _is_nonempty_str(run_id_prefix) or not _SLUG_RE.fullmatch(run_id_prefix):
                raise RegistryError(f"{label}.run_id_prefix must match ^[a-z0-9-]+$ when commands.cleanup is set")
        elif run_id_prefix is not None:
            raise RegistryError(f"{label}.run_id_prefix must be null when commands.cleanup is null")

        for field in ("artifact_subpath", "artifact_prefix"):
            value = entry[field]
            if not _is_nonempty_str(value) or not _SLUG_RE.fullmatch(value):
                raise RegistryError(f"{label}.{field} must match ^[a-z0-9-]+$")

        infra_flags = entry["infra_flags"]
        _require_exact_keys(infra_flags, _SMOKE_INFRA_KEYS, f"{label}.infra_flags")
        if not _is_bool(infra_flags["k03_producer_topic_enabled"]):
            raise RegistryError(f"{label}.infra_flags.k03_producer_topic_enabled must be a boolean")


def validate_registry(repo_root=None):
    """Validate and return the parsed scenario registry dictionary."""
    root, document = _load_raw(repo_root)
    _require_exact_keys(document, _TOP_LEVEL_KEYS, "registry")
    if not _is_int(document["schema_version"]) or document["schema_version"] != 1:
        raise RegistryError("registry.schema_version must be integer 1")
    for section in ("scenarios", "batches", "smokes"):
        if not isinstance(document[section], dict) or not document[section]:
            raise RegistryError(f"registry.{section} must be a non-empty JSON object")
    scenarios = document["scenarios"]
    batches = document["batches"]
    smokes = document["smokes"]
    _validate_scenarios(root, scenarios, batches)
    _validate_batches(batches, scenarios)
    _validate_smokes(root, smokes, scenarios)
    return document


def load_registry(repo_root=None):
    """Alias for validate_registry used by runtime phase scripts."""
    return validate_registry(repo_root)


def standard_scenarios(repo_root=None):
    data = load_registry(repo_root)
    return {name: dict(entry["phases"]) for name, entry in data["scenarios"].items() if entry["dispatch_mode"] == "standard"}


def consumer_scenarios(repo_root=None):
    data = load_registry(repo_root)
    return tuple(name for name, entry in data["scenarios"].items() if entry["consumer"])


def rehearsal_gated(repo_root=None):
    data = load_registry(repo_root)
    return tuple(name for name, entry in data["scenarios"].items() if entry["rehearsal"])


def producer_scenarios(repo_root=None):
    data = load_registry(repo_root)
    return tuple(name for name, entry in data["scenarios"].items() if entry["chart_kind"] == "producer-subject")


def smoke_commands(repo_root=None):
    data = load_registry(repo_root)
    mapping = {}
    for entry in data["smokes"].values():
        module = entry["module"]
        for role, command_name in entry["commands"].items():
            if command_name is not None:
                mapping[command_name] = (module, role)
    return mapping


def batch_items_map(repo_root=None):
    data = load_registry(repo_root)
    return {name: tuple(entry["items"]) for name, entry in data["batches"].items()}


def batch_3_selections(repo_root=None):
    data = load_registry(repo_root)
    return tuple(data["batches"]["probe-batch-3"]["allowed_selections"])


def main(argv=None):
    parser = argparse.ArgumentParser(description="Validate charts/parchwell/scenario-registry.json")
    subparsers = parser.add_subparsers(dest="command", required=True)
    validate_parser = subparsers.add_parser("validate", help="Validate the scenario registry offline")
    validate_parser.add_argument("--repo", default=None, help="Repository root path")
    args = parser.parse_args(argv)
    try:
        data = validate_registry(args.repo)
    except RegistryError as error:
        print(f"scenario-registry: error: {error}", file=sys.stderr)
        return 1
    print(
        f"scenario-registry: pass ({len(data['scenarios'])} scenarios, "
        f"{len(data['batches'])} batches, {len(data['smokes'])} smokes)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
