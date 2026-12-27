#!/usr/bin/env python3
"""Writes the K03 heap-limit evidence pack and proposed verdict for scenario.yml run 52096352609.

Run it with `python3 -I`. The inputs are the six artifact ZIPs and two job logs of the run and the summary ZIPs of the
two C5 mutation runs of the publication gates, all downloaded to one directory outside the repository (INPUTS names
the files).

  make_results.py --inputs DIR               check everything, write results/K03/2026-12-27.json and .md and the
                                             K03 row of README.md, and print the row
  make_results.py --inputs DIR --check       re-render and require equality with the committed files
  make_results.py --self-test                check the rule predicates at, below and above each boundary

Every measured number in the files is computed here from the pinned inputs and the rules of
scenarios/K03-heap-limit/expected.yaml. Typed values are not guarded by --check: the job windows, the artifact expiry,
the run's attempt, event, ref, creation time and conclusion, the rehearsal records, the cleanup lines, the cited source
lines, the `prove` result, the Timeout identities and the mutation relevance result. Each is recorded in receipt.md. A failure prints `FAIL <check>: <reason>` and exits 1.
The generator reads no network and holds no secret.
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
RUN_NUM = 52096352609
RUN_URL = f"{REPO}/actions/runs/{RUN_NUM}"
RUN_ID = "k03-heap-limit-52096352609-1"
SCENARIO = "K03-heap-limit"
HEAD = "7d50e6c4fdac3a20b006238e2b3a1388dc60324f"
BASE = "8224e52dab052c94884113a8ebe91a4fc8074ae3"
MUTATION_COMMIT = "78819d6ba450e1d67b5fc7804b46aa412be8091f"
RUN_CREATED = "2026-12-27T10:40:43Z"
REPORT_DATE = "2026-12-27"
OUT_JSON = f"results/K03/{REPORT_DATE}.json"
OUT_MD = f"results/K03/{REPORT_DATE}.md"
ISSUE = f"{REPO}/issues/1024#issuecomment-"
PHASES = ("C0", "C1")
MIB = 1048576
MEMORY_LIMIT_MIB = 512
QUEUE_LIMIT_KBYTES = 217088
PERCENT = {"C0": None, "C1": 47}
DEFAULT_PERCENT = 75
GC_VARIABLE = "DOTNET_GCHeapHardLimitPercent"
GC_ENVIRONMENT = {"C0": {}, "C1": {GC_VARIABLE: "0x2F"}}
AVAILABLE_BYTES = {"C0": 402653184, "C1": 252329328}
PAYLOAD_BYTES = 65536
RATE = 200
WINDOW_SECONDS = 120
ENDINGS = ("oom_killed", "managed_oom", "survived", "queue_not_full")

# Name, source and SHA-256 of every pinned input, from section 1 of the plan.
INPUTS = [
    ("k03-heap-limit-C0-candidate-52096352609-1.zip", "artifact 17972723790",
     "1171a39d2edf558774ffc441cdc0aaf4b9048e04cbe3894427bb0faef58668ad"),
    ("k03-heap-limit-C1-candidate-52096352609-1.zip", "artifact 17976437497",
     "13734b2f3fd93e5d923433cb4767c38752e6228114b1e090da29215a15d7fa8a"),
    ("k03-heap-limit-C0-archive-52096352609-1.zip", "artifact 17973019171",
     "001ab527e75d1f4cf7afea9b66932a14600b667dd1d03c5d9b7812b3bb87741a"),
    ("k03-heap-limit-C1-archive-52096352609-1.zip", "artifact 17977295708",
     "67b66349125562d7d2708e6012c7276261cd6ffe3a210d9aac405193fc6c3dea"),
    ("k03-heap-limit-C0-pods-52096352609-1.zip", "artifact 17973755858",
     "cfba4e2445c1c78545c4464e7271469193139c748061ce58c345d89236df81bd"),
    ("k03-heap-limit-C1-pods-52096352609-1.zip", "artifact 17976367687",
     "8e5769387f570bcb65279b9060f615375de5e3fbf8b0cec7460e982b9e2868bf"),
    ("probe.log", "job 161086776335", "17ace9ea2e29c2a6c4ea95e952a90963400ce71fc7fb1ee1d1d05d91abec52a4"),
    ("full-C3.log", "job 161110398734", "879f7597cbfb3acb4a60f4da0130069f13fa17ecc63413a2e8ad0f1cc970bd83"),
    ("c5-summary-52074046038-1.zip", "artifact 17964022215",
     "d460540ff75d9f8d12fa6f711322d78ba43e59596686cad4809b4b6a99ad7d66"),
    ("c5-summary-52079986856-1.zip", "artifact 17970651763",
     "f6a221358905f42e8b4ba7a3f2e75284b65e83bf8a95486b2bbe90a9fc890537"),
]
ARTIFACT_IDS = [source.split()[1] for _, source, _ in INPUTS[:6]]

REPO_PINS = {
    "expected_outcome": ("scenarios/K03-heap-limit/expected.yaml",
                         "f3dc95891ff10460a7cd72c28431a28d5d3b53aacb5920186848fdcbdd28de22"),
    "scenario_definition": ("scenarios/K03-heap-limit/scenario.yaml",
                            "51c48f7753b50c823e777b5363db2b80c6d45201de3c20188067004015ba0d4c"),
    "profile": ("scenarios/profiles/k03-producer.yaml",
                "b6cc82b458ad64ef45d58e1130ec4e0eec5ddacd26c9022492d9f312c728a618"),
}

# Line numbers (1-based) of the namespace's plan lines in each job log, colour escapes stripped.
ENVIRONMENT_LINES = {"probe.log": (1612, 1615, 1624, 1630), "full-C3.log": (1432, 1435, 1444, 1450)}
JOB_WINDOWS = {"C0": {"job": 161086776335, "name": "probe", "start": "2026-12-27T11:00:48Z",
                      "end": "2026-12-27T11:46:30Z"},
               "C1": {"job": 161110398734, "name": "full-C3", "start": "2026-12-27T12:06:35Z",
                      "end": "2026-12-27T12:54:42Z"}}
ARCHIVE_MANIFEST_SHA = {"C0": "6188fba626cd6cc7f90eab4ad7a32fd60cef2be8c3a9999eab560b3dc60e016f",
                        "C1": "1357485789b930bc30adb06c3b217a36fd211da69ca375ecc453d71c5130e3e0"}
REHEARSALS = [
    {"dispatch_run": 51916273839, "kind": "trial", "commit": "53df41cecc87a146e7a94855d77767d53b471d17",
     "rehearsal_run": 51915192453, "rehearsal_ended": "2026-12-26T07:34:02Z",
     "dispatch_created": "2026-12-26T07:35:06Z"},
    {"dispatch_run": RUN_NUM, "kind": "scenario", "commit": HEAD, "rehearsal_run": 52089662303,
     "rehearsal_ended": "2026-12-27T09:51:21Z", "dispatch_created": RUN_CREATED},
]
SUMMARY = {"commit": MUTATION_COMMIT, "measurement_complete": True, "break_passed": True, "incomplete_reasons": [],
           "numerator": 13379, "denominator": 16865}
FAST_SUMMARY = {**SUMMARY, "suite": "fast", "run_id": "52074046038"}
FULL_SUMMARY = {**SUMMARY, "suite": "full", "run_id": "52079986856"}
PROVE_SOURCE = f"{REPO}/issues/1023#issuecomment-8118299579"
TIMEOUTS = [
    {"file": "src/Parchwell.Verifier/Judge/PhaseJudge.cs", "line": 46, "replacement": "number--"},
    {"file": "src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgement.cs", "line": 288,
     "replacement": "length - 1"},
]
RELEVANCE = {"reasons": [], "status": "not_applicable"}

# The per-repeat table of plan section 1.1. A recomputed value that differs stops the generator (R6).
FIELDS = ("ending", "prepared", "accepted", "queue_full", "first_queue_full_ms", "last_prepared_ms", "after_full_ms",
          "max_memory_current", "max_memory_peak", "max_memory_stat_anon", "max_gc_total_memory", "max_gc_heap_size",
          "max_gc_committed", "collections", "client_errors", "broker_maximum")
_D = {"Local_AllBrokersDown": 1}
EXPECTED = {
    "C0": [("oom_killed", p, 3392, q, f, last, after, cur, peak, anon, total, heap, committed, "15/12/3", {}, broker)
           for p, q, f, last, after, cur, peak, anon, total, heap, committed, broker in (
               (4738, 1346, 16961, 23684, 6723, "510.5", "510.5", "491.0", "244.7", "217.2", "240.1", 1),
               (4840, 1448, 16962, 24195, 7233, "510.2", "510.2", "490.8", "248.5", "216.9", "244.0", 1),
               (4718, 1326, 16960, 23585, 6625, "511.9", "512.0", "492.8", "246.2", "217.1", "240.1", 2),
               (4738, 1346, 16961, 23684, 6723, "511.8", "512.0", "494.3", "248.0", "217.1", "240.1", 1),
               (4735, 1343, 16961, 23669, 6708, "511.8", "512.0", "495.0", "248.5", "217.0", "240.1", 1))],
    "C1": [("survived", 24000, 3392, 20608, 16961, last, after, cur, peak, anon, total, heap, committed, coll, _D, 1)
           for last, after, cur, peak, anon, total, heap, committed, coll in (
               (119994, 103033, "497.5", "497.5", "475.6", "229.8", "215.4", "237.4", "99/96/6"),
               (119994, 103033, "499.9", "500.3", "477.3", "230.0", "215.4", "237.4", "99/96/6"),
               (119994, 103033, "496.4", "496.4", "473.7", "229.8", "215.5", "237.1", "102/101/4"),
               (119994, 103033, "499.7", "500.2", "477.3", "229.8", "215.5", "237.4", "99/96/6"),
               (119995, 103034, "499.9", "499.9", "477.3", "230.0", "215.5", "237.4", "99/96/6"))],
}

MEMORY_KEYS = ("memory_current", "memory_peak", "memory_stat_anon", "memory_stat_file", "msg_size")
GC_BYTES = ("gc_total_memory_bytes", "gc_heap_size_bytes", "gc_committed_bytes")
GC_COUNTS = ("gc_gen0_collections", "gc_gen1_collections", "gc_gen2_collections")

# README, the K03 row (plan 3.1).
OLD_TAIL = "The GC heap hard limit is not tested yet; the GC mode is not tested. Five repeats each; synthetic workload."
OLD_VERDICT = "consumer: confirmed; producer: confirmed"
OLD_LINK = "[producer report](results/K03/2026-12-25.md)"

# Plan 3.3.4 (Q3), exactly.
REPLACES_TEXT = (
    "The published [producer report](2026-12-25.md) says that the redesigned test of the heap hard limit has not run "
    "and that its limits are not decided. This report replaces that statement. The GC mode is still not tested.")

# The rules of expected.yaml that the report quotes. Each must occur in the pinned file.
RULES = {
    "H1_default_is_killed": {
        "question": "With a queue limit that fits the pod, is the producer with the default heap limit killed for "
                    "memory?",
        "holds_when": "All 5 repeats of C0 and of C1 are counted, and at least one C0 ending is oom_killed.",
        "contradicted_when": "All 5 repeats of C0 and of C1 are counted, and every C0 ending is survived.",
    },
    "H2_lowered_limit_survives": {
        "question": "Does the same producer survive with a heap limit of 47 percent?",
        "holds_when": "All 5 repeats of C0 and of C1 are counted, every C0 ending is oom_killed, and every C1 ending "
                      "is survived.",
        "contradicted_when": "H1 holds, and at least one C1 ending is oom_killed or managed_oom.",
        "not_decided_when": "H1 is contradicted, because there is then no kill to prevent.",
    },
}


class Failure(Exception):
    pass


def need(condition, check, reason):
    if not condition:
        raise Failure(f"{check}: {reason}")


def one_decimal(value):
    return str(value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def mib(value):
    return one_decimal(Decimal(value) / Decimal(MIB))


def secs(milliseconds):
    return one_decimal(Decimal(milliseconds) / Decimal(1000))


def span(values):
    low, high = min(values, key=Decimal), max(values, key=Decimal)
    return str(low) if low == high else f"{low} to {high}"


def lifetime(start, end):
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
    resource, capacity, location, sku = (re.sub(r"\x1b\[[0-9;]*m", "", lines[n - 1]).rstrip() for n in numbers)
    need("module.eventhubs.azurerm_eventhub_namespace.this[0" in resource and "will be created" in resource,
         "R1", f"{name} line {numbers[0]} is not the namespace plan")
    need(re.search(r"\bcapacity\s+= 1$", capacity), "R1", f"{name} line {numbers[1]} is not capacity 1")
    need(re.search(r'"uksouth"$', location), "R1", f"{name} line {numbers[2]} is not uksouth")
    need(re.search(r'"Premium"$', sku), "R1", f"{name} line {numbers[3]} is not Premium")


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
    expected_text = " ".join(git_show(HEAD, REPO_PINS["expected_outcome"][0]).decode().split())
    for rule in RULES.values():
        for text in rule.values():
            need(text in expected_text, "R1", f"expected.yaml does not hold {text!r}")

    data = {"candidates": {}, "pods": {}, "status": {}, "archives": {}, "pod_paths": {}, "safety_stop": []}
    for phase in PHASES:
        files = read_zip(directory / f"k03-heap-limit-{phase}-candidate-{RUN_NUM}-1.zip")
        data["candidates"][phase] = json.loads(files["candidate.json"])
        pods = read_zip(directory / f"k03-heap-limit-{phase}-pods-{RUN_NUM}-1.zip")
        status = json.loads(pods["phase-status.json"])
        data["status"][phase] = [mode["producer_subject"] for mode in status["modes"]
                                 if mode["mode"] == "producer-subject"]
        data["safety_stop"].append(status["safety_stop"])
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
            need(phase == "C1" or pods[paths[1]] == b"", "R2", f"{folder} producer log is not empty")
            data["pod_paths"][phase].append(paths)
        files = read_zip(directory / f"k03-heap-limit-{phase}-archive-{RUN_NUM}-1.zip")
        raw = files["archive-manifest.json"]
        manifest = json.loads(raw)
        data["archives"][phase] = {
            "archive_complete": manifest["archive_complete"], "gaps": manifest["gaps"], "raw": raw,
            "objects": manifest["objects"], "totals": manifest["totals"]}
    for key, name in (("fast", "c5-summary-52074046038-1.zip"), ("full", "c5-summary-52079986856-1.zip")):
        data[key] = json.loads(read_zip(directory / name)["summary.json"])
    return data


def pod_record(item):
    """Only the fields the report needs: the pod's other environment values are never copied."""
    states = {c["name"]: c for c in item["status"]["containerStatuses"]}
    specs = {c["name"]: c for c in item["spec"]["containers"]}
    record = {"name": item["metadata"]["name"], "uid": item["metadata"]["uid"], "node": item["spec"]["nodeName"],
              "phase": item["status"]["phase"],
              "gc_variables": {e["name"]: e.get("value") for e in specs["producer"].get("env", [])
                               if "GC" in e["name"]},
              "containers": {}}
    for container in ("producer", "publisher"):
        ended = states[container]["state"]["terminated"]
        limits = specs[container]["resources"]["limits"]
        record["containers"][container] = {
            "reason": ended["reason"], "exit_code": ended["exitCode"], "started_at": ended["startedAt"],
            "finished_at": ended["finishedAt"], "lifetime_seconds": lifetime(ended["startedAt"], ended["finishedAt"]),
            "memory_limit": limits["memory"], "cpu_limit": limits["cpu"],
            "restart_count": states[container]["restartCount"]}
    return record


# --- R2 validity -----------------------------------------------------------------------------------------------------

def check_validity(data, manifest_pins=ARCHIVE_MANIFEST_SHA):
    candidates = data["candidates"]
    need(candidates["C0"]["image_digests"] == candidates["C1"]["image_digests"], "R2", "image digests differ")
    for phase in PHASES:
        candidate = candidates[phase]
        header = {"status": "complete_valid", "gate": None, "synthetic": True, "scenario_id": SCENARIO,
                  "run_id": RUN_ID, "source_commit": HEAD, "stall_mode": "after_warmup", "late_delivery_ms": 0,
                  "managed_version": "2.16.0.0", "native_version": "2.16.0", "memory_limit_mib": MEMORY_LIMIT_MIB,
                  "phase": phase, "configuration_id": phase,
                  "heap_limit": {"queue_limit_kbytes": QUEUE_LIMIT_KBYTES, "percent": PERCENT[phase]}}
        for key, value in header.items():
            need(candidate[key] == value, "R2", f"{phase} {key} is {candidate[key]!r}")
        repeats = candidate["repeats"]
        need([r["repeat"] for r in repeats] == [1, 2, 3, 4, 5], "R2", f"{phase} does not hold repeats 1 to 5")
        for repeat, pod, status in zip(repeats, data["pods"][phase], data["status"][phase], strict=True):
            where = f"{phase} repeat {repeat['repeat']}"
            registration = repeat["registration"]
            need(repeat["status"] == "complete_valid" and repeat["reasons"] == [], "R2", f"{where} is not valid")
            need(registration["memory_max"] == MEMORY_LIMIT_MIB * MIB, "R2", f"{where} memory_max")
            need(registration["server_gc"] is False, "R2", f"{where} server_gc")
            need(registration["gc_environment"] == GC_ENVIRONMENT[phase], "R2", f"{where} gc_environment")
            need(registration["gc_total_available_memory_bytes"] == AVAILABLE_BYTES[phase], "R2",
                 f"{where} gc_total_available_memory_bytes")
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
            need((producer["cpu_limit"], producer["memory_limit"]) == ("2", "512Mi"), "R2", f"{where} producer limits")
            need((publisher["cpu_limit"], publisher["memory_limit"]) == ("1", "1Gi"), "R2",
                 f"{where} publisher limits")
            need(pod["gc_variables"] == GC_ENVIRONMENT[phase], "R2", f"{where} pod GC variables")
            need(status["policy_confirmed"] is True and status["policy_deleted"] is True, "R2", f"{where} policy")
        archive = data["archives"][phase]
        need(archive["archive_complete"] is True and archive["gaps"] == [], "R2", f"{phase} archive")
        need(sha(archive["raw"]) == manifest_pins[phase], "R2", f"{phase} archive manifest hash")
    for key, pinned in (("fast", FAST_SUMMARY), ("full", FULL_SUMMARY)):
        for field, value in pinned.items():
            need(data[key][field] == value, "R2", f"{key} summary {field} is {data[key][field]!r}")


# --- R3, R4 rules ----------------------------------------------------------------------------------------------------

def hypotheses(repeats):
    """`repeats` maps each configuration to a list of (status, ending); returns the outcomes of H1 and H2."""
    counted = {phase: [ending for status, ending in repeats.get(phase, []) if status == "complete_valid"]
               for phase in PHASES}
    complete = all(len(counted[phase]) >= 5 for phase in PHASES)
    c0, c1 = counted["C0"], counted["C1"]
    if not complete:
        h1 = "inconclusive"
    elif "oom_killed" in c0:
        h1 = "holds"
    elif all(ending == "survived" for ending in c0):
        h1 = "contradicted"
    else:
        h1 = "inconclusive"
    if h1 == "contradicted":
        h2 = "not_decided"
    elif h1 == "holds" and ("oom_killed" in c1 or "managed_oom" in c1):
        h2 = "contradicted"
    elif complete and all(e == "oom_killed" for e in c0) and all(e == "survived" for e in c1):
        h2 = "holds"
    else:
        h2 = "inconclusive"
    return h1, h2


def verdict(h1, h2):
    if h1 == "holds" and h2 == "holds":
        return "confirmed"
    return "contradicted" if "contradicted" in (h1, h2) else None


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
        for repeat in data["candidates"][phase]["repeats"]:
            produce, maximum = repeat["produce"], repeat["memory"]["maximum"]
            rows[phase].append(dict(zip(FIELDS, (
                repeat["ending"], produce["prepared"], produce["accepted"],
                produce["rejections"].get("Local_QueueFull", 0), produce["first_queue_full_ms"],
                produce["last_prepared_ms"], produce["last_prepared_ms"] - produce["first_queue_full_ms"],
                mib(maximum["memory_current"]), mib(maximum["memory_peak"]), mib(maximum["memory_stat_anon"]),
                *(mib(maximum[key]) for key in GC_BYTES),
                "/".join(str(maximum[key]) for key in GC_COUNTS),
                repeat["client_errors"], repeat["broker_count"]["maximum"]), strict=True)))
    return rows


def check_outcome(rows, h1, h2):
    for phase in PHASES:
        need(len(rows[phase]) == len(EXPECTED[phase]), "R6", f"{phase} row count")
        for number, (row, expected) in enumerate(zip(rows[phase], EXPECTED[phase]), 1):
            for field, value in zip(FIELDS, expected, strict=True):
                need(row[field] == value, "R6", f"{phase} repeat {number} {field} is {row[field]!r}")
    need((h1, h2) == ("holds", "holds"), "R6", f"H1 is {h1} and H2 is {h2}")
    need(verdict(h1, h2) == "confirmed", "R6", "the verdict is not confirmed")


def check_statements(data):
    """Facts that the report states in words and that no table row carries (plan 3.3.2 items 4, 6 and 7)."""
    limit = MEMORY_LIMIT_MIB * MIB
    for phase in PHASES:
        for repeat, pod in zip(data["candidates"][phase]["repeats"], data["pods"][phase], strict=True):
            where = f"{phase} repeat {repeat['repeat']}"
            produce, producer = repeat["produce"], pod["containers"]["producer"]
            need(produce["rejections"] == {"Local_QueueFull": produce["prepared"] - produce["accepted"]}, "R6",
                 f"{where} holds another rejection")
            need(produce["accepted"] == produce["accepted_before_queue_full"] == produce["outstanding_max"], "R6",
                 f"{where} queue did not stay full")
            need(repeat["pod"]["policy_late"] is False, "R6", f"{where} policy_late")
            need((pod["containers"]["publisher"]["reason"], pod["containers"]["publisher"]["exit_code"])
                 == ("Completed", 0), "R6", f"{where} publisher end")
            if phase == "C0":
                need(pod["phase"] == "Failed" and (producer["reason"], producer["exit_code"]) == ("OOMKilled", 137),
                     "R6", f"{where} was not OOMKilled")
                peak = repeat["memory"]["maximum"]["memory_peak"]
                need(peak == limit if repeat["repeat"] >= 3 else peak < limit, "R6", f"{where} peak")
                need(repeat["memory"]["last"]["msg_size"] < produce["accepted"] * PAYLOAD_BYTES, "R6",
                     f"{where} msg_size")
                need(produce["last_prepared_ms"] < 30000, "R6", f"{where} ran longer than the text says")
            else:
                need(pod["phase"] == "Succeeded" and (producer["reason"], producer["exit_code"]) == ("Completed", 0),
                     "R6", f"{where} did not complete")
                need(produce["prepared"] == RATE * WINDOW_SECONDS, "R6", f"{where} prepared")
    nodes = {pod["node"] for phase in PHASES for pod in data["pods"][phase]}
    need(len(nodes) == 1, "R6", "the producer pods ran on more than one node")
    need(data["safety_stop"] == [False, False], "R6", "safety_stop")


# --- R7 README -------------------------------------------------------------------------------------------------------

def facts(rows):
    """The computed values that the row, the title and the opening share."""
    return {"queue": QUEUE_LIMIT_KBYTES // 1024, "limit": MEMORY_LIMIT_MIB, "low": PERCENT["C1"],
            "default": DEFAULT_PERCENT, "window": WINDOW_SECONDS,
            "peaks": span([r["max_memory_peak"] for r in rows["C1"]])}


def heap_text(rows):
    f = facts(rows)
    return (
        f"Heap limit: with delivery stalled the same way, a producer that creates a new payload for each message, at a "
        f"{f['limit']} MiB memory limit and with its queue capped at {f['queue']} MiB, was killed for memory "
        f"(`OOMKilled`, exit code 137) in all five repeats with the default .NET GC heap hard limit ({f['default']} "
        f"percent of the memory limit), after `Produce` had reported `Local_QueueFull`; with the heap hard limit at "
        f"{f['low']} percent it survived its {f['window']} s window in all five, with a largest sampled memory of "
        f"{f['peaks']} MiB. This holds for these numbers only and is not a rule for sizing a heap limit. The producer "
        f"kept offering messages after its queue was full; one that slows down or stops then was not tested. "
        f"Workstation against server GC was not tested. Five repeats each; synthetic workload.")


def k03_row(readme):
    found = [line for line in readme.split("\n") if line.startswith("| K03 |")]
    need(len(found) == 1, "R7", f"README.md holds {len(found)} K03 rows")
    return found[0]


def readme_row(base_readme, rows):
    """Returns the base row and the new row."""
    base_row = k03_row(base_readme)
    replacements = ((OLD_TAIL, heap_text(rows)), (OLD_VERDICT, f"{OLD_VERDICT}; heap limit: confirmed"),
                    (OLD_LINK, f"{OLD_LINK}, [heap limit report]({OUT_MD})"))
    for old, _ in replacements:
        need(base_row.count(old) == 1, "R7", f"{old!r} occurs {base_row.count(old)} times")
    row = base_row
    for old, value in replacements:
        row = row.replace(old, value)
    return base_row, row


def write_row(readme, base_row, row):
    current = k03_row(readme)
    need(current in (base_row, row), "R7", "the K03 row of README.md changed since the base commit")
    return "\n".join(row if line == current else line for line in readme.split("\n"))


# --- rendering -------------------------------------------------------------------------------------------------------

def per_repeat(data, build):
    return {phase: [{"repeat": repeat["repeat"], **build(phase, repeat, pod)}
                    for repeat, pod in zip(data["candidates"][phase]["repeats"], data["pods"][phase], strict=True)]
            for phase in PHASES}


def ending_counts(data):
    return {phase: {ending: sum(r["ending"] == ending for r in data["candidates"][phase]["repeats"])
                    for ending in ENDINGS} for phase in PHASES}


def mutation_record(data, key):
    summary = data[key]
    pin = INPUTS[8 if key == "fast" else 9][2]
    return {"run": int(summary["run_id"]), **{field: summary[field] for field in
            ("commit", "suite", "measurement_complete", "break_passed", "numerator", "denominator")},
            "summary_zip_sha256": pin}


def render_json(data, rows, h1, h2, manifests):
    candidates = data["candidates"]
    counts = ending_counts(data)

    def repeat_record(phase, repeat, pod):
        produce = repeat["produce"]
        payload = produce["accepted"] * PAYLOAD_BYTES
        return {"ending": repeat["ending"], "prepared": produce["prepared"], "accepted": produce["accepted"],
                "accepted_payload_bytes": payload, "accepted_payload_mib": mib(payload),
                "queue_full_rejections": produce["rejections"].get("Local_QueueFull", 0),
                "first_queue_full_ms": produce["first_queue_full_ms"],
                "last_prepared_ms": produce["last_prepared_ms"],
                "after_full_ms": produce["last_prepared_ms"] - produce["first_queue_full_ms"],
                "delivered_in_window": produce["delivered_in_window"]}

    def memory_record(phase, repeat, pod):
        result = {}
        for which in ("last", "maximum"):
            result[which] = {key: mib(repeat["memory"][which][key]) for key in MEMORY_KEYS}
        result["last"]["statistics_age_ms"] = repeat["memory"]["last"]["statistics_age_ms"]
        return result

    def gc_record(phase, repeat, pod):
        registration = repeat["registration"]
        result = {key: registration[key] for key in ("server_gc", "gc_total_available_memory_bytes",
                                                     "gc_environment")}
        for which in ("last", "maximum"):
            sample = repeat["memory"][which]
            result[which] = {**{key: sample[key] for key in GC_COUNTS}, **{key: mib(sample[key]) for key in GC_BYTES}}
        return result

    container_keys = ("reason", "exit_code", "started_at", "finished_at", "lifetime_seconds", "memory_limit",
                      "cpu_limit")

    def producer_record(phase, repeat, pod):
        return {"pod_phase": pod["phase"], **{k: pod["containers"]["producer"][k] for k in container_keys}}

    def publisher_record(phase, repeat, pod):
        return {k: pod["containers"]["publisher"][k] for k in container_keys}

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
        "item": "K03", "dispatch": "heap-limit", "scenario_id": SCENARIO, "workload": "synthetic",
        "run": {"workflow_run_id": RUN_NUM, "attempt": 1, "event": "workflow_dispatch", "ref": "main",
                "head_sha": HEAD, "created_at": RUN_CREATED, "conclusion": "success", "run_id": RUN_ID},
        **{key: {"path": path, "sha256": pin} for key, (path, pin) in REPO_PINS.items()},
        "proposed_verdict": verdict(h1, h2),
        "rule": "scenarios/K03-heap-limit/expected.yaml verdict.confirmed_when: H1 and H2 hold.",
        "hypotheses": {"H1_default_is_killed": {"outcome": h1, "endings": counts},
                       "H2_lowered_limit_survives": {"outcome": h2, "endings": counts}},
        "configurations": {phase: {
            "memory_limit_mib": candidates[phase]["memory_limit_mib"],
            "queue_limit_kbytes": candidates[phase]["heap_limit"]["queue_limit_kbytes"],
            "heap_limit_percent": candidates[phase]["heap_limit"]["percent"],
            "heap_limit_source": "runtime default" if phase == "C0" else f"{GC_VARIABLE}=0x2F"} for phase in PHASES},
        "repeats": per_repeat(data, repeat_record),
        "memory_mib": per_repeat(data, memory_record),
        "gc_heap": per_repeat(data, gc_record),
        "producer_container": per_repeat(data, producer_record),
        "publisher_container": per_repeat(data, publisher_record),
        "publication_manifest": {
            "method": "rebuilt from ProducerSubjectPublisher.cs and matched to the archived length and SHA-256",
            **manifests},
        "recorded_only": {
            "client_errors": per_repeat(data, lambda p, r, d: {"client_errors": r["client_errors"]}),
            "broker_count": per_repeat(data, lambda p, r, d: {"broker_count": r["broker_count"]})},
        "verifier_counts": "not applicable",
        "validity": validity,
        "archives": {phase: {"archive_complete": a["archive_complete"], "gaps": a["gaps"],
                             "objects": len(a["objects"]), "manifest_sha256": sha(a["raw"])}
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
            "full_suite": {**mutation_record(data, "full"), "prove": "equivalent", "source": PROVE_SOURCE},
            "timeout_identities": TIMEOUTS,
            "relevance_check": RELEVANCE},
        "gc_mode": "not tested",
        "inputs": [{"name": name, "source": source, "sha256": pin} for name, source, pin in INPUTS],
    }
    document = {"publication": publication, "candidates": candidates}
    return json.dumps(document, indent=2, ensure_ascii=True) + "\n"


def md_table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows]
    return "\n".join(lines)


def title(rows):
    f = facts(rows)
    return (f"# K03 heap limit: with a {f['queue']} MiB queue in a {f['limit']} MiB container, the default .NET heap "
            f"limit still let the producer be killed for memory in every repeat; a {f['low']} percent limit "
            f"prevented it")


def opening(rows, outcome):
    f = facts(rows)
    return (
        f"In run {RUN_NUM} on Event Hubs Premium, with delivery stalled by a network policy, a producer with a "
        f"{f['limit']} MiB memory limit and a queue capped at {f['queue']} MiB was killed for memory (`OOMKilled`, exit "
        f"code 137) in all five repeats with the default .NET GC heap hard limit, {f['default']} percent of the memory "
        f"limit, and survived its {f['window']} s window in all five with the limit at {f['low']} percent, so the "
        f"proposed verdict is `{outcome}`. The finding holds for these numbers only and is not a rule for sizing a "
        f"heap limit: the surviving producer's largest sampled memory was {f['peaks']} MiB of {f['limit']}, and in the "
        f"trial that chose the numbers, a queue limit 4 MiB higher ended the lowered setting in a managed "
        f"out-of-memory error. An OOM kill does not show which allocation caused it, surviving does not mean that the "
        f"queued messages were delivered, workstation against server GC was not tested, and the workload is "
        f"synthetic.")


def render_md(data, rows, h1, h2, manifests):
    candidates = data["candidates"]
    repeats = {phase: candidates[phase]["repeats"] for phase in PHASES}
    c0, c1 = rows["C0"], rows["C1"]
    f = facts(rows)
    low = PERCENT["C1"]
    counts = ending_counts(data)
    outcome = verdict(h1, h2)
    after_c0 = span([secs(r["after_full_ms"]) for r in c0])
    after_c1 = span([secs(r["after_full_ms"]) for r in c1])
    last_c0 = span([secs(r["last_prepared_ms"]) for r in c0])
    ages_c0 = span([r["memory"]["last"]["statistics_age_ms"] for r in repeats["C0"]])
    accepted = span([r["accepted"] for r in c0 + c1])
    refused = span([r["queue_full"] for r in c1])
    prepared = span([r["prepared"] for r in c1])
    payload = mib(c0[0]["accepted"] * PAYLOAD_BYTES)
    available = {phase: mib(repeats[phase][0]["registration"]["gc_total_available_memory_bytes"]) for phase in PHASES}

    out = []
    add = out.append
    add(title(rows))
    add(opening(rows, outcome))
    add(f"Proposed verdict: `{outcome}`.")

    add("## In plain words")
    add("The producer queue is the memory in which a Kafka producer's client library (librdkafka) holds the messages "
        "that it has accepted and not yet delivered. When the queue is full, `Produce` returns the error "
        "`Local_QueueFull`.")
    add("Garbage collection is the work by which .NET finds memory that the program no longer uses and frees it. The "
        "GC heap hard limit is the most memory that .NET lets its own heap use. In a container with a memory limit, "
        f"it is {f['default']} percent of that limit by default.")
    add(f"The test blocked the producer's network path to Event Hubs, so accepted messages stayed in the queue. The "
        f"queue was capped at {f['queue']} MiB, so that it fits in a {f['limit']} MiB container. The producer kept "
        f"offering messages, each in a new array. Five repeats ran with the default heap limit and five with the "
        f"limit at {low} percent.")
    add(f"Capping the queue was not enough for this load: with the default heap limit, the kernel killed the "
        f"producer's container in every repeat. The lower heap limit prevented the kill in every repeat.")

    add("## What was tested")
    add(md_table(["Configuration", "Heap hard limit", "Producer memory limit", "Queue limit", "Producer CPU limit",
                  "Publisher memory limit", "Publisher CPU limit"],
                 [["C0", f"runtime default, {f['default']} percent", f"{f['limit']} MiB", f"{f['queue']} MiB", "2",
                   "1024 MiB", "1"],
                  ["C1", f"`{GC_VARIABLE}=0x2F`, {low} percent", f"{f['limit']} MiB", f"{f['queue']} MiB", "2",
                   "1024 MiB", "1"]]))
    add("Only the heap hard limit differs between the two configurations. The queue limit is "
        f"`queue.buffering.max.kbytes` {QUEUE_LIMIT_KBYTES}. Each configuration had five repeats. A second container "
        "in the pod, the publisher, stored the producer's journal after the producer ended. Its limits were the same "
        "in both configurations. The two configurations ran in separate jobs, one after the other, each with its own "
        "ephemeral environment.")
    add("Each repeat has one of four endings. The first that holds applies:")
    add("- `oom_killed`: the producer container ended `OOMKilled`.\n"
        "- `managed_oom`: it exited with code 70, after a managed out-of-memory error.\n"
        "- `survived`: the journal holds a `Local_QueueFull` rejection and the producer finished its window.\n"
        "- `queue_not_full`: the producer finished its window with no such rejection.")
    add(f"Load: one producer offers {RATE} messages of {PAYLOAD_BYTES} bytes per second for {f['window']} s, to a "
        f"topic of its own, with a new payload array for each message. {accepted} messages reach the queue limit, "
        f"after 16.96 s. The producer keeps offering messages after that, and builds each payload "
        "before the client refuses it.")
    add("Stall: a network policy blocks the producer pod's traffic to the Event Hubs private endpoint after one "
        "warm-up message is delivered and before the load starts. A repeat in which any message of the load is "
        "delivered is invalid.")
    add("Bounds policy: the limits were chosen from cluster trial run "
        f"[51916273839]({REPO}/actions/runs/51916273839), and the rate, payload, window and delays from smoke run "
        f"[51425270495]({REPO}/actions/runs/51425270495). They are policy values, not measurements. A repeat counts "
        "only when it is `complete_valid`, each configuration has 5 repeats, and there are no replacements.")
    add("The hypotheses were written after cluster trial run 51916273839 had shown these endings with these numbers. "
        "A trial gives no verdict and is never published as a result.")

    add("## What Kubernetes, the Linux kernel, .NET, librdkafka and Confluent.Kafka say")
    add("- P1. Kubernetes: \"When a container uses more than its memory limit, the kernel may terminate it.\" \"The "
        "OOMKilled reason shows that the container tried to use more memory than its limit.\" ([Resource Management "
        "for Pods and Containers](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/), "
        "read 2026-12-27)\n"
        "- P2. Linux, `memory.peak`: \"The max memory usage recorded for the cgroup and its descendants since either "
        "the creation of the cgroup or the most recent reset for that FD.\" ([cgroup-v2.rst at `e1a93c19`]"
        "(https://github.com/torvalds/linux/blob/e1a93c1918306748a44cba93fdb3acc0cbfc2c68/Documentation/admin-guide/"
        "cgroup-v2.rst), lines 1471 to 1475)\n"
        "- P3. .NET, \"Heap hard limit percent\": \"Specifies the heap hard limit as a percentage of total physical "
        "memory. If the process runs inside an environment with a set memory limit (for example, a container), that "
        "limit is treated as the total physical memory. In such environments, the default value is 75%.\" The page "
        "asks for hexadecimal notation for environment variables. It does not say what happens when the limit is "
        "reached. ([Runtime configuration options for garbage collection]"
        "(https://learn.microsoft.com/en-us/dotnet/core/runtime-config/garbage-collector), read 2026-12-27)\n"
        "- P4. .NET: [GC.CollectionCount](https://learn.microsoft.com/en-us/dotnet/api/system.gc.collectioncount) "
        "gives the \"number of times garbage collection has occurred for the specified generation of objects\". "
        "[GC.GetTotalMemory](https://learn.microsoft.com/en-us/dotnet/api/system.gc.gettotalmemory) gives the \"heap "
        "size, in bytes, excluding fragmentation\". "
        "[GCMemoryInfo.HeapSizeBytes](https://learn.microsoft.com/en-us/dotnet/api/system.gcmemoryinfo.heapsizebytes) "
        "is \"The total heap size, in bytes, when the last garbage collection occurred.\" In a container, "
        "[GCMemoryInfo.TotalAvailableMemoryBytes]"
        "(https://learn.microsoft.com/en-us/dotnet/api/system.gcmemoryinfo.totalavailablememorybytes) is \"an "
        "implementation-defined fraction of the container's size\". That the recorded value is the heap hard limit is "
        "inferred from its match with 75 and 47 percent. (These pages were read on 2026-12-27.)\n"
        "- P5. librdkafka 2.16.0: `queue.buffering.max.kbytes` defaults to 1048576, the \"Maximum total message size "
        "sum allowed on the producer queue.\" `message.timeout.ms` defaults to 300000. ([CONFIGURATION.md]"
        "(https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md), lines 165 and 192)\n"
        "- P6. librdkafka 2.16.0: `rd_kafka_curr_msgs_add` returns `RD_KAFKA_RESP_ERR__QUEUE_FULL` when the message "
        "count or total size would pass its cap. ([rdkafka_int.h]"
        "(https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_int.h), lines 978 to 1012) `msg_size` "
        "is the \"Current total size of messages in producer queues\". ([STATISTICS.md]"
        "(https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md), line 60)\n"
        "- P7. Confluent.Kafka 2.16.0: `Local_QueueFull` is \"Queue is full\" and `Local_AllBrokersDown` is \"All "
        "broker connections are down.\" ([ErrorCode.cs]"
        "(https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/ErrorCode.cs), "
        "lines 111 and 96)\n"
        "- P8. Confluent.Kafka 2.16.0: `Produce` passes `MSG_F_COPY`, so librdkafka copies the payload "
        "([SafeKafkaHandle.cs]"
        "(https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/Impl/"
        "SafeKafkaHandle.cs), line 411). `Produce` builds the delivery handler with the message's value when the "
        "report includes it, and a `GCHandle` keeps the handler ([Producer.cs]"
        "(https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/Producer.cs), "
        "lines 1083 to 1087 and 323). The baseline sets `dotnet.producer.delivery.report.fields` to `all` "
        f"(`src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` line 129 at `{HEAD}`).")

    add("## Results by repeat")
    add("MiB means 1048576 bytes. \"After full\" is the time of the last prepared message less the time of the first "
        "`Local_QueueFull`. The memory columns are the largest sampled values. The `msg_size` column is from the last "
        "sample. \"Age\" is how old its statistics report was.")
    header = ["Repeat", "Ending", "Prepared", "Accepted", "`Local_QueueFull`", "First queue full (ms)",
              "Last prepared (ms)", "After full (ms)", "Max `memory_current` (MiB)", "Max `memory_peak` (MiB)",
              "Max `memory_stat_anon` (MiB)", "Max `gc_total_memory_bytes` (MiB)", "Max `gc_heap_size_bytes` (MiB)",
              "Max `gc_committed_bytes` (MiB)", "Reason", "Exit code", "Container lifetime (s)",
              "Last `msg_size` (MiB)", "Age (ms)"]
    for phase in PHASES:
        add(f"### {phase}, {'default heap limit' if phase == 'C0' else f'{low} percent heap limit'}")
        body = []
        for number, (row, repeat, pod) in enumerate(zip(rows[phase], repeats[phase], data["pods"][phase],
                                                        strict=True), 1):
            last, state = repeat["memory"]["last"], pod["containers"]["producer"]
            body.append([number, f"`{row['ending']}`", row["prepared"], row["accepted"], row["queue_full"],
                         row["first_queue_full_ms"], row["last_prepared_ms"], row["after_full_ms"],
                         row["max_memory_current"], row["max_memory_peak"], row["max_memory_stat_anon"],
                         row["max_gc_total_memory"], row["max_gc_heap_size"], row["max_gc_committed"],
                         f"`{state['reason']}`", state["exit_code"], state["lifetime_seconds"], mib(last["msg_size"]),
                         last["statistics_age_ms"]])
        add(md_table(header, body))
    add("- Sampled maxima are lower bounds, because the producer samples once per second, so the memory at the kill "
        f"was not recorded. In C0 repeats 3 to 5 the sampled `memory_peak` equals the {f['limit']} MiB limit; in "
        "repeats 1 and 2 it is below it.\n"
        f"- The kill came after the queue was full: the last message was prepared {after_c0} s after the first "
        "`Local_QueueFull`. The journal does not record the time of the kill. The pod JSON gives the time the "
        "producer container ended, in whole seconds, and this report does not compare it with the journal's times.\n"
        f"- In C1 the producer kept offering messages for {after_c1} s after the first `Local_QueueFull`, until the "
        "window ended. \"Survived\" covers that time only. A longer stall was not tested.\n"
        "- No message of the load was delivered in either configuration. The surviving producer ended without a "
        f"flush, so its {span([r['accepted'] for r in c1])} queued messages were dropped "
        f"(`src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectRun.cs` lines 149 to 152 at `{HEAD}`). {refused} of "
        f"its {prepared} messages were refused with `Local_QueueFull`.\n"
        f"- `msg_size` comes from a statistics report that was {ages_c0} ms old at the last sample in C0, so it is "
        f"below {payload} MiB there.\n"
        "- No repeat ended in a managed out-of-memory error. A managed out-of-memory error is a different ending from "
        "a kill by the kernel, and is counted apart.")

    add("## Hypotheses")
    for name, label, result in (("H1_default_is_killed", "H1", h1), ("H2_lowered_limit_survives", "H2", h2)):
        rule = RULES[name]
        add(f"{label}: " + "; ".join(
            f"{phase} " + ", ".join(f"`{ending}` {counts[phase][ending]}" for ending in ENDINGS)
            for phase in PHASES) + ".")
        add(f"{label} asks: \"{rule['question']}\"")
        add("The rule, quoted from `expected.yaml`: " + " ".join(
            f"{key.removesuffix('_when').replace('_', ' ')} when: \"{text}\""
            for key, text in rule.items() if key != "question") + " Otherwise: inconclusive.")
        add(f"Outcome: {label} `{result}`.")

    add("## Garbage collection (recorded only)")
    add("Collection counts are the largest sampled. Heap size and committed bytes are those of the last collection, "
        "from the last sample.")
    add(md_table(["Configuration", "Repeat", "Heap limit the runtime reports (MiB)", "Gen 0", "Gen 1", "Gen 2",
                  "Max `gc_total_memory_bytes` (MiB)", "Last heap size (MiB)", "Last committed (MiB)"],
                 [[phase, r["repeat"], mib(r["registration"]["gc_total_available_memory_bytes"]),
                   *(r["memory"]["maximum"][k] for k in GC_COUNTS),
                   mib(r["memory"]["maximum"]["gc_total_memory_bytes"]),
                   mib(r["memory"]["last"]["gc_heap_size_bytes"]), mib(r["memory"]["last"]["gc_committed_bytes"])]
                  for phase in PHASES for r in repeats[phase]]))
    add(f"The reported heap limit is {available['C0']} MiB in C0, which is 75 percent of {f['limit']} MiB, and "
        f"{available['C1']} MiB in C1. The counts do not compare equal times: the C0 producers were killed, with their "
        f"last message prepared {last_c0} s after the window started, and the C1 producers ran for "
        f"{f['window']} s.")
    add("Inference, not measured: garbage from refused messages, beside a full queue, brought C0 to its limit, "
        "because each refused message had its own payload. The run does not show it.")
    add("Each queued message is held twice, once by librdkafka and once by the .NET client, because "
        "`dotnet.producer.delivery.report.fields` is at its baseline `all`. That the .NET copy stays in use until the "
        "delivery report is inference from P8.")

    add("## Client errors and broker connections (recorded only)")
    add("Each C1 repeat recorded one `Local_AllBrokersDown`. No C0 repeat recorded a client error before its journal "
        "ends. The broker maximum is, over the producer's statistics reports, the largest number of brokers with "
        "`source` `learned`, `configured` or `logical` and `state` `UP` ([verifier contract]"
        "(../../docs/operations/verifier-contract.md)). Neither changes the verdict.")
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
        "0. Both `oom_kill` values count kills in the publisher container's own cgroup ([publisher contract]"
        "(../../docs/operations/k03-producer-subject.md#publisher)). They do not count the producer container, which "
        "was `OOMKilled` in all five C0 repeats.")
    add("Pod JSON and container logs, as paths inside the pods artifact of each configuration:")
    add("\n".join(f"- {phase} repeat {number}: `{paths[0]}`, `{paths[1].split('/', 1)[1]}`, "
                  f"`{paths[2].split('/', 1)[1]}`"
                  for phase in PHASES for number, paths in enumerate(data["pod_paths"][phase], 1)))
    names = ["C0 candidate", "C1 candidate", "C0 archive", "C1 archive", "C0 pods", "C1 pods"]
    links = [f"- [{name} artifact]({RUN_URL}/artifacts/{artifact})"
             for name, artifact in zip(names, ARTIFACT_IDS, strict=True)]
    links += [f"- [{phase} job log ({w['name']})]({RUN_URL}/job/{w['job']})" for phase, w in JOB_WINDOWS.items()]
    add("\n".join(links))
    add("The artifacts expire on 2027-03-27. " + " ".join(
        f"The {phase} archive is complete, with no gaps and {len(a['objects'])} of {a['totals']['expected_objects']} "
        "objects verified." for phase, a in data["archives"].items()))
    add("Verifier counts (`ok`, `loss`, `phantom`, `reported_failure`, `duplicate` and `reorder`) are not applicable "
        "to this subject. They are absent, not zero.")

    add("## Rehearsals and cleanup")
    add(md_table(["Azure dispatch", "Passing rehearsal of the same commit", "Commit"],
                 [[f"{r['kind']} run [{r['dispatch_run']}]({REPO}/actions/runs/{r['dispatch_run']})",
                   f"[{r['rehearsal_run']}]({REPO}/actions/runs/{r['rehearsal_run']}), ended {r['rehearsal_ended']}",
                   f"`{r['commit'][:8]}`"] for r in REHEARSALS]))
    add("A rehearsal is never evidence about K03. It cannot show a real memory limit, or the kernel's kill; whether a "
        "lowered heap limit changes anything; a managed out-of-memory error or its exit code in a pod; the heap limit "
        "that the runtime computes in the pod; whether Cilium enforces the policy; Entra ID, DNS or Blob access; the "
        "role grants; or five repeats in a row.")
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
        f"{full['denominator']}. `prove` reported `equivalent` ([record]({PROVE_SOURCE})).\n"
        f"- Outside the proof, as `Timeout` in both runs: `{TIMEOUTS[0]['file']}` line {TIMEOUTS[0]['line']}, "
        f"`{TIMEOUTS[0]['replacement']}`; and `{TIMEOUTS[1]['file']}` line {TIMEOUTS[1]['line']}, "
        f"`{TIMEOUTS[1]['replacement']}`. The second is in the code that judged this run, and the fast suite detects "
        "its mutant as the full suite does.\n"
        f"- The relevance check of this pull request returned `{RELEVANCE['status']}` with no reasons.")

    add("## Not tested")
    add("The finding holds for these numbers only and is not a rule for sizing a heap limit. In the trial, one pair "
        "at a queue limit of 208 MiB survived with the default and with a limit of 46 percent, and one pair at 216 MiB "
        "ended in a kill with the default and a managed out-of-memory error with 47 percent.")
    add("An `OOMKilled` ending shows that the kernel killed the producer's container, not which allocation caused it. "
        "That garbage beside the full queue caused it is inference. The producer kept offering messages after its "
        "queue was full, and each refused message had its own payload. A producer that slows down or stops on a full "
        "queue was not tested, and neither was a stall longer than the window.")
    add(f"Not tested: workstation against server GC; heap limits other than the default and {low} percent; the "
        "absolute `DOTNET_GCHeapHardLimit` form; other pod memory limits, queue limits, payload sizes and rates; a "
        "producer that reuses its payload; a stall caused by broker throttling instead of a network block; and which "
        "thread's allocation caused a kill. The workload is synthetic.")
    add(REPLACES_TEXT)

    add("## Sources")
    add(f"- [Run {RUN_NUM}]({RUN_URL}) at `{HEAD[:8]}`.\n"
        + "".join(f"- [`{path}`](../../{path})\n" for path, _ in REPO_PINS.values())
        + "- [ADR-024](../../docs/adr/ADR-024.md) and [the producer subject](../../docs/operations/"
          "k03-producer-subject.md).\n"
        + f"- [Results JSON]({REPORT_DATE}.json), written with this report by [make_results.py]"
          "(../../docs/operations/evidence/issue-1024-k03-heap-limit-verdict/make_results.py).\n"
        + "- The sources under P1 to P8.")
    return "\n\n".join(out) + "\n"


def build(directory):
    data = load(directory)
    check_validity(data)
    manifests = publication_manifests(data)
    rows = table(data)
    h1, h2 = hypotheses({phase: [(r["status"], r["ending"]) for r in data["candidates"][phase]["repeats"]]
                         for phase in PHASES})
    check_outcome(rows, h1, h2)
    check_statements(data)
    base_row, row = readme_row(git_show(BASE, "README.md").decode(), rows)
    outputs = {OUT_JSON: render_json(data, rows, h1, h2, manifests),
               OUT_MD: render_md(data, rows, h1, h2, manifests)}
    return outputs, base_row, row


def run(directory, check):
    outputs, base_row, row = build(directory)
    readme = ROOT / "README.md"
    text = readme.read_bytes().decode()
    if check:
        differing = [path for path, content in outputs.items()
                     if not (ROOT / path).is_file() or (ROOT / path).read_bytes() != content.encode()]
        if k03_row(text) != row:
            differing.append("README.md")
        need(not differing, "check", "differs: " + ", ".join(differing))
        print("PASS check")
        return
    updated = write_row(text, base_row, row)
    for path, content in outputs.items():
        (ROOT / path).write_bytes(content.encode())
    readme.write_bytes(updated.encode())
    print(row)


# --- self-test -------------------------------------------------------------------------------------------------------

MANIFEST_FIXTURE = b"synthetic archive manifest"
FIXTURE_PINS = {phase: sha(MANIFEST_FIXTURE) for phase in PHASES}


def expected_rows():
    return {phase: [dict(zip(FIELDS, row, strict=True)) for row in EXPECTED[phase]] for phase in PHASES}


def fixture():
    """This run's values for every field that R2 reads, built from the constants above."""
    data = {"candidates": {}, "pods": {}, "status": {}, "archives": {}}
    for phase in PHASES:
        repeats, pods = [], []
        ends = {"producer": ("OOMKilled", 137) if phase == "C0" else ("Completed", 0), "publisher": ("Completed", 0)}
        for number, row in enumerate(EXPECTED[phase], 1):
            name = f"pod-{phase}-{number}"
            repeats.append({
                "repeat": number, "status": "complete_valid", "reasons": [], "ending": row[0],
                "pod": {"name": name, "uid": name, "producer_reason": ends["producer"][0],
                        "producer_exit_code": ends["producer"][1], "publisher_reason": ends["publisher"][0],
                        "publisher_exit_code": ends["publisher"][1]},
                "registration": {"memory_max": 536870912, "server_gc": False,
                                 "gc_environment": dict(GC_ENVIRONMENT[phase]),
                                 "gc_total_available_memory_bytes": AVAILABLE_BYTES[phase]},
                "produce": {"delivered_in_window": 0, "failed_terminals": {}}})
            pods.append({"name": name, "uid": name, "gc_variables": dict(GC_ENVIRONMENT[phase]), "containers": {
                container: {"reason": ends[container][0], "exit_code": ends[container][1], "restart_count": 0,
                            "cpu_limit": "2" if container == "producer" else "1",
                            "memory_limit": "512Mi" if container == "producer" else "1Gi"}
                for container in ("producer", "publisher")}})
        data["candidates"][phase] = {
            "status": "complete_valid", "gate": None, "synthetic": True, "scenario_id": SCENARIO, "run_id": RUN_ID,
            "source_commit": HEAD, "stall_mode": "after_warmup", "late_delivery_ms": 0,
            "managed_version": "2.16.0.0", "native_version": "2.16.0", "memory_limit_mib": 512,
            "phase": phase, "configuration_id": phase, "image_digests": {"loadgen": "a", "verifier": "b"},
            "heap_limit": {"queue_limit_kbytes": 217088, "percent": PERCENT[phase]}, "repeats": repeats}
        data["pods"][phase] = pods
        data["status"][phase] = [{"policy_confirmed": True, "policy_deleted": True} for _ in range(5)]
        data["archives"][phase] = {"archive_complete": True, "gaps": [], "raw": MANIFEST_FIXTURE}
    for key, pinned in (("fast", FAST_SUMMARY), ("full", FULL_SUMMARY)):
        data[key] = copy.deepcopy(pinned)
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
        check_validity(data, FIXTURE_PINS)

    def candidate(phase, **changes):
        return lambda d: d["candidates"][phase].update(changes)

    def repeat(phase, number, key=None, **changes):
        def change(data):
            record = data["candidates"][phase]["repeats"][number - 1]
            (record[key] if key else record).update(changes)
        return change

    def heap(phase, **changes):
        return lambda d: d["candidates"][phase]["heap_limit"].update(changes)

    def container(phase, number, name, **changes):
        return lambda d: d["pods"][phase][number - 1]["containers"][name].update(changes)

    def pod(phase, number, **changes):
        return lambda d: d["pods"][phase][number - 1].update(changes)

    def case(name, change, fails=True):
        expect(f"R2 {name}", lambda: validity(change), fails=fails)

    case("this run", lambda d: None, fails=False)
    case("C1 repeat 2 invalid", repeat("C1", 2, status="invalid"))
    case("C1 four repeats", lambda d: d["candidates"]["C1"]["repeats"].pop())
    for value, fails in ((46, True), (47, False), (48, True)):
        case(f"percent {value}", heap("C1", percent=value), fails)
    for value, fails in ((217087, True), (217088, False), (217089, True)):
        case(f"queue {value}", heap("C0", queue_limit_kbytes=value), fails)
    for value, fails in ((536870911, True), (536870912, False), (536870913, True)):
        case(f"memory_max {value}", repeat("C0", 1, "registration", memory_max=value), fails)
    case("C0 gc_environment", repeat("C0", 1, "registration", gc_environment={GC_VARIABLE: "0x2F"}))
    case("C1 gc_environment empty", repeat("C1", 1, "registration", gc_environment={}))
    case("C1 gc_environment 0x30", repeat("C1", 1, "registration", gc_environment={GC_VARIABLE: "0x30"}))
    case("C1 available", repeat("C1", 1, "registration", gc_total_available_memory_bytes=402653184))
    case("C1 server_gc", repeat("C1", 1, "registration", server_gc=True))
    case("C1 delivered", repeat("C1", 1, "produce", delivered_in_window=1))
    case("C1 failed terminals", repeat("C1", 1, "produce", failed_terminals={"Local_MsgTimedOut": 1}))
    case("C0 pod exit code", container("C0", 1, "producer", exit_code=0))
    case("C1 pod without the GC variable", pod("C1", 1, gc_variables={}))
    case("C1 pod UID", pod("C1", 1, uid="other"))
    case("C0 producer memory limit", container("C0", 1, "producer", memory_limit="1Gi"))
    case("C0 policy_deleted", lambda d: d["status"]["C0"][4].update(policy_deleted=False))
    case("C0 policy_confirmed", lambda d: d["status"]["C0"][4].update(policy_confirmed=False))
    case("C0 archive gap", lambda d: d["archives"]["C0"].update(gaps=["x"]))
    case("C0 archive incomplete", lambda d: d["archives"]["C0"].update(archive_complete=False))
    case("full break_passed", lambda d: d["full"].update(break_passed=False))
    case("fast measurement_complete", lambda d: d["fast"].update(measurement_complete=False))
    # The plan check's added cases.
    case("C0 candidate invalid", candidate("C0", status="invalid"))
    case("C0 gate", candidate("C0", gate="x"))
    case("C0 synthetic false", candidate("C0", synthetic=False))
    case("C0 source_commit", candidate("C0", source_commit=HEAD[:-1] + "0"))
    case("C0 memory_limit_mib", candidate("C0", memory_limit_mib=511))
    case("C0 stall_mode", candidate("C0", stall_mode="from_start"))
    case("C0 managed_version", candidate("C0", managed_version="2.16.0.1"))
    case("C1 loadgen digest", candidate("C1", image_digests={"loadgen": "c", "verifier": "b"}))
    case("C0 repeat 1 reasons", repeat("C0", 1, reasons=["late_delivery"]))
    case("C1 repeats 1 2 3 4 4", repeat("C1", 5, repeat=4))
    case("C0 pod 0x4B", pod("C0", 1, gc_variables={GC_VARIABLE: "0x4B"}))
    case("C1 pod name", pod("C1", 1, name="other"))
    case("C1 publisher exit code", container("C1", 1, "publisher", exit_code=1))
    case("C1 publisher memory limit", container("C1", 1, "publisher", memory_limit="512Mi"))
    case("C0 archive byte", lambda d: d["archives"]["C0"].update(raw=b"synthetic archive manifesT"))
    case("fast numerator", lambda d: d["fast"].update(numerator=13378))
    case("fast commit", lambda d: d["fast"].update(commit=MUTATION_COMMIT[:-1] + "0"))
    case("fast incomplete reason", lambda d: d["fast"].update(incomplete_reasons=["x"]))

    # R3
    def endings(c0=None, c1=None, lengths=(5, 5), c0_all="oom_killed", c1_all="survived"):
        values = {"C0": [("complete_valid", c0_all)] * lengths[0], "C1": [("complete_valid", c1_all)] * lengths[1]}
        for phase, changes in (("C0", c0 or {}), ("C1", c1 or {})):
            for number, ending in changes.items():
                values[phase][number - 1] = ("complete_valid", ending)
        return values

    four_survived = {n: "survived" for n in (2, 3, 4, 5)}
    for name, values, wanted in (
            ("this run", endings(), ("holds", "holds")),
            ("one C0 kill", endings(c0=four_survived), ("holds", "inconclusive")),
            ("one C0 managed_oom", endings(c0={3: "managed_oom"}), ("holds", "inconclusive")),
            ("one C1 kill", endings(c1={3: "oom_killed"}), ("holds", "contradicted")),
            ("one C1 managed_oom", endings(c1={3: "managed_oom"}), ("holds", "contradicted")),
            ("one C0 kill and C1 managed_oom", endings(c0=four_survived, c1={3: "managed_oom"}),
             ("holds", "contradicted")),
            ("C1 queue_not_full", endings(c1={3: "queue_not_full"}), ("holds", "inconclusive")),
            ("all survived", endings(c0_all="survived"), ("contradicted", "not_decided")),
            ("C0 survived, C1 managed_oom", endings(c0_all="survived", c1={3: "managed_oom"}),
             ("contradicted", "not_decided")),
            ("C0 managed_oom", endings(c0_all="survived", c0={1: "managed_oom"}), ("inconclusive", "inconclusive")),
            ("C0 queue_not_full", endings(c0_all="survived", c0={1: "queue_not_full"}),
             ("inconclusive", "inconclusive")),
            ("four C0", endings(lengths=(4, 5)), ("inconclusive", "inconclusive")),
            ("four C1 with a kill", endings(c1={2: "oom_killed"}, lengths=(5, 4)), ("inconclusive", "inconclusive")),
            ("no repeats", {}, ("inconclusive", "inconclusive"))):
        expect(f"R3 {name}", lambda: hypotheses(values), equals=(wanted,))

    # R4
    for outcomes, wanted in ((("holds", "holds"), "confirmed"), (("holds", "contradicted"), "contradicted"),
                             (("contradicted", "not_decided"), "contradicted"), (("holds", "inconclusive"), None),
                             (("inconclusive", "inconclusive"), None)):
        expect(f"R4 {outcomes}", lambda: verdict(*outcomes), equals=(wanted,))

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

    # R6
    def outcome_with(change):
        rows = expected_rows()
        change(rows)
        check_outcome(rows, "holds", "holds")

    for value, fails in ((1345, True), (1346, False), (1347, True)):
        expect(f"R6 queue_full {value}", lambda: outcome_with(lambda r: r["C0"][0].update(queue_full=value)),
               fails=fails)
    expect("R6 client_errors empty", lambda: outcome_with(lambda r: r["C1"][0].update(client_errors={})), fails=True)

    # R7
    rows = expected_rows()
    base_row = f"| K03 | {OLD_TAIL} | {OLD_VERDICT} | {OLD_LINK} |"
    for name, text in (("no K03 row", "| K02 |"), ("two K03 rows", f"{base_row}\n{base_row}"),
                       ("text missing", base_row.replace(OLD_LINK, "")), ("text twice", base_row + OLD_LINK)):
        expect(f"R7 {name}", lambda: readme_row(text, rows), fails=True)
    new_row = readme_row(base_row, rows)[1]
    for name, current, fails in (("base row", base_row, False), ("new row", new_row, False),
                                 ("one byte changed", base_row + "x", True)):
        expect(f"R7 working {name}", lambda: write_row(current, base_row, new_row), fails=fails)

    # 3.3.3
    for value, wanted in ((536870912, "512.0"), (520536064, "496.4"), (524574720, "500.3"), (252329328, "240.6"),
                          (52428, "0.0"), (52429, "0.1")):
        expect(f"MiB {value}", lambda: mib(value), equals=(wanted,))
    for value, wanted in ((6625, "6.6"), (7233, "7.2"), (103033, "103.0"), (6650, "6.7")):
        expect(f"seconds {value}", lambda: secs(value), equals=(wanted,))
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
