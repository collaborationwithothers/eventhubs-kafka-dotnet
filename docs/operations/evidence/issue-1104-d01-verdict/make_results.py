"""Build the D01 evidence pack from the pinned files of run 53138957306.

The plan is items/1104/plan-d01-d03-verdicts.md, revision 2, commit ed97268, on branch
claude/1104-plan, with the two corrections of approval 8284626537. "R1" to "R8" below are
its requirements. Decision 8301181092 amends R8 for D01: the pair counts at its own commit. Run as `python3 -I`. The inputs directory holds the files named in
INPUT_PINS and the two mutation summary ZIPs. It is not committed.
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

ROOT = pathlib.Path(__file__).resolve().parents[4]
REPOSITORY = "https://github.com/collaborationwithothers/eventhubs-kafka-dotnet"

ITEM = "D01"
RUN_ID = "53138957306"
RUN = f"probe-{RUN_ID}-1"
RUN_HEAD = "06558ef42cfd1c1b9e189495db31e7f16d4ddfcd"
BASE = RUN_HEAD
PODS_ARTIFACT = 18404423559

CANDIDATES_ZIP = f"probe-batch-candidates-{RUN_ID}-1.zip"
PODS_ZIP = f"probe-batch-pods-{RUN_ID}-1.zip"
ARCHIVE_ZIP = f"probe-batch-archive-{RUN_ID}-1.zip"
INPUT_PINS = {
    CANDIDATES_ZIP: ("actions artifact 18405255896", "084a5a79025be3ac6acd3494dbde9b2caadca8dfb4c7cc1397dd6e45d1b59497"),
    PODS_ZIP: ("actions artifact 18404423559", "375d3c215aacf01595eca13a103587664d62953ad266b3ffd5ccf332fdce229e"),
    ARCHIVE_ZIP: ("actions artifact 18405490578", "28963948d90a606786338a09a485b26e0d867a5c5a288c7797b8e6ced9d93edf"),
    "batch.log": ("log of job 164552316826", "6208dfbec693ec2758d439d5218d6dc4e679f53235249c90962686b64e296fa0"),
    "stop.log": ("log of job 164579890540", "74069ddb48b43ba78ae1001973dba63cd8c4eec84eb3cebaf4ee18fd5867d89f"),
}
EXPECTED_PATH = "scenarios/D01/expected.yaml"
EXPECTED_SHA256 = "3406da73070c3c826a0320d69da22a0056a921f6a7056e79edd4217aeb9a1797"
SCENARIO_PATH = "scenarios/D01/scenario.yaml"
SCENARIO_SHA256 = "706afc74200ecae1e12623141ce6a0762d2de015ea40e49a28883cc82a054265"
MANIFEST_SHA256 = "61f5664976db054564f3028c2050c9d668e74248ef7aced48541a18e65017695"

# R8: the mutation pair, as a control action records it. None until a `fast` and a `full` run on one
# `main` commit, whose inputs equal those of `main`, are recorded with `prove` `equivalent`. While it
# is None, the generator writes nothing. Each suite needs: run, commit, summary_zip_sha256; `full`
# also prove and source. The summaries are read from mutation-fast.zip and mutation-full.zip.
# Recorded by control action 8289259113.
MUTATION_PAIR: dict | None = {
    "fast": {"run": "53161229687", "commit": "9162c07cd9f5e495638846c5af1f658560d592d4",
             "summary_zip_sha256": "1bba2b6e45e2e1934d31bf43bf202e6fb7c543f65958eb654f60bd7bfb9f7d80"},
    "full": {"run": "53168295059", "commit": "9162c07cd9f5e495638846c5af1f658560d592d4",
             "summary_zip_sha256": "f27137a4503763e1d89c822e805089f4d97aabb3e4f79ff8d69f1e1b73e28dd0",
             "prove": {"status": "equivalent"}, "source": f"{REPOSITORY}/issues/1104#issuecomment-8289259113"},
}

APPROVAL = f"{REPOSITORY}/issues/1104#issuecomment-8284626537"
BATCH_APPROVAL = f"{REPOSITORY}/issues/1104#issuecomment-8276970858"
PAIR_DECISION = f"{REPOSITORY}/issues/1104#issuecomment-8301181092"
BATCH_PLAN = f"{REPOSITORY}/issues/1104#issuecomment-8264160256"

RESULT_JSON = "results/D01/2027-01-01.json"
RESULT_MD = "results/D01/2027-01-01.md"

OLD_ROW = "| D01 | Kafka topic management APIs | Unpublished. | - | [Inventory](docs/blueprint.md#frozen-inventory) |"
NEW_ROW = (
    "| D01 | Kafka topic management APIs | With Azure Event Hubs Data Owner on the namespace, the Kafka calls CreateTopics "
    "and CreatePartitions worked five times out of five each, and Azure's own listing showed the changes. With Data Sender on "
    "one event hub both failed and changed nothing: the connection was reset on CreateTopics, and CreatePartitions got "
    "`Unknown broker error`. Neither error says whether the call was not allowed or not supported. DescribeConfigs worked for "
    "both identities. In a further check 97 more topics were created, which made 100 event hubs, and the next create got "
    "`Broker: Policy violation`, which names no limit. This shows neither the minimum permission nor that Microsoft supports "
    "the calls. | contradicted | [Report](results/D01/2027-01-01.md) |"
)

TITLE = ("# D01: Kafka CreateTopics and CreatePartitions worked on Event Hubs Premium with Azure Event Hubs Data Owner, "
         "and failed with Data Sender on one event hub")
OPENING = (
    "In run 53138957306 on Event Hubs Premium, an identity with Azure Event Hubs Data Owner on the namespace created event "
    "hubs with the Kafka call CreateTopics and added partitions with CreatePartitions, five times out of five each, and "
    "Azure's own listing showed both changes. Microsoft's configuration page lists \"Kafka AdminClient for topic management\" "
    "as not supported, so the proposed verdict is `contradicted`; this says what the calls do, not that Microsoft supports "
    "them. An identity with Data Sender on one event hub failed at both calls and changed nothing, with errors that name "
    "neither a missing permission nor a missing feature; because the same calls worked for the other identity, permission "
    "decided the answer here, but the minimum permission is not known."
)
RULE = "scenarios/D01/expected.yaml verdict.contradicted: H_create_topics or H_create_partitions holds."

CONFIGURATIONS = ("C0", "C1", "C2", "C3", "C4", "C5")
RUN_ORDER = ["C2", "C5", "C3", "C4", "C0", "C1"]

# The event hubs of each listing (plan section 1.2 and P2-1 of the plan check).
BASELINE = {"document-events": 32, "document-events-dlq": 4, "document-state": 32}
CREATED_HUBS = {f"d01-create-r{n}": 1 for n in range(1, 6)}
LIMIT_CREATED = 97

# Table T2: the listings that separate the parts of the run.
BOUNDARIES = ("d01-end", "d03-r1-start", "d03-r5-clean", "d01-limit-before")
BOUNDARY_TIMES = ["13:31:07.861", "13:31:08.791", "13:42:16.704", "13:42:17.729"]
STATE_LABELS = [f"d01-c{n}-{s}" for n in range(6) for s in ("before", "after")] + [
    "d01-end", "d03-r5-clean", "d01-limit-before", "d01-limit-after"]


def hubs_of(label: str) -> dict:
    extra = {}
    if label in ("d01-c1-before", "d01-c1-after", "d01-c4-before"):
        extra = {"d01-partitions": 1}
    elif label == "d01-c4-after":
        extra = {"d01-partitions": 6}
    elif label == "d01-c3-after":
        extra = CREATED_HUBS
    elif label == "d01-limit-after":
        extra = {f"d01-limit-{n:03d}": 1 for n in range(1, LIMIT_CREATED + 1)}
    return {**BASELINE, **extra}


# R5: table T1 and the other facts of plan section 1.2, typed.
C0_TEXT = "Failed while waiting for response from broker: Local: Broker transport failure"
C1_TEXT = "Unknown broker error"
LIMIT_TEXT = "Broker: Policy violation"
ERROR_TEXTS = (C0_TEXT, C1_TEXT, LIMIT_TEXT)
C0_LOG = re.compile(
    r"FAIL \[thrd:sasl_ssl://<namespace>\.servicebus\.windows\.net:9093/0\]: "
    r"sasl_ssl://<namespace>\.servicebus\.windows\.net:9093/0: Disconnected: connection reset by peer "
    r"\(after ([0-9]+)ms in state UP\)")
C0_LOG_MS = [188, 64, 25, 120, 77]
# configuration: identity, call, answer, code, origin, reason, times
T1 = {
    "C0": ("loadgen", "create_topics", "no_answer", -195, "local", C0_TEXT, [800, 440, 276, 344, 286]),
    "C1": ("loadgen", "create_partitions", "other_error", -1, "broker", C1_TEXT, [943, 252, 324, 298, 535]),
    "C2": ("loadgen", "describe_configs", "succeeded", None, None, None, [1442, 153, 301, 283, 404]),
    "C3": ("probe", "create_topics", "succeeded", None, None, None, [1816, 1434, 1613, 1162, 1333]),
    "C4": ("probe", "create_partitions", "succeeded", None, None, None, [594, 458, 376, 342, 372]),
    "C5": ("probe", "describe_configs", "succeeded", None, None, None, [1453, 221, 352, 292, 274]),
}
OFFER = {"metadata": (0, 7), "create_topics": (0, 7), "create_partitions": (0, 1), "describe_configs": (0, 2)}
CONFIG_ENTRIES = [
    ("retention.ms", "604800000"), ("cleanup.policy", "delete"), ("message.timestamp.type", "LogAppendTime"),
    ("message.timestamp.difference.max.ms", "7776000000"),
]
PERMISSIONS = [("create_topics", "decides"), ("create_partitions", "decides"), ("describe_configs", "not_needed")]
ROLES = ["Azure Event Hubs Data Sender", "Storage Blob Data Contributor"]
PROBE_ROLES = ["Azure Event Hubs Data Owner", "Azure Event Hubs Data Receiver", "Storage Blob Data Contributor"]
BROKERS_C2 = [2, 1, 1, 1, 1]
IDENTITIES = {
    "loadgen": [{"role": "Azure Event Hubs Data Sender", "scope": "event hub document-events"}],
    "probe": [{"role": "Azure Event Hubs Data Owner", "scope": "namespace"},
              {"role": "Azure Event Hubs Data Receiver", "scope": "event hub document-events"}],
}
# The node pool of each Job, as a prefix of the node name (plan section 1.2).
NODES = {**{j: "aks-loadgen-12846443-vmss00002i" for j in ("c0-action", "c1-action", "c2-action")},
         **{j: "aks-workload-29100019-vmss00002i" for j in ("c3-action", "c4-action", "c5-action", "c3-limit")}}
JOBS = ("c0-action", "c1-action", "c2-action", "c3-action", "c4-action", "c5-action", "c3-limit")
LOADGEN_DIGEST = "sha256:0781eb49d7c17908bc4f8903afafc961e0982c7a37eb91cf69eed2e93681ac90"
BROKER_DEFINITION = (
    "The count is the number of `learned` or `configured` brokers in state `UP` in the statistics report that "
    "`client-report.json` uses. It is a lower bound: a connection opened and closed between reports may be unseen.")

NOT_TESTED = [
    "Any role between Data Sender and Data Owner.",
    "Data Owner on a smaller scope than the namespace.",
    "DeleteTopics and AlterConfigs.",
    "Other client libraries.",
    "Another tier.",
    "Whether Microsoft supports the calls.",
]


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


def log_lines(text: str) -> list[str]:
    return re.sub(r"\x1b\[[0-9;]*m", "", text).split("\n")


# Job log values of plan section 1.1: log, line number, pattern.
LOG_VALUES = [
    ("batch", 1486, r"probe_namespace_owner.*will be created"),
    ("batch", 1494, r"Azure Event Hubs Data Owner"),
    ("batch", 1610, r"azurerm_eventhub_namespace\.this\[0.*will be created"),
    ("batch", 1613, r"capacity\s+= 1$"),
    ("batch", 1622, r'location\s+= "uksouth"$'),
    ("batch", 1624, r'\+ name\s+= "[^"]+"$'),
    ("batch", 1626, r"public_network_access_enabled\s+= false$"),
    ("batch", 1627, r'resource_group_name\s+= "[^"]+"$'),
    ("batch", 1628, r'sku\s+= "Premium"$'),
    ("batch", 4367, r"Destroy complete! Resources: 41 destroyed\."),
    ("stop", 343, r"aks_stopped"),
]


def check_logs(batch: str, stop: str) -> None:
    logs = {"batch": log_lines(batch), "stop": log_lines(stop)}
    for name, number, pattern in LOG_VALUES:
        lines = logs[name]
        line = lines[number - 1].rstrip() if number <= len(lines) else ""
        need(re.search(pattern, line) is not None, "R1", f"{name}.log line {number} does not match {pattern}")


def private_names(batch: str) -> list[str]:
    """The namespace and resource group names, which no published file may hold (R7)."""
    lines = log_lines(batch)
    return [lines[number - 1].split('"')[1] for number in (1624, 1627)]


def open_zip(data: bytes) -> dict[str, bytes]:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        return {entry: archive.read(entry) for entry in archive.namelist()}


def job_name(job: str) -> str:
    return f"{RUN}-d01-{job}"


def report_path(job: str) -> str:
    return f"{job_name(job)}/client-report.json"


def run_file_paths() -> list[str]:
    paths = ["d01-outcome.json"]
    paths += [f"namespace-state-{label}.json" for label in STATE_LABELS]
    paths += [f"{job_name(f'c{n}-action')}/admin.json" for n in range(6)]
    paths += [report_path(f"c{n}-action") for n in range(6)]
    paths.append(report_path("c3-limit"))
    return paths


def load_run(candidates_zip: bytes, pods_zip: bytes, archive_zip: bytes) -> dict:
    candidates, pods, archive = open_zip(candidates_zip), open_zip(pods_zip), open_zip(archive_zip)
    pod_paths = {job: f"{job_name(job)}/pods.json" for job in JOBS}
    labels = set(STATE_LABELS) | set(BOUNDARIES)
    for name in [*run_file_paths(), *pod_paths.values(), *[f"namespace-state-{label}.json" for label in labels]]:
        need(name in pods, "R1", f"{name} is missing from the pods artifact")
    return {
        "candidate_outcome": candidates.get("d01-outcome.json"),
        "pods_outcome": pods["d01-outcome.json"],
        "outcome": json.loads(pods["d01-outcome.json"]),
        "states": {label: json.loads(pods[f"namespace-state-{label}.json"]) for label in labels},
        "admin": {f"c{n}-action": json.loads(pods[f"{job_name(f'c{n}-action')}/admin.json"]) for n in range(6)},
        "reports": {job: json.loads(pods[report_path(job)]) for job in JOBS},
        "pods": {job: json.loads(pods[path]) for job, path in pod_paths.items()},
        "run_files": {path: json.loads(pods[path]) for path in run_file_paths()},
        "run_file_sha256": {path: sha256(pods[path]) for path in run_file_paths()},
        "receipt": json.loads(archive["archive-receipt.json"]),
        "manifest_bytes": archive["archive-manifest.json"],
    }


# --- R2: validity -------------------------------------------------------------

def gap_units() -> list[str]:
    return [f"{RUN}-d01-c{number}-action" for number in range(6)]


def pod_of(run: dict, job: str) -> dict:
    items = run["pods"][job]["items"]
    need(len(items) == 1, "R2", f"Job {job} does not have exactly one pod")
    return items[0]


def pod_facts(run: dict, job: str) -> dict:
    pod = pod_of(run, job)
    containers = pod["status"]["containerStatuses"]
    need(len(containers) == 1 and "terminated" in containers[0]["state"], "R2", f"the pod of {job} did not terminate")
    ended = containers[0]["state"]["terminated"]
    return {
        "job": job_name(job), "pod_json": f"{job_name(job)}/pods.json", "node": pod["spec"]["nodeName"],
        "phase": pod["status"]["phase"], "reason": ended["reason"], "exit_code": ended["exitCode"],
        "restart_count": containers[0]["restartCount"], "started_utc": ended["startedAt"],
        "finished_utc": ended["finishedAt"], "pod_log": None,
    }


def check_validity(run: dict, manifest_pin: str = MANIFEST_SHA256) -> None:
    need(run["candidate_outcome"] == run["pods_outcome"], "R2", "the outcome differs between the two artifacts")
    values = {"d01-outcome.json": run["outcome"], **run["run_files"],
              **{f"state {k}": v for k, v in run["states"].items()},
              **{f"admin {k}": v for k, v in run["admin"].items()},
              **{f"report {k}": v for k, v in run["reports"].items()}}
    for path, value in values.items():
        need(value.get("run_id") == RUN and value.get("source_commit") == RUN_HEAD, "R2", f"{path} belongs to another run")
    for kind in ("admin", "reports"):
        for job, value in run[kind].items():
            need(value.get("job_name") == job_name(job), "R2", f"a {kind} file of {job} names another Job")
    need(run["outcome"]["security_finding"] is False, "R2", "the outcome records a security finding")
    need(run["outcome"]["run_order"] == RUN_ORDER, "R2", "the run order is not C2, C5, C3, C4, C0, C1")
    for job in JOBS:
        facts = pod_facts(run, job)
        need((facts["phase"], facts["reason"], facts["exit_code"], facts["restart_count"]) == ("Succeeded", "Completed", 0, 0),
             "R2", f"the pod of {job} did not complete cleanly")
    for job, admin in run["admin"].items():
        need(admin["pod_uid"] == pod_of(run, job)["metadata"]["uid"], "R2", f"admin.json of {job} names another pod")
    receipt = run["receipt"]
    need(sha256(run["manifest_bytes"]) == manifest_pin, "R2", "archive manifest has another SHA-256")
    manifest = json.loads(run["manifest_bytes"])
    need(receipt["manifest"]["sha256"] == manifest_pin, "R2", "archive receipt names another manifest")
    need(receipt["archive_complete"] is False and receipt["completion"] is None, "R2", "archive receipt is not the incomplete one")
    gaps = [(g["expected_unit"], g["code"], g["boundary"]) for g in receipt["gaps"]]
    need(gaps == [(u, "monitoring_incomplete", "native capture incomplete") for u in gap_units()], "R2", "archive gaps are not the six")
    totals = manifest["totals"]
    need(totals["expected_objects"] == 73 and totals["verified_objects"] == 73 and len(manifest["objects"]) == 73,
         "R2", "archive does not hold 73 of 73 objects")


# --- R3 and R4: assessment ----------------------------------------------------

HYPOTHESES = ("H_create_topics", "H_create_partitions", "H_permission")


def configurations(outcome: dict) -> dict:
    found = {c["configuration_id"]: c for c in outcome["configurations"]}
    need(list(found) == list(CONFIGURATIONS) and len(outcome["configurations"]) == 6, "R4", "the outcome lacks a configuration")
    return found


def assess_call(configuration: dict) -> str:
    if configuration["answer"] == "succeeded" and configuration["listing_disagrees"] is False:
        return "holds"
    delivered = (configuration["control"] or {}).get("outcome") == "delivered"
    none_succeeded = all(r["answer"] != "succeeded" for r in configuration["repeats"])
    if delivered and none_succeeded and configuration["changed"] is False:
        return "contradicted"
    return "undecided"


def assess_permission(permissions: list) -> str:
    answers = {p["call"]: p["answer"] for p in permissions}
    both = [answers.get("create_topics"), answers.get("create_partitions")]
    if both == ["decides", "decides"]:
        return "holds"
    if any(a in ("not_needed", "no_effect", "changes_error") for a in both):
        return "contradicted"
    return "undecided"


def assess(outcome: dict) -> tuple[str | None, dict]:
    """expected.yaml applied by this script, in its `precedence` order: verdict, hypotheses."""
    if outcome["complete"] is not True:
        return None, {name: "undecided" for name in HYPOTHESES}
    found = configurations(outcome)
    result = {"H_create_topics": assess_call(found["C3"]), "H_create_partitions": assess_call(found["C4"]),
              "H_permission": assess_permission(outcome["permissions"])}
    calls = [result["H_create_topics"], result["H_create_partitions"]]
    if "undecided" in calls:
        return None, result
    return ("contradicted" if "holds" in calls else "confirmed"), result


def check_listings(states: dict) -> None:
    for label, state in states.items():
        hubs = {h["name"]: h["partitions"] for h in state["event_hubs"]}
        wanted = hubs_of(label)
        need(len(state["event_hubs"]) == len(hubs) and hubs == wanted, "R4", f"listing {label} does not hold the stated hubs")
        need(state["label"] == label and (state["event_hub_count"], state["partition_count"]) == (len(wanted), sum(wanted.values())),
             "R4", f"listing {label} states other counts")


def error_of(value: dict | None) -> tuple:
    value = value or {}
    return value.get("code"), value.get("origin"), value.get("reason")


def check_sources(run: dict) -> None:
    """R4: the judge's outcome against the client's own report and Azure's listing."""
    check_listings(run["states"])
    for name, configuration in configurations(run["outcome"]).items():
        reported = run["reports"][f"{name.lower()}-action"]["repeats"]
        need([r["repeat"] for r in configuration["repeats"]] == [r["repeat"] for r in reported] == [1, 2, 3, 4, 5],
             "R4", f"{name} does not have five repeats in both files")
        for judged, client in zip(configuration["repeats"], reported):
            what = f"{name} repeat {judged['repeat']}"
            need(error_of(judged) == error_of(client["error"]), "R4", f"{what}: the error differs from the client report")
            need(judged["answer"] != "succeeded" or client["result"] == "success", "R4", f"{what}: the client did not succeed")
    limit = run["outcome"]["limit_check"]
    client = run["reports"]["c3-limit"]["repeats"][0]
    need(error_of(limit["error"]) == error_of(client["error"]), "R4", "the limit check error differs from the client report")
    listed = sorted(h["name"] for h in run["states"]["d01-limit-after"]["event_hubs"] if h["name"].startswith("d01-limit-"))
    need(listed == [f"d01-limit-{n:03d}" for n in range(1, limit["created"] + 1)], "R4", "the limit hubs listed are not those created")


# --- R5: outcome --------------------------------------------------------------

def broker_counts(report: dict) -> list[int]:
    """Brokers in state UP, for each attempted repeat."""
    return [sum(1 for b in r["brokers"] if b["state"] == "UP" and b["source"] in ("learned", "configured"))
            for r in report["repeats"] if r["brokers"] is not None]


def time_of(milliseconds: int) -> str:
    return dt.datetime.fromtimestamp(milliseconds / 1000, dt.timezone.utc).strftime("%H:%M:%S.%f")[:-3]


def check_outcome(run: dict) -> None:
    def same(found, wanted, what):
        need(found == wanted, "R5", f"{what} is {found}, the plan states {wanted}")

    outcome = run["outcome"]
    same(assess(outcome), ("contradicted", {name: "holds" for name in HYPOTHESES}), "the assessment")
    same(outcome["reasons"], [], "the outcome reasons")
    same(outcome["permission_answer"], "unclear", "permission_answer")
    same([(p["call"], p["answer"]) for p in outcome["permissions"]], PERMISSIONS, "permissions")
    same((outcome["roles"], outcome["probe_roles"]), (ROLES, PROBE_ROLES), "the roles")
    for name, configuration in configurations(outcome).items():
        identity, call, answer, code, origin, reason, times = T1[name]
        job = f"{name.lower()}-action"
        report = run["reports"][job]["repeats"]
        admin = run["admin"][job]
        same((configuration["identity"], configuration["call"], configuration["answer"]), (identity, call, answer), name)
        same([(r["answer"], *error_of(r)) for r in configuration["repeats"]], [(answer, code, origin, reason)] * 5,
             f"{name} answers")
        same([r["elapsed_ms"] for r in report], times, f"{name} times")
        same(admin["service_account"], identity, f"{name} service account")
        same({k: (admin["offer"][k]["min_version"], admin["offer"][k]["max_version"]) for k in OFFER}, OFFER, f"{name} offer")
        same([r["client_errors"] for r in report], [[]] * 5, f"{name} client errors")
        same(broker_counts(run["reports"][job]), BROKERS_C2 if name == "C2" else [1] * 5, f"{name} broker counts")
        if name == "C0":
            lines = [r["log_lines"] for r in report]
            found = [int(C0_LOG.fullmatch(x[0]).group(1)) if len(x) == 1 and C0_LOG.fullmatch(x[0]) else None for x in lines]
            same(found, C0_LOG_MS, "C0 log lines")
            same([(b["connects"], b["disconnects"]) for r in report for b in r["brokers"] if b["state"] == "UP"],
                 [(2, 1)] * 5, "C0 connection counts")
        else:
            same([r["log_lines"] for r in report], [[]] * 5, f"{name} log lines")
        if name in ("C2", "C5"):
            same([[(e["name"], e["value"]) for e in r["config_entries"]] for r in admin["repeats"]], [CONFIG_ENTRIES] * 5,
                 f"{name} configuration entries")
    same([admin["repeats"][i]["requested_partitions"] for admin in [run["admin"]["c4-action"]] for i in range(5)],
         [2, 3, 4, 5, 6], "C4 requested partitions")
    for job, node in NODES.items():
        same(pod_facts(run, job)["node"], node, f"the node of {job}")
    limit = outcome["limit_check"]
    same((limit["status"], limit["ended_by"], limit["created"], limit["listed"], limit["listing_disagrees"]),
         ("complete", "error", LIMIT_CREATED, LIMIT_CREATED, False), "the limit check")
    same(error_of(limit["error"]), (44, "broker", LIMIT_TEXT), "the limit check error")
    creates = limit["creates"]
    same([(c["number"], c["result"]) for c in creates],
         [(n, "created") for n in range(1, LIMIT_CREATED + 1)] + [(LIMIT_CREATED + 1, "error")], "the limit creates")
    durations = [c["ended_ms"] - c["started_ms"] for c in creates]
    same((min(durations[:-1]), max(durations[:-1]), durations[-1], creates[-1]["ended_ms"]), (974, 1859, 546, 111324),
         "the limit check times")
    same(broker_counts(run["reports"]["c3-limit"]), [1], "the limit check broker count")
    after = run["states"]["d01-limit-after"]
    same((after["event_hub_count"], after["partition_count"]), (100, 165), "the listing after the limit check")
    same([time_of(run["states"][label]["observed_unix_ms"]) for label in BOUNDARIES], BOUNDARY_TIMES, "the T2 times")


# --- R6, R7, R8 ---------------------------------------------------------------

def rows(readme: str) -> list[str]:
    return [line for line in readme.split("\n") if line.startswith(f"| {ITEM} |")]


def check_base(readme: str) -> None:
    need(rows(readme) == [OLD_ROW], "R6", "README.md at the base commit does not hold the one old row")


def new_readme(working: str) -> str:
    found = rows(working)
    need(found in ([OLD_ROW], [NEW_ROW]), "R6", "README.md does not hold the old or the new row exactly once")
    return "\n".join(NEW_ROW if line == found[0] else line for line in working.split("\n"))


def check_identifiers(text: str, private: list[str], allowed: list[str]) -> None:
    for name in private:
        need(name not in text, "R7", "a rendered file holds the namespace or resource group name")
    need(re.search(r"(?<!\d)(?<!\d\.)(?:\d{1,3}\.){3}\d{1,3}(?!\.?\d)", text) is None, "R7", "a rendered file holds an IPv4 address")
    for word in ("azurecr", "core.windows.net"):
        need(word not in text, "R7", f"a rendered file holds {word}")
    for guid in re.findall(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", text):
        need(guid in allowed, "R7", "a rendered file holds a GUID that is not a checked pod_uid")


def check_texts(reports: dict) -> None:
    for job, report in reports.items():
        for repeat in report["repeats"]:
            if repeat["error"] is not None:
                need(repeat["error"]["reason"] in ERROR_TEXTS, "R7", f"{job} has an error text that the plan does not state")
            for line in repeat["log_lines"]:
                need(C0_LOG.fullmatch(line) is not None, "R7", f"{job} has a log line that the plan does not state")


def check_summary(summary: dict, suite: str, commit: str) -> None:
    need(summary.get("measurement_complete") is True, "R8", f"{suite} measurement is not complete")
    need(summary.get("break_passed") is True, "R8", f"{suite} did not pass the break threshold")
    need(summary.get("incomplete_reasons") == [], "R8", f"{suite} has incomplete reasons")
    need(summary.get("suite") == suite, "R8", f"the {suite} summary names another suite")
    need(summary.get("commit") == commit, "R8", f"the {suite} summary names another commit")


def mutation_facts(directory: pathlib.Path) -> dict:
    need(MUTATION_PAIR is not None, "R8", "no mutation pair is recorded; see MUTATION_PAIR")
    fast, full = MUTATION_PAIR["fast"], MUTATION_PAIR["full"]
    need(full["prove"]["status"] == "equivalent", "R8", "prove is not equivalent")
    facts = {}
    for suite, pair in (("fast", fast), ("full", full)):
        data = check_input(f"mutation-{suite}.zip", read_file(directory, f"mutation-{suite}.zip"), pair["summary_zip_sha256"])
        summary = json.loads(open_zip(data)["summary.json"])
        check_summary(summary, suite, pair["commit"])
        need(summary["run_id"] == pair["run"], "R8", f"the {suite} summary names another run")
        facts[suite] = {
            "run": pair["run"], "commit": pair["commit"], "suite": suite,
            "measurement_complete": True, "break_passed": True,
            "numerator": summary["numerator"], "denominator": summary["denominator"],
            "summary_zip_sha256": pair["summary_zip_sha256"],
        }
    facts["full"].update({"prove": full["prove"], "source": full["source"]})
    return {**facts, "inputs_equal": True, "judge_covered": False}


# --- rendering ----------------------------------------------------------------

def publication(run: dict, mutation: dict) -> dict:
    verdict, hypotheses = assess(run["outcome"])
    manifest = json.loads(run["manifest_bytes"])
    calls = {}
    for name, configuration in configurations(run["outcome"]).items():
        report = run["reports"][f"{name.lower()}-action"]["repeats"]
        states = {s: run["states"][f"d01-{name.lower()}-{s}"] for s in ("before", "after")}
        calls[name] = {
            "identity": configuration["identity"], "call": configuration["call"], "answer": configuration["answer"],
            "changed": configuration["changed"], "listing_disagrees": configuration["listing_disagrees"],
            "control": configuration["control"],
            **{s: {"event_hub_count": v["event_hub_count"], "partition_count": v["partition_count"]} for s, v in states.items()},
            "repeats": [{"repeat": j["repeat"], "answer": j["answer"], "code": j["code"], "origin": j["origin"],
                         "reason": j["reason"], "elapsed_ms": c["elapsed_ms"]}
                        for j, c in zip(configuration["repeats"], report)],
        }
    limit = run["outcome"]["limit_check"]
    boundaries = []
    for label in BOUNDARIES:
        state = run["states"][label]
        stamp = dt.datetime.fromtimestamp(state["observed_unix_ms"] / 1000, dt.timezone.utc)
        boundaries.append({
            "label": label, "observed_utc": stamp.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z",
            "event_hub_count": state["event_hub_count"], "partition_count": state["partition_count"],
        })
    inputs = [{"name": n, "source": s, "sha256": h} for n, (s, h) in INPUT_PINS.items()]
    inputs += [{"name": f"mutation-{s}.zip", "source": f"summary artifact of run {mutation[s]['run']}",
                "sha256": mutation[s]["summary_zip_sha256"]} for s in ("fast", "full")]
    inputs += [{"name": path, "source": f"git show at {RUN_HEAD}", "sha256": digest}
               for path, digest in ((EXPECTED_PATH, EXPECTED_SHA256), (SCENARIO_PATH, SCENARIO_SHA256))]
    return {
        "item": ITEM,
        "workload": "synthetic",
        "run": {
            "workflow_run_id": RUN_ID, "attempt": 1, "event": "workflow_dispatch", "ref": "main", "head_sha": RUN_HEAD,
            "created_at": "2027-01-01T12:32:53Z", "conclusion": "success", "run_kind": "batch", "items": "D01,D03",
            "run_id": RUN,
        },
        "expected_outcome": {"path": EXPECTED_PATH, "sha256": EXPECTED_SHA256},
        "scenario_definition": {"path": SCENARIO_PATH, "sha256": SCENARIO_SHA256},
        "proposed_verdict": verdict,
        "rule": RULE,
        "hypotheses": hypotheses,
        "calls": calls,
        "identities": IDENTITIES,
        "limit_check": {
            "ended_by": limit["ended_by"], "created": limit["created"], "listed": limit["listed"], "error": limit["error"],
            "ended_ms": limit["creates"][-1]["ended_ms"], "bounds": {"maximum": 133, "window_ms": 1800000},
        },
        "part_boundaries": boundaries,
        "judge": {"path": "infra/scripts/phase/namespace_batch.py", "commit": RUN_HEAD, "decision": BATCH_APPROVAL,
                  "verifier_ran": False},
        "broker_connection_counts": {
            **{f"C{n}": broker_counts(run["reports"][f"c{n}-action"]) for n in range(6)},
            "limit_check": broker_counts(run["reports"]["c3-limit"])[0],
        },
        "adr012_counts": "not_applicable",
        "validity": {"complete": run["outcome"]["complete"], "reasons": run["outcome"]["reasons"],
                     "jobs": [pod_facts(run, job) for job in JOBS]},
        "archive": {
            "archive_complete": run["receipt"]["archive_complete"], "gaps": run["receipt"]["gaps"],
            "expected_objects": manifest["totals"]["expected_objects"],
            "verified_objects": manifest["totals"]["verified_objects"],
            "manifest_sha256": MANIFEST_SHA256, "gaps_of_this_item": 6, "gap_cause": "not known",
            "publication_decision": BATCH_APPROVAL,
        },
        "environment": {"namespace_sku": "Premium", "processing_units": 1, "region": "uksouth",
                        "public_network_access_enabled": False, "node_size": "Standard_D4ds_v5",
                        "node_size_source": "inferred from infra/cluster/aks.tf at the run head; not captured by the run"},
        "versions": {
            "confluent_kafka": "2.16.0", "librdkafka": "2.16.0",
            "versions_source": "Directory.Packages.props and src/Parchwell.LoadGen/packages.lock.json at the run head; "
                               "the run recorded the versions in its private capture, not in a public artifact",
            "image_digests": {"loadgen": manifest["run"]["images"]["loadgen"].split("@")[1]},
        },
        "timings": {"batch": {"job": 164552316826, "started_utc": "2027-01-01T12:53:36Z", "completed_utc": "2027-01-01T13:52:39Z"},
                    "batch_stop": {"job": 164579890540, "started_utc": "2027-01-01T13:52:44Z",
                                   "completed_utc": "2027-01-01T13:53:36Z"}},
        "mutation_acceptance": mutation,
        "not_tested": NOT_TESTED,
        "inputs": inputs,
    }


def render_json(run: dict, mutation: dict) -> str:
    files = [{"path": path, "artifact_id": PODS_ARTIFACT, "sha256": run["run_file_sha256"][path],
              "content": run["run_files"][path]} for path in run_file_paths()]
    document = {"publication": publication(run, mutation), "run_files": files}
    return json.dumps(document, indent=2, ensure_ascii=True) + "\n"


def quoted(expected_yaml: str, hypothesis: str, key: str) -> str:
    """One folded block of a hypothesis as one line, so the report quotes the file and not a copy."""
    lines = expected_yaml.split("\n")
    first = next(i for i, line in enumerate(lines) if line.strip() == f"{hypothesis}:")
    start = next(i for i in range(first, len(lines)) if lines[i].strip() == f"{key}: >-")
    indent = len(lines[start]) - len(lines[start].lstrip())
    block = []
    for line in lines[start + 1:]:
        if len(line) - len(line.lstrip()) <= indent:
            break
        block.append(line.strip())
    return " ".join(block)


def mutation_text(mutation: dict) -> list[str]:
    out = []
    for suite in ("fast", "full"):
        facts = mutation[suite]
        out.append(
            f"- `{suite}`: [run {facts['run']}]({REPOSITORY}/actions/runs/{facts['run']}) at commit `{facts['commit']}`, "
            f"{facts['numerator']} of {facts['denominator']}, measurement complete and passed. Summary ZIP SHA-256 "
            f"`{facts['summary_zip_sha256']}`.")
    full = mutation["full"]
    out.append(f"- `prove`: `{full['prove']['status']}` ([record]({full['source']})).")
    return out


def render_report(run: dict, mutation: dict, expected_yaml: str) -> str:
    data = publication(run, mutation)
    artifacts = f"{REPOSITORY}/actions/runs/{RUN_ID}"
    docs = "https://github.com/MicrosoftDocs/azure-docs/blob/47d6a8b23699a34e1099a55a192a0595100989f9/articles/event-hubs"
    limit = data["limit_check"]
    creates = run["outcome"]["limit_check"]["creates"]
    durations = [c["ended_ms"] - c["started_ms"] for c in creates]
    after = run["states"]["d01-limit-after"]
    out = [TITLE, "", OPENING, "", f"Proposed verdict: `{data['proposed_verdict']}`.", ""]

    out += [
        "## In plain words", "",
        "The admin client is the part of a Kafka library that manages topics, in contrast to the parts that send and read "
        "messages.",
        "An event hub is what a Kafka client calls a topic.",
        "Azure Event Hubs Data Sender is an Azure role that \"Allows send access to Azure Event Hubs resources\", and Azure "
        "Event Hubs Data Owner is a role that \"Allows for full access to Azure Event Hubs resources\" (source 4).",
        "A developer with too little permission sees CreateTopics fail like a network fault and CreatePartitions fail like a "
        "server fault.",
        "Neither error text mentions permission.",
        "",
        "## What was tested", "",
        "Six configurations ran. Each made one call five times, each time with a fresh client.",
        "",
        "| Configuration | Identity | Roles and scope | Call |",
        "|---|---|---|---|",
    ]
    names = {"create_topics": "CreateTopics", "create_partitions": "CreatePartitions", "describe_configs": "DescribeConfigs"}
    for name, call in data["calls"].items():
        roles = "; ".join(f"{r['role']} on {'the namespace' if r['scope'] == 'namespace' else 'the ' + r['scope']}"
                          for r in data["identities"][call["identity"]])
        out.append(f"| {name} | `{call['identity']}` | {roles} | {names[call['call']]} |")
    out += [
        "",
        f"The run order was {', '.join(RUN_ORDER)}.",
        "The identity `probe` succeeded first and `loadgen` failed afterwards, on the same namespace.",
        "So the order does not explain the difference by time, such as a namespace that was not ready yet.",
        "The identity `probe` also sent a synthetic control message in C3, C4 and C5, and it was delivered.",
        "The expected outcome was approved before the run.",
        "It was written after two unpublished smokes with the same calls.",
        "",
        "## What Microsoft says", "",
        "Two Microsoft pages disagree.",
        "The configuration page lists \"Kafka AdminClient for topic management\" under \"Configuration not supported\", and "
        "says \"Use Azure portal, CLI, or ARM templates instead\" (source 1).",
        "The same page also says \"Partition count and retention set via Azure portal or APIs, not Kafka AdminClient\".",
        "The partitions page says \"Use the `AlterTopics` API (for example, via **kafka-topics** CLI tool) to increase the "
        "partition count.\" (source 2).",
        "This run tested CreatePartitions. The partitions page writes `AlterTopics`.",
        "",
        "## Results by call", "",
        "| Configuration | Identity | Call | Answer, all five repeats | Azure's listing before, then after | Times (ms) |",
        "|---|---|---|---|---|---|",
    ]
    answers = {
        "C0": f"code -195, local: `{C0_TEXT}`", "C1": f"code -1, broker: `{C1_TEXT}`",
        "C2": "succeeded", "C3": "succeeded", "C4": "succeeded, to 2, 3, 4, 5 and 6 partitions", "C5": "succeeded",
    }
    changes = {"C3": ", with `d01-create-r1` to `-r5`", "C4": ", `d01-partitions` from 1 to 6"}
    for name, call in data["calls"].items():
        before, end = call["before"], call["after"]
        times = ", ".join(str(r["elapsed_ms"]) for r in call["repeats"])
        out.append(
            f"| {name} | `{call['identity']}` | {names[call['call']]} | {answers[name]} | "
            f"{before['event_hub_count']} event hubs and {before['partition_count']} partitions, then "
            f"{end['event_hub_count']} and {end['partition_count']}{changes.get(name, '')} | {times} |")
    offer = run["admin"]["c0-action"]["offer"]
    out += [
        "",
        "C0 wrote one log line in each repeat. The line of repeat 1 is:",
        "",
        "```",
        run["reports"]["c0-action"]["repeats"][0]["log_lines"][0],
        "```",
        "",
        "`<namespace>` replaces the namespace name in the file itself.",
        f"The five lines differ only in the time, which was {', '.join(map(str, C0_LOG_MS))} ms.",
        "No other D01 repeat has a log line, and none has a client error.",
        "",
        "Each of the six `action` Jobs recorded the same offer from the service: CreateTopics versions "
        f"{offer['create_topics']['min_version']} to {offer['create_topics']['max_version']}, CreatePartitions "
        f"{offer['create_partitions']['min_version']} to {offer['create_partitions']['max_version']} and DescribeConfigs "
        f"{offer['describe_configs']['min_version']} to {offer['describe_configs']['max_version']}.",
        "DescribeConfigs returned the same four entries in all ten repeats, for both identities: "
        + ", ".join(f"`{k}` `{v}`" for k, v in CONFIG_ENTRIES) + ".",
        "",
        "## Permission", "",
        "`H_permission` holds.",
        "Two things are kept apart.",
        "",
        "- The error texts. Neither says not supported, and neither says not allowed. The texts alone do not separate the two.",
        "- The comparison. The same calls worked for the other identity on the same namespace, so the service does support "
        "them technically.",
        "",
        "The limits of the comparison are these.",
        "",
        "- The identities differ in role and in scope: Data Sender on one event hub against Data Owner on the namespace plus "
        "Data Receiver on one event hub.",
        "- Their pods ran on different nodes: C0 to C2 on the load generator node, C3 to C5 and the limit check on the "
        "workload node. DescribeConfigs worked from both.",
        "- The run does not separate the role from its scope.",
        "- The minimum permission is not shown.",
        "- That the reset connection is how the service rejects the call is an inference from the log line.",
        "",
        "## Limit check", "",
        "CreateTopics worked in C3, so the limit check ran.",
        "It was a separate Job, `d01-c3-limit`, that ran after D03 and started from the three Terraform event hubs.",
        "It created topics one at a time until the first error.",
        f"{limit['created']} creates succeeded, each in {min(durations[:-1])} to {max(durations[:-1])} ms.",
        f"Azure's listing then showed {after['event_hub_count']} event hubs and {after['partition_count']} partitions.",
        f"Create {len(creates)} ended after {durations[-1]} ms, {limit['ended_ms']} ms into the check, with code "
        f"{limit['error']['code']}, origin `{limit['error']['origin']}`, `{limit['error']['reason']}`.",
        f"The first error ended the check, before {limit['bounds']['maximum']} topics and before "
        f"{limit['bounds']['window_ms'] // 60000} minutes.",
        f"Create {len(creates)} would have been event hub {after['event_hub_count'] + 1}.",
        "Microsoft documents \"100 per PU\" event hubs for each namespace on Premium (source 3).",
        "The two are consistent.",
        "The error names no limit, so the check does not prove that limit.",
        "The [D05 report](../D05/2026-10-27.md) on that limit stays `untestable`.",
        "",
        "## Hypotheses", "",
    ]
    read = {
        "H_create_topics": "C3 answered `succeeded` in all five repeats, `listing_disagrees` is false, and Azure's listing "
                           "showed the five requested event hubs.",
        "H_create_partitions": "C4 answered `succeeded` in all five repeats, `listing_disagrees` is false, and Azure's "
                               "listing showed `d01-partitions` with 6 partitions.",
        "H_permission": "`permissions` gives `decides` for `create_topics` and for `create_partitions`.",
    }
    for name in HYPOTHESES:
        out += [
            f"`{name}`.",
            "",
            f"- Question: \"{quoted(expected_yaml, name, 'question')}\"",
            f"- `holds_when`: \"{quoted(expected_yaml, name, 'holds_when')}\"",
            f"- Values read: {read[name]}",
            f"- Outcome: `{data['hypotheses'][name]}`.",
            "",
        ]
    out += [
        "`H_permission` does not select the verdict.",
        "",
        "## Run validity and evidence", "",
        "The outcome file is complete with no reason recorded.",
        "",
        "| Listing | Observed (UTC) | Event hubs | Partitions |",
        "|---|---|---|---|",
    ]
    for entry in data["part_boundaries"]:
        out.append(f"| `{entry['label']}` | {entry['observed_utc']} | {entry['event_hub_count']} | {entry['partition_count']} |")
    counts = data["broker_connection_counts"]
    out += [
        "",
        "These listings show only the three Terraform event hubs between the parts of the run.",
        "So the D01 calls, D03 and the D01 limit check did not change each other's starting state.",
        "",
        "Broker connection counts by repeat: "
        + "; ".join(f"{n} {', '.join(map(str, counts[n]))}" for n in CONFIGURATIONS)
        + f"; limit check {counts['limit_check']}.",
        BROKER_DEFINITION,
        "In C0 that broker shows two connection attempts and one disconnect in each repeat. librdkafka counts as `connects` the "
        "\"Number of connection attempts, including successful and failed, and name resolution failures.\" (source 5).",
        "",
        "No independent check compared the client's settings with the baseline.",
        "The runner script judged the item and no verifier ran "
        "([ADR-019](../../docs/adr/ADR-019.md), \"For D01 and D03 only\").",
        "ADR-012 counts do not apply to this item. They are absent, not zero.",
        "",
        "Seven Jobs ran, each with one pod. All ended `Succeeded`, `Completed`, with exit code 0 and no restart.",
        "",
        "| Pod JSON path in the pods artifact | Node |",
        "|---|---|",
    ]
    out += [f"| `{j['pod_json']}` | `{j['node']}` |" for j in data["validity"]["jobs"]]
    out += [
        "",
        "No public pod log exists. The client reports hold the errors and the log lines.",
        "",
        f"The artifacts of [run {RUN_ID}]({artifacts}) and its job logs "
        f"([batch]({artifacts}/job/164552316826), [batch-stop]({artifacts}/job/164579890540)) are the evidence.",
        "The artifacts expire at 2027-04-01T12:32:54Z.",
        "At cleanup the batch job destroyed 41 resources and the stop job stopped the cluster.",
        "",
        "The private archive of the run reports `archive_complete` false.",
        "It has six gaps, all `monitoring_incomplete` with the boundary `native capture incomplete`, one for each D01 "
        "`action` Job.",
        "All 73 expected objects are verified.",
        "The cause is not known.",
        "In this run's manifest the private monitoring index of each `action` Job is 3376 bytes for C0 to C2 and 3366 bytes for "
        "C3 to C5.",
        f"The [batch plan]({BATCH_PLAN}), section 1.2, was written before this run and studied an earlier run with indexes of "
        "those lengths.",
        "It inferred, by length only, that one client of five in each unit had one unknown diagnostic and that no report was "
        "missing.",
        "That the same holds for this run is an inference from the equal lengths. Nobody read this run's indexes.",
        "This pack does not claim complete retained evidence for the run.",
        "The judge of D01 reads the capture and Azure's listing, never the affected index.",
        f"Hari decided that D01 may be published with these gaps ([approval]({BATCH_APPROVAL}), point 5).",
        "",
        "## Environment, versions and mutation acceptance", "",
        "The namespace was Premium with one processing unit, in `uksouth`, with public network access disabled.",
        "The node size `Standard_D4ds_v5` is read from `infra/cluster/aks.tf` at the run head. The run did not capture it.",
        f"The client was Confluent.Kafka {data['versions']['confluent_kafka']} with librdkafka "
        f"{data['versions']['librdkafka']}, as read from the repository at the run head.",
        "The run recorded the versions only in its private capture.",
        f"The load generator image digest was `{data['versions']['image_digests']['loadgen']}`.",
        "",
        "The mutation runs measure the verifier.",
        "The verifier did not judge this item, so they do not cover this judge.",
        "",
        *mutation_text(mutation),
        "",
        f"For D01 the pair counts at its own commit, `{mutation['full']['commit']}` ([decision]({PAIR_DECISION})).",
        "A later change of a mutation input on `main` needs no new pair for D01.",
        "Both runs' mutation inputs equalled those of `main` at `4ac53becd52184a1baefeca068f1488bf8f670cd`, when this pack was "
        "made.",
        "",
        *(["Hari also allowed a `fast` and a `full` run on two different commits for D01 and D03 "
           f"([approval]({APPROVAL}), point 3). The two runs above are on one commit.", ""]
          if mutation["fast"]["commit"] == mutation["full"]["commit"] else
          [f"The two runs are on different commits, which Hari allowed for D01 and D03 ([approval]({APPROVAL}), point 3).", ""]),
        "## Not tested", "",
        *[f"- {text}" for text in NOT_TESTED],
        "",
        "Terraform remains the way this project creates topics, whatever the verdict is "
        "([ADR-002](../../docs/adr/ADR-002.md)).",
        "",
        "## Sources", "",
        f"1. Microsoft, [`apache-kafka-configurations.md`]({docs}/apache-kafka-configurations.md), at "
        "`47d6a8b23699a34e1099a55a192a0595100989f9`, lines 24, 144 and 150.",
        f"2. Microsoft, [`dynamically-add-partitions.md`]({docs}/dynamically-add-partitions.md), at the same commit, line 57.",
        f"3. Microsoft, [`includes/event-hubs-tier-limits.md`]({docs}/includes/event-hubs-tier-limits.md), at the same commit, "
        "line 31.",
        "4. Microsoft, [`built-in-roles/analytics.md`](https://github.com/MicrosoftDocs/azure-docs/blob/"
        "47d6a8b23699a34e1099a55a192a0595100989f9/articles/role-based-access-control/built-in-roles/analytics.md), at the "
        "same commit, sections \"Azure Event Hubs Data Owner\" and \"Azure Event Hubs Data Sender\".",
        "5. librdkafka v2.16.0 [`STATISTICS.md`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md), "
        "line 110.",
        f"6. The expected outcome, [`{EXPECTED_PATH}`](../../{EXPECTED_PATH}), SHA-256 `{EXPECTED_SHA256}`.",
        "",
    ]
    return "\n".join(out)


# --- driver -------------------------------------------------------------------

def load_inputs(directory: pathlib.Path) -> dict:
    data = {name: check_input(name, read_file(directory, name), pin) for name, (_, pin) in INPUT_PINS.items()}
    batch, stop = data["batch.log"].decode(), data["stop.log"].decode()
    check_logs(batch, stop)
    expected = check_input(EXPECTED_PATH, git_show(RUN_HEAD, EXPECTED_PATH), EXPECTED_SHA256)
    check_input(SCENARIO_PATH, git_show(RUN_HEAD, SCENARIO_PATH), SCENARIO_SHA256)
    return {"run": load_run(data[CANDIDATES_ZIP], data[PODS_ZIP], data[ARCHIVE_ZIP]),
            "batch": batch, "stop": stop, "expected": expected.decode()}


def checked(loaded: dict) -> None:
    check_validity(loaded["run"])
    check_sources(loaded["run"])
    check_outcome(loaded["run"])
    check_texts(loaded["run"]["reports"])
    check_base(git_show(BASE, "README.md").decode())


def pod_uids(run: dict) -> list[str]:
    return [admin["pod_uid"] for admin in run["admin"].values()]


def render(loaded: dict, mutation: dict) -> dict[str, str]:
    rendered = {
        RESULT_JSON: render_json(loaded["run"], mutation),
        RESULT_MD: render_report(loaded["run"], mutation, loaded["expected"]),
    }
    private = private_names(loaded["batch"])
    for text in [*rendered.values(), NEW_ROW]:
        check_identifiers(text, private, pod_uids(loaded["run"]))
        need(text.isascii(), "R7", "a rendered file holds a character that is not ASCII")
    return rendered


def generate(directory: pathlib.Path, check: bool) -> int:
    loaded = load_inputs(directory)
    checked(loaded)
    rendered = render(loaded, mutation_facts(directory))
    readme = new_readme((ROOT / "README.md").read_text())
    if check:
        differences = [p for p, t in rendered.items() if read_file(ROOT, p) != t.encode()]
        if readme != (ROOT / "README.md").read_text():
            differences.append("README.md row")
        for name in differences:
            print(f"FAIL check: {name} differs")
        if differences:
            return 1
        print("PASS check")
        return 0
    rendered["README.md"] = readme
    for path, text in rendered.items():
        target = ROOT / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
        print(f"wrote {path}")
    return 0


class Cases:
    def __init__(self):
        self.count = 0

    def expect(self, name: str, passes: bool, function, *arguments, reason: str = "") -> None:
        self.count += 1
        try:
            function(*arguments)
        except Failure as failure:
            if passes:
                raise Failure("self-test", f"{name}: {failure}") from None
            if reason not in str(failure):
                raise Failure("self-test", f"{name}: failed for another reason: {failure}") from None
            return
        if not passes:
            raise Failure("self-test", f"{name}: accepted")

    def equal(self, name: str, found, wanted) -> None:
        self.count += 1
        if found != wanted:
            raise Failure("self-test", f"{name}: got {found}, wanted {wanted}")


def edited(run: dict, change) -> dict:
    other = copy.deepcopy(run)
    change(other)
    return other


# --- self-test ----------------------------------------------------------------

def configuration(run: dict, name: str) -> dict:
    return next(c for c in run["outcome"]["configurations"] if c["configuration_id"] == name)


def failed_call(run: dict, name: str) -> None:
    """The call fails for `probe` and changes nothing."""
    configuration(run, name).update(answer="other_error", changed=False)
    for repeat in configuration(run, name)["repeats"]:
        repeat["answer"] = "other_error"


def permission(run: dict, call: str, answer: str) -> None:
    next(p for p in run["outcome"]["permissions"] if p["call"] == call)["answer"] = answer


def self_test(directory: pathlib.Path) -> int:
    loaded = load_inputs(directory)
    checked(loaded)
    run, batch, stop = loaded["run"], loaded["batch"], loaded["stop"]
    cases = Cases()

    # R1
    sample = b"synthetic input"
    cases.expect("pinned input", True, check_input, "sample", sample, sha256(sample))
    cases.expect("one byte changed", False, check_input, "sample", sample + b"!", sha256(sample))
    cases.expect("missing input", False, check_input, "sample", None, sha256(sample),
                 reason="sample is missing")
    plain = "\n".join(log_lines(batch))
    for name, old, new in (("capacity 2", "capacity                                  = 1", "capacity = 2"),
                           ("public access", "public_network_access_enabled             = false",
                            "public_network_access_enabled = true"),
                           ("no destroy line", "Destroy complete! Resources: 41 destroyed.", "x")):
        need(old in plain, "self-test", f"{name}: text not found")
        cases.expect(name, False, check_logs, plain.replace(old, new), stop)
    cases.expect("no aks_stopped", False, check_logs, batch, stop.replace("aks_stopped", "x"))
    cases.expect("expected.yaml changed", False, check_input, EXPECTED_PATH, loaded["expected"].encode() + b" ", EXPECTED_SHA256)

    # R2
    def invalid(name, change, reason):
        cases.expect(name, False, check_validity, edited(run, change), reason=reason)

    invalid("outcome byte changed", lambda r: r.update(candidate_outcome=r["candidate_outcome"] + b" "), "differs between")
    for key, value in (("run_id", "probe-1-1"), ("source_commit", "f99bb8f1fbe351720942df7e3221b6f68dcecf18")):
        invalid(f"run file {key}", lambda r, k=key, v=value: r["states"]["d01-c0-before"].update({k: v}), "another run")
    invalid("five gaps", lambda r: r["receipt"]["gaps"].pop(), "six")
    invalid("seven gaps", lambda r: r["receipt"]["gaps"].append(r["receipt"]["gaps"][0]), "six")
    invalid("archive complete", lambda r: r["receipt"].update(archive_complete=True), "incomplete one")
    invalid("manifest byte changed", lambda r: r.update(manifest_bytes=r["manifest_bytes"] + b" "), "another SHA-256")
    manifest = json.loads(run["manifest_bytes"])
    manifest["totals"].update(verified_objects=72)
    changed = json.dumps(manifest).encode()
    other = edited(run, lambda r: (r.update(manifest_bytes=changed), r["receipt"]["manifest"].update(sha256=sha256(changed))))
    cases.expect("72 verified objects", False, check_validity, other, sha256(changed), reason="73 of 73")

    def ended(r):
        return r["pods"]["c1-action"]["items"][0]["status"]["containerStatuses"][0]

    invalid("security finding", lambda r: r["outcome"].update(security_finding=True), "security finding")
    invalid("run order", lambda r: r["outcome"].update(run_order=list(CONFIGURATIONS)), "run order")
    invalid("exit code 137", lambda r: ended(r)["state"]["terminated"].update(exitCode=137), "cleanly")
    invalid("restart count 1", lambda r: ended(r).update(restartCount=1), "cleanly")
    invalid("other job name", lambda r: r["reports"]["c1-action"].update(job_name="x"), "another Job")
    invalid("other pod uid", lambda r: r["pods"]["c1-action"]["items"][0]["metadata"].update(uid="x"), "another pod")

    # R3
    def assessed(change=lambda r: None):
        return assess(edited(run, change)["outcome"])

    def verdict_and(name, change, verdict, **wanted):
        found, hypotheses = assessed(change)
        cases.equal(name, (found, {k: hypotheses[k] for k in wanted}), (verdict, wanted))

    everything = dict.fromkeys(HYPOTHESES, "holds")
    verdict_and("this run", lambda r: None, "contradicted", **everything)
    verdict_and("C3 fails", lambda r: failed_call(r, "C3"), "contradicted", H_create_topics="contradicted")
    verdict_and("C3 and C4 fail", lambda r: (failed_call(r, "C3"), failed_call(r, "C4")), "confirmed",
                H_create_topics="contradicted", H_create_partitions="contradicted")
    verdict_and("control failed", lambda r: (failed_call(r, "C3"), configuration(r, "C3")["control"].update(outcome="failed")),
                None, H_create_topics="undecided")
    verdict_and("failed but changed", lambda r: (failed_call(r, "C3"), configuration(r, "C3").update(changed=True)),
                None, H_create_topics="undecided")
    verdict_and("listing disagrees", lambda r: configuration(r, "C3").update(listing_disagrees=True), None,
                H_create_topics="undecided")
    verdict_and("C4 mixed", lambda r: configuration(r, "C4").update(answer="mixed"), None, H_create_partitions="undecided")
    verdict_and("not complete", lambda r: r["outcome"].update(complete=False), None,
                **dict.fromkeys(HYPOTHESES, "undecided"))
    for call, answer, wanted in (("create_topics", "not_needed", "contradicted"), ("create_topics", "unproven", "undecided"),
                                 ("create_partitions", "no_effect", "contradicted"),
                                 ("create_partitions", "changes_error", "contradicted")):
        verdict_and(f"{call} {answer}", lambda r, c=call, a=answer: permission(r, c, a), "contradicted", H_permission=wanted)

    # R4
    def differs(name, change, reason):
        cases.expect(name, False, check_sources, edited(run, change), reason=reason)

    cases.expect("all listings", True, check_listings, run["states"])
    differs("reason differs", lambda r: configuration(r, "C1")["repeats"][0].update(reason="x"), "differs from the client")

    def five(r):
        next(h for h in r["states"]["d01-c4-after"]["event_hubs"] if h["name"] == "d01-partitions").update(partitions=5)

    differs("C4 after with 5", five, "d01-c4-after")

    def swapped_hub(r):
        next(h for h in r["states"]["d01-limit-after"]["event_hubs"] if h["name"] == "d01-limit-050").update(name="d01-limit-098")

    differs("limit hub 050 for 098", swapped_hub, "d01-limit-after")
    differs("C1 code -2", lambda r: configuration(r, "C1")["repeats"][0].update(code=-2), "differs from the client")
    differs("C1 origin local", lambda r: configuration(r, "C1")["repeats"][0].update(origin="local"), "differs from the client")
    differs("C3 client error", lambda r: r["reports"]["c3-action"]["repeats"][0].update(result="error"), "did not succeed")
    differs("limit code 43", lambda r: r["outcome"]["limit_check"]["error"].update(code=43), "limit check error")

    # R5
    def outcome_case(name, passes, change, reason=""):
        cases.expect(name, passes, check_outcome, edited(run, change), reason=reason)

    for value, passes in ((799, False), (800, True), (801, False)):
        outcome_case(f"C0 time {value}", passes,
                     lambda r, v=value: r["reports"]["c0-action"]["repeats"][0].update(elapsed_ms=v),
                     "" if passes else "C0 times")
    outcome_case("96 created", False, lambda r: r["outcome"]["limit_check"].update(created=96, listed=96), "the limit check")

    def one_up(r):
        brokers = r["reports"]["c2-action"]["repeats"][0]["brokers"]
        next(b for b in brokers if b["state"] == "UP").update(state="INIT")

    outcome_case("C2 one broker UP", False, one_up, "C2 broker counts")
    outcome_case("entry changed", False,
                 lambda r: r["admin"]["c2-action"]["repeats"][0]["config_entries"][0].update(value="1"), "entries")

    # R6
    readme = git_show(BASE, "README.md").decode()
    cases.expect("no row", False, check_base, readme.replace(OLD_ROW + "\n", ""))
    cases.expect("two rows", False, check_base, readme.replace(OLD_ROW, OLD_ROW + "\n" + OLD_ROW))
    cases.expect("row byte changed", False, check_base, readme.replace(OLD_ROW, OLD_ROW.replace("Unpublished.", "Unpublished")))
    cases.expect("working old row", True, new_readme, readme)
    cases.expect("working new row", True, new_readme, readme.replace(OLD_ROW, NEW_ROW))
    cases.expect("working other row", False, new_readme, readme.replace(OLD_ROW, NEW_ROW.replace("five", "six")))

    # R7
    private, uids = private_names(batch), pod_uids(run)
    for name, text in (("namespace", private[0]), ("resource group", private[1]), ("address", "10.0.0.4"),
                       ("registry", "azurecr"), ("storage", "core.windows.net"),
                       ("other GUID", "00000000-0000-0000-0000-000000000001")):
        cases.expect(name, False, check_identifiers, f"a {text} b", private, uids)
    cases.expect("this run's texts", True, check_texts, run["reports"])
    cases.expect("fourth error text", False, check_texts,
                 edited(run, lambda r: r["reports"]["c1-action"]["repeats"][0]["error"].update(reason="x"))["reports"])

    def longer(r):
        r["reports"]["c0-action"]["repeats"][0]["log_lines"][0] += " word"

    cases.expect("longer log line", False, check_texts, edited(run, longer)["reports"])

    # R8
    commit = "0" * 40
    good = {"measurement_complete": True, "break_passed": True, "incomplete_reasons": [], "suite": "full", "commit": commit}
    cases.expect("summary", True, check_summary, good, "full", commit)
    for key, value in (("break_passed", False), ("measurement_complete", False), ("incomplete_reasons", ["x"]),
                       ("suite", "fast"), ("commit", "1" * 40)):
        cases.expect(f"summary {key}", False, check_summary, {**good, key: value}, "full", commit)

    # The rendered files pass R7 with made-up mutation facts, whether or not a pair is recorded.
    facts = {"run": "0", "commit": commit, "suite": "fast", "measurement_complete": True, "break_passed": True,
             "numerator": 1, "denominator": 1, "summary_zip_sha256": "0" * 64}
    made_up = {"fast": facts, "full": {**facts, "prove": {"status": "equivalent"}, "source": REPOSITORY},
               "inputs_equal": True, "judge_covered": False}
    cases.expect("render", True, render, loaded, made_up)

    print(f"PASS self-test: {cases.count} predicate checks")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=pathlib.Path, required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--self-test", action="store_true")
    arguments = parser.parse_args()
    try:
        if arguments.self_test:
            return self_test(arguments.inputs)
        return generate(arguments.inputs, arguments.check)
    except Failure as failure:
        print(failure)
        return 1


if __name__ == "__main__":
    sys.exit(main())
