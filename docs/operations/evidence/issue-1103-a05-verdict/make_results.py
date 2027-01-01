"""Build the A05 evidence pack from the pinned files of run 52947705609.

The plan is items/1103/plan-a05-verdict.md, revision 2, commit 1f2163c, on branch
claude/1103-plan. "R1" to "R9" below are its requirements. Run as `python3 -I`.
The inputs directory holds the files named in INPUT_PINS. It is not committed.
"""

from __future__ import annotations

import argparse
import copy
import datetime as dt
import hashlib
import io
import json
import pathlib
import re
import subprocess
import sys
import zipfile
from decimal import ROUND_HALF_UP, Decimal

ROOT = pathlib.Path(__file__).resolve().parents[4]

RUN_ID = "52947705609"
RUN = "probe-52947705609-1"
RUN_HEAD = "9dc28e553be36c8f218b8742608e7abb8c744851"
BASE = "725c4465ccb26c1048717d309377945e4ee66c67"
PODS_ARTIFACT = 18326759143
CONFIGURATIONS = ("C0", "C1", "C2")
PORTS = {"C0": 9093, "C1": 9093, "C2": 9092}

CANDIDATES_ZIP = "probe-batch-candidates-52947705609-1.zip"
PODS_ZIP = "probe-batch-pods-52947705609-1.zip"
ARCHIVE_ZIP = "probe-batch-archive-52947705609-1.zip"
INPUT_PINS = {
    CANDIDATES_ZIP: ("actions artifact 18326824146", "3f0226bdbaddb2b84345e26c63168994d3f392f9954baddc4908c995f0f1a166"),
    PODS_ZIP: ("actions artifact 18326759143", "d629642f3b4f2fd7ff5ae6b2f067df79d396d87406cfd78349af2a17370d6a55"),
    ARCHIVE_ZIP: ("actions artifact 18328316707", "d4efb874fe2bbed33720f2d4e0538291cc3d1ae8eb4c1266be95c9c215f29f1b"),
    "batch.log": ("log of job 163929491049", "e0f2868cd9f3da35481c949c0295a9d558b5f49edf2946893192d9f2fa78fa6d"),
    "stop.log": ("log of job 163975447137", "82bd4bb2cd859a597e715ef93b9d0e463fc6d6db0fe59aa8d454c5429001aeed"),
}
SCENARIO_PINS = {
    "scenarios/A05/expected.yaml": "783c10027ccb01e36f039f91fe06946d075262079a7ce2661f06d778ab9f8a40",
    "scenarios/A05/scenario.yaml": "e63eb3aaf69691bc089b7191f157315c07dbd5ffb8f781c99976aeac81e481b0",
}
MANIFEST_SHA256 = "ef459111a0bfd6bd19c1fb860c47ff4da952e0ad8c38fe2a9fe8a789419916ff"

# The P1 mutation runs of plan section 11, recorded by the control session
# (issue #1103, control action 8266274786). The inputs directory also holds
# mutation-fast.zip and mutation-full.zip, the summary artifacts of the two runs.
P1 = {
    "fast": {"commit": "693150850a454aab2585b3362f84f9e4f2c12c08",
             "summary_zip_sha256": "4252cc85049ffce8d4b87325cbd0120592b49cac07b3f97a641987745e9f8d35"},
    "full": {"commit": "f99bb8f1fbe351720942df7e3221b6f68dcecf18",
             "summary_zip_sha256": "80118023a263445c07d3754cff8ade4b31c99c22514ee1f628cdc5e22c79e2e1",
             "prove": {"status": "equivalent", "lost": [], "timeout_identities": [
                 "src/Parchwell.Verifier/Judge/PhaseJudge.cs 46:43",
                 "src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/C09Judgement.cs 125:54",
                 "src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/C09Judgement.cs 127:20",
                 "src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/C09Judgement.cs 127:100",
                 "src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgement.cs 288:94",
             ]}},
    "source": "https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8266274786",
}

PUBLICATION_DECISION = "https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8254085313"
REPOSITORY = "https://github.com/collaborationwithothers/eventhubs-kafka-dotnet"

RESULT_JSON = "results/A05/2026-12-31.json"
RESULT_MD = "results/A05/2026-12-31.md"

OLD_ROW = "| A05 | Kafka ports and network rules | Unpublished. | - | [Inventory](docs/blueprint.md#frozen-inventory) |"
OLD_SENTENCE = "No source documents a listener on 9092, the Apache Kafka plaintext default; that absence is inference until A05 confirms it."
NEW_SENTENCE = (
    "No source documents a listener on 9092, the Apache Kafka plaintext default. Measured in A05: nothing accepted a connection "
    "on 9092 at the namespace's private endpoint address, tried from one pod ([report](../results/A05/2026-12-31.md)); the public "
    "address was not tried."
)

BROKERS_DOWN = "1/1 brokers are down"
TIMED_OUT = "Local: Message timed out"

# R5: the outcome that the literal texts assume, typed from plan section 1.2.
EXPECTED = {
    "C0_delivered_ms": [1068, 271, 125, 180, 158],
    "first_error_ms": {"C1": [30497, 30052, 30048, 30050, 30043], "C2": [30472, 30055, 30045, 30051, 30050]},
    "ended_ms": {"C1": [300165, 300107, 300107, 300111, 300106], "C2": [300164, 300108, 300109, 300110, 300110]},
    "tenth_error_ms": {"C1": (303133, 303795), "C2": (303139, 303249)},
    "log_ms": {"C1": (30034, 30119), "C2": (30035, 30057)},
    "broker_counts": {"C0": {"action": [1, 1, 1, 1, 1], "read": [3, 2, 3, 3, 2]}, "C1": {"action": [0] * 5}, "C2": {"action": [0] * 5}},
    "connections": {
        "C0": {"port": 9093, "address_class": "private", "outcome": "connected", "elapsed_ms": 5},
        "C1": {"port": 9093, "address_class": "private", "outcome": "timed_out", "elapsed_ms": 10004},
        "C2": {"port": 9092, "address_class": "private", "outcome": "timed_out", "elapsed_ms": 10004},
    },
}

# The namespace host is matched, never written: the report writes it as <host>.
LOG_LINE = re.compile(
    r"^FAIL \[thrd:[^\]]*\]: sasl_ssl://[^/]+:(9093|9092)/bootstrap: "
    r"Connection setup timed out in state CONNECT \(after (\d+)ms in state CONNECT\)$"
)


class Failure(Exception):
    def __init__(self, check: str, reason: str):
        super().__init__(f"FAIL {check}: {reason}")


def need(condition: bool, check: str, reason: str) -> None:
    if not condition:
        raise Failure(check, reason)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def git_show(commit: str, path: str) -> bytes:
    done = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:{path}"], capture_output=True, check=False)
    need(done.returncode == 0, "R1", f"git show {commit}:{path} failed")
    return done.stdout


# --- R1: inputs ---------------------------------------------------------------

def check_input(name: str, data: bytes | None, pin: str) -> bytes:
    need(data is not None, "R1", f"{name} is missing")
    need(sha256(data) == pin, "R1", f"{name} has the wrong SHA-256")
    return data


def read_file(directory: pathlib.Path, name: str) -> bytes | None:
    path = directory / name
    return path.read_bytes() if path.is_file() else None


def check_logs(batch: str, stop: str) -> None:
    """The job log values of plan section 1.1, at the lines it names."""
    batch_lines = re.sub(r"\x1b\[[0-9;]*m", "", batch).split("\n")
    stop_lines = re.sub(r"\x1b\[[0-9;]*m", "", stop).split("\n")
    wanted = [
        (batch_lines, 1586, r"azurerm_eventhub_namespace\.this\[0.*will be created"),
        (batch_lines, 1589, r"capacity\s+= 1$"),
        (batch_lines, 1598, r'location\s+= "uksouth"$'),
        (batch_lines, 1602, r"public_network_access_enabled\s+= false$"),
        (batch_lines, 1604, r'sku\s+= "Premium"$'),
        (batch_lines, 4811, r"Destroy complete! Resources: 40 destroyed\."),
        (stop_lines, 342, r"aks_stopped"),
    ]
    for lines, number, pattern in wanted:
        line = lines[number - 1].rstrip() if number <= len(lines) else ""
        need(re.search(pattern, line) is not None, "R1", f"job log line {number} does not match {pattern}")


def check_scenario(files: dict[str, bytes]) -> None:
    for path, pin in SCENARIO_PINS.items():
        check_input(path, files.get(path), pin)


def open_zip(data: bytes) -> dict[str, bytes]:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        return {entry: archive.read(entry) for entry in archive.namelist()}


def run_file_paths() -> list[str]:
    paths = []
    for name in ("connection.json", "client-report.json"):
        paths += [f"{RUN}-a05-{c.lower()}-action/{name}" for c in CONFIGURATIONS]
    return paths + [f"{RUN}-a05-c1-action/network-policy.json"]


def job_names() -> list[str]:
    return [f"{RUN}-a05-{c.lower()}-{stage}" for c in CONFIGURATIONS for stage in ("action", "read", "judge")]


def load_run(candidates_zip: bytes, pods_zip: bytes, archive_zip: bytes) -> dict:
    candidates, pods, archive = open_zip(candidates_zip), open_zip(pods_zip), open_zip(archive_zip)
    logs = {}
    for job in job_names():
        names = [n for n in pods if n.startswith(f"{job}/") and n.endswith(".log")]
        logs[job] = names[0] if names else None
    return {
        "candidate_bytes": {c: candidates[f"A05-{c}.json"] for c in CONFIGURATIONS},
        "candidates": {c: json.loads(candidates[f"A05-{c}.json"]) for c in CONFIGURATIONS},
        "completions": {c: json.loads(candidates[f"A05-{c}-judge-completion.json"]) for c in CONFIGURATIONS},
        "phase_status": json.loads(pods["phase-status.json"]),
        "run_files": {path: json.loads(pods[path]) for path in run_file_paths()},
        "run_file_sha256": {path: sha256(pods[path]) for path in run_file_paths()},
        "pods": {job: json.loads(pods[f"{job}/pods.json"])["items"] for job in job_names()},
        "pod_logs": logs,
        "receipt": json.loads(archive["archive-receipt.json"]),
        "manifest_bytes": archive["archive-manifest.json"],
    }


# --- R2: validity -------------------------------------------------------------

def pod_facts(run: dict) -> dict[str, dict]:
    facts = {}
    for job, items in run["pods"].items():
        need(len(items) == 1, "R2", f"{job} does not have one pod")
        pod = items[0]
        statuses = pod["status"]["containerStatuses"]
        need(len(statuses) == 1, "R2", f"{job} does not have one container")
        end = statuses[0]["state"].get("terminated", {})
        facts[job] = {
            "uid": pod["metadata"]["uid"],
            "node": pod["spec"]["nodeName"],
            "phase": pod["status"]["phase"],
            "reason": end.get("reason"),
            "exit_code": end.get("exitCode"),
            "restart_count": statuses[0]["restartCount"],
            "started_at": end.get("startedAt"),
            "finished_at": end.get("finishedAt"),
        }
    return facts


def gap_units() -> list[str]:
    return [f"{RUN}-a05-{c.lower()}-{stage}" for c in CONFIGURATIONS for stage in ("action", "read")]


def check_validity(run: dict) -> None:
    images = run["candidates"]["C0"]["image_digests"]
    for name in CONFIGURATIONS:
        candidate = run["candidates"][name]
        header = {
            "status": "complete_valid", "deterministic": True, "security_finding": False, "diagnostics": ["full_experiment"],
            "managed_version": "2.16.0.0", "native_version": "2.16.0", "image_digests": images,
            "run_id": RUN, "source_commit": RUN_HEAD, "scenario_id": "A05", "configuration_id": name,
        }
        for key, value in header.items():
            need(candidate.get(key) == value, "R2", f"candidate {name} has another {key}")
        need([r["repeat"] for r in candidate["repeats"]] == [1, 2, 3, 4, 5], "R2", f"candidate {name} does not have repeats 1 to 5")
        for repeat in candidate["repeats"]:
            need(repeat["status"] == "complete_valid" and repeat["reasons"] == [], "R2",
                 f"{name} repeat {repeat['repeat']} is not complete_valid")
        completion = run["completions"][name]
        need(completion["candidate_sha256"] == sha256(run["candidate_bytes"][name]), "R2", f"completion {name} names another candidate")
        need(completion["handler_exit_code"] == 0 and completion["cleanup_completed"] is True, "R2", f"judge {name} did not complete")
    accepted = run["phase_status"]["candidates"]
    need([c["configuration"] for c in accepted] == list(CONFIGURATIONS), "R2", "phase status does not list C0, C1 and C2")
    for entry in accepted:
        need(entry["accepted"] is True and entry["evidence_valid"] is True, "R2", f"{entry['configuration']} is not accepted and valid")
    for job, pod in pod_facts(run).items():
        need(pod["phase"] == "Succeeded" and pod["reason"] == "Completed" and pod["exit_code"] == 0 and pod["restart_count"] == 0,
             "R2", f"{job} did not end Succeeded, Completed, 0 with no restart")
    for path, value in run["run_files"].items():
        job = path.split("/")[0]
        need(value.get("run_id") == RUN and value.get("source_commit") == RUN_HEAD and value.get("job_name") == job,
             "R2", f"{path} belongs to another run or job")
    policy = run["run_files"][f"{RUN}-a05-c1-action/network-policy.json"]
    need(policy["confirmed"] is True and policy["delete_confirmed"] is True, "R2", "network policy is not confirmed and deleted")
    receipt, manifest = run["receipt"], json.loads(run["manifest_bytes"])
    need(sha256(run["manifest_bytes"]) == MANIFEST_SHA256, "R2", "archive manifest has another SHA-256")
    need(receipt["manifest"]["sha256"] == MANIFEST_SHA256, "R2", "archive receipt names another manifest")
    need(receipt["archive_complete"] is False and receipt["completion"] is None, "R2", "archive receipt is not the incomplete one")
    gaps = [(g["expected_unit"], g["code"], g["boundary"]) for g in receipt["gaps"]]
    need(gaps == [(u, "monitoring_incomplete", "native capture incomplete") for u in gap_units()], "R2", "archive gaps are not the six")
    totals = manifest["totals"]
    need(totals["expected_objects"] == 50 and totals["verified_objects"] == 50 and len(manifest["objects"]) == 50,
         "R2", "archive does not hold 50 of 50 objects")


# --- R3 and R4: assessment ----------------------------------------------------

def configuration_complete(name: str, candidate: dict, record: dict | None, action_pod_uid: str) -> bool:
    for repeat in candidate["repeats"]:
        if repeat["status"] != "complete_valid":
            return False
        if repeat["outcome_class"]["result"] == "success" and repeat["read_observation"]["record"] is None:
            return False
    if record is None or record["pod_uid"] != action_pod_uid or record["port"] != PORTS[name]:
        return False
    attempts = record["attempts"]
    if record["resolution"] != "resolved" or not attempts:
        return False
    if any(a["outcome"] == "failed" or a["address_class"] != "private" for a in attempts):
        return False
    connected = any(a["outcome"] == "connected" for a in attempts)
    if name == "C0" and not connected:
        return False
    sent = any(r["outcome_class"]["result"] == "success" for r in candidate["repeats"])
    return not (name == "C1" and (connected or sent))


def assess(candidates: dict, records: dict, pod_uids: dict) -> dict:
    """expected.yaml applied by this script, in its `precedence` order."""
    undecided = {"H_blocked_path": "undecided", "H_port_9092": "undecided"}

    def result(verdict, hypotheses, reason):
        return {"verdict": verdict, "hypotheses": hypotheses, "reason": reason}

    if any(name not in candidates or not configuration_complete(name, candidates[name], records.get(name), pod_uids[name])
           for name in CONFIGURATIONS):
        return result(None, undecided, "missing_or_incomplete")
    classes = {}
    for name in CONFIGURATIONS:
        found = [r["outcome_class"] for r in candidates[name]["repeats"]]
        if len(found) != 5 or any(c != found[0] for c in found):
            return result(None, undecided, "unequal_classes")
        classes[name] = found[0]
    if any(c["origin"] == "construction" for c in classes.values()):
        return result("untestable", undecided, "construction_origin")
    if classes["C0"]["result"] != "success" or any(
            r["semantic_outcome"]["value_match"] is not True for r in candidates["C0"]["repeats"]):
        return result("untestable", undecided, "failed_control")
    if classes["C2"]["result"] == "success" or any(a["outcome"] == "connected" for a in records["C2"]["attempts"]):
        return result("contradicted", {"H_blocked_path": "holds", "H_port_9092": "contradicted"}, None)
    return result("confirmed", {"H_blocked_path": "holds", "H_port_9092": "holds"}, None)


def records_of(run: dict) -> dict:
    return {c: run["run_files"].get(f"{RUN}-a05-{c.lower()}-action/connection.json") for c in CONFIGURATIONS}


def uids_of(run: dict) -> dict:
    facts = pod_facts(run)
    return {c: facts[f"{RUN}-a05-{c.lower()}-action"]["uid"] for c in CONFIGURATIONS}


def assess_run(run: dict) -> dict:
    return assess(run["candidates"], records_of(run), uids_of(run))


def check_agreement(assessment: dict, candidates: dict) -> None:
    need(candidates["C2"].get("item_assessment") == assessment, "R4", "the judge's item assessment differs from this script's")
    for name in ("C0", "C1"):
        need(candidates[name].get("item_assessment") is None, "R4", f"candidate {name} holds an item assessment")


# --- R5: outcome --------------------------------------------------------------

def report_of(run: dict, name: str) -> dict:
    return run["run_files"][f"{RUN}-a05-{name.lower()}-action/client-report.json"]


def error_key(error: dict) -> tuple:
    return (error["code"], error["reason"], error["origin"], error["is_fatal"])


def check_outcome(run: dict) -> None:
    def same(found, wanted, what):
        need(found == wanted, "R5", f"{what} is {found}, the plan states {wanted}")

    same(assess_run(run)["verdict"], "confirmed", "the verdict")
    for name in CONFIGURATIONS:
        repeats = report_of(run, name)["repeats"]
        same([r["repeat"] for r in repeats], [1, 2, 3, 4, 5], f"{name} report repeats")
        candidate = run["candidates"][name]["repeats"]
        clients = {stage: [c["broker_count"] for r in candidate for c in r["clients"] if c["stage"] == stage]
                   for stage in ("action", "read")}
        same({k: v for k, v in clients.items() if v}, EXPECTED["broker_counts"][name], f"{name} broker counts")
        record = records_of(run)[name]
        same(len(record["attempts"]), 1, f"{name} connection attempts")
        attempt = record["attempts"][0]
        same({"port": record["port"], **{k: attempt[k] for k in ("address_class", "outcome", "elapsed_ms")}},
             EXPECTED["connections"][name], f"{name} connection record")
        same(record["address_count"], 1, f"{name} address count")

    control = report_of(run, "C0")["repeats"]
    same([r["elapsed_ms"] for r in control], EXPECTED["C0_delivered_ms"], "C0 delivery times")
    for offset, (report, judged) in enumerate(zip(control, run["candidates"]["C0"]["repeats"])):
        same((report["result"], report["error"], report["client_errors"], report["log_lines"]), ("success", None, [], []), "C0 report")
        delivery = judged["delivery"]
        same((delivery["topic"], delivery["partition"], delivery["offset"], judged["semantic_outcome"]["value_match"]),
             ("document-events", 0, offset, True), "C0 delivery")

    for name in ("C1", "C2"):
        repeats = report_of(run, name)["repeats"]
        same([r["first_error_ms"] for r in repeats], EXPECTED["first_error_ms"][name], f"{name} first_error_ms")
        same([r["elapsed_ms"] for r in repeats], EXPECTED["ended_ms"][name], f"{name} ended_ms")
        tenth, log_times = [], []
        for report, judged in zip(repeats, run["candidates"][name]["repeats"]):
            same(judged["outcome_class"], {"result": "error", "error_code": -192, "is_fatal": False, "origin": "local"}, f"{name} class")
            same(judged["delivery"], None, f"{name} delivery")
            same((report["result"], error_key(report["error"])), ("error", (-192, TIMED_OUT, "local", False)), f"{name} terminal error")
            errors = report["client_errors"]
            same([error_key(e) for e in errors], [(-187, BROKERS_DOWN, "local", False)] * 10, f"{name} client errors")
            same(errors[0]["observed_elapsed_ms"], report["first_error_ms"], f"{name} first client error")
            times = [e["observed_elapsed_ms"] for e in errors]
            need(times[8] < report["elapsed_ms"] < times[9], "R5", f"{name}: the tenth error is not the only one after the send ended")
            tenth.append(times[9])
            matches = [LOG_LINE.match(line) for line in report["log_lines"]]
            need(len(matches) == 10 and all(matches) and report["log_capped"] is False, "R5", f"{name} does not have ten known log lines")
            same({int(m.group(1)) for m in matches}, {PORTS[name]}, f"{name} log port")
            log_times += [int(m.group(2)) for m in matches]
            brokers = [(b["source"], b["state"], b["connects"], b["tx"], b["rxbytes"]) for b in report["brokers"]]
            same(brokers, [("configured", "CONNECT", 1, 0, 0)], f"{name} broker entries")
        same((min(tenth), max(tenth)), EXPECTED["tenth_error_ms"][name], f"{name} tenth error range")
        same((min(log_times), max(log_times)), EXPECTED["log_ms"][name], f"{name} log line range")


# --- R6: archive indexes ------------------------------------------------------

def build_index(run: dict, name: str, stage: str, diagnostic: str = "counter_reset", capture_bytes: int = 3469) -> bytes:
    """The monitoring index of one client pod, rebuilt from public values.

    Property order and names follow KafkaNativeMonitoringCapture.cs at the run head.
    The identity's `phase` is the configuration ID (probe_v2.py).
    """
    manifest = json.loads(run["manifest_bytes"])
    objects = {o["source"]["name"]: o for o in manifest["objects"]}
    job = f"{RUN}-a05-{name.lower()}-{stage}"
    unit = next(u for u in manifest["expected_units"] if u["job_name"] == job)
    prefix = f"{RUN}/{name}/{job}/{unit['pod_uid']}/native-monitoring"
    clients = []
    if stage == "action":
        for repeat in run["candidates"][name]["repeats"]:
            number = repeat["repeat"]
            client = repeat["clients"][0]
            reference = client["statistics_reference"]
            chunk = objects[f"{prefix}/raw-{number:06d}-0000000001.jsonl"]
            sources = [
                {"kind": "raw_chunk", "byte_length": chunk["bytes"], "sha256": chunk["sha256"], "report_ordinal": 1,
                 "row_count": 20, "capture_ordinal": 1, "source": chunk["source"]["name"]},
                {"kind": "existing_capture", "byte_length": capture_bytes, "sha256": reference["raw_sha256"],
                 "report_ordinal": reference["sequence"], "row_count": 1, "capture_ordinal": 21,
                 "source": f"runner/probe-v2/raw/{job}/{unit['pod_name']}.containers.loadgen.log"},
            ]
            clients.append({
                "ordinal": number, "role": "LoadGenProducer", "client_id": client["client_id"],
                "native_identity": f"{client['client_id']}#producer-{number}", "build_status": "built", "report_count": 21,
                "raw_sources": sources, "diagnostics": [diagnostic], "capture_complete": False, "export_tail_status": "unknown",
            })
    identity = {"run_id": RUN, "phase": name, "scenario_id": "A05", "configuration_id": name, "job_name": job,
                "pod_uid": unit["pod_uid"], "source_commit": RUN_HEAD}
    index = {"schema_version": 1, "identity": identity, "clients": clients, "capture_complete": False,
             "diagnostics_truncated": False}
    return json.dumps(index, separators=(",", ":")).encode()


def check_index(run: dict, name: str, stage: str, data: bytes) -> None:
    job = f"{RUN}-a05-{name.lower()}-{stage}"
    manifest = json.loads(run["manifest_bytes"])
    wanted = [o["sha256"] for o in manifest["objects"]
              if o["kind"] == "native_monitoring_index" and f"/{job}/" in o["source"]["name"]]
    need(wanted == [sha256(data)], "R6", f"the rebuilt index of {job} does not match the manifest")


REBUILT = (("C1", "read"), ("C2", "read"), ("C1", "action"), ("C2", "action"))


def check_indexes(run: dict) -> None:
    for name, stage in REBUILT:
        check_index(run, name, stage, build_index(run, name, stage))


# --- R7: README and blueprint -------------------------------------------------

def check_base(readme: str, blueprint: str) -> None:
    rows = [line for line in readme.split("\n") if line.startswith("| A05 |")]
    need(rows == [OLD_ROW], "R7", "README.md at the base commit does not hold exactly the unpublished A05 row")
    need(blueprint.count(OLD_SENTENCE) == 1, "R7", "docs/blueprint.md at the base commit does not hold the old sentence once")


def replace_once(text: str, old: str, new: str, what: str) -> str:
    """Write mode: the working file holds the old or the new text exactly once."""
    lines_old = old.startswith("| ")
    count = (lambda t: text.split("\n").count(t)) if lines_old else text.count
    if count(new) == 1 and count(old) == 0:
        return text
    need(count(old) == 1 and count(new) == 0, "R7", f"{what} holds neither the old nor the new text exactly once")
    return text.replace(old, new)


# --- R9: mutation cover -------------------------------------------------------

def check_summary(summary: dict, suite: str, commit: str) -> None:
    need(summary.get("measurement_complete") is True, "R9", f"the {suite} measurement is not complete")
    need(summary.get("break_passed") is True, "R9", f"the {suite} run did not pass the break")
    need(summary.get("incomplete_reasons") == [], "R9", f"the {suite} run has incomplete reasons")
    need(summary.get("suite") == suite, "R9", f"the run in the {suite} place is a {summary.get('suite')} run")
    need(summary.get("commit") == commit, "R9", f"the {suite} run measured another commit")


def mutation_facts(directory: pathlib.Path) -> dict | None:
    if P1 is None:
        return None
    facts = {}
    for suite in ("fast", "full"):
        name = f"mutation-{suite}.zip"
        data = check_input(name, read_file(directory, name), P1[suite]["summary_zip_sha256"])
        summary = json.loads(open_zip(data)["summary.json"])
        check_summary(summary, suite, P1[suite]["commit"])
        facts[suite] = {
            "run": int(summary["run_id"]), "commit": summary["commit"], "suite": summary["suite"],
            "measurement_complete": True, "break_passed": True, "numerator": summary["numerator"],
            "denominator": summary["denominator"], "summary_zip_sha256": P1[suite]["summary_zip_sha256"],
        }
    prove = P1["full"]["prove"]
    need(prove["status"] == "equivalent", "R9", "prove did not report equivalent")
    facts["full"].update(prove=prove, source=P1["source"])
    return facts


# --- Rendering ----------------------------------------------------------------

def seconds(milliseconds: int) -> str:
    return str((Decimal(milliseconds) / 1000).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def span(values: list[int]) -> str:
    return f"{seconds(min(values))} to {seconds(max(values))}"


def utc(milliseconds: int) -> str:
    moment = dt.datetime.fromtimestamp(milliseconds / 1000, dt.timezone.utc)
    return moment.strftime("%Y-%m-%dT%H:%M:%S.") + f"{milliseconds % 1000:03d}Z"


def moment_of(text: str) -> dt.datetime:
    return dt.datetime.fromisoformat(text.replace("Z", "+00:00"))


NOT_TESTED = [
    "An NSG or a firewall appliance.",
    "Port 9092 on the public address.",
    "A path that refuses connections instead of dropping them.",
    "A block that starts after the client has connected (K03's producer result covers a stall of that kind).",
    "A consumer.",
    "Other client timeouts.",
    "Another Event Hubs tier.",
]

GAP_CAUSES = {
    ("read", "C1"): "no client was built, because nothing was delivered to read; an index without clients is never marked complete",
    ("action", "C1"): "diagnostic counter_reset on all five clients: a statistics counter was lower in a later report; "
                      "all 21 reports of each client are archived",
    ("action", "C0"): "not known: the index is in the private archive and was not read",
}


def gap_cause(unit: str) -> str:
    configuration, stage = unit.split("-")[-2].upper(), unit.split("-")[-1]
    if configuration == "C0":
        return GAP_CAUSES[("action", "C0")]
    return GAP_CAUSES[(stage, "C1")]


def client_errors(run: dict, name: str) -> list[dict]:
    rows = []
    for repeat in report_of(run, name)["repeats"]:
        counts: dict[tuple, int] = {}
        for error in repeat["client_errors"]:
            key = (error["code"], error["reason"])
            counts[key] = counts.get(key, 0) + 1
        error = repeat["error"]
        rows.append({
            "repeat": repeat["repeat"], "result": repeat["result"], "first_error_ms": repeat["first_error_ms"],
            "ended_ms": repeat["elapsed_ms"],
            "terminal_error": None if error is None else {"code": error["code"], "reason": error["reason"]},
            "error_counts": [{"code": c, "reason": r, "count": n} for (c, r), n in counts.items()],
            "log_line_count": len(repeat["log_lines"]),
        })
    return rows


def publication(run: dict, mutation: dict | None) -> dict:
    assessment = assess_run(run)
    facts = pod_facts(run)
    policy = run["run_files"][f"{RUN}-a05-c1-action/network-policy.json"]
    manifest = json.loads(run["manifest_bytes"])
    accepted = {c["configuration"]: c for c in run["phase_status"]["candidates"]}
    candidates = run["candidates"]
    scenario_path, expected_path = "scenarios/A05/scenario.yaml", "scenarios/A05/expected.yaml"
    jobs = []
    for job in job_names():
        pod = facts[job]
        log = run["pod_logs"][job] if job.endswith("-judge") else None
        jobs.append({"job": job, "pod_json": f"{job}/pods.json", "phase": pod["phase"], "reason": pod["reason"],
                     "exit_code": pod["exit_code"], "restart_count": pod["restart_count"], "started_at": pod["started_at"],
                     "finished_at": pod["finished_at"], "pod_log": log})
    connections = {}
    for name in CONFIGURATIONS:
        record = records_of(run)[name]
        attempt = record["attempts"][0]
        connections[name] = {"port": record["port"], "address_class": attempt["address_class"], "outcome": attempt["outcome"],
                             "elapsed_ms": attempt["elapsed_ms"]}
    inputs = [{"name": n, "source": s, "sha256": h} for n, (s, h) in INPUT_PINS.items()]
    inputs += [{"name": p, "source": f"git show {RUN_HEAD}:{p}", "sha256": h} for p, h in SCENARIO_PINS.items()]
    if mutation is not None:
        inputs += [{"name": f"mutation-{s}.zip", "source": f"summary artifact of run {mutation[s]['run']}",
                    "sha256": mutation[s]["summary_zip_sha256"]} for s in ("fast", "full")]
    return {
        "item": "A05",
        "workload": "synthetic",
        "run": {"workflow_run_id": int(RUN_ID), "attempt": 1, "event": "workflow_dispatch", "ref": "main", "head_sha": RUN_HEAD,
                "created_at": "2026-12-31T10:25:19Z", "conclusion": "success", "run_kind": "batch", "items": "A05",
                "run_id": RUN},
        "expected_outcome": {"path": expected_path, "sha256": SCENARIO_PINS[expected_path]},
        "scenario_definition": {"path": scenario_path, "sha256": SCENARIO_PINS[scenario_path]},
        "proposed_verdict": assessment["verdict"],
        "rule": "scenarios/A05/expected.yaml verdict.confirmed: H_blocked_path and H_port_9092 both hold.",
        "hypotheses": assessment["hypotheses"],
        "client_errors": {c: client_errors(run, c) for c in CONFIGURATIONS},
        "connection_attempts": connections,
        "block": {"kind": "kubernetes_network_policy", "nsg_tested": False,
                  "scope": "the C1 action pod; all ports at the private endpoint address",
                  "applied_utc": utc(policy["applied_unix_ms"]), "deleted_utc": utc(policy["deleted_unix_ms"]),
                  "confirmed": policy["confirmed"], "delete_confirmed": policy["delete_confirmed"]},
        "broker_connection_counts": {
            c: [{"repeat": r["repeat"], "client_id": k["client_id"], "stage": k["stage"], "broker_count": k["broker_count"]}
                for r in candidates[c]["repeats"] for k in r["clients"]] for c in CONFIGURATIONS},
        "adr012_counts": "not_applicable",
        "validity": {
            "configurations": {
                c: {"status": candidates[c]["status"], "accepted": accepted[c]["accepted"],
                    "evidence_valid": accepted[c]["evidence_valid"],
                    "repeats": [{"repeat": r["repeat"], "status": r["status"], "reasons": r["reasons"]}
                                for r in candidates[c]["repeats"]]} for c in CONFIGURATIONS},
            "jobs": jobs,
        },
        "archive": {"archive_complete": run["receipt"]["archive_complete"], "gaps": run["receipt"]["gaps"],
                    "expected_objects": manifest["totals"]["expected_objects"],
                    "verified_objects": manifest["totals"]["verified_objects"],
                    "manifest_sha256": sha256(run["manifest_bytes"]),
                    "gap_causes": [{"unit": u, "cause": gap_cause(u)} for u in gap_units()],
                    "publication_decision": PUBLICATION_DECISION},
        "environment": {"namespace_sku": "Premium", "processing_units": 1, "region": "uksouth",
                        "public_network_access_enabled": False, "node_size": "Standard_D4ds_v5",
                        "node_size_source": "inferred from infra/cluster/aks.tf (the workload and loadgen pools) at the run head; "
                                            "not captured by the run",
                        "nodes": {job: facts[job]["node"] for job in job_names()}},
        "versions": {k: candidates["C0"][k] for k in ("managed_version", "native_version", "image_digests")},
        "timings": {"batch": {"job": 163929491049, "from": "2026-12-31T10:45:46Z", "to": "2026-12-31T12:06:27Z"},
                    "batch_stop": {"job": 163975447137, "from": "2026-12-31T12:06:32Z", "to": "2026-12-31T12:07:25Z"}},
        "mutation_acceptance": {"fast": mutation and mutation["fast"], "full": mutation and mutation["full"],
                                "inputs_equal": None if mutation is None else True, "order_decision": PUBLICATION_DECISION},
        "not_tested": NOT_TESTED,
        "inputs": inputs,
    }


def render_json(run: dict, mutation: dict | None) -> str:
    value = {
        "publication": publication(run, mutation),
        "candidates": run["candidates"],
        "judge_completions": run["completions"],
        "run_files": [{"path": p, "artifact_id": PODS_ARTIFACT, "sha256": run["run_file_sha256"][p], "content": run["run_files"][p]}
                      for p in run_file_paths()],
    }
    return json.dumps(value, indent=2, ensure_ascii=True) + "\n"


def computed(run: dict) -> dict:
    """The numbers that the literal texts and the report take from the run."""
    firsts = [r["first_error_ms"] for c in ("C1", "C2") for r in report_of(run, c)["repeats"]]
    ends = [r["elapsed_ms"] for c in ("C1", "C2") for r in report_of(run, c)["repeats"]]
    policy = run["run_files"][f"{RUN}-a05-c1-action/network-policy.json"]
    facts = pod_facts(run)
    c2_start = facts[f"{RUN}-a05-c2-action"]["started_at"]
    deleted = dt.datetime.fromtimestamp(policy["deleted_unix_ms"] / 1000, dt.timezone.utc)
    return {
        "first": span(firsts), "end": span(ends), "control_end": facts[f"{RUN}-a05-c0-read"]["finished_at"],
        "c2_start": c2_start, "c2_finish": facts[f"{RUN}-a05-c2-action"]["finished_at"],
        "applied": utc(policy["applied_unix_ms"]), "deleted": utc(policy["deleted_unix_ms"]),
        "gap": str(Decimal((moment_of(c2_start) - deleted).total_seconds()).quantize(Decimal("1"), rounding=ROUND_HALF_UP)),
    }


def readme_row(run: dict) -> str:
    n = computed(run)
    return (
        "| A05 | Kafka ports and network rules | A producer whose path to the private endpoint was blocked before it started got its "
        f"first error, `1/1 brokers are down`, after {n['first']} s, and each of its five sends ended with `Local: Message timed out` "
        f"after {n['end']} s. No error named the port or the block; only the client log said that the connection setup timed out. "
        "Nothing accepted a connection on port 9092 at the private endpoint address, tried from one pod, and that producer reported "
        "the same errors after the same times. In the control on port 9093 all five sends were delivered. A Kubernetes network "
        "policy made the block: no NSG was tested, and port 9092 was not tried on the public address. Synthetic workload. "
        "| confirmed | [Report](results/A05/2026-12-31.md) |"
    )


def quoted(expected_yaml: str, text: str) -> str:
    """A quote from expected.yaml, refused when the pinned file does not say it."""
    need(text in " ".join(expected_yaml.split()), "R1", f"expected.yaml does not say: {text}")
    return text


def mutation_text(mutation: dict | None) -> list[str]:
    before = [
        "When this publication was planned, the newest mutation run was "
        f"[52910890495]({REPOSITORY}/actions/runs/52910890495): suite `fast`, commit `93d8f8991c81c23e422a2157a6c55fc4186faaa5`, "
        "14165 of 17663 mutants, measurement complete and break passed.",
        "The verifier's mutation inputs were equal at the run head and at the commit this publication was planned on, "
        f"`{BASE}`. They differed from `93d8f899` in two files, both changed for D01. Every mutation target file was equal.",
        "Hari's answer to Q2: publish A05 after the A06 fix has merged, and let one `fast` run and one `full` run after that merge "
        f"serve A05 ([approval]({PUBLICATION_DECISION})). So these runs measure the verifier with the A06 change and one D01 change to "
        "a shared input, not the exact one that judged A05. The run above measured every judging file as it was then.",
        "For A05 only, the two runs may be on different commits when their mutation inputs are equal.",
    ]
    if mutation is None:
        return before + ["**Pending.** The two runs are not recorded yet. This draft must not be published."]
    fast, full = mutation["fast"], mutation["full"]
    lines = [
        f"- `{m['suite']}` run [{m['run']}]({REPOSITORY}/actions/runs/{m['run']}) on `{m['commit']}`: "
        f"{m['numerator']} of {m['denominator']} mutants, measurement complete, break passed." for m in (fast, full)
    ]
    return before + lines + [
        f"\n`prove` reported `{full['prove']['status']}` for the `full` run ([record]({full['source']})). "
        "Both runs have equal mutation inputs."
    ]


def render_report(run: dict, mutation: dict | None, expected_yaml: str) -> str:
    n = computed(run)
    records = records_of(run)
    control = report_of(run, "C0")["repeats"]
    first = {c: [r["first_error_ms"] for r in report_of(run, c)["repeats"]] for c in ("C1", "C2")}
    ended = {c: [r["elapsed_ms"] for r in report_of(run, c)["repeats"]] for c in ("C1", "C2")}
    tenth = {c: [r["client_errors"][9]["observed_elapsed_ms"] for r in report_of(run, c)["repeats"]] for c in ("C1", "C2")}
    logs = {c: [int(LOG_LINE.match(l).group(2)) for r in report_of(run, c)["repeats"] for l in r["log_lines"]] for c in ("C1", "C2")}
    facts = pod_facts(run)
    images = run["candidates"]["C0"]["image_digests"]
    counts = {c: {s: [k["broker_count"] for r in run["candidates"][c]["repeats"] for k in r["clients"] if k["stage"] == s]
                  for s in ("action", "read")} for c in CONFIGURATIONS}
    joined = lambda values: ", ".join(str(v) for v in values)
    scenario = f"{REPOSITORY}/blob/{RUN_HEAD}/scenarios/A05"
    kafka = "https://github.com/confluentinc/librdkafka/blob/v2.16.0"

    out: list[str] = []
    add = out.append
    add("# A05: a producer blocked from port 9093 reported `1/1 brokers are down` after about 30 s and failed its send after about "
        "300 s; nothing accepted a connection on port 9092 at the private endpoint")
    add("")
    add(f"In run {RUN_ID} on Event Hubs Premium, a producer whose path to the private endpoint was blocked before it started got its "
        f"first error, `1/1 brokers are down`, after {n['first']} s, and its send ended with `Local: Message timed out` after "
        f"{n['end']} s, in all five repeats. In a pod that the block did not select, nothing accepted a connection on port 9092 at "
        "the private endpoint address, and the producer that tried it reported the same errors after the same times, while all five "
        "control sends on port 9093 were delivered, so the proposed verdict is `confirmed`. A Kubernetes network policy on one pod "
        "made the block, so this result claims a blocked path only: no NSG was tested, although the inventory row names one, port "
        "9092 was not tried on the public address, and the workload is synthetic.")
    add("")
    add("Proposed verdict: `confirmed`.")
    add("")
    add("## In plain words")
    add("")
    add("Bootstrap is the first connection a Kafka client makes, to learn which brokers to talk to. "
        "A private endpoint is a private IP address inside our own network that leads to the Event Hubs namespace. "
        "`message.timeout.ms` is the longest time the client keeps trying to deliver one message before it gives up.")
    add("")
    add("With the path blocked, an application that waits for its send learns of the failure after about 300 s. "
        "The client's error callback speaks after about 30 s. "
        "Its text, `1/1 brokers are down`, names no port and no firewall. "
        "The client's log line is the nearest hint. It names the port and says that the connection setup timed out. "
        "It names no block and no firewall. "
        "In this run a producer that tried port 9092 showed the same picture.")
    add("")
    add("## What was tested")
    add("")
    add("| Configuration | Port | Path |")
    add("|---|---|---|")
    add("| C0, control | 9093 | private endpoint, open |")
    add("| C1 | 9093 | private endpoint, blocked before the client started |")
    add("| C2 | 9092 | private endpoint, not blocked by the policy |")
    add("")
    add("Each repeat used a fresh producer and sent one synthetic message to partition 0 of `document-events`. "
        "Each configuration ran five repeats. The window of each send was 330 s.")
    add("")
    add("The block was a Kubernetes network policy. It selected the pod of the C1 `action` Job only. "
        "It allowed all of that pod's egress except to the private endpoint address, so it blocked every port at that address, "
        f"not 9093 alone. It was applied at {n['applied']}, before the client started, and was confirmed. "
        f"It was deleted at {n['deleted']}, and the deletion was confirmed. "
        "Confirmed means that the read-back had the same name and `spec`. It does not show that the policy was in force.")
    add("")
    add(f"The [expected outcome]({scenario}/expected.yaml) was approved on 2026-12-30, before the run "
        f"([approval]({REPOSITORY}/issues/1103#issuecomment-8234385584)).")
    add("")
    add("## What Microsoft and librdkafka say")
    add("")
    add("- Microsoft's [Kafka troubleshooting guide](https://github.com/MicrosoftDocs/azure-docs/blob/47d6a8b23699a34e1099a55a192a0595100989f9"
        "/articles/event-hubs/apache-kafka-troubleshooting-guide.md) says: \"Make sure that port **9093** isn't blocked by your "
        "firewall.\" It does not say what a client reports, and does not name port 9092.")
    add(f"- librdkafka v2.16.0 [CONFIGURATION.md]({kafka}/CONFIGURATION.md) gives `socket.connection.setup.timeout.ms` a default of "
        "30000, \"Maximum time allowed for broker connection setup\". It gives `message.timeout.ms` a default of 300000, and says "
        "\"This value is only enforced locally\".")
    add(f"- librdkafka v2.16.0 [rdkafka_broker.c, lines 5081 to 5091]({kafka}/src/rdkafka_broker.c#L5081-L5091), fails a "
        "connection with \"Connection setup timed out\" when the setup limit passes. "
        f"[Lines 441 to 451]({kafka}/src/rdkafka_broker.c#L441-L451) raise \"brokers are down\" only when more than "
        "`reconnect.backoff.max.ms` has passed since the last one.")
    add(f"- librdkafka v2.16.0 [rdkafka.h]({kafka}/src/rdkafka.h#L303-L316) defines -192 as `RD_KAFKA_RESP_ERR__MSG_TIMED_OUT` "
        "and -187 as `RD_KAFKA_RESP_ERR__ALL_BROKERS_DOWN`.")
    add("- This repository's baseline sets `message.timeout.ms` to 300000. It does not set "
        "`socket.connection.setup.timeout.ms`.")
    add("")
    add("## Results by repeat")
    add("")
    add("Times are in milliseconds from the start of the repeat's client.")
    add("")
    add("| Repeat | C0 delivered after | C1 first error | C1 send ended | C2 first error | C2 send ended |")
    add("|---|---|---|---|---|---|")
    for i in range(5):
        add(f"| {i + 1} | {control[i]['elapsed_ms']} | {first['C1'][i]} | {ended['C1'][i]} | {first['C2'][i]} | {ended['C2'][i]} |")
    add("")
    add("**C0, control.** All five messages were delivered to partition 0, offsets 0 to 4, and read back with the same value. "
        "The client reported no error and logged no line.")
    add("")
    add("**C1 and C2.** No message was delivered in any of the ten repeats. In each repeat:")
    add("")
    add("- The send ended with code -192, `Local: Message timed out`, origin local, not fatal.")
    add("- The error callback reported code -187, `1/1 brokers are down`, origin local, not fatal, ten times. "
        "The first is the time to the first error. The tenth came after the send had ended, at "
        f"{min(tenth['C1'])} to {max(tenth['C1'])} ms (C1) and {min(tenth['C2'])} to {max(tenth['C2'])} ms (C2).")
    add("- The client logged ten lines. With the host name written as `<host>`, each C1 line reads "
        "`FAIL [thrd:sasl_ssl://<host>:9093/bo]: sasl_ssl://<host>:9093/bootstrap: Connection setup timed out in state CONNECT "
        "(after <n>ms in state CONNECT)`. Each C2 line reads the same with port 9092. "
        f"n was {min(logs['C1'])} to {max(logs['C1'])} in C1 and {min(logs['C2'])} to {max(logs['C2'])} in C2.")
    add("")
    add("**Inference.** The first error after about 30 s fits the client's limit for setting up a connection, whose default of "
        "30000 ms the run did not change. The log line supports this.")
    add("")
    add("**Inference.** The send's end after about 300 s is the `message.timeout.ms` of 300000 that this project's baseline sets.")
    add("")
    add("One connection record was taken for each configuration, after its five repeats, from the same pod. "
        "In all three the name resolved to one private address.")
    add("")
    add("| Configuration | Port | Outcome | Elapsed (ms) |")
    add("|---|---|---|---|")
    for name in CONFIGURATIONS:
        attempt = records[name]["attempts"][0]
        add(f"| {name} | {records[name]['port']} | `{attempt['outcome']}` | {attempt['elapsed_ms']} |")
    add("")
    add("## Port 9092")
    add("")
    add("Port 9092 was tried on the namespace's private endpoint address only, from one pod. "
        "The connection attempt timed out. It was not refused. "
        "A timeout and a refusal both mean that nothing accepted the connection. The run does not say why. "
        "The connection record tests TCP only. The producer tried SASL_SSL.")
    add("")
    add("**A limit that follows.** The last connection on port 9093 in this run belongs to the C0 `read` pod, which ended at "
        f"{n['control_end']}. Nothing in the run shows that port 9093 was open for the C2 pod while it tried 9092, from "
        f"{n['c2_start']} to {n['c2_finish']}. What the run shows is that the C1 policy was confirmed as deleted at {n['deleted']}, "
        f"{n['gap']} s before the C2 container started, and that it never selected the C2 pod.")
    add("")
    add("## Hypotheses")
    add("")
    add("### H_blocked_path: holds")
    add("")
    add("> " + quoted(expected_yaml, "When the path to the namespace's private endpoint is blocked before the client starts, does "
                      "every send on port 9093 fail?"))
    add("")
    add("It holds when: " + quoted(expected_yaml, "All five C0 sends succeed and are read back, and all five C1 sends end in an error."))
    add("")
    add("Read: C0 had five sends delivered and read back. C1 had five sends that ended in error -192. "
        "The expected outcome says this hypothesis is never contradicted: a C1 send that succeeded would make C1 incomplete.")
    add("")
    add("### H_port_9092: holds")
    add("")
    add("> " + quoted(expected_yaml, "Does nothing accept a TCP connection or a Kafka send on port 9092 at the namespace's private "
                      "endpoint address?"))
    add("")
    add("It holds when: " + quoted(expected_yaml, "All five C0 sends succeed and are read back, all five C2 sends end in an error, "
                                  "and no attempt of the C2 connection record is connected."))
    add("")
    add("Read: C0 had five sends delivered and read back. C2 had five sends that ended in error -192. "
        "The one C2 connection attempt `timed_out`.")
    add("")
    add("## Compared with docs/blueprint.md")
    add("")
    add("- The inventory row of A05 names an NSG. A Kubernetes network policy was used instead. No NSG was tested.")
    add("- Section 3, \"Private endpoints\", called the absence of a listener on 9092 an inference. The run agrees with it for the "
        "private endpoint address. It says nothing about the public address.")
    add("")
    add("## Run validity and evidence")
    add("")
    add("All 15 repeats are `complete_valid` with no reasons. All three candidates are accepted and their evidence is valid.")
    add("")
    add("Broker connection counts, repeats 1 to 5:")
    add("")
    add("| Client | Counts |")
    add("|---|---|")
    add(f"| C0 producer | {joined(counts['C0']['action'])} |")
    add(f"| C0 reader | {joined(counts['C0']['read'])} |")
    add(f"| C1 producer | {joined(counts['C1']['action'])} |")
    add(f"| C2 producer | {joined(counts['C2']['action'])} |")
    add("")
    add("The broker count of a client is the count of broker entries in state UP whose source is learned, configured or logical, in "
        "the first statistics report emitted at or after its terminal outcome. Entries with source `internal` are not counted. It is "
        "a lower bound: a connection opened and closed between reports may be unseen.")
    add("")
    add(f"In the client reports, `connects` counts connection attempts, failed ones included ([STATISTICS.md line 110]({kafka}"
        "/STATISTICS.md?plain=1#L110)). Its value 1 in C1 and C2 does not cover the whole repeat, because the client log has ten "
        "failed attempts.")
    add("")
    add("The counts of ADR-012 do not apply to this item. They are absent, not zero.")
    add("")
    add(f"All nine pods ended `Succeeded`, `Completed`, exit code 0, with no restart. Their pod JSON is in the pods artifact:")
    add("")
    add("| Job | Pod JSON | Pod log |")
    add("|---|---|---|")
    for job in job_names():
        log = f"`{run['pod_logs'][job]}`" if job.endswith("-judge") else "not public"
        add(f"| `{job}` | `{job}/pods.json` | {log} |")
    add("")
    add("The pods artifact holds the logs of the three judge Jobs only. This departs from the evidence-pack rule, which asks for one "
        f"pod log per configuration Job. Hari allowed it for A05 ([approval]({PUBLICATION_DECISION}), Q1). The client's errors and "
        "log lines are in the `client-report.json` files, which the data file embeds. The `read` Jobs have no public log content "
        "beyond the candidate.")
    add("")
    add(f"Run [{RUN_ID}]({REPOSITORY}/actions/runs/{RUN_ID}) ran on commit `{RUN_HEAD}`. Its artifacts, all expiring at "
        "2027-03-31T10:25:21Z:")
    add("")
    for artifact, name in ((18326824146, CANDIDATES_ZIP), (PODS_ARTIFACT, PODS_ZIP), (18328316707, ARCHIVE_ZIP)):
        add(f"- [`{name[:-4]}`]({REPOSITORY}/actions/runs/{RUN_ID}/artifacts/{artifact})")
    add(f"- Job logs: [batch]({REPOSITORY}/actions/runs/{RUN_ID}/job/163929491049), "
        f"[batch-stop]({REPOSITORY}/actions/runs/{RUN_ID}/job/163975447137)")
    add("")
    add("Cleanup: the batch job log ends the ephemeral layer with `Destroy complete! Resources: 40 destroyed.`, and the stop job log "
        "holds `aks_stopped`.")
    add("")
    add("### The private archive is incomplete")
    add("")
    add("`archive_complete` is false. All 50 expected objects are verified. The receipt lists six gaps, each "
        "`monitoring_incomplete`, boundary `native capture incomplete`:")
    add("")
    add("| Job | Cause |")
    add("|---|---|")
    for unit in gap_units():
        add(f"| `{unit}` | {gap_cause(unit)} |")
    add("")
    add("The four causes of C1 and C2 come from the four monitoring indexes, rebuilt from public values with the SHA-256 that the "
        "archive manifest holds. The causes of the two C0 gaps are not known. This pack does not claim complete retained evidence.")
    add("")
    add("The verdict does not depend on the gaps. The judge reads the captures, the connection record and the messages read back. "
        "It does not read the monitoring index. ADR-020 says that an archive gap does not change the scientific classification. "
        f"It does hold publication, and Hari allowed this one for A05 ([approval]({PUBLICATION_DECISION}), Q1).")
    add("")
    add("## Environment, versions and mutation acceptance")
    add("")
    add("- Event Hubs Premium, 1 processing unit, `uksouth`, public network access disabled.")
    add("- Node size `Standard_D4ds_v5`. This is inferred from `infra/cluster/aks.tf` at the run head; the run did not capture it.")
    add(f"- The three `action` pods ran on node `{facts[job_names()[0]]['node']}`, the other six on "
        f"`{facts[job_names()[1]]['node']}`.")
    add("- Confluent.Kafka 2.16.0.0, librdkafka 2.16.0.")
    add(f"- Images: loadgen `{images['loadgen']}`, verifier `{images['verifier']}`.")
    add("- Batch job 10:45:46Z to 12:06:27Z, stop job 12:06:32Z to 12:07:25Z, on 2026-12-31.")
    add("")
    out.extend(line for text in mutation_text(mutation) for line in ([text] if text.startswith("- ") else [text, ""]))
    add("## Not tested")
    add("")
    out.extend(f"- {item}" for item in NOT_TESTED)
    add("")
    add("## Sources")
    add("")
    add(f"- [scenarios/A05/expected.yaml]({scenario}/expected.yaml) and [scenario.yaml]({scenario}/scenario.yaml) at the run head.")
    add("- [Data file](2026-12-31.json): candidates, judge completions and seven run files, unchanged.")
    add("- [Microsoft troubleshooting guide](https://github.com/MicrosoftDocs/azure-docs/blob/47d6a8b23699a34e1099a55a192a0595100989f9"
        "/articles/event-hubs/apache-kafka-troubleshooting-guide.md), read 2026-12-31.")
    add(f"- librdkafka v2.16.0: [CONFIGURATION.md]({kafka}/CONFIGURATION.md), [rdkafka_broker.c]({kafka}/src/rdkafka_broker.c), "
        f"[rdkafka.h]({kafka}/src/rdkafka.h), [STATISTICS.md]({kafka}/STATISTICS.md), read 2026-12-31.")
    add("- [Baseline setting](../../src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs), "
        "[ADR-020](../../docs/adr/ADR-020.md), [blueprint](../../docs/blueprint.md).")
    return "\n".join(out) + "\n"


def blueprint_line(text: str) -> bool:
    return text.count(NEW_SENTENCE) == 1 and text.count(OLD_SENTENCE) == 0


# --- Modes --------------------------------------------------------------------

def load_inputs(directory: pathlib.Path) -> tuple[dict, str]:
    data = {name: check_input(name, read_file(directory, name), pin) for name, (_, pin) in INPUT_PINS.items()}
    check_logs(data["batch.log"].decode(), data["stop.log"].decode())
    scenario = {path: git_show(RUN_HEAD, path) for path in SCENARIO_PINS}
    check_scenario(scenario)
    run = load_run(data[CANDIDATES_ZIP], data[PODS_ZIP], data[ARCHIVE_ZIP])
    check_validity(run)
    check_agreement(assess_run(run), run["candidates"])
    check_outcome(run)
    check_indexes(run)
    check_base(git_show(BASE, "README.md").decode(), git_show(BASE, "docs/blueprint.md").decode())
    return run, scenario["scenarios/A05/expected.yaml"].decode()


def generate(directory: pathlib.Path, check: bool) -> int:
    run, expected_yaml = load_inputs(directory)
    mutation = mutation_facts(directory)
    results = {RESULT_JSON: render_json(run, mutation), RESULT_MD: render_report(run, mutation, expected_yaml)}
    row = readme_row(run)
    readme = (ROOT / "README.md").read_bytes().decode()
    blueprint = (ROOT / "docs/blueprint.md").read_bytes().decode()
    if check:
        differences = [p for p, text in results.items() if not (ROOT / p).is_file() or (ROOT / p).read_bytes() != text.encode()]
        if [line for line in readme.split("\n") if line.startswith("| A05 |")] != [row]:
            differences.append("README.md A05 row")
        if not blueprint_line(blueprint):
            differences.append("docs/blueprint.md sentence")
        for difference in differences:
            print(f"DIFFERS {difference}")
        if differences:
            return 1
        need(mutation is not None, "R9", "P1 is not recorded; the files match, and they are a draft that must not be published")
        print("PASS check")
        return 0
    # Both edits are computed before the first write, so a failed check writes nothing.
    readme = replace_once(readme, OLD_ROW, row, "README.md")
    blueprint = replace_once(blueprint, OLD_SENTENCE, NEW_SENTENCE, "docs/blueprint.md")
    for path, text in {**results, "README.md": readme, "docs/blueprint.md": blueprint}.items():
        (ROOT / path).parent.mkdir(parents=True, exist_ok=True)
        (ROOT / path).write_bytes(text.encode())
        print(f"wrote {path}")
    if mutation is None:
        print("DRAFT: P1 is not recorded (R9)")
    return 0


# --- Self-test (plan section 6) -----------------------------------------------

def sample_p1() -> dict:
    """A synthetic summary in the shape R9 reads. It is test data, not a run."""
    return {"measurement_complete": True, "break_passed": True, "incomplete_reasons": [], "suite": "full", "commit": "a" * 40}


class Cases:
    def __init__(self):
        self.count = 0

    def passes(self, name: str, action) -> None:
        self.count += 1
        try:
            action()
        except Exception as error:
            raise Failure("self-test", f"{name}: expected to pass, got {error}") from error

    def fails(self, name: str, check: str, action) -> None:
        self.count += 1
        try:
            action()
        except Failure as error:
            need(str(error).startswith(f"FAIL {check}:"), "self-test", f"{name}: failed another check: {error}")
            return
        raise Failure("self-test", f"{name}: expected to fail {check}")

    def equal(self, name: str, found, wanted) -> None:
        self.count += 1
        need(found == wanted, "self-test", f"{name}: got {found}, expected {wanted}")


def rehash(run: dict, name: str) -> None:
    """Keeps the completion naming the changed candidate, so that check hides nothing."""
    run["candidate_bytes"][name] = json.dumps(run["candidates"][name]).encode()
    run["completions"][name]["candidate_sha256"] = sha256(run["candidate_bytes"][name])


def self_test(directory: pathlib.Path | None) -> int:
    cases = Cases()
    need(directory is not None, "self-test", "--self-test needs --inputs, the cases start from this run's values")
    base, expected_yaml = load_inputs(directory)

    def changed(change, *names):
        run = copy.deepcopy(base)
        change(run)
        for name in names:
            rehash(run, name)
        return run

    c = lambda run, name: run["candidates"][name]
    record = lambda run, name: run["run_files"][f"{RUN}-a05-{name.lower()}-action/connection.json"]
    attempt = lambda run, name: record(run, name)["attempts"][0]

    # R1
    pin = sha256(b"synthetic")
    cases.passes("R1 pinned input", lambda: check_input("x", b"synthetic", pin))
    cases.fails("R1 one byte changed", "R1", lambda: check_input("x", b"synthetiC", pin))
    cases.fails("R1 missing", "R1", lambda: check_input("x", None, pin))
    batch, stop = (directory / "batch.log").read_text(), (directory / "stop.log").read_text()
    cases.passes("R1 logs", lambda: check_logs(batch, stop))
    for label, old, new in (("capacity 2", r"(capacity\s+= )1", r"\g<1>2"),
                            ("public access true", r"(public_network_access_enabled\s+= )false", r"\g<1>true"),
                            ("no destroy line", r"Destroy complete! Resources: 40 destroyed\.", "")):
        text = re.sub(old, new, batch)
        cases.fails(f"R1 {label}", "R1", lambda text=text: check_logs(text, stop))
    cases.fails("R1 no aks_stopped", "R1", lambda: check_logs(batch, stop.replace("aks_stopped", "")))
    scenario = {path: git_show(RUN_HEAD, path) for path in SCENARIO_PINS}
    scenario["scenarios/A05/expected.yaml"] += b" "
    cases.fails("R1 expected.yaml changed", "R1", lambda: check_scenario(scenario))

    # R2
    def r2(name, change, *names):
        cases.fails(f"R2 {name}", "R2", lambda: check_validity(changed(change, *names)))

    cases.passes("R2 this run", lambda: check_validity(base))
    r2("a reason", lambda r: c(r, "C1")["repeats"][1].update(reasons=["x"]), "C1")
    r2("four repeats", lambda r: c(r, "C1")["repeats"].pop(), "C1")
    r2("source commit", lambda r: c(r, "C1").update(source_commit=BASE), "C1")
    r2("completion hash", lambda r: r["completions"]["C0"].update(candidate_sha256="0" * 64))
    r2("handler exit code", lambda r: r["completions"]["C0"].update(handler_exit_code=1))
    r2("cleanup", lambda r: r["completions"]["C0"].update(cleanup_completed=False))
    r2("not accepted", lambda r: r["phase_status"]["candidates"][0].update(accepted=False))
    job = f"{RUN}-a05-c0-action"
    container = lambda r: r["pods"][job][0]["status"]["containerStatuses"][0]
    r2("exit code 137", lambda r: container(r)["state"]["terminated"].update(exitCode=137))
    r2("restart count 1", lambda r: container(r).update(restartCount=1))
    policy = f"{RUN}-a05-c1-action/network-policy.json"
    r2("delete not confirmed", lambda r: r["run_files"][policy].update(delete_confirmed=False))
    r2("policy not confirmed", lambda r: r["run_files"][policy].update(confirmed=False))
    r2("run file of another run", lambda r: r["run_files"][policy].update(run_id="probe-1-1"))
    r2("five gaps", lambda r: r["receipt"]["gaps"].pop())
    r2("seven gaps", lambda r: r["receipt"]["gaps"].append(r["receipt"]["gaps"][0]))

    def fewer(run):
        manifest = json.loads(run["manifest_bytes"])
        manifest["totals"]["verified_objects"] = 49
        run["manifest_bytes"] = json.dumps(manifest).encode()

    cases.fails("R2 49 verified", "R2", lambda: check_validity_with_manifest(changed(fewer)))
    r2("manifest byte", lambda r: r.update(manifest_bytes=r["manifest_bytes"] + b" "))

    # R3
    def r3(name, change, verdict, blocked, port):
        found = assess_run(changed(change))
        cases.equal(f"R3 {name}", (found["verdict"], found["hypotheses"]["H_blocked_path"], found["hypotheses"]["H_port_9092"]),
                    (verdict, blocked, port))

    none = (None, "undecided", "undecided")
    confirmed = ("confirmed", "holds", "holds")
    contradicted = ("contradicted", "holds", "contradicted")

    def every(run, name, apply):
        for repeat in c(run, name)["repeats"]:
            apply(repeat)

    def succeed(repeat):
        repeat["outcome_class"] = {"result": "success", "error_code": None, "is_fatal": None, "origin": None}
        repeat["read_observation"]["record"] = {"synthetic": True}
        repeat["semantic_outcome"]["value_match"] = True

    r3("this run", lambda r: None, *confirmed)
    r3("C2 refused", lambda r: attempt(r, "C2").update(outcome="refused"), *confirmed)
    r3("C2 connected", lambda r: attempt(r, "C2").update(outcome="connected"), *contradicted)
    r3("C2 sends succeed", lambda r: every(r, "C2", succeed), *contradicted)
    r3("no C2", lambda r: r["candidates"].pop("C2"), *none)
    r3("C1 repeat incomplete", lambda r: c(r, "C1")["repeats"][1].update(status="incomplete"), *none)
    r3("C1 connected", lambda r: attempt(r, "C1").update(outcome="connected"), *none)
    r3("C1 success", lambda r: succeed(c(r, "C1")["repeats"][2]), *none)
    r3("C0 timed out", lambda r: attempt(r, "C0").update(outcome="timed_out"), *none)
    r3("C0 failed", lambda r: attempt(r, "C0").update(outcome="failed"), *none)
    r3("C2 public", lambda r: attempt(r, "C2").update(address_class="public"), *none)
    r3("C2 port 9093", lambda r: record(r, "C2").update(port=9093), *none)
    r3("C2 record missing", lambda r: r["run_files"].pop(f"{RUN}-a05-c2-action/connection.json"), *none)
    r3("C0 record of another pod", lambda r: record(r, "C0").update(pod_uid="other"), *none)

    def other_code(run):
        c(run, "C2")["repeats"][4]["outcome_class"]["error_code"] = -195

    r3("unequal classes", other_code, *none)
    r3("unequal classes, connected", lambda r: (other_code(r), attempt(r, "C2").update(outcome="connected")), *none)

    construction = lambda repeat: repeat["outcome_class"].update(origin="construction")
    other_value = lambda r: c(r, "C0")["repeats"][3]["semantic_outcome"].update(value_match=False)

    def reason(name, change, wanted):
        found = assess_run(changed(change))
        cases.equal(f"R3 {name}", (found["verdict"], found["reason"]), ("untestable", wanted))

    reason("C2 construction", lambda r: every(r, "C2", construction), "construction_origin")
    reason("C1 construction before control",
           lambda r: (every(r, "C1", construction), other_value(r)), "construction_origin")

    def control_error(run):
        every(run, "C0", lambda x: x.update(outcome_class={"result": "error", "error_code": -192, "is_fatal": False, "origin": "local"}))

    reason("C0 errors", control_error, "failed_control")
    reason("C0 other value", other_value, "failed_control")
    reason("control before contradiction",
           lambda r: (other_value(r), attempt(r, "C2").update(outcome="connected")), "failed_control")

    # R4
    def r4(name, change, *names):
        cases.fails(f"R4 {name}", "R4",
                    lambda: check_agreement(assess_run(base), changed(change, *names)["candidates"]))

    cases.passes("R4 this run", lambda: check_agreement(assess_run(base), base["candidates"]))
    r4("judge contradicted", lambda r: c(r, "C2")["item_assessment"].update(verdict="contradicted"))
    r4("judge undecided", lambda r: c(r, "C2")["item_assessment"]["hypotheses"].update(H_port_9092="undecided"))
    r4("assessment on C0", lambda r: c(r, "C0").update(item_assessment=c(r, "C2")["item_assessment"]))

    # R5
    first_report = lambda r, name, i: r["run_files"][f"{RUN}-a05-{name.lower()}-action/client-report.json"]["repeats"][i]

    def first_time(run, value):
        repeat = first_report(run, "C1", 0)
        repeat["first_error_ms"] = value
        repeat["client_errors"][0]["observed_elapsed_ms"] = value

    cases.fails("R5 first 30496", "R5", lambda: check_outcome(changed(lambda r: first_time(r, 30496))))
    cases.passes("R5 first 30497", lambda: check_outcome(changed(lambda r: first_time(r, 30497))))
    cases.fails("R5 first 30498", "R5", lambda: check_outcome(changed(lambda r: first_time(r, 30498))))
    cases.fails("R5 nine errors", "R5", lambda: check_outcome(changed(lambda r: first_report(r, "C2", 1)["client_errors"].pop())))
    cases.fails("R5 text changed", "R5", lambda: check_outcome(changed(
        lambda r: first_report(r, "C2", 1)["client_errors"][3].update(reason="2/2 brokers are down"))))
    cases.fails("R5 C2 refused", "R5", lambda: check_outcome(changed(lambda r: attempt(r, "C2").update(outcome="refused"))))

    # R6
    for name, stage in REBUILT:
        cases.passes(f"R6 {name} {stage}", lambda name=name, stage=stage: check_index(base, name, stage, build_index(base, name, stage)))
    cases.fails("R6 other diagnostic", "R6", lambda: check_index(
        base, "C1", "action", build_index(base, "C1", "action", diagnostic="unknown_state")))
    cases.fails("R6 3470 bytes", "R6", lambda: check_index(base, "C1", "action", build_index(base, "C1", "action", capture_bytes=3470)))

    # R7
    readme = git_show(BASE, "README.md").decode()
    blueprint = git_show(BASE, "docs/blueprint.md").decode()
    cases.passes("R7 base", lambda: check_base(readme, blueprint))
    for label, text in (("no A05 line", readme.replace(OLD_ROW + "\n", "")),
                        ("two A05 lines", readme.replace(OLD_ROW, OLD_ROW + "\n" + OLD_ROW)),
                        ("one byte changed", readme.replace(OLD_ROW, OLD_ROW.replace("Unpublished.", "Unpublished!")))):
        cases.fails(f"R7 {label}", "R7", lambda text=text: check_base(text, blueprint))
    cases.fails("R7 no sentence", "R7", lambda: check_base(readme, blueprint.replace(OLD_SENTENCE, "")))
    cases.fails("R7 two sentences", "R7", lambda: check_base(readme, blueprint + OLD_SENTENCE))
    row = readme_row(base)
    for what, old, new in (("row", OLD_ROW, row), ("sentence", OLD_SENTENCE, NEW_SENTENCE)):
        cases.equal(f"R7 old {what}", replace_once(f"a\n{old}\nb", old, new, what), f"a\n{new}\nb")
        cases.equal(f"R7 new {what}", replace_once(f"a\n{new}\nb", old, new, what), f"a\n{new}\nb")
        cases.fails(f"R7 other {what}", "R7", lambda old=old, new=new, what=what: replace_once("a\nb", old, new, what))

    # R9
    cases.passes("R9 summary", lambda: check_summary(sample_p1(), "full", "a" * 40))
    for label, change in (("break failed", {"break_passed": False}), ("fast in the full place", {"suite": "fast"}),
                          ("other commit", {"commit": "b" * 40}), ("not complete", {"measurement_complete": False}),
                          ("incomplete reasons", {"incomplete_reasons": ["x"]})):
        cases.fails(f"R9 {label}", "R9", lambda change=change: check_summary({**sample_p1(), **change}, "full", "a" * 40))

    # 3.6 rounding
    cases.equal("rounding", [seconds(v) for v in (30043, 30497, 300106, 300165, 30049, 30050)],
                ["30.0", "30.5", "300.1", "300.2", "30.0", "30.1"])

    # The rendered files with and without P1, so the branch that P1 fills also runs.
    summary = {"run": 1, "commit": "a" * 40, "numerator": 1, "denominator": 2, "summary_zip_sha256": "0" * 64,
               "measurement_complete": True, "break_passed": True}
    mutation = {"fast": {**summary, "suite": "fast"},
                "full": {**summary, "suite": "full", "prove": {"status": "equivalent", "lost": [], "timeout_identities": []},
                         "source": "test"}}
    cases.passes("render with P1", lambda: (render_json(base, mutation), render_report(base, mutation, expected_yaml)))
    print(f"PASS self-test: {cases.count} predicate checks")
    return 0


def check_validity_with_manifest(run: dict) -> None:
    """R2 with the manifest pin moved to the changed manifest, so the count check is the one under test."""
    global MANIFEST_SHA256
    pinned = MANIFEST_SHA256
    MANIFEST_SHA256 = sha256(run["manifest_bytes"])
    run["receipt"]["manifest"]["sha256"] = MANIFEST_SHA256
    try:
        check_validity(run)
    finally:
        MANIFEST_SHA256 = pinned


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=pathlib.Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--self-test", action="store_true")
    arguments = parser.parse_args()
    try:
        if arguments.self_test:
            return self_test(arguments.inputs)
        need(arguments.inputs is not None, "R1", "--inputs is required")
        return generate(arguments.inputs, arguments.check)
    except Failure as failure:
        print(failure)
        return 1


if __name__ == "__main__":
    sys.exit(main())
