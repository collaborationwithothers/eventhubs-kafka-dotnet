#!/usr/bin/env python3
"""Writes the C09 evidence pack and proposed verdict for scenario.yml run 52565347642.

Run it with `python3 -I`. The inputs are the six artifact ZIPs and two job logs of the run and the summary ZIPs of
the two C5 mutation runs, all downloaded to one directory outside the repository (INPUT_FILES names the files).

  make_results.py --inputs DIR           check everything, write results/C09/2026-12-29.json and .md and the
                                         README.md C09 row
  make_results.py --inputs DIR --check   re-render, require byte equality with the committed results files and
                                         an equal README.md C09 row
  make_results.py --self-test            check the rule predicates at, below and above each boundary

The specification is the c09-verdict plan, revision 2 (items/1066/plan-c09-verdict.md at
c92824714bf0b29584a3d99d349eace82e3a051e), with the two text fixes of its approval. Measured values are computed
here from the pinned inputs and the rules of scenarios/C09/expected.yaml. Typed values that --check does not guard
are listed in receipt.md. A failure prints `FAIL <check>: <reason>`, exits 1 and writes nothing. The generator
reads no network and holds no secret.
"""

import argparse
import copy
import hashlib
import importlib.util
import io
import json
import pathlib
import re
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP

ROOT = pathlib.Path(__file__).resolve().parents[4]
REPO = "https://github.com/collaborationwithothers/eventhubs-kafka-dotnet"
ISSUE = f"{REPO}/issues/1066#issuecomment-"
RUN_NUM = 52565347642
RUN_URL = f"{REPO}/actions/runs/{RUN_NUM}"
RUN_ID = "c09-52565347642-1"
HEAD = "81d5eb0f3dcd5a6efb2663bd0a0679aed85c7dc3"
BASE = "93b8c55b5cd6c112825aefeb7e91d738193b9215"
DATE = "2026-12-29"
JSON_PATH = f"results/C09/{DATE}.json"
MD_PATH = f"results/C09/{DATE}.md"
ARTIFACT_EXPIRY = "2027-03-29T16:36:11Z"
NODE = "aks-workload-29100019-vmss00002a"
CONFIGS = ("C0", "C1")
MEMBERS = ("subject", "witness")
REPEATS = [1, 2, 3, 4, 5]
EXPECTED_PATH = "scenarios/C09/expected.yaml"
SCENARIO_PATH = "scenarios/C09/scenario.yaml"
PROFILE_PATH = "scenarios/profiles/c09-consumer.yaml"
SCENARIO_FILES = {
    EXPECTED_PATH: "13aafa507a4e76bb0c774f981c3ca72a60f31b2ea7f1dcca54474154cfb3aa7b",
    SCENARIO_PATH: "53bab307f4aafc68642e79dcfc0c32aa06e920f461625f1c4ea83dba22ce61d0",
    PROFILE_PATH: "5405a44c0b794eecb99080ec149e65af94268026fc7c03669180e23386e927fc",
}
VERSION_RULE_PATH = "infra/scripts/phase/commit_version.py"
USED_VERSION = {"broker_min": 0, "broker_max": 8, "used": 8}

# key: (file name, SHA-256, artifact ID)
INPUT_FILES = {
    "c0cand": ("c09-C0-candidate-52565347642-1.zip", "2ee45693c20aeff0a926d6f7ce8beed135cba4565ff9b0df204268e7be2ec0ce", 18172626097),
    "c1cand": ("c09-C1-candidate-52565347642-1.zip", "14497d88d1e2387cb24e85b82a2e2cc1d8496164de8cf9b27d0a8626484abbde", 18181820934),
    "c0arch": ("c09-C0-archive-52565347642-1.zip", "8e6530091ff987bd1c7aec1787478ea848705f80532840c9405d84c87ea58aad", 18172033581),
    "c1arch": ("c09-C1-archive-52565347642-1.zip", "832f8ee7b1ffd0343b7b4a1d41a1f5bcc28623ef172a638d0513c7352867c477", 18183900092),
    "c0pods": ("c09-C0-pods-52565347642-1.zip", "2c264e2fa82b8764f411890c40af440f0f2c32e1b570d9c8d359f66ff71fc36f", 18173070351),
    "c1pods": ("c09-C1-pods-52565347642-1.zip", "dfd8a27d07d99e84b6f0e916556853faee63b16aeb8d866d4994deaf965cf595", 18181231877),
    "probe": ("probe.log", "aba2626c005617b0c057eebe948ca8dc2a35ed79f5ca59978185468b903184b0", None),
    "full": ("full-C3.log", "65df3b117c63f04eaf03fdaa1600ed8cb1b7e9faed903062eca1d48e8f78d36d", None),
    "fast": ("c5-summary-52545189248-1.zip", "b03649f35f06a1a98f1bcde537a62dfc7dd495f408a252f84c9635106b93e0a4", 18158817209),
    "fullsuite": ("c5-summary-52569151756-1.zip", "b2c47ac4da8c89ab7825e7f8f5aa83ea0584f983b7f4771bf7e748e4fa66893b", 18177967735),
}
# phase: (job name, job ID, log key, window start, window end)
JOBS = {"C0": ("probe", 162643025000, "probe", "2026-12-29T16:56:15Z", "2026-12-29T18:48:22Z"),
        "C1": ("full-C3", 162727034033, "full", "2026-12-29T19:08:27Z", "2026-12-29T20:52:33Z")}
# log key: line numbers of the namespace resource, capacity, region and SKU
ENV_LINES = {"probe": (1597, 1600, 1609, 1615), "full": (1407, 1410, 1419, 1425)}
FORMAT_LINES = {"probe": 1221, "full": 1031}
# log key: (line number, token) that shows the destroy and, in the last job, the AKS stop
CLEANUP_LINES = {"probe": ((5246, "Destroy complete! Resources: 40 destroyed."),),
                 "full": ((5024, "Destroy complete! Resources: 40 destroyed."), (5086, "aks_stopped"))}
MANIFESTS = {"C0": "07c17a4e032dbbfe6239959475621f23b4e1dccdd6374815e2c34fac48d6a837",
             "C1": "50a4fb15c7880a6a1724a8b2cb66b37c6da755e8365af324385c8b1d131ce70b"}
OBJECTS = 221
# key: (input, run, commit, suite, numerator)
MUTATION = {
    "run_verifier": ("fast", 52545189248, "3612bc4ef389868e6579a8375302ab8ea6f5dc4c", "fast", 13973),
    "full_suite": ("fullsuite", 52569151756, "6d79aa6ab4f5f866a8b6cc3d7a475ea64f9b226a", "full", 13972),
}
DENOMINATOR = 17471
PROVE_URL = ISSUE + "8200286616"
APPROVAL_URL = ISSUE + "8200464767"
EXPECTED_APPROVAL_URL = ISSUE + "8166239672"
RELEVANCE = {"reasons": [], "status": "not_applicable"}
JUDGEMENT = "src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/C09Judgement.cs"
# The five Timeout identities that both mutation runs hold, from plan section 1.3 and the shard reports.
TIMEOUTS = [
    ("src/Parchwell.Verifier/Judge/PhaseJudge.cs", "46", "number--"),
    ("src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgement.cs", "288", "length - 1"),
    (JUDGEMENT, "125", "last--"),
    (JUDGEMENT, "127", "!(first <= last && successful[last].Ended - successful[first].Started > Interval)"),
    (JUDGEMENT, "127", ";"),
]
STATUS_DIFFERENCE = {"file": "src/Parchwell.Verifier/Judge/PhaseCandidateCodec.cs", "lines": "229-230",
                     "mutator": "Logical mutation", "fast": "Timeout", "full": "Survived"}
REHEARSALS = [
    {"azure_run": 52369573744, "azure_run_kind": "smoke", "rehearsal_run": 52366232496,
     "commit": "746687b4e9afeb48d300496a02858a66859d5152"},
    {"azure_run": RUN_NUM, "azure_run_kind": "scientific", "rehearsal_run": 52556923501, "commit": HEAD},
]
NOT_TESTED = [
    "The 1 MB internal log size.",
    "Asynchronous commits.",
    "A commit after every several messages.",
    "The shutdown with auto-commit on while over the limit.",
    "A shutdown without `Close`.",
    "Several consumer groups on one partition.",
    "Another Event Hubs tier.",
]
ENVIRONMENT = {"namespace_sku": "Premium", "processing_units": 1, "region": "uksouth",
               "node_size": "Standard_D4ds_v5",
               "node_size_source": "inferred from infra/cluster/aks.tf (the workload pool) at the run head; not captured by the run"}
VERSION_METHOD = ("the lower of the broker's highest offered version, from the client's log, and the client's highest "
                  "supported version, from the librdkafka v2.16.0 source; not read from a request")
AVERAGE_FORMULA = "successful * 1000000 / span_microseconds"
RULE = ("scenarios/C09/expected.yaml verdict.contradicted_when: all 5 repeats of C0 and of C1 counted, and at least "
        "one of H1, H2 and H3 is contradicted.")
H1, H2, H3 = ("H1_commits_over_the_limit_are_throttled", "H2_close_commits_the_last_message",
              "H3_last_explicit_commit_is_in_place")

# Plan table T1: repeat -> (member, partition, calls, successful, most successful in 10 s, span_microseconds)
T1 = {
    1: [("subject", 0, 456, 456, 83, 56547181), ("witness", 0, 204, 204, 82, 25237446), ("witness", 16, 660, 660, 84, 80959564)],
    2: [("subject", 0, 474, 474, 85, 56980742), ("witness", 0, 186, 186, 83, 22524712), ("witness", 16, 660, 660, 84, 80837309)],
    3: [("subject", 0, 472, 472, 83, 58170468), ("witness", 0, 188, 188, 82, 23014193), ("witness", 16, 660, 660, 84, 80358753)],
    4: [("subject", 0, 468, 468, 83, 57175215), ("witness", 0, 192, 192, 85, 22817310), ("witness", 16, 660, 660, 84, 102935384)],
    5: [("subject", 0, 474, 474, 84, 57257078), ("witness", 0, 186, 186, 83, 22484315), ("witness", 16, 660, 660, 85, 79552312)],
}
# Plan table T2: repeat -> (max in 10 s, median, longest, subject report, requests, rows, witness report, requests, rows)
T2 = {
    1: (84, 6640, 278677, "2026-12-29T19:16:33Z", 365, 456, "2026-12-29T19:30:04Z", 864, 864),
    2: (85, 6289, 351755, "2026-12-29T19:32:01Z", 419, 474, "2026-12-29T19:45:32Z", 846, 846),
    3: (84, 6433, 358708, "2026-12-29T19:47:29Z", 417, 472, "2026-12-29T20:01:00Z", 848, 848),
    4: (85, 5921, 101714, "2026-12-29T20:02:58Z", 418, 468, "2026-12-29T20:16:29Z", 852, 852),
    5: (85, 5897, 103432, "2026-12-29T20:18:26Z", 378, 474, "2026-12-29T20:31:57Z", 846, 846),
}
# Plan table T3: (highest processed, highest committed, processed_not_committed, not_processed_by_subject, entries after
# the stop, last commit us, successful in last 10 s, reassignment us, receipt margin us, process end margin us,
# callback rows subject, witness, reorder)
T3 = {
    "C0": [(509, 510, 0, 150, 1, None, None, 3060020, 107815, 384439, 12, 20, 0),
           (1192, 1193, 0, 127, 1, None, None, 2367714, 139769, 230389, 13, 20, 0),
           (1852, 1853, 0, 127, 1, None, None, 527353, 136925, -409540, 13, 20, 0),
           (2512, 2513, 0, 127, 1, None, None, 574771, 120121, 51680, 13, 20, 0),
           (3165, 3166, 0, 134, 1, None, None, 1935648, 103055, 479589, 12, 20, 14)],
    "C1": [(455, 456, 0, 204, 0, 7466, 80, 1393997, 59498, 172097, 0, 0, 1),
           (1133, 1134, 0, 186, 0, 5772, 82, 3080578, 43107, 272436, 0, 0, 0),
           (1791, 1792, 0, 188, 0, 6858, 82, 2788450, 80846, -239411, 0, 0, 1),
           (2447, 2448, 0, 192, 0, 6440, 82, 448438, 152374, -109610, 0, 0, 0),
           (3113, 3114, 0, 186, 0, 27740, 83, 1194503, 138944, -551361, 0, 0, 0)],
}
# The partition events that plan section 1.1 states for every repeat.
PARTITION_EVENTS = {"subject": {"assigned": 0, "revoked": 1, "lost": 0}, "witness": {"assigned": 1, "revoked": 2, "lost": 0}}

README_BASE_LINE = ("| C09 | Offset commit throttling | Unpublished. | - | "
                    "[Inventory](docs/blueprint.md#frozen-inventory) |")
TITLE = ("# C09: a consumer that made {tens} commits in 10 s on one partition, over the documented 2 per second, got no "
         "error and recorded no throttle time above zero; when it was stopped with `Close`, the last message it had "
         "processed was committed, with auto-commit on and off")


class Fail(Exception):
    pass


def expect(cond, name, why):
    if not cond:
        raise Fail(f"FAIL {name}: {why}")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------------------------------------------
# Numbers and units (plan 3.4)
# ---------------------------------------------------------------------------------------------------------------

def one_decimal(value):
    return str(value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def seconds(microseconds):
    return one_decimal(Decimal(microseconds) / Decimal(1000000))


def millis(microseconds):
    return one_decimal(Decimal(microseconds) / Decimal(1000))


def average(successful, span_microseconds):
    return one_decimal(Decimal(successful) * Decimal(1000000) / Decimal(span_microseconds))


def utc(epoch):
    return datetime.fromtimestamp(epoch, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def span(values):
    low, high = min(values, key=Decimal), max(values, key=Decimal)
    return str(low) if Decimal(low) == Decimal(high) else f"{low} to {high}"


def one_of(values):
    """'84 or 85' for the set of values."""
    distinct = [str(v) for v in sorted(set(values))]
    return distinct[0] if len(distinct) == 1 else ", ".join(distinct[:-1]) + " or " + distinct[-1]


# ---------------------------------------------------------------------------------------------------------------
# Inputs (R1)
# ---------------------------------------------------------------------------------------------------------------

def read_pinned(directory, name, pin):
    path = pathlib.Path(directory) / name
    expect(path.is_file(), "R1", f"missing input {name}")
    data = path.read_bytes()
    expect(sha256(data) == pin, "R1", f"{name} hash {sha256(data)} differs from its pin")
    return data


def zip_files(data):
    z = zipfile.ZipFile(io.BytesIO(data))
    return {n: z.read(n) for n in z.namelist() if not n.endswith("/")}


def git_show(commit, path):
    return subprocess.run(["git", "show", f"{commit}:{path}"], cwd=ROOT, capture_output=True, check=True).stdout


def log_lines(data):
    return re.sub(r"\x1b\[[0-9;]*m", "", data.decode("utf-8")).split("\n")


def check_job_log(key, lines):
    at = lambda n: lines[n - 1].rstrip() if n <= len(lines) else ""
    head, capacity, region, sku = ENV_LINES[key]
    expect("module.eventhubs.azurerm_eventhub_namespace.this[0" in at(head) and "will be created" in at(head), "R1", f"{key} line {head}")
    expect(re.search(r"capacity\s+= 1$", at(capacity)), "R1", f"{key} line {capacity} capacity")
    expect(re.search(r'location\s+= "uksouth"$', at(region)), "R1", f"{key} line {region} region")
    expect(re.search(r'sku\s+= "Premium"$', at(sku)), "R1", f"{key} line {sku} sku")
    line = FORMAT_LINES[key]
    expect(re.search(r'log_analytics_destination_type\s+= "Dedicated"$', at(line)), "R1", f"{key} line {line} log format")
    for number, token in CLEANUP_LINES[key]:
        expect(token in at(number), "R1", f"{key} line {number} {token}")


def version_rule():
    """offset_commit_version of infra/scripts/phase/commit_version.py at the run head."""
    scope = {"__name__": "commit_version_at_run_head"}
    exec(compile(git_show(HEAD, VERSION_RULE_PATH).decode("utf-8"), VERSION_RULE_PATH, "exec"), scope)
    return scope["offset_commit_version"]


def archive_tools():
    """archive.py and archive_pack.py with the script they load, as the run head holds them."""
    packed = subprocess.run(["git", "archive", HEAD, "infra/scripts"], cwd=ROOT, capture_output=True, check=True).stdout
    with tempfile.TemporaryDirectory() as d:
        tarfile.open(fileobj=io.BytesIO(packed)).extractall(d, filter="data")
        tools = []
        for name in ("archive", "archive_pack"):
            spec = importlib.util.spec_from_file_location(f"c09_{name}", pathlib.Path(d) / f"infra/scripts/phase/{name}.py")
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            tools.append(module)
    return tools


def expected_context(config, candidate, pods):
    """The run context of one phase, taken from the candidate and the member pods and not from the archive."""
    images = {re.sub(r"^.*?://", "", p["image_id"]) for p in pods.values()}
    expect(len(images) == 1, "R2", f"{config} members ran {len(images)} images")
    enrichment = images.pop()
    registry = enrichment.split("/")[0]
    digests = candidate["image_digests"]
    return {"github_run_id": str(RUN_NUM), "github_run_attempt": 1, "run_id": RUN_ID, "phase": config,
            "source_commit": HEAD, "scenario_id": "C09", "configuration_id": config, "run_kind": "scientific",
            "purpose": "scientific", "scientific_admissible": True,
            "images": {"enrichment": enrichment, "probe": None,
                       "loadgen": f"{registry}/parchwell/loadgen@{digests['loadgen']}",
                       "verifier": f"{registry}/parchwell/verifier@{digests['verifier']}"}}


def verify_archive(tools, context, manifest, receipt):
    """archive_pack.verify_pack over one phase's controls (docs/operations/archive-smoke.md).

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
    """(repeat, member) -> the pod facts of each consumer Job folder of one pods artifact."""
    out = {}
    for name in sorted(files):
        m = re.fullmatch(r"([^/]+-r(\d)-consumer-(subject|witness))/pods\.json", name)
        if not m:
            continue
        folder, member = m.group(1), m.group(3)
        # The workflow deletes the subject's pod, so its record is the one taken at the stop.
        pod_json = f"{folder}/pods.stop.json" if member == "subject" else name
        expect(pod_json in files, "R2", f"{folder} has no {pod_json}")
        pods = json.loads(files[pod_json])["items"]
        expect(len(pods) == 1, "R2", f"{folder} holds {len(pods)} pods")
        status = pods[0]["status"]
        expect(len(status["containerStatuses"]) == 1, "R2", f"{folder} container count")
        ended = status["containerStatuses"][0]["state"].get("terminated") or {}
        logs = [n for n in files if n.startswith(folder + "/") and n.endswith(".log")]
        expect(logs, "R2", f"{folder} has no log")
        entry = {"uid": pods[0]["metadata"]["uid"], "node": pods[0]["spec"].get("nodeName"), "phase": status["phase"],
                 "reason": ended.get("reason"), "exit_code": ended.get("exitCode"),
                 "restarts": status["containerStatuses"][0]["restartCount"], "pod_json": pod_json, "logs": logs,
                 "image_id": status["containerStatuses"][0]["imageID"],
                 "log_texts": [files[n].decode("utf-8", "replace") for n in logs], "stop_uid": None, "pod_stop": None}
        if member == "subject":
            entry["pod_stop"] = f"{folder}/pod-stop.json"
            entry["stop_uid"] = json.loads(files[entry["pod_stop"]])["pod_uid"]
        out[int(m.group(2)), member] = entry
    return out


def load_bundle(directory):
    raw = {key: read_pinned(directory, name, pin) for key, (name, pin, _) in INPUT_FILES.items()}
    for path, pin in SCENARIO_FILES.items():
        expect(sha256(git_show(HEAD, path)) == pin, "R1", f"{path} at the run head")
    b = {"candidates": {}, "pods": {}, "archives": {}, "mutation": {}, "logs": {}}
    tools = archive_tools()
    for config in CONFIGS:
        key = config.lower()
        b["candidates"][config] = json.loads(zip_files(raw[key + "cand"])["candidate.json"])
        b["pods"][config] = pods_view(zip_files(raw[key + "pods"]))
        archive = zip_files(raw[key + "arch"])
        manifest = json.loads(archive["archive-manifest.json"])
        b["archives"][config] = {"complete": manifest["archive_complete"], "gaps": manifest["gaps"],
                                 "objects": len(manifest["objects"]),
                                 "manifest_sha256": sha256(archive["archive-manifest.json"]),
                                 "controls_complete": verify_archive(
                                     tools, expected_context(config, b["candidates"][config], b["pods"][config]),
                                     archive["archive-manifest.json"], archive["archive-receipt.json"])}
    for name, (input_key, *_) in MUTATION.items():
        b["mutation"][name] = json.loads(zip_files(raw[input_key])["summary.json"])
    for key in ENV_LINES:
        check_job_log(key, log_lines(raw[key]))
    return b


# ---------------------------------------------------------------------------------------------------------------
# Validity (R2)
# ---------------------------------------------------------------------------------------------------------------

def validate(b, rule):
    cands = b["candidates"]
    expect(cands["C0"]["versions"] == cands["C1"]["versions"], "R2", "versions differ")
    expect(cands["C0"]["image_digests"] == cands["C1"]["image_digests"], "R2", "image digests differ")
    for config in CONFIGS:
        c = cands[config]
        header = {"status": "complete_valid", "gate": None, "reasons": [], "synthetic": True, "scenario_id": "C09",
                  "configuration_id": config, "run_id": RUN_ID, "source_commit": HEAD}
        for key, value in header.items():
            expect(c[key] == value, "R2", f"{config} {key} is {c[key]!r}")
        expect([r["repeat"] for r in c["repeats"]] == REPEATS, "R2", f"{config} repeats are not 1 to 5")
        for r in c["repeats"]:
            where = f"{config} repeat {r['repeat']}"
            expect(r["status"] == "complete_valid" and r["reasons"] == [], "R2", f"{where} is not complete_valid")
            expect(r["consumer"]["status"] == "complete_valid" and r["consumer"]["reasons"] == [], "R2",
                   f"{where} consumer is not complete_valid")
        for repeat in REPEATS:
            for member in MEMBERS:
                where = f"{config} repeat {repeat} {member}"
                pod = b["pods"][config].get((repeat, member))
                expect(pod is not None, "R2", f"{where} pod is missing")
                got = (pod["phase"], pod["reason"], pod["exit_code"], pod["restarts"])
                expect(got == ("Succeeded", "Completed", 0, 0), "R2", f"{where} pod ended {got}")
                if member == "subject":
                    expect(pod["uid"] == pod["stop_uid"], "R2", f"{where} pod UID differs from pod-stop.json")
                version = rule(pod["log_texts"])
                expect(version == USED_VERSION, "R2", f"{where} OffsetCommit version is {version}")
        archive = b["archives"][config]
        expect(archive["complete"] is True and archive["gaps"] == [], "R2", f"{config} archive is not complete")
        expect(archive["manifest_sha256"] == MANIFESTS[config], "R2", f"{config} manifest hash")
        expect(archive["objects"] == OBJECTS, "R2", f"{config} object count {archive['objects']}")
        expect(archive["controls_complete"] is True, "R2", f"{config} archive completion controls do not verify")
    for name, (_, run, commit, suite, numerator) in MUTATION.items():
        s = b["mutation"][name]
        want = {"run_id": str(run), "commit": commit, "suite": suite, "measurement_complete": True,
                "break_passed": True, "incomplete_reasons": [], "numerator": numerator, "denominator": DENOMINATOR}
        for key, value in want.items():
            expect(s[key] == value, "R2", f"{name} {key} is {s[key]!r}")


# ---------------------------------------------------------------------------------------------------------------
# Hypotheses, verdict and findings (R3, R4, R5)
# ---------------------------------------------------------------------------------------------------------------

def counted(candidate):
    return [r for r in candidate["repeats"] if r["status"] == "complete_valid"]


def h1(c1):
    repeats = counted(c1)
    if len(repeats) < 5:
        return "inconclusive"
    client = [r["consumer"]["c09"]["client"] for r in repeats]
    refused = [any(f["error_code"] == 89 for f in c["failed"]) for c in client]
    if all(c["throttle_time"]["state"] == "recorded" or x for c, x in zip(client, refused)):
        return "holds"
    if all(r["consumer"]["c09"]["rate"]["state"] == "above_limit" for r in repeats) and all(
            c["throttle_time"]["state"] == "none_recorded" and not x for c, x in zip(client, refused)):
        return "contradicted"
    return "inconclusive"


def last_commit_holds(candidate):
    repeats = counted(candidate)
    if len(repeats) < 5:
        return "inconclusive"
    entries = [e for r in repeats for e in r["consumer"]["c09"]["last_commit"]]
    return "holds" if all(e["processed_not_committed"] == 0 for e in entries) else "contradicted"


def outcomes(cands):
    return {H1: h1(cands["C1"]), H2: last_commit_holds(cands["C0"]), H3: last_commit_holds(cands["C1"])}


def verdict(hypotheses, cands):
    if all(v == "holds" for v in hypotheses.values()):
        return "confirmed"
    all_counted = all(len(counted(cands[c])) == 5 for c in CONFIGS)
    if all_counted and "contradicted" in hypotheses.values():
        return "contradicted"
    return None


def findings(cands):
    callbacks = [any(m["callback_rows"] >= 1 for m in r["consumer"]["c09"]["members"].values()) for r in counted(cands["C1"])]
    lost = [r["consumer"]["counts"]["committed_never_processed"] >= 1 for c in CONFIGS for r in counted(cands[c])]
    return {"automatic_commit": any(callbacks), "committed_never_processed": any(lost)}


# ---------------------------------------------------------------------------------------------------------------
# Outcome (R6)
# ---------------------------------------------------------------------------------------------------------------

def c1_rows(repeat):
    c09 = repeat["consumer"]["c09"]
    return [(member, p["partition"], p["calls"], p["successful"], p["max_successful_in_10_s"], p["span_microseconds"])
            for member in MEMBERS for p in c09["members"][member]["partitions"]]


def t2_row(repeat):
    c09 = repeat["consumer"]["c09"]
    row = [c09["rate"]["max_successful_in_10_s"], c09["client"]["duration_microseconds_median"],
           c09["client"]["duration_microseconds_max"]]
    for member in MEMBERS:
        m = c09["members"][member]
        row += [utc(m["statistics"]["last_report_time"]), m["statistics"]["offset_commit_requests_max"], m["explicit_rows"]]
    return tuple(row)


def t3_row(repeat):
    consumer = repeat["consumer"]
    entries = consumer["c09"]["last_commit"]
    expect(len(entries) == 1 and entries[0]["partition"] == 0, "R6", f"repeat {repeat['repeat']} last_commit entries")
    e = entries[0]
    members = consumer["c09"]["members"]
    return (e["highest_processed_offset"], e["highest_committed_offset"], e["processed_not_committed"],
            e["not_processed_by_subject"], consumer["subject_commit_entries_after_stop"], e["last_commit_microseconds"],
            e["successful_in_last_10_s"], consumer["reassignment"]["microseconds"],
            consumer["shutdown_margin"]["receipt_microseconds"], consumer["shutdown_margin"]["process_end_microseconds"],
            members["subject"]["callback_rows"], members["witness"]["callback_rows"], repeat["counts"]["reorder"])


def check_stated_values(config, repeat):
    """The values that plan section 1.1 states for every repeat."""
    where = f"{config} repeat {repeat['repeat']}"
    consumer = repeat["consumer"]
    counts = repeat["counts"]
    for key, value in {"ok": 1320, "loss": 0, "phantom": 0, "reported_failure": 0, "duplicate": 0}.items():
        expect(counts[key] == value, "R6", f"{where} {key}")
    for key, value in {"processed_once": 1320, "processed_again": 0, "committed_never_processed": 0}.items():
        expect(consumer["counts"][key] == value, "R6", f"{where} {key}")
    expect(consumer["consumer_errors"] == {"subject": 0, "witness": 0}, "R6", f"{where} consumer errors")
    expect(consumer["kill_count"] is None, "R6", f"{where} kill_count")
    expect(consumer["shutdown_margin"]["shutdown_outcome"] == "ok", "R6", f"{where} shutdown outcome")
    expect(consumer["partition_events"] == PARTITION_EVENTS, "R6", f"{where} partition events")
    broker = repeat["broker_count"]
    expect((broker["maximum"], broker["first_post_drain"], broker["lower_bound"]) == (2, 2, True), "R6", f"{where} broker count")
    if config == "C1":
        c09 = consumer["c09"]
        expect(c09["rate"]["state"] == "above_limit", "R6", f"{where} rate state")
        expect(c09["client"]["failed"] == [], "R6", f"{where} failed commits")
        expect(c09["client"]["throttle_time"] == {"state": "none_recorded", "max_ms": None}, "R6", f"{where} throttle time")


def check_outcome(b):
    cands = b["candidates"]
    for config in CONFIGS:
        for i, r in enumerate(cands[config]["repeats"]):
            check_stated_values(config, r)
            expect(t3_row(r) == T3[config][i], "R6", f"{config} repeat {i + 1} differs from table T3: {t3_row(r)}")
    for i, r in enumerate(cands["C1"]["repeats"]):
        expect(c1_rows(r) == T1[i + 1], "R6", f"C1 repeat {i + 1} differs from table T1")
        expect(t2_row(r) == T2[i + 1], "R6", f"C1 repeat {i + 1} differs from table T2")
    hypotheses = outcomes(cands)
    expect(hypotheses == {H1: "contradicted", H2: "holds", H3: "holds"}, "R6", f"hypotheses are {hypotheses}")
    proposed = verdict(hypotheses, cands)
    expect(proposed == "contradicted", "R6", f"verdict is {proposed}")
    found = findings(cands)
    expect(not any(found.values()), "R6", f"findings are present: {found}")
    return {"hypotheses": hypotheses, "verdict": proposed, "findings": found}


# ---------------------------------------------------------------------------------------------------------------
# README (R7)
# ---------------------------------------------------------------------------------------------------------------

def readme_line(text):
    lines = [line for line in text.split("\n") if line.startswith("| C09 |")]
    expect(len(lines) == 1, "R7", f"README.md holds {len(lines)} C09 lines")
    return lines[0]


def check_readme(base_text, working_text, new_row):
    old = readme_line(base_text)
    expect(old == README_BASE_LINE, "R7", "the C09 row at the base commit is not the Unpublished row")
    working = readme_line(working_text)
    expect(working in (old, new_row), "R7", "the working C09 row is neither the base row nor the new row")
    return working


def figures(b):
    repeats = b["candidates"]["C1"]["repeats"]
    partitions = [p for r in repeats for m in MEMBERS for p in r["consumer"]["c09"]["members"][m]["partitions"]]
    client = [r["consumer"]["c09"]["client"] for r in repeats]
    subjects = [r["consumer"]["c09"]["members"]["subject"] for r in repeats]
    witnesses = [r["consumer"]["c09"]["members"]["witness"] for r in repeats]
    return {
        "tens": one_of([r["consumer"]["c09"]["rate"]["max_successful_in_10_s"] for r in repeats]),
        "seconds": span([seconds(p["span_microseconds"]) for p in partitions]),
        "averages": span([average(p["successful"], p["span_microseconds"]) for p in partitions]),
        "longest": millis(max(c["duration_microseconds_max"] for c in client)),
        "longest_span": span([millis(c["duration_microseconds_max"]) for c in client]),
        "median_span": span([millis(c["duration_microseconds_median"]) for c in client]),
        "subject_requests": span([m["statistics"]["offset_commit_requests_max"] for m in subjects]),
        "subject_calls": span([m["explicit_rows"] for m in subjects]),
        "witness_calls": span([m["explicit_rows"] for m in witnesses]),
        "last_10": span([r["consumer"]["c09"]["last_commit"][0]["successful_in_last_10_s"] for r in repeats]),
        "backlog": span([r["consumer"]["c09"]["last_commit"][0]["not_processed_by_subject"]
                         for c in CONFIGS for r in b["candidates"][c]["repeats"]]),
    }


def render_row(f):
    return ("| C09 | Offset commit throttling | A consumer that committed after every message made "
            f"{f['tens']} successful commits in 10 s on one partition, in all five repeats; Microsoft documents a "
            "throttle at 2 calls per second. It got no error, and its client recorded no throttle time above zero, "
            f"which is not a measured zero. Each member committed on a partition for {f['seconds']} s, at "
            f"{f['averages']} successful commits per second on average. Microsoft names no interval, so a limit that "
            "acts over a longer time, or that allows a longer burst, is not excluded. When the consumer was stopped "
            "with `Close`, the last message it had processed was committed in all five repeats with auto-commit on "
            "and in all five with an explicit commit. Not tested: the 1 MB internal log size, asynchronous commits, a "
            "commit after every several messages, and a stop without `Close`. Load on two partitions; synthetic "
            f"workload. | contradicted | [Report]({MD_PATH}) |")


# ---------------------------------------------------------------------------------------------------------------
# results JSON (plan 3.2)
# ---------------------------------------------------------------------------------------------------------------

def inputs_list():
    out = []
    for key, (name, pin, artifact) in INPUT_FILES.items():
        if artifact:
            source = f"GET actions/artifacts/{artifact}/zip"
        else:
            job = next(j for j in JOBS.values() if j[2] == key)
            source = f"GET actions/jobs/{job[1]}/logs"
        out.append({"name": name, "source": source, "sha256": pin})
    return out


def per_repeat(b, fn):
    return {c: [fn(r, c) for r in b["candidates"][c]["repeats"]] for c in CONFIGS}


def build_publication(b, out):
    cands = b["candidates"]
    repeats = cands["C1"]["repeats"]
    commit_rate, client = [], []
    for r in repeats:
        c09 = r["consumer"]["c09"]
        partitions = [{"member": m, "partition": p["partition"], "calls": p["calls"], "successful": p["successful"],
                       "max_successful_in_10_s": p["max_successful_in_10_s"], "span_microseconds": p["span_microseconds"],
                       "average_successful_per_second": average(p["successful"], p["span_microseconds"])}
                      for m in MEMBERS for p in c09["members"][m]["partitions"]]
        commit_rate.append({"repeat": r["repeat"], "state": c09["rate"]["state"],
                            "max_successful_in_10_s": c09["rate"]["max_successful_in_10_s"],
                            "interval_seconds": 10, "partitions": partitions})
        reports = {m: {"last_report_utc": utc(c09["members"][m]["statistics"]["last_report_time"]),
                       "offset_commit_requests_max": c09["members"][m]["statistics"]["offset_commit_requests_max"],
                       "explicit_rows": c09["members"][m]["explicit_rows"]} for m in MEMBERS}
        entry = {"repeat": r["repeat"]}
        entry.update({k: c09["client"][k] for k in ("failed", "duration_microseconds_median",
                                                    "duration_microseconds_max", "throttle_time")})
        entry["last_reports"] = reports
        client.append(entry)

    rule = version_rule()
    validity = {}
    for config in CONFIGS:
        rows = []
        for r in cands[config]["repeats"]:
            members = {}
            for m in MEMBERS:
                pod = b["pods"][config][r["repeat"], m]
                members[m] = {"pod_json": pod["pod_json"], "logs": pod["logs"], "phase": pod["phase"],
                              "reason": pod["reason"], "exit_code": pod["exit_code"], "restart_count": pod["restarts"]}
                if pod["pod_stop"]:
                    members[m]["pod_stop_json"] = pod["pod_stop"]
            rows.append({"repeat": r["repeat"], "status": r["status"], "reasons": r["reasons"],
                         "consumer_status": r["consumer"]["status"], "consumer_reasons": r["consumer"]["reasons"],
                         "members": members})
        validity[config] = {"candidate_status": cands[config]["status"], "gate": cands[config]["gate"], "repeats": rows}

    mutation = {}
    for name, (input_key, run, commit, suite, numerator) in MUTATION.items():
        s = b["mutation"][name]
        mutation[name] = {"run": run, "commit": commit, "suite": s["suite"],
                          "measurement_complete": s["measurement_complete"], "break_passed": s["break_passed"],
                          "numerator": s["numerator"], "denominator": s["denominator"],
                          "summary_zip_sha256": INPUT_FILES[input_key][1]}
    mutation["full_suite"].update({"prove": "equivalent", "source": PROVE_URL})
    mutation["timeout_identities"] = [{"file": f, "line": line, "replacement": text} for f, line, text in TIMEOUTS]
    mutation["status_difference"] = STATUS_DIFFERENCE
    mutation["coverage_decision"] = APPROVAL_URL
    mutation["relevance_check"] = RELEVANCE

    def recorded(r, _):
        consumer = r["consumer"]
        members = consumer["c09"]["members"]
        return {"repeat": r["repeat"], "processed_again": consumer["counts"]["processed_again"],
                "consumer_errors": {m: {"count": consumer["consumer_errors"][m],
                                        "codes": members[m]["consumer_error_codes"]} for m in MEMBERS},
                "shutdown_margin": consumer["shutdown_margin"],
                "reassignment_microseconds": consumer["reassignment"]["microseconds"],
                "partition_events": consumer["partition_events"],
                "callback_rows": {m: members[m]["callback_rows"] for m in MEMBERS}}

    def finding(present, fn):
        return {"mode": "finding", "present": present, "per_repeat": per_repeat(b, fn)}

    return {
        "item": "C09",
        "workload": "synthetic",
        "run": {"workflow_run_id": RUN_NUM, "attempt": 1, "event": "workflow_dispatch", "ref": "main", "head_sha": HEAD,
                "created_at": "2026-12-29T16:36:09Z", "conclusion": "success", "run_id": RUN_ID},
        "expected_outcome": {"path": EXPECTED_PATH, "sha256": SCENARIO_FILES[EXPECTED_PATH]},
        "scenario_definition": {"path": SCENARIO_PATH, "sha256": SCENARIO_FILES[SCENARIO_PATH]},
        "profile": {"path": PROFILE_PATH, "sha256": SCENARIO_FILES[PROFILE_PATH]},
        "proposed_verdict": out["verdict"],
        "rule": RULE,
        "hypotheses": out["hypotheses"],
        "commit_rate": {"C1": commit_rate, "average_in_expected_outcome": False, "average_formula": AVERAGE_FORMULA},
        "client": {"C1": client},
        "offset_commit_version": {
            "C0": [{"repeat": i, "members": {m: rule(b["pods"]["C0"][i, m]["log_texts"]) for m in MEMBERS}} for i in REPEATS],
            "C1": [{"repeat": i, "members": {m: rule(b["pods"]["C1"][i, m]["log_texts"]) for m in MEMBERS}} for i in REPEATS],
            "method": VERSION_METHOD},
        "last_commit": per_repeat(b, lambda r, _: {
            "repeat": r["repeat"], "subject_commit_entries_after_stop": r["consumer"]["subject_commit_entries_after_stop"],
            "entries": r["consumer"]["c09"]["last_commit"]}),
        "recorded_only": {"per_repeat": per_repeat(b, recorded), "unfinished_commits_at_the_stop": 0},
        "findings": {
            "committed_never_processed": finding(out["findings"]["committed_never_processed"], lambda r, _: {
                "repeat": r["repeat"], "committed_never_processed": r["consumer"]["counts"]["committed_never_processed"]}),
            "automatic_commit": finding(out["findings"]["automatic_commit"], lambda r, c: {
                "repeat": r["repeat"],
                "callback_rows": {m: r["consumer"]["c09"]["members"][m]["callback_rows"] for m in MEMBERS},
                "judged": c == "C1"}),
        },
        "producer_counts": per_repeat(b, lambda r, _: {"repeat": r["repeat"], **r["counts"]}),
        "broker_connection_counts": per_repeat(b, lambda r, _: {"repeat": r["repeat"], **r["broker_count"]}),
        "validity": validity,
        "archives": {c: {"archive_complete": b["archives"][c]["complete"], "gaps": b["archives"][c]["gaps"],
                         "objects": b["archives"][c]["objects"],
                         "manifest_sha256": b["archives"][c]["manifest_sha256"]} for c in CONFIGS},
        "environment": {**ENVIRONMENT, "nodes": sorted({p["node"] for c in CONFIGS for p in b["pods"][c].values()})},
        "versions": cands["C0"]["versions"],
        "timings": {c: {**cands[c]["timings"], "job_window": {"job": JOBS[c][0], "start": JOBS[c][3], "end": JOBS[c][4]}}
                    for c in CONFIGS},
        "rehearsals": REHEARSALS,
        "mutation_acceptance": mutation,
        "not_tested": NOT_TESTED,
        "inputs": inputs_list(),
    }


def build_json(b, out):
    document = {"publication": build_publication(b, out), "candidates": b["candidates"]}
    return json.dumps(document, indent=2, ensure_ascii=True) + "\n"


# ---------------------------------------------------------------------------------------------------------------
# results report (plan 3.3)
# ---------------------------------------------------------------------------------------------------------------

def table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def yaml_block(expected, name):
    """The `question`, `holds_when`, `contradicted_when` and `otherwise` of one hypothesis, as expected.yaml folds them."""
    lines = expected.split("\n")
    start = next(i for i, line in enumerate(lines) if line == f"    {name}:")
    out, key = {}, None
    for line in lines[start + 1:]:
        if line.strip() and len(line) - len(line.lstrip()) <= 4:
            break
        m = re.fullmatch(r"      (\w+):(.*)", line)
        if m:
            key = m.group(1)
            rest = m.group(2).strip()
            out[key] = [] if rest == ">-" else [rest]
        elif key and line.strip():
            out[key].append(line.strip())
    return {k: " ".join(v) for k, v in out.items()}


def render_md(b, out, expected):
    f = figures(b)
    cands = b["candidates"]
    c1 = cands["C1"]["repeats"]
    seen_p0 = Decimal(T1[4][1][5])
    witness_16 = Decimal(T1[4][2][5])
    without = seconds(int(witness_16 - seen_p0))

    rate_rows, t2_rows = [], []
    for r in c1:
        c09 = r["consumer"]["c09"]
        for member, partition, calls, successful, most, micro in c1_rows(r):
            rate_rows.append((r["repeat"], member, partition, calls, successful, most, seconds(micro),
                              average(successful, micro)))
        t = t2_row(r)
        t2_rows.append((r["repeat"], t[0], millis(t[1]), millis(t[2]), t[3], f"{t[4]} of {t[5]}", t[6], f"{t[7]} of {t[8]}"))

    t3_rows, margin_rows, producer_rows, validity_rows, log_rows = [], [], [], [], []
    for config in CONFIGS:
        for r in cands[config]["repeats"]:
            row = t3_row(r)
            last = "-" if row[5] is None else millis(row[5])
            last10 = "-" if row[6] is None else row[6]
            t3_rows.append((f"{config} {r['repeat']}", row[0], row[1], row[2], row[3], row[4], last, last10))
            margin_rows.append((f"{config} {r['repeat']}", millis(row[8]), millis(row[9]), seconds(row[7])))
            counts, broker = r["counts"], r["broker_count"]
            producer_rows.append((f"{config} {r['repeat']}", counts["ok"], counts["loss"], counts["phantom"],
                                  counts["reported_failure"], counts["duplicate"], counts["reorder"],
                                  broker["maximum"], broker["first_post_drain"]))
            validity_rows.append((f"{config} {r['repeat']}", r["status"], r["consumer"]["status"], "none"))
            for member in MEMBERS:
                pod = b["pods"][config][r["repeat"], member]
                log_rows.append((f"{config} {r['repeat']}", member, "`" + pod["pod_json"].split("/")[-1] + "`",
                                 "<br>".join(f"`{name}`" for name in pod["logs"])))

    hypotheses = []
    for name, config, reads in (
            (H1, "C1", f"Rate state `above_limit` in all five repeats, with {f['tens']} successful commits in 10 s as the "
                       "largest number. Throttle time `none_recorded` in all five. No failed commit, so no error code 89."),
            (H2, "C0", "`processed_not_committed` is 0 for the one entry of each of the five repeats."),
            (H3, "C1", "`processed_not_committed` is 0 for the one entry of each of the five repeats.")):
        block = yaml_block(expected, name)
        hypotheses.append(f"""### {name} ({config}): `{out['hypotheses'][name]}`

- Question: {block['question']}
- Holds when: {block['holds_when']}
- Contradicted when: {block['contradicted_when']}
- Otherwise: {block['otherwise']}
- Read: {reads}""")

    artifacts = table(("Artifact", "SHA-256 of the ZIP"), [
        (f"[`{name}`]({RUN_URL}/artifacts/{artifact})", f"`{pin}`")
        for name, pin, artifact in list(INPUT_FILES.values())[:6]])
    jobs = "\n".join(f"- Job [`{name}`]({RUN_URL}/job/{job}), phase {phase}, {start} to {end}. Log SHA-256 "
                     f"`{INPUT_FILES[key][1]}`." for phase, (name, job, key, start, end) in JOBS.items())
    versions = cands["C0"]["versions"]
    nodes = ", ".join(f"`{n}`" for n in sorted({p["node"] for c in CONFIGS for p in b["pods"][c].values()}))
    timings = "\n".join(f"- {c}: worker started {cands[c]['timings']['worker_started_utc']}, judge completed "
                        f"{cands[c]['timings']['judge_completed_utc']}; job window {JOBS[c][3]} to {JOBS[c][4]}."
                        for c in CONFIGS)
    fast, full = MUTATION["run_verifier"], MUTATION["full_suite"]
    timeouts = "\n".join(f"- `{path}` line {line}, replacement `{text}`." for path, line, text in TIMEOUTS)
    reassignment = ", ".join(seconds(r["consumer"]["reassignment"]["microseconds"]) for r in cands["C0"]["repeats"])
    reassignment1 = ", ".join(seconds(r["consumer"]["reassignment"]["microseconds"]) for r in c1)

    parts = [
        TITLE.format(tens=f["tens"]),
        f"In run {RUN_NUM} on Event Hubs Premium, a consumer that committed after every message made {f['tens']} "
        "successful commits in 10 s on one partition in all five repeats, got no error, and recorded no throttle time "
        "above zero, although Microsoft documents that offset commits are throttled to 2 calls per second per "
        "partition, so the proposed verdict is `contradicted`. This is not a measured zero, and Microsoft names no "
        f"interval: each member committed on a partition for {f['seconds']} s, so a limit that acts over a longer "
        "time, or that allows a longer burst, is not excluded. When the consumer was stopped with `Close`, the last "
        "message it had processed was committed in all five repeats with auto-commit on and in all five with an "
        "explicit commit after each message; the load reached two partitions only and is synthetic.",
        f"Proposed verdict: `{out['verdict']}`.",
        "## In plain words",
        "An offset commit is the request with which a Kafka consumer records, on the service, how far it has read a "
        "partition, so that the next consumer of that partition starts from there.",
        "Auto-commit is the client setting that makes the client library send those commits by itself, every few "
        "seconds, instead of the program asking for each one.",
        "A throttle time is a number of milliseconds that the service puts in a response to say that it delayed the "
        "client because the client asked for too much.",
        "In this run, in C1, which committed after every message, no commit was refused, the client recorded no "
        f"throttle time above zero, and the commits were not held to 2 per second; the longest single commit took {f['longest']} ms, and the run does not show why.",
        "This is no advice to commit after every message. Microsoft's documented limit still stands as documented.",
        "## What was tested",
        "- C0, the baseline: auto-commit every 5000 ms of the offsets stored after processing.\n"
        "- C1: auto-commit off, and one synchronous commit after each message.\n"
        "- Each repeat runs two members of one consumer group. The subject is the member whose pod the workflow "
        "deletes. The witness stays and takes over the subject's partition.\n"
        "- Each repeat sends 1320 messages at 44 per second to partitions 0 and 16, one in each member's half. Each "
        "message takes 100 ms to process.\n"
        "- The workflow deletes the subject's pod 60 s after the start line, with a 30 s termination grace. The "
        "subject then calls `Close`.\n"
        "- The 900000 ms member window, the 30000 ms completion deadline and the 10 s interval of the rate rule are "
        "policy values of this project, not measurements.\n"
        f"- The hypotheses were approved ([approval]({EXPECTED_APPROVAL_URL})) after smoke "
        f"[52369573744]({REPO}/actions/runs/52369573744) had already gone over the limit without a visible throttle. A "
        "smoke gives no verdict, and no smoke value is a result here.",
        "## What Microsoft, librdkafka and Confluent.Kafka say",
        "- Microsoft: \"Offset commits are throttled to 2 calls/second per partition with a maximum internal log size "
        "of 1 MB\" (source 1). The page names no interval and does not say what the client sees.\n"
        "- Microsoft, on throttling in general: \"The delay length is returned in milliseconds as throttle_time_ms in "
        "the produce/fetch response.\" (source 1). It describes `throttle_time_ms` for produce and fetch responses. It "
        "does not say what a client sees for a commit.\n"
        "- librdkafka 2.16.0 reads the throttle time of an OffsetCommit response from version 3, and can use "
        "OffsetCommit versions 0 to 9 (source 2). It adds a throttle time to its statistic only when it is above 0 "
        "(source 3). It counts requests per type in `req` and reports broker throttling time in `throttle` (source 4).\n"
        "- librdkafka names error 89 `RD_KAFKA_RESP_ERR_THROTTLING_QUOTA_EXCEEDED` (source 5).\n"
        "- Confluent.Kafka 2.16.0: `Commit` of a consume result commits that message's offset plus 1, and `Close` "
        "commits offsets if auto-commit is enabled (source 6).",
        "## Results by repeat: the commit rate",
        "Every repeat of C1 has the rate state `above_limit`: some member had 21 or more successful commit calls for "
        "one partition within one interval of 10 s. The 10 s interval is this project's choice, because Microsoft "
        "names none.",
        table(("Repeat", "Member", "Partition", "Calls", "Successful", "Most successful in 10 s", "Seconds",
               "Average per second"), rate_rows),
        "\"Seconds\" is the time for which the member committed on that partition, from its first call to its last. "
        "\"Average per second\" is the successful calls divided by that time. It is an added figure: the expected "
        "outcome does not hold it, and the verdict does not use it.",
        f"In repeat 4 the witness's {seconds(int(witness_16))} s on partition 16 include the time it also worked on "
        f"partition 0 (inference: without the {seconds(int(seen_p0))} s of partition 0 it is {without} s, as in the "
        f"other repeats), so the average of {average(660, int(witness_16))} does not show slower commits.",
        "## What the client saw",
        table(("Repeat", "Most successful in 10 s", "Median call (ms)", "Longest call (ms)", "Subject's last report",
               "Subject's requests of commit calls", "Witness's last report", "Witness's requests of commit calls"), t2_rows),
        "- In C1 no commit failed, so there is no error code to report. For C0's automatic commits the published data "
        "count the callbacks and do not give their outcomes.\n"
        "- In C1 no report of either member held a throttle time above 0 for the group coordinator. The client records "
        "only values above 0, so this is not a measured zero.\n"
        "- The OffsetCommit version is 8 for every member of both configurations. It is derived, not read from a "
        "request: the broker offered versions 0 to 8 in every member's log, and the client supports up to 9, so it "
        "uses 8. At version 3 or later the client reads a throttle time from the response, so in C1 the service "
        "returned none above 0 for the calls that the reports cover. C0's throttle readings were not checked.\n"
        "- The table gives the time of each member's last statistics report. The throttle time does not cover later "
        f"calls. In C1 the subject's last report counts {f['subject_requests']} commit requests, and the subject made "
        f"{f['subject_calls']} commit calls, so the commits just before the stop are not covered. The witness's last "
        f"report counts as many requests as the witness made calls, {f['witness_calls']}.\n"
        "- A recorded throttle time would have come from the group coordinator, not necessarily from a commit.\n"
        f"- The median call of a repeat was {f['median_span']} ms. The longest call of a repeat was "
        f"{f['longest_span']} ms. The run does not show why. No duration counts as throttling on its own.",
        "## The last commit at the stop",
        table(("Repeat", "Highest processed offset", "Highest committed offset", "Processed, not committed",
               "Not processed by the subject", "Commit entries after the stop", "Last commit call (ms)",
               "Successful commits in the 10 s before the stop"), t3_rows),
        "All entries are for partition 0, which the subject held at the stop. A committed offset is the offset of the "
        "next message to read, so it is one above the highest processed offset when nothing is left.",
        "- C0: `Close` made one commit entry after the stop in each repeat, and nothing processed was left "
        "uncommitted.\n"
        "- C1: the explicit commit of the last message was in place, and no commit entry followed the stop. The "
        f"subject had {f['last_10']} successful commits in the 10 s before the stop, so the last commit was made while "
        "the subject was over the limit.\n"
        f"- The subject still had {f['backlog']} messages of its partition left at the stop.",
        "## Hypotheses",
        "The rules are quoted from `scenarios/C09/expected.yaml`. H1 is contradicted. H2 and H3 hold beside the "
        "verdict.",
        "\n\n".join(hypotheses),
        "## Recorded only and findings",
        "- `automatic_commit`: none. No member of C1 wrote a callback commit row.\n"
        "- `committed_never_processed`: none.\n"
        "- Unfinished commits at the stop: 0.\n"
        "- Messages processed again: 0.\n"
        "- Consumer errors: 0, for both members in every repeat.\n"
        f"- Reassignment time in seconds, repeats 1 to 5: C0 {reassignment}; C1 {reassignment1}.",
        "The table gives both shutdown margins: the time from the subject's stop observation to its stop receipt, and "
        "to the end of its process. Both are read against the 30 s grace. The shutdown outcome was `ok` in every "
        "repeat. The process end margin compares two clocks, one of them in whole seconds, so it can be negative.",
        table(("Repeat", "Receipt margin (ms)", "Process end margin (ms)", "Reassignment (s)"), margin_rows),
        "## Producer side and broker connections",
        table(("Repeat", "ok", "loss", "phantom", "reported_failure", "duplicate", "reorder", "Broker count maximum",
               "Broker count first after drain"), producer_rows),
        "The broker count is the number of brokers that a librdkafka statistics report of the load generator's "
        "producer shows with source `learned`, `configured` or `logical` and state `UP`: the largest over all "
        "reports, and the count in the first report after the drain. It is a lower bound, because a connection opened "
        "and closed between reports may be unseen (check 28 in `docs/operations/verifier-contract.md`).",
        "## Run validity and evidence",
        "Every candidate is `complete_valid`, with no gate and no reasons, and every repeat counts.",
        table(("Repeat", "Status", "Consumer status", "Reasons"), validity_rows),
        "All 20 member pods ended with phase `Succeeded`, reason `Completed`, exit code 0 and 0 restarts. The paths "
        "below are inside the pods artifact of the configuration.",
        table(("Repeat", "Member", "Pod JSON", "Log"), log_rows),
        "The subject's record is in `pods.stop.json`, because the workflow deleted its pod. Its `pods.json` is empty "
        "and its collection records the gap `no_pods`. Its log comes from the stream. This is how a stop scenario is "
        "collected, and it is no gap in the archive.",
        f"The artifacts expire at {ARTIFACT_EXPIRY}.",
        artifacts,
        jobs,
        f"- Both archives are complete, with no gaps and {OBJECTS} objects each. Manifest SHA-256: C0 "
        f"`{MANIFESTS['C0']}`, C1 `{MANIFESTS['C1']}`.\n"
        "- `archive_pack.verify_pack` reports the controls of each archive complete. The completion marker was rebuilt "
        "from the manifest and the receipt, not downloaded from storage, and its SHA-256 equals the one that the "
        "receipt records. This does not read the archived objects again.\n"
        f"- Rehearsals: [52366232496]({REPO}/actions/runs/52366232496) passed on the smoke's commit before the smoke, "
        f"and [52556923501]({REPO}/actions/runs/52556923501) passed on this run's commit before this run. A rehearsal "
        "is never evidence about C09.\n"
        "- Both jobs applied the `Dedicated` log format, destroyed 40 resources, and the last job stopped the cluster.",
        "## Environment, versions and mutation acceptance",
        f"- Event Hubs namespace: {ENVIRONMENT['namespace_sku']} tier, {ENVIRONMENT['processing_units']} processing "
        f"unit, region `{ENVIRONMENT['region']}`.\n"
        f"- Node size: `{ENVIRONMENT['node_size']}`, inferred from `infra/cluster/aks.tf` (the workload pool) at the "
        f"run head; the run did not capture it. Member pods ran on {nodes}.\n"
        f"- Confluent.Kafka {versions['confluent_kafka']}, librdkafka {versions['librdkafka']}, .NET "
        f"{versions['dotnet']}, verifier {versions['verifier']}, workload generator {versions['workload_generator']}.\n"
        + timings,
        f"The fast mutation run [{fast[1]}]({REPO}/actions/runs/{fast[1]}) on commit `{fast[2]}` passed with "
        f"{fast[4]} of {DENOMINATOR}. It measured the verifier that judged C09. The full run "
        f"[{full[1]}]({REPO}/actions/runs/{full[1]}) on commit `{full[2]}` passed with {full[4]} of {DENOMINATOR}. "
        "The mutation inputs of the two commits differ only by the H02 changes of pull request 1113. The code that judges a repeat and a phase "
        "(`VerifyRun` and `Judge`) did not change between the run's commit and the full run's commit. The control "
        f"session's check of the full run reports `equivalent` with 0 lost kills ([record]({PROVE_URL})).",
        "Both runs hold these five Timeout mutants, which are outside that proof:",
        timeouts,
        f"One mutant that both runs hold has a different status: `{STATUS_DIFFERENCE['file']}` lines 229 to 230, "
        "`Logical mutation`, is `Timeout` in the fast run and `Survived` in the full run. The file is equal at both "
        "commits. The fast run counted the Timeout as a detection, and the full run did not detect the mutant.",
        "The mutation runbook asks for the fast and the full run on one commit. Hari accepted these two runs as an "
        f"exception to steps 1 and 5 of that check, for this publication only ([approval]({APPROVAL_URL}), question "
        "2, answer A).",
        "## Not tested",
        "\n".join(f"- {item}" for item in NOT_TESTED),
        "The C18 report lists the shutdown commit with auto-commit off as not tested, and this run tests it, with "
        "`Close`.",
        "## Sources",
        "1. Microsoft, [Apache Kafka troubleshooting guide for Event Hubs]"
        "(https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-troubleshooting-guide), read 2026-12-29.\n"
        "2. librdkafka v2.16.0 [src/rdkafka_request.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_request.c), "
        "lines 1713, 1714, 1818 and 1819.\n"
        "3. librdkafka v2.16.0 [src/rdkafka_op.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_op.c), "
        "lines 1027 to 1031, and [src/rdkafka_buf.h](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_buf.h), "
        "lines 833 to 840.\n"
        "4. librdkafka v2.16.0 [STATISTICS.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md), "
        "lines 106 and 115.\n"
        "5. librdkafka v2.16.0 [src/rdkafka.h](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka.h), line 623.\n"
        "6. Confluent.Kafka v2.16.0 [IConsumer.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/IConsumer.cs), "
        "lines 448, 449 and 670.\n"
        f"7. `scenarios/C09/expected.yaml` at `{HEAD}`; docs/adr/ADR-022.md, Amendment 4.",
    ]
    return "\n\n".join(parts) + "\n"


# ---------------------------------------------------------------------------------------------------------------
# Self-test (plan section 6)
# ---------------------------------------------------------------------------------------------------------------

LOG = ("x#consumer-1| [thrd:GroupCoordinator]: GroupCoordinator/0:   ApiKey OffsetCommit (8) Versions 0..8\n")


def synthetic_bundle():
    """A bundle that holds this run's typed values (tables T1 to T3 and plan section 1.1)."""
    b = {"candidates": {}, "pods": {}, "archives": {}, "mutation": {}}
    for config in CONFIGS:
        repeats = []
        for i in REPEATS:
            t3 = T3[config][i - 1]
            members = {m: {"explicit_rows": 0, "callback_rows": t3[10] if m == "subject" else t3[11],
                           "consumer_error_codes": [], "partitions": [],
                           "statistics": {"last_report_time": 0, "offset_commit_requests_max": 0}} for m in MEMBERS}
            c09 = {"rate": None, "client": None, "members": members, "last_commit": [{
                "partition": 0, "highest_processed_offset": t3[0], "highest_committed_offset": t3[1],
                "processed_not_committed": t3[2], "not_processed_by_subject": t3[3],
                "last_commit_microseconds": t3[5], "successful_in_last_10_s": t3[6]}]}
            if config == "C1":
                t2 = T2[i]
                c09["rate"] = {"state": "above_limit", "max_successful_in_10_s": t2[0]}
                c09["client"] = {"failed": [], "duration_microseconds_median": t2[1], "duration_microseconds_max": t2[2],
                                 "throttle_time": {"state": "none_recorded", "max_ms": None}}
                for n, member in enumerate(MEMBERS):
                    report, requests, rows = t2[3 + 3 * n:6 + 3 * n]
                    epoch = int(datetime.strptime(report, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp())
                    members[member]["explicit_rows"] = rows
                    members[member]["statistics"] = {"last_report_time": epoch, "offset_commit_requests_max": requests}
                for member, partition, calls, successful, most, micro in T1[i]:
                    members[member]["partitions"].append({"partition": partition, "calls": calls, "successful": successful,
                                                          "max_successful_in_10_s": most, "span_microseconds": micro})
            consumer = {"status": "complete_valid", "reasons": [], "kill_count": None,
                        "counts": {"processed_once": 1320, "processed_again": 0, "committed_never_processed": 0},
                        "reassignment": {"microseconds": t3[7]},
                        "shutdown_margin": {"shutdown_outcome": "ok", "receipt_microseconds": t3[8],
                                            "process_end_microseconds": t3[9]},
                        "consumer_errors": {"subject": 0, "witness": 0},
                        "partition_events": copy.deepcopy(PARTITION_EVENTS),
                        "subject_commit_entries_after_stop": t3[4], "c09": c09}
            repeats.append({"repeat": i, "status": "complete_valid", "reasons": [], "consumer": consumer,
                            "counts": {"ok": 1320, "loss": 0, "phantom": 0, "reported_failure": 0, "duplicate": 0,
                                       "reorder": t3[12]},
                            "broker_count": {"maximum": 2, "first_post_drain": 2, "lower_bound": True}})
        b["candidates"][config] = {"status": "complete_valid", "gate": None, "reasons": [], "synthetic": True,
                                   "scenario_id": "C09", "configuration_id": config, "run_id": RUN_ID,
                                   "source_commit": HEAD, "versions": {}, "image_digests": {}, "repeats": repeats}
        b["pods"][config] = {(i, m): {"phase": "Succeeded", "reason": "Completed", "exit_code": 0, "restarts": 0,
                                      "uid": "u", "stop_uid": "u" if m == "subject" else None, "log_texts": [LOG]}
                             for i in REPEATS for m in MEMBERS}
        b["archives"][config] = {"complete": True, "gaps": [], "manifest_sha256": MANIFESTS[config], "objects": OBJECTS,
                                 "controls_complete": True}
    for name, (_, run, commit, suite, numerator) in MUTATION.items():
        b["mutation"][name] = {"run_id": str(run), "commit": commit, "suite": suite, "measurement_complete": True,
                               "break_passed": True, "incomplete_reasons": [], "numerator": numerator,
                               "denominator": DENOMINATOR}
    return b


def self_test():
    checks = 0

    def check(name, ok):
        nonlocal checks
        expect(ok, "self-test", name)
        checks += 1

    def fails(name, fn, token=""):
        try:
            fn()
        except Fail as e:
            check(name, token in str(e))
        else:
            check(name + " (no failure)", False)

    rule = version_rule()
    base = synthetic_bundle()

    def changed(change):
        b = copy.deepcopy(base)
        change(b)
        return b

    def repeat(b, config, n):
        return b["candidates"][config]["repeats"][n - 1]

    # R1
    with tempfile.TemporaryDirectory() as d:
        path = pathlib.Path(d) / "in.bin"
        path.write_bytes(b"abc")
        pin = sha256(b"abc")
        check("R1 pinned file", read_pinned(d, "in.bin", pin) == b"abc")
        path.write_bytes(b"abd")
        fails("R1 changed byte", lambda: read_pinned(d, "in.bin", pin), "in.bin")
        path.unlink()
        fails("R1 missing file", lambda: read_pinned(d, "in.bin", pin), "in.bin")

    def job_log(capacity="1", destination="Dedicated"):
        lines = [""] * 5300
        head, cap, region, sku = ENV_LINES["probe"]
        lines[head - 1] = "  # module.eventhubs.azurerm_eventhub_namespace.this[0] will be created"
        lines[cap - 1] = f"      + capacity = {capacity}"
        lines[region - 1] = '      + location = "uksouth"'
        lines[sku - 1] = '      + sku = "Premium"'
        lines[FORMAT_LINES["probe"] - 1] = f'      + log_analytics_destination_type = "{destination}"'
        for number, token in CLEANUP_LINES["probe"]:
            lines[number - 1] = token
        return lines

    check("R1 job log", check_job_log("probe", job_log()) is None)
    fails("R1 capacity 2", lambda: check_job_log("probe", job_log(capacity="2")), "capacity")
    fails("R1 AzureDiagnostics", lambda: check_job_log("probe", job_log(destination="AzureDiagnostics")), "log format")

    # R2
    check("R2 this run", validate(base, rule) is None)

    def bad(name, change):
        fails("R2 " + name, lambda: validate(changed(change), rule), "R2")

    bad("status invalid", lambda b: repeat(b, "C1", 2).update(status="invalid"))
    bad("consumer incomplete", lambda b: repeat(b, "C1", 2)["consumer"].update(status="incomplete"))
    bad("four repeats", lambda b: b["candidates"]["C1"]["repeats"].pop())
    bad("subject exit 137", lambda b: b["pods"]["C1"][1, "subject"].update(exit_code=137))
    bad("witness restart", lambda b: b["pods"]["C1"][1, "witness"].update(restarts=1))
    bad("pod UID", lambda b: b["pods"]["C1"][1, "subject"].update(stop_uid="v"))
    bad("no version line", lambda b: b["pods"]["C0"][1, "witness"].update(log_texts=[""]))
    bad("two ranges", lambda b: b["pods"]["C0"][1, "witness"].update(log_texts=[LOG, LOG.replace("0..8", "0..7")]))
    bad("broker range 0 to 2", lambda b: b["pods"]["C0"][1, "witness"].update(log_texts=[LOG.replace("0..8", "0..2")]))
    bad("archive gap", lambda b: b["archives"]["C0"].update(gaps=["x"]))
    bad("archive incomplete", lambda b: b["archives"]["C0"].update(complete=False))
    bad("archive controls", lambda b: b["archives"]["C0"].update(controls_complete=False))
    bad("full break failed", lambda b: b["mutation"]["full_suite"].update(break_passed=False))
    bad("fast incomplete", lambda b: b["mutation"]["run_verifier"].update(measurement_complete=False))

    # R3 and R4
    def client(b, n):
        return repeat(b, "C1", n)["consumer"]["c09"]["client"]

    def recorded(b, ns):
        for n in ns:
            client(b, n)["throttle_time"] = {"state": "recorded", "max_ms": 1}

    def fail_commit(b, ns, code):
        for n in ns:
            client(b, n)["failed"] = [{"error_code": code, "count": 1}]

    def uncommitted(b, config, n):
        repeat(b, config, n)["consumer"]["c09"]["last_commit"][0]["processed_not_committed"] = 1

    def second_entry(b):
        entries = repeat(b, "C1", 3)["consumer"]["c09"]["last_commit"]
        entries.append(dict(entries[0], partition=1, processed_not_committed=1))

    def case(name, change, want, want_verdict):
        b = changed(change)
        got = outcomes(b["candidates"])
        check("R3 " + name, (got[H1], got[H2], got[H3]) == want)
        check("R4 " + name, verdict(got, b["candidates"]) == want_verdict)

    c, h, i = "contradicted", "holds", "inconclusive"
    case("this run", lambda b: None, (c, h, h), c)
    case("all recorded", lambda b: recorded(b, REPEATS), (h, h, h), "confirmed")
    case("all code 89", lambda b: fail_commit(b, REPEATS, 89), (h, h, h), "confirmed")
    case("one recorded", lambda b: recorded(b, [3]), (i, h, h), None)
    case("one code 89", lambda b: fail_commit(b, [3], 89), (i, h, h), None)
    case("one code 88", lambda b: fail_commit(b, [3], 88), (c, h, h), c)
    case("demand above limit", lambda b: repeat(b, "C1", 3)["consumer"]["c09"]["rate"].update(state="demand_above_limit"),
         (i, h, h), None)
    case("throttle unavailable", lambda b: client(b, 3)["throttle_time"].update(state="unavailable"), (i, h, h), None)
    case("C0 uncommitted", lambda b: uncommitted(b, "C0", 3), (c, c, h), c)
    case("C1 uncommitted", lambda b: uncommitted(b, "C1", 3), (c, h, c), c)
    case("C1 second entry", second_entry, (c, h, c), c)
    case("recorded and uncommitted", lambda b: (recorded(b, REPEATS), uncommitted(b, "C1", 3)), (h, h, c), c)
    case("C0 repeat not counted", lambda b: repeat(b, "C0", 2).update(status="incomplete"), (c, i, h), None)
    case("C1 repeat not counted", lambda b: repeat(b, "C1", 2).update(status="incomplete"), (i, h, i), None)

    # R5
    def rows(config, member, n):
        return lambda b: repeat(b, config, 1)["consumer"]["c09"]["members"][member].update(callback_rows=n)

    def never(n):
        return lambda b: repeat(b, "C0", 1)["consumer"]["counts"].update(committed_never_processed=n)

    for name, change, key, present in (
            ("witness callback 0", rows("C1", "witness", 0), "automatic_commit", False),
            ("witness callback 1", rows("C1", "witness", 1), "automatic_commit", True),
            ("never processed 0", never(0), "committed_never_processed", False),
            ("never processed 1", never(1), "committed_never_processed", True),
            ("C0 callback 12", rows("C0", "subject", 12), "automatic_commit", False)):
        check("R5 " + name, findings(changed(change)["candidates"])[key] is present)

    # R6
    check("R6 this run", check_outcome(base)["verdict"] == c)

    def most(n):
        return lambda b: repeat(b, "C1", 1)["consumer"]["c09"]["rate"].update(max_successful_in_10_s=n)

    def span16(n):
        return lambda b: repeat(b, "C1", 4)["consumer"]["c09"]["members"]["witness"]["partitions"][1].update(
            span_microseconds=n)

    check("R6 84", check_outcome(changed(most(84)))["verdict"] == c)
    for n in (83, 85):
        fails(f"R6 {n}", lambda: check_outcome(changed(most(n))), "R6")
    check("R6 span", check_outcome(changed(span16(102935384)))["verdict"] == c)
    for n in (102935383, 102935385):
        fails(f"R6 span {n}", lambda: check_outcome(changed(span16(n))), "R6")

    # R7
    new = render_row(figures(base))
    old_text = f"a\n{README_BASE_LINE}\nb\n"
    for name, text in (("no line", "a\nb\n"), ("two lines", old_text + README_BASE_LINE + "\n"),
                       ("one byte changed", old_text.replace("Unpublished.", "Unpublished!"))):
        fails("R7 base " + name, lambda: check_readme(text, old_text, new), "R7")
    check("R7 working base row", check_readme(old_text, old_text, new) == README_BASE_LINE)
    check("R7 working new row", check_readme(old_text, f"{new}\n", new) == new)
    fails("R7 working other", lambda: check_readme(old_text, "| C09 | other |\n", new), "R7")

    # 3.4
    for value, want in ((56547181, "56.5"), (102935384, "102.9"), (49999, "0.0"), (50000, "0.1")):
        check(f"seconds {value}", seconds(value) == want)
    for value, want in ((6640, "6.6"), (6650, "6.7"), (358708, "358.7")):
        check(f"millis {value}", millis(value) == want)
    check("average 660", average(660, 102935384) == "6.4")
    check("average 192", average(192, 22817310) == "8.4")
    check("difference", seconds(102935384 - 22817310) == "80.1")
    check("report time", utc(1798571793) == "2026-12-29T19:16:33Z")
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
        expect(args.inputs, "R1", "--inputs DIR is required")
        b = load_bundle(args.inputs)
        validate(b, version_rule())
        out = check_outcome(b)
        row = render_row(figures(b))
        working = (ROOT / "README.md").read_bytes().decode("utf-8")
        current = check_readme(git_show(BASE, "README.md").decode("utf-8"), working, row)
        expected = git_show(HEAD, EXPECTED_PATH).decode("utf-8")
        outputs = {JSON_PATH: build_json(b, out), MD_PATH: render_md(b, out, expected)}
        if args.check:
            bad = [p for p, text in outputs.items() if not (ROOT / p).is_file() or (ROOT / p).read_bytes() != text.encode("utf-8")]
            if current != row:
                bad.append("the README.md C09 row")
            print("FAIL check: differs: " + ", ".join(bad) if bad else "PASS check")
            return 1 if bad else 0
        outputs["README.md"] = working.replace(current, row)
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
