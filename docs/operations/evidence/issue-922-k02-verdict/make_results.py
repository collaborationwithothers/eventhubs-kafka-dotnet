#!/usr/bin/env python3
"""Writes the K02 evidence pack and proposed verdict for scenario.yml run 50249211496.

Run it with `python3 -I`. The inputs are the six artifact ZIPs and two job logs of the run and the summary ZIPs of the
two C5 mutation runs of the publication gates, all downloaded to one directory outside the repository (INPUT_FILES
names the files).

  make_results.py --inputs DIR               check everything, write results/K02/2026-12-18.json and .md and
                                             README.md line 80, and print the README row
  make_results.py --inputs DIR --check       re-render and require byte equality with the committed files
  make_results.py --self-test                check the rule predicates at, below and above each boundary

Every measured number in the files is computed here from the pinned inputs and the rules of scenarios/K02/expected.yaml.
Typed values are not guarded by --check: the job-log windows, the cited line numbers of the sources, the mutation
relevance result, the `prove` result and the witness callback rows that Hari measured in the Azure archive, each of
which was read by hand and is recorded in receipt.md. A failure prints `FAIL <check>: <reason>` and exits 1.
The generator reads no network and holds no secret.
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
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction

ROOT = pathlib.Path(__file__).resolve().parents[4]
REPO = "https://github.com/collaborationwithothers/eventhubs-kafka-dotnet"
RUN_NUM = 50249211496
RUN_URL = f"{REPO}/actions/runs/{RUN_NUM}"
RUN_ID = "k02-50249211496-1"
HEAD = "05cca2dd74dcaf2553fcff49819e0a5553e1059e"
ACCEPT = "998ccc67fc0bf087a90bef60d337e6f0f41a97f2"
RUN_CREATED = "2026-12-18T07:34:21Z"
ARTIFACT_EXPIRY = "2027-03-18T07:34:22Z"
JSON_PATH = "results/K02/2026-12-18.json"
MD_PATH = "results/K02/2026-12-18.md"
README_LINE = 80
ISSUE = f"{REPO}/issues/922"
PROVE_URL = f"{ISSUE}#issuecomment-7877787448"
WITNESS_URL = f"{ISSUE}#issuecomment-7882144014"
PRELIM_URL = f"{ISSUE}#issuecomment-7851331158"
MUTATION_RELEVANCE = {"base": ACCEPT, "status": "not_applicable", "reasons": []}

EXPECTED_PATH = "scenarios/K02/expected.yaml"
EXPECTED_SHA = "c2fc103f87f3992b0645d1137ce67fe97a94c46fee555bbd2c2c415858e29eb3"
SCENARIO_PATH = "scenarios/K02/scenario.yaml"
SCENARIO_SHA = "182f264fdbfbaba040d41311c57bff4856b61c8c01a3d8c8aea2317411398761"
CONFIGS = ("C0", "C1")
REPEATS = [1, 2, 3, 4, 5]
MEMBERS = ("subject", "witness")

# key -> (file name in the inputs directory, SHA-256)
INPUT_FILES = {
    "c0cand": ("k02-C0-candidate-50249211496-1.zip", "d7957b1e8ffe9432436a147201a746bb14155bf751d053ba4c32768854c540ff"),
    "c1cand": ("k02-C1-candidate-50249211496-1.zip", "6dfd4ff142b6462c57b07d140cbee393076f6337773c69504263615706a042c3"),
    "c0arch": ("k02-C0-archive-50249211496-1.zip", "163ae8cd1b62e86493d337baa4b5815d4e20814194fe949ae31cf68319d7ce3f"),
    "c1arch": ("k02-C1-archive-50249211496-1.zip", "625e2061a9065e42ec744247aa9eda97a19cea9c3f64eab6a6e9b05bb7af8733"),
    "c0pods": ("k02-C0-pods-50249211496-1.zip", "7271c5deb3fa7d5ddc17e359898c3b5053c804ea084ffa20cd7be96478e31ec1"),
    "c1pods": ("k02-C1-pods-50249211496-1.zip", "0b7cd5ff681f715b531e5db569bdfffd0b4ef728d606c52e6d2e057426da4385"),
    "probelog": ("probe.log", "4bd226fa0dcced087a0b730ec6dbf03d6885d3d6e2ab8a19302e9c51eee8ad28"),
    "fulllog": ("full-C3.log", "4064f7fbdff66a643d0f4ab6e1c0e9d900552b1dd84c304c7cf87ead10700886"),
    "mutfast": ("c5-summary-50537578198-1.zip", "1804231049a06ddcbe1529950c5fcd39e8a82ce7191e9bf001fb3220e6d68ca3"),
    "mutfull": ("c5-summary-50543786091-1.zip", "a864965bb470a519b0c54680eb5ea39f44459e9224cb9f083afcd9599a414de3"),
}
ARTIFACT_IDS = {"c0cand": 17209633061, "c1cand": 17215879389, "c0arch": 17210074792, "c1arch": 17218048584,
                "c0pods": 17210601153, "c1pods": 17216083892, "mutfast": 17331327595, "mutfull": 17338247323}
ARTIFACT_NAMES = {k: INPUT_FILES[k][0][:-4] for k in ARTIFACT_IDS}
JOBS = {"probe": (154980274998, "C0", "2026-12-18T07:54:35Z", "2026-12-18T09:11:16Z", "probelog"),
        "full-C3": (155028373974, "C1", "2026-12-18T09:31:21Z", "2026-12-18T10:41:10Z", "fulllog")}
INPUT_SOURCES = {
    "c0cand": ("C0 candidate artifact ZIP", "artifact 17209633061, k02-C0-candidate-50249211496-1"),
    "c1cand": ("C1 candidate artifact ZIP", "artifact 17215879389, k02-C1-candidate-50249211496-1"),
    "c0arch": ("C0 archive artifact ZIP", "artifact 17210074792, k02-C0-archive-50249211496-1"),
    "c1arch": ("C1 archive artifact ZIP", "artifact 17218048584, k02-C1-archive-50249211496-1"),
    "c0pods": ("C0 pods artifact ZIP", "artifact 17210601153, k02-C0-pods-50249211496-1"),
    "c1pods": ("C1 pods artifact ZIP", "artifact 17216083892, k02-C1-pods-50249211496-1"),
    "probelog": ("probe job log", "job 154980274998 (C0)"),
    "fulllog": ("full-C3 job log", "job 155028373974 (C1)"),
    "mutfast": ("C5 mutation summary ZIP, fast suite", "artifact 17331327595, c5-summary-50537578198-1"),
    "mutfull": ("C5 mutation summary ZIP, full suite", "artifact 17338247323, c5-summary-50543786091-1"),
}
# Terraform plan lines of the job logs (colour escapes stripped): line number -> required token.
LOG_LINES = {
    "probelog": {1627: "capacity", 1636: "uksouth", 1642: "Premium"},
    "fulllog": {1399: "capacity", 1408: "uksouth", 1414: "Premium"},
}
PLAN_RESOURCE_LINES = {"probelog": 1624, "fulllog": 1396}  # the `# <address> will be created` line above each block
AKS_LINE = 44
MUTATION = {
    "fast": dict(key="mutfast", run=50537578198, suite="fast", numerator=12383, denominator=15854),
    "full": dict(key="mutfull", run=50543786091, suite="full", numerator=12382, denominator=15854),
}

# The control session's reading of the run (control action 7851331158), held as a check: per config and repeat,
# (subject cpu_max, subject processor_count, subject nr_throttled, subject nr_periods, witness processor_count,
#  steady events sum subject, witness, steady error rows subject, witness, witness last rebalance_cnt, reasons).
R5 = {
    "C0": [("150000 100000", 2, 1, 2919, 2, 0, 0, 0, 0, 1, []), ("150000 100000", 2, 2, 2924, 2, 0, 0, 0, 0, 1, []),
           ("150000 100000", 2, 0, 2896, 2, 0, 0, 0, 0, 1, []), ("150000 100000", 2, 1, 3002, 2, 0, 0, 0, 0, 1, []),
           ("150000 100000", 2, 1, 2979, 2, 0, 0, 0, 0, 1, [])],
    "C1": [("20000 100000", 1, 1989, 3964, 2, 0, 0, 0, 0, 1, []),
           ("20000 100000", 1, 2826, 3981, 2, 0, 0, 0, 0, 3, ["rebalance in progress"]),
           ("20000 100000", 1, 2948, 4006, 2, 0, 0, 0, 0, 3, ["rebalance in progress"]),
           ("20000 100000", 1, 3115, 3984, 2, 0, 0, 0, 0, 3, ["rebalance in progress"]),
           ("20000 100000", 1, 3061, 4015, 2, 0, 0, 0, 0, 3, ["rebalance in progress"])],
}
R5_READING = {"H1": "holds", "H2": "contradicted", "H3": "not_tested", "H5": "holds"}

# Measured by Hari with witness-rows.sh in Azure Cloud Shell and recorded in control action 7882144014. Agent sessions
# did not read Azure, so the generator checks only the shape of these values. Per repeat of C1: the witness pod, the
# start snapshot (first and second read last row sequence), the three callbacks before the steady span
# (row_sequence, event_utc, event, number of partitions), the first and the last statistics row before the close with
# their time, and the close revoke (row_sequence, event_utc). Every statistics row from row 19 to the last one before
# the close reads cgrp_rebalance_cnt 3.
WITNESS_ROWS = {
    2: dict(pod="k02-50249211496-1-c1-r2-consumer-witness-xjckk", snap=(24, 26),
            callbacks=[(4, "2026-12-18T09:46:35.1371734Z", "assigned", 32), (8, "2026-12-18T09:46:38.1616010Z", "revoked", 32),
                       (9, "2026-12-18T09:46:38.2091980Z", "assigned", 16)],
            stat_first=(19, "2026-12-18T09:46:46.7385268Z"), stat_last=(830, "2026-12-18T09:54:16.7761567Z"),
            close=(846, "2026-12-18T09:54:31.7402633Z")),
    3: dict(pod="k02-50249211496-1-c1-r3-consumer-witness-nl7c8", snap=(25, 26),
            callbacks=[(4, "2026-12-18T09:55:08.6283484Z", "assigned", 32), (8, "2026-12-18T09:55:11.6516856Z", "revoked", 32),
                       (9, "2026-12-18T09:55:11.6875298Z", "assigned", 16)],
            stat_first=(19, "2026-12-18T09:55:20.2428729Z"), stat_last=(846, "2026-12-18T10:03:05.2884609Z"),
            close=(847, "2026-12-18T10:03:05.3300609Z")),
    4: dict(pod="k02-50249211496-1-c1-r4-consumer-witness-mkxt5", snap=(26, 27),
            callbacks=[(4, "2026-12-18T10:03:42.9305574Z", "assigned", 32), (8, "2026-12-18T10:03:45.9555495Z", "revoked", 32),
                       (9, "2026-12-18T10:03:45.9888369Z", "assigned", 16)],
            stat_first=(19, "2026-12-18T10:03:54.6800540Z"), stat_last=(846, "2026-12-18T10:11:39.7252003Z"),
            close=(847, "2026-12-18T10:11:39.7333436Z")),
    5: dict(pod="k02-50249211496-1-c1-r5-consumer-witness-l5hf9", snap=(24, 26),
            callbacks=[(4, "2026-12-18T10:12:29.0665202Z", "assigned", 32), (8, "2026-12-18T10:12:32.0936392Z", "revoked", 32),
                       (9, "2026-12-18T10:12:32.1285452Z", "assigned", 16)],
            stat_first=(19, "2026-12-18T10:12:40.8010154Z"), stat_last=(846, "2026-12-18T10:20:25.8491519Z"),
            close=(847, "2026-12-18T10:20:25.8809509Z")),
}


class Fail(Exception):
    pass


def expect(cond, name, why):
    if not cond:
        raise Fail(f"FAIL {name}: {why}")


# ---------------------------------------------------------------------------------------------------------------
# Rules of scenarios/K02/expected.yaml, one predicate each. A repeat is a dict with counted (bool) and the subject
# and witness values the predicate reads, so --self-test can drive each one.
# ---------------------------------------------------------------------------------------------------------------

def events(m):
    return m["assigned"] + m["revoked"] + m["lost"]


def n_counted(reps):
    return sum(1 for r in reps if r["counted"])


def h1(c1):
    """holds_when: all 5 counted and in each nr_throttled is at least half of nr_periods; contradicted_when: all 5
    counted and in at least one it is less than half; otherwise inconclusive. Integer arithmetic only."""
    if n_counted(c1) == 5 and len(c1) == 5:
        if all(2 * r["subject"]["nr_throttled"] >= r["subject"]["nr_periods"] for r in c1):
            return "holds"
        if any(2 * r["subject"]["nr_throttled"] < r["subject"]["nr_periods"] for r in c1):
            return "contradicted"
    return "inconclusive"


def h2(h1_result, c0, c1):
    """holds_when: H1 holds, all 5 C0 counted with no steady event of either member, and in at least one counted C1
    repeat some member has a steady event; contradicted_when: H1 holds and in all 5 counted C1 repeats no member has
    one; otherwise inconclusive."""
    if h1_result != "holds":
        return "inconclusive"
    c1_any = any(r["counted"] and any(events(r[m]["steady_events"]) >= 1 for m in MEMBERS) for r in c1)
    c0_none = n_counted(c0) == 5 and len(c0) == 5 and all(events(r[m]["steady_events"]) == 0 for r in c0 for m in MEMBERS)
    if c0_none and c1_any:
        return "holds"
    if n_counted(c1) == 5 and len(c1) == 5 and not c1_any:
        return "contradicted"
    return "inconclusive"


def h3(c1):
    """A C1 repeat shows a steady rebalance when counted and some member has a steady event. holds_when: at least one
    does and in every such repeat no member has an error row; contradicted_when: in at least one such repeat some
    member has an error row; otherwise not_tested."""
    shows = [r for r in c1 if r["counted"] and any(events(r[m]["steady_events"]) >= 1 for m in MEMBERS)]
    if shows and any(r[m]["steady_errors"]["rows"] >= 1 for r in shows for m in MEMBERS):
        return "contradicted"
    if shows:
        return "holds"
    return "not_tested"


def h5(c0, c1):
    """holds_when: all 5 repeats of C0 and C1 counted and in each the witness processor_count is 2 and the subject's is
    2 in C0 and 1 in C1; contradicted_when: all counted and in at least one it differs; otherwise inconclusive."""
    if n_counted(c0) == 5 and n_counted(c1) == 5 and len(c0) == 5 and len(c1) == 5:
        ok = all(r["witness"]["processor_count"] == 2 and r["subject"]["processor_count"] == 2 for r in c0) and \
            all(r["witness"]["processor_count"] == 2 and r["subject"]["processor_count"] == 1 for r in c1)
        return "holds" if ok else "contradicted"
    return "inconclusive"


def verdict(c0, c1, r1, r5):
    """In the order of expected.yaml: fewer than 5 counted of either, or H1 inconclusive: no verdict; H1 contradicted:
    untestable; H1 and H5 hold: confirmed; H1 holds and H5 contradicted: contradicted; otherwise no verdict."""
    if n_counted(c0) < 5 or n_counted(c1) < 5 or r1 == "inconclusive":
        return None
    if r1 == "contradicted":
        return "untestable"
    if r1 == "holds" and r5 == "holds":
        return "confirmed"
    if r1 == "holds" and r5 == "contradicted":
        return "contradicted"
    return None


def committed_never_processed_present(reps):
    return any(r["counted"] and r["committed_never_processed"] >= 1 for r in reps)


def pct(nt, np_):
    """The throttled share nr_throttled * 100 / nr_periods, one decimal place, half up, as a string."""
    return str((Decimal(nt) * 100 / Decimal(np_)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def rep(counted=True, nt=3000, np_=4000, s_ev=(0, 0, 0), w_ev=(0, 0, 0), s_err=0, w_err=0, s_pc=1, w_pc=2, cnp=0):
    """A repeat whose values are those of this run unless a case changes one, so no other field masks the case."""
    def member(ev, err, pc, nt_, np__):
        return {"steady_events": dict(zip(("assigned", "revoked", "lost"), ev)), "steady_errors": {"rows": err},
                "processor_count": pc, "nr_throttled": nt_, "nr_periods": np__}
    return {"counted": counted, "subject": member(s_ev, s_err, s_pc, nt, np_), "witness": member(w_ev, w_err, w_pc, 0, 2800),
            "committed_never_processed": cnp}


def with_(reps, index, **kw):
    out = list(reps)
    out[index] = rep(**kw)
    return out


def self_test():
    n = [0]

    def check(cond, name):
        n[0] += 1
        expect(cond, name, "predicate case failed")

    c1 = [rep(nt=1982, np_=3964) for _ in range(5)]
    c0 = [rep(s_pc=2, nt=1, np_=2900) for _ in range(5)]
    check(h1(c1) == "holds", "R3.1 boundary equal")
    check(h1(with_(c1, 2, nt=1981, np_=3964)) == "contradicted", "R3.1 one below")
    check(h1(with_(c1, 2, nt=1983, np_=3964)) == "holds", "R3.1 one above")
    check(h1([rep(nt=3000, np_=4000) for _ in range(4)]) == "inconclusive", "R3.1 four counted")
    check(h1([]) == "inconclusive", "R3.1 empty")
    ok1 = [rep() for _ in range(5)]
    check(h2("holds", c0, with_(ok1, 2, s_ev=(1, 0, 0))) == "holds", "R3.2 subject event in C1")
    check(h2("holds", c0, ok1) == "contradicted", "R3.2 no events anywhere")
    check(h2("holds", with_(c0, 1, s_pc=2, w_ev=(1, 0, 0)), with_(ok1, 2, s_ev=(1, 0, 0))) == "inconclusive", "R3.2 C0 event and C1 event")
    check(h2("holds", with_(c0, 1, s_pc=2, w_ev=(1, 0, 0)), ok1) == "contradicted", "R3.2 C0 event, C1 none")
    check(h2("contradicted", c0, with_(ok1, 2, s_ev=(1, 0, 0))) == "inconclusive", "R3.2 H1 contradicted")
    check(h3(ok1) == "not_tested", "R3.3 no steady rebalance")
    check(h3(with_(ok1, 1, w_ev=(1, 1, 0))) == "holds", "R3.3 witness events, no errors")
    check(h3(with_(ok1, 1, w_ev=(1, 1, 0), s_err=1)) == "contradicted", "R3.3 error in a repeat with events")
    check(h3(with_(ok1, 1, s_err=1)) == "not_tested", "R3.3 error in a repeat without events")
    g0 = [rep(s_pc=2) for _ in range(5)]
    g1 = [rep(s_pc=1) for _ in range(5)]
    check(h5(g0, g1) == "holds", "R3.4 all as expected")
    check(h5(g0, with_(g1, 4, s_pc=2)) == "contradicted", "R3.4 C1 subject 2")
    check(h5(with_(g0, 0, s_pc=2, w_pc=1), g1) == "contradicted", "R3.4 C0 witness 1")
    check(h5(g0[:4], g1) == "inconclusive", "R3.4 four C0 counted")
    full0, full1 = [rep() for _ in range(5)], [rep() for _ in range(5)]
    check(verdict(full0, full1, "holds", "holds") == "confirmed", "R4 confirmed")
    check(verdict(full0, full1, "holds", "contradicted") == "contradicted", "R4 contradicted")
    check(verdict(full0, full1, "contradicted", "holds") == "untestable", "R4 untestable")
    check(verdict(full0, full1, "inconclusive", "holds") is None, "R4 H1 inconclusive")
    check(verdict(full0[:4], full1, "holds", "holds") is None, "R4 four C0 counted")
    check(committed_never_processed_present(full0) is False, "R3.6 all zero")
    check(committed_never_processed_present(with_(full0, 3, cnp=1)) is True, "R3.6 one in repeat 4")
    for (nt, np_), want in (((1989, 3964), "50.2"), ((1, 2919), "0.0"), ((0, 2896), "0.0"), ((3115, 3984), "78.2"),
                            ((1, 20), "5.0"), ((1, 8), "12.5"), ((1, 3), "33.3"), ((1, 16), "6.3")):
        check(pct(nt, np_) == want, f"3.3.3 share {nt}/{np_}")
    print(f"PASS self-test: {n[0]} predicate checks")


# ---------------------------------------------------------------------------------------------------------------
# Inputs
# ---------------------------------------------------------------------------------------------------------------

def sha256(data):
    return hashlib.sha256(data).hexdigest()


def load_inputs(directory):
    raw = {}
    for key, (name, pin) in INPUT_FILES.items():
        path = pathlib.Path(directory) / name
        expect(path.is_file(), "R1.1", f"missing input {name}")
        data = path.read_bytes()
        expect(sha256(data) == pin, "R1.1", f"{name} hash {sha256(data)} differs from its pin")
        raw[key] = data
    return raw


def zip_files(data):
    z = zipfile.ZipFile(io.BytesIO(data))
    return {n: z.read(n) for n in z.namelist() if not n.endswith("/")}


def git_show(commit, path):
    return subprocess.run(["git", "show", f"{commit}:{path}"], cwd=ROOT, capture_output=True, check=True).stdout


def strip_escapes(text):
    return re.sub(r"\x1b\[[0-9;]*m", "", text)


def ticks(stamp):
    """Time of an ISO stamp with up to seven fractional digits, as an integer count of 100 ns since the epoch day."""
    m = re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)\.(\d{7})Z", stamp)
    expect(m is not None, "Q1", f"timestamp shape {stamp}")
    y, mo, d, h, mi, s, f = (int(x) for x in m.groups())
    from datetime import date
    days = (date(y, mo, d) - date(1970, 1, 1)).days
    return ((days * 86400 + h * 3600 + mi * 60 + s) * 10_000_000) + f


def seconds(a, b):
    return Decimal(ticks(b) - ticks(a)) / Decimal(10_000_000)


def pods_view(files):
    """Per consumer member folder: pods.json path, the log path and size, pod phase, container reason and exit code,
    pod status reason and node."""
    out = {}
    for name in sorted(files):
        if not name.endswith("/pods.json") or "-consumer-" not in name:
            continue
        folder = name.split("/")[0]
        pods = json.loads(files[name])["items"]
        expect(len(pods) == 1, "R2", f"{folder} holds {len(pods)} pods")
        pod = pods[0]
        cs = pod["status"]["containerStatuses"]
        expect(len(cs) == 1, "R2", f"{folder} container count")
        term = cs[0]["state"].get("terminated") or {}
        logs = [n for n in files if n.startswith(folder + "/") and n.endswith(".log")]
        expect(len(logs) == 1, "R2", f"{folder} log count")
        status = json.loads(files[folder + "/collection-status.json"])
        out[folder] = {"pods_json": name, "log": logs[0], "log_bytes": len(files[logs[0]]), "phase": pod["status"].get("phase"),
                       "reason": term.get("reason"), "exit_code": term.get("exitCode"), "pod_reason": pod["status"].get("reason"),
                       "node": pod["spec"].get("nodeName"), "pod_name": pod["metadata"]["name"], "complete": status["complete"], "gaps": status["gaps"]}
    return out


def member_of(folder):
    return "subject" if folder.endswith("-subject") else "witness"


def repeat_of(folder):
    return int(re.search(r"-r(\d)-consumer-", folder).group(1))


def compute(raw):
    cand = {c: json.loads(zip_files(raw[k])["candidate.json"]) for c, k in (("C0", "c0cand"), ("C1", "c1cand"))}
    arch = {}
    for c, k in (("C0", "c0arch"), ("C1", "c1arch")):
        f = zip_files(raw[k])
        man = json.loads(f["archive-manifest.json"])
        rec = json.loads(f["archive-receipt.json"])
        expect(man["archive_complete"] is True and man["gaps"] == [], "R2", f"{c} archive manifest incomplete")
        expect(rec["archive_complete"] is True and rec["gaps"] == [], "R2", f"{c} archive receipt incomplete")
        expect(rec["manifest"]["sha256"] == sha256(f["archive-manifest.json"]), "R2", f"{c} manifest hash differs from receipt")
        t = man["totals"]
        expect(t["expected_objects"] == t["verified_objects"], "R2", f"{c} objects not all verified")
        arch[c] = {"archive_complete": True, "gaps": [], "expected_units": len(man["expected_units"]),
                   "manifest_sha256": sha256(f["archive-manifest.json"])}
    pods = {}
    for c, k in (("C0", "c0pods"), ("C1", "c1pods")):
        files = zip_files(raw[k])
        view = pods_view(files)
        expect(len(view) == 10, "R2", f"{c} consumer member count {len(view)}")
        for folder, v in view.items():
            expect(v["phase"] == "Succeeded" and v["reason"] == "Completed" and v["exit_code"] == 0 and v["pod_reason"] is None,
                   "R2", f"{c} {folder} pod ending {v['phase']} {v['reason']} {v['exit_code']} {v['pod_reason']}")
            expect(v["complete"] is True and v["gaps"] == [], "R2", f"{c} {folder} collection gaps")
            expect(v["log_bytes"] == 0, "R2", f"{c} {folder} consumer log is not empty")
        other = [n for n in files if n.endswith(".log") and "-consumer-" not in n]
        expect(len(other) == 16 and all(len(files[n]) > 0 for n in other), "R2", f"{c} other logs {len(other)}")
        pods[c] = view

    for c in CONFIGS:
        d = cand[c]
        expect(d["scenario_id"] == "K02" and d["configuration_id"] == c and d["run_id"] == RUN_ID, "R2", f"{c} identity")
        expect(d["source_commit"] == HEAD and d["synthetic"] is True, "R2", f"{c} source commit or synthetic flag")
        expect(d["status"] == "complete_valid" and d["gate"] is None and d["reasons"] == [], "R2", f"{c} status or gate")
        expect([r["repeat"] for r in d["repeats"]] == REPEATS, "R2", f"{c} repeat slots")
        for r in d["repeats"]:
            expect(r["status"] == "complete_valid" and r["reasons"] == [], "R2", f"{c} r{r['repeat']} status")
            expect(r["consumer"]["status"] == "complete_valid" and r["consumer"]["reasons"] == [], "R2", f"{c} r{r['repeat']} consumer status")
    expect(cand["C0"]["versions"] == cand["C1"]["versions"], "R2", "versions differ between C0 and C1")

    def view(c):
        out = []
        for r in cand[c]["repeats"]:
            k = r["consumer"]["k02"]
            row = {"counted": r["status"] == "complete_valid", "repeat": r["repeat"],
                   "committed_never_processed": r["consumer"]["counts"]["committed_never_processed"]}
            for mem in MEMBERS:
                x = k[mem]
                row[mem] = {"steady_events": x["steady_events"], "steady_errors": x["steady_errors"], "processor_count": x["processor_count"],
                            "nr_throttled": x["throttling"]["nr_throttled"], "nr_periods": x["throttling"]["nr_periods"],
                            "cpu_max": x["cpu_max"], "statistics": x["statistics"]}
            out.append(row)
        return out

    v0, v1 = view("C0"), view("C1")
    hyp = {"H1_subject_throttled": h1(v1)}
    hyp["H2_steady_rebalance"] = h2(hyp["H1_subject_throttled"], v0, v1)
    hyp["H3_no_error_during_rebalance"] = h3(v1)
    hyp["H5_processor_count"] = h5(v0, v1)
    prop = verdict(v0, v1, hyp["H1_subject_throttled"], hyp["H5_processor_count"])
    cnp = committed_never_processed_present(v0 + v1)

    # R5: the control session's reading, recomputed.
    for c, vv in (("C0", v0), ("C1", v1)):
        for r, want in zip(vv, R5[c]):
            s, w = r["subject"], r["witness"]
            got = (s["cpu_max"], s["processor_count"], s["nr_throttled"], s["nr_periods"], w["processor_count"],
                   events(s["steady_events"]), events(w["steady_events"]), s["steady_errors"]["rows"], w["steady_errors"]["rows"],
                   w["statistics"]["last_rebalance_cnt"], w["statistics"]["rebalance_reasons"])
            expect(got == want, "R5", f"{c} repeat {r['repeat']} differs from control action 7851331158: {got} against {want}")
    expect({"H1": hyp["H1_subject_throttled"], "H2": hyp["H2_steady_rebalance"], "H3": hyp["H3_no_error_during_rebalance"],
            "H5": hyp["H5_processor_count"]} == R5_READING, "R5", "hypothesis outcomes differ from the control session's reading")
    # R7: the literal text of the README row and the report assumes these outcomes.
    expect(prop == "confirmed" and hyp == {"H1_subject_throttled": "holds", "H2_steady_rebalance": "contradicted",
                                           "H3_no_error_during_rebalance": "not_tested", "H5_processor_count": "holds"} and cnp is False,
           "R7", f"outcome {prop} {hyp} cnp {cnp} is not the one the plan's text assumes")
    for c in CONFIGS:
        for r in cand[c]["repeats"]:
            expect(r["consumer"]["counts"]["processed_again"] == 0, "R7", f"{c} r{r['repeat']} processed_again is not 0")
            for mem in MEMBERS:
                x = r["consumer"]["k02"][mem]
                expect(x["cgroup_v2"] is True and x["memory_max"] == "4294967296", "R7", f"{c} r{r['repeat']} {mem} cgroup or memory")
            expect(r["consumer"]["k02"]["witness"]["cpu_max"] == "150000 100000", "R7", f"{c} r{r['repeat']} witness cpu_max")
            for mem in MEMBERS:
                x = r["consumer"]["k02"][mem]
                expect(x["thread_pool_min_worker_threads"] == x["processor_count"] and x["thread_pool_max_worker_threads"] == 32767,
                       "R7", f"{c} r{r['repeat']} {mem} thread pool sizes")
                expect(x["steady_errors"] == {"rows": 0, "fatal_rows": 0, "codes": []}, "R7", f"{c} r{r['repeat']} {mem} steady errors")
            st = r["consumer"]["k02"]["subject"]["statistics"]
            expect(st["last_rebalance_cnt"] == 1 and st["rebalance_reasons"] == [], "R7", f"{c} r{r['repeat']} subject statistics")

    # Q1 (B): shape of the witness rows Hari measured.
    expect(sorted(WITNESS_ROWS) == [2, 3, 4, 5], "Q1", "witness rows repeats")
    for rp, w in WITNESS_ROWS.items():
        cb = w["callbacks"]
        expect([x[2] for x in cb] == ["assigned", "revoked", "assigned"] and [x[3] for x in cb] == [32, 16 * 2, 16] and
               [x[0] for x in cb] == sorted(x[0] for x in cb), "Q1", f"r{rp} callbacks")
        expect([ticks(x[1]) for x in cb] == sorted(ticks(x[1]) for x in cb), "Q1", f"r{rp} callback times")
        expect(w["snap"][0] <= w["snap"][1] and cb[-1][0] < w["snap"][1], "Q1", f"r{rp} callbacks are not before the start snapshot")
        expect(w["stat_first"][0] < w["stat_last"][0] and ticks(w["stat_first"][1]) < ticks(w["stat_last"][1]), "Q1", f"r{rp} statistics rows")
        expect(w["stat_last"][0] < w["close"][0] and ticks(w["stat_last"][1]) <= ticks(w["close"][1]), "Q1", f"r{rp} close after statistics")
        k = cand["C1"]["repeats"][rp - 1]["consumer"]["k02"]["witness"]["statistics"]
        expect(k["last_rebalance_cnt"] == 3 and k["rebalance_reasons"] == ["rebalance in progress"], "Q1", f"r{rp} candidate statistics")
        names = [v["pod_name"] for f, v in pods["C1"].items() if repeat_of(f) == rp and member_of(f) == "witness"]
        expect(names == [w["pod"]], "Q1", f"r{rp} witness pod {names} differs from {w['pod']}")

    # Producer and archive cross-checks the report relies on.
    for c in CONFIGS:
        for r in cand[c]["repeats"]:
            expect(r["counts"]["ok"] == 600 and all(r["counts"][x] == 0 for x in ("loss", "phantom", "reported_failure", "duplicate")),
                   "R7", f"{c} r{r['repeat']} producer counts")
            expect(r["consumer"]["counts"]["processed_once"] == 600, "R7", f"{c} r{r['repeat']} processed_once")

    # Job logs and sources of the environment lines.
    resource = {}
    for key, lines in LOG_LINES.items():
        text = strip_escapes(raw[key].decode("utf-8")).split("\n")
        for n, token in lines.items():
            expect(token in text[n - 1], "R1.3", f"{key} line {n} does not contain {token!r}: {text[n - 1][-60:]!r}")
        expect(re.search(r"capacity\s+= 1$", text[min(lines) - 1].strip()), "R1.3", f"{key} capacity value")
        head_line = text[PLAN_RESOURCE_LINES[key] - 1]
        expect("module.eventhubs.azurerm_eventhub_namespace.this[0" in head_line and "will be created" in head_line, "R1.3", f"{key} resource line")
        resource[key] = head_line[head_line.index("#"):].replace("***", "]")
    aks = git_show(HEAD, "infra/cluster/aks.tf").decode().split("\n")
    expect("workload" in aks[AKS_LINE - 1] and "Standard_D4ds_v5" in aks[AKS_LINE - 1], "R1.4", "aks.tf line 44")
    expect(sha256(git_show(HEAD, EXPECTED_PATH)) == EXPECTED_SHA, "R1.2", "expected.yaml at run head")
    expect(sha256(git_show(HEAD, SCENARIO_PATH)) == SCENARIO_SHA, "R1.2", "scenario.yaml at run head")
    expect(sha256((ROOT / EXPECTED_PATH).read_bytes()) == EXPECTED_SHA, "R1.2", "expected.yaml in the working tree")
    expect(sha256((ROOT / SCENARIO_PATH).read_bytes()) == SCENARIO_SHA, "R1.2", "scenario.yaml in the working tree")

    mut = {}
    for name, spec in MUTATION.items():
        s = json.loads(zip_files(raw[spec["key"]])["summary.json"])
        expect(s["commit"] == ACCEPT and s["suite"] == spec["suite"] and s["run_id"] == str(spec["run"]) and s["measurement_complete"] is True
               and s["break_passed"] is True and s["incomplete_reasons"] == [] and s["numerator"] == spec["numerator"]
               and s["denominator"] == spec["denominator"], "R1.1", f"mutation summary {name}")
        mut[name] = s

    return {"cand": cand, "arch": arch, "pods": pods, "hyp": hyp, "verdict": prop, "cnp": cnp, "mut": mut, "resource": resource,
            "v0": v0, "v1": v1}


# ---------------------------------------------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------------------------------------------

def share(x):
    return pct(x["throttling"]["nr_throttled"], x["throttling"]["nr_periods"])


def ms1(us):
    return str((Decimal(us) / 1000).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def c1_range(m):
    shares = [Decimal(share(r["consumer"]["k02"]["subject"])) for r in m["cand"]["C1"]["repeats"]]
    return str(min(shares)), str(max(shares))


def render_row(m):
    lo, hi = c1_range(m)
    return ("| K02 | CPU limits and client behaviour | At a 200 millicore CPU limit, a consumer whose processing spent 200 ms of CPU time per message "
            f"was throttled in {lo} % to {hi} % of its CPU periods in all five repeats, and `Environment.ProcessorCount` read 1 there and 2 at the "
            "chart's 1500 millicores: the CPU limit rounded up, as Microsoft documents for a CPU utilization limit. Neither member's partitions were "
            "assigned, revoked or lost during the steady run at either limit, and no member recorded a consumer error in it; missed heartbeats are not "
            "observed directly. Only the subject's limit was lowered, from 1500 to 200 millicores; the witness kept 1500 millicores, and no other limit "
            "was tested. Five repeats each; synthetic workload. | confirmed | [Report](results/K02/2026-12-18.md) |")


def table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    out += ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]
    return "\n".join(out)


def build_json(raw, m):
    cand, arch, pods = m["cand"], m["arch"], m["pods"]
    reps = {c: cand[c]["repeats"] for c in CONFIGS}

    def per(c, fn):
        return [{"repeat": r["repeat"], **fn(r)} for r in reps[c]]

    def both(c, fn):
        return per(c, lambda r: {mem: fn(r["consumer"]["k02"][mem]) for mem in MEMBERS})

    def mut(name):
        s = m["mut"][name]
        return {"workflow_run_id": MUTATION[name]["run"], "commit": s["commit"], "suite": s["suite"], "measurement_complete": s["measurement_complete"],
                "break_passed": s["break_passed"], "numerator": s["numerator"], "denominator": s["denominator"],
                "summary_zip_sha256": INPUT_FILES[MUTATION[name]["key"]][1]}

    full = mut("full")
    full["prove"] = "equivalent"
    full["prove_source"] = PROVE_URL
    validity = {}
    for c in CONFIGS:
        validity[c] = {"candidate_status": cand[c]["status"], "gate": cand[c]["gate"], "repeats": [
            {"repeat": r["repeat"], "status": r["status"], "consumer_status": r["consumer"]["status"], "reasons": r["reasons"],
             "members": {mem: {"pods_json": pods[c][f]["pods_json"], "log": pods[c][f]["log"]}
                         for f in sorted(pods[c]) if repeat_of(f) == r["repeat"] for mem in [member_of(f)]}} for r in reps[c]]}
    data = {"publication": {
        "item": "K02", "workload": "synthetic",
        "run": {"workflow_run_id": RUN_NUM, "attempt": 1, "event": "workflow_dispatch", "ref": "main", "head_sha": HEAD,
                "created_at": RUN_CREATED, "conclusion": "success", "run_id": RUN_ID},
        "expected_outcome": {"path": EXPECTED_PATH, "sha256": EXPECTED_SHA},
        "scenario_definition": {"path": SCENARIO_PATH, "sha256": SCENARIO_SHA},
        "proposed_verdict": m["verdict"],
        "rule": "scenarios/K02/expected.yaml verdict.confirmed_when: H1 holds and H5 holds.",
        "hypotheses": dict(m["hyp"]),
        "hypotheses_note": "H2 and H3 are published on their own lines and do not change the verdict (verdict.separate_lines).",
        "k02": {c: [{"repeat": r["repeat"], "subject": r["consumer"]["k02"]["subject"], "witness": r["consumer"]["k02"]["witness"],
                     "subject_throttled_share_percent": share(r["consumer"]["k02"]["subject"])} for r in reps[c]] for c in CONFIGS},
        "recorded_only": {
            "H4_partitions_lost": {c: both(c, lambda x: x["steady_events"]["lost"]) for c in CONFIGS},
            "statistics": {c: both(c, lambda x: x["statistics"]) for c in CONFIGS},
            "thread_pool": {c: both(c, lambda x: {"min_worker_threads": x["thread_pool_min_worker_threads"],
                                                  "max_worker_threads": x["thread_pool_max_worker_threads"]}) for c in CONFIGS},
            "throttling_at_baseline": {"C0": both("C0", lambda x: x["throttling"])},
            "steady_errors_at_baseline": {"C0": both("C0", lambda x: x["steady_errors"])},
            "processed_again": {c: per(c, lambda r: {"processed_again": r["consumer"]["counts"]["processed_again"]}) for c in CONFIGS},
        },
        "committed_never_processed": {"mode": "finding", "separate_line": True, "present": m["cnp"],
                                      "per_repeat": {c: [r["consumer"]["counts"]["committed_never_processed"] for r in reps[c]] for c in CONFIGS}},
        "validity": validity,
        "producer_counts": {c: per(c, lambda r: {k: r["counts"][k] for k in ("ok", "loss", "phantom", "reported_failure", "duplicate", "reorder")}) for c in CONFIGS},
        "broker_connection_counts": {**{c: per(c, lambda r: {k: v for k, v in r["broker_count"].items() if k != "client_id"}) for c in CONFIGS},
                                     "consumer_members": "not captured"},
        "archives": arch,
        "environment": {"namespace_sku": "Premium", "processing_units": 1, "region": "uksouth", "node_size": "Standard_D4ds_v5",
                        "node_size_source": "inferred from infra/cluster/aks.tf line 44 (the workload pool) at the run head; not captured by the run",
                        "nodes_by_configuration": {c: sorted({v["node"] for v in pods[c].values()}) for c in CONFIGS}},
        "versions": cand["C0"]["versions"],
        "timings": {c: {"candidate": cand[c]["timings"], "job": {"name": n, "job_id": j[0], "started": j[2], "ended": j[3]}}
                    for n, j in JOBS.items() for c in [j[1]]},
        "mutation_acceptance": {"fast": mut("fast"), "full_suite": full, "relevance_check": MUTATION_RELEVANCE},
        "inputs": [{"name": INPUT_SOURCES[k][0], "source": INPUT_SOURCES[k][1], "sha256": INPUT_FILES[k][1]} for k in INPUT_FILES],
    }, "candidates": cand}
    return json.dumps(data, indent=2, ensure_ascii=True) + "\n"


def render_md(raw, m):
    cand, arch, hyp, pods = m["cand"], m["arch"], m["hyp"], m["pods"]
    reps = {c: cand[c]["repeats"] for c in CONFIGS}
    k = lambda c, r, mem: reps[c][r]["consumer"]["k02"][mem]
    lo, hi = c1_range(m)
    c0_shares = [Decimal(share(k("C0", i, "subject"))) for i in range(5)]
    c0_lo, c0_hi = str(min(c0_shares)), str(max(c0_shares))
    wit = [Decimal(share(k(c, i, "witness"))) for c in CONFIGS for i in range(5)]
    margin = min(range(5), key=lambda i: 2 * k("C1", i, "subject")["throttling"]["nr_throttled"] - k("C1", i, "subject")["throttling"]["nr_periods"])
    nt, np_ = (k("C1", margin, "subject")["throttling"][x] for x in ("nr_throttled", "nr_periods"))
    thr = Fraction(np_, 2)
    thr_s = str(thr.numerator) if thr.denominator == 1 else f"{float(thr)}"
    pair = lambda c, r, fn: f"{fn(k(c, r, 'subject'))} / {fn(k(c, r, 'witness'))}"
    tabs = {}
    for c in CONFIGS:
        rows = []
        for i in range(5):
            rows.append([i + 1,
                         pair(c, i, lambda x: x["cpu_max"]), pair(c, i, lambda x: x["processor_count"]),
                         pair(c, i, lambda x: f"{x['thread_pool_min_worker_threads']} to {x['thread_pool_max_worker_threads']}"),
                         pair(c, i, lambda x: x["throttling"]["nr_throttled"]), pair(c, i, lambda x: x["throttling"]["nr_periods"]),
                         pair(c, i, lambda x: share(x) + " %"), pair(c, i, lambda x: x["throttling"]["throttled_usec"]),
                         pair(c, i, lambda x: x["processing"]["rows"]), pair(c, i, lambda x: ms1(x["processing"]["duration_microseconds_max"])),
                         pair(c, i, lambda x: "/".join(str(x["steady_events"][e]) for e in ("assigned", "revoked", "lost"))),
                         pair(c, i, lambda x: x["steady_errors"]["rows"]), pair(c, i, lambda x: x["statistics"]["rows"]),
                         pair(c, i, lambda x: x["statistics"]["last_rebalance_cnt"]),
                         pair(c, i, lambda x: ", ".join(x["statistics"]["rebalance_reasons"]) or "none")])
        tabs[c] = table(["Repeat", "cpu_max (S / W)", "processor_count", "Thread pool min to max", "nr_throttled", "nr_periods", "Throttled share",
                         "throttled_usec", "Processed rows", "Longest processing (ms)", "Steady assigned/revoked/lost", "Steady error rows",
                         "Statistics rows", "Last rebalance_cnt", "Rebalance reasons"], rows)
    h1_rows = table(["Repeat", "nr_throttled", "Half of nr_periods", "Throttled share"],
                    [[i + 1, k("C1", i, "subject")["throttling"]["nr_throttled"],
                      (lambda f: str(f.numerator) if f.denominator == 1 else str(float(f)))(Fraction(k("C1", i, "subject")["throttling"]["nr_periods"], 2)),
                      share(k("C1", i, "subject")) + " %"] for i in range(5)])
    t_prod = table(["Configuration", "Repeat", "ok", "loss", "phantom", "reported_failure", "duplicate", "reorder", "Broker connections (maximum)",
                    "Broker connections (first after drain)"],
                   [[c, r["repeat"]] + [r["counts"][x] for x in ("ok", "loss", "phantom", "reported_failure", "duplicate", "reorder")] +
                    [r["broker_count"]["maximum"], r["broker_count"]["first_post_drain"]] for c in CONFIGS for r in reps[c]])
    t_val = table(["Configuration", "Repeat", "Status", "Consumer status", "Reasons"],
                  [[c, r["repeat"], r["status"], r["consumer"]["status"], ", ".join(r["reasons"]) or "none"] for c in CONFIGS for r in reps[c]])
    t_pods = table(["Configuration", "Repeat", "Member", "Pod JSON", "Log", "Log bytes", "Phase", "Container ended", "Exit code"],
                   [[c, repeat_of(f), member_of(f), f"`{pods[c][f]['pods_json']}`", f"`{pods[c][f]['log']}`", pods[c][f]["log_bytes"],
                     pods[c][f]["phase"], pods[c][f]["reason"], pods[c][f]["exit_code"]]
                    for c in CONFIGS for f in sorted(pods[c], key=lambda f: (repeat_of(f), member_of(f)))])
    t_run = table(["Configuration", "Job", "Job window (UTC)", "Worker started (UTC)", "Judge completed (UTC)", "Duration (s)"],
                  [[j[1], n, f"{j[2]} to {j[3]}", cand[j[1]]["timings"]["worker_started_utc"], cand[j[1]]["timings"]["judge_completed_utc"],
                    f"{cand[j[1]]['timings']['duration_seconds']:.1f}"] for n, j in JOBS.items()])
    rowsw = []
    for rp in (2, 3, 4, 5):
        w = WITNESS_ROWS[rp]
        cb = w["callbacks"]
        rowsw.append([rp, f"{w['snap'][0]} and {w['snap'][1]}", f"row {cb[0][0]} at {cb[0][1]}", f"row {cb[1][0]} at {cb[1][1]} ({seconds(cb[0][1], cb[1][1]):.3f} s later)",
                      f"row {cb[2][0]} at {cb[2][1]} ({seconds(cb[1][1], cb[2][1]):.3f} s later)",
                      f"rows {w['stat_first'][0]} to {w['stat_last'][0]}", f"row {w['close'][0]} at {w['close'][1]}"])
    d1 = [seconds(w["callbacks"][0][1], w["callbacks"][1][1]) for w in WITNESS_ROWS.values()]
    d2 = [seconds(w["callbacks"][1][1], w["callbacks"][2][1]) for w in WITNESS_ROWS.values()]
    q1 = lambda x: str(x.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))
    gap1 = f"{q1(min(d1))} s" if q1(min(d1)) == q1(max(d1)) else f"{q1(min(d1))} s to {q1(max(d1))} s"
    gap2 = f"{max(d2).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)} s"
    t_wit = table(["C1 repeat", "Start snapshot: first and second read last row sequence", "Callback 1: assigned 32 partitions",
                   "Callback 2: revoked 32 partitions", "Callback 3: assigned 16 partitions (16 to 31)",
                   "Statistics rows, each reading `cgrp_rebalance_cnt` 3", "Close: revoked 16 partitions (16 to 31)"], rowsw)
    node_line = "; ".join(f"{c}: {', '.join(sorted({v['node'] for v in pods[c].values()}))}" for c in CONFIGS)
    a = lambda key: f"{REPO}/actions/runs/{RUN_NUM}/artifacts/{ARTIFACT_IDS[key]}"
    arts = "\n".join(f"- {c} {n}: [{ARTIFACT_IDS[key]}]({a(key)}), `{ARTIFACT_NAMES[key]}`."
                     for c, n, key in (("C0", "candidate", "c0cand"), ("C0", "archive", "c0arch"), ("C0", "pods", "c0pods"),
                                       ("C1", "candidate", "c1cand"), ("C1", "archive", "c1arch"), ("C1", "pods", "c1pods")))
    logs = "\n".join(f"- {c} `{n}` job log: [{j[0]}]({RUN_URL}/job/{j[0]}), SHA-256 `{INPUT_FILES[j[4]][1]}`." for n, j in JOBS.items() for c in [j[1]])
    v = cand["C0"]["versions"]
    f = m["mut"]["fast"]
    g = m["mut"]["full"]
    reorders = [(c, r["repeat"], r["counts"]["reorder"]) for c in CONFIGS for r in reps[c] if r["counts"]["reorder"]]
    reorder_s = "; ".join(f"{c} repeat {rp}: {n}" for c, rp, n in reorders)
    md = f"""# K02: at a 200 millicore CPU limit the consumer was throttled in every repeat and `Environment.ProcessorCount` followed the limit; no member's partitions were assigned, revoked or lost during the steady run

In run 50249211496 on Event Hubs Premium, a consumer whose processing spent 200 ms of CPU time per message was throttled in {lo} % to {hi} % of its CPU periods at a 200 millicore limit in all five repeats, and `Environment.ProcessorCount` read 1 there and 2 at 1500 millicores, the limit rounded up, so the proposed verdict is `confirmed`. Neither member's partitions were assigned, revoked or lost during the steady run in any of the ten repeats, and no member recorded a consumer error in it, so H2 is contradicted and H3 is not tested; missed heartbeats are not observed directly. Only the subject's limit was lowered, from 1500 to 200 millicores, with the witness kept at 1500 millicores, and the workload is synthetic.

Proposed verdict: `confirmed`.

## In plain words

Each repeat ran two consumers of one consumer group: a subject that computed for 200 ms of CPU time per message, and a witness that only waited. In C0 the subject's CPU limit was 1500 millicores, the chart's limit. In C1 it was 200 millicores. The witness kept 1500 millicores in both.

At 200 millicores the subject was throttled in {lo} % to {hi} % of its CPU periods, in every repeat. At 1500 millicores it was throttled in {c0_lo} % to {c0_hi} % of them. The witness was throttled in at most {max(wit)} % of its periods in any repeat. `Environment.ProcessorCount` read 1 in the C1 subject and 2 in every other member, which is the CPU limit rounded up to a whole number, as Microsoft documents.

No member's partitions were assigned, revoked or lost during the steady run, at either limit, and no member recorded a consumer error in it. So the test shows no sign that the throttled consumer left its group. It does not show that this cannot happen: it tested two limits, one synthetic load and five repeats each. Whether CPU throttling can make librdkafka miss heartbeats is not observed directly, and the verdict does not decide it.

## What was tested

- C0: the subject's CPU limit is 1500 millicores, the chart's limit. C1: it is 200 millicores. The witness keeps 1500 millicores in both. Every member has a 4Gi memory limit.
- Processing: the subject spends each message's 200 ms processing delay computing on the CPU until its process has used 200 ms of CPU time, so a throttled subject takes longer per message. The witness waits 200 ms.
- The workload is synthetic: 4 messages per second for 150 s, 600 messages in each repeat, with 200 ms of CPU-bound processing per message on the subject. Production-shaped CPU load is not tested.
- Five repeats of each configuration were run and all ten are counted.
- Only 1500 and 200 millicores are tested on the subject; every other CPU limit is not tested. The witness keeps 1500 millicores, so a rebalance would show the effect of one throttled member, not of a throttled group.
- The 480000 ms member window and the 30000 ms completion deadline are policy values, not measurements. The window is longer than the C-series 360000 ms so that the throttled subject can process its share after the start line (`scenarios/K02/expected.yaml`, `assessment_rules`).
- Each node is a Standard_D4ds_v5 with 4 vCPUs, so the processor count is the limit rounded up, not the node's count, only because the limit is below 4 cores. The node size is inferred (see "Environment and versions").

## What Microsoft, Kubernetes, the Linux kernel and librdkafka say

Each statement was read on 2026-12-20 and checked in the downloaded text.

- Microsoft, [Environment.ProcessorCount](https://learn.microsoft.com/en-us/dotnet/api/system.environment.processorcount), Remarks (page text, no version): on Linux "If the process is running with a CPU utilization limit, the CPU utilization limit rounded up to the next whole number", and "The value returned by this API is fixed at .NET runtime startup for the process lifetime."
- Kubernetes, [Resource Management for Pods and Containers](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/) (page text, no version): "cpu limits are enforced by CPU throttling. When a container approaches its cpu limit, the kernel will restrict access to the CPU corresponding to the container's limit."
- Linux, [cgroup-v2.rst](https://github.com/torvalds/linux/blob/e1a93c1918306748a44cba93fdb3acc0cbfc2c68/Documentation/admin-guide/cgroup-v2.rst) at `e1a93c19` (raw file SHA-256 `0778b37810a75c6b32975413333fdfe328df7ade2c81bd029ea8acf06961d6ad`): `cpu.stat` lists `nr_periods`, `nr_throttled` and `throttled_usec` (lines 1157 to 1159); `cpu.max` is "The maximum bandwidth limit" in the format `$MAX $PERIOD` (lines 1214 to 1220).
- librdkafka v2.16.0 [STATISTICS.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md) (raw file SHA-256 `a59fa89d915006a205f26e4894ae5962157112776863b8e88782395dc5f516d5`): line 211 `rebalance_cnt`, "Total number of rebalances (assign or revoke).", of type `int`, which line 42 defines as "Integer counter (64 bits wide). Ever increasing."; line 212 `rebalance_reason`, "Last rebalance reason, or empty string." The statistics document no heartbeat counter or latency.
- librdkafka v2.16.0 [CONFIGURATION.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md) line 131: `session.timeout.ms` "Client group session and failure detection timeout. The consumer sends periodic heartbeats (heartbeat.interval.ms) to indicate its liveness to the broker. If no hearts are received by the broker for a group member within the session timeout, the broker will remove the consumer from the group and trigger a rebalance." No primary source read links CPU throttling to those heartbeats.
- Microsoft, [Ddsv5 series sizes](https://learn.microsoft.com/en-us/azure/virtual-machines/sizes/general-purpose/ddsv5-series) (page text, no version): Standard_D4ds_v5 has 4 vCPUs and 16 GiB of memory.

## Results by repeat

Each cell holds the subject's value, then the witness's (S / W). The throttled share is `nr_throttled * 100 / nr_periods`, rounded to one decimal place, half up.

**C0, subject limit 1500 millicores**

{tabs['C0']}

**C1, subject limit 200 millicores**

{tabs['C1']}

## Hypotheses

The verdict covers the documented half of the item, `ProcessorCount` under a CPU limit. The other half, whether CPU throttling makes a consumer lose its group, has no documented expectation: H2 and H3 report what happened at two limits, and no primary source read links CPU throttling to librdkafka heartbeats. Missed heartbeats are not observed directly, because librdkafka's statistics document no heartbeat counter or latency. A steady rebalance or lost assignment, with the rebalance reason librdkafka reports, would be the evidence, and that a late heartbeat caused it would be inference.

- H1, the subject is throttled at 200 millicores under this load: {hyp['H1_subject_throttled']}. Rule: all 5 repeats counted and in each `nr_throttled` is at least half of `nr_periods`. Read: the five C1 repeats below. The narrowest margin is C1 repeat {margin + 1}, with `nr_throttled` {nt} against a threshold of {thr_s} (half of {np_}).

{h1_rows}

- H2, the group rebalances or loses partitions during the steady run while the subject is throttled, when it does not at the baseline: {hyp['H2_steady_rebalance']}. Rule: H1 holds, and in all 5 counted C1 repeats every member's steady assigned + revoked + lost is 0. Read: that sum is 0 for both members in all 10 repeats (C0 and C1). This is on its own line and does not change the verdict.
- H3, in a C1 repeat that shows a steady rebalance, no member records a consumer error: {hyp['H3_no_error_during_rebalance']}. Rule: holds when at least one counted C1 repeat shows a steady rebalance (some member's steady assigned + revoked + lost is at least 1) and in every such repeat every member's steady error rows are 0; contradicted when in at least one such repeat some member has an error row; otherwise `not_tested`. No C1 repeat shows a steady rebalance, so there is nothing to test. Both members' steady error rows are 0 in all 10 repeats. This is on its own line and does not change the verdict.
- H5, `Environment.ProcessorCount` follows the CPU limit, rounded up: {hyp['H5_processor_count']}. Rule: all 5 repeats of C0 and of C1 counted and in each the witness's `processor_count` is 2 and the subject's is 2 in C0 and 1 in C1. Read: the `processor_count` column above.
- Verdict rule: H1 holds and H5 holds, so the verdict is `confirmed` (`scenarios/K02/expected.yaml`, `verdict.confirmed_when`).

## Recorded only

- H4, partitions lost: each member's steady `lost` count is 0 in all 10 repeats (the steady assigned/revoked/lost column above).
- Thread pool sizes: in every repeat the minimum worker threads equals the member's `processor_count` and the maximum is 32767 (the thread pool column above).
- Baseline throttling (C0): the throttled shares of C0 above. Baseline steady errors (C0): 0 error rows for both members in every repeat.
- `processed_again`: 0 in all 10 repeats. `committed_never_processed`: absent. It is 0 in all 10 repeats, so the finding does not fire.
- The librdkafka statistics. The last `rebalance_cnt` in each member's steady span is 1 for the subject in all 10 repeats. For the witness it is 1 in every C0 repeat and in C1 repeat 1, and 3 in C1 repeats 2 to 5, with the reason "rebalance in progress" in those four. `rebalance_cnt` counts every rebalance since the client started, and `rebalance_reason` is the last one, whenever it happened (librdkafka STATISTICS.md lines 42, 211 and 212, cited above). So the value 3 does not by itself show a rebalance in the steady span. No member has a `partition_event` row in the span, in any repeat.
- The witness's callbacks in C1 repeats 2 to 5 were measured by Hari in the run's Azure archive with `witness-rows.sh` and recorded in [control action 7882144014]({WITNESS_URL}); agent sessions did not read Azure (AGENTS.md hard safety rule 3), and this generator does not recompute them. The rows are the witness's own `partition_event` rows:

{t_wit}

  In each of the four repeats the witness was assigned all 32 partitions, gave all 32 up {gap1} later, and was assigned partitions 16 to 31 again within {gap2}. All three callbacks come before the last row of the start snapshot, so all three are before the steady span, which starts after the second read. Every statistics row from row 19 to the last one before the close reads `cgrp_rebalance_cnt` 3. The next callback is the revoke of partitions 16 to 31 when the witness closes. Revoking all partitions and assigning half of them again has the shape of an eager rebalance; that this is what happened, and that the subject joining the group at about that time caused it, is inference from the rows. The rows do not show whether, or why, the subject joined later in repeats 2 to 5 than in repeat 1.

## Producer side, run timestamps and broker connections

{t_prod}

The `reorder` count is {reorder_s}; no rule of `expected.yaml` reads it, and it is recorded here only. Broker connection counts are the load generator producer's only, and are lower bounds, as each repeat's `broker_count.lower_bound` records. The candidates record no consumer broker count: the members' statistics rows hold only consumer group fields (docs/operations/verifier-contract.md line 128), so the consumers' connections are not captured.

{t_run}

## Run validity and evidence

- Run [{RUN_NUM}]({RUN_URL}), attempt 1, event `workflow_dispatch`, ref `main`, head `{HEAD}`, created {RUN_CREATED}, conclusion `success`. The `probe` job ran C0 and `full-C3` ran C1 (`.github/workflows/scenario.yml` line 547 runs phase C1 for K02 in that job).
- Both candidates are `complete_valid` with `gate` null and no reasons, and all 10 repeats are counted.

{t_val}

- Every consumer member container of every repeat ended with phase `Succeeded`, reason `Completed` and exit code 0, no pod has a `status.reason`, and the pod collection of each reports no gap, from the pod JSON of the pods artifacts. All members ran on one node ({node_line}). The 20 consumer container logs are empty files (0 bytes); the other 32 logs are not. The exit outcomes come from the pod JSON, not from the empty logs.

{t_pods}

- C0 archive: `archive_complete` true, no gaps, {arch['C0']['expected_units']} expected units, manifest SHA-256 `{arch['C0']['manifest_sha256']}`.
- C1 archive: `archive_complete` true, no gaps, {arch['C1']['expected_units']} expected units, manifest SHA-256 `{arch['C1']['manifest_sha256']}`.

Artifacts of the run (each ZIP's SHA-256 is in the JSON `inputs` list):

{arts}

Job logs, read with the REST API on 2026-12-20:

{logs}

Artifacts of the run expire {ARTIFACT_EXPIRY}.

## Environment and versions

- Event Hubs namespace SKU Premium, 1 processing unit and region uksouth, from the Terraform plan lines of the job logs, each for `{m['resource']['probelog'][2:].split(' will')[0]}`: `probe` log (C0) lines 1627, 1636 and 1642; `full-C3` log (C1) lines 1399, 1408 and 1414 (`capacity`, `location`, `sku`; the lines carry colour escapes and timestamps and are cited by number, not quoted).
- AKS node size Standard_D4ds_v5 is inferred from `infra/cluster/aks.tf` line 44 (the workload pool) at the run head, not captured from the run.
- Versions, equal in C0 and C1: Confluent.Kafka `{v['confluent_kafka']}`, librdkafka `{v['librdkafka']}`, .NET `{v['dotnet']}`, verifier `{v['verifier']}`, workload generator `{v['workload_generator']}`.
- Source commit: `{HEAD}`.

## Mutation acceptance

- Acceptance run: C5 mutation run [{MUTATION['fast']['run']}]({REPO}/actions/runs/{MUTATION['fast']['run']}), `suite` `fast`, on `{ACCEPT}` (the merge of pull request 944), concluded `success`. Its `summary.json` reports `measurement_complete` true, `break_passed` true, no incomplete reasons and {f['numerator']} of {f['denominator']}.
- Full-suite check: run [{MUTATION['full']['run']}]({REPO}/actions/runs/{MUTATION['full']['run']}), `suite` `full`, on `{ACCEPT}`, concluded `success`. Its `summary.json` reports `measurement_complete` true, `break_passed` true, no incomplete reasons and {g['numerator']} of {g['denominator']}. `prove` reported `equivalent` with no lost mutants, as [control action 7877787448]({PROVE_URL}) records; no artifact holds the `prove` output, so this report cites that comment for it.
- The verifier, the scenario files and the workflow that produced the run are unchanged between the run head `{HEAD}` and `{ACCEPT}`: `git diff --name-only` between them lists no path under `src/`, `scenarios/`, `infra/`, `charts/` or `.github/`.
- The mutation relevance check from `{ACCEPT}` to this pull request's head reports `{MUTATION_RELEVANCE['status']}`, so this pull request changes no mutation input (docs/agents/factory-scenarios.md "Evidence pack").

## Not tested

- Every CPU limit other than 1500 and 200 millicores on the subject.
- Production-shaped CPU load. The load is synthetic.
- A throttled witness or a throttled group: only the subject's limit was lowered.
- Missed heartbeats directly: no librdkafka statistic counts them, so the test cannot say that a heartbeat was or was not late.

## Sources

- Run [{RUN_NUM}]({RUN_URL}), its artifacts and job logs, as listed above and in the JSON `inputs`.
- Scenario definition and expected outcome at the run head: [scenarios/K02/scenario.yaml]({REPO}/blob/{HEAD}/scenarios/K02/scenario.yaml) (SHA-256 `{SCENARIO_SHA}`) and [scenarios/K02/expected.yaml]({REPO}/blob/{HEAD}/scenarios/K02/expected.yaml) (SHA-256 `{EXPECTED_SHA}`).
- Provenance, not a source of any number: the control session's reading of the run, [control action 7851331158]({PRELIM_URL}). This report recomputes every value from the pinned inputs, and the generator fails if its result differs from that reading's table or its hypothesis outcomes. That reading's statement that the witness's `rebalance_cnt` 3 was "in the steady span" is not what the rows show; see "Recorded only".
- The witness's callbacks: [control action 7882144014]({WITNESS_URL}), the result of the script Hari ran in Azure Cloud Shell. They are not recomputed from the pinned inputs.
- The sources of "What Microsoft, Kubernetes, the Linux kernel and librdkafka say", at the versions and lines given there.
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
        expect(args.inputs, "R1.1", "--inputs DIR is required")
        raw = load_inputs(args.inputs)
        m = compute(raw)
        json_text, md, row = build_json(raw, m), render_md(raw, m), render_row(m)
        readme = (ROOT / "README.md").read_text(encoding="utf-8").split("\n")
        expect(readme[README_LINE - 1].startswith("| K02 |"), "R6", f"README.md line {README_LINE} is not the K02 row")
        if args.check:
            bad = []
            if (ROOT / JSON_PATH).read_text(encoding="utf-8") != json_text:
                bad.append(JSON_PATH)
            if (ROOT / MD_PATH).read_text(encoding="utf-8") != md:
                bad.append(MD_PATH)
            if readme[README_LINE - 1] != row:
                bad.append(f"README.md line {README_LINE}")
            if bad:
                print("FAIL check: differs: " + ", ".join(bad))
                return 1
            print("PASS check")
            return 0
        (ROOT / "results/K02").mkdir(parents=True, exist_ok=True)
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
