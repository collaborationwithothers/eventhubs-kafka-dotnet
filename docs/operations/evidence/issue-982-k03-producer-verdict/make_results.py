#!/usr/bin/env python3
"""Writes the K03-producer evidence pack and proposed verdict for scenario.yml run 51756467980.

Run it with `python3 -I`. The inputs are the six artifact ZIPs and two job logs of the run and the summary ZIPs of the
two C5 mutation runs of the publication gates, all downloaded to one directory outside the repository (INPUTS names
the files).

  make_results.py --inputs DIR               check everything, write results/K03/2026-12-25.json and .md and
                                             README.md line 81, and print the README row
  make_results.py --inputs DIR --check       re-render and require equality with the committed files
  make_results.py --self-test                check the rule predicates at, below and above each boundary

Every measured number in the files is computed here from the pinned inputs and the rules of
scenarios/K03-producer/expected.yaml. Typed values are not guarded by --check: the job windows, the artifact expiry,
the rehearsal records, the cited source line numbers, the `prove` result and the mutation relevance result. Each is
recorded in receipt.md. A failure prints `FAIL <check>: <reason>` and exits 1. The generator reads no network and
holds no secret.
"""

import argparse
import copy
import hashlib
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

ROOT = pathlib.Path(__file__).resolve().parents[4]
REPO = "https://github.com/collaborationwithothers/eventhubs-kafka-dotnet"
RUN_NUM = 51756467980
RUN_URL = f"{REPO}/actions/runs/{RUN_NUM}"
RUN_ID = "k03-producer-51756467980-1"
SCENARIO = "K03-producer"
HEAD = "01ca65234c1ca382a90d2cb6847747c227fd71ec"
BASE = "5380f4807ee812489288b753706f4fd773bd42ed"
RUN_CREATED = "2026-12-25T08:37:03Z"
REPORT_DATE = "2026-12-25"
OUT_JSON = f"results/K03/{REPORT_DATE}.json"
OUT_MD = f"results/K03/{REPORT_DATE}.md"
ISSUE = f"{REPO}/issues/982#issuecomment-"
DECISION_911 = f"{REPO}/issues/911#issuecomment-8064350959"
PHASES = ("C0", "C1")
LIMIT_MIB = {"C0": 4096, "C1": 512}
MEMORY_LIMIT = {"C0": "4Gi", "C1": "512Mi"}
MIB = 1048576
PAYLOAD_BYTES = 65536

# Name, source and SHA-256 of every pinned input. The full-suite ZIP's pin is the digest GitHub lists for artifact
# 17850047011; every other pin is from section 1 of the plan.
INPUTS = [
    ("k03-producer-C0-candidate-51756467980-1.zip", "artifact 17839423747",
     "dd9abd00a0090090209a8d39650480f293994a18961055f22dfa8f4319d48a52"),
    ("k03-producer-C1-candidate-51756467980-1.zip", "artifact 17843502776",
     "8f626592dcdd68ce625fea30b49bebfcceef66e94ba1372f2af41f26176233a4"),
    ("k03-producer-C0-archive-51756467980-1.zip", "artifact 17841140755",
     "9bc184dc5c653ff625b9625e1b61954f40c8ce6ccdebb5fbdc6408cbe12b9c81"),
    ("k03-producer-C1-archive-51756467980-1.zip", "artifact 17843701056",
     "06dd149cb0d15d8dae7f10f83fc3ddce34866867c9999aa82c241dfd6eabc6ab"),
    ("k03-producer-C0-pods-51756467980-1.zip", "artifact 17839678095",
     "f606114c15bd1bfe216ee2218db8d928057effd70b216692865f1846fbb9292a"),
    ("k03-producer-C1-pods-51756467980-1.zip", "artifact 17843391920",
     "8c9fec2cc9b236103e7dacefb272d41211d6a9e7b8f29469693d8fd689d76c59"),
    ("probe.log", "job 160001300274", "9d02c2a48348a24a4170368996ff73d4eb5e6d277893df46bd984cb4b3dbdd4e"),
    ("full-C3.log", "job 160031615754", "1980c202fa6565cb6da33225125c6e10ebe9ea09cd60ed65d07b5bb00d6ed3f2"),
    ("c5-summary-51670288554-1.zip", "artifact 17804329242",
     "585250039a782870c46c2022a8451b4356967655167c90722bb611a1ecec8aed"),
    ("c5-summary-51774360674-1.zip", "artifact 17850047011",
     "8aff12c317e77d8e9b576ecf9e8a30b3b70dbcca9226e9a97d7ceb4d3c3d1845"),
]
ARTIFACT_IDS = [source.split()[1] for _, source, _ in INPUTS[:6]]

REPO_PINS = {
    "expected_outcome": ("scenarios/K03-producer/expected.yaml",
                         "8b60e07899a23e420d66ab0306fec599b3628fc436614c0cef1b7ea0400bb5c1"),
    "scenario_definition": ("scenarios/K03-producer/scenario.yaml",
                            "d588b2c865b74ac6ff5b260e11b8bae642a8d9ba8e5c7a8eb9c581a35af6d442"),
    "profile": ("scenarios/profiles/k03-producer.yaml",
                "b6cc82b458ad64ef45d58e1130ec4e0eec5ddacd26c9022492d9f312c728a618"),
}

# Line numbers (1-based) of the namespace's plan lines in each job log, colour escapes stripped.
ENVIRONMENT_LINES = {
    "probe.log": (1612, 1615, 1624, 1630),
    "full-C3.log": (1431, 1434, 1443, 1449),
}
JOB_WINDOWS = {"C0": {"job": 160001300274, "name": "probe", "start": "2026-12-25T08:57:10Z",
                      "end": "2026-12-25T09:51:00Z"},
               "C1": {"job": 160031615754, "name": "full-C3", "start": "2026-12-25T10:11:04Z",
                      "end": "2026-12-25T10:50:58Z"}}
ARCHIVE_MANIFEST_SHA = {"C0": "e585002172e4a852e40a7cea6b912fe74961f128caccb6fbd2fc9ba9c8d74877",
                        "C1": "eb51cc4b56a5dd16328860d191e7bcc8f4508ee77a4f682b81941c82d7293e63"}
REHEARSALS = [
    {"dispatch_run": 51425270495, "kind": "smoke", "commit": "f66bb9bc98d3b1e7d2a99db47b2bb874db758db2",
     "rehearsal_run": 51422324624, "rehearsal_ended": "2026-12-23T19:56:48Z",
     "dispatch_created": "2026-12-23T19:59:51Z"},
    {"dispatch_run": RUN_NUM, "kind": "scenario", "commit": HEAD, "rehearsal_run": 51755007274,
     "rehearsal_ended": "2026-12-25T08:35:05Z", "dispatch_created": RUN_CREATED},
]
FAST_SUMMARY = {"commit": "a87244eda8f8b4464d2f721afcc1f73e215c0969", "suite": "fast", "run_id": "51670288554",
                "numerator": 13064, "denominator": 16544}
FULL_SUMMARY = {"commit": BASE, "suite": "full", "run_id": "51774360674"}
RELEVANCE = {"reasons": [], "status": "not_applicable"}

# The per-repeat table of plan section 1.1. A recomputed value that differs stops the generator (R6).
# ending, accepted, Local_QueueFull, first queue full ms, last prepared ms, accepted payload MiB, max memory_current,
# max memory_peak, max memory_stat_anon, max gc_total_memory_bytes, client errors, broker maximum, lifetime seconds.
_Q, _O, _D = "queuefull_before_oom", "oom_before_queuefull", {"Local_AllBrokersDown": 1}
EXPECTED = {
    "C0": [
        (_Q, 16384, 7616, 81922, 119994, "1024.0", "1116.0", "1116.2", "1089.9", "40.5", _D, 2, 272),
        (_Q, 16384, 7616, 81921, 119995, "1024.0", "1115.2", "1115.8", "1089.2", "40.5", _D, 1, 271),
        (_Q, 16384, 7616, 81921, 119994, "1024.0", "1110.3", "1110.9", "1084.8", "40.5", _D, 2, 271),
        (_Q, 16384, 7616, 81921, 119994, "1024.0", "1114.6", "1115.3", "1089.1", "40.4", _D, 1, 271),
        (_Q, 16384, 7616, 81921, 119994, "1024.0", "1115.0", "1115.6", "1089.5", "40.5", _D, 1, 271),
    ],
    "C1": [
        (_O, 7254, 0, None, 36269, "453.4", "511.9", "512.0", "494.3", "18.6", {}, 1, 188),
        (_O, 7243, 0, None, 36214, "452.7", "511.2", "511.2", "491.3", "18.5", {}, 1, 187),
        (_O, 7252, 0, None, 36260, "453.3", "507.8", "507.8", "487.9", "18.5", {}, 1, 187),
        (_O, 7243, 0, None, 36214, "452.7", "504.1", "504.1", "484.3", "18.5", {}, 1, 188),
        (_O, 7324, 0, None, 36619, "457.8", "504.9", "504.9", "484.8", "18.5", {}, 1, 188),
    ],
}
FIELDS = ("ending", "accepted", "queue_full", "first_queue_full_ms", "last_prepared_ms", "accepted_payload_mib",
          "max_memory_current", "max_memory_peak", "max_memory_stat_anon", "max_gc_total_memory", "client_errors",
          "broker_maximum", "lifetime_seconds")

MEMORY_KEYS = ("memory_current", "memory_peak", "memory_stat_anon", "memory_stat_file", "gc_total_memory_bytes",
               "msg_size")

# README line 81 (plan 3.1).
OLD_PRODUCER = ("The producer, GC heap hard limit and GC mode dispatches are unpublished. "
                "Five repeats each; synthetic workload.")
OLD_VERDICT = "consumer: confirmed"
OLD_LINK = "[Report](results/K03/2026-12-22.md)"
TAIL = ("The GC heap hard limit is not tested yet; the GC mode is not tested. "
        "Five repeats each; synthetic workload.")

# Plan 3.3.4, with the sentence that approval 8064522692 adds.
NOT_TESTED_TEXT = (
    "The GC heap hard limit and the GC mode are not tested here. The approved expected outcome says that K03-heap and "
    "K03-gcmode test them at this item's 512 MiB limit. That is no longer true, and this report departs from it: after "
    "this run, one redesigned test of the heap hard limit replaced those two dispatches, and the GC mode is not tested "
    f"in this batch ([decision]({DECISION_911})). The redesigned test has not run, and its limits are not decided. The "
    "hypothesis, the decision rules and the verdict are unchanged. The published [consumer report](2026-12-22.md) also "
    "says that K03's later dispatches test both settings. This paragraph replaces that statement.")


class Failure(Exception):
    pass


def need(condition, check, reason):
    if not condition:
        raise Failure(f"{check}: {reason}")


def mib(value):
    return str((Decimal(value) / Decimal(MIB)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def span(values):
    low, high = min(values, key=Decimal), max(values, key=Decimal)
    return str(low) if low == high else f"{low} to {high}"


def seconds(start, end):
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    return int((datetime.strptime(end, fmt) - datetime.strptime(start, fmt)).total_seconds())


def sha(data):
    return hashlib.sha256(data).hexdigest()


# --- R1 inputs -------------------------------------------------------------------------------------------------------

def check_pin(path, pin):
    need(path.is_file(), "R1", f"missing input {path.name}")
    need(sha(path.read_bytes()) == pin, "R1", f"SHA-256 of {path.name} differs from its pin")


def check_environment(lines, numbers, name):
    """`lines` is the log split on newlines; `numbers` are 1-based line numbers."""
    resource, capacity, location, sku = (re.sub(r"\x1b\[[0-9;]*m", "", lines[n - 1]) for n in numbers)
    need("module.eventhubs.azurerm_eventhub_namespace.this[0" in resource and "will be created" in resource,
         "R1", f"{name} line {numbers[0]} is not the namespace plan")
    need(re.search(r"\bcapacity\s+= 1$", capacity.rstrip()), "R1", f"{name} line {numbers[1]} is not capacity 1")
    need(re.search(r'"uksouth"$', location.rstrip()), "R1", f"{name} line {numbers[2]} is not uksouth")
    need(re.search(r'"Premium"$', sku.rstrip()), "R1", f"{name} line {numbers[3]} is not Premium")


def git_show(ref, path):
    return subprocess.run(["git", "-C", str(ROOT), "show", f"{ref}:{path}"], check=True,
                          capture_output=True).stdout


def read_zip(path):
    with zipfile.ZipFile(path) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


def load(directory):
    """Checks every pin, then reads the inputs into one structure."""
    for name, _, pin in INPUTS:
        check_pin(directory / name, pin)
    for path, pin in REPO_PINS.values():
        need(sha(git_show(HEAD, path)) == pin, "R1", f"SHA-256 of {path} at the run head differs")
    aks = git_show(HEAD, "infra/cluster/aks.tf").decode().split("\n")[50]
    need("loadgen" in aks and "Standard_D4ds_v5" in aks, "R1", "aks.tf line 51 is not the loadgen pool")
    for name, numbers in ENVIRONMENT_LINES.items():
        check_environment((directory / name).read_text(encoding="utf-8-sig").split("\n"), numbers, name)

    data = {"candidates": {}, "pods": {}, "status": {}, "archives": {}, "pod_paths": {}}
    for phase in PHASES:
        files = read_zip(directory / f"k03-producer-{phase}-candidate-{RUN_NUM}-1.zip")
        data["candidates"][phase] = json.loads(files["candidate.json"])
        pods = read_zip(directory / f"k03-producer-{phase}-pods-{RUN_NUM}-1.zip")
        status = json.loads(pods["phase-status.json"])
        data["status"][phase] = [mode["producer_subject"] for mode in status["modes"]
                                 if mode["mode"] == "producer-subject"]
        data["safety_stop"] = data.get("safety_stop", False) or status.get("safety_stop", False)
        data["pods"][phase], data["pod_paths"][phase] = [], []
        for repeat in range(1, 6):
            folder = f"{RUN_ID}-{phase.lower()}-r{repeat}-producer-subject"
            document = json.loads(pods[f"{folder}/pods.json"])
            items = document["items"] if isinstance(document, dict) else document
            need(len(items) == 1, "R2", f"{folder} does not hold one pod")
            data["pods"][phase].append(pod_record(items[0]))
            name = items[0]["metadata"]["name"]
            paths = [f"{folder}/pods.json", f"{folder}/{name}.containers.producer.log",
                     f"{folder}/{name}.containers.publisher.log"]
            need(all(path in pods for path in paths), "R2", f"{folder} misses a pod JSON or container log")
            need(pods[paths[2]] == b"", "R2", f"{folder} publisher log is not empty")
            data["pod_paths"][phase].append(paths)
        files = read_zip(directory / f"k03-producer-{phase}-archive-{RUN_NUM}-1.zip")
        manifest = json.loads(files["archive-manifest.json"])
        data["archives"][phase] = {
            "archive_complete": manifest["archive_complete"], "gaps": manifest["gaps"],
            "manifest_sha256": sha(files["archive-manifest.json"]), "objects": manifest["objects"],
            "totals": manifest["totals"]}
    for key, name in (("fast", "c5-summary-51670288554-1.zip"), ("full", "c5-summary-51774360674-1.zip")):
        data[key] = json.loads(read_zip(directory / name)["summary.json"])
    return data


def pod_record(item):
    states = {c["name"]: c for c in item["status"]["containerStatuses"]}
    limits = {c["name"]: c["resources"]["limits"] for c in item["spec"]["containers"]}
    record = {"name": item["metadata"]["name"], "uid": item["metadata"]["uid"], "node": item["spec"]["nodeName"],
              "phase": item["status"]["phase"], "containers": {}}
    for container in ("producer", "publisher"):
        ended = states[container]["state"]["terminated"]
        record["containers"][container] = {
            "reason": ended["reason"], "exit_code": ended["exitCode"], "started_at": ended["startedAt"],
            "finished_at": ended["finishedAt"], "lifetime_seconds": seconds(ended["startedAt"], ended["finishedAt"]),
            "memory_limit": limits[container]["memory"], "cpu_limit": limits[container]["cpu"],
            "restart_count": states[container]["restartCount"]}
    return record


# --- R2 validity -----------------------------------------------------------------------------------------------------

def check_validity(data):
    candidates = data["candidates"]
    need(candidates["C0"]["image_digests"] == candidates["C1"]["image_digests"], "R2", "image digests differ")
    for phase in PHASES:
        candidate = candidates[phase]
        header = {"status": "complete_valid", "gate": None, "synthetic": True, "scenario_id": SCENARIO,
                  "run_id": RUN_ID, "source_commit": HEAD, "stall_mode": "after_warmup", "late_delivery_ms": 0,
                  "managed_version": "2.16.0.0", "native_version": "2.16.0", "memory_limit_mib": LIMIT_MIB[phase],
                  "phase": phase, "configuration_id": phase}
        for key, value in header.items():
            need(candidate[key] == value, "R2", f"{phase} {key} is {candidate[key]!r}")
        repeats = candidate["repeats"]
        need([r["repeat"] for r in repeats] == [1, 2, 3, 4, 5], "R2", f"{phase} does not hold repeats 1 to 5")
        for repeat, pod, status in zip(repeats, data["pods"][phase], data["status"][phase], strict=True):
            where = f"{phase} repeat {repeat['repeat']}"
            need(repeat["status"] == "complete_valid" and repeat["reasons"] == [], "R2", f"{where} is not valid")
            need(repeat["registration"]["memory_max"] == LIMIT_MIB[phase] * MIB, "R2", f"{where} memory_max")
            need(repeat["registration"]["server_gc"] is False, "R2", f"{where} server_gc")
            need(repeat["produce"]["delivered_in_window"] == 0, "R2", f"{where} delivered in window")
            need(repeat["produce"]["failed_terminals"] == {}, "R2", f"{where} failed terminals")
            seen = repeat["pod"]
            need(pod["name"] == seen["name"] and pod["uid"] == seen["uid"], "R2", f"{where} pod identity")
            for container in ("producer", "publisher"):
                state = pod["containers"][container]
                need(state["reason"] == seen[f"{container}_reason"]
                     and state["exit_code"] == seen[f"{container}_exit_code"], "R2", f"{where} {container} end")
                need(state["restart_count"] == 0, "R2", f"{where} {container} restarted")
            producer, publisher = pod["containers"]["producer"], pod["containers"]["publisher"]
            need((producer["cpu_limit"], producer["memory_limit"]) == ("2", MEMORY_LIMIT[phase]), "R2",
                 f"{where} producer limits")
            need((publisher["cpu_limit"], publisher["memory_limit"]) == ("1", "1Gi"), "R2",
                 f"{where} publisher limits")
            need(status["policy_confirmed"] is True and status["policy_deleted"] is True, "R2", f"{where} policy")
        archive = data["archives"][phase]
        need(archive["archive_complete"] is True and archive["gaps"] == [], "R2", f"{phase} archive")
        need(archive["manifest_sha256"] == ARCHIVE_MANIFEST_SHA[phase], "R2", f"{phase} archive manifest hash")
    for key, pinned in (("fast", FAST_SUMMARY), ("full", FULL_SUMMARY)):
        summary = data[key]
        for field, value in pinned.items():
            need(summary[field] == value, "R2", f"{key} summary {field} is {summary[field]!r}")
        need(summary["measurement_complete"] is True and summary["break_passed"] is True
             and summary["incomplete_reasons"] == [], "R2", f"{key} summary did not pass")


# --- R3, R4 rules ----------------------------------------------------------------------------------------------------

def hypothesis(repeats):
    """`repeats` maps each configuration to a list of (status, ending)."""
    counted = {phase: [ending for status, ending in repeats.get(phase, []) if status == "complete_valid"]
               for phase in PHASES}
    if any(len(counted[phase]) < 5 for phase in PHASES):
        return "inconclusive"
    if any(ending != _Q for ending in counted["C0"]):
        return "control_failed"
    if all(ending == _O for ending in counted["C1"]):
        return "holds"
    if any(ending == _Q for ending in counted["C1"]):
        return "contradicted"
    return "inconclusive"


def verdict(outcome):
    return {"holds": "confirmed", "contradicted": "contradicted", "control_failed": "untestable",
            "inconclusive": None}[outcome]


# --- R5 publication manifest -----------------------------------------------------------------------------------------

def manifest_bytes(identity, process, status, journal_bytes, journal_sha, before, after):
    document = dict(identity)
    document.update(producer_process=process, journal_status=status, journal_bytes=journal_bytes,
                    journal_sha256=journal_sha, oom_kill_before=before, oom_kill_after=after)
    return json.dumps(document, separators=(",", ":")).encode()


def solve_manifest(identity, journal_bytes, journal_sha, length, digest):
    matches = []
    for process in ("ended", "not_observed"):
        for before in (0, 1, None):
            for after in (0, 1, None):
                built = manifest_bytes(identity, process, "published", journal_bytes, journal_sha, before, after)
                if len(built) == length and sha(built) == digest:
                    matches.append((process, before, after))
    need(matches == [("ended", 0, 0)], "R5", f"matches are {matches}")
    return {"producer_process": "ended", "journal_status": "published", "journal_bytes": journal_bytes,
            "oom_kill_before": 0, "oom_kill_after": 0, "sha256": digest}


def identity_of(candidate, repeat):
    phase, number = candidate["phase"], repeat["repeat"]
    return {"schema_version": 1, "run_id": candidate["run_id"], "scenario_id": candidate["scenario_id"],
            "configuration_id": candidate["configuration_id"], "phase": phase, "repeat": number,
            "job_name": f"{candidate['run_id']}-{phase.lower()}-r{number}-producer-subject",
            "pod_name": repeat["pod"]["name"], "pod_uid": repeat["pod"]["uid"],
            "source_commit": candidate["source_commit"]}


def publication_manifests(data):
    result = {}
    for phase in PHASES:
        candidate = data["candidates"][phase]
        result[phase] = []
        for repeat in candidate["repeats"]:
            def only(kind, number=repeat["repeat"]):
                found = [o for o in data["archives"][phase]["objects"]
                         if o["kind"] == kind and o["repeat"] == number]
                need(len(found) == 1, "R5", f"{phase} repeat {number} has {len(found)} {kind} objects")
                return found[0]
            journal, manifest = only("producer_journal"), only("producer_manifest")
            solved = solve_manifest(identity_of(candidate, repeat), journal["bytes"], journal["sha256"],
                                    manifest["bytes"], manifest["sha256"])
            result[phase].append({"repeat": repeat["repeat"], **solved})
    return result


# --- R6 outcome ------------------------------------------------------------------------------------------------------

def table(data):
    rows = {}
    for phase in PHASES:
        rows[phase] = []
        for repeat, pod in zip(data["candidates"][phase]["repeats"], data["pods"][phase], strict=True):
            produce, maximum = repeat["produce"], repeat["memory"]["maximum"]
            rows[phase].append(dict(zip(FIELDS, (
                repeat["ending"], produce["accepted"], produce["rejections"].get("Local_QueueFull", 0),
                produce["first_queue_full_ms"], produce["last_prepared_ms"],
                mib(produce["accepted"] * PAYLOAD_BYTES), mib(maximum["memory_current"]), mib(maximum["memory_peak"]),
                mib(maximum["memory_stat_anon"]), mib(maximum["gc_total_memory_bytes"]), repeat["client_errors"],
                repeat["broker_count"]["maximum"], pod["containers"]["producer"]["lifetime_seconds"]), strict=True)))
    return rows


def check_outcome(rows, outcome):
    for phase in PHASES:
        need(len(rows[phase]) == len(EXPECTED[phase]), "R6", f"{phase} row count")
        for number, (row, expected) in enumerate(zip(rows[phase], EXPECTED[phase]), 1):
            for field, value in zip(FIELDS, expected, strict=True):
                need(row[field] == value, "R6", f"{phase} repeat {number} {field} is {row[field]!r}")
    need(outcome == "holds", "R6", f"H1 is {outcome}")
    need(verdict(outcome) == "confirmed", "R6", "the verdict is not confirmed")


def check_statements(data):
    """Facts that the report states in words and that no table row carries."""
    for phase in PHASES:
        for repeat, pod in zip(data["candidates"][phase]["repeats"], data["pods"][phase], strict=True):
            where = f"{phase} repeat {repeat['repeat']}"
            for sample in (repeat["memory"]["last"], repeat["memory"]["maximum"]):
                need((sample["gc_gen0_collections"], sample["gc_gen1_collections"],
                      sample["gc_gen2_collections"]) == (0, 0, 0), "R6", f"{where} collected")
                need(sample["gc_heap_size_bytes"] is None and sample["gc_committed_bytes"] is None, "R6",
                     f"{where} holds a heap reading")
            need(repeat["registration"]["gc_environment"] == {}, "R6", f"{where} gc_environment")
            need(repeat["registration"]["gc_total_available_memory_bytes"] == LIMIT_MIB[phase] * MIB * 3 // 4,
                 "R6", f"{where} available memory is not 75 percent of the limit")
            need(repeat["pod"]["policy_late"] is False, "R6", f"{where} policy_late")
            need(pod["containers"]["publisher"]["reason"] == "Completed"
                 and pod["containers"]["publisher"]["exit_code"] == 0, "R6", f"{where} publisher end")
            need(pod["phase"] == ("Succeeded" if phase == "C0" else "Failed"), "R6", f"{where} pod phase")
            if phase == "C1":
                need(pod["containers"]["producer"]["reason"] == "OOMKilled"
                     and pod["containers"]["producer"]["exit_code"] == 137, "R6", f"{where} was not OOMKilled")
                need(repeat["produce"]["prepared"] == repeat["produce"]["accepted"] + 1, "R6",
                     f"{where} prepared is not accepted plus 1")
                peak, limit = repeat["memory"]["maximum"]["memory_peak"], LIMIT_MIB[phase] * MIB
                need(peak == limit if repeat["repeat"] == 1 else peak < limit, "R6", f"{where} peak")
    nodes = {pod["node"] for phase in PHASES for pod in data["pods"][phase]}
    need(len(nodes) == 1, "R6", "the producer pods ran on more than one node")
    need(data["safety_stop"] is False, "R6", "safety_stop")


# --- R7 README -------------------------------------------------------------------------------------------------------

def producer_text(rows):
    c0, c1 = rows["C0"], rows["C1"]
    return (
        f"Producer: with delivery to Event Hubs stalled by a network policy, a producer offering 200 messages of "
        f"{PAYLOAD_BYTES} bytes per second was killed for memory (`OOMKilled`, exit code 137) at a {LIMIT_MIB['C1']} "
        f"MiB memory limit in all five repeats before `Produce` reported `Local_QueueFull`, after "
        f"{span([r['accepted'] for r in c1])} accepted messages ({span([r['accepted_payload_mib'] for r in c1])} MiB "
        f"of payload; the client's default queue cap is 1024 MiB); at {LIMIT_MIB['C0']} MiB it reported "
        f"`Local_QueueFull` after {span([r['accepted'] for r in c0])} accepted messages in all five and was not "
        f"killed. No other producer memory limit, message size, rate or kind of stall was tested.")


def readme_row(base_row, rows):
    new = f"{producer_text(rows)} {TAIL}"
    replacements = ((OLD_PRODUCER, new), (OLD_VERDICT, f"{OLD_VERDICT}; producer: confirmed"),
                    (OLD_LINK, f"[Consumer report](results/K03/2026-12-22.md), "
                               f"[producer report]({OUT_MD})"))
    for old, _ in replacements:
        need(base_row.count(old) == 1, "R7", f"{old!r} occurs {base_row.count(old)} times")
    row = base_row
    for old, value in replacements:
        row = row.replace(old, value)
    return row


# --- rendering -------------------------------------------------------------------------------------------------------

def per_repeat(data, build):
    return {phase: [{"repeat": repeat["repeat"], **build(phase, repeat, pod)}
                    for repeat, pod in zip(data["candidates"][phase]["repeats"], data["pods"][phase], strict=True)]
            for phase in PHASES}


def mutation_record(data, key):
    summary = data[key]
    pin = INPUTS[8 if key == "fast" else 9][2]
    return {"run": int(summary["run_id"]), **{field: summary[field] for field in
            ("commit", "suite", "measurement_complete", "break_passed", "numerator", "denominator")},
            "summary_zip_sha256": pin}


def render_json(data, rows, outcome, manifests):
    candidates = data["candidates"]

    def repeat_record(phase, repeat, pod):
        produce = repeat["produce"]
        payload = produce["accepted"] * PAYLOAD_BYTES
        return {"ending": repeat["ending"], "accepted": produce["accepted"], "accepted_payload_bytes": payload,
                "accepted_payload_mib": mib(payload),
                "queue_full_rejections": produce["rejections"].get("Local_QueueFull", 0),
                "first_queue_full_ms": produce["first_queue_full_ms"],
                "last_prepared_ms": produce["last_prepared_ms"],
                "delivered_in_window": produce["delivered_in_window"]}

    def memory_record(phase, repeat, pod):
        result = {}
        for which in ("last", "maximum"):
            sample = repeat["memory"][which]
            result[which] = {key: mib(sample[key]) for key in MEMORY_KEYS}
        result["last"]["statistics_age_ms"] = repeat["memory"]["last"]["statistics_age_ms"]
        return result

    container_keys = ("reason", "exit_code", "started_at", "finished_at", "lifetime_seconds", "memory_limit",
                      "cpu_limit")

    def producer_record(phase, repeat, pod):
        return {"pod_phase": pod["phase"], **{k: pod["containers"]["producer"][k] for k in container_keys}}

    def publisher_record(phase, repeat, pod):
        return {k: pod["containers"]["publisher"][k] for k in container_keys}

    def gc_record(phase, repeat, pod):
        sample = repeat["memory"]["maximum"]
        return {k: sample[k] for k in ("gc_total_memory_bytes", "gc_gen0_collections", "gc_gen1_collections",
                                       "gc_gen2_collections", "gc_heap_size_bytes", "gc_committed_bytes")}

    validity = {}
    for phase in PHASES:
        candidate = candidates[phase]
        repeats = []
        for repeat, status, paths in zip(candidate["repeats"], data["status"][phase], data["pod_paths"][phase],
                                         strict=True):
            repeats.append({"repeat": repeat["repeat"], "status": repeat["status"], "reasons": repeat["reasons"],
                            "policy_confirmed": status["policy_confirmed"],
                            "policy_deleted": status["policy_deleted"], "policy_late": status["policy_late"],
                            "pod_json": paths[0], "producer_log": paths[1], "publisher_log": paths[2]})
        validity[phase] = {"candidate_status": candidate["status"], "gate": candidate["gate"], "repeats": repeats}

    publication = {
        "item": "K03", "dispatch": "producer", "scenario_id": SCENARIO, "workload": "synthetic",
        "run": {"workflow_run_id": RUN_NUM, "attempt": 1, "event": "workflow_dispatch", "ref": "main",
                "head_sha": HEAD, "created_at": RUN_CREATED, "conclusion": "success", "run_id": RUN_ID},
        **{key: {"path": path, "sha256": pin} for key, (path, pin) in REPO_PINS.items()},
        "proposed_verdict": verdict(outcome),
        "rule": "scenarios/K03-producer/expected.yaml verdict.confirmed_when: H1 holds.",
        "hypotheses": {"H1_oom_before_queuefull": outcome},
        "repeats": per_repeat(data, repeat_record),
        "memory_mib": per_repeat(data, memory_record),
        "producer_container": per_repeat(data, producer_record),
        "publisher_container": per_repeat(data, publisher_record),
        "publication_manifest": {
            "method": "rebuilt from ProducerSubjectPublisher.cs and matched to the archived length and SHA-256",
            **manifests},
        "recorded_only": {
            "gc_heap": per_repeat(data, gc_record),
            "client_errors": per_repeat(data, lambda p, r, d: {"client_errors": r["client_errors"]}),
            "broker_count": per_repeat(data, lambda p, r, d: {"broker_count": r["broker_count"]})},
        "verifier_counts": "not applicable",
        "validity": validity,
        "archives": {phase: {"archive_complete": a["archive_complete"], "gaps": a["gaps"],
                             "objects": len(a["objects"]), "manifest_sha256": a["manifest_sha256"]}
                     for phase, a in data["archives"].items()},
        "environment": {
            "namespace_sku": "Premium", "processing_units": 1, "region": "uksouth",
            "node_size": "Standard_D4ds_v5",
            "node_size_source": "inferred from infra/cluster/aks.tf line 51 (the loadgen pool) at the run head; "
                                "not captured by the run",
            "nodes": sorted({pod["node"] for phase in PHASES for pod in data["pods"][phase]})},
        "versions": {"confluent_kafka_assembly": candidates["C0"]["managed_version"],
                     "librdkafka": candidates["C0"]["native_version"]},
        "timings": JOB_WINDOWS,
        "rehearsals": [{"dispatch_run": r["dispatch_run"], "rehearsal_run": r["rehearsal_run"],
                        "commit": r["commit"]} for r in REHEARSALS],
        "mutation_acceptance": {
            "fast": mutation_record(data, "fast"),
            "full_suite": {**mutation_record(data, "full"), "prove": "equivalent",
                           "source": f"{ISSUE}8067094904"},
            "coverage_decision": f"{ISSUE}8063201964",
            "relevance_check": RELEVANCE},
        "gc_settings": {"heap_hard_limit": "not tested here; a redesigned test is planned",
                        "gc_mode": "not tested", "source": DECISION_911},
        "inputs": [{"name": name, "source": source, "sha256": pin} for name, source, pin in INPUTS],
    }
    document = {"publication": publication, "candidates": candidates}
    return json.dumps(document, indent=2, ensure_ascii=True) + "\n"


def md_table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows]
    return "\n".join(lines)


def render_md(data, rows, outcome, manifests):
    candidates = data["candidates"]
    c0, c1 = rows["C0"], rows["C1"]
    low, high = LIMIT_MIB["C1"], LIMIT_MIB["C0"]
    accepted = span([r["accepted"] for r in c1])
    payload = span([r["accepted_payload_mib"] for r in c1])
    repeats = {phase: candidates[phase]["repeats"] for phase in PHASES}
    ages = span([r["memory"]["last"]["statistics_age_ms"] for r in repeats["C1"]])
    gc_total = {phase: span([r["max_gc_total_memory"] for r in rows[phase]]) for phase in PHASES}
    available = {phase: mib(repeats[phase][0]["registration"]["gc_total_available_memory_bytes"]) for phase in PHASES}

    out = []
    add = out.append
    add(f"# K03 producer: with delivery stalled, the producer was killed for memory at {low} MiB before its queue "
        f"was full in every repeat; at {high} MiB the queue filled first")
    add(f"In run {RUN_NUM} on Event Hubs Premium, with delivery stalled by a network policy, a producer offering 200 "
        f"messages of {PAYLOAD_BYTES} bytes per second was killed for memory (`OOMKilled`, exit code 137) at a {low} "
        f"MiB memory limit in all five repeats before `Produce` reported `Local_QueueFull`, and at {high} MiB it "
        f"reported `Local_QueueFull` in all five and was not killed, so the proposed verdict is `{verdict(outcome)}`. "
        f"At {low} MiB it had accepted {accepted} messages, {payload} MiB of payload, when its journal ends, while "
        "the client's default queue cap is 1024 MiB. An OOM kill does not show which allocation caused it, no other "
        "memory limit, message size, rate or kind of stall was tested, and the workload is synthetic.")
    add(f"Proposed verdict: `{verdict(outcome)}`.")

    add("## In plain words")
    add("The producer queue is the memory in which a Kafka producer's client library (librdkafka) holds the messages "
        "that it has accepted and not yet delivered. The queue has a size cap. When it is full, `Produce` returns the error `Local_QueueFull`, and the "
        "application can slow down or shed load.")
    add("The test blocked the producer's network path to Event Hubs, so accepted messages stayed in the queue. The "
        f"producer kept producing. In C0 it had {high} MiB of memory. In C1 it had {low} MiB.")
    add(f"At {high} MiB the queue reached its cap and the application got `Local_QueueFull`. At {low} MiB the kernel "
        "killed the producer's container first, in every repeat. The application got no queue-full error to react to "
        "before the kill.")

    add("## What was tested")
    add(md_table(["Configuration", "Producer memory limit", "Producer CPU limit", "Publisher memory limit",
                  "Publisher CPU limit"],
                 [[p, f"{LIMIT_MIB[p]} MiB", "2", "1024 MiB", "1"] for p in PHASES]))
    add("Only the producer's memory limit differs between the two configurations. Each had five repeats. A second "
        "container in the pod, the publisher, stored the producer's journal after the producer ended.")
    add("Each repeat has one of four endings:")
    add("- `queuefull_before_oom`: the journal holds a `Local_QueueFull` rejection.\n"
        "- `oom_before_queuefull`: the producer container ended `OOMKilled` and the journal holds no such rejection.\n"
        "- `managed_oom`: the producer container exited with code 70 and the journal holds no such rejection.\n"
        "- `neither`: the producer finished with none of these.")
    add(f"Load: one producer offered 200 messages of {PAYLOAD_BYTES} bytes per second for 120 s, to a topic of its "
        "own. 16384 messages reach the size cap, after 81.92 s.")
    add("Stall: a network policy blocked the producer pod's traffic to the Event Hubs private endpoint after one "
        "warm-up message was delivered and before the load started. A repeat in which any message of the load is "
        "delivered is invalid.")
    add("Bounds policy: the rate, payload, window, delays and limits are policy values, not measurements. The memory "
        f"limits, rate, payload and stall mode were chosen from smoke run [51425270495]({REPO}/actions/runs/"
        "51425270495). A smoke run is never published as a result.")

    add("## What Kubernetes, the Linux kernel, .NET and librdkafka say")
    add("- P1. Kubernetes: \"memory limits are enforced by the kernel with out of memory (OOM) kills. When a "
        "container uses more than its memory limit, the kernel may terminate it.\" \"The OOMKilled reason shows that "
        "the container tried to use more memory than its limit.\" ([Resource Management for Pods and Containers]"
        "(https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/))\n"
        "- P2. Linux, `memory.peak`: \"The max memory usage recorded for the cgroup and its descendants since either "
        "the creation of the cgroup or the most recent reset for that FD.\" ([cgroup-v2.rst at `e1a93c19`]"
        "(https://github.com/torvalds/linux/blob/e1a93c1918306748a44cba93fdb3acc0cbfc2c68/Documentation/admin-guide/"
        "cgroup-v2.rst), lines 1471 to 1475)\n"
        "- P3. librdkafka 2.16.0: `queue.buffering.max.messages` defaults to 100000. `queue.buffering.max.kbytes` "
        "defaults to 1048576, the \"Maximum total message size sum allowed on the producer queue.\" "
        "`message.timeout.ms` defaults to 300000 and \"limits the time a produced message waits for successful "
        "delivery\". ([CONFIGURATION.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md), "
        "lines 164, 165 and 192)\n"
        "- P4. librdkafka 2.16.0: `rd_kafka_curr_msgs_add` returns `RD_KAFKA_RESP_ERR__QUEUE_FULL` when the message "
        "count or total size would pass its cap. ([rdkafka_int.h]"
        "(https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_int.h), lines 978 to 1012)\n"
        "- P5. librdkafka 2.16.0 statistics: `msg_cnt` is the \"Current number of messages in producer queues\" and "
        "`msg_size` the \"Current total size of messages in producer queues\". ([STATISTICS.md]"
        "(https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md), lines 59 and 60)\n"
        "- P6. .NET: [GC.CollectionCount](https://learn.microsoft.com/en-us/dotnet/api/system.gc.collectioncount) is "
        "the \"number of times garbage collection has occurred for the specified generation of objects\". "
        "[GC.GetTotalMemory](https://learn.microsoft.com/en-us/dotnet/api/system.gc.gettotalmemory) gives the "
        "\"heap size, in bytes, excluding fragmentation\". "
        "[GCMemoryInfo.HeapSizeBytes](https://learn.microsoft.com/en-us/dotnet/api/system.gcmemoryinfo.heapsizebytes) "
        "is \"The total heap size, in bytes, when the last garbage collection occurred.\" In a container, "
        "[GCMemoryInfo.TotalAvailableMemoryBytes]"
        "(https://learn.microsoft.com/en-us/dotnet/api/system.gcmemoryinfo.totalavailablememorybytes) is \"an "
        "implementation-defined fraction of the container's size\". The [garbage collector configuration page]"
        "(https://learn.microsoft.com/en-us/dotnet/core/runtime-config/garbage-collector) says that the default heap "
        "hard limit in such environments is 75%. These Microsoft pages were read on 2026-12-25.\n"
        "- P7. Confluent.Kafka 2.16.0: `Local_QueueFull` is \"Queue is full\" and `Local_AllBrokersDown` is \"All "
        "broker connections are down.\" ([ErrorCode.cs]"
        "(https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/ErrorCode.cs))")

    add("## Results by repeat")
    add("MiB means 1048576 bytes. \"Accepted payload\" is the accepted message count times 65536 bytes. The memory "
        "columns are the largest sampled values. The `msg_size` column is from the last sample. \"Age\" is how old "
        "its statistics report was.")
    header = ["Repeat", "Ending", "Accepted", "`Local_QueueFull`", "First queue full (ms)", "Last prepared (ms)",
              "Accepted payload (MiB)", "Max `memory_current` (MiB)", "Max `memory_peak` (MiB)",
              "Max `memory_stat_anon` (MiB)", "Max `gc_total_memory_bytes` (MiB)", "Container lifetime (s)",
              "Reason", "Exit code", "Last `msg_size` (MiB)", "Age (ms)"]
    for phase in PHASES:
        add(f"### {phase}, {LIMIT_MIB[phase]} MiB")
        body = []
        for number, (row, repeat, pod) in enumerate(zip(rows[phase], repeats[phase], data["pods"][phase],
                                                        strict=True), 1):
            last, state = repeat["memory"]["last"], pod["containers"]["producer"]
            first = "none" if row["first_queue_full_ms"] is None else row["first_queue_full_ms"]
            body.append([number, f"`{row['ending']}`", row["accepted"], row["queue_full"], first,
                         row["last_prepared_ms"], row["accepted_payload_mib"], row["max_memory_current"],
                         row["max_memory_peak"], row["max_memory_stat_anon"], row["max_gc_total_memory"],
                         row["lifetime_seconds"], f"`{state['reason']}`", state["exit_code"], mib(last["msg_size"]),
                         last["statistics_age_ms"]])
        add(md_table(header, body))
    add("- Sampled maxima are lower bounds, because the producer samples once per second, so the memory at the kill "
        "was not recorded.\n"
        f"- In C1 repeat 1 the sampled `memory_peak` equals the {low} MiB limit. In C1 repeats 2 to 5 it is below "
        "it.\n"
        "- The accepted payload comes from the journal's `accepted` records. `msg_size` comes from a statistics "
        f"report that was {ages} ms old at the last sample in C1, so it is lower.\n"
        "- In every C1 repeat the journal holds one `prepared` record without an `accepted` record.")

    add("## Hypothesis")
    add("H1 asks: with delivery stalled, is the producer at 512 MiB killed for memory before `Produce` reports "
        "`Local_QueueFull`, when the same producer at 4096 MiB reaches `Local_QueueFull`?")
    add("The rule, quoted from `expected.yaml`: \"All 5 repeats of C0 and of C1 are counted; every C0 ending is "
        "queuefull_before_oom; every C1 ending is oom_before_queuefull.\"")
    add(f"It reads the ten endings above. All ten repeats are counted. Every C0 ending is `{_Q}` and every C1 ending "
        f"is `{_O}`. H1 {outcome}.")

    add("## Garbage collection (recorded only)")
    add("Every sampled collection count is 0 in all ten repeats. So the heap size and committed bytes of the last "
        "collection have no reading; they are not zero. The largest sampled `gc_total_memory_bytes` is "
        f"{gc_total['C0']} MiB in C0 and {gc_total['C1']} MiB in C1. `gc_total_available_memory_bytes` is "
        f"{available['C0']} MiB in C0 and {available['C1']} MiB in C1, which is 75 percent of each limit.")
    add("Inference, not measured: the queued payload was held outside the GC heap, because the accepted payload is "
        "far larger than the managed memory sampled.")
    add("The producer sends one payload array for every message "
        "(`src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectRun.cs` lines 98 and 168 at "
        f"`{HEAD}`). Inference from those lines: this load makes little managed garbage. The zero counts therefore do not describe producers in "
        "general.")

    add("## Client errors and broker connections (recorded only)")
    add("Each C0 repeat recorded one `Local_AllBrokersDown`. No C1 repeat recorded a client error before its journal "
        "ends. The broker maximum is, over the producer's statistics reports, the largest number of brokers with "
        "`source` `learned`, `configured` or `logical` and `state` `UP` ([verifier contract](../../docs/operations/verifier-contract.md)). Neither "
        "changes the verdict.")
    add(md_table(["Configuration"] + [f"Repeat {n}" for n in range(1, 6)],
                 [[phase] + [row["broker_maximum"] for row in rows[phase]] for phase in PHASES]))

    add("## Run validity and evidence")
    add("All ten repeats are `complete_valid` with no reasons. In each, the network policy was confirmed as applied "
        "and as deleted, and was not late. The publisher wrote the journal after the producer ended, and each "
        "publisher ended `Completed`, exit code 0. No container restarted.")
    add(md_table(["Configuration", "Repeat", "Status", "Policy confirmed", "Policy deleted", "Policy late",
                  "Publisher end"],
                 [[phase, r["repeat"], f"`{r['status']}`", "true", "true", "false", "`Completed`, 0"]
                  for phase in PHASES for r in repeats[phase]]))
    add("Each repeat's `manifest.json` is only in the private archive. It was rebuilt from the publisher's source and "
        "matched to the archived length and SHA-256. In all ten repeats exactly one combination of the tried values "
        "matches: `producer_process` `ended`, `journal_status` `published`, `oom_kill_before` 0 and `oom_kill_after` "
        f"0. It was checked because [a control action]({ISSUE}8046292177) asked for `producer_process` to be read "
        "before a verdict. Both `oom_kill` values count kills in the publisher container's own cgroup "
        "([publisher contract](../../docs/operations/k03-producer-subject.md#publisher)). They do not count the "
        "producer container, which was `OOMKilled` in all five C1 repeats.")
    add("Pod JSON and container logs, as paths inside the pods artifact of each configuration:")
    add("\n".join(f"- {phase} repeat {number}: `{paths[0]}`, `{paths[1].split('/', 1)[1]}`, "
                  f"`{paths[2].split('/', 1)[1]}`"
                  for phase in PHASES for number, paths in enumerate(data["pod_paths"][phase], 1)))
    names = ["C0 candidate", "C1 candidate", "C0 archive", "C1 archive", "C0 pods", "C1 pods"]
    links = [f"- [{name} artifact]({RUN_URL}/artifacts/{artifact})"
             for name, artifact in zip(names, ARTIFACT_IDS, strict=True)]
    links += [f"- [{phase} job log ({w['name']})]({RUN_URL}/job/{w['job']})" for phase, w in JOB_WINDOWS.items()]
    add("\n".join(links))
    add("The artifacts expire on 2027-03-25. " + " ".join(
        f"The {phase} archive is complete, with no gaps and {len(a['objects'])} of {a['totals']['expected_objects']} "
        "objects verified." for phase, a in data["archives"].items()))
    add("Verifier counts (`ok`, `loss`, `phantom`, `reported_failure`, `duplicate` and `reorder`) are not applicable "
        "to this subject. They are absent, not zero.")

    add("## Rehearsals and cleanup")
    add(md_table(["Azure dispatch", "Passing rehearsal of the same commit", "Commit"],
                 [[f"{r['kind']} run [{r['dispatch_run']}]({REPO}/actions/runs/{r['dispatch_run']})",
                   f"[{r['rehearsal_run']}]({REPO}/actions/runs/{r['rehearsal_run']}), ended {r['rehearsal_ended']}",
                   f"`{r['commit'][:8]}`"] for r in REHEARSALS]))
    add("A rehearsal is never evidence about K03. It cannot show a real memory limit or OOM kill, because its kill "
        "is a scripted signal; whether Cilium enforces the policy, because its stall is a paused broker; the DNS, "
        "Entra and Blob paths under the policy; the process search across containers; the role assignments; the "
        "cgroup counters, which are static; or five repeats in a row.")
    add("No network policy of this run remained. The last policy delete of each job printed `No resources found`, "
        "and both job logs then show `Destroy complete! Resources: 42 destroyed.`")

    add("## Environment and versions")
    node = sorted({pod["node"] for phase in PHASES for pod in data["pods"][phase]})
    add("- Event Hubs Premium, 1 processing unit, region `uksouth`.\n"
        "- Node size `Standard_D4ds_v5`. This is inferred from `infra/cluster/aks.tf` line 51 at the run head; the "
        "run did not capture it.\n"
        f"- Every producer-subject pod ran on node `{node[0]}`.\n"
        f"- Confluent.Kafka assembly {candidates['C0']['managed_version']}, librdkafka "
        f"{candidates['C0']['native_version']}.\n"
        + "\n".join(f"- {phase} job window: {w['start']} to {w['end']}." for phase, w in JOB_WINDOWS.items()))

    add("## Mutation acceptance")
    fast, full = data["fast"], data["full"]
    add(f"- Acceptance: run [{fast['run_id']}]({REPO}/actions/runs/{fast['run_id']}), suite `fast`, on "
        f"`{fast['commit'][:8]}`: measurement complete, break passed, {fast['numerator']} of {fast['denominator']}.\n"
        f"- Full suite: run [{full['run_id']}]({REPO}/actions/runs/{full['run_id']}), suite `full`, on "
        f"`{full['commit'][:8]}`: measurement complete, break passed, {full['numerator']} of "
        f"{full['denominator']}. `prove` reported `equivalent` ([record]({ISSUE}8067094904)).\n"
        f"- [Hari's decision]({ISSUE}8063201964) treats the full-suite run as covering the acceptance commit, while "
        "the mutation inputs are equal at both.\n"
        f"- The relevance check of this pull request returned `{RELEVANCE['status']}` with no reasons.")

    add("## Not tested")
    add("Memory limits other than 4096 and 512 MiB; other payload sizes and rates; a stall caused by broker "
        "throttling instead of a network block; a stall present before the first connection; and which thread's "
        "allocation caused the kill.")
    add(NOT_TESTED_TEXT)

    add("## Sources")
    add(f"- [Run {RUN_NUM}]({RUN_URL}) at `{HEAD[:8]}`.\n"
        + "".join(f"- [`{path}`](../../{path})\n" for path, _ in REPO_PINS.values())
        + "- [ADR-024](../../docs/adr/ADR-024.md) and [the producer subject](../../docs/operations/"
          "k03-producer-subject.md).\n"
        + f"- [Results JSON]({REPORT_DATE}.json), written with this report by [make_results.py]"
          "(../../docs/operations/evidence/issue-982-k03-producer-verdict/make_results.py).\n"
        + "- The sources under P1 to P7.")
    return "\n\n".join(out) + "\n"


def build(directory):
    data = load(directory)
    check_validity(data)
    manifests = publication_manifests(data)
    rows = table(data)
    outcome = hypothesis({phase: [(r["status"], r["ending"]) for r in data["candidates"][phase]["repeats"]]
                          for phase in PHASES})
    check_outcome(rows, outcome)
    check_statements(data)
    base_row = git_show(BASE, "README.md").decode().split("\n")[80]
    row = readme_row(base_row, rows)
    outputs = {OUT_JSON: render_json(data, rows, outcome, manifests),
               OUT_MD: render_md(data, rows, outcome, manifests)}
    return outputs, base_row, row


def run(directory, check):
    outputs, base_row, row = build(directory)
    readme = ROOT / "README.md"
    lines = readme.read_bytes().decode().split("\n")
    if check:
        differing = [path for path, text in outputs.items()
                     if not (ROOT / path).is_file() or (ROOT / path).read_bytes() != text.encode()]
        if lines[80] != row:
            differing.append("README.md")
        need(not differing, "check", "differs: " + ", ".join(differing))
        print("PASS check")
        return
    need(lines[80] in (base_row, row), "R7", "README.md line 81 changed since the base commit")
    lines[80] = row
    for path, text in outputs.items():
        (ROOT / path).write_bytes(text.encode())
    readme.write_bytes("\n".join(lines).encode())
    print(row)


# --- self-test -------------------------------------------------------------------------------------------------------

def fixture():
    """This run's values for every field R2 and R6 read, built from the constants above."""
    data = {"candidates": {}, "pods": {}, "status": {}, "archives": {}}
    for phase in PHASES:
        repeats, pods = [], []
        oom = phase == "C1"
        for number, row in enumerate(EXPECTED[phase], 1):
            name = f"pod-{phase}-{number}"
            ends = {"producer": ("OOMKilled", 137) if oom else ("Completed", 0), "publisher": ("Completed", 0)}
            repeats.append({
                "repeat": number, "status": "complete_valid", "reasons": [], "ending": row[0],
                "pod": {"name": name, "uid": name, "producer_reason": ends["producer"][0],
                        "producer_exit_code": ends["producer"][1], "publisher_reason": ends["publisher"][0],
                        "publisher_exit_code": ends["publisher"][1]},
                "registration": {"memory_max": LIMIT_MIB[phase] * MIB, "server_gc": False},
                "produce": {"delivered_in_window": 0, "failed_terminals": {}}})
            pods.append({"name": name, "uid": name, "containers": {
                container: {"reason": ends[container][0], "exit_code": ends[container][1], "restart_count": 0,
                            "cpu_limit": "2" if container == "producer" else "1",
                            "memory_limit": MEMORY_LIMIT[phase] if container == "producer" else "1Gi"}
                for container in ("producer", "publisher")}})
        data["candidates"][phase] = {
            "status": "complete_valid", "gate": None, "synthetic": True, "scenario_id": SCENARIO, "run_id": RUN_ID,
            "source_commit": HEAD, "stall_mode": "after_warmup", "late_delivery_ms": 0,
            "managed_version": "2.16.0.0", "native_version": "2.16.0", "memory_limit_mib": LIMIT_MIB[phase],
            "phase": phase, "configuration_id": phase, "image_digests": {}, "repeats": repeats}
        data["pods"][phase] = pods
        data["status"][phase] = [{"policy_confirmed": True, "policy_deleted": True} for _ in range(5)]
        data["archives"][phase] = {"archive_complete": True, "gaps": [],
                                   "manifest_sha256": ARCHIVE_MANIFEST_SHA[phase]}
    for key, pinned in (("fast", FAST_SUMMARY), ("full", FULL_SUMMARY)):
        data[key] = {**pinned, "measurement_complete": True, "break_passed": True, "incomplete_reasons": []}
    return data


def self_test():
    count = [0]

    def expect(name, action, fails=False, equals=None):
        count[0] += 1
        try:
            value = action()
        except Failure as failure:
            need(fails, "self-test", f"{name} failed: {failure}")
            return str(failure)
        need(not fails, "self-test", f"{name} did not fail")
        if equals is not None:
            need(value == equals[0], "self-test", f"{name} gave {value!r}")
        return value

    # R1
    with tempfile.TemporaryDirectory() as folder:
        path = pathlib.Path(folder) / "input.bin"
        path.write_bytes(b"pinned input")
        pin = sha(b"pinned input")
        expect("R1 matching file", lambda: check_pin(path, pin))
        path.write_bytes(b"pinned inpuT")
        message = expect("R1 one byte changed", lambda: check_pin(path, pin), fails=True)
        need("input.bin" in message, "self-test", "R1 does not name the file")
        path.unlink()
        message = expect("R1 missing file", lambda: check_pin(path, pin), fails=True)
        need("input.bin" in message, "self-test", "R1 does not name the missing file")
    lines = ["# module.eventhubs.azurerm_eventhub_namespace.this[0*** will be created",
             "+ capacity                                  = 1", '+ location = "uksouth"', '+ sku = "Premium"']
    expect("R1 environment", lambda: check_environment(lines, (1, 2, 3, 4), "log"))
    expect("R1 capacity 2", lambda: check_environment([lines[0], "+ capacity = 2", *lines[2:]], (1, 2, 3, 4), "log"),
           fails=True)

    # R2
    def validity(change):
        data = fixture()
        change(data)
        check_validity(data)

    def repeat(data, phase, number):
        return data["candidates"][phase]["repeats"][number - 1]

    expect("R2 this run", lambda: validity(lambda d: None))
    expect("R2 invalid", lambda: validity(lambda d: repeat(d, "C1", 2).update(status="invalid")), fails=True)

    def drop(d):
        d["candidates"]["C1"]["repeats"].pop()
    expect("R2 four repeats", lambda: validity(drop), fails=True)
    for offset, fails in ((-1, True), (0, False), (1, True)):
        expect(f"R2 memory_max {offset:+d}",
               lambda: validity(lambda d: repeat(d, "C1", 1)["registration"].update(memory_max=536870912 + offset)),
               fails=fails)
    expect("R2 delivered", lambda: validity(lambda d: repeat(d, "C1", 1)["produce"].update(delivered_in_window=1)),
           fails=True)
    expect("R2 failed terminals", lambda: validity(
        lambda d: repeat(d, "C1", 1)["produce"].update(failed_terminals={"Local_MsgTimedOut": 1})), fails=True)
    expect("R2 pod exit code",
           lambda: validity(lambda d: d["pods"]["C1"][0]["containers"]["producer"].update(exit_code=0)), fails=True)
    expect("R2 policy_deleted", lambda: validity(lambda d: d["status"]["C0"][4].update(policy_deleted=False)),
           fails=True)
    expect("R2 archive gap", lambda: validity(lambda d: d["archives"]["C0"].update(gaps=["x"])), fails=True)
    expect("R2 break_passed", lambda: validity(lambda d: d["full"].update(break_passed=False)), fails=True)
    expect("R2 server_gc", lambda: validity(lambda d: repeat(d, "C1", 1)["registration"].update(server_gc=True)),
           fails=True)
    expect("R2 policy_confirmed", lambda: validity(lambda d: d["status"]["C0"][4].update(policy_confirmed=False)),
           fails=True)
    expect("R2 archive_complete",
           lambda: validity(lambda d: d["archives"]["C0"].update(archive_complete=False)), fails=True)
    expect("R2 suite fast", lambda: validity(lambda d: d["full"].update(suite="fast")), fails=True)
    expect("R2 full commit", lambda: validity(lambda d: d["full"].update(commit=FAST_SUMMARY["commit"])),
           fails=True)

    # R6
    def outcome_rows(accepted):
        rows = {phase: [dict(zip(FIELDS, row, strict=True)) for row in EXPECTED[phase]] for phase in PHASES}
        rows["C1"][1]["accepted"] = accepted
        return rows
    for accepted, fails in ((7242, True), (7243, False), (7244, True)):
        expect(f"R6 accepted {accepted}", lambda: check_outcome(outcome_rows(accepted), "holds"), fails=fails)

    # R3
    def endings(c0=None, c1=None, lengths=(5, 5)):
        values = {"C0": [("complete_valid", _Q)] * lengths[0], "C1": [("complete_valid", _O)] * lengths[1]}
        for phase, changes in (("C0", c0 or {}), ("C1", c1 or {})):
            for number, ending in changes.items():
                values[phase][number - 1] = ("complete_valid", ending)
        return values
    cases = [
        ("holds", endings(), "holds"),
        ("one C1 queue full", endings(c1={3: _Q}), "contradicted"),
        ("all C1 queue full", endings(c1={n: _Q for n in range(1, 6)}), "contradicted"),
        ("C0 oom", endings(c0={2: _O}), "control_failed"),
        ("C0 neither and C1 queue full", endings(c0={2: "neither"}, c1={3: _Q}), "control_failed"),
        ("C1 managed_oom", endings(c1={4: "managed_oom"}), "inconclusive"),
        ("C1 neither", endings(c1={4: "neither"}), "inconclusive"),
        ("C1 managed_oom and queue full", endings(c1={4: "managed_oom", 5: _Q}), "contradicted"),
        ("four C1", endings(lengths=(5, 4)), "inconclusive"),
        ("four C0 with neither", endings(c0={1: "neither"}, lengths=(4, 5)), "inconclusive"),
        ("no repeats", {}, "inconclusive"),
    ]
    for name, values, wanted in cases:
        expect(f"R3 {name}", lambda: hypothesis(values), equals=(wanted,))

    # R4
    for outcome, wanted in (("holds", "confirmed"), ("contradicted", "contradicted"),
                            ("control_failed", "untestable"), ("inconclusive", None)):
        count[0] += 1
        need(verdict(outcome) == wanted, "self-test", f"R4 {outcome}")

    # R5
    identity = {"schema_version": 1, "run_id": "r"}

    def solve(process="ended", before=0, after=0, corrupt=False):
        built = manifest_bytes(identity, process, "published", 10, "ab", before, after)
        digest = sha(built)
        if corrupt:
            digest = ("0" if digest[0] != "0" else "1") + digest[1:]
        return solve_manifest(identity, 10, "ab", len(built), digest)["producer_process"]
    expect("R5 ended", solve, equals=("ended",))
    expect("R5 not_observed", lambda: solve(process="not_observed"), fails=True)
    expect("R5 oom_kill_after 1", lambda: solve(after=1), fails=True)
    expect("R5 one digit changed", lambda: solve(corrupt=True), fails=True)

    # R7
    base = f"| K03 | {OLD_PRODUCER} | {OLD_VERDICT} | {OLD_LINK} |"
    rows = {phase: [dict(zip(FIELDS, row, strict=True)) for row in EXPECTED[phase]] for phase in PHASES}
    expect("R7 text missing", lambda: readme_row(base.replace(OLD_LINK, ""), rows), fails=True)
    expect("R7 text twice", lambda: readme_row(base + OLD_LINK, rows), fails=True)

    # 3.3.3
    for value, wanted in ((536870912, "512.0"), (474677248, "452.7"), (479985664, "457.8"), (0, "0.0"),
                          (52428, "0.0"), (52429, "0.1")):
        expect(f"MiB {value}", lambda: mib(value), equals=(wanted,))
    print(f"PASS self-test: {count[0]} predicate checks")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--inputs", type=pathlib.Path)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    try:
        if args.self_test:
            self_test()
        elif args.inputs:
            run(args.inputs, args.check)
        else:
            parser.error("give --inputs DIR or --self-test")
    except Failure as failure:
        print(f"FAIL {failure}")
        sys.exit(1)


if __name__ == "__main__":
    main()
