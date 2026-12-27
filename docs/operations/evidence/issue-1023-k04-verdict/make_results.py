#!/usr/bin/env python3
"""Writes the K04 evidence pack and proposed verdict for scenario.yml run 51993562432.

Run it with `python3 -I`. The inputs are the six artifact ZIPs and two job logs of the run and the summary ZIPs of
three C5 mutation runs, all downloaded to one directory outside the repository (INPUT_FILES names the files).

  make_results.py --inputs DIR           check everything, write results/K04/2026-12-26.json and .md and the
                                         README.md K04 row
  make_results.py --inputs DIR --check   re-render and require byte equality with the committed files
  make_results.py --self-test            check the rule predicates at, below and above each boundary

The specification is the k04-verdict plan, revision 2 (items/1023/plan-k04-verdict.md at
bf87a399b8f479d7ecf391f97716b158212157a3), with the two text fixes of its approval. Measured values are computed
here from the pinned inputs and the rules of scenarios/K04/expected.yaml. Typed values that --check does not guard
are listed in receipt.md. A failure prints `FAIL <check>: <reason>`, exits 1 and writes nothing. The generator
reads no network and holds no secret.
"""

import argparse
import copy
import hashlib
import io
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import zipfile
from decimal import Decimal, ROUND_HALF_UP

ROOT = pathlib.Path(__file__).resolve().parents[4]
REPO = "https://github.com/collaborationwithothers/eventhubs-kafka-dotnet"
ISSUE = f"{REPO}/issues/1023#issuecomment-"
RUN_NUM = 51993562432
RUN_URL = f"{REPO}/actions/runs/{RUN_NUM}"
RUN_ID = "k04-51993562432-1"
HEAD = "2ac3be69773487fec0fe02e56945d94a925bd5b4"
RUN_CREATED = "2026-12-26T18:58:57Z"
DATE = "2026-12-26"
JSON_PATH = f"results/K04/{DATE}.json"
MD_PATH = f"results/K04/{DATE}.md"
ARTIFACT_EXPIRY = "2027-03-26T18:58:58Z"
CONFIGS = ("C0", "C1")
TTL = {"C0": 1000, "C1": 0}
MEMBERS = ("subject", "witness")
REPEATS = [1, 2, 3, 4, 5]
EXPECTED_PATH = "scenarios/K04/expected.yaml"
SCENARIO_PATH = "scenarios/K04/scenario.yaml"
PROFILE_PATH = "scenarios/profiles/c01-consumer.yaml"
SCENARIO_FILES = {
    EXPECTED_PATH: "d73947de6e79b1770b9e472cb426efad294255b224a18abf4ff678a53c3087c6",
    SCENARIO_PATH: "1150a150e7d3a220c7e8b3f9a868d4101237368ac6830d0630133be74c687e9f",
    PROFILE_PATH: "d36530d2cf026b1c7519241f9d613878b9506e20eaecb0d54f36a2be0da67b02",
}
AKS_PATH, AKS_LINE = "infra/cluster/aks.tf", 44
AGENT_TEMPLATE = ("https://github.com/microsoft/Docker-Provider/blob/fc0b28972b825c17068f9db7d4e75ad843998471/"
                  "kubernetes/container-azm-ms-agentconfig.yaml")
NODE = "aks-workload-29100019-vmss000027"

# key: (file name, SHA-256, artifact ID)
INPUT_FILES = {
    "c0cand": ("k04-C0-candidate-51993562432-1.zip", "4c82c74cccf09c24d8eaf55305966b1ca4a9afb3f4f5d3403f964c0082cded4d", 17932353906),
    "c1cand": ("k04-C1-candidate-51993562432-1.zip", "4c1a6c98332fb31edfca2aac2d6c03ddedcb86e42ffba375b6ffe397799e2a9e", 17937297384),
    "c0arch": ("k04-C0-archive-51993562432-1.zip", "d3fcbec629665da366e879d07a3cdb03421345860e04ad1091c6fe7a3d2b18ad", 17934068162),
    "c1arch": ("k04-C1-archive-51993562432-1.zip", "2190fc30ff0a9fffa146626db0f8e08cb3026b3c0aae8d2e9e950ae485ddac09", 17938227997),
    "c0pods": ("k04-C0-pods-51993562432-1.zip", "b4dee3a2401a66c472860464058d235a447a90f4b697e19cd668349d96916879", 17933335993),
    "c1pods": ("k04-C1-pods-51993562432-1.zip", "efaceeb544c1cf26e2f1ed47937c73623404388dbacdc0b6d03868c896406f13", 17937268686),
    "probe": ("probe.log", "b3e9c75dcf6fc4d1d98a06071a11c314e84321e4f77f392b91c0184d3410d3a4", None),
    "full": ("full-C3.log", "99ddb30c3972e339d9d28dc2321d3d7c7e530cf5bf4e7daa49bf0c914f5597c4", None),
    "runv": ("c5-summary-51979255185-1.zip", "980358b9f637c822b8195959757a27191ca457cb90ae6250e5e1353fc434362a", 17926573705),
    "fast": ("c5-summary-52074046038-1.zip", "d460540ff75d9f8d12fa6f711322d78ba43e59596686cad4809b4b6a99ad7d66", 17964022215),
    "fullsuite": ("c5-summary-52079986856-1.zip", "f6a221358905f42e8b4ba7a3f2e75284b65e83bf8a95486b2bbe90a9fc890537", 17970651763),
}
# phase: (job name, job ID, log key, window start, window end, cleanup step number)
JOBS = {"C0": ("probe", 160757178199, "probe", "2026-12-26T19:19:03Z", "2026-12-26T20:36:00Z", 31),
        "C1": ("full-C3", 160794263580, "full", "2026-12-26T20:56:04Z", "2026-12-26T22:07:51Z", 34)}
# log key: line numbers of the namespace resource, capacity, region and SKU
ENV_LINES = {"probe": (1602, 1605, 1614, 1620), "full": (1410, 1413, 1422, 1428)}
# log key: (line number, token) that shows logging off, the destroy and, in the last job, the AKS stop
CLEANUP_LINES = {"probe": ((3759, "coredns query logging: key_absent=true restart_completed=true"),
                           (4992, "Destroy complete! Resources: 40 destroyed.")),
                 "full": ((4790, "coredns query logging: key_absent=true restart_completed=true"),
                          (4742, "Destroy complete! Resources: 40 destroyed."), (4843, "aks_stopped"))}

# run, commit, suite, numerator, denominator
MUTATION = {
    "run_verifier": ("runv", 51979255185, "ac5ce646f6de2e94b1922efc3482b472e637faf2", "fast", 13359, 16845),
    "latest_fast": ("fast", 52074046038, "78819d6ba450e1d67b5fc7804b46aa412be8091f", "fast", 13379, 16865),
    "full_suite": ("fullsuite", 52079986856, "78819d6ba450e1d67b5fc7804b46aa412be8091f", "full", 13379, 16865),
}
PROVE_URL = ISSUE + "8118299579"
COVERAGE_URL = ISSUE + "8114571240"
APPROVAL_RUN_URL = ISSUE + "8086745406"
MUTATION_RELEVANCE = {"reasons": [], "status": "not_applicable"}

# Plan section 1.1. S: attempts, reconnects, extra, resolutions, Event Hubs queries, queries_per_reconnect;
# W: attempts, reconnects, resolutions, Event Hubs queries; other queries S, W.
TABLE = {
    "C0": [(61, 41, 3, 62, 620, None, 23, 6, 24, 240, 80, 80), (59, 40, 2, 60, 600, None, 22, 5, 23, 230, 80, 80),
           (61, 41, 3, 62, 620, None, 23, 6, 24, 240, 80, 80), (57, 40, 0, 58, 580, "10.0", 22, 5, 23, 230, 80, 90),
           (60, 40, 3, 61, 610, None, 22, 5, 23, 230, 90, 80)],
    "C1": [(60, 40, 3, 61, 610, None, 24, 7, 25, 250, 80, 80), (63, 42, 4, 64, 640, None, 23, 6, 24, 240, 80, 80),
           (67, 46, 4, 68, 680, None, 17, 0, 18, 180, 90, 80), (68, 42, 9, 69, 690, None, 17, 0, 18, 180, 90, 80),
           (59, 41, 1, 60, 600, None, 22, 5, 23, 230, 80, 90)],
}
WITNESS_LOG = ("C0", 1, "witness", 285, "Disconnected: connection reset by peer", "after 462274ms in state UP")

README_BASE_LINE = "| K04 | DNS lookup and re-resolution | Unpublished. |"
TITLE = ("# K04: one resolution of the Event Hubs name cost {per} DNS queries, and a consumer that reconnected resolved it "
         "again with `broker.address.ttl` at 1000 and at 0")


class Fail(Exception):
    pass


def expect(cond, name, why):
    if not cond:
        raise Fail(f"FAIL {name}: {why}")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def ratio(top, bottom):
    return str((Decimal(top) / Decimal(bottom)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def span(values):
    low, high = min(values, key=Decimal), max(values, key=Decimal)
    return str(low) if low == high else f"{low} to {high}"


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


def check_environment(key, lines):
    head, capacity, region, sku = ENV_LINES[key]
    at = lambda n: lines[n - 1].rstrip() if n <= len(lines) else ""
    expect("module.eventhubs.azurerm_eventhub_namespace.this[0" in at(head) and "will be created" in at(head), "R1", f"{key} line {head}")
    expect(re.search(r"capacity\s+= 1$", at(capacity)), "R1", f"{key} line {capacity} capacity")
    expect(re.search(r'location\s+= "uksouth"$', at(region)), "R1", f"{key} line {region} region")
    expect(re.search(r'sku\s+= "Premium"$', at(sku)), "R1", f"{key} line {sku} sku")


def pods_view(files):
    """(repeat, member) -> the pod facts of each consumer Job folder of one pods artifact."""
    out = {}
    for name in sorted(files):
        m = re.fullmatch(r"([^/]+-r(\d)-consumer-(subject|witness))/pods\.json", name)
        if not m:
            continue
        folder = m.group(1)
        pods = json.loads(files[name])["items"]
        expect(len(pods) == 1, "R2", f"{folder} holds {len(pods)} pods")
        spec, status = pods[0]["spec"], pods[0]["status"]
        expect(len(spec["containers"]) == 1 and len(status["containerStatuses"]) == 1, "R2", f"{folder} container count")
        ended = status["containerStatuses"][0]["state"].get("terminated") or {}
        logs = [n for n in files if n.startswith(folder + "/") and n.endswith(".log")]
        expect(len(logs) == 1, "R2", f"{folder} log count")
        limits = spec["containers"][0]["resources"]["limits"]
        out[int(m.group(2)), m.group(3)] = {
            "uid": pods[0]["metadata"]["uid"], "node": spec.get("nodeName"), "phase": status["phase"],
            "reason": ended.get("reason"), "exit_code": ended.get("exitCode"),
            "restarts": status["containerStatuses"][0]["restartCount"], "cpu": limits.get("cpu"), "memory": limits.get("memory"),
            "pod_json": name, "log": logs[0], "log_bytes": len(files[logs[0]]),
            "log_text": files[logs[0]].decode("utf-8", "replace")}
    return out


def load_bundle(directory):
    raw = {key: read_pinned(directory, name, pin) for key, (name, pin, _) in INPUT_FILES.items()}
    for path, pin in SCENARIO_FILES.items():
        expect(sha256(git_show(HEAD, path)) == pin, "R1", f"{path} at the run head")
    aks = git_show(HEAD, AKS_PATH).decode("utf-8").split("\n")[AKS_LINE - 1]
    expect("workload" in aks and "Standard_D4ds_v5" in aks, "R1", f"{AKS_PATH} line {AKS_LINE}")

    b = {"cand": {}, "dns": {}, "pods": {}, "status": {}, "arch": {}, "mutation": {}, "logs": {}}
    for c in CONFIGS:
        low = c.lower()
        b["cand"][c] = json.loads(zip_files(raw[f"{low}cand"])["candidate.json"])
        files = zip_files(raw[f"{low}pods"])
        b["status"][c] = json.loads(files["phase-status.json"])
        b["dns"][c] = {r: json.loads(files[f"k04-dns/r{r}.json"]) for r in REPEATS}
        b["pods"][c] = pods_view(files)
        manifest = zip_files(raw[f"{low}arch"])["archive-manifest.json"]
        parsed = json.loads(manifest)
        b["arch"][c] = {"archive_complete": parsed["archive_complete"], "gaps": parsed["gaps"],
                        "objects": len(parsed["objects"]), "manifest_sha256": sha256(manifest)}
    for key in ("probe", "full"):
        b["logs"][key] = log_lines(raw[key])
        check_environment(key, b["logs"][key])
    for name, spec in MUTATION.items():
        b["mutation"][name] = json.loads(zip_files(raw[spec[0]])["summary.json"])
    return b


# ---------------------------------------------------------------------------------------------------------------
# Validity (R2)
# ---------------------------------------------------------------------------------------------------------------

def row_count(rows, cls, qtype=None):
    return sum(r["count"] for r in rows if r["class"] == cls and (qtype is None or r["type"] == qtype))


ARCHIVE_SHA = {"C0": "8b37ac65c538add163d950b9188c893a2bb8eeebbeb0d1e1cf3a389860898583",
               "C1": "b07341e3a32a4f3f61dc359adc5b1a55c6a92fa8dce8231efac51a7852ab56cf"}


def validate(b):
    for c in CONFIGS:
        d = b["cand"][c]
        head = (d["scenario_id"], d["configuration_id"], d["phase"], d["run_id"], d["source_commit"], d["synthetic"], d["status"], d["gate"])
        expect(head == ("K04", c, c, RUN_ID, HEAD, True, "complete_valid", None), "R2", f"{c} candidate header {head}")
        expect([r["repeat"] for r in d["repeats"]] == REPEATS, "R2", f"{c} repeat slots")
        for r in d["repeats"]:
            where = f"{c} repeat {r['repeat']}"
            expect((r["status"], r["consumer"]["status"]) == ("complete_valid",) * 2, "R2", f"{where} status")
            expect(r["reasons"] == [] and r["consumer"]["reasons"] == [], "R2", f"{where} reasons")
            evidence = b["dns"][c][r["repeat"]]
            expect(evidence["outcome"] == "counted", "R2", f"{where} k04-dns outcome {evidence['outcome']}")
            for mem in MEMBERS:
                k, e, pod = r["consumer"]["k04"][mem], evidence["members"][mem], b["pods"][c][r["repeat"], mem]
                dns, who = k["dns"], f"{where} {mem}"
                for field in ("rows", "distinct_search_names", "unparsed"):
                    expect(dns[field] == e[field], "R2", f"{who} DNS {field} differs from the workflow's evidence")
                expect(e["pod_uid"] == pod["uid"], "R2", f"{who} pod UID")
                expect(dns["resolutions"] == row_count(dns["rows"], "absolute", "A"), "R2", f"{who} resolutions against rows")
                expect(dns["event_hubs"] == row_count(dns["rows"], "absolute") + row_count(dns["rows"], "search"), "R2",
                       f"{who} event_hubs against rows")
        expect(sorted(b["pods"][c]) == [(r, m) for r in REPEATS for m in MEMBERS], "R2", f"{c} consumer pods")
        for (r, mem), p in b["pods"][c].items():
            got = (p["phase"], p["reason"], p["exit_code"], p["restarts"], p["cpu"], p["memory"], p["node"])
            expect(got == ("Succeeded", "Completed", 0, 0, "1500m", "4Gi", NODE), "R2", f"{c} repeat {r} {mem} pod {got}")
        dns_status = b["status"][c]["k04_dns"]
        got = (dns_status["confirmed"], dns_status["restart_completed"], dns_status["agent_config_present"])
        expect(got == (True, True, False), "R2", f"{c} k04_dns {got}")
        a = b["arch"][c]
        expect(a["archive_complete"] is True and a["gaps"] == [] and a["manifest_sha256"] == ARCHIVE_SHA[c], "R2", f"{c} archive")
    for key, wanted in CLEANUP_LINES.items():
        for no, token in wanted:
            lines = b["logs"][key]
            expect(no <= len(lines) and token in lines[no - 1], "R2", f"{key} line {no} does not hold {token!r}")
    for name, (_, run, commit, suite, numerator, denominator) in MUTATION.items():
        s = b["mutation"][name]
        got = (s["run_id"], s["commit"], s["suite"], s["measurement_complete"], s["break_passed"], s["incomplete_reasons"],
               s["numerator"], s["denominator"])
        expect(got == (str(run), commit, suite, True, True, [], numerator, denominator), "R2", f"mutation summary {name} {got}")


# ---------------------------------------------------------------------------------------------------------------
# Rules (R3, R4, R5)
# ---------------------------------------------------------------------------------------------------------------

def counted(repeats):
    return [r for r in repeats if r["status"] == "complete_valid"]


def h1(c0, c1):
    """H1 reads both members of both configurations. "Holds" first, then "contradicted"."""
    n0, n1 = counted(c0), counted(c1)
    members = [r["consumer"]["k04"][m] for r in n0 + n1 for m in MEMBERS]

    def holds(k):
        d, n = k["dns"], k["resolv_search_count"]
        return (k["resolv_ndots"] == 5 and d["unparsed"] == 0 and d["resolutions"] >= 1 and d["absolute_aaaa"] == d["absolute_a"]
                and d["distinct_search_names"] == n and d["search_a"] == d["search_aaaa"] == n * d["absolute_a"])

    def contradicts(k):
        d = k["dns"]
        return k["resolv_ndots"] == 5 and d["unparsed"] == 0 and d["resolutions"] >= 1 and d["distinct_search_names"] < k["resolv_search_count"]

    if len(n0) == 5 and len(n1) == 5 and all(holds(k) for k in members):
        return "holds"
    return "contradicted" if any(contradicts(k) for k in members) else "inconclusive"


def h2(repeats):
    """H2 reads the subject of one configuration."""
    subjects = [r["consumer"]["k04"]["subject"] for r in counted(repeats)]

    def measured(k):
        con = k["connections"]
        return con["final_report"] is True and con["reconnects"] >= 5 and k["dns"]["unparsed"] == 0

    def holds(k):
        return (k["pauses"]["started"] == 5 and k["pauses"]["ended"] == 5 and measured(k)
                and k["dns"]["resolutions"] == k["connections"]["connects"] + 1)

    if len(subjects) == 5 and all(holds(k) for k in subjects):
        return "holds"
    hit = any(measured(k) and k["dns"]["resolutions"] <= k["connections"]["handles"] + 1 for k in subjects)
    return "contradicted" if hit else "inconclusive"


def verdict(r1, r20, r21, n0, n1):
    if n0 < 5 or n1 < 5:
        return None
    if (r1, r20, r21) == ("holds",) * 3:
        return "confirmed"
    return "contradicted" if "contradicted" in (r1, r20, r21) else None


def per_reconnect(k):
    con, dns = k["connections"], k["dns"]
    if con["connects"] != con["handles"] + con["reconnects"] or con["reconnects"] == 0:
        return None
    return ratio(dns["event_hubs"] * (dns["resolutions"] - con["handles"] - 1), dns["resolutions"] * con["reconnects"])


def per_repeated_attempt(k):
    """Q1 (A). Not in the expected outcome and not part of the verdict."""
    con, dns = k["connections"], k["dns"]
    return ratio(dns["event_hubs"] * (dns["resolutions"] - con["handles"] - 1), dns["resolutions"] * (con["connects"] - con["handles"]))


def extra(k):
    con = k["connections"]
    return con["connects"] - con["handles"] - con["reconnects"]


# ---------------------------------------------------------------------------------------------------------------
# Outcome (R6) and README (R7)
# ---------------------------------------------------------------------------------------------------------------

def evaluate(b):
    reps = {c: b["cand"][c]["repeats"] for c in CONFIGS}
    r1, r20, r21 = h1(reps["C0"], reps["C1"]), h2(reps["C0"]), h2(reps["C1"])
    prop = verdict(r1, r20, r21, len(counted(reps["C0"])), len(counted(reps["C1"])))
    return {"h1": r1, "h2_c0": r20, "h2_c1": r21, "verdict": prop}


def check_outcome(b):
    """The table of plan 1.1 and each statement the report repeats. The report's literal text assumes all of it."""
    for c in CONFIGS:
        for r, want in zip(b["cand"][c]["repeats"], TABLE[c]):
            s, w = r["consumer"]["k04"]["subject"], r["consumer"]["k04"]["witness"]
            got = (s["connections"]["connects"], s["connections"]["reconnects"], extra(s), s["dns"]["resolutions"],
                   s["dns"]["event_hubs"], per_reconnect(s), w["connections"]["connects"], w["connections"]["reconnects"],
                   w["dns"]["resolutions"], w["dns"]["event_hubs"], s["dns"]["other"], w["dns"]["other"])
            expect(got == want, "R6", f"{c} repeat {r['repeat']} {got} differs from the plan's table {want}")
            expect(r["counts"] == {"ok": 600, "loss": 0, "phantom": 0, "reported_failure": 0, "duplicate": 0, "reorder": 0},
                   "R6", f"{c} repeat {r['repeat']} producer counts")
            cc = r["consumer"]["counts"]
            expect((cc["processed_once"], cc["processed_again"], cc["committed_never_processed"]) == (600, 0, 0), "R6",
                   f"{c} repeat {r['repeat']} consumer counts")
            bc = r["broker_count"]
            expect((bc["maximum"], bc["first_post_drain"], bc["lower_bound"]) == (16, 16, True), "R6", f"{c} repeat {r['repeat']} broker count")
            for mem in MEMBERS:
                k, where = r["consumer"]["k04"][mem], f"{c} repeat {r['repeat']} {mem}"
                d, con = k["dns"], k["connections"]
                expect((k["resolv_ndots"], k["resolv_search_count"], k["resolv_nameserver_count"]) == (5, 4, 1), "R6", f"{where} resolver")
                expect((con["handles"], con["final_report"], d["unparsed"], d["distinct_search_names"]) == (17, True, 0, 4), "R6",
                       f"{where} accounting")
                expect(d["resolutions"] == con["connects"] + 1 and ratio(d["event_hubs"], d["resolutions"]) == "10.0", "R6",
                       f"{where} queries per resolution")
                expect(k["consumer_errors"]["rows"] == 0, "R6", f"{where} consumer errors")
                codes = {(x["class"], x["type"], x["rcode"]) for x in d["rows"] if x["class"] != "other"}
                expect(codes == {("absolute", "A", "NOERROR"), ("absolute", "AAAA", "NOERROR"),
                                 ("search", "A", "NXDOMAIN"), ("search", "AAAA", "NXDOMAIN")}, "R6", f"{where} response codes")
                pauses = 5 if mem == "subject" else 0
                expect((k["pauses"]["started"], k["pauses"]["ended"]) == (pauses, pauses), "R6", f"{where} pauses")
                if mem == "subject":
                    expect(per_repeated_attempt(k) == "10.0", "R6", f"{where} queries per repeated attempt")
        for (r, mem), p in b["pods"][c].items():
            if (c, r, mem) == WITNESS_LOG[:3]:
                expect(p["log_bytes"] == WITNESS_LOG[3] and all(t in p["log_text"] for t in WITNESS_LOG[4:]), "R6", f"{c} r{r} {mem} log")
            else:
                expect(p["log_bytes"] == 0, "R6", f"{c} r{r} {mem} log is not empty")
    expect(b["cand"]["C0"]["versions"] == b["cand"]["C1"]["versions"], "R6", "versions differ")
    expect(b["cand"]["C0"]["image_digests"] == b["cand"]["C1"]["image_digests"], "R6", "image digests differ")
    out = evaluate(b)
    expect(out == {"h1": "holds", "h2_c0": "holds", "h2_c1": "holds", "verdict": "confirmed"}, "R6", f"outcome {out}")
    return out


def readme_line(text):
    lines = [x for x in text.split("\n") if x.startswith("| K04 |")]
    expect(len(lines) == 1, "R7", f"README.md holds {len(lines)} K04 lines")
    return lines[0]


def check_readme(merge_base_text, base_text):
    line = readme_line(merge_base_text)
    expect(line == readme_line(base_text) and line.startswith(README_BASE_LINE), "R7", "the K04 row is not the Unpublished row of the base commit")
    return line


def figures(b):
    every = [r["consumer"]["k04"][m] for c in CONFIGS for r in b["cand"][c]["repeats"] for m in MEMBERS]
    subjects = [(c, r["repeat"], r["consumer"]["k04"]["subject"]) for c in CONFIGS for r in b["cand"][c]["repeats"]]
    k = every[0]
    defined = [(c, n, per_reconnect(s)) for c, n, s in subjects if per_reconnect(s) is not None]
    expect(len(defined) == 1, "R6", f"queries_per_reconnect is defined in {defined}")
    one = span([ratio(x["dns"]["event_hubs"], x["dns"]["resolutions"]) for x in every])
    return {
        "per": one.removesuffix(".0"), "members": len(every), "ndots": k["resolv_ndots"], "search": k["resolv_search_count"],
        "names": k["resolv_search_count"] + 1, "failed": 2 * k["resolv_search_count"],
        "per_attempt": span([per_repeated_attempt(s) for _, _, s in subjects]).removesuffix(".0"),
        "per_attempt_1": span([per_repeated_attempt(s) for _, _, s in subjects]),
        "defined": len(defined), "repeats": len(subjects), "defined_config": defined[0][0], "defined_repeat": defined[0][1],
        "defined_value": defined[0][2], "undefined": len(subjects) - len(defined),
        "extra": span([extra(s) for _, _, s in subjects if extra(s)]),
    }


WORDS = {9: "nine"}


def render_row(f):
    return ("| K04 | DNS lookup and re-resolution | "
            f"One resolution of the Event Hubs name cost {f['per']} DNS queries in each of {f['members']} consumer records: the pods had "
            f"`ndots:{f['ndots']}` and {f['search']} search domains, so the resolver asked for {f['names']} names, each as A and AAAA, and all "
            f"{f['failed']} search-domain queries returned `NXDOMAIN`. A consumer that reconnected resolved the name again with "
            "`broker.address.ttl` at 1000 (the default) and at 0: in all five repeats of each, there was one resolution for each "
            f"connection attempt and one more for the bootstrap connection. So each repeated connection attempt cost {f['per_attempt']} "
            "queries at both settings. The planned reconnects came from the client closing idle connections (`connections.max.idle.ms` "
            "10000, not the baseline 0) in five 20 s pauses, each planned to come more than 1000 ms after the last resolution; the run "
            "does not show the cause of every counted reconnect. A faster reconnect, where the cache could be used, was not tested, so "
            "the equal cost does not show that the setting has no effect. A reduced `ndots`, a trailing-dot name and an address change "
            "during a run were not tested. Five repeats each; synthetic workload. | confirmed | "
            f"[Report](results/K04/{DATE}.md) |")


# ---------------------------------------------------------------------------------------------------------------
# JSON (plan 3.2)
# ---------------------------------------------------------------------------------------------------------------

def build_json(b, out):
    reps = {c: b["cand"][c]["repeats"] for c in CONFIGS}

    def per(fn):
        return {c: [{"repeat": r["repeat"], **fn(c, r)} for r in reps[c]] for c in CONFIGS}

    def both(fn):
        return per(lambda c, r: {m: fn(r["consumer"]["k04"][m]) for m in MEMBERS})

    def subject(r):
        return r["consumer"]["k04"]["subject"]

    def member_validity(c, r, mem):
        p = b["pods"][c][r, mem]
        return {x: p[x] for x in ("pod_json", "log", "log_bytes", "phase", "reason", "exit_code")}

    def pinned(path):
        return {"path": path, "sha256": SCENARIO_FILES[path]}

    def mutation(name):
        key, run, commit, suite, numerator, denominator = MUTATION[name]
        return {"run": run, "commit": commit, "suite": suite, "measurement_complete": True, "break_passed": True,
                "numerator": numerator, "denominator": denominator, "summary_zip_sha256": INPUT_FILES[key][1]}

    publication = {
        "item": "K04", "workload": "synthetic",
        "run": {"workflow_run_id": RUN_NUM, "attempt": 1, "event": "workflow_dispatch", "ref": "main", "head_sha": HEAD,
                "created_at": RUN_CREATED, "conclusion": "success", "run_id": RUN_ID},
        "expected_outcome": pinned(EXPECTED_PATH),
        "scenario_definition": pinned(SCENARIO_PATH),
        "profile": pinned(PROFILE_PATH),
        "proposed_verdict": out["verdict"],
        "rule": "scenarios/K04/expected.yaml verdict.confirmed_when: H1 holds, and H2 holds in C0 and in C1.",
        "hypotheses": {"H1_search_domains_first": out["h1"], "H2_reconnect_resolves_again_ttl_1000": out["h2_c0"],
                       "H2_reconnect_resolves_again_ttl_0": out["h2_c1"]},
        "k04": both(lambda k: k),
        "queries_per_resolution": both(lambda k: ratio(k["dns"]["event_hubs"], k["dns"]["resolutions"])),
        "recorded_only": {
            "queries_per_reconnect": per(lambda c, r: {"reconnects": subject(r)["connections"]["reconnects"],
                                                       "event_hubs": subject(r)["dns"]["event_hubs"], "value": per_reconnect(subject(r))}),
            "witness_accounting": per(lambda c, r: (lambda w: {
                "connections": w["connections"], "resolutions": w["dns"]["resolutions"],
                "unexplained_resolutions": w["dns"]["resolutions"] - w["connections"]["connects"] - 1})(r["consumer"]["k04"]["witness"])),
            "other_queries": both(lambda k: k["dns"]["other"]),
            "consumer_errors": both(lambda k: k["consumer_errors"]),
            "processed_again": {c: [r["consumer"]["counts"]["processed_again"] for r in reps[c]] for c in CONFIGS},
        },
        "queries_per_repeated_attempt": {
            "in_expected_outcome": False,
            "formula": "dns.event_hubs / dns.resolutions * (dns.resolutions - connections.handles - 1) / (connections.connects - connections.handles)",
            **per(lambda c, r: {"repeated_attempts": subject(r)["connections"]["connects"] - subject(r)["connections"]["handles"],
                                "uncounted_attempts": extra(subject(r)), "value": per_repeated_attempt(subject(r))})},
        "committed_never_processed": {
            "mode": "finding", "present": False,
            "per_repeat": {c: [r["consumer"]["counts"]["committed_never_processed"] for r in reps[c]] for c in CONFIGS}},
        "validity": {c: {"candidate_status": b["cand"][c]["status"], "gate": b["cand"][c]["gate"], "repeats": [
            {"repeat": r["repeat"], "status": r["status"], "consumer_status": r["consumer"]["status"], "reasons": r["reasons"],
             "consumer_reasons": r["consumer"]["reasons"], "dns_outcome": b["dns"][c][r["repeat"]]["outcome"],
             "members": {m: member_validity(c, r["repeat"], m) for m in MEMBERS}} for r in reps[c]]} for c in CONFIGS},
        "producer_counts": per(lambda c, r: dict(r["counts"])),
        "broker_connection_counts": {**per(lambda c, r: {x: v for x, v in r["broker_count"].items() if x != "client_id"}),
                                     "consumer_members": "see k04 connections"},
        "dns_collection": {**{c: {x: b["status"][c]["k04_dns"][x] for x in ("confirmed", "restart_completed", "agent_config_present")}
                              for c in CONFIGS}, "logging_off_after_run": True},
        "archives": b["arch"],
        "environment": {"namespace_sku": "Premium", "processing_units": 1, "region": "uksouth", "node_size": "Standard_D4ds_v5",
                        "node_size_source": "inferred from infra/cluster/aks.tf line 44 (the workload pool) at the run head; not captured by the run",
                        "nodes": {c: sorted({p["node"] for p in b["pods"][c].values()}) for c in CONFIGS}},
        "versions": b["cand"]["C0"]["versions"],
        "timings": {c: {"candidate": b["cand"][c]["timings"],
                        "job": {"name": JOBS[c][0], "job_id": JOBS[c][1], "started": JOBS[c][3], "ended": JOBS[c][4]}} for c in CONFIGS},
        "rehearsals": [
            {"dispatch": "k04-dns-smoke.yml", "dispatch_run": 51834961946, "rehearsal_run": 51830735182,
             "commit": "1f7d6e965bf2f62570cc14ebb20e5f922bea759c"},
            {"dispatch": "scenario.yml", "dispatch_run": RUN_NUM, "rehearsal_run": 51991226361, "commit": HEAD}],
        "mutation_acceptance": {
            "run_verifier": mutation("run_verifier"), "latest_fast": mutation("latest_fast"),
            "full_suite": {**mutation("full_suite"), "prove": "equivalent", "source": PROVE_URL},
            "coverage_decision": COVERAGE_URL, "relevance_check": MUTATION_RELEVANCE},
        "inputs": [{"name": name, "source": input_source(key), "sha256": pin} for key, (name, pin, _) in INPUT_FILES.items()],
    }
    return json.dumps({"publication": publication, "candidates": b["cand"]}, indent=2, ensure_ascii=True) + "\n"


def input_source(key):
    name, _, artifact = INPUT_FILES[key]
    if artifact:
        return f"artifact {artifact}, {name[:-4]}"
    return next(f"job {job[1]} ({job[0]})" for job in JOBS.values() if job[2] == key)


# ---------------------------------------------------------------------------------------------------------------
# Report (plan 3.3)
# ---------------------------------------------------------------------------------------------------------------

def table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    return "\n".join(out + ["| " + " | ".join(str(x) for x in r) + " |" for r in rows])


def folded(text, parents, key):
    """One YAML value of expected.yaml as a single line: the key's own text and its more deeply indented lines."""
    lines, start = text.split("\n"), 0
    for name in (*parents, key):
        for i in range(start, len(lines)):
            if re.match(rf"\s*{re.escape(name)}:", lines[i]):
                start = i + 1
                break
        else:
            raise Fail(f"FAIL R1: expected.yaml holds no {name}")
    first = lines[start - 1]
    indent = len(first) - len(first.lstrip())
    parts = [first.split(":", 1)[1].strip().removeprefix(">-").strip()]
    for line in lines[start:]:
        if line.strip() and len(line) - len(line.lstrip()) <= indent:
            break
        parts.append(line.strip())
    return " ".join(p for p in parts if p)


def render_md(b, out, expected):
    f = figures(b)
    reps = {c: b["cand"][c]["repeats"] for c in CONFIGS}
    v = b["cand"]["C0"]["versions"]

    def results(c):
        rows = []
        for r in reps[c]:
            s, w = (r["consumer"]["k04"][m] for m in MEMBERS)
            pair = lambda fn: f"{fn(s)} / {fn(w)}"
            rows.append([r["repeat"], pair(lambda k: k["connections"]["connects"]), pair(lambda k: k["connections"]["reconnects"]),
                         extra(s), pair(lambda k: k["dns"]["resolutions"]), pair(lambda k: k["dns"]["event_hubs"]),
                         pair(lambda k: ratio(k["dns"]["event_hubs"], k["dns"]["resolutions"])),
                         per_reconnect(s) or "null", pair(lambda k: k["dns"]["other"])])
        return table(["Repeat", "Connection attempts (S / W)", "Reconnects counted (S / W)", "Uncounted attempts (S)",
                      "Resolutions (S / W)", "Event Hubs queries (S / W)", "Queries per resolution (S / W)",
                      "`queries_per_reconnect` (S)", "Other queries (S / W)"], rows)

    q1_rows = []
    for c in CONFIGS:
        for r in reps[c]:
            s = r["consumer"]["k04"]["subject"]
            q1_rows.append([c, r["repeat"], s["connections"]["reconnects"], s["connections"]["connects"] - s["connections"]["handles"],
                            extra(s), per_reconnect(s) or "null", per_repeated_attempt(s)])

    def read(c, mem, fn):
        return ", ".join(str(fn(r["consumer"]["k04"][mem])) for r in reps[c])

    def h2_read(c):
        return (f"Read for {c}: pauses started {read(c, 'subject', lambda k: k['pauses']['started'])}; ended "
                f"{read(c, 'subject', lambda k: k['pauses']['ended'])}; `final_report` true in all five; reconnects "
                f"{read(c, 'subject', lambda k: k['connections']['reconnects'])}; `dns.unparsed` "
                f"{read(c, 'subject', lambda k: k['dns']['unparsed'])}; resolutions "
                f"{read(c, 'subject', lambda k: k['dns']['resolutions'])}; connection attempts "
                f"{read(c, 'subject', lambda k: k['connections']['connects'])}.")

    validity = table(["Configuration", "Repeat", "Status", "Consumer status", "Reasons", "Consumer reasons", "DNS outcome"],
                     [[c, r["repeat"], r["status"], r["consumer"]["status"], "none", "none", b["dns"][c][r["repeat"]]["outcome"]]
                      for c in CONFIGS for r in reps[c]])
    pods = table(["Configuration", "Repeat", "Member", "Pod JSON", "Log", "Log bytes"],
                 [[c, r, m, f"`{p['pod_json']}`", f"`{p['log']}`", p["log_bytes"]] for c in CONFIGS for (r, m), p in sorted(b["pods"][c].items())])
    arts = "\n".join(f"- [{name[:-4]}]({RUN_URL}/artifacts/{art}), SHA-256 `{pin}`"
                     for key, (name, pin, art) in INPUT_FILES.items() if key in ("c0cand", "c1cand", "c0arch", "c1arch", "c0pods", "c1pods"))
    logs = "\n".join(f"- [{job[0]} job log]({RUN_URL}/job/{job[1]}) ({c}), SHA-256 `{INPUT_FILES[job[2]][1]}`" for c, job in JOBS.items())
    producer = table(["Configuration", "Repeat", "ok", "loss", "phantom", "reported_failure", "duplicate", "reorder",
                      "Broker connections (maximum)", "Broker connections (first after drain)"],
                     [[c, r["repeat"], *(r["counts"][x] for x in ("ok", "loss", "phantom", "reported_failure", "duplicate", "reorder")),
                       r["broker_count"]["maximum"], r["broker_count"]["first_post_drain"]] for c in CONFIGS for r in reps[c]])
    timings = table(["Configuration", "Job", "Job window (UTC)", "Worker started (UTC)", "Judge completed (UTC)", "Duration (s)"],
                    [[c, JOBS[c][0], f"{JOBS[c][3]} to {JOBS[c][4]}", b["cand"][c]["timings"]["worker_started_utc"],
                      b["cand"][c]["timings"]["judge_completed_utc"], f"{b['cand'][c]['timings']['duration_seconds']:.1f}"] for c in CONFIGS])
    archives = "\n".join(f"- {c}: `archive_complete` true, no gaps, {b['arch'][c]['objects']} objects, manifest SHA-256 "
                         f"`{b['arch'][c]['manifest_sha256']}`." for c in CONFIGS)

    def mutation_line(label, name):
        _, run, commit, suite, numerator, denominator = MUTATION[name]
        return (f"- {label}: run [{run}]({REPO}/actions/runs/{run}), `suite` `{suite}`, on `{commit}`. Its `summary.json` reports "
                f"`measurement_complete` true, `break_passed` true, no incomplete reasons and {numerator} of {denominator}.")

    q = lambda *keys: folded(expected, keys[:-1], keys[-1])
    others = sorted({r["consumer"]["k04"][m]["dns"]["other"] for c in CONFIGS for r in reps[c] for m in MEMBERS})
    witness = [r["consumer"]["k04"]["witness"]["connections"]["reconnects"] for c in CONFIGS for r in reps[c]]

    return f"""{TITLE.format(per=f['per'])}

In run {RUN_NUM} on Event Hubs Premium, each resolution of the Event Hubs name cost {f['per']} DNS queries under `ndots:{f['ndots']}` with {f['search']} search domains, and a consumer that reconnected resolved the name again with `broker.address.ttl` at 1000 and at 0 in all five repeats of each, so the proposed verdict is `{out['verdict']}`. Each repeated connection attempt cost {f['per_attempt']} queries at both settings; the approved figure per counted reconnect could be computed in only {f['defined']} of the {f['repeats']} repeats, because in the other {WORDS[f['undefined']]} the subject made more connection attempts than its first connections and counted reconnects explain. Every planned reconnect was set to come more than 1000 ms after the last resolution, so the equal cost does not show that the setting has no effect, and the workload is synthetic.

Proposed verdict: `{out['verdict']}`.

## In plain words

A search domain is a suffix that the resolver can add to a name before it asks a DNS server for it. `ndots` is a resolver option: a name with fewer dots than this is tried with each search domain before it is tried as written. Time to live, here `broker.address.ttl`, is how long the Kafka client keeps a resolved address before it resolves the name again.

Each repeat ran two consumers of one consumer group, a subject and a witness, while the cluster DNS server (CoreDNS) logged every query. The subject paused its own partitions several times, so its connections went idle, the client closed them and then connected again. The run counted the DNS queries each consumer sent.

The pods had `ndots:{f['ndots']}` and {f['search']} search domains. So one resolution of the Event Hubs name asked for {f['names']} names, each for an IPv4 address (A) and an IPv6 address (AAAA), which is {f['per']} queries. All {f['failed']} search-domain queries returned `NXDOMAIN`, which means that the name does not exist.

Inference from this run's counts: a reader's own cost per resolution is 2 times (the number of search domains plus one) queries, when every search-domain query fails.

## What was tested

- Two configurations. In C0 the subject had `broker.address.ttl` 1000, the default. In C1 it had 0. Nothing else differed. The witness kept the baseline in both.
- Members. The subject paused its own partitions. The witness never paused.
- Load, from `scenarios/profiles/c01-consumer.yaml`: 4 offered attempts per second for 150 s, so {reps['C0'][0]['counts']['ok']} delivered messages per repeat, with `ocr-finished` payloads of 150000 bytes (weight 99) and 900000 bytes (weight 1), and 1024 bytes for the other types; the consumer's processing delay was 200 ms. The workload is synthetic.
- Pauses: five pauses of 20 s, one every 60 s, by the subject.
- `connections.max.idle.ms` was 10000 for the subject in both configurations. The baseline is 0, which disables the idle close.
- Policy values, not measurements (`scenarios/K04/expected.yaml` `window_policy`): {q('assessment_rules', 'window_policy')}
- The reconnect cause was chosen from smoke run 51834961946, which is never published as a result.

## What Kubernetes, the resolver and librdkafka say

- P1, Kubernetes, [DNS for Services and Pods](https://github.com/kubernetes/website/blob/9ae9a382993e4ff3809b32d7882189455fd7ec24/content/en/docs/concepts/services-networking/dns-pod-service.md): "DNS queries may be expanded using the Pod's `/etc/resolv.conf`. kubelet configures this file for each Pod." Its example holds `options ndots:5`.
- P2, Linux man-pages 5.13, [resolv.conf(5)](https://github.com/mkerrisk/man-pages/blob/man-pages-5.13/man5/resolv.conf.5) lines 80 to 83: "Resolver queries having fewer than ndots dots (default is 1) in them will be attempted using each component of the search path in turn until a match is found." That the resolver in our image follows this page is inference: the image base is Ubuntu noble (`src/Parchwell.Enrichment/Parchwell.Enrichment.csproj` line 8 at `{HEAD}`).
- P3, librdkafka v2.16.0 [CONFIGURATION.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md) line 32: `broker.address.ttl`, default 1000, "How long to cache the broker address resolving results (milliseconds)." Line 35: `connections.max.idle.ms`, default 0, "Close broker connections after the specified time of inactivity. Disable with 0." The same line describes a heuristic for brokers on Azure when the property is left at its default. It does not apply here, because the baseline sets 0 explicitly (`src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` line 71 at `{HEAD}`).
- P4, librdkafka v2.16.0 [STATISTICS.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md) line 110: `connects` is "Number of connection attempts, including successful and failed, and name resolution failures." Line 111: `disconnects` is "Number of disconnects (triggered by broker, network, load-balancer, etc.)."
- P5, librdkafka v2.16.0 [rdkafka_broker.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_broker.c): lines 1198 to 1232, `rd_kafka_broker_resolve` drops the cached address once it is older than `broker.address.ttl` and then resolves the name. Lines 2376 to 2400, `rd_kafka_broker_connect` raises `connects`, and also drops the cached address when the broker's name changed since the last attempt. So a name can be resolved again because the cache expired or because the broker's name changed, and the second needs no expiry.

## Results by repeat

S is the subject and W the witness. A query belongs to a member when its client address in the CoreDNS log is that member's pod IP address. Event Hubs queries are those for the Event Hubs name, with or without a search domain. Other queries are for any other name.

### C0, `broker.address.ttl` {TTL['C0']}

{results('C0')}

### C1, `broker.address.ttl` {TTL['C1']}

{results('C1')}

- A reconnect is counted on one broker handle when a statistics report in state `UP` shows a higher `disconnects` counter than the `UP` report before it. Several between two reports count once, so the count is a lower bound. A disconnection alone is not a reconnect.
- Connection attempts, reconnects and `handles` all leave out the client's bootstrap handle, for which the client resolves the name once more. Resolutions equal connection attempts plus 1 only when every attempt resolved the name, which is what H2 tests; it held for every member in all ten repeats. `handles`, the number of other broker handles with at least one connection attempt, was 17 for every member.
- The planned reconnects came from the client's idle close during the pauses. The run does not show the cause of every counted reconnect, because the witness reconnected without a pause.

## Hypotheses

### H1, search domains first: `{out['h1']}`

Question: {q('H1_search_domains_first', 'question')}

Rule (`scenarios/K04/expected.yaml`): "{q('H1_search_domains_first', 'holds_when')}"

Read, over all {f['members']} member records: `resolv_ndots` {f['ndots']}, `dns.unparsed` 0, `distinct_search_names` {f['search']} and `resolv_search_count` {f['search']}, `absolute_aaaa` equal to `absolute_a`, and `search_a` and `search_aaaa` each {f['search']} times `absolute_a`.

The evidence is counts, not the order of the queries. That the search domains were asked first is inference: P2 says that the resolver tries the search path until a match is found, and every search-domain query was answered `NXDOMAIN` although the name itself resolved.

### H2 in C0, a reconnect resolves again at `broker.address.ttl` 1000: `{out['h2_c0']}`

Question: {q('H2_reconnect_resolves_again_ttl_1000', 'question')}

Rule: "{q('H2_reconnect_resolves_again_ttl_1000', 'holds_when')}"

{h2_read('C0')}

### H2 in C1, a reconnect resolves again at `broker.address.ttl` 0: `{out['h2_c1']}`

Question: {q('H2_reconnect_resolves_again_ttl_0', 'question')}

Rule: "{q('H2_reconnect_resolves_again_ttl_0', 'holds_when')}"

{h2_read('C1')}

Verdict rule: {q('verdict', 'confirmed_when')} So the proposed verdict is `{out['verdict']}`.

## Queries after a reconnect

{table(["Configuration", "Repeat", "Reconnects counted", "Repeated attempts", "Uncounted attempts", "`queries_per_reconnect`", "`queries_per_repeated_attempt`"], q1_rows)}

The approved expected outcome defines queries per reconnect only when every connection attempt is either a handle's first or a counted reconnect. That held in {f['defined']} of the {f['repeats']} repeats, {f['defined_config']} repeat {f['defined_repeat']}, where the figure is {f['defined_value']}. In the other nine, the subject made {f['extra']} more attempts than that. The run does not show whether those were failed attempts or reconnects that fell between two statistics reports, so the figure is null there and no value is put in its place.

This report adds one figure that the expected outcome does not hold: queries per repeated connection attempt. It is {f['per_attempt_1']} in all ten repeats. It is not independent evidence: it follows from the two rules above, 10 queries per resolution and one resolution per attempt. A reconnect that took one attempt therefore cost {f['per_attempt']} queries, at `broker.address.ttl` 1000 and at 0. The verdict does not use this figure.

## Recorded only

None of these enters the verdict.

- Witness accounting: resolutions less connection attempts less 1 is 0 in all ten repeats, so no resolution of the witness is unexplained.
- The witness, which never paused, reconnected {min(witness)} to {max(witness)} times per repeat. The run does not show why. Inference: the subject can have had such reconnects too.
- Other queries: {" or ".join(str(x) for x in others)} per member and repeat.
- Consumer errors: 0 rows for every member in all ten repeats.
- `processed_again`: 0 in all ten repeats.

## Messages marked done without being processed

None, in all ten repeats. `committed_never_processed` is 0 in each.

## Run validity and evidence

- Run [{RUN_NUM}]({RUN_URL}), attempt 1, event `workflow_dispatch`, ref `main`, head `{HEAD}`, created {RUN_CREATED}, conclusion `success`. The `probe` job ran C0 and `full-C3` ran C1.
- Both candidates are `complete_valid` with `gate` null, and all ten repeats are counted.

{validity}

- Every consumer pod ended with phase `Succeeded`, reason `Completed`, exit code 0 and no restart, with CPU limit `1500m` and memory limit `4Gi`.

{pods}

- The one log that is not empty, the witness of C0 repeat 1, holds one librdkafka line: a disconnect, "connection reset by peer", after 462274 ms in state `UP`. The host name is left out here. The client reported no consumer error for it.

Archive state:

{archives}

Artifacts of the run, which hold the paths above:

{arts}

Job logs:

{logs}

Artifacts of the run expire {ARTIFACT_EXPIRY}.

- The DNS counts are the workflow's. The counting code is outside the mutation-tested verifier ([approval]({APPROVAL_RUN_URL}), question 2).
- No DNS name, address or raw DNS log is published ([approval]({APPROVAL_RUN_URL}), question 4). Only counts, query types, response codes and the classes `absolute`, `search` and `other` are.
- Whether the query logs are ingested into Log Analytics, and at what cost, was not measured. No Container Insights agent ConfigMap was present (`agent_config_present` false in both phases), and [Microsoft's agent template]({AGENT_TEMPLATE}) states, in its stdout and stderr settings, that without that ConfigMap the default excludes `kube-system`. So no ingestion and no cost is expected, and the price was not read. This risk (D1) was accepted by name in the [approval]({APPROVAL_RUN_URL}).
- CoreDNS query logging was turned off after both jobs: the step `Turn off CoreDNS query logging` succeeded (step {JOBS['C0'][5]} of `probe`, step {JOBS['C1'][5]} of `full-C3`) and printed `coredns query logging: key_absent=true restart_completed=true` (`probe` log line {CLEANUP_LINES['probe'][0][0]}, `full-C3` log line {CLEANUP_LINES['full'][0][0]}). Both logs hold `Destroy complete! Resources: 40 destroyed.` (lines {CLEANUP_LINES['probe'][1][0]} and {CLEANUP_LINES['full'][1][0]}), and `full-C3` log line {CLEANUP_LINES['full'][2][0]} holds `aks_stopped`. In smoke run [51834961946]({REPO}/actions/runs/51834961946) the same step succeeded in both jobs.

## Producer side, run timestamps and broker connections

{producer}

Broker connection counts are the load generator producer's only: the largest number of its broker connections and the number first read after its queue drained. Each is a lower bound, as each repeat's `broker_count.lower_bound` records. The consumers' connections are in the results tables above.

{timings}

## Rehearsals

A rehearsal runs the workflow's steps without Azure. It is never evidence about K04. Its DNS log is synthetic, so it shows nothing about CoreDNS or the number of queries.

| Azure dispatch | Passing rehearsal | Commit |
|---|---|---|
| Smoke [51834961946]({REPO}/actions/runs/51834961946) | [51830735182]({REPO}/actions/runs/51830735182) | `1f7d6e965bf2f62570cc14ebb20e5f922bea759c` |
| Scenario run [{RUN_NUM}]({RUN_URL}) | [51991226361]({REPO}/actions/runs/51991226361) | `{HEAD}` |

## Environment and versions

- Event Hubs namespace SKU Premium, 1 processing unit, region uksouth, from the Terraform plan lines of the job logs: `probe` log lines {ENV_LINES['probe'][1]}, {ENV_LINES['probe'][2]} and {ENV_LINES['probe'][3]}; `full-C3` log lines {ENV_LINES['full'][1]}, {ENV_LINES['full'][2]} and {ENV_LINES['full'][3]}.
- AKS node size Standard_D4ds_v5 is inferred from `infra/cluster/aks.tf` line {AKS_LINE} (the workload pool) at the run head, not captured from the run. All consumer pods ran on one node (`{NODE}`).
- Versions, equal in C0 and C1: Confluent.Kafka `{v['confluent_kafka']}`, librdkafka `{v['librdkafka']}`, .NET `{v['dotnet']}`, verifier `{v['verifier']}`, workload generator `{v['workload_generator']}`.
- Source commit: `{HEAD}`.

## Mutation acceptance

Mutation testing changes the verifier's code on purpose and checks that its tests notice, so it measures the tool that judged this run.

{mutation_line('The verifier that judged this run', 'run_verifier')}
{mutation_line('Latest fast run', 'latest_fast')}
{mutation_line('Full-suite check', 'full_suite')} `prove` reported `equivalent`, as [the control session's record]({PROVE_URL}) states; this report cites it and does not recompute it.
- Coverage: the first run's mutation inputs equal those of the run head. The fast run and the full-suite run measured one later commit. [The approval of this publication's plan]({COVERAGE_URL}) accepts that cover. Between the run head and that commit, no verifier, client or scenario source outside the producer-subject judge changed, apart from one line of the verifier's project file that adds another scenario's file.
- The mutation relevance check of this pull request reports `{MUTATION_RELEVANCE['status']}`: it changes no mutation input.

## Not tested

- An attempt within 1000 ms of the last resolution, where the cache could be used. So equal counts at 1000 and at 0 do not show that the setting has no effect.
- A reduced `ndots`.
- A trailing-dot name.
- An address change behind the Event Hubs name during a run.
- Other values of `broker.address.ttl`.
- A pod with another number of search domains. The number of queries per resolution depends on it.
- Reconnects with the baseline `connections.max.idle.ms` 0 on the subject.

## Sources

- Run [{RUN_NUM}]({RUN_URL}), its artifacts and job logs, as listed above and in the JSON `inputs`.
- Expected outcome, scenario definition and load profile at the run head: [expected.yaml]({REPO}/blob/{HEAD}/{EXPECTED_PATH}) (SHA-256 `{SCENARIO_FILES[EXPECTED_PATH]}`), [scenario.yaml]({REPO}/blob/{HEAD}/{SCENARIO_PATH}) (SHA-256 `{SCENARIO_FILES[SCENARIO_PATH]}`) and [c01-consumer.yaml]({REPO}/blob/{HEAD}/{PROFILE_PATH}) (SHA-256 `{SCENARIO_FILES[PROFILE_PATH]}`).
- [Approval of the run and its publication limits]({APPROVAL_RUN_URL}).
- [Approval of this publication's plan]({COVERAGE_URL}).
- The sources P1 to P5 above, at the versions and lines given there.
"""


# ---------------------------------------------------------------------------------------------------------------
# Self-test (plan section 6)
# ---------------------------------------------------------------------------------------------------------------

def member(attempts, reconnects, resolutions, other, pauses):
    rows = [{"class": cls, "type": t, "rcode": code, "count": n} for cls, code, n in
            (("absolute", "NOERROR", resolutions), ("search", "NXDOMAIN", 4 * resolutions)) for t in ("A", "AAAA")]
    return {"resolv_ndots": 5, "resolv_search_count": 4, "resolv_nameserver_count": 1,
            "pauses": {"started": pauses, "ended": pauses}, "consumer_errors": {"rows": 0, "fatal_rows": 0, "codes": []},
            "connections": {"reports": 32, "final_report": True, "handles": 17, "connects": attempts, "reconnects": reconnects},
            "dns": {"resolutions": resolutions, "event_hubs": 10 * resolutions, "absolute_a": resolutions, "absolute_aaaa": resolutions,
                    "search_a": 4 * resolutions, "search_aaaa": 4 * resolutions, "other": other, "unparsed": 0,
                    "distinct_search_names": 4, "rows": rows}}


def fixture():
    """This run's values from the plan's table, so a case changes only what it names."""
    b = {"cand": {}, "dns": {}, "pods": {}, "status": {}, "arch": {}, "mutation": {}, "logs": {}}
    for c in CONFIGS:
        repeats, dns, pods = [], {}, {}
        for r, row in zip(REPEATS, TABLE[c]):
            attempts, reconnects, _, res, _, _, w_attempts, w_reconnects, w_res, _, other, w_other = row
            k04 = {"subject": member(attempts, reconnects, res, other, 5), "witness": member(w_attempts, w_reconnects, w_res, w_other, 0)}
            repeats.append({"repeat": r, "status": "complete_valid", "reasons": [], "broker_count": {
                "maximum": 16, "first_post_drain": 16, "lower_bound": True},
                "counts": {"ok": 600, "loss": 0, "phantom": 0, "reported_failure": 0, "duplicate": 0, "reorder": 0},
                "consumer": {"status": "complete_valid", "reasons": [], "k04": k04,
                             "counts": {"processed_once": 600, "processed_again": 0, "committed_never_processed": 0}}})
            dns[r] = {"outcome": "counted", "members": {m: {"pod_uid": f"{c}-{r}-{m}", "rows": copy.deepcopy(k04[m]["dns"]["rows"]),
                                                            "distinct_search_names": 4, "unparsed": 0} for m in MEMBERS}}
            for m in MEMBERS:
                log = " ".join(WITNESS_LOG[4:]) if (c, r, m) == WITNESS_LOG[:3] else ""
                pods[r, m] = {"uid": f"{c}-{r}-{m}", "node": NODE, "phase": "Succeeded", "reason": "Completed", "exit_code": 0,
                              "restarts": 0, "cpu": "1500m", "memory": "4Gi", "pod_json": "p", "log": "l",
                              "log_bytes": WITNESS_LOG[3] if log else 0, "log_text": log}
        b["cand"][c] = {"scenario_id": "K04", "configuration_id": c, "phase": c, "run_id": RUN_ID, "source_commit": HEAD,
                        "synthetic": True, "status": "complete_valid", "gate": None, "versions": {}, "image_digests": {},
                        "repeats": repeats}
        b["dns"][c], b["pods"][c] = dns, pods
        b["status"][c] = {"k04_dns": {"confirmed": True, "restart_completed": True, "agent_config_present": False}}
        b["arch"][c] = {"archive_complete": True, "gaps": [], "objects": 216, "manifest_sha256": ARCHIVE_SHA[c]}
    for key, wanted in CLEANUP_LINES.items():
        lines = [""] * max(no for no, _ in wanted)
        for no, token in wanted:
            lines[no - 1] = token
        b["logs"][key] = lines
    for name, (_, run, commit, suite, numerator, denominator) in MUTATION.items():
        b["mutation"][name] = {"run_id": str(run), "commit": commit, "suite": suite, "measurement_complete": True, "break_passed": True,
                               "incomplete_reasons": [], "numerator": numerator, "denominator": denominator}
    return b


def self_test():
    n = 0

    def check(cond, name):
        nonlocal n
        n += 1
        expect(cond, name, "predicate case failed")

    def fails(fn, *args, text=""):
        try:
            fn(*args)
        except Fail as e:
            return text in str(e)
        return False

    def changed(edit, fn=validate):
        b = fixture()
        edit(b)
        return fails(fn, b)

    def rep(b, c, r):
        return b["cand"][c]["repeats"][r - 1]

    def k(b, c, r, m="subject"):
        return rep(b, c, r)["consumer"]["k04"][m]

    base = fixture()
    validate(base)
    check(check_outcome(base)["verdict"] == "confirmed", "base fixture")

    # R1
    with tempfile.TemporaryDirectory() as d:
        path = pathlib.Path(d) / "input.bin"
        path.write_bytes(b"abc")
        pin = sha256(b"abc")
        check(read_pinned(d, "input.bin", pin) == b"abc", "R1 accepted")
        path.write_bytes(b"abd")
        check(fails(read_pinned, d, "input.bin", pin, text="input.bin"), "R1 one byte changed")
        path.unlink()
        check(fails(read_pinned, d, "input.bin", pin, text="input.bin"), "R1 missing")
    head, capacity, region, sku = ENV_LINES["probe"]
    lines = [""] * sku
    lines[head - 1] = "# module.eventhubs.azurerm_eventhub_namespace.this[0] will be created"
    lines[capacity - 1], lines[region - 1], lines[sku - 1] = "+ capacity = 1", '+ location = "uksouth"', '+ sku = "Premium"'
    check_environment("probe", lines)
    lines[capacity - 1] = "+ capacity = 2"
    check(fails(check_environment, "probe", lines), "R1 capacity 2")

    # R2
    check(changed(lambda b: rep(b, "C1", 2).update(status="invalid")), "R2 status invalid")
    check(changed(lambda b: b["cand"]["C1"]["repeats"].pop()), "R2 four repeats")
    check(changed(lambda b: b["dns"]["C0"][1]["members"]["subject"]["rows"][0].update(count=61)), "R2 evidence row")
    check(changed(lambda b: b["dns"]["C0"][1]["members"]["witness"].update(pod_uid="x")), "R2 pod uid")
    check(changed(lambda b: b["pods"]["C0"][1, "subject"].update(exit_code=137)), "R2 exit code")
    check(changed(lambda b: b["status"]["C1"]["k04_dns"].update(restart_completed=False)), "R2 restart")
    check(changed(lambda b: b["dns"]["C0"][1].update(outcome="not_counted")), "R2 outcome")
    check(changed(lambda b: b["logs"]["probe"].__setitem__(3758, "coredns query logging: key_absent=false restart_completed=true")),
          "R2 logging off")
    check(changed(lambda b: b["arch"]["C0"].update(gaps=["x"])), "R2 gap")
    check(changed(lambda b: b["mutation"]["full_suite"].update(break_passed=False)), "R2 break_passed")

    # R3 H1
    def one(edit):
        b = fixture()
        edit(b)
        return h1(b["cand"]["C0"]["repeats"], b["cand"]["C1"]["repeats"])

    check(one(lambda b: None) == "holds", "H1 this run")
    for value, want in ((91, "inconclusive"), (92, "holds"), (93, "inconclusive")):
        check(one(lambda b: k(b, "C1", 5, "witness")["dns"].update(search_a=value)) == want, f"H1 search_a {value}")
    check(one(lambda b: k(b, "C0", 2, "witness")["dns"].update(distinct_search_names=3)) == "contradicted", "H1 distinct 3")
    check(one(lambda b: k(b, "C0", 2, "witness")["dns"].update(distinct_search_names=3, unparsed=1)) == "inconclusive", "H1 unparsed")
    check(one(lambda b: k(b, "C0", 2).update(resolv_ndots=4)) == "inconclusive", "H1 ndots 4")
    check(one(lambda b: k(b, "C0", 2)["dns"].update(absolute_aaaa=59)) == "inconclusive", "H1 aaaa 59")
    check(one(lambda b: k(b, "C0", 2)["dns"].update(search_aaaa=239)) == "inconclusive", "H1 search_aaaa 239")
    check(one(lambda b: k(b, "C0", 2)["dns"].update(resolutions=0, distinct_search_names=3)) == "inconclusive", "H1 no resolutions")
    check(one(lambda b: rep(b, "C0", 3).update(status="invalid")) == "inconclusive", "H1 four C0 counted")

    # R3 H2
    def two(edit, c="C0"):
        b = fixture()
        edit(b)
        return h2(b["cand"][c]["repeats"])

    for value, want in ((61, "inconclusive"), (62, "holds"), (63, "inconclusive")):
        check(two(lambda b: k(b, "C0", 1)["dns"].update(resolutions=value)) == want, f"H2 resolutions {value}")
    for value, want in ((17, "contradicted"), (18, "contradicted"), (19, "inconclusive")):
        check(two(lambda b: k(b, "C0", 1)["dns"].update(resolutions=value)) == want, f"H2 resolutions {value}")
    for value, want in ((4, "inconclusive"), (5, "holds")):
        check(two(lambda b: k(b, "C0", 1)["connections"].update(reconnects=value)) == want, f"H2 reconnects {value}")

    def both_changed(b):
        k(b, "C0", 1)["dns"].update(resolutions=18)
        k(b, "C0", 1)["connections"].update(reconnects=4)

    check(two(both_changed) == "inconclusive", "H2 18 and reconnects 4")
    check(two(lambda b: k(b, "C0", 1)["connections"].update(final_report=False)) == "inconclusive", "H2 final_report")
    check(two(lambda b: k(b, "C0", 1)["dns"].update(unparsed=1, resolutions=18)) == "inconclusive", "H2 unparsed")
    check(two(lambda b: k(b, "C0", 1)["pauses"].update(started=4)) == "inconclusive", "H2 started 4")
    check(two(lambda b: k(b, "C0", 1)["pauses"].update(ended=4)) == "inconclusive", "H2 ended 4")
    edit = lambda b: k(b, "C1", 1)["dns"].update(resolutions=18)
    check(two(edit) == "holds", "H2 C0 holds with C1 changed")
    check(two(edit, "C1") == "contradicted", "H2 C1 contradicted")
    check(h1([], []) == "inconclusive", "H1 no repeats")
    check(h2([]) == "inconclusive", "H2 C0 no repeats")
    check(h2([]) == "inconclusive", "H2 C1 no repeats")

    # R4
    check(verdict("holds", "holds", "holds", 5, 5) == "confirmed", "R4 confirmed")
    check(verdict("contradicted", "holds", "holds", 5, 5) == "contradicted", "R4 H1 contradicted")
    check(verdict("holds", "holds", "contradicted", 5, 5) == "contradicted", "R4 C1 contradicted")
    check(verdict("holds", "contradicted", "holds", 5, 4) is None, "R4 four counted")
    check(verdict("inconclusive", "holds", "holds", 5, 5) is None, "R4 H1 inconclusive")

    # R5
    check(per_reconnect(k(fixture(), "C0", 4)) == "10.0", "R5 defined")
    for edit_values, name in (({"connects": 58}, "R5 connects 58"), ({"connects": 17, "reconnects": 0}, "R5 no reconnects")):
        b = fixture()
        k(b, "C0", 4)["connections"].update(edit_values)
        check(per_reconnect(k(b, "C0", 4)) is None, name)

    # R6
    for value, want in ((67, True), (68, False), (69, True)):
        check(changed(lambda b: k(b, "C1", 4)["connections"].update(connects=value), check_outcome) is want, f"R6 connects {value}")

    # R7
    good = README_BASE_LINE + " - | x |"
    check(check_readme(good, good) == good, "R7 unpublished row")
    check(fails(check_readme, "| K03 |", good), "R7 no line")
    check(fails(check_readme, good + "\n" + good, good), "R7 two lines")
    check(fails(check_readme, "| K04 | published |", good), "R7 published")

    # 3.3.3
    for top, bottom, want in ((620, 62, "10.0"), (1005, 100, "10.1"), (1004, 100, "10.0")):
        check(ratio(top, bottom) == want, f"ratio {top}/{bottom}")
    print(f"PASS self-test: {n} predicate checks")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    try:
        if args.self_test:
            self_test()
            return 0
        expect(args.inputs, "R1", "--inputs DIR is required")
        b = load_bundle(args.inputs)
        validate(b)
        out = check_outcome(b)
        merge_base = subprocess.run(["git", "merge-base", "origin/main", "HEAD"], cwd=ROOT, capture_output=True, text=True,
                                    check=True).stdout.strip()
        base_readme = git_show(merge_base, "README.md").decode("utf-8")
        old = check_readme(base_readme, git_show(HEAD, "README.md").decode("utf-8"))
        row = render_row(figures(b))
        readme = base_readme.replace(old, row)
        expected = git_show(HEAD, EXPECTED_PATH).decode("utf-8")
        outputs = {JSON_PATH: build_json(b, out), MD_PATH: render_md(b, out, expected), "README.md": readme}
        if args.check:
            bad = [p for p, text in outputs.items() if not (ROOT / p).is_file() or (ROOT / p).read_bytes() != text.encode("utf-8")]
            print("FAIL check: differs: " + ", ".join(bad) if bad else "PASS check")
            return 1 if bad else 0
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
