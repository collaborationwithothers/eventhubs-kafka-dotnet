#!/usr/bin/env python3
"""Writes the C07 evidence pack and proposed verdict for scenario.yml run 48279696553.

Run it with `python3 -I`. The inputs are the six artifact ZIPs and two job logs of the run and the mutation
summary ZIP of the accepted C5 mutation run 48235053178, all downloaded to one directory outside the
repository (INPUT_FILES names the files).

  make_results.py --inputs DIR               check everything, write results/C07/2026-12-09.json and .md and
                                             README.md line 36, and print the README row
  make_results.py --inputs DIR --check       re-render and require byte equality with the committed files
  make_results.py --inputs DIR --self-test   check the rule predicates at, below and above each boundary

Every measured number in the files is computed here from the pinned inputs and the rules of scenarios/C07/expected.yaml.
Typed text states a fact about the inputs only where check_fixed_claims confirms it. Other typed values are not guarded
by --check: the workload parameters, the environment lines of the job logs and the cited line numbers of the sources, each of
which was read by hand and is recorded in receipt.md. A failure prints `FAIL <check>: <reason>` and exits 1.
The generator reads no network and holds no secret.
"""

import argparse
import decimal
import hashlib
import io
import json
import pathlib
import sys
import zipfile

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[4]
REPO = "https://github.com/collaborationwithothers/eventhubs-kafka-dotnet"
RUN_ID_NUM = 48279696553
RUN_URL = f"{REPO}/actions/runs/{RUN_ID_NUM}"
RUN_ID = "c07-48279696553-1"
HEAD = "18801c22692c943cff3c6eebbd8cd1d52b9e1860"
RUN_CREATED = "2026-12-09T10:18:06Z"
ARTIFACT_EXPIRY = "2027-03-09T10:18:08Z"  # expires_at of all six artifacts, from the artifacts API
MUTATION_EXPIRY = "2027-03-09T05:18:52Z"
MUTATION_RUN = 48235053178
MUTATION_ARTIFACT = 16254697430
MUTATION_COMMIT = "b1ea1a7705071383d36b9b1710e7266e801594da"
JSON_PATH = "results/C07/2026-12-09.json"
MD_PATH = "results/C07/2026-12-09.md"
README_LINE = 36
CONTROL_ACTION_URL = f"{REPO}/issues/810#issuecomment-7560436732"
DISPATCH_URL = f"{REPO}/issues/810#issuecomment-7547772742"
DISPATCH_REQUEST_URL = f"{REPO}/issues/810#issuecomment-7545721039"

EXPECTED_PATH = "scenarios/C07/expected.yaml"
EXPECTED_SHA = "ae776ce5284b7050b41a8f9aeab44194eb650b46db03c54d26739ea3b52726f0"
SCENARIO_PATH = "scenarios/C07/scenario.yaml"
SCENARIO_SHA = "4b9c89fc28a8d3e517a14c133a1b535187c1e62f6c80de579591d13868e932ed"
CONFIGS = ("C0", "C1")
REPEATS = [1, 2, 3, 4, 5]

# key -> (file name in the inputs directory, SHA-256)
INPUT_FILES = {
    "c0cand": ("c07-C0-candidate.zip", "b9157b567259a8621260a2c5106298092b847a43f8ec1330329152f4d1eed235"),
    "c1cand": ("c07-C1-candidate.zip", "f5c2b2f3d5c91737f80dbdd9b0059f8ce26d50b442004656a00b47d7f27cb004"),
    "c0arch": ("c07-C0-archive.zip", "5698e10798ec2e99050aee11c11ef721e4274b7dea4ba8dc5385c0db23abd3df"),
    "c1arch": ("c07-C1-archive.zip", "13e99eece4fdb473eaf56347404c05757803f584f617a78cbf625c4d191d9b8d"),
    "c0pods": ("c07-C0-pods.zip", "d65a2ac65003674b19533809805355860c937ad74124056b7fce2b60f87cd2aa"),
    "c1pods": ("c07-C1-pods.zip", "df24e7ad6107150d52edacf9f4003311e7a47c66527b32efbe18adf1060abce9"),
    "c0log": ("probe.log", "2d0bf2f1b68c05479f63062518777f9035fe1b241c57aa3d9f816815ea510eb2"),
    "c1log": ("full-C3.log", "f2697ff1215d705fad3d2d028900f8594dc28eb3c0cac870dee87403c56786ab"),
    "c5": ("c5-summary.zip", "8d5399266ef1193d728451cf8f298b3a962db74274b18f7dbdffcd0971b46d3f"),
}
MEMBER_PINS = {
    ("c0cand", "candidate.json"): "8faacdb8bdbb4c5a4985e6446e74088527fc029a704b8d935d82d9b2d5b4f188",
    ("c1cand", "candidate.json"): "a29a35e79589971a13eeddc47c7a221da935b3359f8f2474a9957ad10a2c196d",
    ("c0arch", "archive-receipt.json"): "18e09f147183d15c6fccbb31879314476035ea09ecb931acc27f38eaa8919e1c",
    ("c0arch", "archive-manifest.json"): "f205e528f39084df2bca52e641eb9a8af8311c9b07b7cf22630b8c4024ce9866",
    ("c1arch", "archive-receipt.json"): "793e8a260a63e21dbcd66f2817a76367014231dfecca81156a55e14ebbabc138",
    ("c1arch", "archive-manifest.json"): "2b11c76900933228b1841fc0a5ae11c7cf87ce124ab635c841d3646e7796feed",
    ("c5", "summary.json"): "76d02cc39f8362d71d5f4a17ca5015adffd36b91813d1046786ca2f5cf55cafc",
}
ARTIFACTS = {
    "C0": [("candidate", 16282621931, "c07-C0-candidate-48279696553-1", "c0cand"),
           ("archive", 16284638891, "c07-C0-archive-48279696553-1", "c0arch"),
           ("pods", 16281538064, "c07-C0-pods-48279696553-1", "c0pods")],
    "C1": [("candidate", 16296928065, "c07-C1-candidate-48279696553-1", "c1cand"),
           ("archive", 16297828658, "c07-C1-archive-48279696553-1", "c1arch"),
           ("pods", 16297082786, "c07-C1-pods-48279696553-1", "c1pods")],
}
LOGS = {"C0": (148218667503, "probe", "c0log"), "C1": (148304462286, "full-C3", "c1log")}
# Line numbers of the Terraform plan lines (capacity, location, sku) in each job log; cited by number, never quoted.
LOG_LINES = {"C0": (1601, 1610, 1616), "C1": (1399, 1408, 1414)}


class Fail(Exception):
    pass


def fail(check, message):
    raise Fail(f"{check}: {message}")


def expect(condition, check, message):
    if not condition:
        fail(check, message)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


# ----------------------------------------------------------------------------------------------
# Loading and input checks


class Ctx:
    pass


def read_inputs(directory):
    raw = {}
    for key, (name, _) in INPUT_FILES.items():
        path = pathlib.Path(directory) / name
        expect(path.is_file(), "G1", f"missing input {name}")
        raw[key] = path.read_bytes()
    return raw


def strict_json(data, label):
    def no_dupes(pairs):
        keys = [k for k, _ in pairs]
        expect(len(keys) == len(set(keys)), "G1", f"duplicate key in {label}")
        return dict(pairs)
    return json.loads(data.decode("utf-8"), object_pairs_hook=no_dupes)


def zip_member(raw, key, member):
    with zipfile.ZipFile(io.BytesIO(raw[key])) as z:
        return z.read(member)


def new_context(raw, expected_text, scenario_text):
    c = Ctx()
    c.raw = raw
    for key, (name, pin) in INPUT_FILES.items():
        expect(sha256(raw[key]) == pin, "G1", f"{name} does not match its pinned SHA-256")
    for (key, member), pin in MEMBER_PINS.items():
        expect(sha256(zip_member(raw, key, member)) == pin, "G1", f"{key}:{member} does not match its pinned SHA-256")
    expect(sha256(expected_text.encode("utf-8")) == EXPECTED_SHA, "G1", f"{EXPECTED_PATH} differs from the run's expected outcome")
    expect(sha256(scenario_text.encode("utf-8")) == SCENARIO_SHA, "G1", f"{SCENARIO_PATH} differs from the run's scenario")
    c.expected_text = expected_text
    c.expected_yaml = yaml.safe_load(expected_text)
    c.cand = {p: strict_json(zip_member(raw, "c0cand" if p == "C0" else "c1cand", "candidate.json"), f"{p} candidate") for p in CONFIGS}
    c.receipt = {p: strict_json(zip_member(raw, "c0arch" if p == "C0" else "c1arch", "archive-receipt.json"), f"{p} receipt") for p in CONFIGS}
    c.manifest = {p: strict_json(zip_member(raw, "c0arch" if p == "C0" else "c1arch", "archive-manifest.json"), f"{p} manifest") for p in CONFIGS}
    c.summary = strict_json(zip_member(raw, "c5", "summary.json"), "mutation summary")
    c.stop = {}
    c.overlap = {}
    c.pods = {}
    c.collect = {}
    for p in CONFIGS:
        key = "c0pods" if p == "C0" else "c1pods"
        for n in REPEATS:
            base = f"{RUN_ID}-{p.lower()}-r{n}-consumer-"
            c.stop[(p, n)] = strict_json(zip_member(raw, key, f"{base}subject/pod-stop.json"), f"{p} r{n} pod-stop")
            c.overlap[(p, n)] = strict_json(zip_member(raw, key, f"{base}subject/overlap-start.json"), f"{p} r{n} overlap-start")
            for role in ("subject", "overlap", "witness"):
                c.collect[(p, n, role)] = strict_json(zip_member(raw, key, f"{base}{role}/collection-status.json"), f"{p} r{n} {role} collection")
            for role in ("overlap", "witness"):
                c.pods[(p, n, role)] = strict_json(zip_member(raw, key, f"{base}{role}/pods.json"), f"{p} r{n} {role} pods")
    return c


def check_expected_text(c):
    text = " ".join(c.expected_text.split())
    for needle in ("equals witness_held_at_start", "is >= 1", "is 0", "below witness_held_at_start",
                   "largest witness_gap.leave_microseconds of C1 is below the smallest of C0",
                   "largest witness_gap.join_microseconds of C1 is below the smallest of C0",
                   "the median witness_gap.leave_microseconds of C1 is >= the median of C0",
                   "the median witness_gap.join_microseconds of C1 is >= the median of C0"):
        expect(needle in text, "G2", f"expected.yaml no longer contains {needle!r}")
    rules = c.expected_yaml["assessment_rules"]
    expect(rules["repeats_per_configuration"] == 5 and rules["replacements"] == 0, "G2", "repeat rules changed")


def reps(c, phase):
    return c.cand[phase]["repeats"]


def valid(r):
    return r["status"] == "complete_valid" and r["consumer"]["status"] == "complete_valid"


def counted(r):
    k = r["consumer"]
    return valid(r) and k["overlap_assigned_before_stop"] is True and k["reassignment"]["microseconds"] is not None


def check_candidates(c):
    for p in CONFIGS:
        cand = c.cand[p]
        expect(cand["scenario_id"] == "C07" and cand["configuration_id"] == p and cand["run_id"] == RUN_ID, "G3", f"{p} identity")
        expect(cand["source_commit"] == HEAD and cand["synthetic"] is True, "G3", f"{p} source commit or synthetic flag")
        expect(cand["status"] == "complete_valid" and cand["gate"] is None and cand["reasons"] == [], "G3", f"{p} status")
        expect([r["repeat"] for r in cand["repeats"]] == REPEATS, "G3", f"{p} repeat slots")
        expect(all(valid(r) and r["reasons"] == [] and r["consumer"]["reasons"] == [] for r in cand["repeats"]), "G3", f"{p} repeats not complete_valid")
        expect(all(counted(r) for r in cand["repeats"]), "G3", f"{p} a repeat is not counted")
        expect(all(r["checks"][k] is True for r in cand["repeats"] for k in ("j1_repeat_slots", "j2_publication_unaccepted", "j3_verifier_receipt",
                                                                             "j4_producer_job_binding", "j5_registered_producer_count",
                                                                             "j6_broker_inventory_coverage")), "G3", f"{p} judge checks")
        expect(cand["versions"] == c.cand["C0"]["versions"], "G3", "versions differ between configurations")
        expect(c.receipt[p]["archive_complete"] is True and c.receipt[p]["gaps"] == [], "G3", f"{p} archive incomplete")
        expect(c.receipt[p]["manifest"]["sha256"] == MEMBER_PINS[("c0arch" if p == "C0" else "c1arch", "archive-manifest.json")], "G3", f"{p} manifest hash")
        expect(c.receipt[p]["identity"]["github_run_id"] == str(RUN_ID_NUM) and c.receipt[p]["identity"]["source_commit"] == HEAD, "G3", f"{p} receipt identity")
        for n in REPEATS:
            st, ov = c.stop[(p, n)], c.overlap[(p, n)]
            expect(st["delete_exit_code"] == 0 and st["terminated"]["exit_code"] == 0 and st["deletion_grace_period_seconds"] == 30, "G3", f"{p} r{n} first subject stop")
            expect(ov["confirmed"] is True and ov["first_running"] is True and ov["apply_exit_code"] == 0 and ov["read_exit_code"] == 0
                   and ov["first_pod_uid"] == st["pod_uid"], "G3", f"{p} r{n} overlap start")
            expect(c.collect[(p, n, "subject")]["gaps"] == [{"kind": "no_pods"}], "G3", f"{p} r{n} subject collection gap is not the deleted pod")
            for role in ("overlap", "witness"):
                expect(c.collect[(p, n, role)]["complete"] is True and c.collect[(p, n, role)]["gaps"] == [], "G3", f"{p} r{n} {role} collection gap")
                it = c.pods[(p, n, role)]["items"]
                expect(len(it) == 1 and it[0]["status"]["containerStatuses"][0]["state"]["terminated"]["exitCode"] == 0, "G3", f"{p} r{n} {role} exit")
                expect(it[0]["spec"]["nodeName"] == st["node"], "G3", f"{p} r{n} {role} on a different node")
    s = c.summary
    expect(s["commit"] == MUTATION_COMMIT and s["measurement_complete"] is True and s["break_passed"] is True, "G3", "mutation summary")


# ----------------------------------------------------------------------------------------------
# Rules of expected.yaml. Each rule takes per-repeat values of the counted repeats; None marks a repeat that is not counted.


def given_up(w):
    return w["revoked_partitions"] + w["lost_partitions"]


def median5(values):
    return sorted(values)[2]


def h3(rows):
    """C0. rows: (held, join_given_up, leave_given_up) per repeat, None when not counted."""
    if len(rows) == 5 and all(r is not None for r in rows):
        if all(r[1] == r[0] and r[2] >= 1 for r in rows):
            return "holds"
        if any(r[1] < r[0] or r[2] < 1 for r in rows):
            return "contradicted"
    return "inconclusive"


def h1(rows):
    """C1. rows: (held, join_given_up, leave_given_up)."""
    if len(rows) == 5 and all(r is not None for r in rows):
        return "holds" if all(r[2] == 0 for r in rows) else "contradicted"
    return "inconclusive"


def h2(rows):
    """C1. rows: (held, join_given_up, leave_given_up)."""
    if len(rows) == 5 and all(r is not None for r in rows):
        if all(1 <= r[1] < r[0] for r in rows):
            return "holds"
        if any(r[1] == r[0] for r in rows):
            return "contradicted"
    return "inconclusive"


def gap_rule(c0, c1):
    """H4 and H5. c0, c1: gap microseconds per repeat, None when not counted."""
    if len(c0) == 5 and len(c1) == 5 and all(v is not None for v in c0 + c1):
        if max(c1) < min(c0):
            return "holds"
        if median5(c1) >= median5(c0):
            return "contradicted"
    return "inconclusive"


def verdict(v1, v2, v3, v4):
    if v1 == "holds" and v2 == "holds" and v3 == "holds" and v4 == "holds":
        return "confirmed"
    if v1 == "contradicted" or v2 == "contradicted" or v4 == "contradicted":
        return "contradicted"
    return "no_verdict"


def row(r):
    k = r["consumer"]
    return (k["witness_held_at_start"], given_up(k["witness_revoked"]["join"]), given_up(k["witness_revoked"]["leave"]))


def recompute(c):
    rows = {p: [row(x) if counted(x) else None for x in reps(c, p)] for p in CONFIGS}
    gj = {p: [x["consumer"]["witness_gap"]["join_microseconds"] if counted(x) else None for x in reps(c, p)] for p in CONFIGS}
    gl = {p: [x["consumer"]["witness_gap"]["leave_microseconds"] if counted(x) else None for x in reps(c, p)] for p in CONFIGS}
    out = {"H3": h3(rows["C0"]), "H1": h1(rows["C1"]), "H2": h2(rows["C1"]), "H4": gap_rule(gl["C0"], gl["C1"]), "H5": gap_rule(gj["C0"], gj["C1"])}
    out["verdict"] = verdict(out["H1"], out["H2"], out["H3"], out["H4"])
    out["not_counted"] = [(p, x["repeat"]) for p in CONFIGS for x in reps(c, p) if valid(x) and not counted(x)]
    out["consumer_errors"] = [(p, x["repeat"], m, x["consumer"]["consumer_errors"][m]) for p in CONFIGS for x in reps(c, p)
                              for m in ("subject", "successor", "witness") if x["consumer"]["consumer_errors"][m] >= 1]
    out["committed_never_processed"] = {p: [x["consumer"]["counts"]["committed_never_processed"] for x in reps(c, p)] for p in CONFIGS}
    out["finding_committed_never_processed"] = any(v >= 1 for p in CONFIGS for v in out["committed_never_processed"][p])
    return out


PINNED = {"H3": "holds", "H1": "holds", "H2": "holds", "H4": "holds", "H5": "inconclusive", "verdict": "confirmed",
          "not_counted": [], "consumer_errors": [], "finding_committed_never_processed": False}


def check_fixed_claims(c, got):
    """Facts the report states in fixed words; each must hold for the inputs, or the text would go stale."""
    every = [x for p in CONFIGS for x in reps(c, p)]
    expect(len(every) == 10, "G5", "not 10 repeats")
    expect(all(x["counts"]["ok"] == 7200 and x["counts"]["loss"] == 0 and x["counts"]["phantom"] == 0 and x["counts"]["reported_failure"] == 0
               and x["counts"]["duplicate"] == 0 for x in every), "G5", "producer counts are not 7200 ok and no loss, phantom, failure or duplicate")
    expect(all(x["consumer"]["counts"]["processed_once"] == 7200 and x["consumer"]["counts"]["processed_again"] == 0
               and x["consumer"]["counts"]["committed_never_processed"] == 0 for x in every), "G5", "a message was processed again or marked done unprocessed")
    expect(all(x["consumer"]["witness_held_at_start"] == 16 for x in every), "G5", "the witness did not hold 16 partitions at the start")
    expect(all(x["consumer"]["witness_revoked"][w]["lost_partitions"] == 0 and x["consumer"]["witness_revoked"][w]["lost_rows"] == 0
               for x in every for w in ("join", "leave")), "G5", "a lost partition event")
    expect(all(given_up(x["consumer"]["witness_revoked"]["join"]) == 5 and given_up(x["consumer"]["witness_revoked"]["leave"]) == 0 for x in reps(c, "C1")),
           "G5", "C1 join and leave given up are not 5 and 0 in every repeat")
    expect(all(given_up(x["consumer"]["witness_revoked"]["leave"]) == 10 for x in reps(c, "C0")), "G5", "C0 leave given up is not 10 in every repeat")
    expect(all(c.stop[(p, n)]["node"].startswith("aks-workload-") for p in CONFIGS for n in REPEATS), "G5", "a member did not run on the workload pool")
    expect(all(x["consumer"]["shutdown_margin"]["shutdown_outcome"] == "ok" for x in every), "G5", "a shutdown outcome is not ok")


def check_pinned(c):
    got = recompute(c)
    for k, v in PINNED.items():
        expect(got[k] == v, "G4", f"{k} is {got[k]!r}, the control session's reading is {v!r}")
    return got


# ----------------------------------------------------------------------------------------------
# Rendering


def micro(value):
    return format((decimal.Decimal(value) / decimal.Decimal(1000000)).quantize(decimal.Decimal("0.001"), rounding=decimal.ROUND_HALF_EVEN), "f")


def milli(value):
    return format((decimal.Decimal(value) / decimal.Decimal(1000)).quantize(decimal.Decimal("1"), rounding=decimal.ROUND_HALF_EVEN), "f")


def table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    for r in rows:
        lines.append("| " + " | ".join(str(cell) for cell in r) + " |")
    return "\n".join(lines)


def col(c, p, fn):
    return [fn(x["consumer"]) for x in reps(c, p)]


def span(values, fmt=str):
    lo, hi = fmt(min(values)), fmt(max(values))
    return lo if lo == hi else f"{lo} to {hi}"


def offset_s(later, earlier):
    """Seconds between two ISO timestamps with fractional seconds, as a string with 3 decimals."""
    import datetime

    def parse(s):
        s = s.replace("Z", "+00:00")
        head, _, rest = s.partition(".")
        frac, plus, tz = rest.partition("+")
        return datetime.datetime.fromisoformat(f"{head}.{frac[:6]}+{tz}" if frac else s)
    delta = parse(later) - parse(earlier)
    return format(decimal.Decimal(delta.days * 86400 * 1000000 + delta.seconds * 1000000 + delta.microseconds) / decimal.Decimal(1000000), ".3f")


README_ROW = ("| C07 | Partition assignment strategy | The member that stayed held 16 partitions at the start of every repeat. When a second member joined, it gave up all 16 under "
              "`range,roundrobin` and 5 under `cooperative-sticky`; when the first member left, it gave up {c0l} under `range,roundrobin` and none under "
              "`cooperative-sticky`. Its longest pause around the leave was {c1gl} ms under `cooperative-sticky` and {c0gl} ms under `range,roundrobin`; around the join "
              "it was {c1gj} ms and {c0gj} ms, so the join pause is inconclusive. Five repeats each; the overlap of two Jobs stands in for the broker-side half of "
              "a rolling update only, and no Microsoft source read states which strategies Event Hubs supports. Synthetic workload. | confirmed | "
              "[Report](results/C07/2026-12-09.md) |")


def render_row(c):
    return README_ROW.format(
        c0l=span([row(x)[2] for x in reps(c, "C0")], str).replace(" to ", " to "),
        c0gl=span(col(c, "C0", lambda k: k["witness_gap"]["leave_microseconds"]), milli),
        c1gl=span(col(c, "C1", lambda k: k["witness_gap"]["leave_microseconds"]), milli),
        c0gj=span(col(c, "C0", lambda k: k["witness_gap"]["join_microseconds"]), milli),
        c1gj=span(col(c, "C1", lambda k: k["witness_gap"]["join_microseconds"]), milli))


def repeat_rows(c, p):
    rows = []
    for x in reps(c, p):
        k = x["consumer"]
        wr = k["witness_revoked"]
        rows.append([x["repeat"], x["status"], k["witness_held_at_start"], given_up(wr["join"]), given_up(wr["leave"]),
                     f"{wr['join']['revoked_rows']}/{wr['leave']['revoked_rows']}", milli(k["witness_gap"]["join_microseconds"]),
                     milli(k["witness_gap"]["leave_microseconds"]), micro(k["reassignment"]["microseconds"]),
                     str(k["overlap_assigned_before_stop"]).lower(), k["counts"]["processed_again"], k["counts"]["committed_never_processed"]])
    return table(["Repeat", "Status", "Held at start", "Given up at join", "Given up at leave", "Revoked rows join/leave", "Gap at join (ms)",
                  "Gap at leave (ms)", "Reassignment (s)", "Overlap assigned before stop", "Processed again", "Committed, never processed"], rows)


def event_rows(c):
    rows = []
    for p in CONFIGS:
        for x in reps(c, p):
            e = x["consumer"]["partition_events"]
            m = x["consumer"]["shutdown_margin"]
            f = lambda d: f"{d['assigned']}/{d['revoked']}/{d['lost']}"
            ce = x["consumer"]["consumer_errors"]
            rows.append([p, x["repeat"], f(e["subject"]), f(e["successor"]), f(e["witness"]), ce["subject"] + ce["successor"] + ce["witness"],
                         micro(m["receipt_microseconds"]), micro(m["process_end_microseconds"]), x["consumer"]["subject_commit_entries_after_stop"]])
    return table(["Configuration", "Repeat", "First instance assigned/revoked/lost", "Second instance assigned/revoked/lost", "Witness assigned/revoked/lost",
                  "Consumer errors (all members)", "Receipt margin (s)", "Process end margin (s)", "First instance commit entries after stop"], rows)


def timing_rows(c):
    rows = []
    for p in CONFIGS:
        for n in REPEATS:
            ov, st = c.overlap[(p, n)], c.stop[(p, n)]
            rows.append([p, n, offset_s(ov["scheduled_at"], ov["start_line_returned_at"]), offset_s(ov["apply_started_at"], ov["start_line_returned_at"]),
                         offset_s(st["issued_at"], st["start_line_returned_at"]), offset_s(st["terminated_received_at"], st["start_line_returned_at"]),
                         st["terminated"]["exit_code"], st["node"]])
    return table(["Configuration", "Repeat", "Overlap scheduled after start line (s)", "Overlap apply after start line (s)", "Pod delete issued after start line (s)",
                  "First pod terminated after start line (s)", "First pod exit code", "Node of all three members"], rows)


def producer_rows(c):
    rows = []
    for p in CONFIGS:
        for x in reps(c, p):
            n, b = x["counts"], x["broker_count"]
            rows.append([p, x["repeat"], n["ok"], n["loss"], n["phantom"], n["reported_failure"], n["duplicate"], n["reorder"], b["maximum"], b["first_post_drain"]])
    return table(["Configuration", "Repeat", "ok", "loss", "phantom", "reported_failure", "duplicate", "reorder", "Broker connections (maximum)",
                  "Broker connections (first after drain)"], rows)


def render_md(c, got):
    a = c.expected_yaml["assessment_rules"]
    g = lambda p, key: col(c, p, lambda k: k["witness_gap"][key])
    gl0, gl1, gj0, gj1 = g("C0", "leave_microseconds"), g("C1", "leave_microseconds"), g("C0", "join_microseconds"), g("C1", "join_microseconds")
    c0_leave = [row(x)[2] for x in reps(c, "C0")]
    reorder = [(p, x["repeat"], x["counts"]["reorder"]) for p in CONFIGS for x in reps(c, p) if x["counts"]["reorder"]]
    reorder_text = ", ".join(f"{p} repeat {n} ({k})" for p, n, k in reorder) if reorder else "none"
    versions = c.cand["C0"]["versions"]
    re0, re1 = col(c, "C0", lambda k: k["reassignment"]["microseconds"]), col(c, "C1", lambda k: k["reassignment"]["microseconds"])
    o = []
    o.append(f"# C07: when a second member joined and then the first left, the member that stayed gave up all 16 of its partitions and then {span(c0_leave)} under `range,roundrobin`, and 5 and then none under `cooperative-sticky`, and paused {span(gl1, milli)} ms around the leave against {span(gl0, milli)} ms")
    o.append("")
    o.append(f"In run {RUN_ID_NUM} on Event Hubs Premium, a witness consumer that held 16 partitions at the start gave up all 16 when a second member joined and {span(c0_leave)} when the first member left under `range,roundrobin` (C0), and gave up 5 and then none under `cooperative-sticky` (C1), in all five repeats of each. Its longest pause in processing around the leave was {span(gl1, milli)} ms under C1 and {span(gl0, milli)} ms under C0, with every C1 value below every C0 value, so the proposed verdict is `confirmed`; the pause around the join was not shorter in every C1 repeat, so that hypothesis is inconclusive and stands on its own line. The workload is synthetic, with a burst of 30 messages per second for 240 s, and the overlap of two Jobs stands in for only the broker-side half of a rolling update surge.")
    o.append("")
    o.append("Proposed verdict: `confirmed`.")
    o.append("")
    o.append("## In plain words")
    o.append("")
    o.append("**What was tested.** A consumer group has a witness and a subject. The subject runs as a first instance. Sixty seconds after the start line, the workflow starts a second instance of the subject as a new Job, so the group has three members. A hundred and twenty seconds later, 180 seconds after the start line, the workflow deletes the first instance's pod, and that instance leaves the group with `Close`. The question is what the witness, the member that stays throughout, loses at each step. \"Given up\" is the number of partitions in the witness's revoked and lost rows in a window. \"Gap\" is the longest time in a window in which the witness had no message in processing. In C0 every member runs `range,roundrobin`, the librdkafka default, an eager strategy; in C1 every member runs `cooperative-sticky`.")
    o.append("")
    o.append(f"**What was measured.** With `range,roundrobin` the witness gave up 16 of its 16 partitions at the join in every repeat, and {span(c0_leave)} at the leave. With `cooperative-sticky` it gave up 5 at the join and 0 at the leave in every repeat. The witness's longest gap was {span(gl0, milli)} ms at the leave and {span(gj0, milli)} ms at the join under C0, and {span(gl1, milli)} ms at the leave and {span(gj1, milli)} ms at the join under C1. The takeover (reassignment), from the first instance's `stop_observed` row to the earliest assignment at which the witness and the second instance together held every partition the first had held, took {span(re0, micro)} s in C0 and {span(re1, micro)} s in C1. No member recorded a consumer error, and in every repeat each of 7200 messages was processed once, none again and none marked done without being processed.")
    o.append("")
    o.append(f"**What the verdict means and does not mean.** In this setup, `cooperative-sticky` kept every partition the witness held when a member left and took back only some at a join, and the witness paused for less time around the leave. That the witness paused for less time around the join is not shown: the largest C1 join gap ({milli(max(gj1))} ms) is not below the smallest C0 join gap ({milli(min(gj0))} ms), though the C1 median ({milli(median5(gj1))} ms) is below the C0 median ({milli(median5(gj0))} ms), so it is not contradicted. Five repeats per configuration are a small sample, and each gap is one measurement of the longest pause in a window, not a distribution. Only a leave with `Close` was tested. The overlap of two Jobs stands in for the broker-side half of a rolling update surge (K-22), a new member joining before the old one leaves. That Jobs look to the broker like a Deployment's surge is inference, and the Deployment controller's behaviour is not tested (ADR-022 Amendment 2). Migration of a running group from an eager to a cooperative strategy (K-26) and Confluent.Kafka handler limits under cooperative rebalancing (K-27) are not tested (docs/blueprint.md section 12, C07 note). No Microsoft source read states which assignment strategies Event Hubs supports.")
    o.append("")
    o.append("## What was tested")
    o.append("")
    o.append("Stop point and overlap (from the expected outcome):")
    o.append("")
    o.append("> " + " ".join(a["stop_point"].split()))
    o.append("")
    o.append("Window policy (from the expected outcome):")
    o.append("")
    o.append("> " + " ".join(a["window_policy"].split()))
    o.append("")
    o.append("The workload is synthetic: one stage of 30 offered messages per second for 240 s, 7200 messages per repeat, with a 100 ms processing delay (`scenarios/profiles/c07-consumer.yaml`). The join falls 60 s after the start line and the leave 180 s after it, both inside the load. Each repeat is a new consumer group; the witness, the first instance and the second instance ran on the same `workload` node in every repeat (table below). The consumer window is 900 s (`scenarios/C07/scenario.yaml`).")
    o.append("")
    o.append("The join window runs from the second instance's registration to the first instance's `stop_observed` row; the leave window runs from that row to the takeover, the earliest time at which the witness and the second instance together hold every partition the first instance held at that row. For `witness_gap` only, the leave window instead ends at the start of the witness's first message after the takeover (`expected.yaml` `assessment_rules.evidence`). The verifier's consumer block uses the key `successor` for the second instance.")
    o.append("")
    o.append("## What Microsoft, librdkafka and Confluent.Kafka say")
    o.append("")
    o.append("- Microsoft: a search of Microsoft Learn on 2026-12-09 for Event Hubs Kafka support of `partition.assignment.strategy` and `cooperative-sticky` returned no page that names which assignment strategies Event Hubs supports. That is the limit of one query, not a proof that no Microsoft source says so, and an absence is not a statement of support or of non-support.")
    o.append("- librdkafka v2.16.0 [`CONFIGURATION.md`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md) line 130: `partition.assignment.strategy` default `range,roundrobin`; \"Cooperative and non-cooperative (eager)strategies must not be mixed\"; available strategies range, roundrobin, cooperative-sticky.")
    o.append("- Confluent.Kafka v2.16.0 [`ConsumerBuilder.cs`](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/ConsumerBuilder.cs) lines 445 to 466 and 494 to 512: under eager rebalancing the partitions passed to the assigned handler are the entire set to consume from, and under cooperative rebalancing they are an incremental assignment, in addition to those already being consumed from.")
    o.append("- Not re-read for this report: librdkafka `src/rdkafka_cgrp.c` and Confluent.Kafka `Consumer.cs`, which `expected.yaml` lists as sources. No claim below depends on them.")
    o.append("")
    o.append("## Results by repeat")
    o.append("")
    o.append("**C0, `range,roundrobin`**")
    o.append("")
    o.append(repeat_rows(c, "C0"))
    o.append("")
    o.append("**C1, `cooperative-sticky`**")
    o.append("")
    o.append(repeat_rows(c, "C1"))
    o.append("")
    o.append("\"Given up\" is `witness_revoked.<window>.revoked_partitions` plus `lost_partitions` of the verifier's consumer block; `lost_partitions` is 0 in all 20 windows. Gaps are `witness_gap` microseconds rounded to a millisecond. Reassignment is `reassignment.microseconds` (plan c07-run 3D.3 defines it as the time from the first instance's stop row to that earliest assignment), rounded to a millisecond and shown in seconds. All values come from the verifier result of each repeat.")
    o.append("")
    o.append("## Hypotheses")
    o.append("")
    o.append(f"- H3, with `range,roundrobin` the witness gives up every partition it holds at the join and gives up some at the leave: {got['H3']}. Join given up equals held at start (16) in all 5 repeats, and leave given up is {span(c0_leave)}, at least 1, in all 5.")
    o.append(f"- H1, with `cooperative-sticky` the witness keeps every partition at the leave: {got['H1']}. Leave given up is 0 in all 5 repeats.")
    o.append(f"- H2, with `cooperative-sticky` the witness gives up some, not all, at the join: {got['H2']}. Join given up is 5, between 1 and 15, in all 5 repeats.")
    o.append(f"- H4, the leave pause is shorter with `cooperative-sticky`: {got['H4']}. The largest C1 leave gap, {milli(max(gl1))} ms, is below the smallest C0 leave gap, {milli(min(gl0))} ms.")
    o.append(f"- Verdict rule: H1, H2, H3 and H4 hold, so the verdict is `{got['verdict']}` (`scenarios/C07/expected.yaml` `verdict.confirmed_when`).")
    o.append(f"- H5, the join pause is shorter with `cooperative-sticky`, on its own line and not part of the verdict: {got['H5']}. The largest C1 join gap, {milli(max(gj1))} ms, is not below the smallest C0 join gap, {milli(min(gj0))} ms, so it does not hold. The C1 median, {milli(median5(gj1))} ms, is below the C0 median, {milli(median5(gj0))} ms, so it is not contradicted.")
    o.append("- Not counted, a finding on its own line: none. All 10 repeats have `overlap_assigned_before_stop` true and a non-null `reassignment.microseconds`.")
    o.append("- Consumer errors, a finding on its own line: none. `consumer_errors` is 0 for the subject, the second instance and the witness in all 10 repeats.")
    o.append("- Committed, never processed, a finding on its own line: none. The count is 0 in all 10 repeats.")
    o.append("- Reassignment, revoked and gap values are recorded only and are in the table above.")
    o.append("")
    o.append("## Partition events and shutdown")
    o.append("")
    o.append(event_rows(c))
    o.append("")
    o.append("Partition events are the verifier's counts after each member's first `assigned` row (`docs/operations/verifier-contract.md`); which event belongs to which window is in the revoked columns of the table above, not here. The process end margin may be negative because the pod's end has one-second precision (`docs/operations/verifier-contract.md`).")
    o.append("")
    o.append("## Overlap and stop timing")
    o.append("")
    o.append(timing_rows(c))
    o.append("")
    o.append("Times are from `overlap-start.json` and `pod-stop.json` of the first instance's pod folder, measured from `start_line_returned_at`. The workflow's overlap and stop schedule is set from the start line; the join window itself starts at the second instance's registration, which the verifier records and this table does not show. All three members of each repeat ran on the node in the last column, and every container, including the deleted first pod, ended with exit code 0.")
    o.append("")
    o.append("## Producer side and broker connections")
    o.append("")
    o.append(producer_rows(c))
    o.append("")
    o.append("Broker connection counts are the load generator producer's only, and are lower bounds, as each repeat's `broker_count.lower_bound` records.")
    o.append("")
    o.append(f"Reorder: {reorder_text}. Reorder counts a key's sequence numbers that appear below an earlier maximum when the records of a partition are read in offset order (`docs/operations/verifier-contract.md`, line 432). It is not part of any C07 rule. The run does not attribute it, and it was not investigated.")
    o.append("")
    o.append("## Run validity and evidence")
    o.append("")
    o.append(f"- Run [{RUN_ID_NUM}]({RUN_URL}), attempt 1, event `workflow_dispatch`, ref `main`, head `{HEAD}`, created {RUN_CREATED}, conclusion `success`. The `probe` job ran C0 and `full-C3` ran C1; `batch`, `batch-stop` and `full-C0` were skipped. Dispatched once, with Hari's thumbs-up on [request 7545721039]({DISPATCH_REQUEST_URL}), recorded in [control action 7547772742]({DISPATCH_URL}).")
    o.append("- Both candidates are `complete_valid` with no reasons and `gate` null, and all 10 repeats are counted.")
    for p in CONFIGS:
        o.append(f"- {p} archive receipt: `archive_complete` true, no gaps, {c.manifest[p]['totals']['verified_objects']} of {c.manifest[p]['totals']['expected_objects']} objects verified, manifest SHA-256 `{c.receipt[p]['manifest']['sha256']}`.")
    o.append("")
    o.append("Artifacts of the run (each ZIP's SHA-256 is in the JSON `inputs` list):")
    o.append("")
    for p in CONFIGS:
        for kind, aid, name, _ in ARTIFACTS[p]:
            o.append(f"- {p} {kind}: [{aid}]({RUN_URL}/artifacts/{aid}), `{name}`.")
    o.append("")
    o.append(f"Per-repeat evidence: each pods artifact holds, under `{RUN_ID}-<c0|c1>-r<N>-consumer-subject/`, `-consumer-overlap/` and `-consumer-witness/` for N from 1 to 5, the pod JSON and the container log of each member; the subject folder also holds `pod-stop.json`, `pods.stop.json` and `overlap-start.json`.")
    o.append("")
    o.append("The end-of-run pod collection of the first instance reports the gap `no_pods` in each of the 10 repeats, because the workflow deleted that pod; its log, `pod-stop.json` and `pods.stop.json` were captured at the stop. The second instance and the witness report no gap. The archive receipts report no gap.")
    o.append("")
    o.append(f"Artifacts of the run expire {ARTIFACT_EXPIRY}; the mutation summary artifact expires {MUTATION_EXPIRY}.")
    o.append("")
    o.append("## Environment and versions")
    o.append("")
    cap0, loc0, sku0 = LOG_LINES["C0"]
    cap1, loc1, sku1 = LOG_LINES["C1"]
    o.append(f"- Event Hubs namespace SKU Premium, 1 processing unit and region uksouth, from the Terraform plan lines of the job logs: `probe` log (C0) lines {cap0}, {loc0} and {sku0}; `full-C3` log (C1) lines {cap1}, {loc1} and {sku1} (`capacity`, `location`, `sku`; the lines carry colour escapes and are cited by number, not quoted).")
    o.append("- AKS node size Standard_D4ds_v5 is inferred from `infra/cluster/aks.tf` lines 35, 44 and 51 at the run head, not captured from the run.")
    o.append(f"- Versions: Confluent.Kafka `{versions['confluent_kafka']}`, librdkafka `{versions['librdkafka']}`, .NET `{versions['dotnet']}`, verifier `{versions['verifier']}`, workload generator `{versions['workload_generator']}`.")
    o.append(f"- Source commit: `{HEAD}`.")
    for p in CONFIGS:
        t = c.cand[p]["timings"]
        o.append(f"- {p}: worker started {t['worker_started_utc']}, judge completed {t['judge_completed_utc']}.")
    o.append("")
    o.append("## Mutation acceptance")
    o.append("")
    s = c.summary
    o.append(f"C5 mutation run [{MUTATION_RUN}]({REPO}/actions/runs/{MUTATION_RUN}) on `{MUTATION_COMMIT}`, the merge commit that includes the verifier pull request of this item, reports `measurement_complete` true and `break_passed` true (summary SHA-256 `{MEMBER_PINS[('c5', 'summary.json')]}`, artifact [{MUTATION_ARTIFACT}]({REPO}/actions/runs/{MUTATION_RUN}/artifacts/{MUTATION_ARTIFACT}), raw score {s['numerator']}/{s['denominator']}). The mutation relevance check from that commit to the run head `{HEAD}` and to `main` at the time of this report reports `not_applicable`, so no mutation input changed in between (docs/agents/factory-scenarios.md \"Evidence pack\").")
    o.append("")
    o.append("## Not tested")
    o.append("")
    o.append("- The Deployment controller half of rolling update surge (K-22); the two Jobs show the broker a join before a leave, and that a Deployment's surge looks the same is inference.")
    o.append("- Eager to cooperative migration of a running group (K-26), and Confluent.Kafka handler limits under cooperative rebalancing (K-27).")
    o.append("- Any leave without `Close`, a longer or shorter interval between join and leave than 120 s, other burst rates, and any strategy but `range,roundrobin` and `cooperative-sticky`.")
    o.append("- Mixed groups, where members run different strategies; librdkafka says they must not be mixed.")
    o.append("")
    o.append("## Sources")
    o.append("")
    o.append(f"- Run [{RUN_ID_NUM}]({RUN_URL}), its artifacts and job logs, as listed above and in the JSON `inputs`.")
    o.append(f"- Control session reading of the run: [control action 7560436732]({CONTROL_ACTION_URL}). It is preliminary; this report recomputes every value from the pinned inputs.")
    o.append(f"- Scenario definition and expected outcome at the run head: [scenarios/C07/scenario.yaml]({REPO}/blob/{HEAD}/scenarios/C07/scenario.yaml) (SHA-256 `{SCENARIO_SHA}`) and [scenarios/C07/expected.yaml]({REPO}/blob/{HEAD}/scenarios/C07/expected.yaml) (SHA-256 `{EXPECTED_SHA}`).")
    o.append("- The sources listed in `expected.yaml`, of which this report read librdkafka v2.16.0 `CONFIGURATION.md` and Confluent.Kafka v2.16.0 `ConsumerBuilder.cs`, as cited above.")
    o.append("")
    return "\n".join(o)


def build_publication(c, got):
    inputs = []
    for p in CONFIGS:
        for kind, aid, name, key in ARTIFACTS[p]:
            inputs.append({"name": f"{p} {kind} artifact ZIP", "source": f"artifact {aid}, {name}", "sha256": INPUT_FILES[key][1]})
            for (mk, member), pin in MEMBER_PINS.items():
                if mk == key:
                    inputs.append({"name": f"{p} {kind} member {member}", "source": f"member {member} of artifact {aid}", "sha256": pin})
        job_id, job_key, key = LOGS[p]
        inputs.append({"name": f"{p} job log", "source": f"job {job_id} ({job_key})", "sha256": INPUT_FILES[key][1]})
    inputs.append({"name": "mutation summary artifact ZIP", "source": f"artifact {MUTATION_ARTIFACT}, c5-summary-{MUTATION_RUN}-1", "sha256": INPUT_FILES["c5"][1]})
    inputs.append({"name": "mutation summary.json", "source": f"member summary.json of artifact {MUTATION_ARTIFACT}", "sha256": MEMBER_PINS[("c5", "summary.json")]})
    inputs.append({"name": EXPECTED_PATH, "source": "working tree, equal to the run head; the expected outcome the run was judged against", "sha256": EXPECTED_SHA})
    inputs.append({"name": SCENARIO_PATH, "source": "working tree, equal to the run head", "sha256": SCENARIO_SHA})
    per = lambda fn: {p: [fn(x) for x in reps(c, p)] for p in CONFIGS}
    pub = {
        "item": "C07",
        "workload": "synthetic",
        "run": {"workflow_run_id": RUN_ID_NUM, "attempt": 1, "event": "workflow_dispatch", "ref": "main", "head_sha": HEAD,
                "created_at": RUN_CREATED, "conclusion": "success", "run_id": RUN_ID},
        "expected_outcome": {"path": EXPECTED_PATH, "sha256": EXPECTED_SHA},
        "scenario_definition": {"path": SCENARIO_PATH, "sha256": SCENARIO_SHA},
        "proposed_verdict": got["verdict"],
        "rule": "scenarios/C07/expected.yaml verdict.confirmed_when: H1, H2, H3 and H4 hold.",
        "stop_point": c.expected_yaml["assessment_rules"]["stop_point"],
        "window_policy": c.expected_yaml["assessment_rules"]["window_policy"],
        "hypotheses": {"H3_C0_eager_gives_up_all": got["H3"], "H1_C1_leave_keeps_partitions": got["H1"], "H2_C1_join_gives_up_some": got["H2"],
                       "H4_leave_pause_shorter": got["H4"], "H5_join_pause_shorter": {"result": got["H5"], "separate_line": True}},
        "witness": per(lambda x: {"repeat": x["repeat"], "held_at_start": x["consumer"]["witness_held_at_start"],
                                  "revoked": x["consumer"]["witness_revoked"], "gap": x["consumer"]["witness_gap"],
                                  "overlap_assigned_before_stop": x["consumer"]["overlap_assigned_before_stop"]}),
        "reassignment_microseconds": per(lambda x: {"repeat": x["repeat"], "microseconds": x["consumer"]["reassignment"]["microseconds"]}),
        "not_counted": {"mode": "finding", "separate_line": True, "repeats": got["not_counted"]},
        "consumer_errors": {"mode": "finding", "separate_line": True, "present": bool(got["consumer_errors"]), "entries": got["consumer_errors"]},
        "committed_never_processed": {"mode": "finding", "separate_line": True, "present": got["finding_committed_never_processed"],
                                      **got["committed_never_processed"]},
        "overlap_and_stop": {p: [{"repeat": n, "start_line_returned_at": c.overlap[(p, n)]["start_line_returned_at"], "overlap_scheduled_at": c.overlap[(p, n)]["scheduled_at"],
                                  "overlap_apply_started_at": c.overlap[(p, n)]["apply_started_at"], "stop_issued_at": c.stop[(p, n)]["issued_at"],
                                  "grace_seconds": c.stop[(p, n)]["deletion_grace_period_seconds"], "exit_code": c.stop[(p, n)]["terminated"]["exit_code"],
                                  "node": c.stop[(p, n)]["node"]} for n in REPEATS] for p in CONFIGS},
        "archives": {p: {"archive_complete": c.receipt[p]["archive_complete"], "gaps": c.receipt[p]["gaps"],
                         "expected_objects": c.manifest[p]["totals"]["expected_objects"], "verified_objects": c.manifest[p]["totals"]["verified_objects"],
                         "manifest_sha256": c.receipt[p]["manifest"]["sha256"]} for p in CONFIGS},
        "producer_counts": per(lambda x: {"repeat": x["repeat"], **{k: x["counts"][k] for k in ("ok", "loss", "phantom", "reported_failure", "duplicate", "reorder")}}),
        "broker_connection_counts": per(lambda x: {"repeat": x["repeat"], **{k: x["broker_count"][k] for k in ("role", "maximum", "first_post_drain", "lower_bound")}}),
        "environment": {"namespace_sku": "Premium", "processing_units": 1, "region": "uksouth", "node_size": "Standard_D4ds_v5",
                        "node_size_source": "inferred from infra/cluster/aks.tf lines 35, 44 and 51 at the run head; not captured by the run"},
        "versions": c.cand["C0"]["versions"],
        "mutation_acceptance": {"workflow_run_id": MUTATION_RUN, "commit": c.summary["commit"], "measurement_complete": c.summary["measurement_complete"],
                                "break_passed": c.summary["break_passed"], "summary_sha256": MEMBER_PINS[("c5", "summary.json")],
                                "relevance_check": {"base": MUTATION_COMMIT, "head": HEAD, "status": "not_applicable"}},
        "inputs": inputs,
    }
    return {"publication": pub, "candidates": {"C0": c.cand["C0"], "C1": c.cand["C1"]}}


# ----------------------------------------------------------------------------------------------
# Pipeline


def pipeline(raw, expected_text, scenario_text):
    c = new_context(raw, expected_text, scenario_text)
    check_expected_text(c)
    check_candidates(c)
    got = check_pinned(c)
    check_fixed_claims(c, got)
    md = render_md(c, got)
    doc = json.dumps(build_publication(c, got), indent=1, ensure_ascii=True) + "\n"
    expect(all(ord(ch) < 128 for ch in md + doc), "G8", "non-ASCII character in an output")
    return {"md": md, "json": doc, "row": render_row(c)}


def read_scenario_files():
    return ((ROOT / EXPECTED_PATH).read_text(encoding="utf-8"), (ROOT / SCENARIO_PATH).read_text(encoding="utf-8"))


def write_outputs(result):
    readme = ROOT / "README.md"
    lines = readme.read_text(encoding="utf-8").split("\n")
    expect(lines[README_LINE - 1].startswith("| C07 |"), "G1", f"README.md line {README_LINE} is not the C07 row")
    (ROOT / "results" / "C07").mkdir(parents=True, exist_ok=True)
    (ROOT / MD_PATH).write_text(result["md"], encoding="utf-8", newline="\n")
    (ROOT / JSON_PATH).write_text(result["json"], encoding="utf-8", newline="\n")
    lines[README_LINE - 1] = result["row"]
    readme.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def check_outputs(result):
    expect((ROOT / MD_PATH).read_text(encoding="utf-8") == result["md"], "G7", f"{MD_PATH} differs from the rendered report")
    expect((ROOT / JSON_PATH).read_text(encoding="utf-8") == result["json"], "G7", f"{JSON_PATH} differs from the rendered JSON")
    lines = (ROOT / "README.md").read_text(encoding="utf-8").split("\n")
    expect(lines[README_LINE - 1] == result["row"], "G7", f"README.md line {README_LINE} differs from the rendered row")


# ----------------------------------------------------------------------------------------------
# Self-test: the predicates at, below and above each boundary, with empty input, four repeats and a not-counted repeat.


def self_test(raw, expected_text, scenario_text):
    cases = []

    def case(name, got, want):
        cases.append((name, got == want, got, want))

    ok = (16, 16, 10)
    case("h3_holds", h3([ok] * 5), "holds")
    case("h3_join_below_held", h3([ok] * 4 + [(16, 15, 10)]), "contradicted")
    case("h3_join_above_held", h3([ok] * 4 + [(16, 17, 10)]), "inconclusive")
    case("h3_join_above_held_and_leave_zero", h3([(16, 17, 10), (16, 16, 0)] + [ok] * 3), "contradicted")
    case("h3_leave_zero", h3([ok] * 4 + [(16, 16, 0)]), "contradicted")
    case("h3_leave_one", h3([(16, 16, 1)] * 5), "holds")
    case("h3_not_counted", h3([ok] * 4 + [None]), "inconclusive")
    case("h3_four_repeats", h3([ok] * 4), "inconclusive")
    case("h3_empty", h3([]), "inconclusive")
    co = (16, 5, 0)
    case("h1_holds", h1([co] * 5), "holds")
    case("h1_leave_one", h1([co] * 4 + [(16, 5, 1)]), "contradicted")
    case("h1_not_counted", h1([co] * 4 + [None]), "inconclusive")
    case("h1_empty", h1([]), "inconclusive")
    case("h2_holds", h2([co] * 5), "holds")
    case("h2_join_one", h2([(16, 1, 0)] * 5), "holds")
    case("h2_join_fifteen", h2([(16, 15, 0)] * 5), "holds")
    case("h2_join_all", h2([co] * 4 + [(16, 16, 0)]), "contradicted")
    case("h2_join_above_held", h2([co] * 4 + [(16, 17, 0)]), "inconclusive")
    case("h2_join_zero", h2([co] * 4 + [(16, 0, 0)]), "inconclusive")
    case("h2_join_zero_and_all", h2([(16, 0, 0), (16, 16, 0)] + [co] * 3), "contradicted")
    case("h2_not_counted", h2([co] * 4 + [None]), "inconclusive")
    case("h2_four_repeats", h2([co] * 4), "inconclusive")
    big, small = [100, 200, 300, 400, 500], [10, 20, 30, 40, 99]
    case("gap_holds_below_min", gap_rule(big, small), "holds")
    case("gap_max_equals_min", gap_rule(big, [10, 20, 30, 40, 100]), "inconclusive")
    case("gap_max_above_min_median_below", gap_rule(big, [10, 20, 30, 40, 101]), "inconclusive")
    case("gap_median_equal", gap_rule(big, [10, 20, 300, 400, 500]), "contradicted")
    case("gap_median_above", gap_rule(big, [10, 20, 301, 400, 500]), "contradicted")
    case("gap_median_just_below", gap_rule(big, [10, 20, 299, 400, 500]), "inconclusive")
    case("gap_not_counted", gap_rule(big, small[:4] + [None]), "inconclusive")
    case("gap_four_repeats", gap_rule(big[:4], small), "inconclusive")
    case("gap_empty", gap_rule([], []), "inconclusive")
    case("verdict_confirmed", verdict("holds", "holds", "holds", "holds"), "confirmed")
    case("verdict_h5_does_not_matter", verdict("holds", "holds", "holds", "holds"), "confirmed")
    case("verdict_h1_contradicted", verdict("contradicted", "holds", "holds", "holds"), "contradicted")
    case("verdict_h2_contradicted", verdict("holds", "contradicted", "holds", "holds"), "contradicted")
    case("verdict_h4_contradicted", verdict("holds", "holds", "holds", "contradicted"), "contradicted")
    case("verdict_h3_contradicted_alone", verdict("holds", "holds", "contradicted", "holds"), "no_verdict")
    case("verdict_h4_inconclusive", verdict("holds", "holds", "holds", "inconclusive"), "no_verdict")
    case("verdict_h1_inconclusive", verdict("inconclusive", "holds", "holds", "holds"), "no_verdict")
    case("verdict_h3_contradicted_h1_contradicted", verdict("contradicted", "holds", "contradicted", "holds"), "contradicted")
    failed = [x for x in cases if not x[1]]
    for name, passed, got, want in cases:
        print(f"{'PASS' if passed else 'FAIL'} {name}" + ("" if passed else f": got {got!r}, want {want!r}"))
    if failed:
        return 1
    result = pipeline(raw, expected_text, scenario_text)
    print("PASS real_inputs", result["row"][:40])
    # A changed input must fail its check: flip one byte of a pinned input in memory.
    bad = dict(raw)
    bad["c5"] = raw["c5"][:-1] + bytes([raw["c5"][-1] ^ 1])
    try:
        pipeline(bad, expected_text, scenario_text)
    except Fail as error:
        print("PASS pin_change", str(error)[:40])
        return 0
    print("FAIL pin_change: a changed input did not fail")
    return 1


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--inputs", required=True, help="directory holding the downloaded artifacts and job logs")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true")
    group.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    try:
        raw = read_inputs(args.inputs)
        expected_text, scenario_text = read_scenario_files()
        if args.self_test:
            return self_test(raw, expected_text, scenario_text)
        result = pipeline(raw, expected_text, scenario_text)
        if args.check:
            check_outputs(result)
            print("PASS check")
            return 0
        write_outputs(result)
        print(result["row"])
        return 0
    except Fail as error:
        print(f"FAIL {error}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
