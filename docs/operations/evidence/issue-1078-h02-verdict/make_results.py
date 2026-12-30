#!/usr/bin/env python3
"""Writes the H02 evidence pack and proposed verdict for scenario.yml run 52611712237.

Run it with `python3 -I`. The inputs are the run's archive, candidate and pods artifact ZIPs, the artifact ZIPs of the
two read runs (client lag and lag log), two job logs, and the summary ZIPs of the two C5 mutation runs, all
downloaded to one directory outside the repository (INPUT_FILES names the files).

  make_results.py --inputs DIR           check everything, write results/H02/2026-12-29.json and .md and the
                                         README.md H02 row
  make_results.py --inputs DIR --check   re-render, require byte equality with the committed results files and
                                         an equal README.md H02 row
  make_results.py --self-test            check the rule predicates at, below and above each boundary

The specification is the h02-verdict plan, revision 3 (items/1078/plan-h02-verdict.md at
e5ca50da1c0ff30775307ea0ca5afccb1b753b41), with the one text fix of its plan check. The H1 rule applied here was
changed after the run (issue 1078, decisions 8211890293, 8211916479 and 8212520470). The generator also applies the
rule as it stood before the run and requires that it gives no verdict. The comparison is
infra/scripts/phase/h02_lag_compare.py as the plan's base commit holds it. Typed values that --check does not guard
are listed in receipt.md. A failure prints `FAIL <check>: <reason>`, exits 1 and writes nothing. The generator reads
no network and holds no secret.
"""

import argparse
import copy
import hashlib
import importlib.util
import io
import json
import pathlib
import re
import statistics
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from datetime import datetime, timezone

sys.dont_write_bytecode = True

ROOT = pathlib.Path(__file__).resolve().parents[4]
REPO = "https://github.com/collaborationwithothers/eventhubs-kafka-dotnet"
ISSUE = f"{REPO}/issues/1078#issuecomment-"
RUN_NUM = 52611712237
RUN_URL = f"{REPO}/actions/runs/{RUN_NUM}"
RUN_ID = "h02-52611712237-1"
HEAD = "93b8c55b5cd6c112825aefeb7e91d738193b9215"
BASE = "19b886cdf2e0139c4c0b4cd25f94374d7cd7bbce"
DATE = "2026-12-29"
JSON_PATH = f"results/H02/{DATE}.json"
MD_PATH = f"results/H02/{DATE}.md"
EXPECTED_PATH = "scenarios/H02/expected.yaml"
SCENARIO_PATH = "scenarios/H02/scenario.yaml"
PROFILE_PATH = "scenarios/profiles/h02-consumer.yaml"
COMPARE_PATH = "infra/scripts/phase/h02_lag_compare.py"
EXPECTED_AT_RUN = "cc7bd591a1cfdf3e1af37d82a1458cb189bfe346109d87edf9c5324ba7c1b32a"
EXPECTED_NOW = "ed3ede0a9ba973b448888d1f5a973c154f829efa989f1d85d9fb48d342fe22c4"
SCENARIO_FILES = {
    SCENARIO_PATH: "4ee1831d96aaaf07cc1218e8979e5be8697da479625184e3293f36cc33f7d8e3",
    PROFILE_PATH: "bacb09c2cc5e248171a64329258dfebef90675d39532087ceceaa01a509287f6",
}
COMPARE_SHA = "480f99fd65d85179fb9bf531c60076dd0ac0f71c9c224962381b1dade2507bae"
CANDIDATE_SHA = "19480c282e2440fc44b10ea3b63cce1e075ffce7d40d57719f3e2bd1a870d859"
CLIENT_SHA = "4d85378152d53e40c9372bdb7727c402bdec08e00f24815f465047ef14d8fa8b"
LOG_SHA = "337ca1aa2a3c07a4bf1c6a6cee15ce881e531950c1b16362947b62242635b872"

# key: (file name, SHA-256, artifact ID or job ID)
INPUT_FILES = {
    "candidate": ("h02-C0-candidate-52611712237-1.zip",
                  "77a1e240ddd5c26017559f89b08605a5b49b3941fb7ee213d6d8137a22f88e85", 18191358130),
    "archive": ("h02-C0-archive-52611712237-1.zip",
                "ce62eb71118d01a39328fcd401c75c8b83838cdf0fb5534134378fb96dec46e4", 18190514462),
    "pods": ("h02-C0-pods-52611712237-1.zip",
             "6dfe3f44f599bd17d3918d5bdec10157a711b564fe977af5ae842eed603321a7", 18191955750),
    "client": ("h02-client-lag-h02-52611712237-1-52637709392-1.zip",
               "634c3fe4e44e89a18acfc04916866351aced437933fc4bf74fb672f17e8c7cf0", 18193444221),
    "log": ("h02-lag-log-h02-52611712237-1-52655490940-1.zip",
            "229faef2b6c2edb962c35ccc65cc0ab597a5455d4ae4fe8c7c120dd8fba054df", 18200804313),
    "fast": ("c5-summary-52617743327-1.zip",
             "a5871782ddec050149a1052843498fd0e2069f6ffde080dded8f2ded45e6a347", 18190105016),
    "fullsuite": ("c5-summary-52569151756-1.zip",
                  "b2c47ac4da8c89ab7825e7f8f5aa83ea0584f983b7f4771bf7e748e4fa66893b", 18177967735),
    "probe": ("probe-job.txt",
              "69fa10539643931c5b8d4f3dc02d6e7afb1ee17ae301f7d3ed8060d7ac730ce2", 162807773467),
    "full": ("full-C3-job.txt",
             "70d09b198da2a28fdce469127c01c3942be6471dd9117849d589753b932b273f", 162880172974),
}
JOB_KEYS = ("probe", "full")
ARTIFACT_RUNS = {"candidate": RUN_NUM, "archive": RUN_NUM, "pods": RUN_NUM, "client": 52637709392,
                 "log": 52655490940, "fast": 52617743327, "fullsuite": 52569151756}
ARTIFACT_EXPIRY = {"candidate": "2027-03-29", "archive": "2027-03-29", "pods": "2027-03-29", "client": "2027-03-29",
                   "log": "2027-03-30"}
JOBS = [{"job": "probe", "job_id": 162807773467, "started_at": "2026-12-29T21:21:51Z",
         "completed_at": "2026-12-29T23:11:26Z"},
        {"job": "full-C3", "job_id": 162880172974, "started_at": "2026-12-29T23:31:32Z",
         "completed_at": "2026-12-29T23:32:23Z"}]
ENV_STEP_ENDED = "2026-12-29T21:32:11Z"
# job log line numbers: the namespace resource, capacity, region, SKU, log format and destroy
ENV_LINES = (1617, 1620, 1629, 1635)
FORMAT_LINE = 1241
DESTROY_LINE = (5255, "Destroy complete! Resources: 40 destroyed.")
AKS_LINE = (389, "aks_stopped")
MANIFEST_SHA = "ac99d8f88ccd1a7db50d048ed645c49ada33f9f4f23b8a9bcee4a60086736157"
OBJECTS = 216
LOG_ROWS = 624
TABLE = "AzureDiagnostics"
DEFAULT_TABLE = "AZMSApplicationMetricLogs"
REPEATS = [1, 2, 3, 4, 5]
STOPPED_REPEATS = [1, 2, 3, 4]
PARTITIONS = ("0", "16")
ROLES = ("subject", "witness")
MIN_LATE_REPEATS = 3
MINIMUMS = {"compared": 10, "narrow": 6, "while_growing": 2}
STEADY_MINIMUM = 4
# key: (input, run, commit, suite)
MUTATION = {
    "run_verifier": ("fast", 52617743327, "9e5385d5351d2aa83394f6385e135918e1e386ca", "fast"),
    "full_suite": ("fullsuite", 52569151756, "6d79aa6ab4f5f866a8b6cc3d7a475ea64f9b226a", "full"),
}
NUMERATOR, DENOMINATOR = 13972, 17471
PROVE_URL = f"{REPO}/issues/1066#issuecomment-8200286616"
C09_APPROVAL_URL = f"{REPO}/issues/1066#issuecomment-8200464767"
COMMITS_DECISION_URL = ISSUE + "8212520470"
ADR019_URL = ISSUE + "8192011994"
DECISIONS = [ISSUE + "8211890293", ISSUE + "8211916479", ISSUE + "8212520470"]
REHEARSAL = {"run_id": 52582678933, "commit": HEAD, "ended_at": "2026-12-29T18:27:28Z"}
NODE_SIZE = "Standard_D4ds_v5"
ENVIRONMENT = {"namespace_sku": "Premium", "processing_units": 1, "region": "uksouth", "node_size": NODE_SIZE,
               "node_size_source": "inferred from infra/cluster/aks.tf at the run head; not captured by the run"}
RUN = {"workflow_run_id": RUN_NUM, "attempt": 1, "event": "workflow_dispatch", "ref": "main", "head_sha": HEAD,
       "created_at": "2026-12-29T20:54:13Z", "conclusion": "success", "run_id": RUN_ID}
RULE = "scenarios/H02/expected.yaml verdict.confirmed_when: H1 and H2 each hold."
H1 = "H1_lag_agrees_while_the_group_runs"
H2 = "H2_log_follows_a_stopped_group"
NOT_TESTED = [
    "A group that stops with a backlog.",
    "A stopped group with no other group on the partition.",
    "A group that crashes.",
    "A paused partition.",
    "Consumers that read uncommitted messages.",
    "AMQP consumers.",
    "Another Event Hubs tier.",
    "More than two partitions.",
]
# Plan table T1: repeat -> (compared, at_event_time, within_minute, disagrees, narrow, while_growing, not_compared,
# caught-up count values with their number of rows)
T1 = {
    1: (7, 0, 7, 0, 7, 0, {"no_bracket": 1}, {"0": 4, "6": 1, "9": 1}),
    2: (21, 1, 20, 0, 15, 6, {}, {"0": 5}),
    3: (20, 3, 17, 0, 14, 6, {"offset_unknown": 1, "no_bracket": 2}, {"0": 3, "3": 1, "6": 1}),
    4: (20, 2, 18, 0, 14, 6, {}, {"0": 5, "10": 1}),
    5: (20, 3, 17, 0, 14, 6, {"offset_unknown": 1, "no_bracket": 1}, {"0": 4, "3": 1, "5": 1}),
}
# Plan table T2: repeat -> ((steady, equal, moving, not_compared) of partition 0, then of partition 16)
T2 = {
    1: ((35, 35, 20, 26), (32, 32, 22, 27)),
    2: ((26, 26, 15, 25), (24, 24, 16, 26)),
    3: ((18, 18, 10, 22), (16, 16, 11, 23)),
    4: ((9, 9, 5, 21), (8, 8, 5, 22)),
    5: ((0, 0, 0, 19), (0, 0, 0, 19)),
}
# Plan table T3: repeat -> (first client report, first log row of the group, last client report, first row after the
# stop, last row, highest lag of partition 0, of partition 16). Times are of 2026-12-29 UTC.
T3 = {
    1: ("21:34:57", "21:43:32", "21:49:42", "21:50:32", "23:10:32", 80, 95),
    2: ("21:50:26", "21:52:32", "22:04:57", "22:05:32", "23:10:32", 81, 93),
    3: ("22:05:53", "22:07:32", "22:20:24", "22:21:32", "23:10:32", 81, 93),
    4: ("22:21:24", "22:23:32", "22:36:10", "22:36:32", "23:10:32", 81, 93),
    5: ("22:36:51", "22:38:31", "22:51:36", "22:52:32", "23:10:32", 81, 93),
}
# Plan section 1.3: range widths (min, median, max) and the rows outside the range at the event time.
WIDTHS = {"at_event_time_range": (1, 3.5, 19), "minute_earlier_range": (14, 17, 62)}
ABOVE_BELOW = (54, 25)
OUTSIDE_BY = (1, 22)
BEGINS_AFTER = [2, 3, 4, 5]
MOVING_ROWS = 104
CAUGHT_UP_ROWS = 28
REPEAT5_ROWS_AFTER_STOP = 38
FIRST_ROW_AFTER_SECONDS = 681

README_BASE_LINE = ("| H02 | Consumer lag measurements | Unpublished. | - | "
                    "[Inventory](docs/blueprint.md#frozen-inventory) |")
README_NEW_LINE = (
    "| H02 | Consumer lag measurements | In one run of five repeats, none of 88 compared rows of Azure's lag log "
    "contradicted the client's `consumer_lag`. For 79 of them that holds only for a range that starts a minute before "
    "the row's event time; those ranges were 14 to 62 messages wide, and the highest client lag was 80 to 95. After a "
    "group had caught up and stopped, its client reported nothing. The log still reported it while later groups used "
    "the same partitions: all 168 rows with a known, steady end offset showed exactly one less than the client's "
    "definition of lag gives, as Microsoft's definition implies. The rule for the first part was changed after the "
    "data were seen: the log had no rows for the first 8 min 35 s of repeat 1, and under the rule approved before the "
    "run there was no verdict. The rows come from the older `AzureDiagnostics` format; "
    "`AZMSApplicationMetricLogs` names neither partition nor group. Not tested: a group that stops with a backlog or "
    "crashes. Load on two partitions; synthetic workload. | confirmed | [Report](results/H02/2026-12-29.md) |")
TITLE = ("# H02: no logged lag value contradicted the client's `consumer_lag`, but 79 of 88 compared rows fit only a "
         "range that starts a minute earlier; for a stopped group the client reported nothing, and once new messages "
         "had arrived the log showed exactly one less than the client's definition gives in every row that could be "
         "judged")
OPENING = ("In run 52611712237 on Event Hubs Premium, none of 88 compared rows of Azure's consumer lag log "
           "contradicted the client's `consumer_lag` while the consumers fell behind and caught up, and after the "
           "groups of repeats 1 to 4 had stopped and new messages had arrived, the log showed exactly one less than "
           "the client's definition gives in all 168 rows that could be judged, which is what Microsoft's definition "
           "implies, so the proposed verdict is `confirmed`. The first part is weaker than the second: 79 of the 88 "
           "rows fit only a range that starts a minute before the row's event time, and such a range is 14 to 62 "
           "messages wide. The rule for the first part was changed after the data were seen, because the log had no "
           "rows for the first 8 min 35 s of repeat 1; under the rule approved before the run there was no verdict.")
END_OFFSET_SENTENCE = ("The last sequence number is one less than the end offset (inference: neither Microsoft's page "
                       "nor the librdkafka sources say it; the 168 steady rows fit it).")


class Fail(Exception):
    pass


def expect(cond, name, why):
    if not cond:
        raise Fail(f"FAIL {name}: {why}")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------------------------------------------
# Times and numbers
# ---------------------------------------------------------------------------------------------------------------

TICKS = 10_000_000


def utc(epoch):
    return datetime.fromtimestamp(epoch, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def epoch_of(text):
    return int(datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp())


def on_day(clock):
    return f"{DATE}T{clock}Z"


def clock(text):
    return text[11:19]


def gap_seconds(report_epoch, row_ticks):
    """The difference of the two whole-second times."""
    return row_ticks // TICKS - report_epoch


def minutes(seconds):
    return f"{seconds // 60} min {seconds % 60} s"


def median(values):
    value = statistics.median(values)
    return int(value) if value == int(value) else value


# ---------------------------------------------------------------------------------------------------------------
# Inputs (R2)
# ---------------------------------------------------------------------------------------------------------------

def read_pinned(directory, name, pin):
    path = pathlib.Path(directory) / name
    expect(path.is_file(), "R2", f"missing input {name}")
    data = path.read_bytes()
    expect(sha256(data) == pin, "R2", f"{name} hash {sha256(data)} differs from its pin")
    return data


def zip_files(data):
    z = zipfile.ZipFile(io.BytesIO(data))
    return {n: z.read(n) for n in z.namelist() if not n.endswith("/")}


def git_show(commit, path):
    return subprocess.run(["git", "show", f"{commit}:{path}"], cwd=ROOT, capture_output=True, check=True).stdout


def log_lines(data):
    return re.sub(r"\x1b\[[0-9;]*m", "", data.decode("utf-8")).split("\n")


def check_job_logs(probe, full):
    def at(lines, number):
        return lines[number - 1].rstrip() if number <= len(lines) else ""

    head, capacity, region, sku = ENV_LINES
    expect("module.eventhubs.azurerm_eventhub_namespace.this[0" in at(probe, head) and "will be created" in at(probe, head),
           "R2", f"probe line {head}")
    expect(re.search(r"capacity\s+= 1$", at(probe, capacity)), "R2", f"probe line {capacity} capacity")
    expect(re.search(r'location\s+= "uksouth"$', at(probe, region)), "R2", f"probe line {region} region")
    expect(re.search(r'sku\s+= "Premium"$', at(probe, sku)), "R2", f"probe line {sku} sku")
    expect(re.search(r'log_analytics_destination_type\s+= "AzureDiagnostics"$', at(probe, FORMAT_LINE)), "R2",
           f"probe line {FORMAT_LINE} log format")
    number, token = DESTROY_LINE
    expect(token in at(probe, number), "R2", f"probe line {number} destroy")
    number, token = AKS_LINE
    expect(token in at(full, number), "R2", f"full-C3 line {number} {token}")


def script_module(source, name):
    module = type(sys)(name)
    exec(compile(source.decode("utf-8"), name, "exec"), module.__dict__)
    return module


def archive_tools():
    """archive.py and archive_pack.py with the script they load, as the run head holds them."""
    packed = subprocess.run(["git", "archive", HEAD, "infra/scripts"], cwd=ROOT, capture_output=True, check=True).stdout
    with tempfile.TemporaryDirectory() as d:
        tarfile.open(fileobj=io.BytesIO(packed)).extractall(d, filter="data")
        tools = []
        for name in ("archive", "archive_pack"):
            spec = importlib.util.spec_from_file_location(f"h02_{name}", pathlib.Path(d) / f"infra/scripts/phase/{name}.py")
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            tools.append(module)
    return tools


def expected_context(candidate, pods):
    """The run context of the phase, not taken from the archive.

    The image references come from the candidate and the member pods. The other values are typed here.
    """
    images = {re.sub(r"^.*?://", "", p["image_id"]) for (_, role), p in pods.items() if role in ROLES}
    expect(len(images) == 1, "R3", f"members ran {len(images)} images")
    enrichment = images.pop()
    registry = enrichment.split("/")[0]
    digests = candidate["image_digests"]
    return {"github_run_id": str(RUN_NUM), "github_run_attempt": 1, "run_id": RUN_ID, "phase": "C0",
            "source_commit": HEAD, "scenario_id": "H02", "configuration_id": "C0", "run_kind": "scientific",
            "purpose": "scientific", "scientific_admissible": True,
            "images": {"enrichment": enrichment, "probe": None,
                       "loadgen": f"{registry}/parchwell/loadgen@{digests['loadgen']}",
                       "verifier": f"{registry}/parchwell/verifier@{digests['verifier']}"}}


def verify_archive(tools, context, manifest, receipt):
    """archive_pack.verify_pack over the phase's controls (docs/operations/archive-smoke.md).

    The completion marker is in private storage. It is rebuilt here from the fields that publish_controls writes,
    and verify_controls accepts it only when its length and SHA-256 equal the ones that the receipt records.
    """
    archive, pack = tools
    record = json.loads(receipt)
    marker = archive._common.encoded({"schema_version": 1, "kind": "run_evidence_archive_completion",
                                      "identity": record["identity"], "manifest": record["manifest"],
                                      "totals": json.loads(manifest)["totals"], "archive_complete": True})
    triple = {"identity": record["identity"], "manifest": manifest, "marker": marker, "receipt": receipt}
    return pack.verify_pack([context], [triple], archive.verify_controls)["complete"]


def pods_view(files):
    """(repeat, job) -> the pod facts of each consumer, load and verify Job folder of the pods artifact."""
    out = {}
    for name in sorted(files):
        m = re.fullmatch(r"([^/]+-r(\d)-(consumer-subject|consumer-witness|loadgen|verify))/pods\.json", name)
        if not m:
            continue
        folder, job = m.group(1), m.group(3).replace("consumer-", "")
        pods = json.loads(files[name])["items"]
        expect(len(pods) == 1, "R3", f"{folder} holds {len(pods)} pods")
        status = pods[0]["status"]
        expect(len(status["containerStatuses"]) == 1, "R3", f"{folder} container count")
        ended = status["containerStatuses"][0]["state"].get("terminated") or {}
        logs = [n for n in files if n.startswith(folder + "/") and n.endswith(".log")]
        expect(logs, "R3", f"{folder} has no log")
        out[int(m.group(2)), job] = {
            "node": pods[0]["spec"].get("nodeName"), "phase": status["phase"], "reason": ended.get("reason"),
            "exit_code": ended.get("exitCode"), "restarts": status["containerStatuses"][0]["restartCount"],
            "pod_json": name, "logs": logs, "image_id": status["containerStatuses"][0]["imageID"]}
    return out


def input_maps_equal():
    sys.path.insert(0, str(ROOT / "tests/Parchwell.Verifier.Tests/Mutation"))
    try:
        import c5_runtime
        commits = [m[2] for m in MUTATION.values()] + [HEAD, BASE]
        maps = [c5_runtime.input_maps(commit) for commit in commits]
    finally:
        sys.path.pop(0)
    return all(value == maps[0] for value in maps)


def load_bundle(directory):
    raw = {key: read_pinned(directory, name, pin) for key, (name, pin, _) in INPUT_FILES.items()}
    scenario = {path: git_show(HEAD, path) for path in SCENARIO_FILES}
    for path, pin in SCENARIO_FILES.items():
        expect(sha256(scenario[path]) == pin, "R2", f"{path} at the run head")
    old_expected = git_show(BASE, EXPECTED_PATH)
    expect(sha256(old_expected) == EXPECTED_AT_RUN, "R2", f"{EXPECTED_PATH} at the base commit")
    new_expected = (ROOT / EXPECTED_PATH).read_bytes()
    expect(sha256(new_expected) == EXPECTED_NOW, "R2", f"{EXPECTED_PATH} after the change")

    check_job_logs(log_lines(raw["probe"]), log_lines(raw["full"]))
    candidate_bytes = zip_files(raw["candidate"])["candidate.json"]
    archive = zip_files(raw["archive"])
    client_files, log_files = zip_files(raw["client"]), zip_files(raw["log"])
    client_bytes, log_bytes = client_files["h02-client-lag-rows.json"], log_files["h02-lag-log-rows.json"]
    for name, data, pin in (("candidate.json", candidate_bytes, CANDIDATE_SHA),
                            ("h02-client-lag-rows.json", client_bytes, CLIENT_SHA),
                            ("h02-lag-log-rows.json", log_bytes, LOG_SHA)):
        expect(sha256(data) == pin, "R2", f"{name} hash")

    compare = script_module(git_show(BASE, COMPARE_PATH), "h02_lag_compare_at_base")
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        for name, data in (("candidate", candidate_bytes), ("client", client_bytes), ("log", log_bytes)):
            (d / name).write_bytes(data)
        compare.run(d / "candidate", d / "client", d / "log", d / "out")
        compare_bytes = (d / "out").read_bytes()

    manifest = json.loads(archive["archive-manifest.json"])
    candidate = json.loads(candidate_bytes)
    pods = pods_view(zip_files(raw["pods"]))
    receipt = json.loads(archive["archive-receipt.json"])
    return {
        "candidate": candidate,
        "client": json.loads(client_bytes),
        "log": json.loads(log_bytes),
        "comparison": json.loads(compare_bytes),
        "comparison_sha256": sha256(compare_bytes),
        "compare": compare,
        "pods": pods,
        "archive": {"complete": manifest["archive_complete"], "gaps": manifest["gaps"],
                    "objects": len(manifest["objects"]),
                    "manifest_sha256": sha256(archive["archive-manifest.json"]),
                    "receipt_manifest_sha256": receipt["manifest"]["sha256"],
                    "controls_complete": verify_archive(
                        archive_tools(), expected_context(candidate, pods),
                        archive["archive-manifest.json"], archive["archive-receipt.json"])},
        "client_receipt": json.loads(client_files["extract-receipt.json"]),
        "log_receipt": json.loads(log_files["read-receipt.json"]),
        "mutation": {name: json.loads(zip_files(raw[key])["summary.json"]) for name, (key, *_) in MUTATION.items()},
        "inputs_equal": input_maps_equal(),
        "expected": new_expected.decode("utf-8"),
        "expected_at_run": old_expected.decode("utf-8"),
    }


# ---------------------------------------------------------------------------------------------------------------
# Validity (R3)
# ---------------------------------------------------------------------------------------------------------------

def validate(b):
    c = b["candidate"]
    header = {"status": "complete_valid", "gate": None, "reasons": [], "synthetic": True, "scenario_id": "H02",
              "configuration_id": "C0", "run_id": RUN_ID, "source_commit": HEAD}
    for key, value in header.items():
        expect(c[key] == value, "R3", f"candidate {key} is {c[key]!r}")
    expect([r["repeat"] for r in c["repeats"]] == REPEATS, "R3", "repeats are not 1 to 5")
    for r in c["repeats"]:
        n = r["repeat"]
        where = f"repeat {n}"
        expect(r["status"] == "complete_valid" and r["reasons"] == [], "R3", f"{where} is not complete_valid")
        consumer = r["consumer"]
        expect(consumer["status"] == "complete_valid" and consumer["reasons"] == [], "R3",
               f"{where} consumer is not complete_valid")
        counts = r["counts"]
        expect(counts == {"ok": 300, "loss": 0, "phantom": 0, "reported_failure": 0, "duplicate": 0, "reorder": 0},
               "R3", f"{where} counts {counts}")
        done = consumer["counts"]
        expect(done == {"processed_once": 300, "processed_again": 0, "processed_again_extra_rows": 0,
                        "committed_never_processed": 0}, "R3", f"{where} consumer counts {done}")
        broker = r["broker_count"]
        expect((broker["maximum"], broker["first_post_drain"], broker["lower_bound"]) == (2, 2, True), "R3",
               f"{where} broker count")
        offsets = {e["partition"]: e["offset"] for e in consumer["offset_read"]["offsets"] if e["offset"] >= 0}
        expect(offsets == {0: 140 * n, 16: 160 * n}, "R3", f"{where} committed offsets {offsets}")
    for repeat in REPEATS:
        for job in ROLES + ("loadgen", "verify"):
            where = f"repeat {repeat} {job}"
            pod = b["pods"].get((repeat, job))
            expect(pod is not None, "R3", f"{where} pod is missing")
            got = (pod["phase"], pod["reason"], pod["exit_code"], pod["restarts"])
            expect(got == ("Succeeded", "Completed", 0, 0), "R3", f"{where} pod ended {got}")
    archive = b["archive"]
    expect(archive["complete"] is True and archive["gaps"] == [], "R3", "archive is not complete")
    expect(archive["manifest_sha256"] == MANIFEST_SHA, "R3", "archive manifest hash")
    expect(archive["receipt_manifest_sha256"] == MANIFEST_SHA, "R3", "archive receipt manifest hash")
    expect(archive["objects"] == OBJECTS, "R3", f"archive object count {archive['objects']}")
    expect(archive["controls_complete"] is True, "R3", "archive completion controls do not verify")
    client = b["client_receipt"]
    want = {"source_commit": BASE, "source_run_id": RUN_ID, "github_run_id": str(ARTIFACT_RUNS["client"])}
    for key, value in want.items():
        expect(client[key] == value, "R3", f"client lag receipt {key}")
    expect(client["manifest"] == {"artifact_id": INPUT_FILES["archive"][2], "sha256": INPUT_FILES["archive"][1]},
           "R3", "client lag receipt manifest")
    expect(b["client"]["missing_members"] == [], "R3", "client lag missing members")
    log = b["log_receipt"]
    want = {"source_commit": BASE, "source_run_id": RUN_ID, "github_run_id": str(ARTIFACT_RUNS["log"]),
            "table": TABLE, "rows": LOG_ROWS, "repeated_rows": 0}
    for key, value in want.items():
        expect(log[key] == value, "R3", f"lag log receipt {key} is {log[key]!r}")
    expect(len(b["log"]["rows"]) == LOG_ROWS, "R3", "lag log row count")
    for name, (_, run, commit, suite) in MUTATION.items():
        s = b["mutation"][name]
        want = {"run_id": str(run), "commit": commit, "suite": suite, "measurement_complete": True,
                "break_passed": True, "incomplete_reasons": [], "numerator": NUMERATOR, "denominator": DENOMINATOR}
        for key, value in want.items():
            expect(s[key] == value, "R3", f"{name} {key} is {s[key]!r}")
    expect(b["mutation"]["run_verifier"]["status_counts"] == b["mutation"]["full_suite"]["status_counts"], "R3",
           "mutation status counts differ")
    expect(b["inputs_equal"] is True, "R3", "mutation input_maps differ")


# ---------------------------------------------------------------------------------------------------------------
# Facts read from the comparison
# ---------------------------------------------------------------------------------------------------------------

def build_facts(b):
    compare, comparison = b["compare"], b["comparison"]
    client_reports = {}
    for member in b["client"]["members"]:
        client_reports.setdefault(member["repeat"], []).append(member["reports"])
    row_ticks = [compare.event_ticks(row["event_timestamp"]) for row in b["log"]["rows"]]
    facts = {"first_row_ticks": min(row_ticks), "comparison_sha256": b["comparison_sha256"], "repeats": []}
    widths = {name: [] for name in WIDTHS}
    above = below = 0
    outside = []
    caught = caught_fit = moving = moving_in_range = 0
    repeat5_after = []
    for item in comparison["repeats"]:
        repeat, live = item["repeat"], item["live"]
        for row in live["rows"]:
            if row["class"] == "not_compared":
                continue
            low_now, high_now, low_early = row["reports"]
            now = compare._range(low_now["ls_offset"], high_now["ls_offset"], low_now["committed_offset"],
                                 high_now["committed_offset"], 1)
            early = compare._range(low_early["ls_offset"], high_now["ls_offset"], low_early["committed_offset"],
                                   high_now["committed_offset"], 1)
            count = row["count_d"]
            if row["class"] == "caught_up":
                caught += 1
                caught_fit += early[0] <= count <= early[1]
                continue
            widths["at_event_time_range"].append(now[1] - now[0])
            widths["minute_earlier_range"].append(early[1] - early[0])
            if row["class"] == "within_minute":
                above += count > now[1]
                below += count < now[0]
                outside.append(count - now[1] if count > now[1] else now[0] - count)
        stopped = {}
        for partition in PARTITIONS:
            block = item["stopped"][partition]
            stopped[partition] = {
                **{key: block[key] for key in ("steady", "equal", "different", "moving", "moving_in_range",
                                               "difference_counts")},
                "not_compared": sum(block["not_compared"].values())}
            moving += block["moving"]
            moving_in_range += block["moving_in_range"]
            if repeat == 5:
                repeat5_after += [row["count_d"] for row in block["rows"]]
        reports = client_reports[repeat]
        highest = {partition: max(entry["consumer_lag"] for member in reports for report in member
                                  for entry in report["partitions"] if str(entry["partition"]) == partition)
                   for partition in PARTITIONS}
        group_ticks = [compare.event_ticks(row["event_timestamp"]) for row in b["log"]["rows"]
                       if row["consumer_group"] == f"{RUN_ID}-c0-r{repeat}-consumers"]
        after = [item["first_row_after_stop"], item["last_row_after_stop"]]
        first_after, last_after = [None if t is None else utc(compare.event_ticks(t) // TICKS) for t in after]
        facts["repeats"].append({
            "repeat": repeat, "counted": item["counted"],
            **{key: live[key] for key in ("compared", "at_event_time", "within_minute", "disagrees", "narrow",
                                          "while_growing", "not_compared")},
            "caught_up_counts": live["caught_up_counts"], "stopped": stopped,
            "rows_after_stop": item["first_row_after_stop"] is not None,
            "first_report_ticks": min(member[0]["time"] for member in reports if member) * TICKS,
            "first_group_row_ticks": min(group_ticks),
            "last_report": utc(item["last_client_report_time"]),
            "first_after": first_after, "last_after": last_after, "highest_lag": highest})
    facts["widths"] = {name: (min(v), median(v), max(v)) for name, v in widths.items()}
    facts["above_below"] = (above, below)
    facts["outside_by"] = (min(outside), max(outside))
    facts["caught_up"] = (caught, caught_fit)
    facts["moving"] = (moving, moving_in_range)
    facts["repeat5_after"] = (len(repeat5_after), sum(1 for count in repeat5_after if count == 0))
    return facts


# ---------------------------------------------------------------------------------------------------------------
# Hypotheses and verdict (R4, R5)
# ---------------------------------------------------------------------------------------------------------------

def counted(facts):
    return [r for r in facts["repeats"] if r["counted"]]


def begins_after(facts):
    """The repeats whose earliest client report is later than the earliest log row. Equal times are not later."""
    return [r["repeat"] for r in facts["repeats"] if r["first_report_ticks"] > facts["first_row_ticks"]]


def meets_minimums(repeat):
    return all(repeat[key] >= value for key, value in MINIMUMS.items())


def h1(facts, every_repeat=False):
    """The changed rule, or with every_repeat the rule as it stood before the run."""
    repeats = counted(facts)
    if len(repeats) < 5:
        return "inconclusive"
    if all(r["disagrees"] >= 1 for r in repeats):
        return "contradicted"
    late = begins_after(facts)
    judged = repeats if every_repeat else [r for r in repeats if r["repeat"] in late]
    if (all(r["disagrees"] == 0 for r in repeats) and (every_repeat or len(judged) >= MIN_LATE_REPEATS)
            and all(meets_minimums(r) for r in judged)):
        return "holds"
    return "inconclusive"


def h2(facts):
    if len(counted(facts)) < 5:
        return "inconclusive"
    groups = [r for r in facts["repeats"] if r["repeat"] in STOPPED_REPEATS]
    if all(r["stopped"][p]["steady"] >= STEADY_MINIMUM and r["stopped"][p]["different"] == 0
           for r in groups for p in PARTITIONS):
        return "holds"
    if all(any(r["stopped"][p]["different"] >= 1 for p in PARTITIONS) or not r["rows_after_stop"] for r in groups):
        return "contradicted"
    return "inconclusive"


def verdict(first, second, counted_repeats):
    if first == "holds" and second == "holds":
        return "confirmed"
    if counted_repeats == 5 and "contradicted" in (first, second):
        return "contradicted"
    return None


def old_rule(facts):
    """R6: under the rule approved before the run there is no verdict."""
    first, second = h1(facts, every_repeat=True), h2(facts)
    result = verdict(first, second, len(counted(facts)))
    expect(first == "inconclusive" and result is None, "R6", f"the rule before the run gives H1 {first}, {result}")
    return {"H1": first, "H2": second, "verdict": result}


# ---------------------------------------------------------------------------------------------------------------
# Outcome (R7)
# ---------------------------------------------------------------------------------------------------------------

def check_outcome(facts):
    for r in facts["repeats"]:
        n = r["repeat"]
        where = f"repeat {n}"
        got = tuple(r[key] for key in ("compared", "at_event_time", "within_minute", "disagrees", "narrow",
                                       "while_growing", "not_compared", "caught_up_counts"))
        expect(got == T1[n], "R7", f"{where} differs from table T1: {got}")
        got = tuple((s["steady"], s["equal"], s["moving"], s["not_compared"]) for s in
                    (r["stopped"][p] for p in PARTITIONS))
        expect(got == T2[n], "R7", f"{where} differs from table T2: {got}")
        for p in PARTITIONS:
            s = r["stopped"][p]
            expect(s["different"] == 0, "R7", f"{where} partition {p} different {s['different']}")
            differences = {"1": s["steady"]} if s["steady"] else {}
            expect(s["difference_counts"] == differences, "R7", f"{where} partition {p} difference counts")
        got = (clock(utc(r["first_report_ticks"] // TICKS)), clock(utc(r["first_group_row_ticks"] // TICKS)),
               clock(r["last_report"]), clock(r["first_after"]), clock(r["last_after"]),
               r["highest_lag"]["0"], r["highest_lag"]["16"])
        expect(got == T3[n], "R7", f"{where} differs from table T3: {got}")
    for name, want in WIDTHS.items():
        expect(facts["widths"][name] == want, "R7", f"{name} is {facts['widths'][name]}")
    for name, want in (("above_below", ABOVE_BELOW), ("outside_by", OUTSIDE_BY),
                       ("caught_up", (CAUGHT_UP_ROWS, CAUGHT_UP_ROWS)), ("moving", (MOVING_ROWS, MOVING_ROWS)),
                       ("repeat5_after", (REPEAT5_ROWS_AFTER_STOP, REPEAT5_ROWS_AFTER_STOP))):
        expect(facts[name] == want, "R7", f"{name} is {facts[name]}")
    expect(begins_after(facts) == BEGINS_AFTER, "R7", f"repeats that begin after the first row {begins_after(facts)}")
    seconds = facts["first_row_ticks"] // TICKS - epoch_of(ENV_STEP_ENDED)
    expect(seconds == FIRST_ROW_AFTER_SECONDS, "R7", f"first log row after {seconds} s")
    expect(facts["comparison_sha256"] == COMPARE_SHA, "R7", "the comparison output differs from section 1.3")
    out = {H1: h1(facts), H2: h2(facts)}
    result = verdict(out[H1], out[H2], len(counted(facts)))
    expect(result == "confirmed", "R7", f"verdict is {result}: {out}")
    return {"hypotheses": out, "verdict": result, "old_rule": old_rule(facts)}


# ---------------------------------------------------------------------------------------------------------------
# README (R8)
# ---------------------------------------------------------------------------------------------------------------

def readme_line(text):
    lines = [line for line in text.split("\n") if line.startswith("| H02 |")]
    expect(len(lines) == 1, "R8", f"{len(lines)} README lines start with '| H02 |'")
    return lines[0]


def check_readme(base_text, working_text, new_row):
    base = readme_line(base_text)
    expect(base == README_BASE_LINE, "R8", "the H02 row at the base commit differs")
    current = readme_line(working_text)
    expect(current in (base, new_row), "R8", "the working H02 row is neither the base row nor the new row")
    return current


# ---------------------------------------------------------------------------------------------------------------
# Scenario file text
# ---------------------------------------------------------------------------------------------------------------

def folded(text, block, key):
    """The text of `key` under the hypothesis `block` of an expected.yaml, with its folded lines joined."""
    lines = text.split("\n")
    start = lines.index(f"    {block}:")
    for i in range(start + 1, len(lines)):
        if lines[i].startswith("    ") and not lines[i].startswith("     "):
            break
        if lines[i] == f"      {key}: >-":
            out = []
            for line in lines[i + 1:]:
                if not line.startswith("        "):
                    break
                out.append(line.strip())
            return " ".join(out)
        if lines[i].startswith(f"      {key}: "):
            return lines[i].split(": ", 1)[1]
    raise Fail(f"FAIL render: {block}.{key} not found in {EXPECTED_PATH}")


# ---------------------------------------------------------------------------------------------------------------
# Evidence pack JSON
# ---------------------------------------------------------------------------------------------------------------

def t1_entry(r):
    return {"repeat": r["repeat"], **{key: r[key] for key in (
        "compared", "at_event_time", "within_minute", "disagrees", "narrow", "while_growing", "not_compared",
        "caught_up_counts")}}


def log_start(facts):
    out = []
    for r in facts["repeats"]:
        report = r["first_report_ticks"] // TICKS
        out.append({"repeat": r["repeat"], "first_client_report": utc(report),
                    "first_log_row_of_its_group": utc(r["first_group_row_ticks"] // TICKS),
                    "gap_seconds": gap_seconds(report, r["first_group_row_ticks"]),
                    "begins_after_the_first_log_row": r["repeat"] in begins_after(facts)})
    return out


def members_of(b, repeat):
    out = {}
    for role in ROLES:
        pod = b["pods"][repeat, role]
        out[role] = {"pod_json": pod["pod_json"], "logs": pod["logs"], "phase": pod["phase"],
                     "reason": pod["reason"], "exit_code": pod["exit_code"], "restart_count": pod["restarts"]}
    return out


def input_entries(b):
    out = []
    for key, (name, pin, number) in INPUT_FILES.items():
        if key in JOB_KEYS:
            source = f"{RUN_URL}/job/{number}"
        else:
            source = f"{REPO}/actions/runs/{ARTIFACT_RUNS[key]}/artifacts/{number}"
        out.append({"name": name, "source": source, "sha256": pin})
    for name, commit, pin in ((SCENARIO_PATH, HEAD, SCENARIO_FILES[SCENARIO_PATH]),
                              (PROFILE_PATH, HEAD, SCENARIO_FILES[PROFILE_PATH]),
                              (EXPECTED_PATH, BASE, EXPECTED_AT_RUN),
                              (COMPARE_PATH, BASE, sha256(git_show(BASE, COMPARE_PATH)))):
        out.append({"name": name, "source": f"{REPO}/blob/{commit}/{name}", "sha256": pin})
    return out


def publication(b, facts, out):
    c = b["candidate"]
    stopped = [{"group_of_repeat": r["repeat"], "partition": int(p), **r["stopped"][p]}
               for r in facts["repeats"] for p in PARTITIONS]
    totals = {key: sum(r[key] for r in facts["repeats"]) for key in (
        "compared", "at_event_time", "within_minute", "disagrees", "narrow", "while_growing")}
    by_repeat = {r["repeat"]: r for r in c["repeats"]}
    return {
        "item": "H02",
        "workload": "synthetic",
        "run": RUN,
        "expected_outcome": {
            "path": EXPECTED_PATH, "sha256": EXPECTED_NOW, "sha256_at_the_run": EXPECTED_AT_RUN},
        "scenario_definition": {"path": SCENARIO_PATH, "sha256": SCENARIO_FILES[SCENARIO_PATH]},
        "profile": {"path": PROFILE_PATH, "sha256": SCENARIO_FILES[PROFILE_PATH]},
        "rule_change": {
            "hypothesis": H1, "changed_after_the_run": True, "decided_on": "2026-12-30", "decisions": DECISIONS,
            "before": folded(b["expected_at_run"], H1, "holds_when"),
            "after": folded(b["expected"], H1, "holds_when"),
            "outcome_before": out["old_rule"],
            "repeats_that_begin_after_the_first_log_row": begins_after(facts)},
        "proposed_verdict": out["verdict"],
        "rule": RULE,
        "hypotheses": out["hypotheses"],
        "live": {
            "per_repeat": [t1_entry(r) for r in facts["repeats"]], "totals": totals,
            "range_widths": {name: dict(zip(("min", "median", "max"), facts["widths"][name])) for name in WIDTHS},
            "rows_above_event_time_range": facts["above_below"][0],
            "rows_below_event_time_range": facts["above_below"][1]},
        "stopped": stopped,
        "log_start": {"per_repeat": log_start(facts), "environment_step_ended_at": ENV_STEP_ENDED,
                      "first_log_row_after_seconds": FIRST_ROW_AFTER_SECONDS},
        "recorded_only": [{
            "repeat": r["repeat"], "last_client_report_time": r["last_report"],
            "first_row_after_stop": r["first_after"], "last_row_after_stop": r["last_after"],
            "highest_client_lag": r["highest_lag"],
            "processed_again": by_repeat[r["repeat"]]["consumer"]["counts"]["processed_again"]}
            for r in facts["repeats"]],
        "findings": {"committed_never_processed": {
            "mode": "finding",
            "present": any(r["consumer"]["counts"]["committed_never_processed"] >= 1 for r in c["repeats"]),
            "per_repeat": [r["consumer"]["counts"]["committed_never_processed"] for r in c["repeats"]]}},
        "producer_counts": [{"repeat": r["repeat"], **r["counts"]} for r in c["repeats"]],
        "broker_connection_counts": [{"repeat": r["repeat"], **{key: r["broker_count"][key] for key in (
            "maximum", "first_post_drain", "lower_bound")}} for r in c["repeats"]],
        "validity": [{
            "repeat": r["repeat"], "status": r["status"], "reasons": r["reasons"],
            "consumer_status": r["consumer"]["status"], "consumer_reasons": r["consumer"]["reasons"],
            "members": members_of(b, r["repeat"])} for r in c["repeats"]],
        "archive": {"archive_complete": b["archive"]["complete"], "gaps": b["archive"]["gaps"],
                    "objects": b["archive"]["objects"], "manifest_sha256": b["archive"]["manifest_sha256"],
                    "controls_complete": b["archive"]["controls_complete"]},
        "log_source": {"table": TABLE, "log_analytics_destination_type": "AzureDiagnostics",
                       "project_default_table": DEFAULT_TABLE, "rows": b["log_receipt"]["rows"],
                       "repeated_rows": b["log_receipt"]["repeated_rows"], "query": b["log_receipt"]["query"]},
        "environment": {**ENVIRONMENT, "nodes": sorted({b["pods"][r, role]["node"]
                                                        for r in REPEATS for role in ROLES})},
        "versions": c["versions"],
        "timings": c["timings"],
        "jobs": JOBS,
        "rehearsal": REHEARSAL,
        "mutation_acceptance": {
            **{name: {**{key: b["mutation"][name][key] for key in (
                "run_id", "commit", "suite", "measurement_complete", "break_passed", "incomplete_reasons",
                "numerator", "denominator")}, "summary_zip_sha256": INPUT_FILES[MUTATION[name][0]][1]}
               for name in MUTATION},
            "inputs_equal": b["inputs_equal"], "prove": {"result": "equivalent", "source": PROVE_URL},
            "commit_decision": COMMITS_DECISION_URL},
        "deviations": [{"record": "docs/adr/ADR-019.md line 28",
                        "deviation": "The result publishes client statistics that a script checks and the verifier "
                                     "does not.",
                        "decision": ADR019_URL}],
        "not_tested": NOT_TESTED,
        "inputs": input_entries(b),
    }


def build_json(b, facts, out):
    value = {"publication": publication(b, facts, out), "candidates": {"C0": b["candidate"]},
             "comparison": b["comparison"]}
    return json.dumps(value, indent=2, ensure_ascii=True) + "\n"


# ---------------------------------------------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------------------------------------------

def table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows]
    return "\n".join(lines)


def caught_text(counts):
    return ", ".join(f"{value}: {counts[value]}" for value in sorted(counts, key=int))


def not_compared_text(values):
    return ", ".join(f"`{key}` {values[key]}" for key in ("offset_unknown", "no_bracket") if key in values) or "none"


def artifact_link(key):
    name, _, number = INPUT_FILES[key]
    return f"[{name[:-4]}]({REPO}/actions/runs/{ARTIFACT_RUNS[key]}/artifacts/{number}), expires {ARTIFACT_EXPIRY[key]}"


def render_md(b, facts, out):
    expected, before_text = b["expected"], b["expected_at_run"]
    repeats = facts["repeats"]
    c = b["candidate"]
    totals = {key: sum(r[key] for r in repeats) for key in (
        "compared", "at_event_time", "within_minute", "disagrees", "narrow", "while_growing")}
    first = repeats[0]
    now_w, early_w = facts["widths"]["at_event_time_range"], facts["widths"]["minute_earlier_range"]
    above, below = facts["above_below"]
    steady = sum(r["stopped"][p]["steady"] for r in repeats for p in PARTITIONS)
    moving = facts["moving"][0]
    starts = log_start(facts)
    s = []

    s.append(f"""{TITLE}

{OPENING}

Proposed verdict: `{out['verdict']}`.""")

    s.append(f"""## The rule was changed after the run

The rule for the first hypothesis, H1, was changed on 2026-12-30, after the comparison of run {RUN_NUM} had been read. Hari made the change after reading the result ([decision 8211890293]({DECISIONS[0]}), [decision 8211916479]({DECISIONS[1]}), [decision 8212520470]({DECISIONS[2]})). This is an exception to the project's own rule that an expected outcome is never edited to make a run pass ([factory-scenarios.md "H02"](../../docs/agents/factory-scenarios.md#h02)). The least number of 3 repeats that must begin after the first log row was also set after the data were seen.

The rule approved before the run:

> {folded(before_text, H1, 'holds_when')}

The rule now:

> {folded(expected, H1, 'holds_when')}

A repeat begins after the first log row in this sense:

> {folded(expected, H1, 'begins_after_the_first_log_row')}

The outcome under each rule:

{table(["Rule", "H1", "H2", "Verdict"], [
        ["Approved before the run", f"`{out['old_rule']['H1']}`", f"`{out['old_rule']['H2']}`", "none"],
        ["Changed after the run", f"`{out['hypotheses'][H1]}`", f"`{out['hypotheses'][H2]}`", f"`{out['verdict']}`"]])}

Repeat 1 missed two minimums: it had {first['compared']} compared rows of the {MINIMUMS['compared']} needed, and {first['while_growing']} of the {MINIMUMS['while_growing']} needed with a growing lag. `disagrees` is 0 in all five repeats under both rules.

A reader who wants a rule that was fixed before the data should read H1 as `inconclusive`.""")

    s.append(f"""## In plain words

Consumer lag is the number of messages in a partition that a consumer group has not yet committed as done.

A committed offset is the position that a consumer records on the service to say how far it has finished a partition.

A consumer group is a set of consumers that share the partitions of a topic and share one set of committed offsets.

The result means two things. First, Azure's lag log can show that a stopped group is falling behind, which the client cannot show, because a stopped client reports nothing. In this run that held while another group committed on the same partitions. Second, a logged value may describe the group as it was up to about a minute before the row's event time (inference from the {totals['within_minute']} rows that fit only the earlier range).""")

    s.append(f"""## What each side means by lag

- The client: the end offset less the committed offset. librdkafka takes `ls_offset`, the last stable offset, as the end when it reads committed messages (sources 2 and 3).
- Azure: "For Kafka, consumer lag is commit lag: the difference between the last sequence number in the partition and the last offset the consumer group committed for that partition." (source 1)

{END_OFFSET_SENTENCE}

So the log is expected to show the client's lag less 1, and 0 when the group has caught up. That the log shows 0 and not -1 there comes from the C09 smoke run, not from the documentation.""")

    s.append(f"""## How the two were compared

- The join is by consumer group and partition. A log row names no client, so the client is not joined by `client.id` (K-51).
- The rows come from the table `{TABLE}`, the older log format. The table `{DEFAULT_TABLE}`, which this project normally uses, names neither the partition nor the consumer group.
- A log row is compared with the client reports just before and just after its event time (a bracket). Both offsets only rise, so those two reports give the smallest and the largest lag that was possible.
- The client reports every 15 s, and the log writes a row once a minute for a partition and group.
- A guard of 1 s is kept on each side. A second range starts 60 s earlier, for a log value that was taken before its event time. Both are policy values, not measurements.
- A range cannot show a difference smaller than its own width.
- The load reached two partitions only, 0 and 16, one per member, and is synthetic.""")

    t1 = [[r["repeat"], r["compared"], r["at_event_time"], r["within_minute"], r["disagrees"], r["narrow"],
           r["while_growing"], not_compared_text(r["not_compared"]), caught_text(r["caught_up_counts"])]
          for r in repeats]
    t1.append(["All", totals["compared"], totals["at_event_time"], totals["within_minute"], totals["disagrees"],
               totals["narrow"], totals["while_growing"], "", ""])
    t3 = [[r["repeat"], clock(e["first_client_report"]), clock(e["first_log_row_of_its_group"]),
           minutes(e["gap_seconds"]), "yes" if e["begins_after_the_first_log_row"] else "no"]
          for r, e in zip(repeats, starts)]
    s.append(f"""## While the group ran

{table(["Repeat", "Compared", "At event time", "Only a minute earlier", "Disagrees", "Narrow", "While growing",
        "Not compared", "Caught up (lag value: rows)"], t1)}

"Narrow" is a range at most 8 messages wide. "While growing" is a row whose client lag rose between the two reports. A caught-up row has a client lag below 2 at both reports; its value is recorded and not judged.

The width of a range is its highest less its lowest possible count, over the {totals['compared']} compared rows:

{table(["Range", "Least", "Median", "Most"], [
        ["At the event time", now_w[0], now_w[1], now_w[2]],
        ["Starting 60 s earlier", early_w[0], early_w[1], early_w[2]]])}

- Of the {totals['within_minute']} rows that did not fit the range at the event time, {above} are above it and {below} are below it, by {facts['outside_by'][0]} to {facts['outside_by'][1]} messages.
- Every one fits the range that starts a minute earlier.
- A range cannot tell "equal to the client's lag" from "one less". The stopped groups do.
- All {facts['caught_up'][0]} caught-up rows, those above 0 included, fit the range that starts a minute earlier.

When the log started (times on 2026-12-29, UTC):

{table(["Repeat", "First client report", "First log row of its group", "Between", "Begins after the run's first log row"], t3)}

The run's first log row is {FIRST_ROW_AFTER_SECONDS} s after the workflow step that created the environment, with its diagnostic setting, ended. The cause is not known. Microsoft says that data should start to flow within 90 minutes after a diagnostic setting is created (source 4), so a log export that had not started yet fits (inference).""")

    t2 = []
    for r in repeats:
        for p in PARTITIONS:
            st = r["stopped"][p]
            t2.append([r["repeat"], p, st["steady"], st["equal"], st["different"], st["moving"], st["not_compared"]])
    after = [[r["repeat"], clock(r["last_report"]), clock(r["first_after"]), clock(r["last_after"])] for r in repeats]
    s.append(f"""## After the group stopped

A row is treated as a stopped row when its event time is later than the end of the repeat's offset read. Its expected count is the end offset less the committed offset less 1. The committed offset is the one the verifier read. The end offset comes from the client reports of later repeats, whose load went to the same partitions: the reports just before and just after the 60 s that end at the row's event time, with the same 1 s guard.

{table(["Group of repeat", "Partition", "Steady", "Equal", "Different", "Moving", "Not compared"], t2)}

"Steady" means the end offset was the same in both client reports and at least 2 above the committed offset. "Moving" is any other row with such reports. It is recorded and not judged; all {moving} of them lie in their possible range. Repeat 5 has no later repeat, so its group is not judged.

The client and the log after the stop (times on 2026-12-29, UTC):

{table(["Repeat", "Last client report", "First log row after the stop", "Last log row"], after)}

- The client sent no report after the stop, because a closed client sends none.
- The log reported the groups until {clock(repeats[0]['last_after'])}. In all {steady} steady rows the difference between the client's definition and the log is exactly 1. The two definitions explain it, so no unexplained difference was found.
- Each group stopped after it had caught up. Its lag grew from the load of the next repeat.
- Microsoft documents these rows as depending on another group that committed on the partition within the last hour: "If at least one consumer group committed an offset on that partition within the last hour, lag is emitted for every group holding a committed offset on that partition." (source 1) The case without another group was not tested.
- The group of repeat 5 got no new messages, so it is not judged. All {facts['repeat5_after'][0]} of its rows after the stop show 0.""")

    h_lines = []
    for block, label in ((H1, "H1"), (H2, "H2")):
        if block == H1:
            read = (f"`disagrees` is 0 in every repeat. Repeats {', '.join(map(str, BEGINS_AFTER[:-1]))} and "
                    f"{BEGINS_AFTER[-1]} begin after the first log row, and each has at least "
                    f"{min(r['compared'] for r in repeats[1:])} compared, "
                    f"{min(r['narrow'] for r in repeats[1:])} narrow and "
                    f"{min(r['while_growing'] for r in repeats[1:])} while-growing rows.")
        else:
            judged = [r["stopped"][p] for r in repeats[:4] for p in PARTITIONS]
            read = (f"The groups of repeats 1 to 4 have {min(x['steady'] for x in judged)} to "
                    f"{max(x['steady'] for x in judged)} steady rows on each partition, and `different` is 0 in all.")
        h_lines.append(f"""### {block}: `{out['hypotheses'][block]}`

- Question: {folded(expected, block, 'question')}
- Holds when: {folded(expected, block, 'holds_when')}
- Contradicted when: {folded(expected, block, 'contradicted_when')}
- Otherwise: {folded(expected, block, 'otherwise')}
- Read: {read}""")
    s.append("## Hypotheses\n\nThe rules are quoted from `scenarios/H02/expected.yaml`.\n\n" + "\n\n".join(h_lines))

    highest = [[r["repeat"], r["highest_lag"]["0"], r["highest_lag"]["16"]] for r in repeats]
    s.append(f"""## Recorded only and findings

- Messages processed again: {c['consumer']['counts']['processed_again']}.
- `committed_never_processed`: none.

The highest client lag:

{table(["Repeat", "Partition 0", "Partition 16"], highest)}""")

    count_rows = []
    for r in c["repeats"]:
        counts, broker = r["counts"], r["broker_count"]
        count_rows.append([r["repeat"]] + [counts[k] for k in (
            "ok", "loss", "phantom", "reported_failure", "duplicate", "reorder")]
            + [broker["maximum"], broker["first_post_drain"]])
    validity = []
    for r in c["repeats"]:
        for role in ROLES:
            pod = b["pods"][r["repeat"], role]
            validity.append([r["repeat"], role, f"`{r['status']}`", f"`{r['consumer']['status']}`",
                             f"`{pod['pod_json']}`", ", ".join(f"`{name}`" for name in pod["logs"])])
    artifacts = "\n".join(f"- {artifact_link(key)}" for key in ARTIFACT_EXPIRY)
    s.append(f"""## Producer side, validity and evidence

{table(["Repeat", "ok", "loss", "phantom", "reported_failure", "duplicate", "reorder", "Load generator broker connections, most",
        "First report after drain"], count_rows)}

The definitions are those of [verifier-contract.md "Statistics and configuration"](../../docs/operations/verifier-contract.md#statistics-and-configuration). Each send attempt is counted once: `ok` is delivered and seen, `loss` delivered and not seen, `phantom` failed and seen, `reported_failure` failed and not seen. `duplicate` counts excess records and `reorder` records out of order. A broker count is the number of brokers that a client statistics report shows as up, and is a lower bound. The counts here are the load generator's; the verifier records none for the consumers.

Every repeat is `complete_valid` at both levels, with no reasons. All 20 member, load and verify pods ended `Succeeded`, with exit code 0 and no restart.

{table(["Repeat", "Member", "Repeat status", "Consumer status", "Pod JSON", "Log"], validity)}

The pod paths are inside the pods artifact.

The artifacts:

{artifacts}

- The evidence archive is complete, with no gaps and {b['archive']['objects']} objects.
- Rehearsal [{REHEARSAL['run_id']}]({REPO}/actions/runs/{REHEARSAL['run_id']}) passed on the run's commit before the run was created. A rehearsal result is not evidence for the verdict.
- The environment was destroyed (40 resources) and the cluster stopped.
- A script checks the client statistics, and the verifier does not. This is a deviation from [ADR-019](../../docs/adr/ADR-019.md) that Hari accepted for H02 only ([decision 8192011994]({ADR019_URL})).""")

    fast, full = b["mutation"]["run_verifier"], b["mutation"]["full_suite"]
    versions = ", ".join(f"{key} {value}" for key, value in c["versions"].items())
    s.append(f"""## Environment, versions and mutation acceptance

- Event Hubs {ENVIRONMENT['namespace_sku']}, {ENVIRONMENT['processing_units']} processing unit, region {ENVIRONMENT['region']}.
- Node size {NODE_SIZE}: inferred from `infra/cluster/aks.tf` at the run's commit; the run did not capture it.
- Versions: {versions}.
- Run head: `{HEAD}`.

The mutation runs that cover the verifier:

{table(["Suite", "Run", "Commit", "Killed or timed out", "Of"], [
        [s_["suite"], f"[{s_['run_id']}]({REPO}/actions/runs/{s_['run_id']})", f"`{s_['commit']}`",
         s_["numerator"], s_["denominator"]] for s_ in (fast, full)])}

- Both passed their break check and are complete. Every status count is equal in the two.
- The verifier's mutation inputs are equal at both commits, at the run head and at the plan's base commit.
- The completeness check of the full run reports `equivalent` ([control action]({PROVE_URL})).
- The full-suite check before publication asks for one commit. The two runs are on two. Hari accepted that for H02 only ([decision 8212520470]({COMMITS_DECISION_URL}), point 4).""")

    s.append("## Not tested\n\n" + "\n".join(f"- {item}" for item in NOT_TESTED))

    s.append("""## Sources

1. Microsoft, [monitor-event-hubs-reference.md](https://github.com/MicrosoftDocs/azure-docs/blob/1c70df976690543481b719cf55038106e6eb177b/articles/event-hubs/monitor-event-hubs-reference.md), lines 241 to 244.
2. librdkafka v2.16.0, [src/rdkafka.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka.c), lines 1625 to 1649.
3. librdkafka v2.16.0, [STATISTICS.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md), lines 183, 188 and 189.
4. Microsoft, [diagnostic settings](https://learn.microsoft.com/en-us/azure/azure-monitor/platform/diagnostic-settings).""")

    return "\n\n".join(s) + "\n"


# ---------------------------------------------------------------------------------------------------------------
# Self-test (plan section 6)
# ---------------------------------------------------------------------------------------------------------------

def synthetic_facts():
    """This run's values of tables T1 to T3, without any input file."""
    repeats = []
    for n in REPEATS:
        compared, at_time, within, disagrees, narrow, growing, not_compared, caught = T1[n]
        first_report, group_row, last_report, first_after, last_after, lag0, lag16 = T3[n]
        stopped = {}
        for partition, (steady, equal, moving, skipped) in zip(PARTITIONS, T2[n]):
            stopped[partition] = {"steady": steady, "equal": equal, "different": 0, "moving": moving,
                                  "moving_in_range": moving, "not_compared": skipped,
                                  "difference_counts": {"1": steady} if steady else {}}
        repeats.append({
            "repeat": n, "counted": True, "compared": compared, "at_event_time": at_time, "within_minute": within,
            "disagrees": disagrees, "narrow": narrow, "while_growing": growing, "not_compared": dict(not_compared),
            "caught_up_counts": dict(caught), "stopped": stopped, "rows_after_stop": True,
            "first_report_ticks": epoch_of(on_day(first_report)) * TICKS,
            "first_group_row_ticks": epoch_of(on_day(group_row)) * TICKS,
            "last_report": on_day(last_report), "first_after": on_day(first_after), "last_after": on_day(last_after),
            "highest_lag": {"0": lag0, "16": lag16}})
    return {"first_row_ticks": repeats[0]["first_group_row_ticks"] + 100_000, "comparison_sha256": COMPARE_SHA,
            "repeats": repeats, "widths": dict(WIDTHS), "above_below": ABOVE_BELOW, "outside_by": OUTSIDE_BY,
            "caught_up": (CAUGHT_UP_ROWS, CAUGHT_UP_ROWS), "moving": (MOVING_ROWS, MOVING_ROWS),
            "repeat5_after": (REPEAT5_ROWS_AFTER_STOP, REPEAT5_ROWS_AFTER_STOP)}


def synthetic_bundle():
    repeats = []
    for n in REPEATS:
        repeats.append({
            "repeat": n, "status": "complete_valid", "reasons": [],
            "counts": {"ok": 300, "loss": 0, "phantom": 0, "reported_failure": 0, "duplicate": 0, "reorder": 0},
            "broker_count": {"maximum": 2, "first_post_drain": 2, "lower_bound": True},
            "consumer": {"status": "complete_valid", "reasons": [],
                         "counts": {"processed_once": 300, "processed_again": 0, "processed_again_extra_rows": 0,
                                    "committed_never_processed": 0},
                         "offset_read": {"offsets": [{"partition": 0, "offset": 140 * n},
                                                     {"partition": 16, "offset": 160 * n},
                                                     {"partition": 1, "offset": -1001}]}}})
    pods = {(n, job): {"phase": "Succeeded", "reason": "Completed", "exit_code": 0, "restarts": 0}
            for n in REPEATS for job in ROLES + ("loadgen", "verify")}
    mutation = {name: {"run_id": str(run), "commit": commit, "suite": suite, "measurement_complete": True,
                       "break_passed": True, "incomplete_reasons": [], "numerator": NUMERATOR,
                       "denominator": DENOMINATOR, "status_counts": {"Killed": 1}}
                for name, (_, run, commit, suite) in MUTATION.items()}
    return {
        "candidate": {"status": "complete_valid", "gate": None, "reasons": [], "synthetic": True, "scenario_id": "H02",
                      "configuration_id": "C0", "run_id": RUN_ID, "source_commit": HEAD, "repeats": repeats},
        "pods": pods,
        "archive": {"complete": True, "gaps": [], "objects": OBJECTS, "manifest_sha256": MANIFEST_SHA,
                    "receipt_manifest_sha256": MANIFEST_SHA, "controls_complete": True},
        "client_receipt": {"source_commit": BASE, "source_run_id": RUN_ID,
                           "github_run_id": str(ARTIFACT_RUNS["client"]),
                           "manifest": {"artifact_id": INPUT_FILES["archive"][2], "sha256": INPUT_FILES["archive"][1]}},
        "client": {"missing_members": []},
        "log_receipt": {"source_commit": BASE, "source_run_id": RUN_ID, "github_run_id": str(ARTIFACT_RUNS["log"]),
                        "table": TABLE, "rows": LOG_ROWS, "repeated_rows": 0},
        "log": {"rows": [None] * LOG_ROWS},
        "mutation": mutation,
        "inputs_equal": True,
    }


def synthetic_logs():
    probe = [""] * DESTROY_LINE[0]
    head, capacity, region, sku = ENV_LINES
    probe[head - 1] = "# module.eventhubs.azurerm_eventhub_namespace.this[0] will be created"
    probe[capacity - 1] = "+ capacity = 1"
    probe[region - 1] = '+ location = "uksouth"'
    probe[sku - 1] = '+ sku = "Premium"'
    probe[FORMAT_LINE - 1] = '+ log_analytics_destination_type = "AzureDiagnostics"'
    probe[DESTROY_LINE[0] - 1] = DESTROY_LINE[1]
    full = [""] * AKS_LINE[0]
    full[AKS_LINE[0] - 1] = AKS_LINE[1]
    return probe, full


def self_test():
    checks = 0

    def check(name, cond):
        nonlocal checks
        expect(cond, "self-test", name)
        checks += 1

    def fails(name, action, prefix):
        try:
            action()
        except Fail as e:
            check(name, str(e).startswith(f"FAIL {prefix}:"))
            return str(e)
        check(name, False)

    # R2
    with tempfile.TemporaryDirectory() as d:
        (pathlib.Path(d) / "input").write_bytes(b"abc")
        check("R2 pinned input", read_pinned(d, "input", sha256(b"abc")) == b"abc")
        (pathlib.Path(d) / "input").write_bytes(b"abd")
        check("R2 one byte changed", "input" in fails("R2 changed", lambda: read_pinned(d, "input", sha256(b"abc")), "R2"))
        check("R2 missing", "absent" in fails("R2 absent", lambda: read_pinned(d, "absent", sha256(b"abc")), "R2"))
    check("R2 environment lines", check_job_logs(*synthetic_logs()) is None)
    for name, number, text in (("capacity 2", ENV_LINES[1], "+ capacity = 2"),
                               ("Dedicated", FORMAT_LINE, '+ log_analytics_destination_type = "Dedicated"')):
        probe, full = synthetic_logs()
        probe[number - 1] = text
        fails(f"R2 {name}", lambda: check_job_logs(probe, full), "R2")

    # R3
    check("R3 this run", validate(synthetic_bundle()) is None)

    def broken(change):
        b = synthetic_bundle()
        change(b)
        return b

    def repeat_of(b, n):
        return b["candidate"]["repeats"][n - 1]

    for name, change in (
            ("consumer incomplete", lambda b: repeat_of(b, 2)["consumer"].update(status="incomplete")),
            ("witness exit 137", lambda b: b["pods"][2, "witness"].update(exit_code=137)),
            ("restart 1", lambda b: b["pods"][3, "subject"].update(restarts=1)),
            ("archive gap", lambda b: b["archive"].update(gaps=["gap"])),
            ("receipt manifest", lambda b: b["archive"].update(receipt_manifest_sha256="0" * 64)),
            ("break_passed", lambda b: b["mutation"]["run_verifier"].update(break_passed=False)),
            ("measurement_complete", lambda b: b["mutation"]["full_suite"].update(measurement_complete=False))):
        fails(f"R3 {name}", lambda: validate(broken(change)), "R3")

    # R4 and R5
    def changed(change):
        facts = synthetic_facts()
        change(facts)
        return facts

    def rep(facts, n):
        return facts["repeats"][n - 1]

    def set_repeat(n, **values):
        return lambda f: rep(f, n).update(values)

    def first_row_at(n, offset=0):
        return lambda f: f.update(first_row_ticks=rep(f, n)["first_report_ticks"] + offset)

    def block(n, p, **values):
        return lambda f: rep(f, n)["stopped"][p].update(values)

    def every(repeats, change):
        def apply(f):
            for n in repeats:
                change(n)(f)
        return apply

    h, i, c = "holds", "inconclusive", "contradicted"
    cases = [
        ("this run", lambda f: None, h, h),
        ("repeat 1 disagrees", set_repeat(1, disagrees=1), i, h),
        ("all five disagree", every(REPEATS, lambda n: set_repeat(n, disagrees=1)), c, h),
        ("compared 9", set_repeat(2, compared=9), i, h),
        ("compared 10", set_repeat(2, compared=10), h, h),
        ("narrow 5", set_repeat(2, narrow=5), i, h),
        ("narrow 6", set_repeat(2, narrow=6), h, h),
        ("while_growing 1", set_repeat(2, while_growing=1), i, h),
        ("while_growing 2", set_repeat(2, while_growing=2), h, h),
        ("repeat 1 compared 0", set_repeat(1, compared=0), h, h),
        ("first row at repeat 1 report", first_row_at(1), h, h),
        ("first row 100 ns before repeat 1 report", first_row_at(1, -1), i, h),
        ("first row at repeat 5 report", first_row_at(5), i, h),
        ("first row at repeat 2 report", first_row_at(2), h, h),
        ("first row at repeat 3 report", first_row_at(3), i, h),
        ("repeat 3 not counted", set_repeat(3, counted=False), i, i),
        ("group 4 steady 3", block(4, "16", steady=3), h, i),
        ("group 4 steady 4", block(4, "16", steady=4), h, h),
        ("group 2 different", block(2, "0", different=1), h, i),
        ("all groups different", every(STOPPED_REPEATS, lambda n: block(n, "0", different=1)), h, c),
        ("group 5 different", block(5, "0", different=1), h, h),
        ("no row after the stop", every(STOPPED_REPEATS, lambda n: (
            lambda f: (rep(f, n).update(rows_after_stop=False),
                       [rep(f, n)["stopped"][p].update(steady=0) for p in PARTITIONS]))), h, c),
    ]
    for name, change, first, second in cases:
        facts = changed(change)
        check("R4 " + name, (h1(facts), h2(facts)) == (first, second))
    check("R5 no row after the stop", verdict(h, c, 5) == c)
    for first, second, want in ((h, h, "confirmed"), (h, i, None), (c, h, c), (c, i, c)):
        check(f"R5 {first} {second}", verdict(first, second, 5) == want)
    check("R5 four counted", verdict(c, i, 4) is None)

    # R6
    check("R6 this run", old_rule(synthetic_facts()) == {"H1": i, "H2": h, "verdict": None})
    fails("R6 repeat 1 meets the minimums",
          lambda: old_rule(changed(set_repeat(1, compared=10, narrow=7, while_growing=2))), "R6")

    # R7
    check("R7 this run", check_outcome(synthetic_facts())["verdict"] == "confirmed")
    check("R7 within 17", check_outcome(changed(set_repeat(3, within_minute=17)))["verdict"] == "confirmed")
    for n in (16, 18):
        fails(f"R7 within {n}", lambda: check_outcome(changed(set_repeat(3, within_minute=n))), "R7")

    def widest(n):
        return lambda f: f["widths"].update(minute_earlier_range=(14, 17, n))

    check("R7 width 62", check_outcome(changed(widest(62)))["verdict"] == "confirmed")
    for n in (61, 63):
        fails(f"R7 width {n}", lambda: check_outcome(changed(widest(n))), "R7")
    check("R7 begins 2 to 5", begins_after(synthetic_facts()) == [2, 3, 4, 5])
    for name, change in (("3 to 5", first_row_at(2)), ("1 to 5", first_row_at(1, -1))):
        fails(f"R7 begins {name}", lambda: check_outcome(changed(change)), "R7")

    # R8
    base = f"a\n{README_BASE_LINE}\nb\n"
    for name, text in (("no line", "a\nb\n"), ("two lines", base + README_BASE_LINE + "\n"),
                       ("one byte changed", base.replace("Unpublished.", "Unpublished!"))):
        fails("R8 base " + name, lambda: check_readme(text, base, README_NEW_LINE), "R8")
    check("R8 working base row", check_readme(base, base, README_NEW_LINE) == README_BASE_LINE)
    check("R8 working new row", check_readme(base, README_NEW_LINE + "\n", README_NEW_LINE) == README_NEW_LINE)
    fails("R8 working other", lambda: check_readme(base, "| H02 | other |\n", README_NEW_LINE), "R8")

    # 3.6
    gap = gap_seconds(epoch_of(on_day("21:34:57")), epoch_of(on_day("21:43:32")) * TICKS + 100_000)
    check("3.6 gap", gap == 515 and minutes(gap) == "8 min 35 s")
    check("3.6 median whole", median([17, 17]) == 17 and isinstance(median([17, 17]), int))
    check("3.6 median half", median([3, 4]) == 3.5)
    return checks


# ---------------------------------------------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    try:
        if args.self_test:
            print(f"PASS self-test: {self_test()} predicate checks")
            return 0
        expect(args.inputs, "R2", "--inputs DIR is required")
        b = load_bundle(args.inputs)
        validate(b)
        facts = build_facts(b)
        out = check_outcome(facts)
        working = (ROOT / "README.md").read_bytes().decode("utf-8")
        current = check_readme(git_show(BASE, "README.md").decode("utf-8"), working, README_NEW_LINE)
        outputs = {JSON_PATH: build_json(b, facts, out), MD_PATH: render_md(b, facts, out)}
        if args.check:
            bad = [p for p, text in outputs.items()
                   if not (ROOT / p).is_file() or (ROOT / p).read_bytes() != text.encode("utf-8")]
            if current != README_NEW_LINE:
                bad.append("the README.md H02 row")
            print("FAIL check: differs: " + ", ".join(bad) if bad else "PASS check")
            return 1 if bad else 0
        outputs["README.md"] = working.replace(current, README_NEW_LINE)
        for path, text in outputs.items():
            (ROOT / path).parent.mkdir(parents=True, exist_ok=True)
            (ROOT / path).write_bytes(text.encode("utf-8"))
        print(f"wrote {', '.join(outputs)}")
        return 0
    except Fail as e:
        print(e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
