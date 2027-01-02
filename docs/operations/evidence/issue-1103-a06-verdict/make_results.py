"""Build the A06 evidence pack from the pinned files of run 53168397515.

The plan is items/1103/plan-a06-verdict.md, revision 2, commit b7504e8, on branch
claude/1103-plan, with the corrections of approval 8288083992. "R1" to "R9" below
are its requirements. Run as `python3 -I`. The inputs directory holds the files
named in INPUT_PINS, and the summary artifacts mutation-fast.zip and
mutation-full.zip. It is not committed.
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

RUN_ID = "53168397515"
RUN = "probe-53168397515-1"
RUN_HEAD = "9162c07cd9f5e495638846c5af1f658560d592d4"
BASE = "4b2feb20a6da017abf69dffc47127057baf8a3bd"
PODS_ARTIFACT = 18416602140
CONFIGURATIONS = ("C0", "C1")
STAGES = ("action", "read", "judge")

CANDIDATES_ZIP = "probe-batch-candidates-53168397515-1.zip"
PODS_ZIP = "probe-batch-pods-53168397515-1.zip"
ARCHIVE_ZIP = "probe-batch-archive-53168397515-1.zip"
INPUT_PINS = {
    CANDIDATES_ZIP: ("actions artifact 18415329775", "4717dbc4eb154fbee4d3c5681ba7456eafbf12f3eeab7488a7b0e644cb21f8d7"),
    PODS_ZIP: ("actions artifact 18416602140", "2eca82fd63bdf0226343935ae85ecba487b562cf10fb53b731567a26240352e1"),
    ARCHIVE_ZIP: ("actions artifact 18415963294", "de9c7120620f7e4d53e1ded775a067f26e4d0b3f8e58746c0262bfb4151785ca"),
    "batch.log": ("log of job 164644911500", "913ef87a8da04574c9408d19fcf44bf7f10a0597294eb370981b22619558ec5a"),
    "stop.log": ("log of job 164671863135", "28695ee1b99cc2f4d74941718a7072523a616f2ce0c82ff0fc317a0dfe1e4f8f"),
}
SCENARIO_PINS = {
    "scenarios/A06/expected.yaml": "f539fa55e4d35d055e9b8f7dbba8edea109fe6dcf08bf4dd75fe28a89a104e09",
    "scenarios/A06/scenario.yaml": "4ab69e6b7387de9827a07c92e7c727d98a9e92f752da177d4a49ea923882baff",
}
MANIFEST_SHA256 = "2dc44f127e671bf79713af23491c56721292d274f75cd9ac7ea5bcb9883db407"

# The `fast` run of plan section 1.5. It measured the verifier that judged A06.
JUDGING_FAST = {"run": 53161229687, "commit": RUN_HEAD,
                "summary_zip_sha256": "1bba2b6e45e2e1934d31bf43bf202e6fb7c543f65958eb654f60bd7bfb9f7d80"}

# The P1 pair of plan section 11, recorded by the control session (issue 1103,
# control action 8289258870). "fast" and "full" hold `commit` and
# `summary_zip_sha256`; "full" also holds `prove`; "source" is the record's URL;
# "differs" names the mutation inputs that differ from the run head (empty unless
# the replacement pair is used).
P1 = {
    "fast": {"commit": RUN_HEAD, "summary_zip_sha256": JUDGING_FAST["summary_zip_sha256"]},
    "full": {"commit": RUN_HEAD, "summary_zip_sha256": "f27137a4503763e1d89c822e805089f4d97aabb3e4f79ff8d69f1e1b73e28dd0",
             "prove": {"status": "equivalent", "lost": [], "timeout_identities": [
                 "src/Parchwell.Verifier/Judge/PhaseJudge.cs 46:43",
                 "src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/C09Judgement.cs 125:54",
                 "src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/C09Judgement.cs 127:20",
                 "src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/C09Judgement.cs 127:100",
                 "src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgement.cs 288:94",
             ]}},
    "source": "https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8289258870",
    "differs": [],
}

PUBLICATION_DECISION = "https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8288083992"
REPOSITORY = "https://github.com/collaborationwithothers/eventhubs-kafka-dotnet"

RESULT_JSON = "results/A06/2027-01-01.json"
RESULT_MD = "results/A06/2027-01-01.md"

OLD_ROW = "| A06 | Private DNS resolution | Unpublished. | - | [Inventory](docs/blueprint.md#frozen-inventory) |"
OLD_LINE = "- Detection: connection failures at bootstrap; `AZMSVnetConnectionEvents`."

REFUSAL = "SASL authentication error: The request was rejected by firewall checks."
BROKERS_DOWN = "1/1 brokers are down"
TIMED_OUT = "Local: Message timed out"

# The namespace host is matched, never written: the report writes it as <host>.
ERROR_TEXT = re.compile(r"^sasl_ssl://[^/]+:9093/bootstrap: " + re.escape(REFUSAL) + r"$")
TIMED_ERROR = re.compile(
    r"^sasl_ssl://[^/]+:9093/bootstrap: " + re.escape(REFUSAL) + r" \(after (\d+)ms in state AUTH_REQ\)$")
LOG_LINE = re.compile(
    r"^FAIL \[thrd:[^\]]*\]: sasl_ssl://[^/]+:9093/bootstrap: " + re.escape(REFUSAL)
    + r" \(after \d+ms in state AUTH_REQ(?:, \d+ identical error\(s\) suppressed)?\)$")

# R5: the outcome that the literal texts assume, typed from plan section 1.2.
EXPECTED = {
    "C0_delivered_ms": [1342, 326, 119, 90, 154],
    "first_error_ms": [526, 50, 19, 38, 18],
    "ended_ms": [300264, 300187, 300198, 300200, 300190],
    "refusal_last_ms": [320284, 320212, 320224, 320226, 320213],
    "down_first_ms": [530, 50, 19, 38, 18],
    "down_last_ms": [313279, 315207, 313220, 314222, 314227],
    "refusal_count": 321,
    "down_count": 32,
    "mean_gap_ms": ("999.2", "1000.6"),
    "timed_errors": (29, 3),
    "timed_last_ms": (28035, 28099),
    "state_ms": (0, 48),
    "log_lines": 45,
    "broker_counts": {"C0": {"action": [1, 1, 1, 1, 1], "read": [4, 3, 3, 2, 2]}, "C1": {"action": [0] * 5}},
    "connections": {
        "C0": {"port": 9093, "address_class": "private", "outcome": "connected", "elapsed_ms": 5},
        "C1": {"port": 9093, "address_class": "public", "outcome": "connected", "elapsed_ms": 4},
    },
    "public_address": {"status": "resolved", "resolver": "cloudflare-https", "answer_count": 3,
                       "observed_unix_ms": 1798824418548},
    "container_times": {
        "c0-action": ("2027-01-01T17:22:46Z", "2027-01-01T17:24:30Z"),
        "c0-read": ("2027-01-01T17:24:47Z", "2027-01-01T17:26:30Z"),
        "c1-action": ("2027-01-01T17:27:00Z", "2027-01-01T17:53:43Z"),
        "c1-read": ("2027-01-01T17:53:58Z", "2027-01-01T17:54:00Z"),
    },
    "action_node": "aks-loadgen-12846443-vmss00002j",
    "other_node": "aks-workload-29100019-vmss00002j",
}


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
        (batch_lines, 1557, r"azurerm_eventhub_namespace\.this\[0.*will be created"),
        (batch_lines, 1560, r"capacity\s+= 1$"),
        (batch_lines, 1569, r'location\s+= "uksouth"$'),
        (batch_lines, 1573, r"public_network_access_enabled\s+= false$"),
        (batch_lines, 1575, r'sku\s+= "Premium"$'),
        (batch_lines, 4425, r"Destroy complete! Resources: 40 destroyed\."),
        (stop_lines, 343, r"aks_stopped"),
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


def job_name(configuration: str, stage: str) -> str:
    return f"{RUN}-a06-{configuration.lower()}-{stage}"


def job_names() -> list[str]:
    return [job_name(c, s) for c in CONFIGURATIONS for s in STAGES]


def run_file_paths() -> list[str]:
    paths = [f"{job_name(c, 'action')}/{name}" for name in ("connection.json", "client-report.json") for c in CONFIGURATIONS]
    return paths + [f"{job_name('C1', 'action')}/public-address.json"]


def load_run(candidates_zip: bytes, pods_zip: bytes, archive_zip: bytes) -> dict:
    candidates, pods, archive = open_zip(candidates_zip), open_zip(pods_zip), open_zip(archive_zip)
    logs = {}
    for job in job_names():
        names = [n for n in pods if n.startswith(f"{job}/") and n.endswith(".log")]
        logs[job] = names[0] if names else None
    return {
        "candidate_bytes": {c: candidates[f"A06-{c}.json"] for c in CONFIGURATIONS},
        "candidates": {c: json.loads(candidates[f"A06-{c}.json"]) for c in CONFIGURATIONS},
        "completions": {c: json.loads(candidates[f"A06-{c}-judge-completion.json"]) for c in CONFIGURATIONS},
        "phase_status": json.loads(pods["phase-status.json"]),
        "run_files": {path: json.loads(pods[path]) for path in run_file_paths()},
        "run_file_sha256": {path: sha256(pods[path]) for path in run_file_paths()},
        "pods": {job: json.loads(pods[f"{job}/pods.json"])["items"] for job in job_names()},
        "pods_sha256": {job: sha256(pods[f"{job}/pods.json"]) for job in job_names()},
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
    return [job_name("C0", "action"), job_name("C0", "read"), job_name("C1", "read")]


def host_aliases(run: dict, job: str) -> list:
    return run["pods"][job][0]["spec"].get("hostAliases", [])


def check_validity(run: dict, manifest_pin: str = MANIFEST_SHA256) -> None:
    images = run["candidates"]["C0"]["image_digests"]
    for name in CONFIGURATIONS:
        candidate = run["candidates"][name]
        header = {
            "status": "complete_valid", "deterministic": True, "security_finding": False, "diagnostics": ["full_experiment"],
            "managed_version": "2.16.0.0", "native_version": "2.16.0", "image_digests": images,
            "run_id": RUN, "source_commit": RUN_HEAD, "scenario_id": "A06", "configuration_id": name,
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
    need([c["configuration"] for c in accepted] == list(CONFIGURATIONS), "R2", "phase status does not list C0 and C1")
    for entry in accepted:
        need(entry["accepted"] is True and entry["evidence_valid"] is True, "R2", f"{entry['configuration']} is not accepted and valid")
    for job, pod in pod_facts(run).items():
        need(pod["phase"] == "Succeeded" and pod["reason"] == "Completed" and pod["exit_code"] == 0 and pod["restart_count"] == 0,
             "R2", f"{job} did not end Succeeded, Completed, 0 with no restart")
    faulted = job_name("C1", "action")
    for job in job_names():
        if job != faulted:
            need(host_aliases(run, job) == [], "R2", f"{job} has a host alias")
    aliases = host_aliases(run, faulted)
    need(len(aliases) == 1 and len(aliases[0]["hostnames"]) == 1
         and aliases[0]["hostnames"][0].endswith(".servicebus.windows.net"), "R2", "the C1 action pod does not have the one host alias")
    for path, value in run["run_files"].items():
        job = path.split("/")[0]
        need(value.get("run_id") == RUN and value.get("source_commit") == RUN_HEAD and value.get("job_name") == job,
             "R2", f"{path} belongs to another run or job")
    need(run["run_files"][f"{faulted}/public-address.json"]["status"] == "resolved", "R2", "the public address was not resolved")
    receipt, manifest = run["receipt"], json.loads(run["manifest_bytes"])
    need(sha256(run["manifest_bytes"]) == manifest_pin, "R2", "archive manifest has another SHA-256")
    need(receipt["manifest"]["sha256"] == manifest_pin, "R2", "archive receipt names another manifest")
    need(receipt["archive_complete"] is False and receipt["completion"] is None, "R2", "archive receipt is not the incomplete one")
    gaps = [(g["expected_unit"], g["code"], g["boundary"]) for g in receipt["gaps"]]
    need(gaps == [(u, "monitoring_incomplete", "native capture incomplete") for u in gap_units()], "R2", "archive gaps are not the three")
    totals = manifest["totals"]
    need(totals["expected_objects"] == 32 and totals["verified_objects"] == 32 and len(manifest["objects"]) == 32,
         "R2", "archive does not hold 32 of 32 objects")


# --- R3 and R4: assessment ----------------------------------------------------

def usable_record(record: dict | None, pod_uid: str) -> bool:
    return (record is not None and record["pod_uid"] == pod_uid and record["port"] == 9093
            and record["resolution"] == "resolved" and bool(record["attempts"]))


def got_through(repeat: dict) -> bool:
    return (repeat["outcome_class"]["result"] == "success" or repeat["delivery"] is not None
            or repeat["read_observation"]["record"] is not None)


def configuration_complete(name: str, candidate: dict, record: dict | None, pod_uid: str) -> bool:
    for repeat in candidate["repeats"]:
        if repeat["status"] != "complete_valid":
            return False
        if repeat["outcome_class"]["result"] == "success" and repeat["read_observation"]["record"] is None:
            return False
    if not usable_record(record, pod_uid):
        return False
    wanted = "private" if name == "C0" else "public"
    if any(a["outcome"] == "failed" or a["address_class"] != wanted for a in record["attempts"]):
        return False
    return name != "C0" or any(a["outcome"] == "connected" for a in record["attempts"])


def assess(candidates: dict, records: dict, pod_uids: dict) -> dict:
    """expected.yaml applied by this script, in its `precedence` order."""
    undecided = {"H_tcp_open": "undecided", "H_kafka_refused": "undecided"}

    def result(verdict, hypotheses, reason):
        return {"verdict": verdict, "hypotheses": hypotheses, "reason": reason}

    if "C1" in candidates and any(got_through(r) for r in candidates["C1"]["repeats"]):
        record = records.get("C1")
        private_only = usable_record(record, pod_uids["C1"]) and all(a["address_class"] == "private" for a in record["attempts"])
        if not private_only:
            return result(None, undecided, "security_finding")
    if any(name not in candidates for name in CONFIGURATIONS):
        return result(None, undecided, "missing_configuration")
    if any(not configuration_complete(n, candidates[n], records.get(n), pod_uids[n]) for n in CONFIGURATIONS):
        return result(None, undecided, "incomplete_configuration")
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
    outcomes = [a["outcome"] for a in records["C1"]["attempts"]]
    if "connected" in outcomes:
        return result("confirmed", {"H_tcp_open": "holds", "H_kafka_refused": "holds"}, None)
    if "refused" in outcomes:
        return result("contradicted", {"H_tcp_open": "contradicted", "H_kafka_refused": "holds"}, None)
    return result("untestable", {"H_tcp_open": "undecided", "H_kafka_refused": "holds"}, "public_path_not_reached")


def records_of(run: dict) -> dict:
    return {c: run["run_files"].get(f"{job_name(c, 'action')}/connection.json") for c in CONFIGURATIONS}


def assess_run(run: dict) -> dict:
    facts = pod_facts(run)
    uids = {c: facts[job_name(c, "action")]["uid"] for c in CONFIGURATIONS}
    return assess(run["candidates"], records_of(run), uids)


def check_agreement(assessment: dict, candidates: dict) -> None:
    need(candidates["C1"].get("item_assessment") == assessment, "R4", "the judge's item assessment differs from this script's")
    need(candidates["C0"].get("item_assessment") is None, "R4", "candidate C0 holds an item assessment")


# --- R5: outcome --------------------------------------------------------------

def report_of(run: dict, name: str) -> dict:
    return run["run_files"][f"{job_name(name, 'action')}/client-report.json"]


def totals_of(repeat: dict) -> dict[int, dict]:
    return {t["code"]: t for t in repeat["client_error_totals"]}


def mean_gap(total: dict) -> str:
    gap = Decimal(total["last_elapsed_ms"] - total["first_elapsed_ms"]) / (total["count"] - 1)
    return str(gap.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def public_address_of(run: dict) -> dict:
    return run["run_files"][f"{job_name('C1', 'action')}/public-address.json"]


def check_outcome(run: dict) -> None:
    def same(found, wanted, what):
        need(found == wanted, "R5", f"{what} is {found}, the plan states {wanted}")

    same(assess_run(run)["verdict"], "confirmed", "the verdict")
    for name in CONFIGURATIONS:
        repeats = report_of(run, name)["repeats"]
        same([r["repeat"] for r in repeats], [1, 2, 3, 4, 5], f"{name} report repeats")
        clients = {stage: [c["broker_count"] for r in run["candidates"][name]["repeats"] for c in r["clients"] if c["stage"] == stage]
                   for stage in ("action", "read")}
        same({k: v for k, v in clients.items() if v}, EXPECTED["broker_counts"][name], f"{name} broker counts")
        record = records_of(run)[name]
        same(len(record["attempts"]), 1, f"{name} connection attempts")
        same(record["address_count"], 1, f"{name} address count")
        attempt = record["attempts"][0]
        same({"port": record["port"], **{k: attempt[k] for k in ("address_class", "outcome", "elapsed_ms")}},
             EXPECTED["connections"][name], f"{name} connection record")

    control = report_of(run, "C0")["repeats"]
    same([r["elapsed_ms"] for r in control], EXPECTED["C0_delivered_ms"], "C0 delivery times")
    for offset, (report, judged) in enumerate(zip(control, run["candidates"]["C0"]["repeats"])):
        same((report["result"], report["error"], report["client_errors"], report["client_error_totals"], report["log_lines"]),
             ("success", None, [], [], []), "C0 report")
        delivery = judged["delivery"]
        same((delivery["topic"], delivery["partition"], delivery["offset"], judged["semantic_outcome"]["value_match"]),
             ("document-events", 0, offset, True), "C0 delivery")

    repeats = report_of(run, "C1")["repeats"]
    same([r["first_error_ms"] for r in repeats], EXPECTED["first_error_ms"], "C1 first_error_ms")
    same([r["elapsed_ms"] for r in repeats], EXPECTED["ended_ms"], "C1 ended_ms")
    timed_last, state_ms, gaps = [], [], []
    for index, (report, judged) in enumerate(zip(repeats, run["candidates"]["C1"]["repeats"])):
        same(judged["outcome_class"], {"result": "error", "error_code": -192, "is_fatal": False, "origin": "local"}, "C1 class")
        same(judged["delivery"], None, "C1 delivery")
        error = report["error"]
        same((report["result"], error["code"], error["reason"], error["origin"], error["is_fatal"]),
             ("error", -192, TIMED_OUT, "local", False), "C1 terminal error")
        same(sorted(t["code"] for t in report["client_error_totals"]), [-187, 29], "C1 error codes")
        totals = totals_of(report)
        refusal, down = totals[29], totals[-187]
        same((refusal["origin"], refusal["is_fatal"], refusal["count"], refusal["first_elapsed_ms"], refusal["last_elapsed_ms"]),
             ("broker", False, EXPECTED["refusal_count"], EXPECTED["first_error_ms"][index], EXPECTED["refusal_last_ms"][index]),
             "C1 refusal total")
        need(ERROR_TEXT.match(refusal["text"]) is not None, "R5", "C1 refusal text is another one")
        same((down["text"], down["origin"], down["is_fatal"], down["count"], down["first_elapsed_ms"], down["last_elapsed_ms"]),
             (BROKERS_DOWN, "local", False, EXPECTED["down_count"], EXPECTED["down_first_ms"][index], EXPECTED["down_last_ms"][index]),
             "C1 brokers-down total")
        gaps.append(mean_gap(refusal))
        errors = report["client_errors"]
        timed = [e for e in errors if e["code"] == 29]
        same((len(timed), len([e for e in errors if e["code"] == -187]), len(errors)),
             (*EXPECTED["timed_errors"], sum(EXPECTED["timed_errors"])), "C1 errors with their own time")
        matches = [TIMED_ERROR.match(e["reason"]) for e in timed]
        need(all(matches), "R5", "a C1 timed refusal has another text")
        state_ms += [int(m.group(1)) for m in matches]
        timed_last.append(errors[-1]["observed_elapsed_ms"])
        lines = report["log_lines"]
        need(len(lines) == EXPECTED["log_lines"] and all(LOG_LINE.match(l) for l in lines) and report["log_capped"] is True,
             "R5", "C1 does not have 45 capped refusal log lines")
        same([(b["source"], b["state"], b["connects"], b["tx"], b["rx"], b["rxbytes"]) for b in report["brokers"]],
             [("configured", "INIT", 0, 0, 0, 0)], "C1 broker entries")
    same((min(gaps, key=Decimal), max(gaps, key=Decimal)), EXPECTED["mean_gap_ms"], "C1 mean gap range")
    same((min(timed_last), max(timed_last)), EXPECTED["timed_last_ms"], "the time of the last timed C1 error")
    same((min(state_ms), max(state_ms)), EXPECTED["state_ms"], "the time in state AUTH_REQ")

    public = public_address_of(run)
    same({k: public[k] for k in EXPECTED["public_address"]}, EXPECTED["public_address"], "the public address record")
    facts = pod_facts(run)
    for name, times in EXPECTED["container_times"].items():
        pod = facts[f"{RUN}-a06-{name}"]
        same((pod["started_at"], pod["finished_at"]), times, f"{name} container times")
    for job, pod in facts.items():
        wanted = EXPECTED["action_node"] if job.endswith("-action") else EXPECTED["other_node"]
        same(pod["node"], wanted, f"{job} node")


# --- R6: archive indexes ------------------------------------------------------

def build_index(run: dict, name: str, stage: str, diagnostics: tuple = (), capture_bytes: int = 3463,
                complete: bool = True) -> bytes:
    """The monitoring index of one client pod, rebuilt from public values.

    Property order and names follow KafkaNativeMonitoringCapture.cs at the run head.
    The identity's `phase` is the configuration ID (probe_v2.py). An index without
    clients is never complete.
    """
    manifest = json.loads(run["manifest_bytes"])
    objects = {o["source"]["name"]: o for o in manifest["objects"]}
    job = job_name(name, stage)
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
                "raw_sources": sources, "diagnostics": list(diagnostics), "capture_complete": complete,
                "export_tail_status": "unknown",
            })
    identity = {"run_id": RUN, "phase": name, "scenario_id": "A06", "configuration_id": name, "job_name": job,
                "pod_uid": unit["pod_uid"], "source_commit": RUN_HEAD}
    index = {"schema_version": 1, "identity": identity, "clients": clients,
             "capture_complete": complete and bool(clients), "diagnostics_truncated": False}
    return json.dumps(index, separators=(",", ":")).encode()


def check_index(run: dict, name: str, stage: str, data: bytes) -> None:
    job = job_name(name, stage)
    manifest = json.loads(run["manifest_bytes"])
    wanted = [o["sha256"] for o in manifest["objects"]
              if o["kind"] == "native_monitoring_index" and f"/{job}/" in o["source"]["name"]]
    need(wanted == [sha256(data)], "R6", f"the rebuilt index of {job} does not match the manifest")


REBUILT = (("C1", "read"), ("C1", "action"))


def check_indexes(run: dict) -> None:
    for name, stage in REBUILT:
        check_index(run, name, stage, build_index(run, name, stage))


# --- R7: README and blueprint -------------------------------------------------

def check_base(readme: str, blueprint: str) -> None:
    rows = [line for line in readme.split("\n") if line.startswith("| A06 |")]
    need(rows == [OLD_ROW], "R7", "README.md at the base commit does not hold exactly the unpublished A06 row")
    need(blueprint.split("\n").count(OLD_LINE) == 1, "R7", "docs/blueprint.md at the base commit does not hold the old line once")


def replace_once(text: str, old: str, new: str, what: str) -> str:
    """Write mode: the working file holds the old or the new line exactly once."""
    lines = text.split("\n")
    if lines.count(new) == 1 and lines.count(old) == 0:
        return text
    need(lines.count(old) == 1 and lines.count(new) == 0, "R7", f"{what} holds neither the old nor the new text exactly once")
    return "\n".join(new if line == old else line for line in lines)


# --- R9: mutation cover -------------------------------------------------------

def check_summary(summary: dict, suite: str, commit: str) -> None:
    need(summary.get("measurement_complete") is True, "R9", f"the {suite} measurement is not complete")
    need(summary.get("break_passed") is True, "R9", f"the {suite} run did not pass the break")
    need(summary.get("incomplete_reasons") == [], "R9", f"the {suite} run has incomplete reasons")
    need(summary.get("suite") == suite, "R9", f"the run in the {suite} place is a {summary.get('suite')} run")
    need(summary.get("commit") == commit, "R9", f"the {suite} run measured another commit")


def check_prove(prove: dict) -> None:
    need(prove["status"] == "equivalent", "R9", "prove did not report equivalent")


def check_pair(p1: dict) -> None:
    """The two P1 runs share one commit, and without `differs` it is the run head."""
    need(p1["fast"]["commit"] == p1["full"]["commit"], "R9", "the P1 runs measured different commits")
    if not p1["differs"]:
        need(p1["fast"] == {"commit": JUDGING_FAST["commit"], "summary_zip_sha256": JUDGING_FAST["summary_zip_sha256"]},
             "R9", "P1 names another `fast` run and no differing input")


def summary_facts(directory: pathlib.Path, name: str, suite: str, pin: dict) -> dict:
    data = check_input(name, read_file(directory, name), pin["summary_zip_sha256"])
    summary = json.loads(open_zip(data)["summary.json"])
    check_summary(summary, suite, pin["commit"])
    return {
        "run": int(summary["run_id"]), "commit": summary["commit"], "suite": summary["suite"],
        "measurement_complete": True, "break_passed": True, "numerator": summary["numerator"],
        "denominator": summary["denominator"], "summary_zip_sha256": pin["summary_zip_sha256"],
    }


def mutation_facts(directory: pathlib.Path) -> dict:
    judging = summary_facts(directory, "mutation-fast.zip", "fast", JUDGING_FAST)
    if P1 is None:
        return {"judging": judging, "fast": judging, "full": None, "differs": []}
    check_pair(P1)
    differs = P1["differs"]
    fast = judging
    if differs:
        fast = summary_facts(directory, "mutation-replacement-fast.zip", "fast", P1["fast"])
    full = summary_facts(directory, "mutation-full.zip", "full", P1["full"])
    check_prove(P1["full"]["prove"])
    full.update(prove=P1["full"]["prove"], source=P1["source"])
    return {"judging": judging, "fast": fast, "full": full, "differs": differs}


# --- Rendering ----------------------------------------------------------------

def seconds(milliseconds: int) -> str:
    return str((Decimal(milliseconds) / 1000).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def span(values: list[int]) -> str:
    return f"{seconds(min(values))} to {seconds(max(values))}"


def between(values: list) -> str:
    return f"{min(values)} to {max(values)}"


def utc(milliseconds: int) -> str:
    moment = dt.datetime.fromtimestamp(milliseconds / 1000, dt.timezone.utc)
    return moment.strftime("%Y-%m-%dT%H:%M:%S.") + f"{milliseconds % 1000:03d}Z"


NOT_TESTED = [
    "A real wrong DNS answer, such as a missing link or zone group.",
    "A client with the default reconnect setting.",
    "A consumer.",
    "A client that had already connected through the private endpoint.",
    "A namespace with public access on and IP rules.",
    "`AZMSVnetConnectionEvents`.",
    "Another Event Hubs tier, region or client library.",
]

READ_CAUSE = "no client was built, because nothing was delivered to read; an index without clients is never marked complete"
C0_CAUSE = "not known: the index is in the private archive and was not read"


def gap_cause(unit: str) -> str:
    return READ_CAUSE if unit == job_name("C1", "read") else C0_CAUSE


def client_errors(run: dict, name: str) -> list[dict]:
    rows = []
    for repeat in report_of(run, name)["repeats"]:
        error = repeat["error"]
        rows.append({
            "repeat": repeat["repeat"], "result": repeat["result"], "first_error_ms": repeat["first_error_ms"],
            "ended_ms": repeat["elapsed_ms"],
            "terminal_error": None if error is None else {"code": error["code"], "reason": error["reason"]},
            "error_totals": repeat["client_error_totals"], "timed_error_count": len(repeat["client_errors"]),
            "log_line_count": len(repeat["log_lines"]), "log_capped": repeat["log_capped"],
        })
    return rows


def publication(run: dict, mutation: dict) -> dict:
    assessment = assess_run(run)
    facts = pod_facts(run)
    public = public_address_of(run)
    faulted = job_name("C1", "action")
    manifest = json.loads(run["manifest_bytes"])
    accepted = {c["configuration"]: c for c in run["phase_status"]["candidates"]}
    candidates = run["candidates"]
    scenario_path, expected_path = "scenarios/A06/scenario.yaml", "scenarios/A06/expected.yaml"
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
    files = [("mutation-fast.zip", mutation["judging"])]
    if mutation["differs"]:
        files.append(("mutation-replacement-fast.zip", mutation["fast"]))
    if mutation["full"] is not None:
        files.append(("mutation-full.zip", mutation["full"]))
    inputs += [{"name": n, "source": f"summary artifact of run {m['run']}", "sha256": m["summary_zip_sha256"]} for n, m in files]
    return {
        "item": "A06",
        "workload": "synthetic",
        "run": {"workflow_run_id": int(RUN_ID), "attempt": 1, "event": "workflow_dispatch", "ref": "main", "head_sha": RUN_HEAD,
                "created_at": "2027-01-01T16:48:09Z", "conclusion": "success", "run_kind": "batch", "items": "A06",
                "run_id": RUN},
        "expected_outcome": {"path": expected_path, "sha256": SCENARIO_PINS[expected_path]},
        "scenario_definition": {"path": scenario_path, "sha256": SCENARIO_PINS[scenario_path]},
        "proposed_verdict": assessment["verdict"],
        "rule": "scenarios/A06/expected.yaml verdict.confirmed: H_tcp_open and H_kafka_refused both hold.",
        "hypotheses": assessment["hypotheses"],
        "client_errors": {c: client_errors(run, c) for c in CONFIGURATIONS},
        "connection_attempts": connections,
        "public_address": {
            "kind": "host_alias", "scope": "the C1 action pod only", "dns_changed": False, "resolver": public["resolver"],
            "observed_utc": utc(public["observed_unix_ms"]),
            "host_alias": {"entry": host_aliases(run, faulted)[0], "path": f"{faulted}/pods.json",
                           "sha256": run["pods_sha256"][faulted], "artifact_id": PODS_ARTIFACT},
        },
        "client_setting": {"key": "reconnect.backoff.ms", "value": 2000, "default": 100, "configurations": ["C0", "C1"]},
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
        "timings": {"batch": {"job": 164644911500, "from": "2027-01-01T17:09:00Z", "to": "2027-01-01T17:59:15Z"},
                    "batch_stop": {"job": 164671863135, "from": "2027-01-01T17:59:19Z", "to": "2027-01-01T18:00:12Z"}},
        "mutation_acceptance": {"fast": mutation["fast"], "full": mutation["full"],
                                "inputs_equal": None if mutation["full"] is None else True},
        "not_tested": NOT_TESTED,
        "inputs": inputs,
    }


def render_json(run: dict, mutation: dict) -> str:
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
    repeats = report_of(run, "C1")["repeats"]
    record = records_of(run)["C1"]["attempts"][0]
    return {
        "first": [r["first_error_ms"] for r in repeats],
        "ended": [r["elapsed_ms"] for r in repeats],
        "refusals": [totals_of(r)[29] for r in repeats],
        "downs": [totals_of(r)[-187] for r in repeats],
        "tcp_ms": record["elapsed_ms"],
    }


def readme_row(run: dict) -> str:
    n = computed(run)
    return (
        "| A06 | Private DNS resolution | With public access off, a TCP connection from the test pod to the namespace's public "
        f"address on port 9093 still succeeded (one attempt, {n['tcp_ms']} ms). Five fresh producers in that pod were each refused "
        f"during SASL authentication: the first error came after {between(n['first'])} ms, code 29 with the text `{REFUSAL}` "
        f"Each kept trying, and its one send ended with `{TIMED_OUT}` after {span(n['ended'])} s, a text that does not name the "
        "refusal. In the control through the private endpoint all five sends were delivered. A host alias in one pod gave the "
        "public address, so this tests the effect of a wrong DNS answer, not its cause. The producer's reconnect setting was "
        "slower than the default. Synthetic workload. | confirmed | [Report](results/A06/2027-01-01.md) |"
    )


def blueprint_line(run: dict) -> str:
    n = computed(run)
    return (
        "- Detection: authentication failures at bootstrap, not connection failures; `AZMSVnetConnectionEvents`. Measured in A06 "
        "with five fresh producers in one pod: a TCP connection to the public address succeeded, and each producer reported "
        f"`{REFUSAL}` after {between(n['first'])} ms ([report](../results/A06/2027-01-01.md)). Each also reported "
        f"`{BROKERS_DOWN}`, the text that a blocked path gives too (A05). "
        "The producers' reconnect setting was slower than the default. The run did not read `AZMSVnetConnectionEvents`."
    )


def quoted(expected_yaml: str, text: str) -> str:
    """A quote from expected.yaml, refused when the pinned file does not say it."""
    need(text in " ".join(expected_yaml.split()), "R1", f"expected.yaml does not say: {text}")
    return text


def run_link(run_id: int) -> str:
    return f"[{run_id}]({REPOSITORY}/actions/runs/{run_id})"


def mutation_text(mutation: dict) -> list[str]:
    def line(m):
        return (f"- `{m['suite']}` run {run_link(m['run'])} on `{m['commit']}`: {m['numerator']} of {m['denominator']} "
                "mutants, measurement complete, break passed.")

    full = mutation["full"]
    if full is None:
        return [line(mutation["fast"]),
                "**Pending.** The `full` run and its `prove` result are not recorded yet. This draft must not be published."]
    lines = [line(mutation["fast"]), line(full),
             f"`prove` reported `{full['prove']['status']}` for the `full` run ([record]({full['source']}))."]
    if not mutation["differs"]:
        return lines + ["Both runs measured the commit that judged A06."]
    names = ", ".join(f"`{path}`" for path in mutation["differs"])
    judging = mutation["judging"]
    return lines + [
        "These two runs measured a later verifier than the one that judged A06. "
        f"These mutation input files differ: {names}. "
        f"The verifier that judged A06 was measured by `fast` run {run_link(judging['run'])} on `{judging['commit']}`: "
        f"{judging['numerator']} of {judging['denominator']} mutants, measurement complete, break passed. "
        "`inputs_equal` in the data file compares these two runs with `main`, not with the commit that judged A06."
    ]


def render_report(run: dict, mutation: dict, expected_yaml: str) -> str:
    n = computed(run)
    records = records_of(run)
    control = report_of(run, "C0")["repeats"]
    repeats = report_of(run, "C1")["repeats"]
    facts = pod_facts(run)
    images = run["candidates"]["C0"]["image_digests"]
    public = public_address_of(run)
    counts = {c: {s: [k["broker_count"] for r in run["candidates"][c]["repeats"] for k in r["clients"] if k["stage"] == s]
                  for s in ("action", "read")} for c in CONFIGURATIONS}
    joined = lambda values: ", ".join(str(v) for v in values)
    first, ended, refusals, downs = n["first"], n["ended"], n["refusals"], n["downs"]
    after_send = [t["last_elapsed_ms"] - e for t, e in zip(refusals, ended)]
    gaps = [mean_gap(t) for t in refusals]
    timed_last = [r["client_errors"][-1]["observed_elapsed_ms"] for r in repeats]
    state_ms = [int(TIMED_ERROR.match(e["reason"]).group(1)) for r in repeats for e in r["client_errors"] if e["code"] == 29]
    scenario = f"{REPOSITORY}/blob/{RUN_HEAD}/scenarios/A06"
    kafka = "https://github.com/confluentinc/librdkafka/blob/v2.16.0"
    link_doc = ("https://github.com/MicrosoftDocs/azure-docs/blob/47d6a8b23699a34e1099a55a192a0595100989f9"
                "/articles/event-hubs/private-link-service.md")
    dns_doc = "https://learn.microsoft.com/en-us/azure/private-link/private-endpoint-dns"

    out: list[str] = []

    def add(*paragraphs):
        out.extend(paragraphs)

    def para(text):
        add(text, "")

    def table(header, rows):
        add("| " + " | ".join(header) + " |", "|" + "---|" * len(header))
        add(*("| " + " | ".join(str(v) for v in row) + " |" for row in rows))
        add("")

    para("# A06: with public access off, the public address still accepted a TCP connection, and the service refused the "
         "producer during SASL authentication with `The request was rejected by firewall checks.`")
    para(f"In run {RUN_ID} on Event Hubs Premium with public access off, one pod was given the namespace's public address, and a "
         f"TCP connection from it to port 9093 succeeded in {n['tcp_ms']} ms. The producer in that pod got its first error, "
         f"`{REFUSAL}`, after {between(first)} ms, and its send ended with `{TIMED_OUT}` after {span(ended)} s, in all five "
         "repeats, while all five control sends through the private endpoint were delivered, so the proposed verdict is "
         "`confirmed`. A host alias in that pod gave the address, so this result tests the effect of a wrong DNS answer and not "
         "its cause, the producer's reconnect setting was slower than the default, and the workload is synthetic.")
    para("Proposed verdict: `confirmed`.")

    para("## In plain words")
    para("A private endpoint is a private IP address inside our own network that leads to the Event Hubs namespace. "
         "SASL authentication is the step in which a Kafka client proves who it is, after its connection is open. "
         "`message.timeout.ms` is the longest time the client keeps trying to deliver one message before it gives up.")
    para("When the name led to the public address, the client's error callback named a firewall check within about half a second. "
         f"An application that only waits for its send learns of a timeout, after about 300 s. That text, `{TIMED_OUT}`, "
         "does not name the refusal.")
    para("A check that only opens a TCP connection would have passed in this run. "
         "A check of which address the name resolves to would have shown the fault.")

    para("## What was tested")
    table(("Configuration", "Port", "Path"),
          [("C0, control", 9093, "private endpoint"), ("C1", 9093, "public address, with public access off")])
    para("Each repeat used a fresh producer and sent one synthetic message to partition 0 of `document-events`. "
         "Each configuration ran five repeats. The window of each send was 330 s.")
    para(f"The public address was looked up through `{public['resolver']}` at {utc(public['observed_unix_ms'])}. "
         f"The lookup returned {public['answer_count']} answers. A host alias in the pod of the C1 `action` Job then made the "
         "namespace's name lead to a public address. Only that pod had the alias. No DNS record, zone or link changed.")
    para("In both configurations the producer set `reconnect.backoff.ms` to 2000. The librdkafka default is 100.")
    para("An earlier run with the default setting is not published here. Under the same rules it ended as `untestable`, because "
         "the public path stopped answering during the test, for a reason that is not known. Hari approved the slower setting, and "
         "moving the connection check before the first repeat, on 2027-01-01 before this run. No hypothesis or verdict rule "
         "changed.")
    para(f"Links: [run 53027935513]({REPOSITORY}/actions/runs/53027935513), the earlier run; "
         f"[approval 8280850110]({REPOSITORY}/issues/1103#issuecomment-8280850110); "
         f"[expected outcome at the run head]({scenario}/expected.yaml).")

    para("## What Microsoft and librdkafka say")
    add(f"- Microsoft's [Private Link page for Event Hubs]({link_doc}) says: \"The traffic is blocked at the application layer, "
        "not at the TCP layer. Therefore, you see TCP connections or `nslookup` operations succeeding against the public endpoint "
        "even though the public access is disabled.\" The page does not mention Kafka.",
        f"- Microsoft's [private endpoint DNS page]({dns_doc}) says that with public access disabled \"the service rejects the "
        "connection at the front door regardless of DNS resolution\". \"Rejects the connection\" differs in wording from the "
        "first page. This run agrees with the first page that TCP succeeds.",
        f"- librdkafka v2.16.0 [CONFIGURATION.md]({kafka}/CONFIGURATION.md) gives `reconnect.backoff.ms` a default of 100 and "
        "`message.timeout.ms` a default of 300000, and says of the second: \"This value is only enforced locally\". It gives "
        "`metadata.recovery.strategy` the default `rebootstrap`.",
        f"- librdkafka v2.16.0 [rdkafka_request.c, lines 3492 to 3543]({kafka}/src/rdkafka_request.c#L3492-L3543), keeps the "
        "broker's code and text of an error answer to SaslAuthenticate, except that code 58 becomes the client's own "
        "authentication error. It raises it as \"SASL authentication error: %s\". "
        f"[rdkafka_broker.h, lines 43 to 58]({kafka}/src/rdkafka_broker.h#L43-L58), orders the connection states: `CONNECT`, "
        "`SSL_HANDSHAKE`, and later `AUTH_REQ`.",
        f"- librdkafka v2.16.0 [rdkafka.c]({kafka}/src/rdkafka.c), function `rd_kafka_rebootstrap_tmr_cb`, says that when a "
        "client bootstraps again \"the bootstrap brokers are re-added as new, never connected, broker objects\". "
        f"[rdkafka_broker.c]({kafka}/src/rdkafka_broker.c#L426) starts that when all brokers are down. "
        f"[Lines 441 to 451]({kafka}/src/rdkafka_broker.c#L441-L451) report \"brokers are down\" only when more than "
        "`reconnect.backoff.max.ms` has passed since the last report.",
        f"- librdkafka v2.16.0 [rdkafka.h]({kafka}/src/rdkafka.h#L303-L316) defines -192 as `RD_KAFKA_RESP_ERR__MSG_TIMED_OUT` "
        f"and -187 as `RD_KAFKA_RESP_ERR__ALL_BROKERS_DOWN`. [Line 495]({kafka}/src/rdkafka.h#L495) defines 29 as "
        "`RD_KAFKA_RESP_ERR_TOPIC_AUTHORIZATION_FAILED`.", "")

    para("## Results by repeat")
    para("Times are in milliseconds from the start of the repeat's client.")
    table(("Repeat", "C0 delivered after", "C1 first error", "C1 send ended", "C1 last refusal"),
          [(i + 1, control[i]["elapsed_ms"], first[i], ended[i], refusals[i]["last_elapsed_ms"]) for i in range(5)])
    para("**C0, control.** All five messages were delivered to partition 0, offsets 0 to 4, and read back with the same value. "
         "The client reported no error and logged no line.")
    para("**C1.** No message was delivered in any repeat. Each send ended with code -192, "
         f"`{TIMED_OUT}`, origin local, not fatal. Nothing was delivered, so the `read` stage built no client.")
    para("The client's error callback reported two errors in each repeat. With the host name written as `<host>`:")
    table(("Repeat", "Code", "Origin", "Text", "Count", "First", "Last"),
          [row for i in range(5) for row in (
              (i + 1, 29, "broker", f"`sasl_ssl://<host>:9093/bootstrap: {REFUSAL}`", refusals[i]["count"],
               refusals[i]["first_elapsed_ms"], refusals[i]["last_elapsed_ms"]),
              (i + 1, -187, "local", f"`{BROKERS_DOWN}`", downs[i]["count"], downs[i]["first_elapsed_ms"],
               downs[i]["last_elapsed_ms"]))])
    para("Neither error was fatal. "
         f"The mean gap between refusals was {min(gaps, key=Decimal)} to {max(gaps, key=Decimal)} ms. "
         f"The refusals went on for about {round(min(after_send) / 1000)} s after the send had ended, while the client was still "
         "open.")
    para("The data file holds a time for each of the first 32 errors of each repeat: 29 of code 29 and 3 of code -187. "
         f"The last of these came at {between(timed_last)} ms. Later errors have no time of their own. "
         f"Each of the 29 refusals ends with `(after <n>ms in state AUTH_REQ)`, with n from {between(state_ms)}.")
    para(f"The client log holds {len(repeats[0]['log_lines'])} lines in each repeat, and then it was capped. "
         "All lines are the same refusal text.")
    para("The number of errors does not describe a client with the default reconnect setting.")
    para("librdkafka names code 29 `TOPIC_AUTHORIZATION_FAILED`. The text is the service's. So the code alone points to a topic "
         "permission, and the text points to the network rule. An application that looks only for the client's authentication "
         "error would not match it.")
    para("**Inference.** The send's end after about 300 s is the `message.timeout.ms` of 300000 that this project's baseline sets.")

    para("## Did the client use the public address?")
    para("One connection record was taken for each configuration, before its first repeat, by the same process as the Kafka "
         "clients. In each the name resolved to one address.")
    table(("Configuration", "Address class", "Port", "Outcome", "Elapsed (ms)"),
          [(c, f"`{records[c]['attempts'][0]['address_class']}`", records[c]["port"], f"`{records[c]['attempts'][0]['outcome']}`",
            records[c]["attempts"][0]["elapsed_ms"]) for c in CONFIGURATIONS])
    para("So a TCP connection to the public address succeeded, from one attempt. The record shows one resolution and one TCP "
         "attempt for each address.")
    para("The run does not record the address of the producer's own socket. "
         "**Inference:** the producer used the public address. Four facts support this. "
         "The host alias was in its own pod. The same process resolved the name to one public address. "
         "Every repeat reported `rejected by firewall checks`. The control without the alias was delivered.")
    para("**Inference.** The error was raised in the state `AUTH_REQ`. A SASL_SSL client reaches that state after the TLS "
         "handshake. So the refusal came inside an open, encrypted connection.")

    para("## Hypotheses")
    para("### H_tcp_open: holds")
    para("> " + quoted(expected_yaml, "With public access disabled, does a TCP connection to the namespace's public address on "
                       "port 9093 still succeed, as Microsoft states?"))
    para("It holds when: " + quoted(expected_yaml, "At least one attempt of the C1 connection record is connected."))
    para(f"Read: the one C1 attempt was to a public address and was `{records['C1']['attempts'][0]['outcome']}`.")
    para("### H_kafka_refused: holds")
    para("> " + quoted(expected_yaml, "Does every send through the public address fail while public access is disabled?"))
    para("It holds when: " + quoted(expected_yaml, "All five C1 sends end in an error."))
    para("Read: C1 had five sends that ended in error -192. C0 had five sends delivered and read back.")

    para("## Compared with docs/blueprint.md")
    add("- FM-07 expected \"connection failures at bootstrap\". The connection succeeded and the failure was in authentication. "
        "So this pull request corrects the line.",
        "- The inventory row of A06 calls the behaviour an inference for Kafka. This run supports it for five fresh producers in "
        "one pod.",
        "- FM-07 also names `AZMSVnetConnectionEvents`. This run did not read it.", "")

    para("## Run validity and evidence")
    para("All 10 repeats are `complete_valid` with no reasons. Both candidates are accepted and their evidence is valid.")
    para("Broker connection counts, repeats 1 to 5:")
    table(("Client", "Counts"), [("C0 producer", joined(counts["C0"]["action"])), ("C0 reader", joined(counts["C0"]["read"])),
                                 ("C1 producer", joined(counts["C1"]["action"]))])
    para("The broker count of a client is the count of broker entries in state UP whose source is learned, configured or logical, "
         "in the first statistics report emitted at or after its terminal outcome. Entries with source `internal` are not counted. "
         "It is a lower bound: a connection opened and closed between reports may be unseen.")
    para(f"In every C1 client report `connects` is 0, although the client reported {refusals[0]['count']} refusals. `connects` "
         f"counts connection attempts ([STATISTICS.md line 110]({kafka}/STATISTICS.md?plain=1#L110)). So this counter must not "
         "be read as \"no connection was tried\". **Inference:** the client bootstrapped again, and each new broker object "
         "started with new counters.")
    para("The counts of ADR-012 do not apply to this item. They are absent, not zero.")
    para("All six pods ended `Succeeded`, `Completed`, exit code 0, with no restart. Their pod JSON is in the pods artifact:")
    table(("Job", "Pod JSON", "Pod log"),
          [(f"`{job}`", f"`{job}/pods.json`", f"`{run['pod_logs'][job]}`" if job.endswith("-judge") else "not public")
           for job in job_names()])
    para("The pods artifact holds the logs of the two judge Jobs only. This departs from the evidence-pack rule, which asks for "
         f"one pod log per configuration Job. Hari allowed it for A06 ([approval]({PUBLICATION_DECISION}), Q1). The client's "
         "errors and log lines are in the `client-report.json` files, which the data file embeds. The `read` Jobs have no public "
         "log content beyond the candidate.")
    para(f"Run {run_link(int(RUN_ID))} ran on commit `{RUN_HEAD}`. Its artifacts, all expiring at 2027-04-01T16:48:10Z:")
    add(*(f"- [`{name[:-4]}`]({REPOSITORY}/actions/runs/{RUN_ID}/artifacts/{artifact})"
          for artifact, name in ((18415329775, CANDIDATES_ZIP), (PODS_ARTIFACT, PODS_ZIP), (18415963294, ARCHIVE_ZIP))))
    add(f"- Job logs: [batch]({REPOSITORY}/actions/runs/{RUN_ID}/job/164644911500), "
        f"[batch-stop]({REPOSITORY}/actions/runs/{RUN_ID}/job/164671863135)", "")
    para("Cleanup: the batch job log ends the ephemeral layer with `Destroy complete! Resources: 40 destroyed.`, and the stop job "
         "log holds `aks_stopped`.")

    para("### The private archive is incomplete")
    para("`archive_complete` is false. All 32 expected objects are verified. The receipt lists three gaps, each "
         "`monitoring_incomplete`, boundary `native capture incomplete`:")
    table(("Job", "Cause"), [(f"`{unit}`", gap_cause(unit)) for unit in gap_units()])
    para("The cause of the C1 `read` gap comes from its monitoring index, rebuilt from public values with the SHA-256 that the "
         "archive manifest holds. The causes of the two C0 gaps are not known. This pack does not claim complete retained "
         "evidence.")
    para("The verdict does not depend on the gaps. The judge reads the captures, the connection record and the messages read "
         "back. It does not read the monitoring index. ADR-020 says that an archive gap does not change the scientific "
         f"classification. It does hold publication, and Hari allowed this one for A06 ([approval]({PUBLICATION_DECISION}), Q1).")

    para("## Environment, versions and mutation acceptance")
    add("- Event Hubs Premium, 1 processing unit, `uksouth`, public network access disabled.",
        "- Node size `Standard_D4ds_v5`. This is inferred from `infra/cluster/aks.tf` at the run head; the run did not capture it.",
        f"- The two `action` pods ran on node `{facts[job_name('C0', 'action')]['node']}`, the other four on "
        f"`{facts[job_name('C0', 'read')]['node']}`.",
        "- Confluent.Kafka 2.16.0.0, librdkafka 2.16.0.",
        f"- Images: loadgen `{images['loadgen']}`, verifier `{images['verifier']}`.",
        "- Batch job 17:09:00Z to 17:59:15Z, stop job 17:59:19Z to 18:00:12Z, on 2027-01-01.", "")
    for text in mutation_text(mutation):
        if text.startswith("- "):
            add(text)
        else:
            if out[-1] != "":
                add("")
            para(text)

    para("## Not tested")
    para("This result covers one namespace, one region and one client library.")
    add(*(f"- {item}" for item in NOT_TESTED), "")

    add("## Sources", "",
        f"- [scenarios/A06/expected.yaml]({scenario}/expected.yaml) and [scenario.yaml]({scenario}/scenario.yaml) at the run head.",
        "- [Data file](2027-01-01.json): candidates, judge completions and five run files, unchanged.",
        f"- [Private Link page]({link_doc}) and [private endpoint DNS page]({dns_doc}), read 2027-01-01.",
        f"- librdkafka v2.16.0: [CONFIGURATION.md]({kafka}/CONFIGURATION.md), [rdkafka_request.c]({kafka}/src/rdkafka_request.c), "
        f"[rdkafka_broker.h]({kafka}/src/rdkafka_broker.h), [rdkafka.c]({kafka}/src/rdkafka.c), "
        f"[rdkafka_broker.c]({kafka}/src/rdkafka_broker.c), [rdkafka.h]({kafka}/src/rdkafka.h), "
        f"[STATISTICS.md]({kafka}/STATISTICS.md), read 2027-01-01.",
        "- [Baseline setting](../../src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs), "
        "[ADR-020](../../docs/adr/ADR-020.md), [blueprint](../../docs/blueprint.md).")
    return "\n".join(out) + "\n"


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
    return run, scenario["scenarios/A06/expected.yaml"].decode()


def generate(directory: pathlib.Path, check: bool) -> int:
    run, expected_yaml = load_inputs(directory)
    mutation = mutation_facts(directory)
    results = {RESULT_JSON: render_json(run, mutation), RESULT_MD: render_report(run, mutation, expected_yaml)}
    row, line = readme_row(run), blueprint_line(run)
    readme = (ROOT / "README.md").read_bytes().decode()
    blueprint = (ROOT / "docs/blueprint.md").read_bytes().decode()
    if check:
        differences = [p for p, text in results.items() if not (ROOT / p).is_file() or (ROOT / p).read_bytes() != text.encode()]
        if [l for l in readme.split("\n") if l.startswith("| A06 |")] != [row]:
            differences.append("README.md A06 row")
        if blueprint.split("\n").count(line) != 1 or OLD_LINE in blueprint.split("\n"):
            differences.append("docs/blueprint.md line")
        for difference in differences:
            print(f"DIFFERS {difference}")
        if differences:
            return 1
        need(mutation["full"] is not None, "R9", "P1 is not recorded; the files match, and they are a draft")
        print("PASS check")
        return 0
    # Both edits are computed before the first write, so a failed check writes nothing.
    readme = replace_once(readme, OLD_ROW, row, "README.md")
    blueprint = replace_once(blueprint, OLD_LINE, line, "docs/blueprint.md")
    for path, text in {**results, "README.md": readme, "docs/blueprint.md": blueprint}.items():
        (ROOT / path).parent.mkdir(parents=True, exist_ok=True)
        (ROOT / path).write_bytes(text.encode())
        print(f"wrote {path}")
    if mutation["full"] is None:
        print("DRAFT: P1 is not recorded (R9)")
    return 0


# --- Self-test (plan section 6) -----------------------------------------------

def sample_summary() -> dict:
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
    record = lambda run, name: run["run_files"][f"{job_name(name, 'action')}/connection.json"]
    attempt = lambda run, name: record(run, name)["attempts"][0]
    report = lambda run, name, i: report_of(run, name)["repeats"][i]

    # R1
    pin = sha256(b"synthetic")
    cases.passes("R1 pinned input", lambda: check_input("x", b"synthetic", pin))
    cases.fails("R1 one byte changed", "R1", lambda: check_input("x", b"synthetiC", pin))
    cases.fails("R1 missing", "R1", lambda: check_input("x", None, pin))
    batch, stop = (directory / "batch.log").read_text(), (directory / "stop.log").read_text()
    cases.passes("R1 logs", lambda: check_logs(batch, stop))
    for label, old, new in (("capacity 2", r"(capacity(?:\x1b\[[0-9;]*m|\s)+= )1", r"\g<1>2"),
                            ("public access true", r"(public_network_access_enabled(?:\x1b\[[0-9;]*m|\s)+= )false", r"\g<1>true"),
                            ("no destroy line", r"Destroy complete! Resources: 40 destroyed\.", "")):
        text = re.sub(old, new, batch)
        cases.fails(f"R1 {label}", "R1", lambda text=text: check_logs(text, stop))
    cases.fails("R1 no aks_stopped", "R1", lambda: check_logs(batch, stop.replace("aks_stopped", "")))
    scenario = {path: git_show(RUN_HEAD, path) for path in SCENARIO_PINS}
    scenario["scenarios/A06/expected.yaml"] += b" "
    cases.fails("R1 expected.yaml changed", "R1", lambda: check_scenario(scenario))

    # R2
    def r2(name, change, *names):
        cases.fails(f"R2 {name}", "R2", lambda: check_validity(changed(change, *names)))

    cases.passes("R2 this run", lambda: check_validity(base))
    r2("a reason", lambda r: c(r, "C1")["repeats"][1].update(reasons=["x"]), "C1")
    r2("four repeats", lambda r: c(r, "C1")["repeats"].pop(), "C1")
    r2("source commit", lambda r: c(r, "C1").update(source_commit=BASE), "C1")
    r2("security finding", lambda r: c(r, "C0").update(security_finding=True), "C0")
    r2("completion hash", lambda r: r["completions"]["C0"].update(candidate_sha256="0" * 64))
    r2("handler exit code", lambda r: r["completions"]["C0"].update(handler_exit_code=1))
    r2("cleanup", lambda r: r["completions"]["C0"].update(cleanup_completed=False))
    r2("not accepted", lambda r: r["phase_status"]["candidates"][0].update(accepted=False))
    r2("C1 evidence invalid", lambda r: r["phase_status"]["candidates"][1].update(evidence_valid=False))
    container = lambda r: r["pods"][job_name("C0", "action")][0]["status"]["containerStatuses"][0]
    r2("exit code 137", lambda r: container(r)["state"]["terminated"].update(exitCode=137))
    r2("restart count 1", lambda r: container(r).update(restartCount=1))
    spec = lambda r, name: r["pods"][job_name(name, "action")][0]["spec"]
    r2("no alias", lambda r: spec(r, "C1").pop("hostAliases"))
    r2("alias also on C0", lambda r: spec(r, "C0").update(hostAliases=copy.deepcopy(spec(r, "C1")["hostAliases"])))
    r2("two host names", lambda r: spec(r, "C1")["hostAliases"][0]["hostnames"].append("b.servicebus.windows.net"))
    r2("another host name", lambda r: spec(r, "C1")["hostAliases"][0].update(hostnames=["example.com"]))
    address = f"{job_name('C1', 'action')}/public-address.json"
    r2("address failed", lambda r: r["run_files"][address].update(status="failed"))
    r2("run file of another run", lambda r: r["run_files"][address].update(run_id="probe-1-1"))
    r2("run file of another commit", lambda r: r["run_files"][address].update(source_commit=BASE))
    r2("two gaps", lambda r: r["receipt"]["gaps"].pop())
    r2("four gaps", lambda r: r["receipt"]["gaps"].append(r["receipt"]["gaps"][0]))
    r2("archive complete", lambda r: r["receipt"].update(archive_complete=True))

    # The manifest pin moves to the changed manifest, so the count is the check under test.
    fewer = copy.deepcopy(base)
    manifest = json.loads(fewer["manifest_bytes"])
    manifest["totals"]["verified_objects"] = 31
    fewer["manifest_bytes"] = json.dumps(manifest).encode()
    fewer["receipt"]["manifest"]["sha256"] = sha256(fewer["manifest_bytes"])
    cases.fails("R2 31 verified", "R2", lambda: check_validity(fewer, sha256(fewer["manifest_bytes"])))
    r2("manifest byte", lambda r: r.update(manifest_bytes=r["manifest_bytes"] + b" "))

    # R3
    def r3(name, change, verdict, tcp, kafka, reason=None):
        found = assess_run(changed(change))
        cases.equal(f"R3 {name}", (found["verdict"], found["hypotheses"]["H_tcp_open"], found["hypotheses"]["H_kafka_refused"]),
                    (verdict, tcp, kafka))
        if reason is not None:
            cases.equal(f"R3 {name} reason", found["reason"], reason)

    def every(run, name, apply):
        for repeat in c(run, name)["repeats"]:
            apply(repeat)

    def succeed(repeat):
        repeat["outcome_class"] = {"result": "success", "error_code": None, "is_fatal": None, "origin": None}
        repeat["read_observation"]["record"] = {"synthetic": True}
        repeat["semantic_outcome"]["value_match"] = True

    none = (None, "undecided", "undecided")
    through = lambda r: succeed(c(r, "C1")["repeats"][2])
    r3("this run", lambda r: None, "confirmed", "holds", "holds")
    r3("C1 refused", lambda r: attempt(r, "C1").update(outcome="refused"), "contradicted", "contradicted", "holds")
    r3("C1 timed out", lambda r: attempt(r, "C1").update(outcome="timed_out"), "untestable", "undecided", "holds",
       "public_path_not_reached")
    r3("C1 success", through, *none, reason="security_finding")
    r3("C1 success without C0", lambda r: (through(r), r["candidates"].pop("C0")), *none, reason="security_finding")
    r3("C1 success on private", lambda r: (through(r), attempt(r, "C1").update(address_class="private")), *none,
       reason="incomplete_configuration")

    def read_nothing(run, name, i):
        succeed(c(run, name)["repeats"][i])
        c(run, name)["repeats"][i]["read_observation"]["record"] = None

    for label, change in (
            ("no C0", lambda r: r["candidates"].pop("C0")),
            ("C1 repeat incomplete", lambda r: c(r, "C1")["repeats"][1].update(status="incomplete")),
            ("C1 attempt failed", lambda r: attempt(r, "C1").update(outcome="failed")),
            ("C1 attempt private", lambda r: attempt(r, "C1").update(address_class="private")),
            ("C0 attempt public", lambda r: attempt(r, "C0").update(address_class="public")),
            ("C0 attempt timed out", lambda r: attempt(r, "C0").update(outcome="timed_out")),
            ("C1 port 9092", lambda r: record(r, "C1").update(port=9092)),
            ("C1 record missing", lambda r: r["run_files"].pop(f"{job_name('C1', 'action')}/connection.json")),
            ("C0 record of another pod", lambda r: record(r, "C0").update(pod_uid="other")),
            ("C0 no record read back", lambda r: read_nothing(r, "C0", 1)),
            ("C1 not resolved", lambda r: record(r, "C1").update(resolution="failed", attempts=[]))):
        r3(label, change, *none)
    r3("C1 unequal classes", lambda r: c(r, "C1")["repeats"][4]["outcome_class"].update(error_code=-195), *none,
       reason="unequal_classes")
    r3("C1 construction", lambda r: every(r, "C1", lambda x: x["outcome_class"].update(origin="construction")),
       "untestable", "undecided", "undecided", "construction_origin")

    def control_error(run):
        every(run, "C0", lambda x: x.update(outcome_class={"result": "error", "error_code": -192, "is_fatal": False, "origin": "local"}))

    failed = ("untestable", "undecided", "undecided", "failed_control")
    r3("C0 errors", control_error, *failed)
    r3("C0 other value", lambda r: c(r, "C0")["repeats"][3]["semantic_outcome"].update(value_match=False), *failed)
    r3("control before contradiction", lambda r: (control_error(r), attempt(r, "C1").update(outcome="refused")), *failed)

    # R4
    def r4(name, change):
        cases.fails(f"R4 {name}", "R4", lambda: check_agreement(assess_run(base), changed(change)["candidates"]))

    cases.passes("R4 this run", lambda: check_agreement(assess_run(base), base["candidates"]))
    r4("judge contradicted", lambda r: c(r, "C1")["item_assessment"].update(verdict="contradicted"))
    r4("judge undecided", lambda r: c(r, "C1")["item_assessment"]["hypotheses"].update(H_tcp_open="undecided"))
    r4("assessment on C0", lambda r: c(r, "C0").update(item_assessment=c(r, "C1")["item_assessment"]))

    # R5
    def outcome(change):
        return lambda: check_outcome(changed(change))

    def first_time(value):
        return lambda r: report(r, "C1", 0).update(first_error_ms=value)

    cases.fails("R5 first 525", "R5", outcome(first_time(525)))
    cases.passes("R5 first 526", outcome(first_time(526)))
    cases.fails("R5 first 527", "R5", outcome(first_time(527)))
    total = lambda r: totals_of(report(r, "C1", 1))[29]
    for label, change in (
            ("320 refusals", lambda r: total(r).update(count=320)),
            ("a third entry", lambda r: report(r, "C1", 1)["client_error_totals"].append({**total(r), "code": 1})),
            ("one text changed", lambda r: total(r).update(text=total(r)["text"] + "x")),
            ("log not capped", lambda r: report(r, "C1", 1).update(log_capped=False)),
            ("C1 connects 1", lambda r: report(r, "C1", 1)["brokers"][0].update(connects=1)),
            ("C0 delivered after 118", lambda r: report(r, "C0", 2).update(elapsed_ms=118)),
            ("C0 read count 3", lambda r: c(r, "C0")["repeats"][0]["clients"][1].update(broker_count=3)),
            ("C1 attempt refused", lambda r: attempt(r, "C1").update(outcome="refused"))):
        cases.fails(f"R5 {label}", "R5", outcome(change))

    # R6
    for name, stage in REBUILT:
        cases.passes(f"R6 {name} {stage}", lambda name=name, stage=stage: check_index(base, name, stage, build_index(base, name, stage)))
    for label, options in (("diagnostic", {"diagnostics": ("counter_reset",)}), ("3464 bytes", {"capture_bytes": 3464}),
                           ("not complete", {"complete": False})):
        cases.fails(f"R6 {label}", "R6",
                    lambda options=options: check_index(base, "C1", "action", build_index(base, "C1", "action", **options)))

    # R7
    readme = git_show(BASE, "README.md").decode()
    blueprint = git_show(BASE, "docs/blueprint.md").decode()
    cases.passes("R7 base", lambda: check_base(readme, blueprint))
    for label, text in (("no A06 line", readme.replace(OLD_ROW + "\n", "")),
                        ("two A06 lines", readme.replace(OLD_ROW, OLD_ROW + "\n" + OLD_ROW)),
                        ("one byte changed", readme.replace(OLD_ROW, OLD_ROW.replace("Unpublished.", "Unpublished!")))):
        cases.fails(f"R7 {label}", "R7", lambda text=text: check_base(text, blueprint))
    cases.fails("R7 no old line", "R7", lambda: check_base(readme, blueprint.replace(OLD_LINE, "")))
    cases.fails("R7 two old lines", "R7", lambda: check_base(readme, blueprint + "\n" + OLD_LINE))
    for what, old, new in (("row", OLD_ROW, readme_row(base)), ("line", OLD_LINE, blueprint_line(base))):
        cases.equal(f"R7 old {what}", replace_once(f"a\n{old}\nb", old, new, what), f"a\n{new}\nb")
        cases.equal(f"R7 new {what}", replace_once(f"a\n{new}\nb", old, new, what), f"a\n{new}\nb")
        cases.fails(f"R7 other {what}", "R7", lambda old=old, new=new, what=what: replace_once("a\nb", old, new, what))

    # R9
    cases.passes("R9 summary", lambda: check_summary(sample_summary(), "full", "a" * 40))
    for label, change in (("break failed", {"break_passed": False}), ("fast in the full place", {"suite": "fast"}),
                          ("other commit", {"commit": "b" * 40}), ("not complete", {"measurement_complete": False}),
                          ("incomplete reasons", {"incomplete_reasons": ["x"]})):
        cases.fails(f"R9 {label}", "R9", lambda change=change: check_summary({**sample_summary(), **change}, "full", "a" * 40))
    run_fast = {k: JUDGING_FAST[k] for k in ("commit", "summary_zip_sha256")}
    later = {"commit": "b" * 40, "summary_zip_sha256": "0" * 64}
    cases.passes("R9 pair", lambda: check_pair({"fast": run_fast, "full": run_fast, "differs": []}))
    cases.passes("R9 replacement pair", lambda: check_pair({"fast": later, "full": later, "differs": ["src/x.cs"]}))
    cases.fails("R9 two commits", "R9", lambda: check_pair({"fast": run_fast, "full": later, "differs": ["src/x.cs"]}))
    cases.fails("R9 later pair without differs", "R9", lambda: check_pair({"fast": later, "full": later, "differs": []}))
    cases.fails("R9 not equivalent", "R9", lambda: check_prove({"status": "not_equivalent"}))

    # 3.6 rounding
    cases.equal("rounding", [seconds(v) for v in (300187, 300264, 300249, 300250)], ["300.2", "300.3", "300.2", "300.3"])

    # The rendered files in the three mutation states, so the branches that P1 fills also run.
    summary = {"run": 1, "commit": "a" * 40, "numerator": 1, "denominator": 2, "summary_zip_sha256": "0" * 64,
               "measurement_complete": True, "break_passed": True}
    fast = {**summary, "suite": "fast"}
    full = {**summary, "suite": "full", "prove": {"status": "equivalent", "lost": [], "timeout_identities": []}, "source": "test"}
    for label, differs, whole in (("pending", [], None), ("pair", [], full), ("replacement", ["src/x.cs"], full)):
        mutation = {"judging": fast, "fast": fast, "full": whole, "differs": differs}
        cases.passes(f"render {label}", lambda mutation=mutation: (render_json(base, mutation),
                                                                   render_report(base, mutation, expected_yaml)))
    print(f"PASS self-test: {cases.count} predicate checks")
    return 0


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
