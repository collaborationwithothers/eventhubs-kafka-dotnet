#!/usr/bin/env python3
"""Writes the C14 evidence pack and proposed verdict for scenario.yml run 49096081010.

Run it with `python3 -I`. The inputs are the six artifact ZIPs and two job logs of the run and the summary ZIP of
the accepted C5 mutation run 49081554681, all downloaded to one directory outside the repository (INPUT_FILES names
the files).

  make_results.py --inputs DIR               check everything, write results/C14/2026-12-13.json and .md and
                                             README.md line 43, and print the README row
  make_results.py --inputs DIR --check       re-render and require byte equality with the committed files
  make_results.py --inputs DIR --self-test   check the rule predicates at, below and above each boundary

Every measured number in the files is computed here from the pinned inputs and the rules of scenarios/C14/expected.yaml.
Typed values are not guarded by --check: the workload parameters, the environment lines of the job logs, the cited line
numbers of the sources and the mutation relevance result, each of which was read by hand and is recorded in receipt.md.
A failure prints `FAIL <check>: <reason>` and exits 1. The generator reads no network and holds no secret.
"""

import argparse
import hashlib
import io
import json
import pathlib
import re
import subprocess
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[4]
REPO = "https://github.com/collaborationwithothers/eventhubs-kafka-dotnet"
RUN_NUM = 49096081010
RUN_URL = f"{REPO}/actions/runs/{RUN_NUM}"
RUN_ID = "c14-49096081010-1"
HEAD = "6e86c9779601b833f6cdada347bc56225400eb28"
RUN_CREATED = "2026-12-13T10:03:34Z"
ARTIFACT_EXPIRY = "2027-03-13T10:03:35Z"  # expires_at of all six artifacts, from the artifacts API
MUTATION_EXPIRY = "2027-03-13T07:23:41Z"
MUTATION_RUN = 49081554681
MUTATION_ARTIFACT = 16664001613
MUTATION_COMMIT = "5976ae97117c9cb94ef704eed4f1097ad83ba864"
MUTATION_RELEVANCE = {"base": MUTATION_COMMIT, "head": HEAD, "status": "not_applicable", "reasons": []}
JSON_PATH = "results/C14/2026-12-13.json"
MD_PATH = "results/C14/2026-12-13.md"
README_LINE = 43
ISSUE = f"{REPO}/issues/846"
CONTROL_ACTION_URL = f"{ISSUE}#issuecomment-7672916477"
DISPATCH_DECISION_URL = f"{ISSUE}#issuecomment-7670193808"
DISPATCH_ACTION_URL = f"{ISSUE}#issuecomment-7670225289"
PARTITIONS_URL = f"{ISSUE}#issuecomment-7673338822"
# Measured by Hari with docs/operations/evidence/issue-846-c14-verdict/double-processed-partitions.sh and reported in the
# control action above. Agent sessions did not read Azure, so the generator checks only their shape, not their values.
PARTITIONS_C1 = {1: [6], 2: [1, 6], 3: [1, 6, 13], 4: [1, 6, 13], 5: [1, 6]}
MUTATION_ACTION_URL = f"{ISSUE}#issuecomment-7668638802"
REHEARSAL_RUN_URL = f"{REPO}/actions/runs/49093843544"

EXPECTED_PATH = "scenarios/C14/expected.yaml"
EXPECTED_SHA = "a26acea2063f4b647296d78bedab09dca3269041a2a20b183e1fa0aa3ac7439d"
SCENARIO_PATH = "scenarios/C14/scenario.yaml"
SCENARIO_SHA = "f2409ce564412a3763de849849ef645eec7660a91b56faa049cec95b484bf647"
CONFIGS = ("C0", "C1")
REPEATS = [1, 2, 3, 4, 5]

# key -> (file name in the inputs directory, SHA-256)
INPUT_FILES = {
    "c0cand": ("c14-C0-candidate.zip", "370f2a51cdce7dc472089cbab581d9f0d7a65cde357ac3fbc154339f9fbdb76a"),
    "c1cand": ("c14-C1-candidate.zip", "755087f11ac7148b8993800add0da9d5124aa80c8e68bcc3aecabb436aeda5fe"),
    "c0arch": ("c14-C0-archive.zip", "fa9e3a79944768d3712457bb4bc20c293cfe933f2c3592f6582f399510e74d06"),
    "c1arch": ("c14-C1-archive.zip", "32d4babff2f7e42d113bbc3803f7df93238c54b1d85b6fea129ff700132a7f3a"),
    "c0pods": ("c14-C0-pods.zip", "d66897db43831e8fb54b63c0a96bf25b196a5e2bdd96f26be7fd6d4cab561e22"),
    "c1pods": ("c14-C1-pods.zip", "f3c0b550c558693797b8dfa4898365925f3eb0b753f707839bbd0c2f9f34bf1d"),
    "probelog": ("probe.log", "798f4b34fd2e96446a0292e06031046d109d05a5f64c035ea47d4c46948c72ff"),
    "fulllog": ("full-C3.log", "2dcdd07236ab089c3615ffc51cce34191a8b901c5f696771a2f96329f5e4c545"),
    "mutsum": ("c5-summary.zip", "c211680482eb88449f0e44d3965552c97c2a20538ca207b7d51901d7b4ed40b6"),
}
INPUT_SOURCES = {
    "c0cand": ("C0 candidate artifact ZIP", "artifact 16670628987, c14-C0-candidate-49096081010-1"),
    "c1cand": ("C1 candidate artifact ZIP", "artifact 16674084058, c14-C1-candidate-49096081010-1"),
    "c0arch": ("C0 archive artifact ZIP", "artifact 16671469383, c14-C0-archive-49096081010-1"),
    "c1arch": ("C1 archive artifact ZIP", "artifact 16676076077, c14-C1-archive-49096081010-1"),
    "c0pods": ("C0 pods artifact ZIP", "artifact 16671061957, c14-C0-pods-49096081010-1"),
    "c1pods": ("C1 pods artifact ZIP", "artifact 16674173860, c14-C1-pods-49096081010-1"),
    "probelog": ("probe job log", "job 151023274147 (C0)"),
    "fulllog": ("full-C3 job log", "job 151050215894 (C1)"),
    "mutsum": ("C5 mutation summary ZIP", f"artifact {MUTATION_ARTIFACT}, c5-summary-49081554681-1"),
}
# Terraform plan lines of the job logs (colour escapes stripped): line number -> required token.
LOG_LINES = {
    "probelog": {1633: "capacity", 1642: "uksouth", 1648: "Premium"},
    "fulllog": {1400: "capacity", 1409: "uksouth", 1415: "Premium"},
}
AKS_LINES = (35, 44, 51)


class Fail(Exception):
    pass


def expect(cond, name, why):
    if not cond:
        raise Fail(f"FAIL {name}: {why}")


# ---------------------------------------------------------------------------------------------------------------
# Rules of scenarios/C14/expected.yaml, one predicate each. Each takes plain values so --self-test can drive it.
# ---------------------------------------------------------------------------------------------------------------

def h1(counted, held, consumed):
    """holds_when: 5 counted and in each held_at_start >= 1 and consumed_messages >= 1; contradicted_when: 5 counted
    and in at least one consumed_messages is 0; otherwise inconclusive."""
    if counted == 5 and len(held) == 5 and len(consumed) == 5:
        if all(h >= 1 and c >= 1 for h, c in zip(held, consumed)):
            return "holds"
        if any(c == 0 for c in consumed):
            return "contradicted"
    return "inconclusive"


def h2(counted, subject_rows, witness_rows):
    """holds_when: 5 counted and every subject and witness error row count is 0; never contradicted."""
    if counted == 5 and len(subject_rows) == 5 and len(witness_rows) == 5:
        if all(s == 0 for s in subject_rows) and all(w == 0 for w in witness_rows):
            return "holds"
    return "inconclusive"


def h3(counted, first, overlap):
    """first[i] is fenced.first.error_code or None; overlap[i] is True when fenced.overlap is not null.
    holds_when: 5 counted and in each first is 82 and overlap is null; contradicted_when: 5 counted and in at least
    one first is null or overlap is not null; otherwise inconclusive."""
    if counted == 5 and len(first) == 5 and len(overlap) == 5:
        if all(f == 82 and not o for f, o in zip(first, overlap)):
            return "holds"
        if any(f is None or o for f, o in zip(first, overlap)):
            return "contradicted"
    return "inconclusive"


def h4(counted, given_up):
    """given_up[i] is revoked_partitions + lost_partitions. holds_when: 5 counted and each is 0; contradicted_when:
    5 counted and at least one is >= 1; otherwise inconclusive."""
    if counted == 5 and len(given_up) == 5:
        if all(g == 0 for g in given_up):
            return "holds"
        if any(g >= 1 for g in given_up):
            return "contradicted"
    return "inconclusive"


def finding(never_processed, again_c1):
    """loss_and_duplicates fires when, in a counted repeat, committed_never_processed >= 1 or, in C1, processed_again >= 1."""
    return any(n >= 1 for n in never_processed) or any(a >= 1 for a in again_c1)


def verdict(r1, r2):
    """confirmed_when H1 and H2 hold; contradicted_when H1 is contradicted (H2 never is); else no_verdict."""
    if r1 == "holds" and r2 == "holds":
        return "confirmed"
    if r1 == "contradicted":
        return "contradicted"
    return "no_verdict"


def self_test():
    ok = [25] * 5
    expect(h1(5, [10] * 5, [175] * 5) == "holds", "T1", "H1 holds")
    expect(h1(5, [10] * 5, [175, 175, 175, 175, 0]) == "contradicted", "T2", "H1 one repeat with 0 consumed")
    expect(h1(5, [0, 10, 10, 10, 10], [175] * 5) == "inconclusive", "T3", "H1 held_at_start 0 is not contradicted")
    expect(h1(4, [10] * 4, [175] * 4) == "inconclusive", "T4", "H1 four repeats")
    expect(h1(5, [], []) == "inconclusive", "T5", "H1 empty")
    expect(h1(5, [1] * 5, [1] * 5) == "holds", "T6", "H1 at the boundary 1")
    expect(h2(5, [0] * 5, [0] * 5) == "holds", "T7", "H2 holds")
    expect(h2(5, [0, 0, 0, 0, 1], [0] * 5) == "inconclusive", "T8", "H2 one subject row")
    expect(h2(5, [0] * 5, [1, 0, 0, 0, 0]) == "inconclusive", "T9", "H2 one witness row")
    expect(h2(4, [0] * 4, [0] * 4) == "inconclusive", "T10", "H2 four repeats")
    expect(h3(5, [82] * 5, [False] * 5) == "holds", "T11", "H3 holds")
    expect(h3(5, [82, 82, 82, 82, None], [False] * 5) == "contradicted", "T12", "H3 first null")
    expect(h3(5, [82] * 5, [False, False, False, False, True]) == "contradicted", "T13", "H3 overlap fenced")
    expect(h3(5, [82, 82, 82, 82, 81], [False] * 5) == "inconclusive", "T14", "H3 other code is not contradicted")
    expect(h3(4, [82] * 4, [False] * 4) == "inconclusive", "T15", "H3 four repeats")
    expect(h4(5, [0] * 5) == "holds", "T16", "H4 holds")
    expect(h4(5, [0, 0, 0, 0, 1]) == "contradicted", "T17", "H4 at the boundary 1")
    expect(h4(4, [0] * 4) == "inconclusive", "T18", "H4 four repeats")
    expect(h4(5, []) == "inconclusive", "T19", "H4 empty")
    expect(finding([0] * 5, [0] * 5) is False, "T20", "finding absent")
    expect(finding([0] * 5, [0, 0, 0, 0, 1]) is True, "T21", "finding at processed_again 1")
    expect(finding([0, 0, 0, 0, 1], [0] * 5) is True, "T22", "finding at committed_never_processed 1")
    expect(finding([], []) is False, "T23", "finding empty")
    expect(verdict("holds", "holds") == "confirmed", "T24", "confirmed")
    expect(verdict("contradicted", "holds") == "contradicted", "T25", "contradicted")
    expect(verdict("contradicted", "inconclusive") == "contradicted", "T26", "contradicted wins over H2 inconclusive")
    expect(verdict("holds", "inconclusive") == "no_verdict", "T27", "H1 holds, H2 inconclusive")
    expect(verdict("inconclusive", "holds") == "no_verdict", "T28", "H1 inconclusive")
    del ok
    print("PASS self-test: 28 predicate checks")


# ---------------------------------------------------------------------------------------------------------------
# Inputs
# ---------------------------------------------------------------------------------------------------------------

def sha256(data):
    return hashlib.sha256(data).hexdigest()


def load_inputs(directory):
    raw = {}
    for key, (name, pin) in INPUT_FILES.items():
        path = pathlib.Path(directory) / name
        expect(path.is_file(), "G1", f"missing input {name}")
        data = path.read_bytes()
        expect(sha256(data) == pin, "G1", f"{name} hash {sha256(data)} differs from its pin")
        raw[key] = data
    return raw


def zip_files(data):
    z = zipfile.ZipFile(io.BytesIO(data))
    return {n: z.read(n) for n in z.namelist() if not n.endswith("/")}


def git_show(commit, path):
    out = subprocess.run(["git", "show", f"{commit}:{path}"], cwd=ROOT, capture_output=True, check=True).stdout
    return out


def strip_escapes(text):
    return re.sub(r"\x1b\[[0-9;]*m", "", text)


def pod_ending(files, phase):
    """Per member Job folder: exit code of its container and the collection gaps. Returns {job suffix: (exit, gaps)}."""
    out = {}
    for name, data in files.items():
        if not name.endswith("/pods.json") or "/" not in name:
            continue
        folder = name.split("/")[-2]
        suffix = folder.replace(f"{RUN_ID}-", "")
        if not re.search(r"-(consumer-(subject|witness|zombie|overlap)|verify|judge)$|^c[01]-judge$", suffix):
            continue
        pods = json.loads(data)["items"]
        codes = []
        for pod in pods:
            for st in pod["status"].get("containerStatuses", []):
                term = st["state"].get("terminated") or {}
                codes.append((term.get("exitCode"), term.get("reason")))
        status = json.loads(files[name.replace("pods.json", "collection-status.json")])
        out[suffix] = (codes, status["gaps"], status["complete"], pods[0]["spec"].get("nodeName"))
    return out


def compute(raw):
    cand = {c: json.loads(zip_files(raw[k])["candidate.json"]) for c, k in (("C0", "c0cand"), ("C1", "c1cand"))}
    arch = {}
    for c, k in (("C0", "c0arch"), ("C1", "c1arch")):
        f = zip_files(raw[k])
        man = json.loads(f["archive-manifest.json"])
        rec = json.loads(f["archive-receipt.json"])
        expect(man["archive_complete"] is True and man["gaps"] == [], "G2", f"{c} archive incomplete")
        expect(rec["archive_complete"] is True and rec["gaps"] == [], "G2", f"{c} archive receipt incomplete")
        expect(rec["manifest"]["sha256"] == sha256(f["archive-manifest.json"]), "G2", f"{c} manifest hash differs from receipt")
        t = man["totals"]
        expect(t["expected_objects"] == t["verified_objects"], "G2", f"{c} objects not all verified")
        arch[c] = {"archive_complete": True, "gaps": [], "expected_objects": t["expected_objects"],
                   "verified_objects": t["verified_objects"], "verified_bytes": t["verified_bytes"],
                   "manifest_sha256": rec["manifest"]["sha256"]}
    pods = {c: pod_ending(zip_files(raw[k]), c) for c, k in (("C0", "c0pods"), ("C1", "c1pods"))}

    for c in CONFIGS:
        d = cand[c]
        expect(d["scenario_id"] == "C14" and d["configuration_id"] == c and d["run_id"] == RUN_ID, "G3", f"{c} identity")
        expect(d["source_commit"] == HEAD and d["synthetic"] is True, "G3", f"{c} source commit or synthetic flag")
        expect(d["status"] == "complete_valid" and d["reasons"] == [] and d["gate"] is None, "G3", f"{c} status")
        expect([r["repeat"] for r in d["repeats"]] == REPEATS, "G3", f"{c} repeat slots")
        for r in d["repeats"]:
            expect(r["status"] == "complete_valid" and r["reasons"] == [], "G3", f"{c} r{r['repeat']} status")
            expect(r["consumer"]["status"] == "complete_valid" and r["consumer"]["reasons"] == [], "G3", f"{c} r{r['repeat']} consumer status")
            expect(r["consumer"]["offset_read"]["outcome"] == "success", "G3", f"{c} r{r['repeat']} offset read")
    counted = {c: len(cand[c]["repeats"]) for c in CONFIGS}

    c0 = cand["C0"]["repeats"]
    c1 = cand["C1"]["repeats"]
    z = [r["consumer"]["zombie"] for r in c0]
    hyp = {
        "H1_zombie_takes_data": h1(counted["C0"], [x["held_at_start"] for x in z], [x["consumed_messages"] for x in z]),
        "H2_no_application_error": h2(counted["C0"], [r["consumer"]["member_errors"]["subject"]["rows"] for r in c0],
                                      [r["consumer"]["member_errors"]["witness"]["rows"] for r in c0]),
        "H3_existing_instance_fenced": h3(counted["C1"], [(r["consumer"]["fenced"]["first"] or {}).get("error_code") for r in c1],
                                          [r["consumer"]["fenced"]["overlap"] is not None for r in c1]),
        "H4_witness_keeps_partitions": h4(counted["C1"], [r["consumer"]["witness_revoked"]["revoked_partitions"]
                                                           + r["consumer"]["witness_revoked"]["lost_partitions"] for r in c1]),
    }
    never = [r["consumer"]["counts"]["committed_never_processed"] for r in c0 + c1]
    again_c1 = [r["consumer"]["counts"]["processed_again"] for r in c1]
    fires = finding(never, again_c1)
    prop = verdict(hyp["H1_zombie_takes_data"], hyp["H2_no_application_error"])

    # Cross-checks of the arithmetic the reader will rely on.
    for r in c0:
        cn = r["consumer"]["counts"]
        expect(cn["processed_once"] + r["consumer"]["zombie"]["consumed_messages"] == r["counts"]["ok"], "G4", f"C0 r{r['repeat']} processed_once + zombie != ok")
        # The topic is shared by the repeats, so the group offsets are cumulative: the offset a repeat adds on a partition
        # is its offset less the previous repeat's.
        offs = {o["partition"]: o["offset"] for o in r["consumer"]["offset_read"]["offsets"]}
        prev = {o["partition"]: o["offset"] for o in c0[r["repeat"] - 2]["consumer"]["offset_read"]["offsets"]} if r["repeat"] > 1 else {p: 0 for p in offs}
        expect(sum(offs[p] - prev[p] for p in r["consumer"]["zombie"]["partitions"]) == r["consumer"]["zombie"]["consumed_messages"], "G4", f"C0 r{r['repeat']} zombie partition offset increase")
        expect(sum(offs[p] - prev[p] for p in offs) == r["counts"]["ok"], "G4", f"C0 r{r['repeat']} offset increase over all partitions")
        expect(r["consumer"]["zombie"]["consumed_rows"] == r["consumer"]["zombie"]["consumed_messages"], "G4", f"C0 r{r['repeat']} consumed rows")
        expect(len(r["consumer"]["zombie"]["partitions"]) == r["consumer"]["zombie"]["held_at_start"], "G4", f"C0 r{r['repeat']} held vs partitions")
        expect(cn["processed_again"] == 0 and cn["committed_never_processed"] == 0, "G4", f"C0 r{r['repeat']} counts")
    for r in c1:
        cn = r["consumer"]["counts"]
        expect(cn["processed_once"] + cn["processed_again"] == r["counts"]["ok"], "G4", f"C1 r{r['repeat']} processed_once + processed_again != ok")
        expect(cn["processed_again_extra_rows"] == cn["processed_again"], "G4", f"C1 r{r['repeat']} extra rows")
    for c in CONFIGS:
        for r in cand[c]["repeats"]:
            expect(r["counts"] == {"ok": 600, "loss": 0, "phantom": 0, "reported_failure": 0, "duplicate": 0, "reorder": 0}, "G4", f"{c} r{r['repeat']} producer counts")
        for k in ("ok", "loss", "phantom", "reported_failure", "duplicate", "reorder"):
            expect(cand[c]["counts"][k] == sum(r["counts"][k] for r in cand[c]["repeats"]), "G4", f"{c} total {k}")

    # Worker endings: every member container of every repeat exited 0 with no collection gap.
    for c in CONFIGS:
        names = sorted(n for n in pods[c] if "consumer" in n)
        expect(len(names) == 15, "G5", f"{c} consumer Job count {len(names)}")
        for n, (codes, gaps, complete, node) in pods[c].items():
            expect(gaps == [] and complete is True, "G5", f"{c} {n} collection gaps")
            expect(all(code == 0 for code, _ in codes) and codes, "G5", f"{c} {n} exit codes {codes}")
    for c, k in (("C0", "c0pods"), ("C1", "c1pods")):
        files = zip_files(raw[k])
        for name, data in files.items():
            if not name.endswith(".log") or "consumer" not in name:
                continue
            role = re.search(r"consumer-(subject|witness|zombie|overlap)/", name).group(1)
            if c == "C1" and role == "subject":
                expect(b"Static consumer fenced by other consumer with same group.instance.id" in data and data.count(b"FATAL") == 1, "G5", f"{name} log")
            else:
                expect(len(data) == 0, "G5", f"{name} log is not empty")
    # Node of every member in a configuration.
    nodes = {c: sorted({v[3] for v in pods[c].values()}) for c in CONFIGS}

    # Environment from the job logs.
    for key, lines in LOG_LINES.items():
        text = strip_escapes(raw[key].decode("utf-8")).split("\n")
        for n, token in lines.items():
            expect(token in text[n - 1], "G6", f"{key} line {n} does not contain {token!r}: {text[n - 1][-60:]!r}")
    aks = git_show(HEAD, "infra/cluster/aks.tf").decode().split("\n")
    for n in AKS_LINES:
        expect("Standard_D4ds_v5" in aks[n - 1], "G6", f"aks.tf line {n}")
    expect(sha256(git_show(HEAD, EXPECTED_PATH)) == EXPECTED_SHA, "G6", "expected.yaml at run head")
    expect(sha256(git_show(HEAD, SCENARIO_PATH)) == SCENARIO_SHA, "G6", "scenario.yaml at run head")
    expect(sha256((ROOT / EXPECTED_PATH).read_bytes()) == EXPECTED_SHA, "G6", "expected.yaml in the working tree")
    expect(sha256((ROOT / SCENARIO_PATH).read_bytes()) == SCENARIO_SHA, "G6", "scenario.yaml in the working tree")

    mut = json.loads(zip_files(raw["mutsum"])["summary.json"])
    expect(mut["measurement_complete"] is True and mut["break_passed"] is True and mut["commit"] == MUTATION_COMMIT
           and mut["run_id"] == str(MUTATION_RUN), "G7", "mutation summary")

    return {"cand": cand, "arch": arch, "pods": pods, "nodes": nodes, "hyp": hyp, "fires": fires, "verdict": prop,
            "mut": mut, "never": never, "again_c1": again_c1}


# ---------------------------------------------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------------------------------------------

def fmt_ms(us):
    return f"{us / 1000:.3f}"


def render(raw, m):
    cand, arch, hyp = m["cand"], m["arch"], m["hyp"]
    cand_ = cand
    c0 = cand["C0"]["repeats"]
    c1 = cand["C1"]["repeats"]
    again = [r["consumer"]["counts"]["processed_again"] for r in c1]
    again_total = sum(again)
    take = [r["consumer"]["fence_takeover"]["microseconds"] for r in c1]
    expect(m["verdict"] == "confirmed" and all(v == "holds" for v in hyp.values()) and m["fires"] is True
           and again == [1, 10, 11, 12, 10] and again_total == 44 and take == [-345740, -1122073, -645324, -1578210, -1974876],
           "G8", "recomputation differs from the control session's preliminary reading (control action 7672916477)")
    for r in c0 + c1:
        expect(len(r["consumer"]["offset_read"]["requested_partitions"]) == 32, "G8", "partition count is not 32")
    expect(all(r["consumer"]["zombie"]["consumed_messages"] == 175 and r["consumer"]["zombie"]["held_at_start"] == 10 for r in c0), "G8", "zombie 10 and 175")
    expect(all(r["consumer"]["member_errors"]["subject"] == {"rows": 1, "fatal_rows": 1, "codes": [82]} for r in c1), "G8", "C1 first instance error rows")
    expect(all(r["consumer"]["member_errors"][k]["rows"] == 0 for r in c1 for k in ("witness", "overlap")), "G8", "C1 other error rows")
    expect(all(r["consumer"]["member_errors"][k]["rows"] == 0 for r in c0 for k in ("subject", "witness", "zombie")), "G8", "C0 error rows")
    expect([tuple(r["consumer"]["partition_events"]["witness"].values()) for r in c0] == [(0, 1, 0)] + [(1, 2, 0)] * 4, "G8", "C0 witness events")
    expect(all(r["consumer"]["partition_events"]["overlap"] == {"assigned": 1, "revoked": 2, "lost": 0} and r["consumer"]["partition_events"]["subject"] == {"assigned": 0, "revoked": 0, "lost": 0} for r in c1), "G8", "C1 events")
    expect(all(cand_[c]["diagnostics"] == {"disconnect_increment": None, "error_codes": [], "max_throttle_ms": None, "request_timeout_increment": None, "rtt_p99_ms": None} for c in CONFIGS), "G8", "diagnostics")
    expect(sorted(PARTITIONS_C1) == REPEATS and all(v == sorted(set(v)) and v and all(0 <= x < 32 for x in v) for v in PARTITIONS_C1.values()), "G8", "PARTITIONS_C1 shape")
    zp = c0[0]["consumer"]["zombie"]["partitions"]
    expect(all(r["consumer"]["zombie"]["partitions"] == zp for r in c0), "G8", "zombie partitions differ between repeats")
    expect(zp == list(range(22, 32)), "G8", "zombie partitions are not 22 to 31")

    data = {"publication": {
        "item": "C14", "workload": "synthetic",
        "run": {"workflow_run_id": RUN_NUM, "attempt": 1, "event": "workflow_dispatch", "ref": "main", "head_sha": HEAD,
                "created_at": RUN_CREATED, "conclusion": "success", "run_id": RUN_ID},
        "expected_outcome": {"path": EXPECTED_PATH, "sha256": EXPECTED_SHA},
        "scenario_definition": {"path": SCENARIO_PATH, "sha256": SCENARIO_SHA},
        "proposed_verdict": m["verdict"],
        "rule": "scenarios/C14/expected.yaml verdict.confirmed_when: H1 and H2 hold.",
        "hypotheses": {k: v for k, v in hyp.items()},
        "hypotheses_note": "H3 and H4 are published on their own lines and do not change the verdict (verdict.separate_lines).",
        "zombie": {"C0": [{"repeat": r["repeat"], **r["consumer"]["zombie"]} for r in c0]},
        "fence_takeover_microseconds": {"C1": [{"repeat": r["repeat"], **r["consumer"]["fence_takeover"]} for r in c1]},
        "fenced": {"C1": [{"repeat": r["repeat"], **r["consumer"]["fenced"]} for r in c1]},
        "member_errors": {c: [{"repeat": r["repeat"], **r["consumer"]["member_errors"]} for r in cand[c]["repeats"]] for c in CONFIGS},
        "witness_revoked": {"C1": [{"repeat": r["repeat"], **r["consumer"]["witness_revoked"]} for r in c1]},
        "partition_events": {c: [{"repeat": r["repeat"], **r["consumer"]["partition_events"]} for r in cand[c]["repeats"]] for c in CONFIGS},
        "loss_and_duplicates": {
            "mode": "finding", "separate_line": True, "present": m["fires"],
            "committed_never_processed": {c: [r["consumer"]["counts"]["committed_never_processed"] for r in cand[c]["repeats"]] for c in CONFIGS},
            "processed_again": {"C0": [r["consumer"]["counts"]["processed_again"] for r in c0], "C1": again},
            "processed_again_total_C1": again_total,
            "partitions_concerned": {
                "C1": {str(k): v for k, v in PARTITIONS_C1.items()},
                "source": PARTITIONS_URL,
                "measured_by": "Hari, in Azure Cloud Shell, with double-processed-partitions.sh; agent sessions did not read Azure and the generator does not recompute these values",
                "offsets_and_instances": "not shared; only the partitions per repeat were reported",
            },
        },
        "archives": arch,
        "producer_counts": {c: [{"repeat": r["repeat"], **r["counts"]} for r in cand[c]["repeats"]] for c in CONFIGS},
        "broker_connection_counts": {c: [{"repeat": r["repeat"], **{k: r["broker_count"][k] for k in ("role", "maximum", "first_post_drain", "lower_bound")}} for r in cand[c]["repeats"]] for c in CONFIGS},
        "environment": {"namespace_sku": "Premium", "processing_units": 1, "region": "uksouth", "node_size": "Standard_D4ds_v5",
                        "node_size_source": "inferred from infra/cluster/aks.tf lines 35, 44 and 51 at the run head; not captured by the run",
                        "nodes_by_configuration": m["nodes"]},
        "versions": cand["C0"]["versions"],
        "mutation_acceptance": {"workflow_run_id": MUTATION_RUN, "commit": MUTATION_COMMIT,
                                "measurement_complete": m["mut"]["measurement_complete"], "break_passed": m["mut"]["break_passed"],
                                "numerator": m["mut"]["numerator"], "denominator": m["mut"]["denominator"],
                                "summary_zip_sha256": INPUT_FILES["mutsum"][1], "relevance_check": MUTATION_RELEVANCE},
        "inputs": [{"name": INPUT_SOURCES[k][0], "source": INPUT_SOURCES[k][1], "sha256": INPUT_FILES[k][1]} for k in INPUT_FILES],
    }, "candidates": cand}
    json_text = json.dumps(data, indent=2, ensure_ascii=True) + "\n"

    row = render_row(m, again)
    md = render_md(raw, m, again, take)
    return json_text, md, row


def render_row(m, again):
    return ("| C14 | Zombie consumer membership | A zombie member that shared the group's `group.id` held 10 of 32 partitions at the start of every "
            "repeat and consumed 175 of the 600 messages in each, from partitions 22 to 31, none of which the application processed, and no application member recorded a consumer "
            "error; the zombie is a member started by the workflow that consumes and commits without processing. When a second subject instance joined with "
            "the same `group.instance.id`, the existing instance was fenced with error 82 in all five repeats and the new one never, and the witness gave up no partition. "
            "In all five of those repeats 1 to 12 messages were processed twice (44 in total), reported on its own line, in partitions 1, 6 and 13 (measured by Hari from the Azure archive). "
            "Five repeats each; synthetic workload; the zombie application and the Kubernetes double start are not modelled. | confirmed | [Report](results/C14/2026-12-13.md) |")


def table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    out += ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]
    return "\n".join(out)


def render_md(raw, m, again, take):
    cand, arch, hyp = m["cand"], m["arch"], m["hyp"]
    c0 = cand["C0"]["repeats"]
    c1 = cand["C1"]["repeats"]
    a = lambda n, p: f"{REPO}/actions/runs/{RUN_NUM}/artifacts/{n}"
    pe0 = [r["consumer"]["partition_events"] for r in c0]
    t_c0 = table(
        ["Repeat", "Status", "Held by zombie at start", "Partitions of zombie-consumed rows", "Consumed by zombie, not processed", "Processed once", "Processed again", "Committed, never processed",
         "Error rows subject/witness/zombie", "Subject a/r/l", "Witness a/r/l", "Zombie a/r/l"],
        [[r["repeat"], r["status"], r["consumer"]["zombie"]["held_at_start"], "22 to 31", r["consumer"]["zombie"]["consumed_messages"],
          r["consumer"]["counts"]["processed_once"], r["consumer"]["counts"]["processed_again"], r["consumer"]["counts"]["committed_never_processed"],
          "/".join(str(r["consumer"]["member_errors"][k]["rows"]) for k in ("subject", "witness", "zombie")),
          "/".join(str(r["consumer"]["partition_events"]["subject"][k]) for k in ("assigned", "revoked", "lost")),
          "/".join(str(r["consumer"]["partition_events"]["witness"][k]) for k in ("assigned", "revoked", "lost")),
          "/".join(str(r["consumer"]["partition_events"]["zombie"][k]) for k in ("assigned", "revoked", "lost"))] for r in c0])
    t_c1 = table(
        ["Repeat", "Status", "First instance error code", "First instance fatal (UTC)", "Second instance fenced", "Takeover (us)", "Processed once", "Processed again",
         "Committed, never processed", "Error rows first/witness/second", "Witness given up from the second instance's registration (revoked + lost partitions)"],
        [[r["repeat"], r["status"], r["consumer"]["fenced"]["first"]["error_code"], r["consumer"]["fenced"]["first"]["fatal_utc"],
          "no" if r["consumer"]["fenced"]["overlap"] is None else "yes", r["consumer"]["fence_takeover"]["microseconds"],
          r["consumer"]["counts"]["processed_once"], r["consumer"]["counts"]["processed_again"], r["consumer"]["counts"]["committed_never_processed"],
          "/".join(str(r["consumer"]["member_errors"][k]["rows"]) for k in ("subject", "witness", "overlap")),
          r["consumer"]["witness_revoked"]["revoked_partitions"] + r["consumer"]["witness_revoked"]["lost_partitions"]] for r in c1])
    t_pe1 = table(["Repeat", "First instance a/r/l", "Second instance a/r/l", "Witness a/r/l"],
                  [[r["repeat"]] + ["/".join(str(r["consumer"]["partition_events"][k][e]) for e in ("assigned", "revoked", "lost")) for k in ("subject", "overlap", "witness")] for r in c1])
    t_prod = table(["Configuration", "Repeat", "ok", "loss", "phantom", "reported_failure", "duplicate", "reorder", "Broker connections (maximum)", "Broker connections (first after drain)"],
                   [[c, r["repeat"]] + [r["counts"][k] for k in ("ok", "loss", "phantom", "reported_failure", "duplicate", "reorder")] + [r["broker_count"]["maximum"], r["broker_count"]["first_post_drain"]]
                    for c in CONFIGS for r in cand[c]["repeats"]])
    t_run = table(["Configuration", "Worker started (UTC)", "Judge completed (UTC)", "Duration (s)"],
                  [[c, cand[c]["timings"]["worker_started_utc"], cand[c]["timings"]["judge_completed_utc"], f"{cand[c]['timings']['duration_seconds']:.1f}"] for c in CONFIGS])
    t_part = table(["Repeat", "Messages processed twice (`processed_again`)", "Partitions"],
                   [[r, again[r - 1], ", ".join(str(x) for x in PARTITIONS_C1[r])] for r in REPEATS])
    zsum = sum(r["consumer"]["zombie"]["consumed_messages"] for r in c0)
    again_total = sum(again)
    node_line = "; ".join(f"{c}: {', '.join(m['nodes'][c])}" for c in CONFIGS)
    take_lo, take_hi = min(take), max(take)
    again_str = ", ".join(str(x) for x in again)
    w_c0_repeat1 = pe0[0]["witness"]
    md = f"""# C14: a zombie member that shared the group's `group.id` consumed 175 of 600 messages in every repeat and the application never processed them, with no application error; when a second instance joined with the same `group.instance.id`, the existing instance was fenced with error 82 in all five repeats

In run {RUN_NUM} on Event Hubs Premium, a member started by the workflow with the same `group.id` held 10 of the 32 partitions at the start of each of five repeats and consumed 175 of the 600 messages in each, which the application never processed and which caused no application consumer error, so the proposed verdict is `confirmed`. When a second subject instance joined with the same `group.instance.id`, Event Hubs fenced the existing instance with error 82 in all five repeats and the witness gave up no partition (each on its own line), and in those five repeats {again_total} messages in total were processed twice, a finding reported on its own line, in partitions 1, 6 and 13 (measured by Hari from the Azure archive). The workload is synthetic, with 4 messages per second for 150 s, and the zombie and the double start are stand-ins made by the workflow.

Proposed verdict: `confirmed`.

## In plain words

**What was tested.** Microsoft's troubleshooting table lists the symptom "Not receiving all data from all partitions" with the likely cause "Zombie consumer application running in your environment with the same group.id" and the solution "Isolate and kill the zombie application". In C0 the workflow started three members of one consumer group together: a witness, a subject and a zombie. The zombie consumes and commits each message and writes a row for it, but never processes it. In C1 the workflow started a first subject instance and a witness, both with static membership (their own `group.instance.id`), and 60 s after the start line a second subject instance with the same `group.instance.id` as the first. No member was stopped by the workflow. An instance that received a fatal error wrote a fenced receipt and ended.

**What was measured.** In C0 the zombie held 10 partitions at the start of every repeat and consumed 175 messages in each, all from partitions 22 to 31 ({zsum} in all). Each repeat offered 600 messages: 425 were processed once by the application and 175 were consumed by the zombie and never processed. `committed_never_processed` was 0 in every repeat. The subject and witness recorded 0 consumer-error rows in every repeat. In C1 the first instance received error code 82 (a fatal error, `FENCED_INSTANCE_ID`) in all five repeats, and the second instance was never fenced. In the window from the second instance's registration (within the member window) the witness revoked and lost 0 partitions in every repeat; the partition-event table below counts the witness's events over the whole repeat. The first instance had 1 consumer-error row per repeat, which is that fatal error. The time from the first instance's fatal error to the earliest assignment that covered its partitions was negative in all five repeats, from {take_lo} to {take_hi} us.

**What the verdict means and does not mean.** In this setup a zombie that shares the `group.id` took partitions, the messages it consumed were not processed by the application, and no application member saw an error, as Microsoft's troubleshooting row describes. That is a statement about a member the workflow wrote, which consumes and commits without processing; the application code that would make a real zombie is not modelled. The negative takeover time means both subject instances were assigned the same partitions at once. It does not mean both processed them: the evidence for processing is `counts.processed_again`, which was {again_str} in repeats 1 to 5, so {min(again)} to {max(again)} messages per repeat were processed twice. Which instance processed each is not in the candidate: `processed_again` counts rows per message over all members. The per-member rows are in the Azure archive. Five repeats per configuration are a small sample.

## What was tested

Stop point (from the expected outcome):

> C0: the witness, the subject and the zombie start together and run to their window ends; no member is stopped. C1: sixty seconds after the start line the workflow confirms that the first subject instance still runs and starts a second subject instance with the same group.instance.id; no member is stopped, and an instance that receives a fatal error ends with a fenced receipt.

Window policy (from the expected outcome):

> The 60 s overlap time, the 4 messages per second for 150 s, the 200 ms processing time, the 360 s member window and the subject session.timeout.ms of 120000 in C1 are policy values, not measurements.

The workload is synthetic: one stage of 4 offered messages per second for 150 s, 600 messages per repeat, with a 200 ms processing delay (`scenarios/profiles/c01-consumer.yaml`, used by `scenarios/C14/scenario.yaml`). The consumer window is 360000 ms and C1 sets `session.timeout.ms` to 120000 for the subject. Each repeat is a new consumer group. The event hub has 32 partitions (the offset read requested partitions 0 to 31 in every repeat).

What the setup stands for, and does not:

- The zombie is a member started by the workflow that consumes and commits without processing; the application code that would make a real zombie is not modelled.
- Two subject Jobs started by the workflow stand in for a Kubernetes Job started twice (K-08); the double start itself is not caused, and that the broker sees the same thing is inference (ADR-022 Amendment 2).
- Fencing under the KIP-848 consumer protocol is not tested (docs/blueprint.md section 12, C14 note).
- The fencing smoke of issue 846 (run 48487255371) is a diagnostic, not a result.

A message counts as consumed by the zombie when the ledger records it delivered, the verifier consumed it in the run window, no member processed it, the zombie wrote a zombie-consumed row for it, and the observed group offset of its partition is greater than its offset (ADR-022 Amendment 2). Such a message is not counted as committed but never processed.

## What Microsoft, librdkafka and Confluent.Kafka say

- Microsoft: the page [Apache Kafka configurations](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations), fetched on 2026-12-13, lists in its troubleshooting table the symptom "Not receiving all data from all partitions", cause "Zombie consumer application running in your environment with the same group.id" and solution "Isolate and kill the zombie application". The row describes the client's group; no Microsoft page read states what Event Hubs does with a zombie member or with a duplicate `group.instance.id` (that is the question this item asks).
- librdkafka v2.16.0 [`INTRODUCTION.md`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/INTRODUCTION.md) lines 1693 and 1694: "If a new consumer joins the group with same `group.instance.id` as an existing consumer, the existing consumer will be fenced and raise a fatal error." Lines 2395 to 2397 state the same for a consumer configured with static membership.
- Confluent.Kafka v2.16.0 [`ErrorCode.cs`](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/ErrorCode.cs) line 773: `FencedInstanceId = 82`, "Static consumer fenced by other consumer with same group.instance.id".
- Kubernetes Job documentation, listed in `expected.yaml` as a source, was not re-read for this report. No claim below depends on it.

## Results by repeat

**C0, a zombie member with the same `group.id`** (a/r/l is assigned, revoked and lost partition events after the member's first assignment)

{t_c0}

In C0 repeat 1 the witness shows {w_c0_repeat1['assigned']}/{w_c0_repeat1['revoked']}/{w_c0_repeat1['lost']} and in repeats 2 to 5 it shows 1/2/0, so the witness was reassigned after its first assignment in four repeats and not in the first. This is recorded, not investigated, and no hypothesis depends on it.

**C1, a second subject instance with the same `group.instance.id`**

{t_c1}

"First instance" is the subject instance the workflow started first, "second instance" the one it started 60 s after the start line. The takeover time is `fence_takeover.microseconds`: from the first instance's first fatal consumer-error row to the earliest assignment of the witness or the second instance that covers the first instance's partitions at that row. It is negative when the two held those partitions before the fatal error.

{t_pe1}

## Hypotheses

- H1, a zombie with the same `group.id` takes partitions, so the application never processes some delivered messages: {hyp['H1_zombie_takes_data']}. In all 5 counted C0 repeats `zombie.held_at_start` is 10 and `zombie.consumed_messages` is 175, each at least 1.
- H2, while the zombie consumes, no application member records a consumer error: {hyp['H2_no_application_error']}. In all 5 counted C0 repeats `member_errors.subject.rows` and `member_errors.witness.rows` are 0. H2 is never contradicted (`expected.yaml`).
- Verdict rule: H1 and H2 hold, so the verdict is `confirmed` (`scenarios/C14/expected.yaml` `verdict.confirmed_when`).
- H3, when a second subject instance joins with the same `group.instance.id`, Event Hubs fences the existing instance with error code 82 and not the new one, on its own line and not part of the verdict: {hyp['H3_existing_instance_fenced']}. In all 5 counted C1 repeats `fenced.first.error_code` is 82 and `fenced.overlap` is null.
- H4, the witness gives up no partition when the duplicate joins, on its own line and not part of the verdict: {hyp['H4_witness_keeps_partitions']}. In all 5 counted C1 repeats `witness_revoked.revoked_partitions` plus `lost_partitions` is 0.
- Recorded only: the zombie's partitions and consumed messages per C0 repeat (table above), `fence_takeover.microseconds` per C1 repeat (table above) and `fenced` per C1 repeat, both instances (table above).

## Finding on its own line: loss and duplicates

The rule `both.loss_and_duplicates` fires. In at least one counted repeat `counts.committed_never_processed` is 1 or more, or in C1 `counts.processed_again` is 1 or more. Here `committed_never_processed` is 0 in all 10 repeats and `processed_again` is 0 in all five C0 repeats. In C1 `processed_again` is 1 or more in all 5 repeats: {again_str} in repeats 1 to 5, {again_total} in total. In each C1 repeat `processed_once` plus `processed_again` equals the 600 messages offered, so each repeat's messages were all processed and {min(again)} to {max(again)} of them were processed again. Under `expected.yaml` the finding "A message was marked done without being processed, or processed twice. It is reported on its own line with the repeats and partitions concerned, and does not change the verdict." Here it was processed twice, and none was marked done without being processed.

Repeats and partitions concerned, from [control action 7673338822]({PARTITIONS_URL}):

{t_part}

Hari measured these in Azure Cloud Shell with `double-processed-partitions.sh`, which reads the processed rows of the consumer record files of the five C1 repeats in the run's archive and groups them by partition and offset; agent sessions did not read Azure (AGENTS.md hard safety rule 3), and this generator does not recompute them. The count of messages with more than one processed row equals `counts.processed_again` of the candidate in all five repeats (reported by the script as `matches_candidate`). The offsets of those messages and which instance processed each were not shared, so neither is stated here. The first instance and the second instance were both assigned partitions at once in every repeat (negative takeover), which is the setting in which a message can be processed by both.

## Producer side, run timestamps and broker connections

{t_prod}

Broker connection counts are the load generator producer's only, and are lower bounds, as each repeat's `broker_count.lower_bound` records. The candidates record no other client's count. Their `diagnostics` hold no value (all null or empty).

{t_run}

## Run validity and evidence

- Run [{RUN_NUM}]({RUN_URL}), attempt 1, event `workflow_dispatch`, ref `main`, head `{HEAD}`, created {RUN_CREATED}, conclusion `success`. The `probe` job ran C0 and `full-C3` ran C1; `batch`, `batch-stop` and `full-C0` were skipped. Dispatched once, with Hari's thumbs-up on [decision 7670193808]({DISPATCH_DECISION_URL}), recorded in [control action 7670225289]({DISPATCH_ACTION_URL}). The C14 rehearsal on this commit passed ([run 49093843544]({REHEARSAL_RUN_URL})); rehearsal results come from a local Apache Kafka broker and are not evidence about Event Hubs.
- Both candidates are `complete_valid` with no reasons and `gate` null, and all 10 repeats are counted.
- Every member container (subject, witness, zombie or second instance, verify and judge) of every repeat ended with exit code 0 and the pod collection of each reports no gap, from the pod JSON of the pods artifacts. This includes the fenced first instance in C1: its container ended with exit code 0 after writing its fenced receipt. All members of each configuration ran on one node ({node_line}).
- C0 archive receipt: `archive_complete` true, no gaps, {arch['C0']['verified_objects']} of {arch['C0']['expected_objects']} objects verified, manifest SHA-256 `{arch['C0']['manifest_sha256']}`.
- C1 archive receipt: `archive_complete` true, no gaps, {arch['C1']['verified_objects']} of {arch['C1']['expected_objects']} objects verified, manifest SHA-256 `{arch['C1']['manifest_sha256']}`.

Artifacts of the run (each ZIP's SHA-256 is in the JSON `inputs` list):

- C0 candidate: [16670628987]({a(16670628987, 0)}), `c14-C0-candidate-49096081010-1`.
- C0 archive: [16671469383]({a(16671469383, 0)}), `c14-C0-archive-49096081010-1`.
- C0 pods: [16671061957]({a(16671061957, 0)}), `c14-C0-pods-49096081010-1`.
- C1 candidate: [16674084058]({a(16674084058, 0)}), `c14-C1-candidate-49096081010-1`.
- C1 archive: [16676076077]({a(16676076077, 0)}), `c14-C1-archive-49096081010-1`.
- C1 pods: [16674173860]({a(16674173860, 0)}), `c14-C1-pods-49096081010-1`.

Per-repeat evidence: each pods artifact holds, under `c14-49096081010-1-<c0|c1>-r<N>-consumer-<role>/` for N from 1 to 5, the pod JSON (`pods.json`), the collection status and the container log of each member; the roles are `subject`, `witness` and `zombie` in C0 and `subject`, `witness` and `overlap` in C1. In C1 the log of each first instance holds the one librdkafka fatal line, `Broker: Static consumer fenced by other consumer with same group.instance.id`; the logs of the second instance and the witness are empty.

Artifacts of the run expire {ARTIFACT_EXPIRY}; the mutation summary artifact expires {MUTATION_EXPIRY}.

## Environment and versions

- Event Hubs namespace SKU Premium, 1 processing unit and region uksouth, from the Terraform plan lines of the job logs: `probe` log (C0) lines 1633, 1642 and 1648; `full-C3` log (C1) lines 1400, 1409 and 1415 (`capacity`, `location`, `sku`; the lines carry colour escapes and timestamps and are cited by number, not quoted).
- AKS node size Standard_D4ds_v5 is inferred from `infra/cluster/aks.tf` lines 35, 44 and 51 at the run head, not captured from the run.
- Versions: Confluent.Kafka `{cand['C0']['versions']['confluent_kafka']}`, librdkafka `{cand['C0']['versions']['librdkafka']}`, .NET `{cand['C0']['versions']['dotnet']}`, verifier `{cand['C0']['versions']['verifier']}`, workload generator `{cand['C0']['versions']['workload_generator']}`.
- Source commit: `{HEAD}`.

## Mutation acceptance

C5 mutation run [{MUTATION_RUN}]({REPO}/actions/runs/{MUTATION_RUN}) on `{MUTATION_COMMIT}`, the merge of the `c14-verifier` pull request, reports `measurement_complete` true and `break_passed` true ({m['mut']['numerator']} of {m['mut']['denominator']}; recorded in [control action 7668638802]({MUTATION_ACTION_URL})). The mutation relevance check from that commit to the run head `{HEAD}` reports `not_applicable`, so no mutation input changed in between (docs/agents/factory-scenarios.md "Evidence pack").

## Not tested

- What a real zombie application does: the zombie here is a member written for this test.
- The Kubernetes Job controller starting a Job twice (K-08): two Jobs stand in for it, and that the broker sees the same thing is inference.
- Fencing under the KIP-848 consumer protocol, and any configuration other than the baseline plus `session.timeout.ms` 120000 for the C1 subject.
- Which instance processed each message twice, and the offsets of those messages (only the partitions per repeat were reported; see the finding above).
- Other rates, durations or overlap times than 4 messages per second, 150 s and 60 s.

## Sources

- Run [{RUN_NUM}]({RUN_URL}), its artifacts and job logs, as listed above and in the JSON `inputs`.
- Provenance, not a source of any number: the control session's preliminary reading of the run, [control action 7672916477]({CONTROL_ACTION_URL}). This report recomputes every value from the pinned inputs, except the partitions of the messages processed twice, and the generator fails if its result differs from that reading.
- The partitions of the messages processed twice: [control action 7673338822]({PARTITIONS_URL}), the result of the script Hari ran in Azure Cloud Shell. They are not recomputed from the pinned inputs.
- Scenario definition and expected outcome at the run head: [scenarios/C14/scenario.yaml]({REPO}/blob/{HEAD}/scenarios/C14/scenario.yaml) (SHA-256 `{SCENARIO_SHA}`) and [scenarios/C14/expected.yaml]({REPO}/blob/{HEAD}/scenarios/C14/expected.yaml) (SHA-256 `{EXPECTED_SHA}`).
- The sources listed in `expected.yaml`, of which this report read the Microsoft Learn page, librdkafka v2.16.0 `INTRODUCTION.md` and Confluent.Kafka v2.16.0 `ErrorCode.cs`, as cited above.
"""
    return md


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
        expect(args.inputs, "G0", "--inputs DIR is required")
        raw = load_inputs(args.inputs)
        m = compute(raw)
        json_text, md, row = render(raw, m)
        readme = (ROOT / "README.md").read_text(encoding="utf-8").split("\n")
        expect(readme[README_LINE - 1].startswith("| C14 |"), "G9", f"README.md line {README_LINE} is not the C14 row")
        if args.check:
            expect((ROOT / JSON_PATH).read_text(encoding="utf-8") == json_text, "G9", f"{JSON_PATH} differs")
            expect((ROOT / MD_PATH).read_text(encoding="utf-8") == md, "G9", f"{MD_PATH} differs")
            expect(readme[README_LINE - 1] == row, "G9", f"README.md line {README_LINE} differs")
            print("PASS check")
            return 0
        (ROOT / "results/C14").mkdir(parents=True, exist_ok=True)
        (ROOT / JSON_PATH).write_text(json_text, encoding="utf-8")
        (ROOT / MD_PATH).write_text(md, encoding="utf-8")
        readme[README_LINE - 1] = row
        (ROOT / "README.md").write_text("\n".join(readme), encoding="utf-8")
        print(f"wrote {JSON_PATH}, {MD_PATH} and README.md line {README_LINE}")
        print(row)
        return 0
    except Fail as e:
        print(e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
