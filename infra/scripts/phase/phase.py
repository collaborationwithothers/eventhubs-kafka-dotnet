#!/usr/bin/env python3
"""Run scenario phase commands while keeping private inputs separate from evidence."""

import ctypes
from datetime import datetime, timezone
import functools
import math
import json
import os
from pathlib import Path
import re
import runpy
import socket
import subprocess
import sys
import tempfile
import importlib.util
import time
import http.client
import signal
import urllib.error
import urllib.request
from urllib.parse import urlsplit

MIB = 1024 * 1024
# Hari's policy wait, not a measured readiness time (decision 6765011642).
STORAGE_READINESS_WAIT_SECONDS = 120
@functools.cache
def registry_module():
    """Load registry.py once, so that every caller reads the same registry schema."""
    source = Path(__file__).with_name("registry.py")
    spec = importlib.util.spec_from_file_location("parchwell_registry", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_REGISTRY = registry_module()
_REGISTRY_DATA = _REGISTRY.load_registry()
_BATCH_ITEMS = _REGISTRY.batch_items_map()

SCENARIOS = _REGISTRY.standard_scenarios()
# Scenarios that run a subject and a witness consumer member Job per repeat (consumer_repeat.py).
CONSUMER_SCENARIOS = _REGISTRY.consumer_scenarios()
MODES = ("start-line", "loadgen", "verify")
B10_SCIENTIFIC_RUN = r"b10-[0-9]+-[0-9]+"
B10_MODES = ("start-line", "loadgen", "loadgen2", "verify")
B10_PHASE_MODES = ("b10-sweep-line", "b10-sweep")
B10_FINAL_MODE = "b10-final-sweep"
B10_ORCHESTRATION_SECONDS = 18000
B10_LIFECYCLE_SECONDS = 120
B10_RECEIPT_MAXIMUM = 65536
SINGLE_ACTION_CONFIGURATIONS = (
    ('B01', 'C0', 'loadgen'), ('B01', 'C1', 'loadgen'),
    ('B03', 'C1', 'loadgen'), ('B03', 'C2', 'loadgen'),
    ('B03', 'C3', 'loadgen'), ('B03', 'C4', 'loadgen'),
    ('B05', 'C1', 'loadgen'),
    ('C08', 'C0', 'probe'), ('C08', 'C1', 'probe'),
    ('C12', 'C1', 'probe'), ('C12', 'C2', 'probe'),
    ('F04', 'C0', 'loadgen'), ('F04', 'C1', 'loadgen'),
    ('F04', 'C2', 'probe'), ('F04', 'C3', 'loadgen'),
    ('F04', 'C4', 'probe'),
)
SINGLE_ACTION_ITEMS = _BATCH_ITEMS["probe-batch"]
SINGLE_ACTION_MODES = ("single-action", "single-action-judge", "single-action-seed")
IDLE_MODE = "idle-observation"
IDLE_JUDGE_MODE = "idle-observation-judge"
IDLE_ITEMS = _BATCH_ITEMS["idle-observation"]
LEDGER_MODE = "ledger-batch"
# The batches that run on the single-action V2 route; their items are in probe_v2.py.
V2_BATCHES = tuple(
    name for name, entry in _REGISTRY_DATA["batches"].items()
    if all(_REGISTRY_DATA["scenarios"][item]["chart_kind"] == "probe-v2" for item in entry["items"])
)
LEDGER_ITEMS = _BATCH_ITEMS["ledger-batch"]
SMOKE_MARKER = {"native_loaded": True, "scenario_files": 3, "uid_expected": 1654}
SEED_SMOKE_MARKER = {"mode": "single-action-seed-smoke", "native_loaded": True, "uid_expected": 1654}
SEED_RECEIPT_MARKER = "PARCHWELL_F04_SEED_RECEIPT "
BATCH_START_CAP = 14400
SEED_DEADLINE = 1050
PAIR_DEADLINE = 3360
TERMINATION_RESERVE = 5
SINGLE_ACTION_INPUT_DEPTH = 32
SLOTS = (1, 2, 3, 4, 5)
CANDIDATE_MAXIMUM = 16_777_216  # PhaseCandidateCodec.MaximumBytes
LABEL = r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?"
RESOURCE = r"/subscriptions/[0-9a-fA-F-]{36}/resourceGroups/[^/\r\n]+/providers/Microsoft.ContainerService/managedClusters/[^/\r\n]+"
DIGEST = r"sha256:[0-9a-f]{64}"
BAD_OUTCOMES = {"render_failed", "apply_failed", "unknown", "collect_error", "not_attempted"}


class Failure(Exception):
    def __init__(self, message, code=2):
        super().__init__(message)
        self.code = code


@functools.cache
def probe_v2_module():
    """Load probe_v2.py once, so that every caller reads the same batch table."""
    source = Path(__file__).with_name("probe_v2.py")
    spec = importlib.util.spec_from_file_location("parchwell_probe_v2", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def scenario():
    selected = os.environ.get("PARCHWELL_SCENARIO", "A01")
    if selected not in (*SCENARIOS, "probe-batch", *V2_BATCHES, IDLE_MODE, LEDGER_MODE):
        raise Failure("unsupported scenario")
    return selected


def capture_authentication_metadata():
    value = os.environ.get('PARCHWELL_CAPTURE_AUTHENTICATION_METADATA')
    if value is None or value == 'false':
        return False
    if value == 'true':
        return True
    raise Failure('unsupported probe batch selection')


def test_handler_refresh_path():
    value = os.environ.get('PARCHWELL_TEST_HANDLER_REFRESH_PATH')
    if value is None or value == 'false':
        return False
    if value == 'true':
        return True
    raise Failure('unsupported probe batch selection')


def test_native_authentication():
    value = os.environ.get('PARCHWELL_TEST_NATIVE_AUTHENTICATION')
    if value is None or value == 'false':
        return False
    if value == 'true':
        return True
    raise Failure('unsupported probe batch selection')


def batch_items():
    value = os.environ.get('PARCHWELL_BATCH_ITEMS', 'all')
    selected_scenario = os.environ.get('PARCHWELL_SCENARIO')
    capture = capture_authentication_metadata()
    refresh_test = test_handler_refresh_path()
    native_test = test_native_authentication()
    if selected_scenario == 'probe-batch-2':
        kind = os.environ.get('PARCHWELL_RUN_KIND')
        if refresh_test and not (kind == 'smoke' and value == 'authentication-controls' and capture):
            raise Failure('unsupported probe batch selection')
        if native_test and not (kind == 'smoke' and value == 'authentication-controls' and capture and not refresh_test):
            raise Failure('unsupported probe batch selection')
        available = list(probe_v2_module().BATCHES['probe-batch-2'])
        if kind == 'smoke' and value == 'all' and not capture:
            return available
        if kind == 'smoke' and value == 'authentication-controls' and capture:
            return ['F06']
        if kind == 'batch' and not capture:
            selected = available if value == 'all' else value.split(',')
            if selected and selected == [item for item in available if item in selected]:
                return selected
        raise Failure('unsupported probe batch selection')
    if capture or refresh_test or native_test:
        raise Failure('unsupported probe batch selection')
    if selected_scenario == 'probe-batch-3':
        probe = probe_v2_module()
        kind = os.environ.get('PARCHWELL_RUN_KIND')
        if kind in ('smoke', 'batch') and value in probe.BATCH_3_SELECTIONS:
            selected = value.split(',')
            namespace = [item for item in selected if item in probe.NAMESPACE_ITEMS]
            # D01 and D03 have no approved expected outcome yet, so no scientific run may start.
            if (all(probe.BATCHES['probe-batch-3'][item] or item in namespace for item in selected)
                    and not (namespace and kind == 'batch')):
                return selected
        raise Failure('unsupported probe batch selection')
    if value == 'all':
        return list(SINGLE_ACTION_ITEMS)
    selected = value.split(',')
    canonical = [item for item in SINGLE_ACTION_ITEMS if item in selected]
    if selected != canonical or not canonical:
        raise Failure('unsupported probe batch selection')
    return selected


def idle_items():
    value = os.environ.get('PARCHWELL_BATCH_ITEMS')
    if value == 'all':
        return list(IDLE_ITEMS)
    selected = (value or '').split(',')
    if selected != [item for item in IDLE_ITEMS if item in selected]:
        raise Failure("unsupported idle observation selection")
    return selected


def require(name):
    value = os.environ.get(name)
    if not value or "\r" in value or "\n" in value:
        raise Failure("missing or invalid " + name)
    return value


def load_pod_snapshot():
    """The pod snapshot redaction module of the lifecycle scripts, loaded by path, once per process."""
    module = sys.modules.get("parchwell_pod_snapshot")
    if module is None:
        source = Path(__file__).resolve().parents[1] / "lifecycle/pod_snapshot.py"
        spec = importlib.util.spec_from_file_location("parchwell_pod_snapshot", source)
        module = importlib.util.module_from_spec(spec)
        sys.modules["parchwell_pod_snapshot"] = module
        spec.loader.exec_module(module)
    return module


def strict_json(value):
    def pairs(items):
        result = {}
        for key, item in items:
            if key in result:
                raise Failure("duplicate JSON key")
            result[key] = item
        return result

    def constant(_value):
        raise Failure("non-finite JSON number")

    if isinstance(value, bytes):
        value = value.decode("utf-8", errors="strict")
    return json.loads(value, object_pairs_hook=pairs, parse_constant=constant)


def single_action_json(value):
    """Bound new transport nesting before the recursive JSON decoder allocates objects."""
    if isinstance(value, bytes):
        value = value.decode("utf-8", errors="strict")
    if not isinstance(value, str):
        raise Failure("single-action JSON text required")
    depth = 0
    quoted = escaped = False
    for character in value:
        if quoted:
            if escaped:
                escaped = False
            elif character == "\\":
                escaped = True
            elif character == '"':
                quoted = False
        elif character == '"':
            quoted = True
        elif character in "[{":
            depth += 1
            if depth > SINGLE_ACTION_INPUT_DEPTH:
                raise Failure("single-action JSON depth exceeded")
        elif character in "]}":
            depth -= 1
            if depth < 0:
                raise Failure("single-action JSON nesting invalid")
    try:
        return strict_json(value)
    except RecursionError as error:
        # A parser recursion failure is malformed transport, never a batch-wide abort.
        raise Failure("single-action JSON recursion exceeded") from error


def unwrap(value):
    return value["value"] if isinstance(value, dict) and "value" in value else value


def job_name(run, phase, mode, repeat=None, item=None, configuration=None, action_role=None):
    if mode == "single-action-seed":
        return f"{run}-f04-seed"
    if mode == IDLE_JUDGE_MODE:
        return f"{run}-idle-judge"
    if mode == IDLE_MODE:
        return f"{run}-{item.lower()}-{configuration.lower()}-idle"
    if mode in SINGLE_ACTION_MODES:
        suffix = "single-judge" if mode == "single-action-judge" else "single"
        return f"{run}-{item.lower()}-{configuration.lower()}-{suffix}"
    if mode in ("judge", *B10_PHASE_MODES, B10_FINAL_MODE):
        return f"{run}-{phase.lower()}-{mode}"
    if mode == "consumer-storage-check":  # `repeat` carries the attempt number (consumer_repeat.py)
        return f"{run}-{phase.lower()}-storage-check-a{repeat}"
    return f"{run}-{phase.lower()}-r{repeat}-{mode}"


def candidate_blob(run, phase):
    return f"{run}/{phase}/candidate.json"


def write_private(path, value):
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    os.fchmod(descriptor, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
        stream.write(value)


def write_json(path, value):
    write_private(path, json.dumps(value) + "\n")


def append_lines(path, lines):
    if any("\n" in line or "\r" in line for line in lines):
        raise Failure("invalid environment line")
    with open(path, "a", encoding="utf-8") as stream:
        stream.write("".join(line + "\n" for line in lines))


class Phase:
    def __init__(self):
        self.command_deadline = None
        self.repo = Path(os.environ.get("PARCHWELL_REPOSITORY", Path(__file__).resolve().parents[3])).resolve()

    @property
    def private(self):
        return Path(require("PARCHWELL_PRIVATE_DIRECTORY"))

    @property
    def artifacts(self):
        return Path(require("PARCHWELL_ARTIFACT_DIRECTORY"))

    @property
    def candidates(self):
        return Path(require("PARCHWELL_CANDIDATE_DIRECTORY"))

    def archive_module(self):
        source = Path(__file__).with_name("archive.py")
        spec = importlib.util.spec_from_file_location("parchwell_phase_archive", source)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def archive(self):
        started = time.monotonic()
        module = self.archive_module()
        return module.execute(self, os.environ, deadline=started + module.ArchiveDeadlineSeconds)

    def b10_abrupt(self, repeat=None, deadline=None, lifecycle_budget=None):
        source = Path(__file__).with_name("b10_abrupt.py")
        spec = importlib.util.spec_from_file_location("parchwell_b10_abrupt", source)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return (module.Trial(self, Failure) if repeat is None else
                module.Scientific(self, Failure, repeat, deadline, lifecycle_budget))

    def prepare_b10_abrupt_trial(self):
        return self.b10_abrupt().prepare()

    def run_b10_abrupt_trial(self):
        return self.b10_abrupt().run()

    def collect_b10_abrupt_trial(self):
        return self.b10_abrupt().collect()

    def reject_b10_abrupt_science(self, value=None):
        def marked(document):
            if isinstance(document, dict):
                return (document.get("dialect") == "b10_abrupt"
                    or document.get("purpose") == "diagnostic_trial"
                    or document.get("b10_abrupt_diagnostic") is True
                    or document.get("scientific_admissible") is False
                    or any(marked(item) for item in document.values()))
            return isinstance(document, list) and any(marked(item) for item in document)
        frozen = {}
        private = os.environ.get("PARCHWELL_PRIVATE_DIRECTORY")
        if private and (Path(private) / "phase.json").exists():
            frozen = self.read("phase.json")
        selected = (os.environ.get("PARCHWELL_B10_ABRUPT_DIAGNOSTIC", "false") != "false"
                    or os.environ.get("PARCHWELL_PURPOSE") == "diagnostic_trial"
                    or any(key.lower().startswith("b10abrupt__") for key in os.environ))
        if selected or marked(frozen) or marked(value):
            directory = os.environ.get("PARCHWELL_CANDIDATE_DIRECTORY")
            if directory:
                for name in ("candidate.json", "candidate.json.partial"):
                    (Path(directory) / name).unlink(missing_ok=True)
            artifacts = os.environ.get("PARCHWELL_ARTIFACT_DIRECTORY")
            if artifacts and (Path(artifacts) / "phase-status.json").is_file():
                state = self.state()
                state["candidate"] = None
                self.save_state(state)
            if os.environ.get("GITHUB_OUTPUT"):
                append_lines(os.environ["GITHUB_OUTPUT"], ["full_allowed=false"])
            raise Failure("b10_abrupt_diagnostic_not_scientific", 1)

    def probe_v2(self):
        return probe_v2_module().ProbeV2(self)

    def idle_observation(self):
        source = Path(__file__).with_name("idle_observation.py")
        spec = importlib.util.spec_from_file_location("parchwell_idle_observation", source)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.IdleObservation(self)

    def k03_producer_run(self):
        source = Path(__file__).with_name("k03_producer_run.py")
        spec = importlib.util.spec_from_file_location("parchwell_k03_producer_run", source)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def ledger_batch(self):
        source = Path(__file__).with_name("ledger_batch.py")
        spec = importlib.util.spec_from_file_location("parchwell_ledger_batch", source)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.LedgerBatch(self)

    def read(self, name):
        return strict_json((self.private / name).read_bytes())

    def state(self):
        return strict_json((self.artifacts / "phase-status.json").read_bytes())

    def save_state(self, state):
        write_json(self.artifacts / "phase-status.json", state)

    def run(self, args, seconds, output=None, maximum=4 * MIB):
        if self.command_deadline is not None:
            remaining = self.command_deadline - time.monotonic()
            if remaining <= TERMINATION_RESERVE:
                return 124
            seconds = min(seconds, math.floor(remaining - TERMINATION_RESERVE))
            if seconds <= 0:
                return 124
        command = [sys.executable, str(self.repo / "infra/scripts/lifecycle/command.py"), str(seconds)]
        if output is not None:
            command += ["--stdout-file", str(output), "--max-bytes", str(maximum)]
        return subprocess.call(command + ["--", *map(str, args)], cwd=self.repo)

    def sleep(self, seconds):
        if self.command_deadline is not None:
            seconds = min(seconds, max(0, self.command_deadline - time.monotonic() - TERMINATION_RESERVE))
        if seconds > 0:
            time.sleep(seconds)

    def validate_resource(self):
        if not re.fullmatch(RESOURCE, require("PARCHWELL_CLUSTER_RESOURCE_ID")):
            raise Failure("invalid AKS resource ID")

    def validate_scenario(self):
        self.reject_b10_abrupt_science()
        if scenario() not in SCENARIOS:
            raise Failure("unsupported scenario")
        if capture_authentication_metadata():
            raise Failure('unsupported probe batch selection')
        if test_handler_refresh_path():
            raise Failure('unsupported probe batch selection')
        if test_native_authentication():
            raise Failure('unsupported probe batch selection')
        return 0

    def validate_batch(self):
        if scenario() == LEDGER_MODE:
            return self.validate_ledger_batch()
        if scenario() == IDLE_MODE:
            return self.validate_idle_observation()
        if scenario() in V2_BATCHES:
            batch_items()
            return 0
        if scenario() != "probe-batch" or os.environ.get("PARCHWELL_RUN_KIND") not in ("smoke", "batch"):
            raise Failure("unsupported probe batch selection")
        batch_items()
        return 0

    def validate_idle_observation(self):
        if (scenario() != IDLE_MODE or os.environ.get("PARCHWELL_RUN_KIND") not in ("smoke", "batch")
                or capture_authentication_metadata() or test_handler_refresh_path() or test_native_authentication()):
            raise Failure("unsupported idle observation selection")
        idle_items()
        return 0

    def validate_ledger_batch(self):
        if (scenario() != LEDGER_MODE or os.environ.get("PARCHWELL_RUN_KIND") not in ("smoke", "batch")
                or os.environ.get("PARCHWELL_BATCH_ITEMS") != "all"
                or capture_authentication_metadata() or test_handler_refresh_path() or test_native_authentication()):
            raise Failure("unsupported ledger batch selection")
        return 0

    def allow_images(self):
        names = ("LOADGEN_DIGEST", "VERIFIER_DIGEST")
        if scenario() in CONSUMER_SCENARIOS:
            names += ("ENRICHMENT_DIGEST",)
        allowed = all(re.fullmatch(DIGEST, os.environ.get(name, "")) is not None for name in names)
        decision = "workload=" + str(allowed).lower()
        append_lines(require("GITHUB_OUTPUT"), [decision])
        print(decision)
        return 0

    def prepare(self, phase):
        self.reject_b10_abrupt_science()
        selected = scenario()
        if selected not in SCENARIOS or phase not in SCENARIOS[selected]:
            raise Failure("unsupported phase")
        return self.prepare_shared(selected, phase, SCENARIOS[selected][phase], selected.lower())

    def prepare_batch(self):
        self.validate_batch()
        selected = scenario()
        if selected == LEDGER_MODE:
            if len(f"ledger-{require('GITHUB_RUN_ID')}-{require('GITHUB_RUN_ATTEMPT')}-b06") > 29:
                raise Failure("invalid run or source commit")
            return self.prepare_shared(selected, LEDGER_MODE, None, "ledger", run_kind=os.environ["PARCHWELL_RUN_KIND"], items=list(LEDGER_ITEMS))
        if selected == IDLE_MODE:
            return self.prepare_shared(selected, IDLE_MODE, None, "idle", run_kind=os.environ["PARCHWELL_RUN_KIND"], items=idle_items())
        capture = capture_authentication_metadata() if selected == 'probe-batch-2' else False
        refresh_test = test_handler_refresh_path() if selected == 'probe-batch-2' else False
        native_test = test_native_authentication() if selected == 'probe-batch-2' else False
        metadata = {'run_kind': os.environ['PARCHWELL_RUN_KIND'], 'items': batch_items()}
        if selected in V2_BATCHES:
            metadata.update(probe_v2_selection=os.environ.get('PARCHWELL_BATCH_ITEMS', 'all'),
                            capture_authentication_metadata=capture,
                            test_handler_refresh_path=refresh_test,
                            test_native_authentication=native_test)
        return self.prepare_shared(selected, "single-action", None, "probe", **metadata)

    def prepare_shared(self, selected, phase, configuration, prefix, **metadata):
        capture = capture_authentication_metadata()
        refresh_test = test_handler_refresh_path()
        native_test = test_native_authentication()
        if selected == 'probe-batch-2':
            expected_items = batch_items()
            selector = os.environ.get('PARCHWELL_BATCH_ITEMS', 'all')
            expected_selection = 'authentication-controls' if capture else 'all'
            run_kind = metadata.get('run_kind')
            selection_valid = (run_kind == 'smoke' and selector == expected_selection
                               or run_kind == 'batch' and selector in ('all', ','.join(expected_items)))
            if (run_kind not in ('smoke', 'batch') or metadata.get('items') != expected_items
                    or metadata.get('probe_v2_selection') != selector or not selection_valid
                    or metadata.get('capture_authentication_metadata') is not capture
                    or metadata.get('test_handler_refresh_path', False) is not refresh_test
                    or metadata.get('test_native_authentication', False) is not native_test
                    or run_kind == 'batch' and capture):
                raise Failure('unsupported probe batch selection')
        elif selected == 'probe-batch-3':
            if (capture or refresh_test or native_test or metadata.get('items') != batch_items()
                    or metadata.get('probe_v2_selection') != os.environ.get('PARCHWELL_BATCH_ITEMS')
                    or metadata.get('capture_authentication_metadata') is not False
                    or metadata.get('test_handler_refresh_path') is not False
                    or metadata.get('test_native_authentication') is not False):
                raise Failure('unsupported probe batch selection')
        elif capture or refresh_test or native_test:
            raise Failure('unsupported probe batch selection')
        temporary, environment = require("RUNNER_TEMP"), require("GITHUB_ENV")
        run = f"{prefix}-{require('GITHUB_RUN_ID')}-{require('GITHUB_RUN_ATTEMPT')}"
        sha = require("GITHUB_SHA")
        if (not re.fullmatch(r"[0-9a-f]{40}", sha) or len(run) > 29 or not re.fullmatch(LABEL, run)
                or selected == "B10" and prefix == "b10" and not re.fullmatch(B10_SCIENTIFIC_RUN, run)):
            raise Failure("invalid run or source commit")
        self.validate_resource()
        secrets = {}
        for variable, name in (("S_CLUSTER_BACKEND", "cluster_backend.hcl"),
                               ("S_CLUSTER_TFVARS", "cluster_tfvars.tfvars.json"),
                               ("S_EPHEMERAL_BACKEND", "ephemeral_backend.hcl"),
                               ("S_EPHEMERAL_TFVARS", "ephemeral_tfvars.tfvars.json"),
                               ("S_PERSISTENT_OUTPUTS", "persistent-output.json")):
            value = os.environ.get(variable, "")
            if not value or len(value.encode("utf-8")) > 4 * MIB:
                raise Failure("missing or oversized " + variable)
            if name.endswith(".json") and not isinstance(strict_json(value), dict):
                raise Failure("expected JSON object: " + variable)
            secrets[name] = value
        ephemeral_variables = strict_json(secrets["ephemeral_tfvars.tfvars.json"])
        if selected == "probe-batch-2":
            ephemeral_variables["probe_namespace_data_roles"] = any(item in metadata["items"] for item in ("E01", "F06"))
        elif ephemeral_variables.get("probe_namespace_data_roles", False) is not False:
            raise Failure("namespace probe roles require probe-batch-2")
        # Only this script grants Data Owner, and only for a D01 smoke (ADR-003).
        if ephemeral_variables.get("probe_namespace_owner_enabled", False) is not False:
            raise Failure("the namespace owner role is set by the phase script only")
        if selected == "probe-batch-3" and metadata.get("run_kind") == "smoke" and "D01" in metadata["items"]:
            ephemeral_variables["probe_namespace_owner_enabled"] = True
        secrets["ephemeral_tfvars.tfvars.json"] = json.dumps(ephemeral_variables)
        persistent = strict_json(secrets["persistent-output.json"])
        acr = unwrap(persistent["acr"])
        if not re.fullmatch(r"[a-z0-9]+", acr["name"]) or not re.fullmatch(r"[a-z0-9.-]+", acr["login_server"]):
            raise Failure("invalid registry")
        archive_module = self.archive_module()
        try:
            archive_config = archive_module.validate_archive_config(unwrap(persistent["evidence_archive"]))
        except (KeyError, TypeError, archive_module.InvalidArchiveConfig):
            raise Failure("invalid archive configuration") from None
        connection = unwrap(persistent["application_insights_connection_string"])
        if not isinstance(connection, str) or not connection or "\r" in connection or "\n" in connection:
            raise Failure("invalid telemetry connection string")
        directories = [Path(tempfile.mkdtemp(prefix="parchwell-" + kind + "-", dir=temporary)).resolve()
                       for kind in ("private", "candidate", "artifacts")]
        for directory in directories:
            directory.chmod(0o700)
        if any(a == b or a in b.parents or b in a.parents
               for i, a in enumerate(directories) for b in directories[i + 1:]):
            raise Failure("phase directories overlap")
        private, candidate, artifacts = directories
        for name, value in secrets.items():
            write_private(private / name, value + "\n")
        write_json(private / "phase.json", {"scenario": selected, "phase": phase, "configuration": configuration,
                                           "run_id": run, "source_commit": sha, "evidence_archive": archive_config, **metadata})
        status = {"phase": phase, "run_id": run, "modes": [], "candidate": None, "safety_stop": False}
        if selected in ("probe-batch", *V2_BATCHES):
            status["not_selected"] = []
        if selected == "probe-batch-2" and metadata.get("run_kind") == "smoke":
            scope_directory = private / "probe-v2"
            scope_directory.mkdir(mode=0o700)
            confirmation = os.environ.get("S_PROBE_V2_EFFECTIVE_SCOPE", "")
            if confirmation and len(confirmation.encode("utf-8")) <= 32768:
                write_private(scope_directory / "effective-scope.json", confirmation)
        write_json(artifacts / "phase-status.json", status)
        settings = {"PARCHWELL_PRIVATE_DIRECTORY": private, "PARCHWELL_CANDIDATE_DIRECTORY": candidate,
                    "PARCHWELL_ARTIFACT_DIRECTORY": artifacts,
                    "PARCHWELL_ARCHIVE_DIRECTORY": private / "archive",
                    "PARCHWELL_ARCHIVE_MANIFEST_DIRECTORY": artifacts / "archive",
                    "PARCHWELL_ARCHIVE_MANIFEST_PATH": artifacts / "archive" / "archive-manifest.json",
                    "PARCHWELL_CLUSTER_BACKEND_CONFIG": private / "cluster_backend.hcl",
                    "PARCHWELL_CLUSTER_TFVARS_PATH": private / "cluster_tfvars.tfvars.json",
                    "PARCHWELL_EPHEMERAL_BACKEND_CONFIG": private / "ephemeral_backend.hcl",
                    "PARCHWELL_EPHEMERAL_TFVARS_PATH": private / "ephemeral_tfvars.tfvars.json",
                    "PARCHWELL_RUN_ID": run, "KUBECONFIG": private / "kubeconfig"}
        append_lines(environment, [f"{name}={value}" for name, value in settings.items()])
        return 0

    def prepare_stop(self):
        refresh_test = test_handler_refresh_path()
        native_test = test_native_authentication()
        if scenario() in (*V2_BATCHES, IDLE_MODE, LEDGER_MODE) or refresh_test or native_test:
            self.validate_batch()
        temporary, environment, output = require("RUNNER_TEMP"), require("GITHUB_ENV"), require("GITHUB_OUTPUT")
        self.validate_resource()
        private = Path(tempfile.mkdtemp(prefix="parchwell-stop-", dir=temporary)).resolve()
        private.chmod(0o700)
        append_lines(environment, [f"PARCHWELL_PRIVATE_DIRECTORY={private}"])
        append_lines(output, [f"private_directory={private}"])
        return 0

    def allow_final(self):
        data = _REGISTRY.load_registry(self.repo)
        selected = os.environ.get("PARCHWELL_SCENARIO", "A01")
        entry = data["scenarios"].get(selected)
        if not entry or entry["dispatch_mode"] != "standard":
            raise Failure("unsupported scenario")
        mode = entry["workflow"]["final_workload_mode"]
        if mode == "allow-c3":
            return self.allow_c3()
        if mode == "allow-images":
            if os.environ.get("PARCHWELL_REPOSITORY"):
                names = ("LOADGEN_DIGEST", "VERIFIER_DIGEST") + (("ENRICHMENT_DIGEST",) if entry["consumer"] else ())
                allowed = all(re.fullmatch(DIGEST, os.environ.get(name, "")) is not None for name in names)
                decision = "workload=" + str(allowed).lower()
                append_lines(require("GITHUB_OUTPUT"), [decision])
                print(decision)
                return 0
            return self.allow_images()
        if mode == "stop-only":
            append_lines(require("GITHUB_OUTPUT"), ["workload=false"])
            print("workload=false")
            return 0
        raise Failure("unsupported scenario")

    def allow_c3(self):
        allowed = all(os.environ.get(name, "") == value for name, value in
                      (("PROBE_RESULT", "success"), ("FULL_ALLOWED", "true"), ("FULL_C0_RESULT", "success")))
        decision = "workload=" + str(allowed).lower()
        append_lines(require("GITHUB_OUTPUT"), [decision])
        print(decision)
        return 0

    def image_command(self, worker, reference, acr):
        return ["az", "acr", "repository", "show", "--name", acr["name"], "--image",
                f"parchwell/{worker}{reference}", "--query", "digest", "--output", "tsv"]

    def images(self, digests=None):
        phase = self.read("phase.json")
        acr = unwrap(self.read("persistent-output.json")["acr"])
        if digests is None:
            if self.run(["az", "acr", "login", "--name", acr["name"]], 60):
                raise Failure("registry login failed", 1)
        images = {}
        workers = [("loadgen", "LoadGen"), ("verifier", "Verifier")]
        if phase["scenario"] == "probe-batch" or phase["scenario"] in CONSUMER_SCENARIOS:
            workers.append(("enrichment", "Enrichment"))
        if digests is not None and len(digests) != len(workers):
            raise Failure("image digest count mismatch")
        for index, (worker, project) in enumerate(workers):
            if digests is None:
                args = ["dotnet", "publish", f"src/Parchwell.{project}/Parchwell.{project}.csproj",
                        "--configuration", "Release", "-p:RestoreLockedMode=true",
                        "-p:NuGetLockFilePath=packages.linux-x64.lock.json", "-r", "linux-x64",
                        "--self-contained", "false", "/t:PublishContainer",
                        f"-p:ContainerRegistry={acr['login_server']}", f"-p:ContainerImageTag={phase['source_commit']}"]
                if self.run(args, 600):
                    raise Failure("image publish failed: " + worker, 1)
            reference = ":" + phase["source_commit"] if digests is None else "@" + digests[index]
            path = self.private / f"{worker}-digest.txt"
            attempt_limit = 2 if phase["scenario"] in V2_BATCHES else 1
            for attempt in range(1, attempt_limit + 1):
                status = self.run(self.image_command(worker, reference, acr), 60, output=path, maximum=4096)
                detail = f"{worker} (attempt={attempt}/{attempt_limit}, exit={status})"
                if status == 0:
                    break
                if status not in (1, 124) or attempt == attempt_limit:
                    raise Failure("image readback failed: " + detail, 1)
                print("image readback retry: " + detail, file=sys.stderr)
            digest = path.read_text().strip()
            if not re.fullmatch(DIGEST, digest) or (digests is not None and digest != digests[index]):
                raise Failure("image digest mismatch: " + worker, 1)
            images[worker] = {"digest": digest, "reference": f"{acr['login_server']}/parchwell/{worker}@{digest}"}
        phase["images"] = images
        write_json(self.private / "phase.json", phase)
        if digests is None:
            append_lines(require("GITHUB_OUTPUT"), [f"{worker}_digest={images[worker]['digest']}" for worker in images])
        return 0

    def publish_images(self):
        return self.images()

    def use_images(self, loadgen, verifier):
        digests = (loadgen, verifier)
        if scenario() in CONSUMER_SCENARIOS:
            digests += (os.environ.get("ENRICHMENT_DIGEST", ""),)
        if any(not re.fullmatch(DIGEST, value) for value in digests):
            raise Failure("invalid image digest")
        return self.images(digests)

    def blob_host(self):
        blob = unwrap(self.read("ephemeral-output.json")["blob"])
        host = urlsplit(blob["account_url"]).hostname
        if host is None or not re.fullmatch(r"[a-z0-9]{3,24}\.blob\.core\.windows\.net", host):
            raise Failure("invalid blob host")
        return host

    def mode_job(self, phase, mode, repeat, item=None, configuration=None, action_role=None):
        if (mode in MODES or mode == "judge") and item is not None:
            return job_name(self.ledger_batch().worker_run(item), configuration, mode, repeat)
        return job_name(phase["run_id"], phase["phase"], mode, repeat, item, configuration, action_role)

    def check_dns(self):
        ephemeral = self.read("ephemeral-output.json")
        eventhubs = unwrap(ephemeral["eventhubs"])["namespace_name"] + ".servicebus.windows.net"
        ips = unwrap(ephemeral["private_endpoint_ips"])
        for number, (host, address) in enumerate(((eventhubs, ips["eventhubs"]), (self.blob_host(), ips["blob"]))):
            path = self.private / f"dns-{number}.json"
            code = self.run([sys.executable, "infra/scripts/phase/phase.py", "resolve", host], 15,
                            output=path, maximum=65536)
            if code or set(strict_json(path.read_bytes())) != {address}:
                raise Failure("private DNS check failed: " + host, 1)
        print("storage_readiness_wait seconds=120 policy=decision-6765011642", flush=True)
        self.sleep(STORAGE_READINESS_WAIT_SECONDS)
        return 0

    def consumer_subject_stop(self, phase, repeat):
        """The C18, C06, C02, C07 or C09 verify Job's two runtime values, from the subject's pod-stop.json (docs/operations/chart-contract.md).

        For C06 the subject Job directory holds the first instance's files: its successor has the same Job name but its evidence goes to "<job>.successor".
        """
        path = self.artifacts / self.mode_job(phase, "consumer-subject", repeat) / "pod-stop.json"
        try:
            document = strict_json(path.read_bytes())
            end, uid = document["terminated"]["finished_at"], document["pod_uid"]
        except (OSError, KeyError, TypeError, ValueError, Failure) as error:
            raise Failure(f"{phase['scenario']} subject stop evidence unreadable: " + path.name) from error
        if not isinstance(end, str) or not end or not isinstance(uid, str) or not uid:
            raise Failure(f"{phase['scenario']} subject stop evidence incomplete: " + path.name)
        return {"consumer_subject_process_end_utc": end, "consumer_subject_pod_uid": uid}

    def consumer_overlap_start(self, phase, repeat):
        """The C07 or C14 verify Job's two overlap values, from the subject's overlap-start.json (plan c07-run 3C.2 O5; plan c14-run 3C.2 V2).

        `consumer_overlap_confirmed` is "true" or "false" from `confirmed`; `consumer_overlap_started_utc` is `apply_started_at`, or
        `scheduled_at` when nothing was applied. A file that cannot be read fails the render, as the stop pair's does.
        """
        path = self.artifacts / self.mode_job(phase, "consumer-subject", repeat) / "overlap-start.json"
        try:
            document = strict_json(path.read_bytes())
            confirmed, applied, scheduled = document["confirmed"], document["apply_started_at"], document["scheduled_at"]
        except (OSError, KeyError, TypeError, ValueError, Failure) as error:
            raise Failure(phase["scenario"] + " overlap evidence unreadable: " + path.name) from error
        started = applied if applied is not None else scheduled
        if type(confirmed) is not bool or not isinstance(started, str) or not started:
            raise Failure(phase["scenario"] + " overlap evidence incomplete: " + path.name)
        return {"consumer_overlap_confirmed": "true" if confirmed else "false", "consumer_overlap_started_utc": started}

    def consumer_dns_evidence(self, repeat):
        """The K04 verify Job's DNS evidence, from the repeat's k04-dns/r<k>.json (plan k04-run 3B.5), as compact JSON text."""
        path = self.artifacts / "k04-dns" / f"r{repeat}.json"
        try:
            document = strict_json(path.read_bytes())
            members = document["members"]
            if (document["dialect"] != "k04_dns_evidence" or document["schema_version"] != 1 or document["repeat"] != repeat
                    or document["outcome"] != "counted"):
                raise Failure("K04 DNS evidence not counted: " + path.name)
            for role in ("subject", "witness"):
                if set(members[role]) != {"pod_uid", "unparsed", "distinct_search_names", "rows"}:
                    raise Failure("K04 DNS evidence malformed: " + path.name)
        except (OSError, ValueError, KeyError, TypeError, UnicodeError) as error:
            raise Failure("K04 DNS evidence unreadable: " + path.name) from error
        return {"consumer_dns_evidence": json.dumps({"schema_version": 1, "subject": members["subject"], "witness": members["witness"]},
                                                    sort_keys=True, separators=(",", ":"), allow_nan=False)}

    def disable_dns_logging(self):
        """Turn CoreDNS query logging off (plan k04-run 3B.2). It reads no phase file, so both workflow jobs can run it."""
        source = Path(__file__).with_name("coredns_logging.py")
        spec = importlib.util.spec_from_file_location("parchwell_coredns_logging_cleanup", source)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.CoreDNS(self, json.loads, time.monotonic, self.sleep).disable()

    def consumer_oom_endings(self, phase, repeat):
        """The K03 verify Job's two OOM values, from the members' pods.json (plan k03-run 3C.4).

        Each is "true" when that member's Job pod list holds a container named `enrichment-consumer` whose terminated state has the
        reason `OOMKilled`, and "false" otherwise, including a missing, unreadable or malformed file. It never raises.
        """
        def killed(role):
            path = self.artifacts / self.mode_job(phase, role, repeat) / "pods.json"
            try:
                items = strict_json(path.read_bytes())["items"]
            except (OSError, KeyError, TypeError, ValueError, RecursionError, Failure):
                return "false"
            if not isinstance(items, list):
                return "false"
            for item in items:
                try:
                    statuses = item["status"]["containerStatuses"]
                    if any(status["name"] == "enrichment-consumer" and status["state"]["terminated"]["reason"] == "OOMKilled"
                           for status in statuses):
                        return "true"
                except (KeyError, TypeError):
                    continue
            return "false"
        return {"consumer_subject_oom_killed": killed("consumer-subject"), "consumer_witness_oom_killed": killed("consumer-witness")}

    def values(self, mode, repeat, item=None, configuration=None, action_role=None, subject_cpu_limit_millicores=None,
               subject_memory_limit_mib=None, producer_subject=None):
        if subject_cpu_limit_millicores is not None and (mode != "consumer-subject" or self.read("phase.json")["scenario"] != "K02"):
            raise Failure("subject_cpu_limit_unsupported")
        if subject_memory_limit_mib is not None and (mode != "consumer-subject" or self.read("phase.json")["scenario"] != "K03"):
            raise Failure("subject_memory_limit_unsupported")
        if producer_subject is not None or mode == "producer-subject":
            keys = {"K03-producer": {"memory_limit_mib", "stall_mode"},
                    "K03-heap-limit": {"memory_limit_mib", "stall_mode", "queue_limit_kbytes", "heap_limit_percent"}
                    }.get(self.read("phase.json")["scenario"])
            wanted = mode == "producer-subject" and keys is not None
            exact = isinstance(producer_subject, dict) and set(producer_subject) == keys
            if (wanted or producer_subject is not None) and not (wanted and exact):
                raise Failure("producer_subject_unsupported")
        if mode == IDLE_JUDGE_MODE:
            return self.idle_observation().judge_values()
        if mode == IDLE_MODE:
            return self.idle_observation().values(item, configuration)
        phase = self.read("phase.json")
        ephemeral = self.read("ephemeral-output.json")
        persistent = self.read("persistent-output.json")
        accounts = unwrap(self.read("cluster-output.json")["workload_identity"])["service_accounts"]
        single = mode in SINGLE_ACTION_MODES
        consumer = phase["scenario"] in CONSUMER_SCENARIOS
        ledger = (mode in MODES or mode == "judge") and item is not None
        run_id = self.ledger_batch().worker_run(item) if ledger else phase["run_id"]
        runtime = {"run_id": run_id, "phase": configuration if single or ledger else phase["phase"], "mode": mode,
                   "source_commit": phase["source_commit"],
                   "loadgen_image": phase["images"]["loadgen"]["reference"],
                   "verifier_image": phase["images"]["verifier"]["reference"],
                   "service_accounts": {role: {key: accounts[role][key] for key in ("name", "client_id", "subject")}
                                        for role in (("loadgen", "verifier", "probe", "enrichment-consumer") if single
                                                     else ("loadgen", "verifier", "enrichment-consumer") if consumer else ("loadgen", "verifier"))},
                   "eventhubs": unwrap(ephemeral["eventhubs"]), "blob": unwrap(ephemeral["blob"]),
                   "eventhubs_ip": unwrap(ephemeral["private_endpoint_ips"])["eventhubs"],
                   "blob_ip": unwrap(ephemeral["private_endpoint_ips"])["blob"],
                   "application_insights_connection_string": unwrap(persistent["application_insights_connection_string"])}
        if consumer:
            runtime["enrichment_image"] = phase["images"]["enrichment"]["reference"]
        if single:
            runtime.update(action_role=action_role, image_smoke=phase["run_kind"] == "smoke",
                           enrichment_image=phase["images"]["enrichment"]["reference"])
            if mode == "single-action-judge" and item == "F04" and not runtime["image_smoke"]:
                runtime["seed_receipt_configmap"] = phase["run_id"] + "-f04-seed-receipt"
        elif mode not in ("judge", *B10_PHASE_MODES, B10_FINAL_MODE):
            runtime.update(repeat=repeat, loadgen_job_name=job_name(run_id, runtime["phase"], "loadgen", repeat))
        if mode == "b10-sweep-line":
            runtime.update(phase["b10_lifecycle_inputs"])
        if subject_cpu_limit_millicores is not None:
            runtime["consumer_cpu_limit_millicores"] = subject_cpu_limit_millicores
        if subject_memory_limit_mib is not None:
            runtime["consumer_memory_limit_mib"] = subject_memory_limit_mib
        if producer_subject is not None:
            # A null heap limit is the runtime's default: the chart then sets no variable.
            runtime["producer_subject"] = {key: value for key, value in producer_subject.items()
                                           if not (key == "heap_limit_percent" and value is None)}
        if consumer and phase["scenario"] in ("C18", "C06", "C02", "C07", "C09") and mode == "verify":
            runtime.update(self.consumer_subject_stop(phase, repeat))
        if consumer and (phase["scenario"] == "C07" or phase["scenario"] == "C14" and phase["phase"] == "C1") and mode == "verify":
            runtime.update(self.consumer_overlap_start(phase, repeat))
        if consumer and phase["scenario"] == "K03" and mode == "verify":
            runtime.update(self.consumer_oom_endings(phase, repeat))
        if consumer and phase["scenario"] == "K04" and mode == "verify":
            runtime.update(self.consumer_dns_evidence(repeat))
        if phase["scenario"] in ("K03-producer", "K03-heap-limit") and mode == "judge":
            runtime["producer_subject_repeats"] = self.k03_producer_run().repeat_evidence(self.state()["modes"])
        return {"scenario_id": item if single or ledger else phase["scenario"],
                "configuration_id": configuration if single or ledger else phase["configuration"], "runtime": runtime}

    def render(self, mode, repeat, item=None, configuration=None, action_role=None, subject_cpu_limit_millicores=None,
               subject_memory_limit_mib=None, producer_subject=None):
        phase = self.read("phase.json")
        job = self.mode_job(phase, mode, repeat, item, configuration, action_role)
        values = self.private / f"values-{job}.json"
        rendered = self.private / f"rendered-{job}.yaml"
        try:
            value_set = self.values(mode, repeat, item, configuration, action_role, subject_cpu_limit_millicores,
                                     subject_memory_limit_mib, producer_subject)
        except Failure as error:
            if mode != "verify" or not (phase["scenario"] in ("C18", "C06", "C02", "C07", "C09", "K04") or phase["scenario"] == "C14" and phase["phase"] == "C1"):
                raise
            print(f"::warning::{job} values: {error}", flush=True)
            self.render_code = 1
            return None
        if mode in ("loadgen-restart", "loadgen-successor"):
            if phase.get("b10_abrupt_diagnostic") is True:
                value_set = self.b10_abrupt().values(mode, value_set)
            elif self.b10_scientific(phase):
                value_set = self.b10_abrupt(repeat).values(mode, value_set)
        write_json(values, value_set)
        self.render_code = self.run(["helm", "template", "parchwell", "charts/parchwell", "--values", str(values)],
                                    120, output=rendered, maximum=4 * MIB)
        if self.render_code:
            return None
        text = rendered.read_text()
        deadlines = re.findall(r"^  activeDeadlineSeconds: ([1-9][0-9]*)$", text, re.MULTILINE)
        if text.splitlines().count("kind: Job") != 1 or text.splitlines().count(f'  name: "{job}"') != 1 or len(deadlines) != 1:
            return None
        return int(deadlines[0])

    def run_mode(self, mode, repeat, item=None, configuration=None, action_role=None, skip_reason=None, absolute_deadline=None):
        previous_deadline = self.command_deadline
        self.command_deadline = absolute_deadline
        phase = self.read("phase.json")
        job = self.mode_job(phase, mode, repeat, item, configuration, action_role)
        state = self.state()
        record = {"job": job, "repeat": repeat, "mode": mode,
                  **{step: None for step in ("render", "apply", "wait", "collect", "delete", "confirm")},
                  "deadline": None, "outcome": "not_attempted"}
        if mode in SINGLE_ACTION_MODES:
            record.update(item=item, configuration=configuration, role=action_role, image_smoke=phase["run_kind"] == "smoke")
        elif mode in (IDLE_MODE, IDLE_JUDGE_MODE):
            record.update(item=item, configuration=configuration, role=action_role)
        elif (mode in MODES or mode == "judge") and item is not None:
            record.update(item=item, configuration=configuration)
        state["modes"].append(record)

        def save():
            self.save_state(state)

        def command(step, args, seconds, **options):
            code = self.run(args, seconds, **options)
            record[step] = code
            save()
            if code:
                print(f"::warning::{job} {step} exit {code}", flush=True)
            return code

        print("::group::" + job, flush=True)
        save()
        try:
            if state.get("safety_stop", False):
                if phase["scenario"] == "B10" or phase["scenario"] in CONSUMER_SCENARIOS or mode in SINGLE_ACTION_MODES or mode in (IDLE_MODE, IDLE_JUDGE_MODE):
                    record["reason"] = "safety_stop"
                    save()
                return record
            if absolute_deadline is not None and absolute_deadline - time.monotonic() <= TERMINATION_RESERVE:
                record["reason"] = "orchestration_deadline"
                save()
                return record
            if skip_reason:
                record["reason"] = skip_reason
                save()
                return record
            deadline = self.render(mode, repeat, item, configuration, action_role)
            record["render"] = self.render_code
            record["deadline"] = deadline
            if self.render_code:
                print(f"::warning::{job} render exit {self.render_code}", flush=True)
            if deadline is None:
                record["outcome"] = "render_failed"
                save()
                return record
            save()
            rendered = self.private / f"rendered-{job}.yaml"
            if command("apply", ["kubectl", "apply", "-f", str(rendered), "--request-timeout=30s"], 60):
                record["outcome"] = "apply_failed"
            else:
                code = command("wait", ["bash", "infra/scripts/lifecycle/lifecycle.sh", "wait-job", job, str(deadline)], deadline + 90)
                record["outcome"] = "complete" if code == 0 else "failed" if code == 1 else "unknown"
                save()
                code = command("collect", ["bash", "infra/scripts/lifecycle/lifecycle.sh", "collect-job", job], 210)
                if code == 1:
                    record["collect_gap"] = True
                elif code and record["outcome"] != "unknown":
                    record["outcome"] = "collect_error"
            save()
            if record["outcome"] in ("unknown", "apply_failed"):
                deleted = command("delete", ["kubectl", "delete", "job", job, "-n", "parchwell", "--ignore-not-found",
                    "--cascade=foreground", "--wait=true", "--timeout=90s", "--request-timeout=30s"], 120)
                confirmation = self.private / f"confirm-{job}.json"
                confirmed = command("confirm", ["kubectl", "get", "pods", "-n", "parchwell", "-l", f"job-name={job}",
                    "-o", "json", "--request-timeout=30s"], 30, output=confirmation, maximum=4 * MIB)
                empty = False
                if not confirmed:
                    try:
                        decode = single_action_json if mode in SINGLE_ACTION_MODES or mode in (IDLE_MODE, IDLE_JUDGE_MODE) else strict_json
                        confirmation_data = decode(confirmation.read_bytes())
                        empty = isinstance(confirmation_data, dict) and confirmation_data.get("items") == []
                    except (Failure, OSError, ValueError, AttributeError):
                        pass
                if deleted or confirmed or not empty:
                    state["safety_stop"] = True
                    print(f"safety_stop: pods of {job} may still run", flush=True)
            save()
            if absolute_deadline is not None and absolute_deadline - time.monotonic() <= TERMINATION_RESERVE:
                record["reason"] = "orchestration_deadline"
                if record["apply"] == 0 and record["outcome"] != "complete":
                    state["safety_stop"] = True
                save()
            return record
        finally:
            if absolute_deadline is not None and absolute_deadline - time.monotonic() <= TERMINATION_RESERVE and not skip_reason and record.get("reason") != "safety_stop":
                record["reason"] = "orchestration_deadline"
                if record["apply"] is None:
                    record["outcome"] = "not_attempted"
                save()
            self.command_deadline = previous_deadline
            print("::endgroup::", flush=True)

    def consumer_repeats(self):
        source = Path(__file__).with_name("consumer_repeat.py")
        spec = importlib.util.spec_from_file_location("parchwell_consumer_repeat", source)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.ConsumerRepeats(self, strict_json)

    def run_repeats(self):
        self.reject_b10_abrupt_science()
        if self.read("phase.json")["scenario"] == "B10":
            return self.run_b10_repeats()
        if self.read("phase.json")["scenario"] in CONSUMER_SCENARIOS:
            return self.consumer_repeats().run()
        if self.read("phase.json")["scenario"] in ("K03-producer", "K03-heap-limit"):
            return self.k03_producer_run().Run(self, Failure).run()
        records = [self.run_mode(mode, repeat) for repeat in SLOTS for mode in MODES]
        return int(any(record["outcome"] in BAD_OUTCOMES for record in records))

    def judge(self):
        self.reject_b10_abrupt_science()
        if self.b10_scientific(self.read("phase.json")):
            deadline = self.b10_deadline()
            reason = self.b10_prepare_final_sweep(deadline)
            records = [self.run_mode("b10-sweep-line", None, skip_reason=reason, absolute_deadline=deadline),
                       self.run_mode(B10_FINAL_MODE, None, absolute_deadline=deadline),
                       self.run_mode("judge", None, absolute_deadline=deadline)]
            return int(any(record["outcome"] in BAD_OUTCOMES for record in records))
        if self.read("phase.json")["scenario"] == "B10":
            return int(self.run_mode("judge", None, absolute_deadline=self.b10_deadline())["outcome"] in BAD_OUTCOMES)
        return int(self.run_mode("judge", None)["outcome"] in BAD_OUTCOMES)

    @staticmethod
    def b10_utc(value):
        """Normalize UTC transport timestamps without dropping their seventh decimal."""
        match = re.fullmatch(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.(\d{1,7}))?(?:Z|\+00:00)", value or "")
        if match is None:
            raise ValueError("UTC lifecycle timestamp required")
        instant = datetime.strptime(match[1], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
        fraction = (match[2] or "").ljust(7, "0")
        return match[1] + "." + fraction + "+00:00", int(instant.timestamp()) * 10_000_000 + int(fraction)

    def b10_deadline(self, start=False):
        phase = self.read("phase.json")
        clock = phase.get("b10_clock")
        now = time.monotonic()
        if clock is None and start:
            clock = {"started": now, "deadline": now + B10_ORCHESTRATION_SECONDS,
                     "boot_id": self.boot_identity(), "run_id": phase["run_id"],
                     "source_commit": phase["source_commit"], "source": "CLOCK_MONOTONIC"}
            phase["b10_clock"] = clock
            write_json(self.private / "phase.json", phase)
        if (not isinstance(clock, dict) or type(clock.get("started")) not in (int, float)
                or type(clock.get("deadline")) not in (int, float)
                or not 0 <= clock["started"] <= now < float("inf")
                or clock["deadline"] != clock["started"] + B10_ORCHESTRATION_SECONDS
                or clock.get("boot_id") is None or clock["boot_id"] != self.boot_identity()
                or clock.get("run_id") != phase["run_id"] or clock.get("source_commit") != phase["source_commit"]
                or clock.get("source") != "CLOCK_MONOTONIC"):
            return 0
        return clock["deadline"]

    def b10_pod_termination(self, record):
        """Observe the actual producer pod once; receipt time cannot replace finishedAt."""
        phase = self.read("phase.json")
        path = self.artifacts / record["job"] / "pods.json"
        if not 0 < path.stat().st_size <= 4 * MIB:
            raise ValueError("producer pod size")
        pods = single_action_json(path.read_bytes())["items"]
        if not isinstance(pods, list) or len(pods) != 1:
            raise ValueError("producer pod count")
        pod = pods[0]
        metadata, spec = pod["metadata"], pod["spec"]
        if (not isinstance(metadata["name"], str) or not re.fullmatch(LABEL, metadata["name"])
                or not isinstance(metadata["uid"], str) or not metadata["uid"]):
            raise ValueError("producer pod identity")
        owners = [owner for owner in metadata["ownerReferences"] if owner.get("controller") is True]
        if len(owners) != 1 or owners[0].get("kind") != "Job" or owners[0].get("name") != record["job"]:
            raise ValueError("producer pod Job binding")
        worker = [container for container in spec["containers"] if container["name"] == "loadgen"]
        accounts = unwrap(self.read("cluster-output.json")["workload_identity"])["service_accounts"]
        if (len(worker) != 1 or worker[0]["image"] != phase["images"]["loadgen"]["reference"]
                or spec["serviceAccountName"] != accounts["loadgen"]["name"]):
            raise ValueError("producer pod worker binding")
        for name, expected in (("PARCHWELL_SOURCE_COMMIT", phase["source_commit"]), ("PARCHWELL_JOB_NAME", record["job"])):
            entries = [entry for entry in worker[0]["env"] if entry["name"] == name]
            if len(entries) != 1 or entries[0].get("value") != expected:
                raise ValueError("producer pod source binding")
        statuses = [entry for entry in pod["status"]["containerStatuses"] if entry["name"] == "loadgen"]
        if len(statuses) != 1:
            raise ValueError("producer termination count")
        terminated = statuses[0]["state"]["terminated"]
        if type(terminated["exitCode"]) is not int:
            raise ValueError("producer exit status")
        completed, ticks = self.b10_utc(terminated["finishedAt"])
        return {"job": record["job"], "pod_name": metadata["name"], "completed_utc": completed,
                "ticks": ticks, "exit_code": terminated["exitCode"]}

    def b10_stop_unobserved(self, record, deadline):
        # A missing observation blocks the restart and requires proof that no pod remains.
        if record["apply"] is None or record["confirm"] == 0 and not self.state()["safety_stop"]:
            return
        previous = self.command_deadline
        self.command_deadline = deadline
        try:
            deleted = self.run(["kubectl", "delete", "job", record["job"], "-n", "parchwell", "--ignore-not-found",
                                "--cascade=foreground", "--wait=true", "--timeout=90s", "--request-timeout=30s"], 120)
            path = self.private / f"confirm-{record['job']}.json"
            confirmed = self.run(["kubectl", "get", "pods", "-n", "parchwell", "-l", f"job-name={record['job']}",
                                  "-o", "json", "--request-timeout=30s"], 30, output=path, maximum=4 * MIB)
            empty = False
            if not confirmed:
                try:
                    empty = single_action_json(path.read_bytes()).get("items") == []
                except (OSError, ValueError, TypeError, AttributeError, Failure):
                    pass
            state = self.state()
            saved = next(entry for entry in state["modes"] if entry["job"] == record["job"])
            saved.update(delete=deleted, confirm=confirmed)
            if deleted or confirmed or not empty:
                state["safety_stop"] = True
            self.save_state(state)
        finally:
            self.command_deadline = previous

    def b10_verify_completed(self, content, repeat):
        phase = self.read("phase.json")
        receipt = single_action_json(content)
        expected = {"schema_version": 1, "mode": "verify", "scenario_id": "B10",
                    "configuration_id": phase["configuration"], "run_id": phase["run_id"], "phase": phase["phase"],
                    "repeat": repeat, "job_name": self.mode_job(phase, "verify", repeat),
                    "source_commit": phase["source_commit"], "cleanup_completed": True}
        if any(type(receipt.get(key)) is not type(value) or receipt[key] != value for key, value in expected.items()):
            raise ValueError("verifier lifecycle binding")
        identity = receipt["identity"]
        for key in ("scenario_id", "configuration_id", "run_id"):
            if identity[key] != expected[key]:
                raise ValueError("verifier producer binding")
        if (not isinstance(identity["instance_id"], str) or not re.fullmatch(LABEL, identity["instance_id"])
                or identity["instance_id"] != identity["expected_instance_id"]):
            raise ValueError("verifier producer instance")
        completed, ticks = self.b10_utc(receipt["completed_utc"])
        _, started = self.b10_utc(receipt["started_utc"])
        if ticks < started:
            raise ValueError("verifier completion precedes start")
        return {"job": receipt["job_name"], "completed_utc": completed, "ticks": ticks}

    def b10_prepare_sweep(self, observations, gaps, spent, deadline):
        lookup_deadline = min(deadline, time.monotonic() + max(0, B10_LIFECYCLE_SECONDS - spent))
        phase = self.read("phase.json")
        completions = []
        for repeat in SLOTS:
            name = f"{phase['run_id']}/{phase['phase']}/r{repeat}/verify-completion.json"
            try:
                if lookup_deadline - time.monotonic() <= TERMINATION_RESERVE:
                    raise ValueError("lifecycle deadline")
                content = self.download_blob(name, self.private / f"b10-verify-r{repeat}-completion.json",
                                             B10_RECEIPT_MAXIMUM, lookup_deadline)
                if content is None:
                    raise ValueError("verifier receipt unavailable")
                completion = self.b10_verify_completed(content, repeat)
                if time.monotonic() > lookup_deadline:
                    raise ValueError("lifecycle deadline")
                completions.append(completion)
            except (OSError, ValueError, UnicodeError, KeyError, TypeError, AttributeError, Failure):
                gaps.append({"object": name, "reason": "verifier_completion_unavailable"})
        state = self.state()
        state["b10_lifecycle"] = {"producers": observations, "verifiers": completions, "gaps": gaps}
        self.save_state(state)
        if gaps or len(observations) != 10 or len(completions) != 5:
            return "lifecycle_evidence_gap"
        last_producer = max(observations, key=lambda item: item["ticks"])
        last_verifier = max(completions, key=lambda item: item["ticks"])
        settle_until = max(last_verifier["ticks"], last_producer["ticks"] + 600_000_000) / 10_000_000
        remaining = max(0, settle_until - time.time())
        while remaining > 0:
            available = max(0, deadline - time.monotonic() - TERMINATION_RESERVE)
            if available <= 0:
                return "orchestration_deadline"
            delay = min(remaining, available, 60)
            self.sleep(delay)
            remaining -= delay
        if deadline - time.monotonic() <= TERMINATION_RESERVE:
            return "orchestration_deadline"
        phase["b10_lifecycle_inputs"] = {
            "b10_last_loadgen_terminated_utc": last_producer["completed_utc"],
            "b10_last_verifier_completed_utc": last_verifier["completed_utc"]}
        write_json(self.private / "phase.json", phase)
        return None

    @classmethod
    def b10_second_upper_bound(cls, value):
        """Return the latest instant a whole-second verifier termination time can stand for.

        Kubernetes serializes a pod's terminated `finishedAt` with Go's
        `time.RFC3339` layout, which has no fractional seconds (apimachinery
        `metav1.Time.MarshalJSON`), so the real termination lies somewhere inside
        the reported second. The verifier writes its completion receipt before its
        container exits, with seven decimals, so the receipt can fall later in that
        same second, and the final sweep requires every receipt to be no later than
        the sweep line's last verifier completion. The test is on ticks, not text:
        a stored value such as `...21.0000000+00:00` has a zero fraction and is
        raised to `...21.9999999+00:00`; a value with a non-zero fraction is kept.
        """
        text, ticks = cls.b10_utc(value)
        if ticks % 10_000_000:
            return text, ticks
        ticks += 9_999_999
        return text[:20] + "9999999+00:00", ticks

    def b10_prepare_final_sweep(self, deadline):
        """Bind scientific lifecycle entries to the Jobs the phase actually applied."""
        state = self.state()
        lifecycle = state.get("b10_lifecycle", {})
        roles = {"producers": ("loadgen", "loadgen-restart", "loadgen-successor"),
                 "verifiers": ("verify", "b10-abrupt-verify")}
        times = {}
        try:
            if lifecycle.get("gaps") != []:
                raise ValueError("lifecycle gap")
            for role, modes in roles.items():
                applied = [(record["job"], record["repeat"], record["mode"]) for record in state["modes"]
                           if record["mode"] in modes and record["apply"] is not None]
                entries = lifecycle[role]
                bindings = [(entry["job"], entry["repeat"], entry["mode"]) for entry in entries]
                if len(set(applied)) != len(applied) or sorted(bindings) != sorted(applied):
                    raise ValueError("lifecycle binding")
                parse = self.b10_second_upper_bound if role == "verifiers" else self.b10_utc
                times[role] = [parse(entry["finished_utc"]) for entry in entries]
            if not times["producers"]:
                raise ValueError("no producer applied")
        except (ValueError, KeyError, TypeError, AttributeError):
            return "lifecycle_evidence_gap"
        last_producer = max(times["producers"], key=lambda item: item[1])
        last_verifier = max(times["verifiers"], key=lambda item: item[1]) if times["verifiers"] else last_producer
        settle_until = max(last_verifier[1], last_producer[1] + 600_000_000) / 10_000_000
        remaining = max(0, settle_until - time.time())
        while remaining > 0:
            available = max(0, deadline - time.monotonic() - TERMINATION_RESERVE)
            if available <= 0:
                return "orchestration_deadline"
            delay = min(remaining, available, 60)
            self.sleep(delay)
            remaining -= delay
        if deadline - time.monotonic() <= TERMINATION_RESERVE:
            return "orchestration_deadline"
        phase = self.read("phase.json")
        phase["b10_lifecycle_inputs"] = {"b10_last_loadgen_terminated_utc": last_producer[0],
                                         "b10_last_verifier_completed_utc": last_verifier[0]}
        write_json(self.private / "phase.json", phase)
        return None

    @staticmethod
    def b10_scientific(phase):
        return phase.get("scenario") == "B10" and re.fullmatch(B10_SCIENTIFIC_RUN, phase.get("run_id", "")) is not None

    def b10_final_judgement_gap(self):
        phase = self.read("phase.json")
        reason = "b10_" + phase["configuration"].lower() + "_final_judgement_unavailable"
        state = self.state()
        state["b10_candidate_gap"] = reason
        state["candidate"] = None
        state["full_allowed"] = False
        self.save_state(state)
        for name in ("candidate.json", "candidate.json.partial"):
            (self.candidates / name).unlink(missing_ok=True)
        append_lines(require("GITHUB_OUTPUT"), ["full_allowed=false"])
        return 1

    def b10_scientific_observe(self, record, deadline, budget, query=True):
        """Retain one bounded pod observation for the later final-judgement reader."""
        if record["apply"] is None:
            return None
        phase = self.read("phase.json")
        role = "verifier" if record["mode"] in ("verify", "b10-abrupt-verify") else "loadgen"
        key = "verifiers" if role == "verifier" else "producers"
        began = time.monotonic()
        previous = self.command_deadline
        path = self.artifacts / record["job"] / "pods.json"
        try:
            remaining = B10_LIFECYCLE_SECONDS - budget[0]
            if remaining <= 0 or deadline - began <= TERMINATION_RESERVE:
                raise ValueError("lifecycle deadline")
            self.command_deadline = min(deadline, began + remaining)
            if query:
                path.parent.mkdir(exist_ok=True)
                path.unlink(missing_ok=True)
                snapshot = load_pod_snapshot()
                raw = snapshot.raw_path(self.private, record["job"])
                code = self.run(["kubectl", "get", "pods", "-n", "parchwell", "-l", "job-name=" + record["job"],
                                 "-o", "json", "--request-timeout=30s"], min(30, remaining), output=raw, maximum=4 * MIB)
                if code:
                    raise ValueError("pod observation failed")
                snapshot.publish(raw, path)
            if not 0 < path.stat().st_size <= 4 * MIB:
                raise ValueError("pod size")
            pods = single_action_json(path.read_bytes())["items"]
            if not isinstance(pods, list) or len(pods) != 1:
                raise ValueError("pod count")
            pod = pods[0]
            metadata, spec = pod["metadata"], pod["spec"]
            if (not isinstance(metadata["name"], str) or not re.fullmatch(LABEL, metadata["name"])
                    or not isinstance(metadata["uid"], str) or not metadata["uid"]):
                raise ValueError("pod identity")
            owners = [entry for entry in metadata["ownerReferences"] if entry.get("controller") is True]
            if len(owners) != 1 or owners[0].get("kind") != "Job" or owners[0].get("name") != record["job"]:
                raise ValueError("pod Job binding")
            containers = [entry for entry in spec["containers"] if entry["name"] == role]
            if len(containers) != 1 or containers[0]["image"] != phase["images"][role]["reference"]:
                raise ValueError("pod worker binding")
            bindings = []
            if phase["configuration"] == "C0" and role == "loadgen":
                accounts = unwrap(self.read("cluster-output.json")["workload_identity"])["service_accounts"]
                if spec["serviceAccountName"] != accounts[role]["name"]:
                    raise ValueError("pod worker binding")
                bindings = [("PARCHWELL_SOURCE_COMMIT", phase["source_commit"]), ("PARCHWELL_JOB_NAME", record["job"])]
            elif record["mode"] in ("loadgen-restart", "loadgen-successor"):
                bindings = [("B10Abrupt__SourceCommit", phase["source_commit"]), ("B10Abrupt__JobName", record["job"])]
            if phase["configuration"] == "C1" and record["mode"] == "loadgen" and len(spec["containers"]) != 1:
                raise ValueError("timeout pod image")
            for name, expected in bindings:
                entries = [entry for entry in containers[0]["env"] if entry["name"] == name]
                if len(entries) != 1 or entries[0].get("value") != expected:
                    raise ValueError("pod source binding")
            statuses = [entry for entry in pod["status"]["containerStatuses"] if entry["name"] == role]
            if (len(statuses) != 1 or phase["configuration"] == "C1" and record["mode"] == "loadgen"
                    and len(pod["status"]["containerStatuses"]) != 1):
                raise ValueError("pod termination count")
            terminated = statuses[0]["state"]["terminated"]
            if type(terminated["exitCode"]) is not int:
                raise ValueError("pod exit status")
            finished, _ = self.b10_utc(terminated["finishedAt"])
            if budget[0] + time.monotonic() - began > B10_LIFECYCLE_SECONDS:
                raise ValueError("lifecycle deadline")
            state = self.state()
            state["b10_lifecycle"][key].append({"job": record["job"], "repeat": record["repeat"], "mode": record["mode"],
                "pod_name": metadata["name"], "pod_uid": metadata["uid"], "finished_utc": finished,
                "exit_code": terminated["exitCode"]})
            self.save_state(state)
            return {"job_name": record["job"], "pod_name": metadata["name"], "pod_uid": metadata["uid"],
                "image_reference": phase["images"][role]["reference"], "source_commit": phase["source_commit"],
                "finished_utc": finished}
        except (OSError, ValueError, UnicodeError, LookupError, TypeError, AttributeError, Failure):
            state = self.state()
            state["b10_lifecycle"]["gaps"].append({"object": record["job"] + "/pods.json",
                "reason": "verifier_termination_unavailable" if role == "verifier" else "producer_termination_unavailable"})
            self.save_state(state)
            raise
        finally:
            budget[0] += time.monotonic() - began
            self.command_deadline = previous

    def run_b10_scientific_repeats(self):
        deadline = self.b10_deadline(start=True)
        previous = self.command_deadline
        self.command_deadline = deadline
        budget = [0]
        state = self.state()
        state["b10_lifecycle"] = {"producers": [], "verifiers": [], "gaps": []}
        self.save_state(state)
        phase = self.read("phase.json")
        c1 = phase["configuration"] == "C1"
        modes = ("start-line", "loadgen", "loadgen-restart", "loadgen-successor", "b10-abrupt-verify") if c1 else MODES
        try:
            for repeat in SLOTS:
                if self.state().get("safety_stop", False) or deadline - time.monotonic() <= TERMINATION_RESERVE:
                    for mode in modes:
                        self.run_mode(mode, repeat, absolute_deadline=deadline)
                    continue
                if c1:
                    self.b10_abrupt(repeat, deadline, budget).run()
                    continue
                for mode in modes:
                    record = self.run_mode(mode, repeat, absolute_deadline=deadline)
                    if mode == "start-line" or record["apply"] is None:
                        continue
                    try:
                        self.b10_scientific_observe(record, deadline, budget, query=False)
                    except (OSError, ValueError, UnicodeError, LookupError, TypeError, AttributeError, Failure):
                        if mode == "loadgen":
                            self.b10_stop_unobserved(record, deadline)
            state = self.state()
            return int(any(record["outcome"] in BAD_OUTCOMES for record in state["modes"])
                       or bool(state.get("b10_abrupt_gaps")) or bool(state["b10_lifecycle"]["gaps"]))
        finally:
            self.command_deadline = previous

    def run_b10_repeats(self):
        if self.b10_scientific(self.read("phase.json")):
            return self.run_b10_scientific_repeats()
        deadline = self.b10_deadline(start=True)
        observations, gaps, records = [], [], []
        spent = 0
        for repeat in SLOTS:
            first_terminated = False
            for mode in B10_MODES:
                reason = "first_producer_termination_unavailable" if mode == "loadgen2" and not first_terminated else None
                record = self.run_mode(mode, repeat, skip_reason=reason, absolute_deadline=deadline)
                records.append(record)
                if mode in ("loadgen", "loadgen2"):
                    began = time.monotonic()
                    try:
                        if spent >= B10_LIFECYCLE_SECONDS or deadline - began <= TERMINATION_RESERVE:
                            raise ValueError("lifecycle deadline")
                        observation = self.b10_pod_termination(record)
                        if spent + time.monotonic() - began > B10_LIFECYCLE_SECONDS:
                            raise ValueError("lifecycle deadline")
                        observations.append(observation)
                        if mode == "loadgen":
                            first_terminated = True
                    except (OSError, ValueError, UnicodeError, KeyError, TypeError, AttributeError, Failure):
                        gaps.append({"object": record["job"] + "/pods.json", "reason": "producer_termination_unavailable"})
                        self.b10_stop_unobserved(record, deadline)
                    spent += time.monotonic() - began
        reason = self.b10_prepare_sweep(observations, gaps, spent, deadline)
        records.append(self.run_mode("b10-sweep-line", None, skip_reason=reason, absolute_deadline=deadline))
        records.append(self.run_mode("b10-sweep", None, absolute_deadline=deadline))
        return int(any(record["outcome"] in BAD_OUTCOMES for record in records))

    def smoke_complete(self, record):
        """Check worker evidence from collect-job's public artifacts."""
        valid = False
        if record["outcome"] == "complete" and record["collect"] == 0:
            try:
                directory = self.artifacts / record["job"]
                collection = single_action_json((directory / "collection-status.json").read_bytes())
                pods = single_action_json((directory / "pods.json").read_bytes())["items"]
                if collection["complete"] is not True or collection["gaps"] != [] or not isinstance(pods, list) or len(pods) != 1:
                    raise ValueError("incomplete collection or pod count")
                pod = pods[0]
                role = record["role"]
                worker = "enrichment" if record["mode"] == "single-action-seed" else "verifier" if record["mode"] == "single-action-judge" else "loadgen"
                expected_image = self.read("phase.json")["images"][worker]["reference"]
                containers = pod["spec"]["containers"]
                statuses = [status for status in pod["status"]["containerStatuses"] if status["name"] == role]
                if (pod["spec"]["serviceAccountName"] != role or containers[0]["image"] != expected_image
                        or len(statuses) != 1):
                    raise ValueError("unexpected worker identity or image")
                exit_code = statuses[0]["state"]["terminated"]["exitCode"]
                if type(exit_code) is not int or exit_code != 0:
                    raise ValueError("worker did not exit zero")
                name = pod["metadata"]["name"]
                if not isinstance(name, str) or not re.fullmatch(LABEL, name):
                    raise ValueError("invalid pod name")
                expected_marker = SEED_SMOKE_MARKER if worker == "enrichment" else SMOKE_MARKER
                for line in (directory / f"{name}.containers.{role}.log").read_text().splitlines():
                    try:
                        marker = single_action_json(line)
                    except (ValueError, UnicodeError, Failure):
                        continue
                    if (marker == expected_marker and isinstance(marker, dict)
                            and all(type(marker[key]) is type(value) for key, value in expected_marker.items())):
                        valid = True
                        break
            except (OSError, ValueError, UnicodeError, KeyError, TypeError, IndexError, Failure):
                pass
        state = self.state()
        for saved in state["modes"]:
            if saved["job"] == record["job"]:
                saved["smoke_valid"] = valid
        self.save_state(state)
        return valid

    @staticmethod
    def boot_identity():
        """Read a bounded boot-session UUID without reconstructing wall-clock time."""
        try:
            if sys.platform.startswith("linux"):
                with Path("/proc/sys/kernel/random/boot_id").open("rb") as stream:
                    value = stream.read(65)
            elif sys.platform == "darwin":
                # Apple's read-only scalar (verified 2026-10-26):
                # https://github.com/apple-oss-distributions/xnu/blob/f6217f891ac0bb64f3d375211650a4c1ff8ca1ea/bsd/kern/kern_sysctl.c#L2921
                # https://developer.apple.com/library/archive/documentation/System/Conceptual/ManPages_iPhoneOS/man3/sysctlbyname.3.html
                read_value = ctypes.CDLL(None, use_errno=True).sysctlbyname
                read_value.argtypes = [ctypes.c_char_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t),
                                       ctypes.c_void_p, ctypes.c_size_t]
                read_value.restype = ctypes.c_int
                buffer = ctypes.create_string_buffer(64)
                length = ctypes.c_size_t(len(buffer))
                if read_value(b"kern.bootsessionuuid", buffer, ctypes.byref(length), None, 0) != 0:
                    return None
                if not 0 < length.value <= len(buffer):
                    return None
                value = buffer.raw[:length.value].rstrip(b"\0")
            else:
                return None
            if len(value) > 64:
                return None
            identity = value.decode("ascii").strip().lower()
            return identity if re.fullmatch(r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}", identity) else None
        except (OSError, AttributeError, UnicodeError, ValueError):
            return None

    def start_batch_clock(self):
        phase = self.read("phase.json")
        phase["batch_started_monotonic"] = time.monotonic()
        phase["batch_clock_boot_id"] = self.boot_identity()
        phase["batch_clock_run_id"] = phase["run_id"]
        phase["batch_clock_source"] = "CLOCK_MONOTONIC"
        write_json(self.private / "phase.json", phase)
        return phase["batch_clock_boot_id"] is not None

    def admission_allowed(self):
        phase = self.read("phase.json")
        started = phase.get("batch_started_monotonic")
        now = time.monotonic()
        try:
            return (type(started) in (int, float) and 0 <= started <= now and math.isfinite(started)
                    and phase.get("batch_clock_boot_id") is not None
                    and phase["batch_clock_boot_id"] == self.boot_identity()
                    and phase.get("batch_clock_run_id") == phase["run_id"]
                    and phase.get("batch_clock_source") == "CLOCK_MONOTONIC"
                    and now - started < BATCH_START_CAP)
        except (OSError, ValueError, OverflowError):
            return False

    def transfer_seed(self, record, deadline):
        """Transfer the raw seed receipt and Kubernetes identity without judging delivery."""
        phase = self.read("phase.json")
        directory = self.artifacts / record["job"]
        try:
            pods_path = directory / "pods.json"
            if not 0 < pods_path.stat().st_size <= 4 * MIB:
                raise ValueError("seed pod size")
            pods = single_action_json(pods_path.read_bytes())["items"]
            if not isinstance(pods, list) or len(pods) != 1:
                raise ValueError("seed pod count")
            pod = pods[0]
            metadata = pod["metadata"]
            name = metadata["name"]
            if not isinstance(name, str) or not re.fullmatch(LABEL, name):
                raise ValueError("seed pod name")
            references = metadata["ownerReferences"]
            if not isinstance(references, list) or any(not isinstance(owner, dict) for owner in references):
                raise ValueError("seed pod owner schema")
            owners = [owner for owner in references if owner.get("controller") is True]
            if len(owners) != 1 or owners[0]["kind"] != "Job" or owners[0]["name"] != record["job"]:
                raise ValueError("seed pod owner")
            envelope = {"schema_version": 1, "job_name": record["job"], "pod_name": name,
                        "pod_uid": metadata["uid"], "service_account": pod["spec"]["serviceAccountName"],
                        "owner_kind": owners[0]["kind"], "owner_name": owners[0]["name"]}
            if any(not isinstance(value, str) or not value for key, value in envelope.items() if key != "schema_version"):
                raise ValueError("seed pod identity schema")
            log_path = directory / f"{name}.containers.enrichment-consumer.log"
            if log_path.stat().st_size > 16 * MIB:
                raise ValueError("seed log size")
            with log_path.open("rb") as stream:
                receipts = []
                for line in stream:
                    if line.startswith(SEED_RECEIPT_MARKER.encode()):
                        if len(line) > 65536:
                            raise ValueError("seed receipt size")
                        receipts.append(line[len(SEED_RECEIPT_MARKER):].rstrip(b"\r\n"))
            if len(receipts) != 1 or not isinstance(single_action_json(receipts[0]), dict):
                raise ValueError("seed receipt count or JSON")
            envelope_bytes = json.dumps(envelope).encode()
            if len(envelope_bytes) > 65536:
                raise ValueError("seed envelope size")
            configmap = {"apiVersion": "v1", "kind": "ConfigMap", "metadata": {
                "name": phase["run_id"] + "-f04-seed-receipt", "namespace": "parchwell",
                "labels": {"app.kubernetes.io/instance": phase["run_id"]}}, "immutable": True,
                "data": {"receipt.json": receipts[0].decode("utf-8"), "pod.json": envelope_bytes.decode()}}
            path = self.private / "seed-receipt-configmap.json"
            write_json(path, configmap)
            self.command_deadline = deadline
            if self.run(["kubectl", "create", "-f", str(path), "--request-timeout=30s"], 60):
                raise ValueError("seed ConfigMap create")
            return True
        except (OSError, ValueError, KeyError, TypeError, UnicodeError, Failure):
            write_json(self.artifacts / "seed-gap.json", {"job": record["job"], "reason": "seed_receipt_transfer"})
            return False
        finally:
            self.command_deadline = None

    def single_action_seed(self):
        frozen = None
        if os.environ.get('PARCHWELL_PRIVATE_DIRECTORY'):
            try:
                frozen = self.read('phase.json')
            except (OSError, Failure, ValueError, KeyError, TypeError, UnicodeError):
                pass
        if isinstance(frozen, dict) and frozen.get('scenario') in V2_BATCHES:
            self.probe_v2().selection(frozen)
            return 0
        if isinstance(frozen, dict) and frozen.get('scenario') == IDLE_MODE:
            self.idle_observation().selection(frozen)
            return 0
        if isinstance(frozen, dict) and frozen.get('scenario') == LEDGER_MODE:
            self.validate_ledger_batch()
            return 0
        if scenario() in V2_BATCHES:
            self.validate_batch()
            return 0
        if scenario() == IDLE_MODE:
            self.validate_batch()
            return 0
        if scenario() == LEDGER_MODE:
            self.validate_batch()
            return 0
        self.validate_batch()
        clock_available = self.start_batch_clock()
        if 'F04' not in self.read('phase.json')['items']:
            return 0
        deadline = time.monotonic() + SEED_DEADLINE
        record = self.run_mode("single-action-seed", None, "F04", "C2", "enrichment-consumer",
                               skip_reason=None if clock_available else "start_cap", absolute_deadline=deadline)
        success = (self.smoke_complete(record) if self.read("phase.json")["run_kind"] == "smoke"
                   else self.transfer_seed(record, deadline))
        state = self.state()
        state["seed_gap"] = not success
        self.save_state(state)
        # A seed gap remains evidence for the judge; unrelated configurations still run.
        return 0

    def run_single_action_batch(self):
        frozen = None
        try:
            frozen = self.read('phase.json')
        except (OSError, Failure, ValueError, KeyError, TypeError, UnicodeError):
            pass
        if isinstance(frozen, dict) and frozen.get('scenario') in V2_BATCHES:
            self.probe_v2().selection(frozen)
            return self.probe_v2().run_batch()
        if isinstance(frozen, dict) and frozen.get('scenario') == IDLE_MODE:
            return self.idle_observation().run_batch()
        if isinstance(frozen, dict) and frozen.get('scenario') == LEDGER_MODE:
            self.validate_ledger_batch()
            return self.ledger_batch().run()
        self.validate_batch()
        if scenario() in V2_BATCHES:
            return self.probe_v2().run_batch()
        if scenario() == IDLE_MODE:
            return self.idle_observation().run_batch()
        if scenario() == LEDGER_MODE:
            return self.ledger_batch().run()
        selected = self.read('phase.json')['items']
        state = self.state()
        state['not_selected'] = [
            {'item': item, 'configuration': configuration}
            for item, configuration, _ in SINGLE_ACTION_CONFIGURATIONS
            if item not in selected]
        self.save_state(state)
        passed = True
        smoke = self.read("phase.json")["run_kind"] == "smoke"
        for item, configuration, role in SINGLE_ACTION_CONFIGURATIONS:
            if item not in selected:
                continue
            reason = None if self.admission_allowed() else "start_cap"
            deadline = time.monotonic() + PAIR_DEADLINE
            for mode, selected_role in (("single-action", role), ("single-action-judge", "verifier")):
                record = self.run_mode(mode, None, item, configuration, selected_role,
                                       skip_reason=reason, absolute_deadline=deadline)
                if smoke:
                    if not self.smoke_complete(record):
                        passed = False
                    if mode == "single-action-judge":
                        self.candidate_gap(item, configuration, "image_smoke")
                elif mode == "single-action-judge":
                    if record["outcome"] == "not_attempted":
                        self.candidate_gap(item, configuration, record.get("reason", "not_attempted"))
                        passed = False
                    elif not self.single_action_candidate(record, deadline):
                        passed = False
        return int(not passed)

    def candidate_gap(self, item, configuration, reason):
        write_json(self.candidates / f"{item}-{configuration}-gap.json", {
            "item": item, "configuration": configuration, "reason": reason})
        state = self.state()
        state.setdefault("candidates", []).append({"item": item, "configuration": configuration,
            "accepted": False, "candidate": None, "judge_completion": None})
        self.save_state(state)

    def download_blob(self, name, target, maximum, deadline, container="verifier", minimum=1):
        previous = self.command_deadline
        self.command_deadline = deadline
        partial = Path(str(target) + ".partial")
        properties = self.private / (target.name + ".properties.json")
        account = self.blob_host().split(".")[0]
        try:
            args = ["az", "storage", "blob", "show", "--account-name", account, "--container-name", container,
                    "--name", name, "--auth-mode", "login", "--query", "properties", "--only-show-errors", "-o", "json"]
            if self.run(args, 60, output=properties, maximum=MIB):
                return None
            data = single_action_json(properties.read_bytes())
            length, etag = data["contentLength"], data["etag"]
            if type(length) is not int or not minimum <= length <= maximum or not isinstance(etag, str) or not etag:
                return None
            args = ["az", "storage", "blob", "download", "--account-name", account, "--container-name", container,
                    "--name", name, "--file", str(partial), "--auth-mode", "login", "--if-match", etag,
                    "--overwrite", "false", "--only-show-errors", "-o", "none"]
            if self.run(args, 60) or partial.stat().st_size != length:
                return None
            content = partial.read_bytes()
            partial.replace(target)
            return content
        except (OSError, ValueError, KeyError, TypeError, UnicodeError, Failure):
            return None
        finally:
            partial.unlink(missing_ok=True)
            self.command_deadline = previous

    @staticmethod
    def candidate_transport_shape(candidate):
        """Check closed JSON transport types; the verifier owns every scientific decision."""
        def closed(value, keys):
            return isinstance(value, dict) and set(value) == set(keys.split())

        def outcome(value):
            return value is None or (closed(value, "result error_code is_fatal origin")
                and isinstance(value["result"], str)
                and (value["error_code"] is None or type(value["error_code"]) is int)
                and (value["is_fatal"] is None or type(value["is_fatal"]) is bool)
                and (value["origin"] is None or isinstance(value["origin"], str)))

        def strings(value):
            return isinstance(value, list) and all(isinstance(item, str) for item in value)

        if (candidate["status"] not in ("complete_valid", "invalid", "incomplete")
                or candidate["deterministic"] is not None and type(candidate["deterministic"]) is not bool
                or type(candidate["security_finding"]) is not bool or not isinstance(candidate["adr012_counts"], str)
                or not strings(candidate["diagnostics"]) or not outcome(candidate["outcome_class"])
                or any(value is not None and not isinstance(value, str)
                       for value in (candidate["managed_version"], candidate["native_version"]))):
            return False
        repeats = candidate["repeats"]
        if not isinstance(repeats, list) or len(repeats) != 5:
            return False
        for number, repeat in enumerate(repeats, 1):
            if (not closed(repeat, "repeat status reasons outcome_class broker_count statistics_reference")
                    or type(repeat["repeat"]) is not int or repeat["repeat"] != number
                    or repeat["status"] not in ("complete_valid", "invalid", "incomplete")
                    or not strings(repeat["reasons"]) or not outcome(repeat["outcome_class"])
                    or repeat["broker_count"] is not None and type(repeat["broker_count"]) is not int):
                return False
            reference = repeat["statistics_reference"]
            if reference is not None and (not closed(reference, "sequence native_time native_ts raw_sha256")
                    or any(type(reference[key]) is not int for key in ("sequence", "native_time", "native_ts"))
                    or not isinstance(reference["raw_sha256"], str)):
                return False
        assessment = candidate["item_assessment"]
        return assessment is None or (closed(assessment, "verdict hypotheses reason")
            and all(assessment[key] is None or isinstance(assessment[key], str) for key in ("verdict", "reason"))
            and isinstance(assessment["hypotheses"], dict)
            and all(isinstance(value, str) for value in assessment["hypotheses"].values()))

    def single_action_candidate(self, record, deadline):
        phase = self.read("phase.json")
        item, configuration = record["item"], record["configuration"]
        prefix = f"{phase['run_id']}/single-action/{item}/{configuration}/"
        stem = f"{item}-{configuration}"
        target = self.candidates / (stem + ".json")
        receipt_target = self.candidates / (stem + "-judge-completion.json")
        candidate_bytes = self.download_blob(prefix + "candidate.json", target, CANDIDATE_MAXIMUM, deadline)
        receipt_bytes = self.download_blob(prefix + "judge-completion.json", receipt_target, 65536, deadline)
        accepted = False
        try:
            candidate = single_action_json(candidate_bytes)
            receipt = single_action_json(receipt_bytes)
            candidate_keys = {"schema_version", "mode", "synthetic", "run_id", "scenario_id", "configuration_id",
                "source_commit", "managed_version", "native_version", "image_digests", "status", "repeats", "deterministic",
                "outcome_class", "adr012_counts", "diagnostics", "security_finding", "item_assessment"}
            receipt_keys = {"schema_version", "mode", "run_id", "scenario_id", "configuration_id", "source_commit", "job_name",
                "pod_name", "pod_uid", "candidate_name", "handler_exit_code", "cleanup_completed"}
            if not isinstance(candidate, dict) or set(candidate) != candidate_keys or not isinstance(receipt, dict) or set(receipt) != receipt_keys:
                raise ValueError("transport fields")
            for document in (candidate, receipt):
                if (type(document["schema_version"]) is not int or document["schema_version"] != 1
                        or any(document[key] != value for key, value in (("run_id", phase["run_id"]), ("scenario_id", item),
                        ("configuration_id", configuration), ("source_commit", phase["source_commit"])))):
                    raise ValueError("transport identity")
            if (not self.candidate_transport_shape(candidate) or candidate["mode"] != "single-action" or candidate["synthetic"] is not True
                    or candidate["image_digests"] != {worker: data["digest"] for worker, data in phase["images"].items()}
                    or receipt["mode"] != "single-action-judge" or receipt["candidate_name"] != prefix + "candidate.json"
                    or receipt["job_name"] != record["job"] or type(receipt["handler_exit_code"]) is not int
                    or receipt["handler_exit_code"] != 0 or receipt["cleanup_completed"] is not True
                    or not isinstance(receipt["pod_name"], str) or not re.fullmatch(LABEL, receipt["pod_name"])
                    or not isinstance(receipt["pod_uid"], str) or not receipt["pod_uid"]):
                raise ValueError("transport receipt")
            pods_path = self.artifacts / record["job"] / "pods.json"
            if not 0 < pods_path.stat().st_size <= 4 * MIB:
                raise ValueError("judge pod size")
            pods = single_action_json(pods_path.read_bytes())["items"]
            if (not isinstance(pods, list) or len(pods) != 1
                    or pods[0]["metadata"]["name"] != receipt["pod_name"]
                    or pods[0]["metadata"]["uid"] != receipt["pod_uid"]):
                raise ValueError("judge receipt pod binding")
            accepted = True
        except (OSError, ValueError, KeyError, TypeError, UnicodeError, Failure):
            pass
        state = self.state()
        state.setdefault("candidates", []).append({"item": item, "configuration": configuration, "accepted": accepted,
            "candidate": target.name if candidate_bytes else None, "judge_completion": receipt_target.name if receipt_bytes else None})
        self.save_state(state)
        if not accepted:
            write_json(self.candidates / (stem + "-gap.json"), {"item": item, "configuration": configuration, "reason": "candidate_transport"})
        return accepted

    def check_candidate(self, content, expected=None):
        self.reject_b10_abrupt_science()
        if not 0 < len(content) <= CANDIDATE_MAXIMUM:
            raise Failure("candidate size invalid", 1)
        try:
            candidate = strict_json(content)
            self.reject_b10_abrupt_science(candidate)
            if not isinstance(candidate, dict):
                raise Failure("candidate must be an object", 1)
            phase = self.read("phase.json")
            statuses = ("complete_valid", "invalid", "incomplete")
            valid = isinstance(candidate, dict) and type(candidate.get("schema_version")) is int and candidate["schema_version"] == 1
            identity = expected or {"scenario": phase["scenario"], "run_id": phase["run_id"],
                                    "phase": phase["phase"], "configuration": phase["configuration"]}
            valid = valid and candidate.get("synthetic") is True and candidate.get("scenario_id") == identity["scenario"]
            for key, value in (("run_id", identity["run_id"]), ("phase", identity["phase"]),
                               ("configuration_id", identity["configuration"]), ("source_commit", phase["source_commit"])):
                valid = valid and candidate.get(key) == value
            valid = valid and candidate.get("status") in statuses
            gate = candidate.get("gate")
            valid = valid and "gate" in candidate and (gate in ("pass", "untestable_at_build_scale", "inconclusive")
                    if identity["phase"] == "probe" else gate is None)
            valid = valid and candidate.get("image_digests") == {worker: phase["images"][worker]["digest"] for worker in ("loadgen", "verifier")}
            repeats = candidate.get("repeats")
            valid = valid and isinstance(repeats, list) and len(repeats) == 5
            valid = valid and all(isinstance(item, dict) and type(item.get("repeat")) is int
                                 and item["repeat"] == number and item.get("status") in statuses
                                 for number, item in enumerate(repeats, 1))
            if not valid:
                raise Failure("candidate contract invalid", 1)
            return candidate
        except (ValueError, UnicodeError, KeyError, TypeError, Failure) as error:
            if isinstance(error, Failure) and str(error) == "b10_abrupt_diagnostic_not_scientific":
                raise
            raise Failure("candidate contract invalid", 1) from error

    def candidate_valid(self, content, expected):
        try:
            self.check_candidate(content, expected)
            return True
        except Failure:
            return False

    def candidate(self):
        self.reject_b10_abrupt_science()
        if self.read("phase.json")["scenario"] != "B10":
            return self.candidate_download()
        previous = self.command_deadline
        self.command_deadline = self.b10_deadline()
        try:
            if self.command_deadline - time.monotonic() <= TERMINATION_RESERVE:
                (self.candidates / "candidate.json").unlink(missing_ok=True)
                (self.candidates / "candidate.json.partial").unlink(missing_ok=True)
                append_lines(require("GITHUB_OUTPUT"), ["full_allowed=false"])
                raise Failure("candidate retrieval orchestration deadline", 1)
            return self.candidate_download()
        finally:
            if self.command_deadline - time.monotonic() <= TERMINATION_RESERVE:
                state = self.state()
                state["b10_candidate_gap"] = "orchestration_deadline"
                self.save_state(state)
            self.command_deadline = previous

    def candidate_download(self):
        self.reject_b10_abrupt_science()
        output = require("GITHUB_OUTPUT")
        partial = self.candidates / "candidate.json.partial"
        target = self.candidates / "candidate.json"
        success = False
        target.unlink(missing_ok=True)
        try:
            phase = self.read("phase.json")
            account = self.blob_host().split(".")[0]
            name = candidate_blob(phase["run_id"], phase["phase"])
            for attempt in range(3):
                partial.unlink(missing_ok=True)
                properties = self.private / "candidate-properties.json"
                args = ["az", "storage", "blob", "show", "--account-name", account, "--container-name", "verifier",
                        "--name", name, "--auth-mode", "login", "--query", "properties", "--only-show-errors", "-o", "json"]
                code = self.run(args, 60, output=properties, maximum=MIB)
                if not code:
                    try:
                        data = strict_json(properties.read_bytes())
                        length, etag = data["contentLength"], data["etag"]
                        if type(length) is not int or not 1 <= length <= CANDIDATE_MAXIMUM:
                            raise Failure("candidate content length invalid", 1)
                        if not isinstance(etag, str) or not etag:
                            raise ValueError("invalid etag")
                    except (ValueError, KeyError, TypeError, UnicodeError):
                        code = 1
                    if not code:
                        args = ["az", "storage", "blob", "download", "--account-name", account,
                                "--container-name", "verifier", "--name", name, "--file", str(partial),
                                "--auth-mode", "login", "--if-match", etag, "--overwrite", "false",
                                "--only-show-errors", "-o", "none"]
                        code = self.run(args, 60)
                        if not code and partial.stat().st_size == length:
                            candidate = self.check_candidate(partial.read_bytes())
                            if self.command_deadline is not None and self.command_deadline - time.monotonic() <= TERMINATION_RESERVE:
                                raise Failure("candidate retrieval orchestration deadline", 1)
                            partial.replace(target)
                            state = self.state()
                            state["candidate"] = {"status": candidate["status"], "gate": candidate["gate"],
                                                  "repeats": [[item["repeat"], item["status"]] for item in candidate["repeats"]]}
                            self.save_state(state)
                            append_lines(output, ["full_allowed=" + str(phase["phase"] == "probe" and candidate["gate"] == "pass").lower()])
                            success = True
                            return 0
                if attempt < 2:
                    self.sleep(attempt + 1)
            raise Failure("candidate retrieval exhausted", 1)
        except (OSError, ValueError, KeyError, TypeError, UnicodeError, Failure) as error:
            if isinstance(error, Failure) and str(error) == "b10_abrupt_diagnostic_not_scientific":
                raise
            raise Failure("candidate retrieval failed", 1) from error
        finally:
            partial.unlink(missing_ok=True)
            if not success:
                append_lines(output, ["full_allowed=false"])

    def delete_workload(self):
        phase = self.read("phase.json")
        # A K03-producer or K03-heap-limit repeat, and a heap-limit trial, blocks its pod's traffic with a network policy. None may outlive the run, and the Jobs go whatever
        # that cleanup gives.
        policies = 0
        if phase["scenario"] in ("K03-producer", "K03-heap-limit"):
            policies = self.k03_producer_run().Run(self, Failure).cleanup(phase["run_id"])
        selector = f"app.kubernetes.io/instance={phase['run_id']}"
        if phase["scenario"] == LEDGER_MODE:
            selector = "app.kubernetes.io/instance in (" + ",".join(f"{phase['run_id']}-{item.lower()}" for item in LEDGER_ITEMS) + ")"
        # A lost runner can leave the network policy of A05 C1, so probe-batch-3 deletes the run's policies too.
        workload = "jobs,configmaps,networkpolicies" if phase["scenario"] == "probe-batch-3" else "jobs,configmaps"
        jobs = self.run(["kubectl", "delete", workload if phase["scenario"] in ("probe-batch", *V2_BATCHES) or phase.get("b10_abrupt_diagnostic") is True or self.b10_scientific(phase) else "jobs", "-n", "parchwell", "-l",
                         selector, "--ignore-not-found", "--wait=false",
                         "--request-timeout=30s"], 60)
        return jobs or policies

    def report(self):
        results = strict_json(os.environ.get("STEP_RESULTS", ""))
        workload = require("WORKLOAD")
        if workload not in ("true", "false"):
            raise Failure("invalid workload decision")
        required = os.environ.get("REQUIRED_STEPS", "").split()
        if workload == "true":
            required += os.environ.get("WORKLOAD_STEPS", "").split()
        outcomes = [(step, results.get(step, {}).get("outcome", "missing")) for step in required]
        passed = require("JOB_STATUS") == "success" and all(outcome == "success" for _, outcome in outcomes)
        title = os.environ.get("PARCHWELL_PHASE", os.environ.get("GITHUB_JOB", "job"))
        lines = [f"## {scenario()} {title}: {'passed' if passed else 'failed'}"]
        lines += [f"{step}: {outcome}" for step, outcome in outcomes]
        artifact = os.environ.get("PARCHWELL_ARTIFACT_DIRECTORY")
        if artifact and (Path(artifact) / "phase-status.json").is_file():
            state = self.state()
            lines += [f"{mode['job']}: {mode['outcome']}" for mode in state["modes"]]
            for skipped in state.get('not_selected', []):
                if isinstance(skipped, dict):
                    lines += [f"{skipped['item']}-{skipped['configuration']}: not selected"]
                else:
                    lines += [f"{skipped}: not selected"]
            phase = self.read('phase.json')
            if phase.get('scenario') == 'probe-batch-2' and phase.get('run_kind') == 'smoke' and phase.get('probe_v2_selection') == 'authentication-controls':
                lines += ['Selected authentication controls: F06-C6,F06-C9']
            if state.get("seed_gap"):
                lines += ["seed receipt gap"]
            for candidate in state.get("candidates", []):
                lines += [f"{candidate['item']}-{candidate['configuration']}: accepted={candidate['accepted']} candidate={candidate['candidate']} judge_completion={candidate['judge_completion']}"]
                if "smoke_valid" in candidate:
                    lines += [f"{candidate['item']}-{candidate['configuration']}: smoke_valid={candidate['smoke_valid']}"]
            for entry in state.get("ledger_smoke", []):
                lines += [f"{entry['item']}-{entry['configuration']}: smoke_summary_complete={entry['complete']} reason={entry['reason']}"]
            if state["candidate"] is not None:
                lines += [f"candidate status: {state['candidate']['status']}", f"candidate gate: {state['candidate']['gate']}"]
        text = "\n".join(lines) + "\n"
        print(text, end="")
        with open(require("GITHUB_STEP_SUMMARY"), "a", encoding="utf-8") as stream:
            stream.write(text)
        return int(not passed)

def _write_github_outputs(output_path, mapping):
    lines = []
    for key, value in mapping.items():
        text = str(value)
        if "\n" in text or "\r" in text:
            raise Failure(f"invalid output value for {key}")
        lines.append(f"{key}={text}")
    target = Path(output_path)
    descriptor, tmp_name = tempfile.mkstemp(prefix=".parchwell-out-", dir=str(target.parent))
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write("".join(line + "\n" for line in lines))
        os.replace(tmp_name, target)
    except Exception:
        Path(tmp_name).unlink(missing_ok=True)
        raise


def _parse_bool_env(name, default="false"):
    value = os.environ.get(name, default)
    if value == "true":
        return True
    if value == "false":
        return False
    raise Failure(f"invalid boolean for {name}")


def _resolve_dispatch_impl(phase_obj, output_path):
    data = _REGISTRY.load_registry(phase_obj.repo)
    selected = os.environ.get("PARCHWELL_SCENARIO", "A01")
    if not selected:
        raise Failure("unsupported scenario")
    run_kind = os.environ.get("PARCHWELL_RUN_KIND", "smoke")
    if run_kind not in ("smoke", "batch"):
        raise Failure("unsupported probe batch selection")
    items = os.environ.get("PARCHWELL_BATCH_ITEMS", "all")
    capture = _parse_bool_env("PARCHWELL_CAPTURE_AUTHENTICATION_METADATA")
    refresh_test = _parse_bool_env("PARCHWELL_TEST_HANDLER_REFRESH_PATH")
    native_test = _parse_bool_env("PARCHWELL_TEST_NATIVE_AUTHENTICATION")

    scenarios = data["scenarios"]
    batches = data["batches"]
    if selected in scenarios and scenarios[selected]["dispatch_mode"] == "standard":
        if capture or refresh_test or native_test:
            raise Failure("unsupported probe batch selection")
        entry = scenarios[selected]
        workflow = entry["workflow"]
        probe_phase = workflow["probe_phase"]
        run_full_c0 = workflow["run_full_c0"]
        full_c3_phase = workflow["full_c3_phase"]
        final_mode = workflow["final_workload_mode"]
        infra_flags = workflow["infra_flags"]
        cleanup_flags = workflow["cleanup_flags"]
        leftover_prefix = workflow["leftover_policy_run_prefix"] or ""
        slug = selected.lower()
        outputs = {
            "scenario": selected,
            "is_batch": "false",
            "run_probe": "true",
            "run_full_c0": str(run_full_c0).lower(),
            "run_full_c3": "true",
            "run_batch": "false",
            "run_batch_stop": "false",
            "probe_phase": probe_phase,
            "full_c3_phase": full_c3_phase,
            "probe_artifact_prefix": f"{slug}-{probe_phase}",
            "full_c0_artifact_prefix": f"{slug}-C0" if run_full_c0 else "",
            "full_c3_artifact_prefix": "" if final_mode == "stop-only" else f"{slug}-{full_c3_phase}",
            "batch_artifact_prefix": "",
            "tf_var_k03_producer_topic_enabled": str(infra_flags["k03_producer_topic_enabled"]).lower(),
            "legacy_log_format": str(infra_flags["eventhubs_legacy_log_format_enabled"]).lower(),
            "cleanup_leftover_credentials": str(cleanup_flags["leftover_credentials_on_skip"]).lower(),
            "cleanup_leftover_policies": str(cleanup_flags["leftover_policies"]).lower(),
            "cleanup_disable_dns_logging": str(cleanup_flags["disable_dns_logging"]).lower(),
            "leftover_policy_run_prefix": leftover_prefix,
            "use_probe_v2_effective_scope": "false",
        }
        _write_github_outputs(output_path, outputs)
        return 0

    if selected in batches:
        batch_entry = batches[selected]
        if run_kind not in batch_entry["allowed_run_kinds"]:
            raise Failure("unsupported probe batch selection")
        saved = {key: os.environ.get(key) for key in (
            "PARCHWELL_SCENARIO",
            "PARCHWELL_RUN_KIND",
            "PARCHWELL_BATCH_ITEMS",
            "PARCHWELL_CAPTURE_AUTHENTICATION_METADATA",
            "PARCHWELL_TEST_HANDLER_REFRESH_PATH",
            "PARCHWELL_TEST_NATIVE_AUTHENTICATION",
        )}
        try:
            os.environ["PARCHWELL_SCENARIO"] = selected
            os.environ["PARCHWELL_RUN_KIND"] = run_kind
            os.environ["PARCHWELL_BATCH_ITEMS"] = items
            os.environ["PARCHWELL_CAPTURE_AUTHENTICATION_METADATA"] = str(capture).lower()
            os.environ["PARCHWELL_TEST_HANDLER_REFRESH_PATH"] = str(refresh_test).lower()
            os.environ["PARCHWELL_TEST_NATIVE_AUTHENTICATION"] = str(native_test).lower()
            phase_obj.validate_batch()
        finally:
            for key, old in saved.items():
                if old is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = old
        use_scope = bool(batch_entry["use_probe_v2_effective_scope_on_smoke"] and run_kind == "smoke")
        outputs = {
            "scenario": selected,
            "is_batch": "true",
            "run_probe": "false",
            "run_full_c0": "false",
            "run_full_c3": "false",
            "run_batch": "true",
            "run_batch_stop": "true",
            "probe_phase": "",
            "full_c3_phase": "",
            "probe_artifact_prefix": "",
            "full_c0_artifact_prefix": "",
            "full_c3_artifact_prefix": "",
            "batch_artifact_prefix": batch_entry["artifact_prefix"],
            "tf_var_k03_producer_topic_enabled": "false",
            "legacy_log_format": "false",
            "cleanup_leftover_credentials": "false",
            "cleanup_leftover_policies": "false",
            "cleanup_disable_dns_logging": "false",
            "leftover_policy_run_prefix": "",
            "use_probe_v2_effective_scope": str(use_scope).lower(),
        }
        _write_github_outputs(output_path, outputs)
        return 0

    raise Failure("unsupported scenario")


def _resolve_smoke_impl(phase_obj, output_path):
    data = _REGISTRY.load_registry(phase_obj.repo)
    target = os.environ.get("PARCHWELL_SMOKE_TARGET", "")
    confirm = os.environ.get("PARCHWELL_CONFIRM_SMOKE", "")
    if confirm != "true" or not target or target not in data["smokes"]:
        raise Failure("unsupported smoke dispatch")
    entry = data["smokes"][target]
    rehearsal_scenario = entry["rehearsal_scenario"]
    commands = entry["commands"]
    has_cleanup = commands["cleanup"] is not None
    smoke_required = (
        "guard checkout rehearsal tools prepare azure_session"
        if rehearsal_scenario is not None
        else "guard checkout tools prepare azure_session"
    )
    smoke_workload = (
        "images cluster_init start cluster_plan cluster_apply ephemeral_init ephemeral_plan ephemeral_apply "
        "dns credentials namespace smoke_run collect upload_smoke delete_policies delete_workload destroy"
        if has_cleanup
        else "images cluster_init start cluster_plan cluster_apply ephemeral_init ephemeral_plan ephemeral_apply "
             "dns credentials namespace smoke_run collect upload_smoke delete_workload destroy"
    )
    stop_required = (
        "guard checkout stop_prepare azure_session tools credentials delete_policies stop"
        if has_cleanup
        else "guard checkout stop_prepare azure_session stop"
    )
    outputs = {
        "target": target,
        "scenario": entry["scenario"],
        "rehearsal_scenario": rehearsal_scenario or "",
        "phase": entry["phase"],
        "configuration": entry["configuration"],
        "purpose": entry["purpose"],
        "prepare_cmd": commands["prepare"],
        "run_cmd": commands["run"],
        "collect_cmd": commands["collect"],
        "cleanup_cmd": commands["cleanup"] or "",
        "has_cleanup": str(has_cleanup).lower(),
        "run_id_prefix": entry["run_id_prefix"] or "",
        "artifact_subpath": entry["artifact_subpath"],
        "artifact_prefix": entry["artifact_prefix"],
        "tf_var_k03_producer_topic_enabled": str(entry["infra_flags"]["k03_producer_topic_enabled"]).lower(),
        "smoke_required_steps": smoke_required,
        "smoke_workload_steps": smoke_workload,
        "stop_required_steps": stop_required,
    }
    _write_github_outputs(output_path, outputs)
    return 0


# The scenarios whose dispatch needs a passing rehearsal of the same commit (rehearsal plan of issue 736, section 5.8; C02 from pull request 3 of plan c02-run, 3C.2; C07 from pull request 3 of plan c07-run, 3C.2; C14 from pull request 3 of plan c14-fencing-smoke, for the fencing smoke workflow, and from pull request 3 of plan c14-run, 3C.2, for the scenario; K02 from pull request 3 of plan k02-cpu-smoke, for the CPU smoke workflow; K03 from pull request 3 of plan k03-memory-smoke, for the memory smoke workflow; K03-producer from pull request 4 of plan k03-producer-smoke, for the producer smoke workflow; K04 from pull request 2 of plan k04-run, 3B.2, for the scenario; K03-heap-limit from pull request 3 of plan k03-heap-cluster-trial, for the cluster trial workflow; H02 from pull request 3 of plan h02-run, 3C.3, for the scenario).
REHEARSAL_GATED = _REGISTRY.rehearsal_gated()
REHEARSAL_WORKFLOW_PATH = ".github/workflows/scenario-rehearsal.yml"


def require_rehearsal():
    """Pass only when a rehearsal of this commit and scenario concluded success; fail closed otherwise."""
    selected = os.environ.get("PARCHWELL_SCENARIO", "A01")
    repo_override = os.environ.get("PARCHWELL_REPOSITORY")
    gated = _REGISTRY.rehearsal_gated(repo_override) if repo_override else REHEARSAL_GATED
    if selected not in gated:
        print("rehearsal_gate=not_applicable")
        return 0
    repository, sha, token = (os.environ.get(name, "") for name in ("GITHUB_REPOSITORY", "GITHUB_SHA", "GITHUB_TOKEN"))
    if not (re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository) and re.fullmatch(r"[0-9a-f]{40}", sha) and token):
        print("rehearsal_gate=unavailable")
        return 1
    url = ("https://api.github.com/repos/" + repository + "/actions/workflows/scenario-rehearsal.yml/runs"
           "?head_sha=" + sha + "&status=success&event=workflow_dispatch&per_page=100")
    request = urllib.request.Request(url, headers={
        "Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "parchwell-lifecycle"})

    def expired(signal_number, frame):
        raise TimeoutError("rehearsal_gate_deadline")

    # urlopen's timeout bounds each socket operation, so an alarm bounds the whole response to 60 s.
    previous = signal.signal(signal.SIGALRM, expired)
    signal.alarm(60)
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            document = json.loads(response.read())
        runs = document["workflow_runs"] if isinstance(document, dict) else None
        if not isinstance(runs, list):
            raise ValueError("no workflow_runs array")
    except (OSError, http.client.HTTPException, ValueError, KeyError, UnicodeError, RecursionError):
        # Exception text can carry the request; print only the outcome.
        print("rehearsal_gate=unavailable")
        return 1
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous)
    for run in runs:
        if (isinstance(run, dict) and run.get("head_sha") == sha and run.get("head_branch") == "main"
                and run.get("path") == REHEARSAL_WORKFLOW_PATH and run.get("conclusion") == "success"
                and run.get("display_title") == "Rehearsal " + selected and type(run.get("id")) is int):
            print("rehearsal_gate=pass run=" + str(run["id"]))
            return 0
    print("rehearsal_gate=fail")
    return 1


def main(argv):
    commands = {"archive": (0, "archive"), "prepare-b10-abrupt-trial": (0, "prepare_b10_abrupt_trial"),
                "run-b10-abrupt-trial": (0, "run_b10_abrupt_trial"),
                "collect-b10-abrupt-trial": (0, "collect_b10_abrupt_trial"), "prepare": (1, "prepare"), "prepare-stop": (0, "prepare_stop"), "allow-c3": (0, "allow_c3"),
                "allow-final": (0, "allow_final"),
                "validate-batch": (0, "validate_batch"), "prepare-batch": (0, "prepare_batch"),
                "single-action-seed": (0, "single_action_seed"), "run-single-action-batch": (0, "run_single_action_batch"),
                "validate-scenario": (0, "validate_scenario"), "allow-images": (0, "allow_images"),
                "publish-images": (0, "publish_images"), "use-images": (2, "use_images"), "check-dns": (0, "check_dns"),
                "run-repeats": (0, "run_repeats"), "judge": (0, "judge"), "candidate": (0, "candidate"),
                "delete-workload": (0, "delete_workload"), "report": (0, "report"), "disable-dns-logging": (0, "disable_dns_logging")}
    try:
        if len(argv) == 3 and argv[0] == "resolve-dispatch" and argv[1] == "--github-output":
            return _resolve_dispatch_impl(Phase(), argv[2])
        if len(argv) == 3 and argv[0] == "resolve-smoke" and argv[1] == "--github-output":
            return _resolve_smoke_impl(Phase(), argv[2])
        if len(argv) == 2 and argv[0] == "resolve":
            print(json.dumps(sorted({answer[4][0] for answer in socket.getaddrinfo(argv[1], 443, type=socket.SOCK_STREAM)})))
            return 0
        if argv == ["require-combined"]:
            verifier = runpy.run_path(str(Path(__file__).with_name("combined.py")))
            return verifier["require_combined"]()
        smoke = _REGISTRY.smoke_commands(Phase().repo)
        if len(argv) == 1 and argv[0] in smoke:
            file, function = smoke[argv[0]]
            source = Path(__file__).with_name(file)
            spec = importlib.util.spec_from_file_location("parchwell_" + file[:-3], source)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return getattr(module.Smoke(Phase(), Failure), function)()
        if argv == ["require-rehearsal"]:  # historical diagnostics only
            return require_rehearsal()
        if len(argv) == 1 and argv[0] == "rehearse":  # the local rehearsal of rehearsal.py; it reaches no Azure resource
            source = Path(__file__).with_name("rehearsal.py")
            spec = importlib.util.spec_from_file_location("parchwell_rehearsal", source)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module.Rehearsal(Phase, SCENARIOS).run()
        if not argv or argv[0] not in commands or len(argv) != commands[argv[0]][0] + 1:
            raise Failure("unsupported command or argument count")
        return getattr(Phase(), commands[argv[0]][1])(*argv[1:])
    except Failure as error:
        print(str(error), file=sys.stderr)
        return error.code
    except (OSError, ValueError, KeyError, TypeError, UnicodeError) as error:
        # Inputs can contain credentials, so avoid echoing parser diagnostics.
        print("phase command failed: " + type(error).__name__, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
