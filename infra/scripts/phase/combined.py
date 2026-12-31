"""Bind a local rehearsal to the dispatch that requested it."""

import base64
import hashlib
import json
import math
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[3]
PHASE = ROOT / "infra/scripts/phase"
DEDICATED = {
    "c14-fencing-smoke.yml", "k02-cpu-smoke.yml", "k03-memory-smoke.yml",
    "k03-producer-smoke.yml", "k03-heap-cluster-trial.yml",
}
SWITCHES = ("capture_authentication_metadata", "test_handler_refresh_path", "test_native_authentication")
REPORT = "rehearsal-report.json"
BINDING = "binding.json"
SHA256 = re.compile("[0-9a-f]{64}")
POSITIVE = re.compile("[1-9][0-9]*")
INVALID = (KeyError, ValueError, TypeError, OSError, RecursionError, subprocess.SubprocessError)


class InvalidRegistry(ValueError):
    def __init__(self):
        super().__init__("invalid_registry")


def _require(condition):
    if not condition:
        raise ValueError()


def loads(text):
    def unique(pairs):
        obj = dict(pairs)
        _require(len(obj) == len(pairs))
        return obj

    def finite(token):
        number = float(token)
        _require(math.isfinite(number))
        return number

    return json.loads(text, object_pairs_hook=unique, parse_constant=finite, parse_float=finite)


def _encoded(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode()


def digest(obj):
    return hashlib.sha256(_encoded(obj)).hexdigest()


def registry():
    try:
        return runpy.run_path(str(PHASE / "registry.py"))["validate_registry"](ROOT)
    except INVALID:
        raise InvalidRegistry() from None


def _inputs(env, workflow):
    typed = loads(env["DISPATCH_INPUTS"])
    event = loads(Path(env["GITHUB_EVENT_PATH"]).read_bytes().decode("utf-8"))
    _require(isinstance(event, dict) and event.get("ref", "main") in ("main", "refs/heads/main"))
    original = event["inputs"]
    _require(isinstance(typed, dict) and isinstance(original, dict))
    keys = {"issue_number"}
    if workflow == "scenario.yml":
        keys.update(("scenario", "run_kind", "items"))
        switches = SWITCHES
        original.setdefault("items", "all")
        for name in switches:
            original.setdefault(name, False)
    else:
        if workflow == "scenario-smoke.yml":
            keys.add("target")
            confirmation = "confirm_smoke"
        else:
            _require(workflow in DEDICATED)
            confirmation = "confirm_" + Path(workflow).stem.split("-", 1)[1].replace("-", "_")
        switches = (confirmation,)
        _require(typed[confirmation] is True)
    for name in switches:
        if original[name] in ("true", "false"):
            original[name] = original[name] == "true"
        _require(type(original[name]) is bool and type(typed[name]) is bool)
    _require(typed.keys() == keys.union(switches) and typed == original)
    _require(all(isinstance(typed[key], str) for key in keys))
    return typed


def _resolve(inputs, smoke_key):
    # Use the execution resolver with only the selected inputs. In particular,
    # do not inherit credentials or a PARCHWELL_REPOSITORY override.
    if smoke_key is None:
        command = "resolve-dispatch"
        values = {"SCENARIO": inputs["scenario"], "RUN_KIND": inputs["run_kind"], "BATCH_ITEMS": inputs["items"]}
        values.update({key.upper(): str(inputs[key]).lower() for key in SWITCHES})
    else:
        command = "resolve-smoke"
        values = {"SMOKE_TARGET": smoke_key, "CONFIRM_SMOKE": "true"}
    with tempfile.TemporaryDirectory() as directory:
        output = Path(directory) / "selection"
        subprocess.run([sys.executable, "-I", PHASE / "phase.py", command, "--github-output", output],
                       env={"PARCHWELL_" + key: value for key, value in values.items()},
                       cwd=ROOT, capture_output=True, check=True)
        return dict(line.split("=", 1) for line in output.read_text(encoding="utf-8").splitlines())


def _check_dedicated(workflow, entry):
    # These jobs have literal settings instead of the generic resolver's outputs.
    try:
        text = (ROOT / ".github/workflows" / workflow).read_text(encoding="utf-8")
        smoke = text.split("\n  smoke:\n", 1)[1].split("\n  stop:\n", 1)[0]
        for field in ("scenario", "phase", "configuration", "purpose"):
            _require(re.findall(f"^      PARCHWELL_{field.upper()}: (.*)$", smoke, re.M) == [entry[field]])
        topic_flag = re.findall('^      TF_VAR_k03_producer_topic_enabled: "(.*)"$', smoke, re.M)
        _require(topic_flag == (["true"] if entry["infra_flags"]["k03_producer_topic_enabled"] else []))
        _require(entry["rehearsal_scenario"] is not None)
        _require(re.findall("^          PARCHWELL_SCENARIO: (.*)$", smoke, re.M) == [entry["rehearsal_scenario"]])
    except (IndexError, *INVALID):
        raise InvalidRegistry() from None


def route(env, workflow, issue, scenario, run_kind, target):
    data = registry()
    try:
        inputs = _inputs(env, workflow)
        _require(inputs["issue_number"] == str(issue))
        _require((scenario, run_kind, target) == (inputs.get("scenario"), inputs.get("run_kind"), inputs.get("target")))
        smoke_key = Path(workflow).stem if workflow in DEDICATED else target
        if workflow in DEDICATED:
            _check_dedicated(workflow, data["smokes"].get(smoke_key, {}))
        selected = _resolve(inputs, smoke_key)
        execution = selected["scenario"]
        if smoke_key is None:
            _require(execution == scenario)
            rehearsal = execution if data["scenarios"].get(execution, {}).get("rehearsal") else None
        else:
            _require(selected["target"] == smoke_key)
            rehearsal = selected["rehearsal_scenario"] or None
        return {
            "repository": env["GITHUB_REPOSITORY"], "workflow": workflow, "issue": issue,
            "inputs": inputs, "scenario": execution, "rehearsal_scenario": rehearsal,
            "source_commit": env["GITHUB_SHA"], "run_id": int(env["GITHUB_RUN_ID"]),
            "attempt": int(env["GITHUB_RUN_ATTEMPT"]),
        }
    except InvalidRegistry:
        raise
    except INVALID:
        raise ValueError("invalid_target") from None


def _read(path):
    _require(not path.is_symlink() and path.is_file())
    info = path.stat()
    _require(info.st_nlink == 1 and 1 <= info.st_size <= 65536)
    return path.read_bytes()


def _version_one(raw, keys):
    obj = loads(raw.decode("utf-8"))
    _require(isinstance(obj, dict) and obj.keys() == keys | {"schema_version"})
    _require(type(obj["schema_version"]) is int and obj["schema_version"] == 1)
    return obj


def _binding(raw, route_hash):
    binding = _version_one(raw, {"route_sha256", "report_sha256"})
    _require(binding["route_sha256"] == route_hash and SHA256.fullmatch(binding["report_sha256"]))
    return binding


def _report(raw, expected):
    report = _version_one(raw, {"scenario", "source_commit", "configurations", "result", "failure"})
    scenario = expected["rehearsal_scenario"]
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, stderr=subprocess.DEVNULL, text=True).strip()
    _require(report["source_commit"] == head == expected["source_commit"])
    _require(report["scenario"] == scenario and report["result"] == "pass" and report["failure"] is None)
    entry = registry()["scenarios"][scenario]
    configurations = report["configurations"]
    _require(isinstance(configurations, list) and len(configurations) == len(entry["phases"]) > 0)
    fields = {"verify_wait", "root_status", "consumer_status", "reasons"}
    for phase, item in zip(entry["phases"], configurations):
        _require(isinstance(item, dict) and item.keys() == fields | {"configuration", "outcome"})
        _require(item["configuration"] == phase and item["outcome"] == "counted")
        if entry["chart_kind"] == "producer-subject":
            _require(all(item[key] is None for key in fields))
        else:
            _require(type(item["verify_wait"]) is int and item["verify_wait"] == 0)
            _require(item["root_status"] == item["consumer_status"] == "complete_valid")
            _require(isinstance(item["reasons"], list) and all(isinstance(r, str) for r in item["reasons"]))


def qualification(env):
    if not env.get("QUALIFICATION"):
        raise ValueError("rehearsal_missing")
    try:
        job = loads(env["QUALIFICATION"])
        _require(isinstance(job, dict) and job.keys() == {"result", "outputs"} and job["result"] == "success")
        outputs = job["outputs"]
        allowed = {"checked_attempt", "required", "rehearsal_scenario", "route_sha256",
                   "grant_sha256", "binding_sha256", "artifact_id"}
        _require(isinstance(outputs, dict) and outputs.keys() <= allowed)
        _require(all(isinstance(value, str) for value in outputs.values()))
        return outputs
    except INVALID:
        raise ValueError("rehearsal_invalid") from None


def verify(expected, env, audit=None):
    if audit is None:
        audit = {}
    outputs = qualification(env)
    if not env.get("PROOF_DIR"):
        raise ValueError("rehearsal_missing")
    try:
        required = expected["rehearsal_scenario"] is not None
        _require(outputs["checked_attempt"] == str(expected["attempt"]))
        _require(outputs["required"] == str(required).lower())
        # The runner may omit a job output whose value is empty.
        _require(outputs.get("rehearsal_scenario", "") == (expected["rehearsal_scenario"] or ""))
        route_hash = digest(expected)
        _require(outputs["route_sha256"] == route_hash)
        directory = Path(env["PROOF_DIR"])
        _require(not directory.is_symlink())
        artifact, seal = outputs.get("artifact_id"), outputs.get("binding_sha256")
        if not required:
            _require(not artifact and not seal and (not directory.exists() or not any(directory.iterdir())))
            return "none", outputs
        if not artifact or not seal:
            raise FileNotFoundError()
        _require(POSITIVE.fullmatch(artifact))
        audit["artifact_id"] = artifact
        files = {p.name for p in directory.iterdir()}
        _require(files <= {REPORT, BINDING})
        if files != {REPORT, BINDING}:
            raise FileNotFoundError()
        raw = _read(directory / BINDING)
        audit["binding_sha256"] = hashlib.sha256(raw).hexdigest()
        _require(audit["binding_sha256"] == seal)
        binding = _binding(raw, route_hash)
        report = _read(directory / REPORT)
        audit["report_sha256"] = hashlib.sha256(report).hexdigest()
        _require(audit["report_sha256"] == binding["report_sha256"])
        _report(report, expected)
        return base64.b64encode(raw).decode("ascii"), outputs
    except FileNotFoundError:
        raise ValueError("rehearsal_missing") from None
    except INVALID:
        raise ValueError("rehearsal_invalid") from None


def seal(env):
    directory = Path(env["RUNNER_TEMP"]) / "rehearsal"
    _require(not directory.is_symlink() and SHA256.fullmatch(env["ROUTE_SHA256"]))
    raw = _encoded({"schema_version": 1, "route_sha256": env["ROUTE_SHA256"],
                    "report_sha256": hashlib.sha256(_read(directory / REPORT)).hexdigest()})
    with (directory / BINDING).open("xb") as stream:
        stream.write(raw)
    with Path(env["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as stream:
        print("binding_sha256=" + hashlib.sha256(raw).hexdigest(), file=stream)


def require_combined(env=None):
    """Reconstruct the route before the protected job starts its workload."""
    env = os.environ if env is None else env
    try:
        repo = runpy.run_path(str(ROOT / "scripts/repository-settings.py"))["read_settings"]()["repository"]
        _require(env["GITHUB_REPOSITORY"] == repo and env["GITHUB_REF"] == "refs/heads/main")
        _require(env["GITHUB_EVENT_NAME"] == "workflow_dispatch" and env["GITHUB_RUN_ATTEMPT"] == "1")
        _require(POSITIVE.fullmatch(env["GITHUB_RUN_ID"]) and POSITIVE.fullmatch(env["GITHUB_RUN_NUMBER"]))
        _require(re.fullmatch("[0-9a-f]{40}", env["GITHUB_SHA"]))
        workflow = env["GITHUB_WORKFLOW_REF"].removeprefix(f"{repo}/.github/workflows/").removesuffix("@refs/heads/main")
        _require(env["GITHUB_WORKFLOW_REF"] == f"{repo}/.github/workflows/{workflow}@refs/heads/main")
        inputs = _inputs(env, workflow)
        _require(POSITIVE.fullmatch(inputs["issue_number"]))
        expected = route(env, workflow, int(inputs["issue_number"]), inputs.get("scenario"),
                         inputs.get("run_kind"), inputs.get("target"))
        _require(env["QUALIFIED_ROUTE"] == digest(expected))
        rehearsal = expected["rehearsal_scenario"]
        _require(env["PARCHWELL_SCENARIO"] == (rehearsal or expected["scenario"]))
        proof = env["QUALIFIED_PROOF"]
        if rehearsal:
            raw = base64.b64decode(proof, validate=True)
            _require(len(raw) <= 65536 and base64.b64encode(raw).decode("ascii") == proof)
            _binding(raw, env["QUALIFIED_ROUTE"])
        else:
            _require(proof == "none")
    except INVALID:
        print("rehearsal_gate=fail")
        return 1
    print("rehearsal_gate=pass" if rehearsal else "rehearsal_gate=not_applicable")
    return 0


if __name__ == "__main__":
    try:
        _require(sys.argv[1:] == ["seal"])
        seal(os.environ)
    except INVALID:
        print("rehearsal_seal=fail", file=sys.stderr)
        sys.exit(1)
