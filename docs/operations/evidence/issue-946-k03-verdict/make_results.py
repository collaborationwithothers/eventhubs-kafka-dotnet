#!/usr/bin/env python3
"""Writes the K03-consumer evidence pack and proposed verdict for scenario.yml run 51026268123.

Run it with `python3 -I`. The inputs are the six artifact ZIPs and two job logs of the run and the summary ZIPs of the
two C5 mutation runs of the publication gates, all downloaded to one directory outside the repository (INPUT_FILES
names the files).

  make_results.py --inputs DIR               check everything, write results/K03/2026-12-22.json and .md, and print
                                             the consumer text of the K03 row of README.md
  make_results.py --inputs DIR --check       re-render, require byte equality with those two files, and check the parts
                                             of README.md line 81 that belong to this dispatch
  make_results.py --self-test                check the rule predicates and the README.md line 81 checks

This script never writes README.md. Later K03 dispatches share line 81 and add their own results to it. `--check`
requires only that the line starts with the consumer text, that its verdict cell has the entry `consumer: confirmed`
and that its report cell links results/K03/2026-12-22.md. It does not judge the rest of the line.

Every measured number in the files is computed here from the pinned inputs and the rules of scenarios/K03/expected.yaml.
Typed values are not guarded by --check: the job windows, the cited line numbers of the sources, the mutation relevance
result, the `prove` result, and two values that the control session derived from objects Hari downloaded from the
Azure archive: the partition rows, and the 40 messages between the window start and the witness's first message on
partition 12. Each was read by hand and is recorded in receipt.md. The counts of skipped messages in the sentence about
the commit rows (113, and 39, 36 and 38) are also typed, from the issue 977 analysis (issue 989). A failure prints `FAIL <check>: <reason>` and
exits 1. The generator reads no network and holds no secret.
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
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

ROOT = pathlib.Path(__file__).resolve().parents[4]
REPO = "https://github.com/collaborationwithothers/eventhubs-kafka-dotnet"
RUN_NUM = 51026268123
RUN_URL = f"{REPO}/actions/runs/{RUN_NUM}"
RUN_ID = "k03-51026268123-1"
HEAD = "98de1552251e51ebf25544ce02df58135b6c0de8"
FULL_COMMIT = "fd1084d1623f31835d7d8e13dc4f641b7911d38f"
RUN_CREATED = "2026-12-22T09:48:21Z"
ARTIFACT_EXPIRY = "2027-03-22T09:48:22Z"
JSON_PATH = "results/K03/2026-12-22.json"
MD_PATH = "results/K03/2026-12-22.md"
README_LINE = 81
CONSUMER_END = "no other limit was tested."
VERDICT_ENTRY = "consumer: confirmed"
ISSUE = f"{REPO}/issues/946"
READING_URL = f"{ISSUE}#issuecomment-7952327706"
PARTITIONS_URL = f"{ISSUE}#issuecomment-7954863737"
PROVE_URL = f"{ISSUE}#issuecomment-7958297895"
COVERAGE_URL = f"{ISSUE}#issuecomment-7952368404"
APPROVAL_URL = f"{ISSUE}#issuecomment-7954637933"
DOWNLOAD_LIST_URL = f"{ISSUE}#issuecomment-7954647065"
MUTATION_RELEVANCE = {"reasons": [], "status": "not_applicable"}

EXPECTED_PATH = "scenarios/K03/expected.yaml"
SCENARIO_PATH = "scenarios/K03/scenario.yaml"
PROFILE_PATH = "scenarios/profiles/k03-consumer.yaml"
SCENARIO_FILES = {
    EXPECTED_PATH: "403f66ad1b7658c701aea748650473c137f9860e65cf2d1af24ff29e14f68eb0",
    SCENARIO_PATH: "a2d38ca828e6ed56e130475d5faa6b162c91aac555c8c29da3826de2c34adac5",
    PROFILE_PATH: "485e07ac9d0f31de58ff98adf03e4a2d88a3e657d32c1c9c532008522d53635d",
}
CONFIGS = ("C0", "C1")
REPEATS = [1, 2, 3, 4, 5]
MEMBERS = ("subject", "witness")
MEMORY_FIELDS = ("memory_current_max", "memory_peak_max", "gc_committed_bytes_max", "gc_heap_size_bytes_max",
                 "gc_total_memory_bytes_max", "outside_gc_bytes")
PARTITION_COUNT = 32

# key -> (file name in the inputs directory, SHA-256, description, source)
INPUT_FILES = {
    "c0cand": ("k03-C0-candidate-51026268123-1.zip", "baea953b78c297f99657dd41be72dc685d3e16f84f7f9d2d5e726e1e78049ace",
               "C0 candidate artifact ZIP", 17539217180),
    "c1cand": ("k03-C1-candidate-51026268123-1.zip", "dcb01ad234f3db5f0bf188021b6252e97ae95c1e9fb157720065873ec65ead7e",
               "C1 candidate artifact ZIP", 17545804288),
    "c0arch": ("k03-C0-archive-51026268123-1.zip", "21af0070a89e74b655878420770f172b68f793fc1c6a764b279abee37f032710",
               "C0 archive artifact ZIP", 17542060369),
    "c1arch": ("k03-C1-archive-51026268123-1.zip", "9031d7b1d320f897ac4c4d3b45f3b8d6e351e3250318dd6cb92f9bff2878b5b7",
               "C1 archive artifact ZIP", 17547942871),
    "c0pods": ("k03-C0-pods-51026268123-1.zip", "dcbbc75968df77d3ec0305ba8731bec55e75e7fe879c1e9441240f29ff919bdd",
               "C0 pods artifact ZIP", 17538962499),
    "c1pods": ("k03-C1-pods-51026268123-1.zip", "e403d750c221aefd7a1d70773e8ccb9ed442ba68393a21a6420f9dcb43496276",
               "C1 pods artifact ZIP", 17546443054),
    "probelog": ("probe.log", "34a4b0e7668f6ae09a6fd51e7d3f8e45b6c2be9e1cdb44d8ebed0cad6ed92fdc", "probe job log (C0)", None),
    "fulllog": ("full-C3.log", "69c79cba7e4d91ce3c60f8fe69cecca9b74e302d4aa71c0e4256c7f72fa4dd66", "full-C3 job log (C1)", None),
    "mutfast": ("c5-summary-51015676009-1.zip", "4bdc6890526d2595d43add3800c4a262a9f6cd021358d9d9a4ca842f649aeb7a",
                "C5 mutation summary ZIP, fast suite", 17533475899),
    "mutfull": ("c5-summary-51067286155-1.zip", "28b8623f6aeb69d6d26ea82c70f8b3478ec733593f1a19b1d3237b84f3f1ae39",
                "C5 mutation summary ZIP, full suite", 17565785310),
}
JOBS = {"probe": (157538587242, "C0", "2026-12-22T10:08:26Z", "2026-12-22T11:26:12Z", "probelog"),
        "full-C3": (157604063442, "C1", "2026-12-22T11:46:16Z", "2026-12-22T12:57:51Z", "fulllog")}
# Terraform plan lines of the job logs (colour escapes stripped): the resource line, then line number -> required token.
LOG_LINES = {
    "probelog": (1604, {1607: "capacity", 1616: "uksouth", 1622: "Premium"}),
    "fulllog": (1393, {1396: "capacity", 1405: "uksouth", 1411: "Premium"}),
}
AKS_LINE = 44
MUTATION = {
    "fast": dict(key="mutfast", run=51015676009, commit=HEAD),
    "full": dict(key="mutfull", run=51067286155, commit=FULL_COMMIT),
}

# Memory limit and ending each consumer pod must show: (limit text, limit in bytes, phase, container reason, exit code).
FULL_LIMIT = ("4Gi", 4294967296, "Succeeded", "Completed", 0)
LOW_LIMIT = ("192Mi", 201326592, "Failed", "OOMKilled", 137)

# The control session's reading of the run (control action 7952327706), held as a check. Per repeat: subject limit MiB,
# ending, processed rows, error rows, memory_peak max, GC committed max and outside_gc in whole MiB; witness ending,
# processed rows, error rows.
DONE, KILLED = "completion_receipt", "oom_killed"
R5 = {
    "C0": [(4096, DONE, 900, 0, 288, 148, 139, DONE, 900, 0), (4096, DONE, 900, 0, 262, 128, 139, DONE, 900, 0),
           (4096, DONE, 900, 0, 263, 132, 130, DONE, 900, 0), (4096, DONE, 900, 0, 252, 119, 139, DONE, 900, 0),
           (4096, DONE, 900, 0, 271, 134, 137, DONE, 900, 0)],
    "C1": [(192, KILLED, 138, 0, 189, 55, 134, DONE, 1641, 0), (192, KILLED, 140, 0, 191, 55, 136, DONE, 1635, 0),
           (192, KILLED, 139, 0, 191, 55, 136, DONE, 1641, 0), (192, KILLED, 143, 0, 191, 108, 83, DONE, 1666, 0),
           (192, KILLED, 142, 0, 191, 55, 135, DONE, 1664, 0)],
}
R5_READING = ("holds", "holds")

# C1 repeat -> partition -> messages marked done without being processed, from control action 7954863737. Agent sessions
# did not read Azure, so the generator checks only that the rows agree with the candidates' totals.
PARTITION_ROWS = {1: {"12": 39}, 2: {"12": 36}, 3: {"12": 38}}

EXPECTED_CNP = {"C0": [0, 0, 0, 0, 0], "C1": [39, 36, 38, 0, 0]}
WORDS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")


class Fail(Exception):
    pass


def expect(cond, name, why):
    if not cond:
        raise Fail(f"FAIL {name}: {why}")


# ---------------------------------------------------------------------------------------------------------------
# Rules of scenarios/K03/expected.yaml, one predicate each. A repeat is a dict with counted (bool), the k03 values the
# predicate reads and committed_never_processed, so --self-test can drive each one.
# ---------------------------------------------------------------------------------------------------------------

def n_counted(reps):
    return sum(1 for r in reps if r["counted"])


def all_counted(reps):
    return len(reps) == 5 and n_counted(reps) == 5


def h1(c0, c1):
    """The holds rule is tested first; contradicted reads C1 alone; anything else is inconclusive."""
    if all_counted(c0) and all_counted(c1) and all(r["subject"]["ending"] == DONE for r in c0) and \
            all(r["subject"]["ending"] == KILLED and r["subject"]["processed_rows"] >= 1 for r in c1):
        return "holds"
    if all_counted(c1) and any(r["subject"]["ending"] == DONE for r in c1):
        return "contradicted"
    return "inconclusive"


def h2(h1_result, c1):
    """Reads the subject's error rows only; the witness's are recorded only."""
    if h1_result != "holds":
        return "not_tested"
    return "contradicted" if any(r["subject"]["error_rows"] >= 1 for r in c1) else "holds"


def verdict(c0, c1, r1, r2):
    if n_counted(c0) < 5 or n_counted(c1) < 5 or r1 == "inconclusive":
        return None
    if r1 == "contradicted":
        return "untestable"
    if r1 == "holds" and r2 == "holds":
        return "confirmed"
    if r1 == "holds" and r2 == "contradicted":
        return "contradicted"
    return None


def cnp_present(reps):
    return any(r["counted"] and r["committed_never_processed"] >= 1 for r in reps)


def check_partitions(rows, count):
    expect(all(re.fullmatch(r"0|[1-9]\d*", p) and int(p) < PARTITION_COUNT for p in rows), "R8", f"partition outside 0 to 31 in {rows}")
    expect(all(n >= 1 for n in rows.values()), "R8", f"count below 1 in {rows}")
    expect(sum(rows.values()) == count, "R8", f"rows {rows} do not sum to {count}")


def mib(b, step="0.1"):
    return str((Decimal(b) / 1048576).quantize(Decimal(step), rounding=ROUND_HALF_UP))


def whole_mib(b):
    return int(mib(b, "1"))


def rep(counted=True, ending=KILLED, rows=140, err=0, w_err=0, cnp=0):
    """A repeat whose values are those of this run unless a case changes one, so no other field masks the case."""
    return {"counted": counted, "subject": {"ending": ending, "processed_rows": rows, "error_rows": err},
            "witness": {"ending": DONE, "processed_rows": 1641, "error_rows": w_err}, "committed_never_processed": cnp}


def self_test():
    n = 0

    def check(cond, name):
        nonlocal n
        n += 1
        expect(cond, name, "predicate case failed")

    def rejected(rows, count):
        try:
            check_partitions(rows, count)
        except Fail:
            return True
        return False

    def c0(at=None):
        """Five C0 repeats; `at` replaces the repeats it names."""
        return [(at or {}).get(i, rep(ending=DONE, rows=900)) for i in REPEATS]

    def c1(at=None, **kw):
        return [(at or {}).get(i, rep(**kw)) for i in REPEATS]

    base0 = c0()
    check(h1(base0, c1(rows=1)) == "holds", "R3.1 processed_rows 1")
    check(h1(base0, c1({2: rep(rows=0)}, rows=1)) == "inconclusive", "R3.1 repeat 2 processed_rows 0")
    check(h1(base0, c1(rows=2)) == "holds", "R3.1 processed_rows 2")
    check(h1(base0, c1({3: rep(ending=DONE)})) == "contradicted", "R3.1 C1 repeat 3 completed")
    check(h1(c0({4: rep(ending=KILLED, rows=900)}), c1(rows=140)) == "inconclusive", "R3.1 C0 repeat 4 killed")
    check(h1(base0, c1({5: rep(counted=False)})) == "inconclusive", "R3.1 four C1 counted")
    check(h1(base0, c1({3: rep(ending=DONE), 5: rep(counted=False)})) == "inconclusive", "R3.1 four C1 counted, one completed")
    check(h1([], []) == "inconclusive", "R3.1 no repeats")
    check(h1(c0({1: rep(counted=False, ending=DONE, rows=900)}), c1()) == "inconclusive", "R3.1 four C0 counted")
    check(h2("holds", c1()) == "holds", "R3.2 no error rows")
    check(h2("holds", c1({5: rep(err=1)})) == "contradicted", "R3.2 repeat 5 one error row")
    check(h2("inconclusive", c1()) == "not_tested", "R3.2 H1 inconclusive")
    check(h2("contradicted", c1({1: rep(err=1)})) == "not_tested", "R3.2 H1 contradicted")
    check(h2("holds", c1(w_err=1)) == "holds", "R3.2 witness error rows only")
    check(verdict(base0, c1(), "holds", "holds") == "confirmed", "R4 confirmed")
    check(verdict(base0, c1(), "holds", "contradicted") == "contradicted", "R4 contradicted")
    check(verdict(base0, c1(), "contradicted", "not_tested") == "untestable", "R4 untestable")
    check(verdict(base0, c1(), "inconclusive", "not_tested") is None, "R4 H1 inconclusive")
    check(verdict(c0({1: rep(counted=False, ending=DONE, rows=900)}), c1(rows=1), "holds", "holds") is None, "R4 four C0 counted")
    check(cnp_present(base0 + c1()) is False, "R3.3 all zero")
    check(cnp_present(base0 + c1({4: rep(cnp=1)})) is True, "R3.3 one in C1 repeat 4")
    check(cnp_present([]) is False, "R3.3 no repeats")
    check(not rejected({"12": 39}, 39), "R8 sum equal")
    check(rejected({"12": 38}, 39), "R8 sum one below")
    check(rejected({"12": 40}, 39), "R8 sum one above")
    check(not rejected({"0": 1, "31": 1}, 2), "R8 partitions 0 and 31, counts 1")
    check(rejected({"32": 39}, 39), "R8 partition 32")
    check(rejected({"12": 39, "13": 0}, 39), "R8 count 0")
    check(rejected({}, 39), "R8 no rows")
    for b, want in ((86507520, "82.5"), (140603392, "134.1"), (201326592, "192.0"), (150994944, "144.0"), (0, "0.0"),
                    (262144, "0.3"), (52428, "0.0")):
        check(mib(b) == want, f"3.3.3 {b} bytes")
    check(whole_mib(86507520) == 83, "R5 half up to whole MiB")
    text = consumer_text({"life": "53 to 61", "rows": "138 to 143", "out1": "82.5 to 136.1", "out0": "129.7 to 139.4",
                          "hit_repeats": "three", "hit": "36 to 39"})
    every = ["consumer text", "verdict cell", "report cell"]

    def line(text=text, more=" Producer: other text.", verdicts=VERDICT_ENTRY, report=f"[Report]({MD_PATH})"):
        return f"{text}{more} | {verdicts} | {report} |"

    today = (ROOT / "README.md").read_text(encoding="utf-8").split("\n")[README_LINE - 1]
    check(text.startswith("| K03 |") and text.endswith(CONSUMER_END), "989 consumer text bounds")
    check(readme_problems(today, text) == [], "989 committed README line")
    check(readme_problems("", text) == every, "989 empty line")
    check(readme_problems(line(more=""), text) == [], "989 nothing after the consumer text")
    check(readme_problems(line(more=" Anything | with a pipe."), text) == [], "989 rest of the line not judged")
    check(readme_problems(line(text=text[:-1]), text) == ["consumer text"], "989 consumer text one character short")
    check(readme_problems(line(text=text.replace("36 to 39", "36 to 40")), text) == ["consumer text"],
          "989 consumer number changed")
    check(readme_problems(" " + line(), text) == ["consumer text"], "989 text before the consumer text")
    check(readme_problems(line(verdicts=f"producer: confirmed; {VERDICT_ENTRY}; heap limit: confirmed"), text) == [],
          "989 verdict entry among others")
    for verdicts in ("", "consumer: contradicted", "consumer: confirmed later", "producer: confirmed"):
        check(readme_problems(line(more=f" {VERDICT_ENTRY};", verdicts=verdicts), text) == ["verdict cell"],
              f"989 verdict cell {verdicts!r}")
    check(readme_problems(line(report=f"[A](results/K03/2026-12-25.md), [B]({MD_PATH})"), text) == [],
          "989 report link among others")
    for report in ("", "[Report](results/K03/2026-12-25.md)", MD_PATH):
        check(readme_problems(line(more=f" [Report]({MD_PATH})", report=report), text) == ["report cell"],
              f"989 report cell {report!r}")
    print(f"PASS self-test: {n} predicate checks")


# ---------------------------------------------------------------------------------------------------------------
# Inputs
# ---------------------------------------------------------------------------------------------------------------

def sha256(data):
    return hashlib.sha256(data).hexdigest()


def load_inputs(directory):
    raw = {}
    for key, (name, pin, _, _) in INPUT_FILES.items():
        path = pathlib.Path(directory) / name
        expect(path.is_file(), "R1.1", f"missing input {name}")
        raw[key] = path.read_bytes()
        expect(sha256(raw[key]) == pin, "R1.1", f"{name} hash {sha256(raw[key])} differs from its pin")
    return raw


def zip_files(data):
    z = zipfile.ZipFile(io.BytesIO(data))
    return {n: z.read(n) for n in z.namelist() if not n.endswith("/")}


def git_show(commit, path):
    return subprocess.run(["git", "show", f"{commit}:{path}"], cwd=ROOT, capture_output=True, check=True).stdout


def pods_view(files):
    """(repeat, member) -> the pod facts the pack publishes, from each consumer Job folder's pods.json."""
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
        stamp = lambda key: datetime.strptime(ended[key], "%Y-%m-%dT%H:%M:%SZ")
        expect("startedAt" in ended and "finishedAt" in ended, "R2", f"{folder} container has not ended")
        out[int(m.group(2)), m.group(3)] = {
            "container": {"phase": status["phase"], "reason": ended["reason"], "exit_code": ended["exitCode"],
                          "started_at": ended["startedAt"], "finished_at": ended["finishedAt"],
                          "lifetime_seconds": int((stamp("finishedAt") - stamp("startedAt")).total_seconds()),
                          "memory_limit": limits["memory"], "cpu_limit": limits["cpu"]},
            "pods_json": name, "log": logs[0], "log_bytes": len(files[logs[0]]), "node": spec["nodeName"]}
    return out


def rule_view(candidate):
    out = []
    for r in candidate["repeats"]:
        row = {"counted": r["status"] == "complete_valid", "committed_never_processed": r["consumer"]["counts"]["committed_never_processed"]}
        for mem in MEMBERS:
            k = r["consumer"]["k03"][mem]
            row[mem] = {"ending": k["ending"], "processed_rows": k["processed_rows"], "error_rows": k["consumer_errors"]["rows"]}
        out.append(row)
    return out


def compute(raw):
    cand = {c: json.loads(zip_files(raw[f"{c.lower()}cand"])["candidate.json"]) for c in CONFIGS}
    for c in CONFIGS:
        d = cand[c]
        expect(d["scenario_id"] == "K03" and d["configuration_id"] == c and d["run_id"] == RUN_ID, "R2", f"{c} identity")
        expect(d["source_commit"] == HEAD and d["synthetic"] is True, "R2", f"{c} source commit or synthetic flag")
        expect(d["status"] == "complete_valid" and d["gate"] is None, "R2", f"{c} status or gate")
        expect([r["repeat"] for r in d["repeats"]] == REPEATS, "R2", f"{c} repeat slots")
        for r in d["repeats"]:
            expect(r["status"] == "complete_valid" and r["consumer"]["status"] == "complete_valid", "R2", f"{c} r{r['repeat']} status")
    expect(cand["C0"]["versions"] == cand["C1"]["versions"], "3.2", "versions differ between C0 and C1")

    arch = {}
    for c in CONFIGS:
        data = zip_files(raw[f"{c.lower()}arch"])["archive-manifest.json"]
        man = json.loads(data)
        expect(man["archive_complete"] is True and man["gaps"] == [], "R2", f"{c} archive manifest incomplete")
        index = [o for o in man["objects"] if o["kind"] == "native_monitoring_index" and "-consumer-subject/" in o["source"]["name"]]
        expect(sorted(o["repeat"] for o in index) == REPEATS, "3.2", f"{c} subject native-monitoring index objects")
        arch[c] = {"archive_complete": True, "gaps": [], "objects": len(man["objects"]), "manifest_sha256": sha256(data),
                   "subject_native_monitoring_index": [{"repeat": o["repeat"], "state": o["state"], "gap_code": o["gap_code"]}
                                                       for o in sorted(index, key=lambda o: o["repeat"])]}
    expect(all(o["state"] == "missing" and o["gap_code"] == "subject_oom_killed" for o in arch["C1"]["subject_native_monitoring_index"]),
           "R7", "C1 subject native-monitoring index state")

    pods = {c: pods_view(zip_files(raw[f"{c.lower()}pods"])) for c in CONFIGS}
    for c in CONFIGS:
        expect(sorted(pods[c]) == [(r, m) for r in REPEATS for m in MEMBERS], "R2", f"{c} consumer pods {sorted(pods[c])}")
        for (r, mem), v in pods[c].items():
            text, size, phase, reason, code = LOW_LIMIT if (c, mem) == ("C1", "subject") else FULL_LIMIT
            p, where = v["container"], f"{c} r{r} {mem}"
            expect((p["phase"], p["reason"], p["exit_code"]) == (phase, reason, code), "R2", f"{where} ending {p}")
            expect((p["memory_limit"], p["cpu_limit"]) == (text, "1500m"), "R2", f"{where} limits {p}")
            expect(cand[c]["repeats"][r - 1]["consumer"]["k03"][mem]["memory_max"] == str(size), "R2", f"{where} memory_max")
            expect(v["log_bytes"] == 0, "R7", f"{where} consumer log is not empty")

    v0, v1 = rule_view(cand["C0"]), rule_view(cand["C1"])
    r1 = h1(v0, v1)
    r2 = h2(r1, v1)
    prop = verdict(v0, v1, r1, r2)
    present = cnp_present(v0 + v1)

    for c in CONFIGS:
        for r, want in zip(cand[c]["repeats"], R5[c]):
            s, w = r["consumer"]["k03"]["subject"], r["consumer"]["k03"]["witness"]
            got = (int(s["memory_max"]) // 1048576, s["ending"], s["processed_rows"], s["consumer_errors"]["rows"],
                   whole_mib(s["memory"]["memory_peak_max"]), whole_mib(s["memory"]["gc_committed_bytes_max"]),
                   whole_mib(s["memory"]["outside_gc_bytes"]), w["ending"], w["processed_rows"], w["consumer_errors"]["rows"])
            expect(got == want, "R5", f"{c} repeat {r['repeat']} differs from control action 7952327706: {got} against {want}")
    expect((r1, r2) == R5_READING, "R5", f"H1 {r1} and H2 {r2} differ from the control session's reading")

    cnp = {c: [r["consumer"]["counts"]["committed_never_processed"] for r in cand[c]["repeats"]] for c in CONFIGS}
    expect(prop == "confirmed" and present is True and cnp == EXPECTED_CNP, "R7",
           f"outcome {prop}, present {present}, counts {cnp} is not the one the plan's text assumes")
    expect(sorted(PARTITION_ROWS) == [i for i, x in zip(REPEATS, cnp["C1"]) if x], "R8", "partition rows cover other repeats")
    for r, rows in PARTITION_ROWS.items():
        check_partitions(rows, cnp["C1"][r - 1])

    # The report says these in prose for every member or repeat, so each is required here.
    for c in CONFIGS:
        for r in cand[c]["repeats"]:
            for mem in MEMBERS:
                k, where = r["consumer"]["k03"][mem], f"{c} r{r['repeat']} {mem}"
                expect(k["memory"]["events_last"] == {"max": 0, "oom": 0, "oom_kill": 0}, "R7", f"{where} memory.events")
                expect(k["server_gc"] is False, "R7", f"{where} server_gc")
                expect(k["gc_total_available_memory_bytes"] * 4 == int(k["memory_max"]) * 3, "R7", f"{where} GC available memory")
                expect(k["consumer_errors"] == {"rows": 0, "fatal_rows": 0, "codes": []}, "R7", f"{where} consumer errors")
            expect(r["counts"]["ok"] == 1800 and all(r["counts"][x] == 0 for x in ("loss", "phantom", "reported_failure", "duplicate")),
                   "R7", f"{c} r{r['repeat']} producer counts")

    for key, (head_no, tokens) in LOG_LINES.items():
        text = re.sub(r"\x1b\[[0-9;]*m", "", raw[key].decode("utf-8")).split("\n")
        head = text[head_no - 1]
        expect("module.eventhubs.azurerm_eventhub_namespace.this[0" in head and "will be created" in head, "R1.3", f"{key} line {head_no}")
        for no, token in tokens.items():
            expect(token in text[no - 1], "R1.3", f"{key} line {no} does not contain {token!r}")
        expect(re.search(r"capacity\s+= 1$", text[min(tokens) - 1].strip()), "R1.3", f"{key} capacity value")
    aks = git_show(HEAD, "infra/cluster/aks.tf").decode("utf-8").split("\n")[AKS_LINE - 1]
    expect("workload" in aks and "Standard_D4ds_v5" in aks, "R1.4", f"aks.tf line {AKS_LINE}")
    for path, pin in SCENARIO_FILES.items():
        expect(sha256(git_show(HEAD, path)) == pin, "R1.2", f"{path} at the run head")

    mut = {}
    for name, spec in MUTATION.items():
        s = json.loads(zip_files(raw[spec["key"]])["summary.json"])
        expect(s["commit"] == spec["commit"] and s["suite"] == name and s["run_id"] == str(spec["run"]) and s["measurement_complete"] is True
               and s["break_passed"] is True and s["incomplete_reasons"] == [], "R1.1", f"mutation summary {name}")
        mut[name] = {"workflow_run_id": spec["run"], "commit": s["commit"], "suite": s["suite"], "measurement_complete": True, "break_passed": True,
                     "numerator": s["numerator"], "denominator": s["denominator"], "summary_zip_sha256": INPUT_FILES[spec["key"]][1]}
    return {"cand": cand, "arch": arch, "pods": pods, "h1": r1, "h2": r2, "verdict": prop, "present": present, "cnp": cnp, "mut": mut}


# ---------------------------------------------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------------------------------------------

def span(values):
    low, high = min(values, key=Decimal), max(values, key=Decimal)
    return str(low) if low == high else f"{low} to {high}"


def figures(m):
    """The variable parts of the README consumer text and the report's opening."""
    k = lambda c: [r["consumer"]["k03"]["subject"] for r in m["cand"][c]["repeats"]]
    hit = [n for n in m["cnp"]["C1"] if n]
    return {"rows": span([x["processed_rows"] for x in k("C1")]),
            "life": span([m["pods"]["C1"][r, "subject"]["container"]["lifetime_seconds"] for r in REPEATS]),
            "out0": span([mib(x["memory"]["outside_gc_bytes"]) for x in k("C0")]),
            "out1": span([mib(x["memory"]["outside_gc_bytes"]) for x in k("C1")]),
            "peak1": span([mib(x["memory"]["memory_peak_max"]) for x in k("C1")]),
            "hit_repeats": WORDS[len(hit)], "hit": span(hit)}


def consumer_text(f):
    """The part of the K03 row of README.md that this dispatch owns, from the figures of figures()."""
    return ("| K03 | Native memory and pod limits | Consumer: at a 192 MiB memory limit, a consumer with a backlog of 300000-byte messages, processing "
            f"one at a time with a 200 ms delay, was killed for memory (`OOMKilled`, exit code 137) in all five repeats, {f['life']} s after it started and "
            f"after processing {f['rows']} messages, and recorded no consumer error before the kill; at the chart's 4096 MiB it completed in all five. Its "
            f"cgroup memory use less the GC's committed bytes was {f['out1']} MiB at 192 MiB and {f['out0']} MiB at 4096 MiB; that figure also counts page "
            f"cache, kernel data and socket buffers, so it is not librdkafka's memory alone. In {f['hit_repeats']} of the five repeats at 192 MiB, {f['hit']} "
            "messages were marked done without being processed. Only the subject's limit was lowered; the witness kept 4096 MiB, and no other limit was "
            "tested.")


def readme_problems(line, text):
    """The parts of README.md line 81 that do not hold what this dispatch published; the rest is not judged."""
    cells = [""] * 3 + line.split("|")  # padded so that a short line fails instead of raising
    verdicts = [v.strip() for v in cells[-3].split(";")]
    checks = (("consumer text", line.startswith(text)),
              ("verdict cell", VERDICT_ENTRY in verdicts),
              ("report cell", f"]({MD_PATH})" in cells[-2]))
    return [name for name, ok in checks if not ok]


def table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    return "\n".join(out + ["| " + " | ".join(str(x) for x in r) + " |" for r in rows])


def input_source(key):
    name, _, _, artifact = INPUT_FILES[key]
    if artifact:
        return f"artifact {artifact}, {name[:-4]}"
    return next(f"job {j[0]} ({n})" for n, j in JOBS.items() if j[4] == key)


def build_json(m):
    cand, pods = m["cand"], m["pods"]
    reps = {c: cand[c]["repeats"] for c in CONFIGS}

    def per(fn):
        return {c: [{"repeat": r["repeat"], **fn(c, r)} for r in reps[c]] for c in CONFIGS}

    def both(fn):
        return per(lambda c, r: {mem: fn(r["consumer"]["k03"][mem]) for mem in MEMBERS})

    def in_mib(x):
        values = {f: x["memory"][f] for f in MEMORY_FIELDS}
        values["gc_total_available_memory_bytes"] = x["gc_total_available_memory_bytes"]
        return {f: None if b is None else mib(b) for f, b in values.items()}

    def pinned(path):
        return {"path": path, "sha256": SCENARIO_FILES[path]}

    publication = {
        "item": "K03", "dispatch": "consumer", "workload": "synthetic",
        "run": {"workflow_run_id": RUN_NUM, "attempt": 1, "event": "workflow_dispatch", "ref": "main", "head_sha": HEAD,
                "created_at": RUN_CREATED, "conclusion": "success", "run_id": RUN_ID},
        "expected_outcome": pinned(EXPECTED_PATH),
        "scenario_definition": pinned(SCENARIO_PATH),
        "profile": pinned(PROFILE_PATH),
        "proposed_verdict": m["verdict"],
        "rule": "scenarios/K03/expected.yaml verdict.confirmed_when: H1 holds and H2 holds.",
        "hypotheses": {"H1_subject_oom_killed": m["h1"], "H2_no_client_error_before_kill": m["h2"]},
        "k03": both(lambda x: x),
        "k03_mib": both(in_mib),
        "subject_container": per(lambda c, r: pods[c][r["repeat"], "subject"]["container"]),
        "recorded_only": {
            "outside_gc_heap": both(lambda x: {f: x["memory"][f] for f in ("outside_gc_bytes", "memory_current_max", "gc_committed_bytes_max",
                                                                           "gc_heap_size_bytes_max", "gc_total_memory_bytes_max", "memory_peak_max")}),
            "memory_events": both(lambda x: x["memory"]["events_last"]),
            "gc_settings": both(lambda x: {f: x[f] for f in ("server_gc", "gc_total_available_memory_bytes")}),
            "witness_errors": per(lambda c, r: {"consumer_errors": r["consumer"]["k03"]["witness"]["consumer_errors"]}),
            "processed_again": per(lambda c, r: {"processed_again": r["consumer"]["counts"]["processed_again"]}),
        },
        "committed_never_processed": {
            "mode": "finding", "separate_line": True, "present": m["present"], "per_repeat": m["cnp"],
            "partitions": {"C1": [{"repeat": r, "partitions": rows} for r, rows in PARTITION_ROWS.items()], "source": PARTITIONS_URL}},
        "validity": {c: {"candidate_status": cand[c]["status"], "gate": cand[c]["gate"], "repeats": [
            {"repeat": r["repeat"], "status": r["status"], "consumer_status": r["consumer"]["status"], "reasons": r["reasons"],
             "consumer_reasons": r["consumer"]["reasons"],
             "members": {mem: {f: pods[c][r["repeat"], mem][f] for f in ("pods_json", "log")} for mem in MEMBERS}} for r in reps[c]]} for c in CONFIGS},
        "producer_counts": per(lambda c, r: {x: r["counts"][x] for x in ("ok", "loss", "phantom", "reported_failure", "duplicate", "reorder")}),
        "broker_connection_counts": {**per(lambda c, r: {x: v for x, v in r["broker_count"].items() if x != "client_id"}),
                                     "consumer_members": "not captured"},
        "archives": m["arch"],
        "environment": {"namespace_sku": "Premium", "processing_units": 1, "region": "uksouth", "node_size": "Standard_D4ds_v5",
                        "node_size_source": "inferred from infra/cluster/aks.tf line 44 (the workload pool) at the run head; not captured by the run",
                        "nodes_by_configuration": {c: sorted({v["node"] for v in pods[c].values()}) for c in CONFIGS}},
        "versions": cand["C0"]["versions"],
        "timings": {j[1]: {"candidate": cand[j[1]]["timings"], "job": {"name": n, "job_id": j[0], "started": j[2], "ended": j[3]}}
                    for n, j in JOBS.items()},
        "mutation_acceptance": {"fast": m["mut"]["fast"], "full_suite": {**m["mut"]["full"], "prove": "equivalent", "source": PROVE_URL},
                                "coverage_decision": COVERAGE_URL, "relevance_check": MUTATION_RELEVANCE},
        "inputs": [{"name": v[2], "source": input_source(k), "sha256": v[1]} for k, v in INPUT_FILES.items()],
    }
    return json.dumps({"publication": publication, "candidates": cand}, indent=2, ensure_ascii=True) + "\n"


def results_table(m, c):
    rows = []
    for r in m["cand"][c]["repeats"]:
        s, w = r["consumer"]["k03"]["subject"], r["consumer"]["k03"]["witness"]
        pair = lambda fn: f"{fn(s)} / {fn(w)}"
        row = [r["repeat"], pair(lambda x: x["ending"]), pair(lambda x: x["processed_rows"]), pair(lambda x: x["consumer_errors"]["rows"]),
               pair(lambda x: mib(int(x["memory_max"]))), pair(lambda x: mib(x["gc_total_available_memory_bytes"]))]
        row += [pair(lambda x, f=f: mib(x["memory"][f])) for f in MEMORY_FIELDS]
        row.append(pair(lambda x: "/".join(str(x["memory"]["events_last"][e]) for e in ("max", "oom", "oom_kill"))))
        if c == "C1":
            p = m["pods"][c][r["repeat"], "subject"]["container"]
            row += [p["reason"], p["exit_code"], p["lifetime_seconds"]]
        rows.append(row)
    headers = ["Repeat", "Ending (S / W)", "Processed rows", "Consumer error rows", "`memory_max` (MiB)", "`gc_total_available_memory_bytes` (MiB)"]
    headers += [f"`{f}` (MiB)" for f in MEMORY_FIELDS] + ["Last `memory.events` max/oom/oom_kill"]
    if c == "C1":
        headers += ["Subject container reason", "Subject exit code", "Subject lifetime (s)"]
    return table(headers, rows)


def render_md(m):
    cand, arch, pods, f = m["cand"], m["arch"], m["pods"], figures(m)
    reps = {c: cand[c]["repeats"] for c in CONFIGS}
    series = lambda c, fn: ", ".join(str(fn(r)) for r in reps[c])
    c1s = [r["consumer"]["k03"]["subject"] for r in reps["C1"]]
    out4, com4 = mib(c1s[3]["memory"]["outside_gc_bytes"]), mib(c1s[3]["memory"]["gc_committed_bytes_max"])
    others = [x for i, x in enumerate(c1s) if i != 3]
    out_o, com_o = (span([mib(x["memory"][k]) for x in others]) for k in ("outside_gc_bytes", "gc_committed_bytes_max"))
    avail1 = mib(c1s[0]["gc_total_available_memory_bytes"])
    avail0 = mib(reps["C0"][0]["consumer"]["k03"]["subject"]["gc_total_available_memory_bytes"])
    t_part = table(["Configuration", "Repeat", "Total", "Partitions (partition: messages)"],
                   [["C1", r, m["cnp"]["C1"][r - 1], ", ".join(f"{p}: {n}" for p, n in rows.items())] for r, rows in PARTITION_ROWS.items()])
    names = ("ok", "loss", "phantom", "reported_failure", "duplicate", "reorder")
    t_prod = table(["Configuration", "Repeat", *names, "Broker connections (maximum)", "Broker connections (first after drain)"],
                   [[c, r["repeat"], *(r["counts"][x] for x in names), r["broker_count"]["maximum"], r["broker_count"]["first_post_drain"]]
                    for c in CONFIGS for r in reps[c]])
    t_run = table(["Configuration", "Job", "Job window (UTC)", "Worker started (UTC)", "Judge completed (UTC)", "Duration (s)"],
                  [[j[1], n, f"{j[2]} to {j[3]}", cand[j[1]]["timings"]["worker_started_utc"], cand[j[1]]["timings"]["judge_completed_utc"],
                    f"{cand[j[1]]['timings']['duration_seconds']:.1f}"] for n, j in JOBS.items()])
    t_val = table(["Configuration", "Repeat", "Status", "Consumer status", "Reasons", "Consumer reasons"],
                  [[c, r["repeat"], r["status"], r["consumer"]["status"], ", ".join(r["reasons"]) or "none",
                    ", ".join(r["consumer"]["reasons"]) or "none"] for c in CONFIGS for r in reps[c]])
    t_pods = table(["Configuration", "Repeat", "Member", "Pod JSON", "Log", "Log bytes", "Phase", "Container ended", "Exit code", "Memory limit"],
                   [[c, r, mem, f"`{v['pods_json']}`", f"`{v['log']}`", v["log_bytes"], v["container"]["phase"], v["container"]["reason"],
                     v["container"]["exit_code"], v["container"]["memory_limit"]]
                    for c in CONFIGS for r in REPEATS for mem in MEMBERS for v in [pods[c][r, mem]]])
    arts = "\n".join(f"- {c} {kind}: [{a}]({RUN_URL}/artifacts/{a}), `{name[:-4]}`."
                     for c in CONFIGS for kind, suffix in (("candidate", "cand"), ("archive", "arch"), ("pods", "pods"))
                     for name, _, _, a in [INPUT_FILES[c.lower() + suffix]])
    logs = "\n".join(f"- {j[1]} `{n}` job log: [{j[0]}]({RUN_URL}/job/{j[0]}), SHA-256 `{INPUT_FILES[j[4]][1]}`." for n, j in JOBS.items())
    archives = "\n".join(f"- {c} archive: `archive_complete` true, no gaps, {arch[c]['objects']} objects listed, manifest SHA-256 `{arch[c]['manifest_sha256']}`."
                         for c in CONFIGS)
    nodes = "; ".join(f"{c}: {', '.join(sorted({v['node'] for v in pods[c].values()}))}" for c in CONFIGS)
    v = cand["C0"]["versions"]
    fast, full = m["mut"]["fast"], m["mut"]["full"]
    again = {c: series(c, lambda r: r["consumer"]["counts"]["processed_again"]) for c in CONFIGS}
    reorder = {c: series(c, lambda r: r["counts"]["reorder"]) for c in CONFIGS}
    cnp = {c: ", ".join(map(str, m["cnp"][c])) for c in CONFIGS}
    return f"""# K03 consumer: at a 192 MiB memory limit the consumer was killed for memory in every repeat, with no consumer error before the kill; at 4096 MiB it completed

In run 51026268123 on Event Hubs Premium, a consumer with a backlog of 300000-byte messages, processing one at a time with a 200 ms delay, was killed for memory (`OOMKilled`, exit code 137) in all five repeats at a 192 MiB memory limit after processing {f['rows']} messages, completed in all five at 4096 MiB, and recorded no consumer error before any kill, so the proposed verdict is `confirmed`. Its cgroup memory use less the GC's committed bytes was {f['out1']} MiB at 192 MiB and {f['out0']} MiB at 4096 MiB, a figure that also counts page cache, kernel data and socket buffers, so that librdkafka's consumer queue accounts for it is inference. Only the subject's limit was lowered, with the witness kept at 4096 MiB; an OOM kill does not show which allocation caused it, and the workload is synthetic.

Proposed verdict: `{m['verdict']}`.

## In plain words

Each repeat ran two consumers of one consumer group, a subject and a witness, against more messages than they could process as they arrived. In C0 the subject had the chart's memory limit, 4096 MiB. In C1 it had 192 MiB. The witness kept 4096 MiB in both.

At 192 MiB the kernel killed the subject's container in every repeat, {f['life']} s after the container started. The subject had recorded no Kafka consumer error by then, so nothing in its own client error records warned of the kill. The witness ran to completion in every repeat. At 4096 MiB the subject completed too.

The kill shows that the container needed more memory than its limit. It does not show which allocation asked for it.

In {f['hit_repeats']} of the five repeats at 192 MiB, some messages were marked done without being processed. That finding has its own section below and does not change the verdict.

## What was tested

- C0: the subject's memory limit is 4096 MiB, the chart's limit. C1: it is 192 MiB. The witness keeps 4096 MiB in both. Every member has a CPU limit of 1500 millicores. Every other memory limit is not tested.
- An OOM (out-of-memory) ending is a subject whose container the pod evidence shows terminated with reason `OOMKilled`. It has no completion receipt, its rows up to the kill are evidence, and the witness takes over its partitions.
- The load is synthetic: one load generator offers 20 messages per second for 90 s, 1800 messages of 300000 bytes in each repeat.
- Each member processes one message at a time with a 200 ms delay.
- The 480000 ms member window and the 30000 ms completion deadline are policy values, not measurements.
- Each member records its memory every 1000 ms (`scenarios/K03/scenario.yaml` lines 37 and 40).
- Five repeats of each configuration were run and all ten are counted (`scenarios/K03/expected.yaml`, `assessment_rules`).

## What Kubernetes, the Linux kernel, .NET and librdkafka say

Each statement was read on 2026-12-22 and checked in the downloaded text.

- Kubernetes, [Resource Management for Pods and Containers](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/) (page text, no version): "memory limits are enforced by the kernel with out of memory (OOM) kills. When a container uses more than its memory limit, the kernel may terminate it." Its example shows "Reason: OOMKilled Exit Code: 137" and says "The OOMKilled reason shows that the container tried to use more memory than its limit."
- Linux, [cgroup-v2.rst](https://github.com/torvalds/linux/blob/e1a93c1918306748a44cba93fdb3acc0cbfc2c68/Documentation/admin-guide/cgroup-v2.rst) at `e1a93c19` (raw file SHA-256 `0778b37810a75c6b32975413333fdfe328df7ade2c81bd029ea8acf06961d6ad`). A cgroup is the kernel's accounting group for a container's processes. Its tracked memory includes "Userland memory - page cache and anonymous memory.", "Kernel data structures such as dentries and inodes." and "TCP socket buffers." (lines 1308 to 1312). `memory.current` is "The total amount of memory currently being used by the cgroup and its descendants." (lines 1328 to 1333). `memory.peak` is "The max memory usage recorded for the cgroup and its descendants since either the creation of the cgroup or the most recent reset for that FD." (lines 1471 to 1475). `memory.events` counts `max`, `oom` and `oom_kill` (lines 1499 to 1539); `oom_kill` is "The number of processes belonging to this cgroup killed by any kind of OOM killer."
- .NET, [Runtime configuration options for garbage collection](https://learn.microsoft.com/en-us/dotnet/core/runtime-config/garbage-collector), "Heap hard limit percent" (page text, no version): "If the process runs inside an environment with a set memory limit (for example, a container), that limit is treated as the total physical memory. In such environments, the default value is 75%."
- .NET, [GCMemoryInfo.TotalCommittedBytes](https://learn.microsoft.com/en-us/dotnet/api/system.gcmemoryinfo.totalcommittedbytes) (page text): "Gets the total committed bytes of the managed heap."
- librdkafka v2.16.0 [CONFIGURATION.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md) (raw file SHA-256 `b68b3e195018f0b77f32ddf9f2dde9c71642631e963571e5e382255a5d326f89`). Line 142, `queued.max.messages.kbytes`, default 65536: "Maximum number of kilobytes of queued pre-fetched messages in the local consumer queue." Line 206, `auto.offset.reset`: "Action to take when there is no initial offset in offset store or the desired offset is out of range", where `latest` means "automatically reset the offset to the largest offset".

## Results by repeat

Each cell holds the subject's value, then the witness's (S / W). A MiB figure is the byte value divided by 1048576, rounded to one decimal place, half up. A `_max` figure is the largest value sampled in the repeat, so the maxima of one row can come from different samples.

**C0, subject limit 4096 MiB**

{results_table(m, 'C0')}

**C1, subject limit 192 MiB**

{results_table(m, 'C1')}

## Hypotheses

- H1, is the subject killed for memory at 192 MiB under this backlog, when it is not at 4096 MiB: {m['h1']}. Rule: all 5 repeats of C0 and of C1 counted; in each C0 repeat `k03.subject.ending` is `completion_receipt`, and in each C1 repeat `k03.subject.ending` is `oom_killed` and `k03.subject.processed_rows` is at least 1. Read: C0 endings {series('C0', lambda r: r['consumer']['k03']['subject']['ending'])}; C1 endings {series('C1', lambda r: r['consumer']['k03']['subject']['ending'])}; C1 processed rows {series('C1', lambda r: r['consumer']['k03']['subject']['processed_rows'])}.
- H2, does the subject record no consumer error before it is killed: {m['h2']}. Rule: H1 holds, and in each C1 repeat `k03.subject.consumer_errors.rows` is 0. Read: C1 subject error rows {series('C1', lambda r: r['consumer']['k03']['subject']['consumer_errors']['rows'])}.
- Verdict rule: H1 holds and H2 holds, so the proposed verdict is `{m['verdict']}` (`scenarios/K03/expected.yaml`, `verdict.confirmed_when`).

An OOM ending shows that the kernel killed the subject's container, not which allocation caused it.

## Memory outside the GC heap (recorded only)

`outside_gc_bytes` is `memory_current`, the cgroup's total memory use, minus `gc_committed_bytes`, the committed bytes of the managed heap, at the first sample with the largest `memory_current` (`scenarios/K03/expected.yaml` `assessment_rules.outside_gc_heap`; docs/operations/verifier-contract.md line 128 at `{HEAD}`). The cgroup counts page cache, kernel data structures and TCP socket buffers as well as process memory, so `outside_gc_bytes` is not librdkafka's memory alone. That librdkafka's queue is outside the GC heap is inference.

`outside_gc_bytes` sets a cgroup reading taken at the row's time against a GC committed figure from the last collection before it. The worker reads `gc_committed_bytes` and `gc_heap_size_bytes` from one `GC.GetGCMemoryInfo()` call (`src/Parchwell.Enrichment/ConsumerProcessing/MemoryReads.cs` line 31 at `98de1552251e51ebf25544ce02df58135b6c0de8`), and line 17 of that file records that these GC figures describe the last collection. That the committed figure dates from the last collection before the row is inferred from those lines; the .NET page for `TotalCommittedBytes` states no time.

- The subject's `outside_gc_bytes` was {f['out0']} MiB at 4096 MiB and {f['out1']} MiB at 192 MiB.
- C1 repeat 4 differs from the other four. It reads {out4} MiB outside the GC heap and {com4} MiB committed at most; the others read {out_o} MiB outside and {com_o} MiB committed at most. The run does not show why.
- The kill came after the last sample. Each C1 subject's sampled `memory_peak_max` ({f['peak1']} MiB) is below its 192 MiB limit, and its last `memory.events` counts are 0. So the sampled maxima understate the memory at the kill.

## Recorded only

None of these enters the verdict.

- `memory_events`: the last `max`, `oom` and `oom_kill` counts are 0 for both members in all ten repeats. For the killed subjects, that is the count at the last sample before the kill.
- `gc_settings`: `server_gc` is false for every member, so all ran workstation GC, with no GC setting. `gc_total_available_memory_bytes` is {avail1} MiB for the C1 subject and {avail0} MiB for every 4096 MiB member, 75 percent of each memory limit. P3 gives 75 percent as the default heap hard limit in a container, and the .NET page for `GCMemoryInfo.TotalAvailableMemoryBytes` says that in a container the value is "an implementation-defined fraction of the container's size"; that the recorded value is that default heap hard limit is inferred from the match. P3 is the .NET garbage collection page quoted above.
- `witness_errors`: 0 consumer error rows for the witness in all ten repeats.
- `processed_again`: C0 {again['C0']}; C1 {again['C1']}. After an OOM ending the witness may process again messages the subject processed but had not committed.

## Messages marked done without being processed

Expected outcome text (`scenarios/K03/expected.yaml` lines 104 to 107):

> A message was marked done without being processed. It is reported on its own line, with the partitions concerned, and does not change the verdict.

Per repeat, committed but never processed: C0 {cnp['C0']}; C1 {cnp['C1']}. The finding is present.

{t_part}

C1 repeats 4 and 5 have no row because their count is 0.

The run's public artifacts hold only the counts. Hari downloaded the consumer records, registrations, completions and verifier result of C1 repeats 1 to 3 from the private evidence archive by hand ([download list]({DOWNLOAD_LIST_URL})). The control session checked each file's SHA-256 against the run's archive manifest and recorded the rows above in [control action 7954863737]({PARTITIONS_URL}). This pull request did not read those files; it checks only that each repeat's rows add up to the verifier's count. The rows are the verifier's window for each partition less the offsets of processed rows. That every window offset was a delivered, consumed message is inferred, and each total equalling the verifier's count supports it.

[Control action 7954863737]({PARTITIONS_URL}) also shows where the gap lies. In each of the three repeats the witness started partition 12 at 40 messages past the start of the repeat's window, and every message between the subject's last processed one and that point was never processed.

Inferred, not measured: a likely cause is the client's documented reset rule, `auto.offset.reset`, which is `latest` here (`src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` lines 185 and 186 at `{HEAD}`). A member that takes over a partition with no committed offset then starts at the newest message and skips what arrived before. C01's and C04's published results infer the same cause. The commit rows support it: for all 113 skipped messages (39, 36 and 38 in C1 repeats 1 to 3), no member's commit row held an offset of 0 or more on partition 12 before the witness took it over (measured: [analysis](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7968124545), reproduced by the [plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7966591046)). They exclude one other cause, that the killed member committed messages it had fetched but not processed (inferred: [analysis](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7968124545)): the worker stores an offset only after it writes the processed row (cited: [`src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs` lines 424 to 429](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/98de1552251e51ebf25544ce02df58135b6c0de8/src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs#L424-L429)), and no commit row goes past the last message its member had processed (measured: [analysis](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7968124545)). This run records neither the reply to the witness's request for the committed offset, because the consumer container logs are empty files (see "Run validity and evidence"), nor the reset. So the cause stays inferred.

## Producer side, run timestamps and broker connections

{t_prod}

The `reorder` count is C0 {reorder['C0']}; C1 {reorder['C1']}. No rule of `expected.yaml` reads it, and it is recorded here only. Broker connection counts are the load generator producer's only, and are lower bounds, as each repeat's `broker_count.lower_bound` records. Consumer broker counts are not captured.

{t_run}

## Run validity and evidence

- Run [{RUN_NUM}]({RUN_URL}), attempt 1, event `workflow_dispatch`, ref `main`, head `{HEAD}`, created {RUN_CREATED}, conclusion `success`. The `probe` job ran C0 and `full-C3` ran C1 (`.github/workflows/scenario.yml` line 548 at that head sets phase C1 for K03 in that job).
- Both candidates are `complete_valid` with `gate` null, and all ten repeats are counted.

{t_val}

- Every C0 member and every C1 witness ended with phase `Succeeded`, reason `Completed` and exit code 0. Every C1 subject ended with phase `Failed`, reason `OOMKilled` and exit code 137. The 20 consumer container logs are empty files (0 bytes), so these outcomes come from the pod JSON.

{t_pods}

{archives}
- The C1 archive records each subject's native-monitoring index as `missing` with `gap_code` `subject_oom_killed`, and does not require it.

Artifacts of the run (each ZIP's SHA-256 is in the JSON `inputs` list), which hold the paths above:

{arts}

Job logs, read with the REST API on 2026-12-22:

{logs}

Artifacts of the run expire {ARTIFACT_EXPIRY}.

## Environment and versions

- Event Hubs namespace SKU Premium, 1 processing unit and region uksouth, from the Terraform plan lines of the job logs for `module.eventhubs.azurerm_eventhub_namespace.this[0]`: `probe` log (C0) lines 1607, 1616 and 1622; `full-C3` log (C1) lines 1396, 1405 and 1411.
- AKS node size Standard_D4ds_v5 is inferred from `infra/cluster/aks.tf` line 44 (the workload pool) at the run head, not captured from the run. All consumer pods ran on one node ({nodes}).
- Versions, equal in C0 and C1: Confluent.Kafka `{v['confluent_kafka']}`, librdkafka `{v['librdkafka']}`, .NET `{v['dotnet']}`, verifier `{v['verifier']}`, workload generator `{v['workload_generator']}`.
- Source commit: `{HEAD}`.

## Mutation acceptance

Mutation testing changes the verifier's code on purpose and checks that its tests notice, so it measures the tool that judged this run.

- Acceptance run: [{fast['workflow_run_id']}]({REPO}/actions/runs/{fast['workflow_run_id']}), `suite` `fast`, on `{fast['commit']}`, concluded `success`. Its `summary.json` reports `measurement_complete` true, `break_passed` true, no incomplete reasons and {fast['numerator']} of {fast['denominator']}.
- Full-suite check: run [{full['workflow_run_id']}]({REPO}/actions/runs/{full['workflow_run_id']}), `suite` `full`, on `{full['commit']}`, concluded `success`. Its `summary.json` reports `measurement_complete` true, `break_passed` true, no incomplete reasons and {full['numerator']} of {full['denominator']}. `prove` reported `equivalent` with no lost mutants, as [control action 7958297895]({PROVE_URL}) records; this report cites that comment and does not recompute it.
- Coverage: the full-suite run is on a later commit than the scenario run. [Decision 7952368404]({COVERAGE_URL}) treats it as covering `{HEAD}`, because no mutation input changed between the two commits.
- The mutation relevance check of this pull request reports `{MUTATION_RELEVANCE['status']}`: it changes no mutation input.

## Not tested

- Memory limits other than 4096 and 192 MiB on the subject.
- A limited witness, or a group in which every member has the low limit. Only the subject's limit was lowered.
- Consumer prefetch settings other than the baseline.
- Payload sizes and rates other than this load.
- GC settings. The members ran workstation GC with no GC setting. The GC heap hard limit and GC mode are tested by K03's later dispatches on the producer subject.
- Which thread's allocation caused an OOM kill.

## Sources

- Run [{RUN_NUM}]({RUN_URL}), its artifacts and job logs, as listed above and in the JSON `inputs`.
- Scenario definition, load profile and expected outcome at the run head: [scenario.yaml]({REPO}/blob/{HEAD}/{SCENARIO_PATH}) (SHA-256 `{SCENARIO_FILES[SCENARIO_PATH]}`), [k03-consumer.yaml]({REPO}/blob/{HEAD}/{PROFILE_PATH}) (SHA-256 `{SCENARIO_FILES[PROFILE_PATH]}`) and [expected.yaml]({REPO}/blob/{HEAD}/{EXPECTED_PATH}) (SHA-256 `{SCENARIO_FILES[EXPECTED_PATH]}`).
- The control session's reading of the run, [control action 7952327706]({READING_URL}). This report recomputes every value, and the generator fails if its result differs from that reading.
- The partition rows, [control action 7954863737]({PARTITIONS_URL}), under [approval 7954637933]({APPROVAL_URL}).
- .NET, [GCMemoryInfo.TotalAvailableMemoryBytes](https://learn.microsoft.com/en-us/dotnet/api/system.gcmemoryinfo.totalavailablememorybytes) (page text, read 2026-12-22).
- The sources of "What Kubernetes, the Linux kernel, .NET and librdkafka say", at the versions and lines given there.
- Evidence on the skipped messages, added after publication under [issue 989](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/989): the issue 977 [analysis](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7968124545) and [plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7966591046).
"""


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
        expect(args.inputs, "R1.1", "--inputs DIR is required")
        m = compute(load_inputs(args.inputs))
        text = consumer_text(figures(m))
        outputs = {JSON_PATH: build_json(m), MD_PATH: render_md(m)}
        if args.check:
            readme = (ROOT / "README.md").read_text(encoding="utf-8").split("\n")
            expect(readme[README_LINE - 1].startswith("| K03 |"), "R6", f"README.md line {README_LINE} is not the K03 row")
            bad = [p for p, out in outputs.items() if not (ROOT / p).is_file() or (ROOT / p).read_bytes() != out.encode("utf-8")]
            problems = readme_problems(readme[README_LINE - 1], text)
            if problems:
                bad.append(f"README.md line {README_LINE} ({', '.join(problems)})")
            print("FAIL check: differs: " + ", ".join(bad) if bad else "PASS check")
            return 1 if bad else 0
        for path, out in outputs.items():
            (ROOT / path).parent.mkdir(parents=True, exist_ok=True)
            (ROOT / path).write_bytes(out.encode("utf-8"))
        print(f"wrote {', '.join(outputs)}; README.md is not written")
        print(text)
        return 0
    except Fail as e:
        print(e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
