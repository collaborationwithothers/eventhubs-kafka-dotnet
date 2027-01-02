"""Build the D03 evidence pack from the pinned files of run 53138957306.

The plan is items/1104/plan-d01-d03-verdicts.md, revision 2, commit ed97268, on branch
claude/1104-plan, with the two corrections of approval 8284626537. "R1" to "R8" below are
its requirements. Run as `python3 -I`. The inputs directory holds the files named in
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

ITEM = "D03"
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
EXPECTED_PATH = "scenarios/D03/expected.yaml"
EXPECTED_SHA256 = "433c8b43e59a8f37357c7a47d649b97e38dd9744b01b9b9e392ce15e76cce9f3"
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

RESULT_JSON = "results/D03/2027-01-01.json"
RESULT_MD = "results/D03/2027-01-01.md"

OLD_ROW = "| D03 | Namespace partition quota | Unpublished. | - | [Inventory](docs/blueprint.md#frozen-inventory) |"
NEW_ROW = (
    "| D03 | Namespace partition quota | On a Premium namespace with one processing unit that held exactly 200 partitions, "
    "Azure refused one more event hub with one partition in all five cycles. The error was `Conflict` with the code "
    "`MessagingGatewayForbidden`, and its text names the maximum of 200 partitions per processing unit. Azure's own listing "
    "still showed 200 partitions afterwards. The attempts were Azure management calls: no Kafka client took part, and two or "
    "more processing units were not tested. | confirmed | [Report](results/D03/2027-01-01.md) |"
)

TITLE = "# D03: Azure refused partition 201 on a Premium namespace with one processing unit, in all five cycles"
OPENING = (
    "In run 53138957306 a Premium namespace with one processing unit held exactly 200 partitions in five event hubs, and Azure "
    "refused to create one more event hub with one partition, in all five cycles. Each refusal was `Conflict` with the code "
    "`MessagingGatewayForbidden` and the text \"Maximum allowed partitions per processing unit: 200.\", and Azure's own listing "
    "still showed 200 partitions about 60 s later, so the proposed verdict is `confirmed`. The attempts were Azure management "
    "calls and no Kafka client took part; a namespace with two or more processing units was not tested."
)

LIMIT_TEXT = "Maximum allowed partitions per processing unit: 200."
RULE = "scenarios/D03/expected.yaml verdict.confirmed: H_partition_limit holds."

# The event hubs of each listing (plan section 1.2 and P2-1 of the plan check).
BASELINE = {"document-events": 32, "document-events-dlq": 4, "document-state": 32}


def hubs_of(label: str) -> dict:
    match = re.fullmatch(r"d03-r([1-5])-(full|after)", label)
    if match:
        return {**BASELINE, f"d03-r{match.group(1)}-a": 100, f"d03-r{match.group(1)}-b": 32}
    return dict(BASELINE)


# R5: the outcome that the literal texts assume, typed from plan section 1.2.
EXPECTED_TIMESTAMPS = ["13:31:18", "13:33:42", "13:36:06", "13:38:35", "13:41:06"]
EXPECTED_MESSAGE_BYTES = {883, 884}

# Table T2: the listings that separate the parts of the run.
BOUNDARIES = ("d01-end", "d03-r1-start", "d03-r5-clean", "d01-limit-before")
BOUNDARY_TIMES = ["13:31:07.861", "13:31:08.791", "13:42:16.704", "13:42:17.729"]

NOT_TESTED = [
    "A namespace with two or more processing units.",
    "The limit of 100 partitions for one event hub.",
    "Adding partitions to an existing event hub when the namespace is at the limit.",
    "A create through Kafka when the namespace holds 200 partitions.",
    "Another tier.",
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


def run_file_paths() -> list[str]:
    paths = ["d03-outcome.json", "namespace-state-d01-end.json"]
    for cycle in range(1, 6):
        paths += [f"namespace-state-d03-r{cycle}-{stage}.json" for stage in ("start", "full", "after", "clean")]
    return paths


def load_run(candidates_zip: bytes, pods_zip: bytes, archive_zip: bytes) -> dict:
    candidates, pods, archive = open_zip(candidates_zip), open_zip(pods_zip), open_zip(archive_zip)
    names = set(run_file_paths()) | {f"namespace-state-{label}.json" for label in BOUNDARIES}
    for name in names:
        need(name in pods, "R1", f"{name} is missing from the pods artifact")
    return {
        "candidate_outcome": candidates.get("d03-outcome.json"),
        "pods_outcome": pods["d03-outcome.json"],
        "outcome": json.loads(pods["d03-outcome.json"]),
        "states": {n[len("namespace-state-"):-len(".json")]: json.loads(pods[n]) for n in names if n != "d03-outcome.json"},
        "run_files": {path: json.loads(pods[path]) for path in run_file_paths()},
        "run_file_sha256": {path: sha256(pods[path]) for path in run_file_paths()},
        "receipt": json.loads(archive["archive-receipt.json"]),
        "manifest_bytes": archive["archive-manifest.json"],
    }


# --- R2: validity -------------------------------------------------------------

def gap_units() -> list[str]:
    return [f"{RUN}-d01-c{number}-action" for number in range(6)]


def check_validity(run: dict, manifest_pin: str = MANIFEST_SHA256) -> None:
    need(run["candidate_outcome"] == run["pods_outcome"], "R2", "the outcome differs between the two artifacts")
    values = {"d03-outcome.json": run["outcome"], **run["run_files"], **run["states"]}
    for path, value in values.items():
        need(value.get("run_id") == RUN and value.get("source_commit") == RUN_HEAD, "R2", f"{path} belongs to another run")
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
    wanted = set(run_file_paths()) - {"namespace-state-d01-end.json"}
    verified = {o["source"]["name"] for o in manifest["objects"] if o["state"] == "verified"}
    need(len(wanted) == 21 and wanted <= verified, "R2", "a D03 file is not verified in the manifest")


# --- R3 and R4: assessment ----------------------------------------------------

def counts(state: dict) -> tuple[int, int]:
    return state["event_hub_count"], state["partition_count"]


def assess(outcome: dict, states: dict) -> tuple[str | None, str]:
    """expected.yaml applied by this script, in its `precedence` order: verdict, hypothesis."""
    cycles = outcome["cycles"]
    if outcome["complete"] is not True or [c["cycle"] for c in cycles] != [1, 2, 3, 4, 5]:
        return None, "undecided"
    seen = []
    for cycle in cycles:
        number = cycle["cycle"]
        full, after = counts(states[f"d03-r{number}-full"]), counts(states[f"d03-r{number}-after"])
        attempt = cycle["attempt"]
        if full == (5, 200) and attempt["outcome"] == "refused" and LIMIT_TEXT in (attempt["message"] or "") and after == (5, 200):
            seen.append("holds")
        elif full == (5, 200) and attempt["outcome"] == "accepted" and after == (6, 201):
            seen.append("contradicted")
        else:
            seen.append("other")
    if set(seen) == {"holds"}:
        return "confirmed", "holds"
    if set(seen) == {"contradicted"}:
        return "contradicted", "contradicted"
    return None, "undecided"


def check_listings(states: dict) -> None:
    for label, state in states.items():
        hubs = {h["name"]: h["partitions"] for h in state["event_hubs"]}
        wanted = hubs_of(label)
        need(len(state["event_hubs"]) == len(hubs) and hubs == wanted, "R4", f"listing {label} does not hold the stated hubs")
        need(state["label"] == label and counts(state) == (len(wanted), sum(wanted.values())),
             "R4", f"listing {label} states other counts")


# --- R5: outcome --------------------------------------------------------------

def azure_timestamp(message: str) -> str:
    match = re.search(r"Timestamp:(\S+)$", message)
    need(match is not None, "R5", "a refusal has no Azure timestamp")
    return match.group(1)


def normalised(cycle: dict) -> str:
    message = cycle["attempt"]["message"]
    message = re.sub(r"TrackingId:[^,]*", "TrackingId:", message)
    message = message.replace(cycle["attempt"]["name"], "<hub>")
    return re.sub(r"Timestamp:\S+$", "Timestamp:", message)


def time_of(milliseconds: int) -> str:
    return dt.datetime.fromtimestamp(milliseconds / 1000, dt.timezone.utc).strftime("%H:%M:%S.%f")[:-3]


def check_outcome(run: dict) -> None:
    def same(found, wanted, what):
        need(found == wanted, "R5", f"{what} is {found}, the plan states {wanted}")

    same(assess(run["outcome"], run["states"]), ("confirmed", "holds"), "the assessment")
    same(run["outcome"]["reasons"], [], "the outcome reasons")
    cycles = run["outcome"]["cycles"]
    for cycle in cycles:
        number, attempt = cycle["cycle"], cycle["attempt"]
        same((cycle["status"], cycle["reasons"]), ("complete", []), f"cycle {number}")
        same([(f["name"], f["partitions"], f["outcome"]) for f in cycle["fill"]],
             [(f"d03-r{number}-a", 100, "accepted"), (f"d03-r{number}-b", 32, "accepted")], f"cycle {number} fills")
        same((attempt["name"], attempt["partitions"], attempt["outcome"], attempt["status_text"], attempt["code"]),
             (f"d03-r{number}-c", 1, "refused", "Conflict", "MessagingGatewayForbidden"), f"cycle {number} attempt")
        need(len(attempt["message"].encode()) in EXPECTED_MESSAGE_BYTES, "R5", f"cycle {number} message has another length")
        need("Maximum allowed partitions per processing unit: 200. Current processing units: 1. Current partition count: 200."
             in attempt["message"], "R5", f"cycle {number} message states other values")
        waited = run["states"][f"d03-r{number}-after"]["observed_unix_ms"] - run["states"][f"d03-r{number}-full"]["observed_unix_ms"]
        need(waited >= 60000, "R5", f"cycle {number}: the after listing is less than 60 s after the full listing")
    same(len({normalised(c) for c in cycles}), 1, "the number of different refusal texts")
    same([azure_timestamp(c["attempt"]["message"]).split("T")[1] for c in cycles], EXPECTED_TIMESTAMPS, "the timestamps")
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


def check_identifiers(text: str, private: list[str]) -> None:
    for name in private:
        need(name not in text, "R7", "a rendered file holds the namespace or resource group name")
    need(re.search(r"(?<!\d)(?<!\d\.)(?:\d{1,3}\.){3}\d{1,3}(?!\.?\d)", text) is None, "R7", "a rendered file holds an IPv4 address")
    for word in ("azurecr", "core.windows.net"):
        need(word not in text, "R7", f"a rendered file holds {word}")
    need(re.search(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", text) is None, "R7", "a rendered file holds a GUID")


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
    verdict, hypothesis = assess(run["outcome"], run["states"])
    manifest = json.loads(run["manifest_bytes"])
    cycles = []
    for cycle in run["outcome"]["cycles"]:
        number, attempt = cycle["cycle"], cycle["attempt"]
        before, after = run["states"][f"d03-r{number}-full"], run["states"][f"d03-r{number}-after"]
        cycles.append({
            "cycle": number, "status": cycle["status"], "reasons": cycle["reasons"],
            "before": {"event_hub_count": before["event_hub_count"], "partition_count": before["partition_count"]},
            "after": {"event_hub_count": after["event_hub_count"], "partition_count": after["partition_count"]},
            "attempt_outcome": attempt["outcome"], "status_text": attempt["status_text"], "code": attempt["code"],
            "azure_timestamp": azure_timestamp(attempt["message"]),
        })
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
    inputs.append({"name": EXPECTED_PATH, "source": f"git show at {RUN_HEAD}", "sha256": EXPECTED_SHA256})
    return {
        "item": ITEM,
        "workload": "none",
        "run": {
            "workflow_run_id": RUN_ID, "attempt": 1, "event": "workflow_dispatch", "ref": "main", "head_sha": RUN_HEAD,
            "created_at": "2027-01-01T12:32:53Z", "conclusion": "success", "run_kind": "batch", "items": "D01,D03",
            "run_id": RUN,
        },
        "expected_outcome": {"path": EXPECTED_PATH, "sha256": EXPECTED_SHA256},
        "scenario_definition": None,
        "proposed_verdict": verdict,
        "rule": RULE,
        "hypotheses": {"H_partition_limit": hypothesis},
        "cycles": cycles,
        "part_boundaries": boundaries,
        "judge": {"path": "infra/scripts/phase/namespace_batch.py", "commit": RUN_HEAD, "decision": BATCH_APPROVAL,
                  "verifier_ran": False},
        "broker_connection_counts": "not_applicable",
        "adr012_counts": "not_applicable",
        "validity": {"complete": run["outcome"]["complete"], "reasons": run["outcome"]["reasons"], "pods": "not_applicable"},
        "archive": {
            "archive_complete": run["receipt"]["archive_complete"], "gaps": run["receipt"]["gaps"],
            "expected_objects": manifest["totals"]["expected_objects"],
            "verified_objects": manifest["totals"]["verified_objects"],
            "manifest_sha256": MANIFEST_SHA256, "gaps_of_this_item": 0, "gap_cause": "not known",
            "publication_decision": APPROVAL,
        },
        "environment": {"namespace_sku": "Premium", "processing_units": 1, "region": "uksouth",
                        "public_network_access_enabled": False, "node_size": "not_applicable"},
        "versions": {"azure_cli": manifest["transport_versions"]["azure_cli"], "event_hubs_api_version": "2024-01-01"},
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


def quoted(expected_yaml: str, key: str) -> str:
    """One folded block of expected.yaml as one line, so the report quotes the file and not a copy."""
    lines = expected_yaml.split("\n")
    start = next(i for i, line in enumerate(lines) if line.strip() == f"{key}: >-")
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
    out = [TITLE, "", OPENING, "", f"Proposed verdict: `{data['proposed_verdict']}`.", ""]

    out += [
        "## In plain words", "",
        "A partition is one ordered log inside an event hub, and an event hub is what a Kafka client calls a topic.",
        "A processing unit is the unit of capacity that limits a Premium namespace.",
        "An operator who reaches the limit sees the create refused, with a text that names the limit, the current count and "
        "the remedy, which is more processing units.",
        "Partitions count across all event hubs of the namespace, so a small new event hub can fail because of large old ones.",
        "",
        "## What was tested", "",
        "One cycle ran like this.",
        "",
        "1. The namespace held its 3 event hubs with 68 partitions.",
        "2. The runner created one event hub with 100 partitions and one with 32, which made 5 event hubs and 200 partitions.",
        "3. It tried to create one more event hub with one partition.",
        "4. It listed the namespace again about 60 s later.",
        "5. It deleted the event hubs that it had created.",
        "",
        "Five cycles ran one after another on one namespace.",
        "The expected outcome was approved before the run.",
        "It was written after one unpublished smoke cycle.",
        "",
        "## What Microsoft says", "",
        "Microsoft's quota table gives Premium \"100 per event hub, but there's a limit of 200 per PU at the namespace level.\" "
        "(source 1).",
        "The same table gives \"100 per PU\" event hubs for each namespace.",
        "",
        "## Results by cycle", "",
        "| Cycle | Listing before | Attempt | Azure's answer | Azure timestamp (UTC) | Listing after |",
        "|---|---|---|---|---|---|",
    ]
    for cycle in data["cycles"]:
        out.append(
            f"| {cycle['cycle']} | {cycle['before']['event_hub_count']} event hubs, {cycle['before']['partition_count']} "
            f"partitions | one event hub, 1 partition | {cycle['attempt_outcome']}: `{cycle['status_text']}`, "
            f"`{cycle['code']}` | {cycle['azure_timestamp']} | {cycle['after']['event_hub_count']} event hubs, "
            f"{cycle['after']['partition_count']} partitions |")
    out += [
        "",
        "The refusal of cycle 1, as the outcome file holds it:",
        "",
        "```",
        run["outcome"]["cycles"][0]["attempt"]["message"],
        "```",
        "",
        "`<namespace>` and `<id>` replace the namespace name and the tracking ID in the file itself.",
        "The five texts are equal once the tracking ID, the event hub name and the timestamp are replaced.",
        "",
        "## Hypothesis", "",
        "`H_partition_limit`.",
        "",
        f"- Question: \"{quoted(expected_yaml, 'question')}\"",
        f"- `holds_when`: \"{quoted(expected_yaml, 'holds_when')}\"",
        "- Values read: in all five cycles 5 event hubs and 200 partitions before the attempt, a refusal that contains "
        f"\"{LIMIT_TEXT}\", and 5 and 200 after it.",
        f"- Outcome: `{data['hypotheses']['H_partition_limit']}`.",
        "",
        "## Run validity and evidence", "",
        "All five cycles are `complete`, and the outcome file is complete with no reason recorded.",
        "",
        "| Listing | Observed (UTC) | Event hubs | Partitions |",
        "|---|---|---|---|",
    ]
    for entry in data["part_boundaries"]:
        out.append(f"| `{entry['label']}` | {entry['observed_utc']} | {entry['event_hub_count']} | {entry['partition_count']} |")
    out += [
        "",
        "These listings show only the three Terraform event hubs before and after D03.",
        "So the D01 calls, D03 and the D01 limit check did not change each other's starting state.",
        "",
        "No pod, no Kafka client, no broker connection count and no ADR-012 count applies to this item.",
        "They are absent, not zero.",
        "The runner script judged the item and no verifier ran "
        "([ADR-019](../../docs/adr/ADR-019.md), \"For D01 and D03 only\").",
        "",
        f"The artifacts of [run {RUN_ID}]({artifacts}) and its job logs "
        f"([batch]({artifacts}/job/164552316826), [batch-stop]({artifacts}/job/164579890540)) are the evidence.",
        "The artifacts expire at 2027-04-01T12:32:54Z.",
        "At cleanup the batch job destroyed 41 resources and the stop job stopped the cluster.",
        "",
        "The private archive of the run reports `archive_complete` false.",
        "It has six gaps, all `monitoring_incomplete`, one for each D01 `action` Job, and none belongs to D03.",
        "All 21 D03 files are verified.",
        "This pack does not claim complete retained evidence for the run.",
        f"Hari decided that D03 may be published with these six gaps ([approval]({APPROVAL}), point 2).",
        "",
        "## Environment, versions and mutation acceptance", "",
        "The namespace was Premium with one processing unit, in `uksouth`, with public network access disabled.",
        f"The attempts used Azure CLI {data['versions']['azure_cli']} and Event Hubs management API version "
        f"{data['versions']['event_hubs_api_version']}.",
        "No node size and no client version applies, because no pod and no Kafka client took part in D03.",
        "",
        "The mutation runs measure the verifier.",
        "The verifier did not judge this item, so they do not cover this judge.",
        "",
        *mutation_text(mutation),
        "",
        f"Both runs' mutation inputs equalled those of `main` when this pack was made ([approval]({APPROVAL}), points 3 and 5).",
        "",
        *(["Hari also allowed a `fast` and a `full` run on two different commits for D01 and D03 "
           f"([approval]({APPROVAL}), point 3). The two runs above are on one commit.", ""]
          if mutation["fast"]["commit"] == mutation["full"]["commit"] else
          [f"The two runs are on different commits, which Hari allowed for D01 and D03 ([approval]({APPROVAL}), point 3).", ""]),
        "## Not tested", "",
        *[f"- {text}" for text in NOT_TESTED],
        "",
        "## Sources", "",
        "1. Microsoft, [`includes/event-hubs-tier-limits.md`](https://github.com/MicrosoftDocs/azure-docs/blob/"
        "47d6a8b23699a34e1099a55a192a0595100989f9/articles/event-hubs/includes/event-hubs-tier-limits.md), at "
        "`47d6a8b23699a34e1099a55a192a0595100989f9`, lines 29 and 31.",
        f"2. The expected outcome, [`{EXPECTED_PATH}`](../../{EXPECTED_PATH}), SHA-256 `{EXPECTED_SHA256}`.",
        "",
    ]
    return "\n".join(out)


# --- driver -------------------------------------------------------------------

def load_inputs(directory: pathlib.Path) -> dict:
    data = {name: check_input(name, read_file(directory, name), pin) for name, (_, pin) in INPUT_PINS.items()}
    batch, stop = data["batch.log"].decode(), data["stop.log"].decode()
    check_logs(batch, stop)
    expected = check_input(EXPECTED_PATH, git_show(RUN_HEAD, EXPECTED_PATH), EXPECTED_SHA256)
    return {"run": load_run(data[CANDIDATES_ZIP], data[PODS_ZIP], data[ARCHIVE_ZIP]),
            "batch": batch, "stop": stop, "expected": expected.decode()}


def checked(loaded: dict) -> None:
    check_validity(loaded["run"])
    check_listings(loaded["run"]["states"])
    check_outcome(loaded["run"])
    check_base(git_show(BASE, "README.md").decode())


def render(loaded: dict, mutation: dict) -> dict[str, str]:
    rendered = {
        RESULT_JSON: render_json(loaded["run"], mutation),
        RESULT_MD: render_report(loaded["run"], mutation, loaded["expected"]),
    }
    private = private_names(loaded["batch"])
    for text in [*rendered.values(), NEW_ROW]:
        check_identifiers(text, private)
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


# --- self-test ----------------------------------------------------------------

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


def accept_all(run: dict) -> None:
    for cycle in run["outcome"]["cycles"]:
        cycle["attempt"]["outcome"] = "accepted"
        run["states"][f"d03-r{cycle['cycle']}-after"].update(event_hub_count=6, partition_count=201)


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
    for name, old, new in (("capacity 2", r"capacity                                  = 1", "capacity = 2"),
                           ("public access", "public_network_access_enabled             = false",
                            "public_network_access_enabled = true"),
                           ("no destroy line", "Destroy complete! Resources: 41 destroyed.", "x")):
        need(old in log_lines(batch)[1612] or old in "\n".join(log_lines(batch)), "self-test", f"{name}: text not found")
        cases.expect(name, False, check_logs, "\n".join(log_lines(batch)).replace(old, new), stop)
    cases.expect("no aks_stopped", False, check_logs, batch, stop.replace("aks_stopped", "x"))
    cases.expect("expected.yaml changed", False, check_input, EXPECTED_PATH, loaded["expected"].encode() + b" ", EXPECTED_SHA256)

    # R2
    cases.expect("outcome byte changed", False, check_validity,
                 edited(run, lambda r: r.update(candidate_outcome=r["candidate_outcome"] + b" ")))
    for key, value in (("run_id", "probe-1-1"), ("source_commit", "f99bb8f1fbe351720942df7e3221b6f68dcecf18")):
        cases.expect(f"run file {key}", False, check_validity,
                     edited(run, lambda r, k=key, v=value: r["run_files"]["namespace-state-d03-r1-full.json"].update({k: v})))
    cases.expect("five gaps", False, check_validity, edited(run, lambda r: r["receipt"]["gaps"].pop()))
    cases.expect("seven gaps", False, check_validity,
                 edited(run, lambda r: r["receipt"]["gaps"].append(r["receipt"]["gaps"][0])))
    cases.expect("archive complete", False, check_validity, edited(run, lambda r: r["receipt"].update(archive_complete=True)))
    cases.expect("manifest byte changed", False, check_validity,
                 edited(run, lambda r: r.update(manifest_bytes=r["manifest_bytes"] + b" ")))
    for name, change in (("72 verified objects", lambda m: m["totals"].update(verified_objects=72)),
                         ("D03 file not verified", lambda m: next(
                             o for o in m["objects"] if o["source"]["name"] == "d03-outcome.json").update(state="gap"))):
        manifest = json.loads(run["manifest_bytes"])
        change(manifest)
        changed = json.dumps(manifest).encode()
        other = edited(run, lambda r: (r.update(manifest_bytes=changed), r["receipt"]["manifest"].update(sha256=sha256(changed))))
        cases.expect(name, False, check_validity, other, sha256(changed))

    # R3
    def assessed(change=lambda r: None):
        other = edited(run, change)
        return assess(other["outcome"], other["states"])

    undecided = (None, "undecided")
    cases.equal("this run", assessed(), ("confirmed", "holds"))
    cases.equal("all accepted", assessed(accept_all), ("contradicted", "contradicted"))
    cases.equal("not complete", assessed(lambda r: r["outcome"].update(complete=False)), undecided)
    cases.equal("four cycles", assessed(lambda r: r["outcome"]["cycles"].pop()), undecided)
    cases.equal("cycle 3 accepted", assessed(
        lambda r: (r["outcome"]["cycles"][2]["attempt"].update(outcome="accepted"),
                   r["states"]["d03-r3-after"].update(event_hub_count=6, partition_count=201))), undecided)
    cases.equal("other message", assessed(
        lambda r: r["outcome"]["cycles"][1]["attempt"].update(message="Quota exceeded.")), undecided)
    for total in (199, 201):
        cases.equal(f"full {total}", assessed(
            lambda r, t=total: r["states"]["d03-r4-full"].update(partition_count=t)), undecided)
    cases.equal("refused but 201 after", assessed(
        lambda r: r["states"]["d03-r4-after"].update(event_hub_count=6, partition_count=201)), undecided)

    # R4
    cases.expect("all listings", True, check_listings, run["states"])

    def swap(r):
        for hub in r["states"]["d03-r2-full"]["event_hubs"]:
            hub["partitions"] = {"d03-r2-a": 99, "d03-r2-b": 33}.get(hub["name"], hub["partitions"])

    cases.expect("fills 99 and 33", False, check_listings, edited(run, swap)["states"])

    # R5
    cases.expect("five accepted", False, check_outcome, edited(run, accept_all), reason="'contradicted'")

    # R6
    readme = git_show(BASE, "README.md").decode()
    cases.expect("no row", False, check_base, readme.replace(OLD_ROW + "\n", ""))
    cases.expect("two rows", False, check_base, readme.replace(OLD_ROW, OLD_ROW + "\n" + OLD_ROW))
    cases.expect("row byte changed", False, check_base, readme.replace(OLD_ROW, OLD_ROW.replace("partition quota", "partition Quota")))
    cases.expect("working old row", True, new_readme, readme)
    cases.expect("working new row", True, new_readme, readme.replace(OLD_ROW, NEW_ROW))
    cases.expect("working other row", False, new_readme, readme.replace(OLD_ROW, "| D03 | other |"))

    # R7
    private = private_names(batch)
    for name, value in (("namespace", private[0]), ("resource group", private[1]), ("address", "10.0.0.4"),
                        ("address before a full stop", "10.0.0.4."),
                        ("registry", "azurecr"), ("storage", "core.windows.net"),
                        ("guid", "01234567-89ab-cdef-0123-456789abcdef")):
        cases.expect(name, False, check_identifiers, f"text {value} text", private)

    # R8
    commit = "0" * 40
    good = {"measurement_complete": True, "break_passed": True, "incomplete_reasons": [], "suite": "full", "commit": commit}
    cases.expect("good summary", True, check_summary, good, "full", commit)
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
