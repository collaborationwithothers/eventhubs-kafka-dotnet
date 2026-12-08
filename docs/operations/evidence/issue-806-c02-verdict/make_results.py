#!/usr/bin/env python3
"""Writes the C02 evidence pack and proposed verdict for scenario.yml run 48003688179.

Run it with `python3 -I`. The inputs are the six artifact ZIPs and two job logs of the run and the mutation
summary ZIP of the accepted C5 mutation run 47940464826, all downloaded to one directory outside the
repository (INPUT_FILES names the files).

  make_results.py --inputs DIR               check everything, write results/C02/2026-12-08.json and .md and
                                             README.md line 31, and print the README row
  make_results.py --inputs DIR --check       re-render and require byte equality with the committed files
  make_results.py --inputs DIR --self-test   check the rule predicates at, below and above each boundary

Every number in the files is computed here from the pinned inputs and the rules of scenarios/C02/expected.yaml, or typed text whose
fact check_fixed_claims confirms.
A failure prints `FAIL <check>: <reason>` and exits 1. The generator reads no network and holds no secret.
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
RUN_ID_NUM = 48003688179
RUN_URL = f"{REPO}/actions/runs/{RUN_ID_NUM}"
RUN_ID = "c02-48003688179-1"
HEAD = "ecf3a1bbbc94548f2064e9bf09e6c87dc330e76b"
RUN_CREATED = "2026-12-08T06:36:59Z"
ARTIFACT_EXPIRY = "2027-03-08T06:37:00Z"  # expires_at of all six artifacts, from the artifacts API
MUTATION_EXPIRY = "2027-03-07T23:03:17Z"
MUTATION_RUN = 47940464826
MUTATION_ARTIFACT = 16117537656
MUTATION_COMMIT = "428f9023b6cd9ef2b82a9de39e174cf04f2c24f8"
JSON_PATH = "results/C02/2026-12-08.json"
MD_PATH = "results/C02/2026-12-08.md"
README_LINE = 31
CONTROL_ACTION_URL = f"{REPO}/issues/806#issuecomment-7512946943"
DISPATCH_URL = f"{REPO}/issues/806#issuecomment-7508432381"
DISPATCH_REQUEST_URL = f"{REPO}/issues/806#issuecomment-7507793793"

EXPECTED_PATH = "scenarios/C02/expected.yaml"
EXPECTED_SHA = "b852d482aeab1725fcb040bb79ba5be1f270c53fe952fe2a731c80f0419c1c0b"
SCENARIO_PATH = "scenarios/C02/scenario.yaml"
SCENARIO_SHA = "200a034af95d3b69f3289c79e6f77f7d582ef6b063308b43cac4c2628598ebe3"
CONFIGS = ("C0", "C1")
REPEATS = [1, 2, 3, 4, 5]

# Thresholds of scenarios/C02/expected.yaml, in microseconds. check_expected_text confirms each appears there.
H1_BOUND = {"C0": 8000000, "C1": 15000000}
H2_BOUND = 4000000

# key -> (file name in the inputs directory, SHA-256)
INPUT_FILES = {
    "c0cand": ("c02-C0-candidate.zip", "4691b8c4ad3727c8585ef88cfe591c8187dcfeced921ea95fddbe6d9294ebe4c"),
    "c1cand": ("c02-C1-candidate.zip", "008e94458ad27366eba9cc8877168ca3b2b3b787717d418dd3a3fc72f6aa237d"),
    "c0arch": ("c02-C0-archive.zip", "3c2ffb7e1c47dc6ad6a3d39bc8260ff8d6014c6eb70a07a170a2f3304357ef69"),
    "c1arch": ("c02-C1-archive.zip", "3f5ab752219bc36aae9dc2aa599c86e01eee1c3d87bc2c57ba50c4572177d612"),
    "c0pods": ("c02-C0-pods.zip", "4cac979d3b894f3afedafc73ebee28a64cc9880765fdae6d141446303300f18b"),
    "c1pods": ("c02-C1-pods.zip", "2b949b00162f9508a273e44505ad94d1125e1a010852ea80ee9bc7a6ec8401d1"),
    "c0log": ("probe.log", "ce71ca8bc216704473590b6cc37235c65d98913974ecc0d0da4e934b82c9ce53"),
    "c1log": ("full-C3.log", "06b32834da04d50f8316eae6a3d270ed1163137ffd723070f0fdc2558f39fdfb"),
    "c5": ("c5-summary.zip", "5074c078759de94c0cbece20b86a860a17687cc0d04ffb03a0a038e53d512917"),
}
MEMBER_PINS = {
    ("c0cand", "candidate.json"): "7a91ed1f1ed4ce23acb82180812089b9d4f16614dc838b15274ed3170dfb94af",
    ("c1cand", "candidate.json"): "e4efd98bf31026c915ad90d40c3793c203f7e93c67f391c8c37a81ae8bfcca9a",
    ("c0arch", "archive-receipt.json"): "e4a0f7d8b345660459637d3814dd285e698bfc8479daaf8cf6ffa6787abe1c17",
    ("c0arch", "archive-manifest.json"): "d3fb15973c0f42fe02a9433f6cd8c6717484a23fbaa6d41582ca3f11bb596461",
    ("c1arch", "archive-receipt.json"): "ac6b0065843b02c0935d8fb9d2e0009077105b3ea23080dcc53eccdcb64e6b73",
    ("c1arch", "archive-manifest.json"): "3302ac4bb400997b7e89fb4e2f8b4e024015a90e6e5626c438c341390e3ea93d",
    ("c5", "summary.json"): "b3c42d451d866e8559ddea5b7c30b3c5d8e3027d0ecc2eff2a4f4d1d47f368c3",
}
ARTIFACTS = {
    "C0": [("candidate", 16146254169, "c02-C0-candidate-48003688179-1", "c0cand"),
           ("archive", 16147737156, "c02-C0-archive-48003688179-1", "c0arch"),
           ("pods", 16146094618, "c02-C0-pods-48003688179-1", "c0pods")],
    "C1": [("candidate", 16150079784, "c02-C1-candidate-48003688179-1", "c1cand"),
           ("archive", 16152058222, "c02-C1-archive-48003688179-1", "c1arch"),
           ("pods", 16150633538, "c02-C1-pods-48003688179-1", "c1pods")],
}
LOGS = {"C0": (147264664425, "probe", "c0log"), "C1": (147305750467, "full-C3", "c1log")}
# Line numbers of the Terraform plan lines (capacity, location, sku) in each job log; cited by number, never quoted.
LOG_LINES = {"C0": (1619, 1628, 1634), "C1": (1398, 1407, 1413)}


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
    c.witness_pods = {}
    c.collect = {}
    for p in CONFIGS:
        key = "c0pods" if p == "C0" else "c1pods"
        for n in REPEATS:
            base = f"{RUN_ID}-{p.lower()}-r{n}-consumer-"
            c.stop[(p, n)] = strict_json(zip_member(raw, key, f"{base}subject/pod-stop.json"), f"{p} r{n} pod-stop")
            c.witness_pods[(p, n)] = strict_json(zip_member(raw, key, f"{base}witness/pods.json"), f"{p} r{n} witness pods")
            c.collect[(p, n, "subject")] = strict_json(zip_member(raw, key, f"{base}subject/collection-status.json"), f"{p} r{n} subject collection")
            c.collect[(p, n, "witness")] = strict_json(zip_member(raw, key, f"{base}witness/collection-status.json"), f"{p} r{n} witness collection")
    return c


def check_expected_text(c):
    text = " ".join(c.expected_text.split())
    for needle in ("< 8000000", "< 15000000", "< 4000000", ">= 4000000", "heartbeat.interval.ms 3000 in C0 and 10000 in C1"):
        expect(needle in text, "G2", f"expected.yaml no longer contains {needle!r}")
    rules = c.expected_yaml["assessment_rules"]
    expect(rules["repeats_per_configuration"] == 5 and rules["replacements"] == 0, "G2", "repeat rules changed")


def reps(c, phase):
    return c.cand[phase]["repeats"]


def valid(r):
    return r["status"] == "complete_valid" and r["consumer"]["status"] == "complete_valid"


def check_candidates(c):
    for p in CONFIGS:
        cand = c.cand[p]
        expect(cand["scenario_id"] == "C02" and cand["configuration_id"] == p and cand["run_id"] == RUN_ID, "G3", f"{p} identity")
        expect(cand["source_commit"] == HEAD and cand["synthetic"] is True, "G3", f"{p} source commit or synthetic flag")
        expect(cand["status"] == "complete_valid" and cand["gate"] is None and cand["reasons"] == [], "G3", f"{p} status")
        expect([r["repeat"] for r in cand["repeats"]] == REPEATS, "G3", f"{p} repeat slots")
        expect(all(valid(r) and r["reasons"] == [] and r["consumer"]["reasons"] == [] for r in cand["repeats"]), "G3", f"{p} repeats not complete_valid")
        expect(all(r["consumer"]["reassignment"]["unavailable_reason"] is None and r["consumer"]["witness_rejoin"]["unavailable_reason"] is None
                   for r in cand["repeats"]), "G3", f"{p} members ran on different nodes or no reassignment")
        expect(all(r["checks"][k] is True for r in cand["repeats"] for k in ("j1_repeat_slots", "j2_publication_unaccepted", "j3_verifier_receipt",
                                                                             "j4_producer_job_binding", "j5_registered_producer_count",
                                                                             "j6_broker_inventory_coverage")), "G3", f"{p} judge checks")
        expect(cand["versions"] == c.cand["C0"]["versions"], "G3", "versions differ between configurations")
        expect(c.receipt[p]["archive_complete"] is True and c.receipt[p]["gaps"] == [], "G3", f"{p} archive incomplete")
        expect(c.receipt[p]["manifest"]["sha256"] == MEMBER_PINS[("c0arch" if p == "C0" else "c1arch", "archive-manifest.json")], "G3", f"{p} manifest hash")
        expect(c.receipt[p]["identity"]["github_run_id"] == str(RUN_ID_NUM) and c.receipt[p]["identity"]["source_commit"] == HEAD, "G3", f"{p} receipt identity")
        for n in REPEATS:
            st = c.stop[(p, n)]
            expect(st["delete_exit_code"] == 0 and st["terminated"]["exit_code"] == 0 and st["deletion_grace_period_seconds"] == 30, "G3", f"{p} r{n} subject stop")
            expect(c.collect[(p, n, "subject")]["gaps"] == [{"kind": "no_pods"}], "G3", f"{p} r{n} subject collection gap is not the deleted pod")
            expect(c.collect[(p, n, "witness")]["complete"] is True and c.collect[(p, n, "witness")]["gaps"] == [], "G3", f"{p} r{n} witness collection gap")
            wit = c.witness_pods[(p, n)]["items"]
            expect(len(wit) == 1 and wit[0]["status"]["containerStatuses"][0]["state"]["terminated"]["exitCode"] == 0, "G3", f"{p} r{n} witness exit")
            expect(wit[0]["spec"]["nodeName"] == st["node"], "G3", f"{p} r{n} members on different nodes")
    s = c.summary
    expect(s["commit"] == MUTATION_COMMIT and s["measurement_complete"] is True and s["break_passed"] is True, "G3", "mutation summary")


# ----------------------------------------------------------------------------------------------
# Rules of expected.yaml


def h1(values, bound):
    """values: reassignment microseconds per repeat, None when null. holds, contradicted or inconclusive."""
    if len(values) == 5 and all(v is not None and v < bound for v in values):
        return "holds"
    if len(values) == 5 and any(v is not None and v >= bound for v in values):
        return "contradicted"
    return "inconclusive"


def h2(c0, c1):
    """c0, c1: detection microseconds per repeat, None when null."""
    if len(c0) == 5 and len(c1) == 5 and all(v is not None and v < H2_BOUND for v in c0) and any(v is not None and v >= H2_BOUND for v in c1):
        return "holds"
    if len(c1) == 5 and all(v is not None and v < H2_BOUND for v in c1):
        return "contradicted"
    return "inconclusive"


def kinds(steady):
    """The kinds a repeat shows: a rebalance and a consumer error, from the two members' steady_run counts."""
    reb = any(steady[m]["assigned"] + steady[m]["revoked"] + steady[m]["lost"] >= 1 for m in ("subject", "witness"))
    err = any(steady[m]["consumer_errors"] >= 1 for m in ("subject", "witness"))
    return {"rebalance": reb, "consumer_error": err}


def h3(c0_steady, c1_steady):
    """c0_steady, c1_steady: steady_run blocks per counted repeat."""
    if len(c1_steady) == 5 and all(not any(kinds(s).values()) for s in c1_steady):
        return "holds"
    if len(c0_steady) == 5 and any(any(kinds(s)[k] for s in c1_steady) and not any(kinds(s0)[k] for s0 in c0_steady)
                                    for k in ("rebalance", "consumer_error")):
        return "contradicted"
    return "inconclusive"


def verdict(r1_c1, r2, r3):
    if r1_c1 == "holds" and (r2 == "holds" or r3 == "contradicted"):
        return "confirmed"
    if r1_c1 == "holds" and r2 == "contradicted" and r3 == "holds":
        return "contradicted"
    return "no_verdict"


def recompute(c):
    r = {}
    for p in CONFIGS:
        r[p] = {"reassign": [x["consumer"]["reassignment"]["microseconds"] for x in reps(c, p)],
                "detect": [x["consumer"]["witness_rejoin"]["detection_microseconds"] for x in reps(c, p)],
                "event": [x["consumer"]["witness_rejoin"]["detection_event"] for x in reps(c, p)],
                "steady": [x["consumer"]["steady_run"] for x in reps(c, p)]}
    out = {"H1_C0": h1(r["C0"]["reassign"], H1_BOUND["C0"]), "H1_C1": h1(r["C1"]["reassign"], H1_BOUND["C1"]),
           "H2": h2(r["C0"]["detect"], r["C1"]["detect"]), "H3": h3(r["C0"]["steady"], r["C1"]["steady"])}
    out["verdict"] = verdict(out["H1_C1"], out["H2"], out["H3"])
    codes = [x for p in CONFIGS for rep in reps(c, p) for x in (rep["consumer"]["witness_rejoin"]["commit_error_codes_to_detection"] +
                                                              rep["consumer"]["witness_rejoin"]["commit_error_codes_after_detection"])]
    out["commit_rejoin_signal"] = any(e == "lost" for p in CONFIGS for e in r[p]["event"]) or any(x in (22, 25) for x in codes)
    out["commit_rebalance_in_progress"] = {p: [27 in (rep["consumer"]["witness_rejoin"]["commit_error_codes_to_detection"] +
                                                      rep["consumer"]["witness_rejoin"]["commit_error_codes_after_detection"]) for rep in reps(c, p)] for p in CONFIGS}
    out["committed_never_processed"] = {p: [rep["consumer"]["counts"]["committed_never_processed"] for rep in reps(c, p)] for p in CONFIGS}
    out["finding_committed_never_processed"] = any(v >= 1 for p in CONFIGS for v in out["committed_never_processed"][p])
    return out


PINNED = {"H1_C0": "holds", "H1_C1": "holds", "H2": "holds", "H3": "holds", "verdict": "confirmed",
          "commit_rejoin_signal": False, "finding_committed_never_processed": False}


def check_fixed_claims(c, got):
    """Facts the report states in fixed words; each must hold for the inputs, or the text would go stale."""
    every = [x for p in CONFIGS for x in reps(c, p)]
    expect(len(every) == 10, "G5", "not 10 repeats")
    expect(all(x["consumer"]["witness_rejoin"]["detection_event"] == "revoked" for x in every), "G5", "a detection is not a revoked event")
    expect(all(x["consumer"]["witness_rejoin"]["commit_error_codes_to_detection"] == [] and x["consumer"]["witness_rejoin"]["commit_error_codes_after_detection"] == []
               for x in every), "G5", "a witness commit returned an error code")
    expect(not any(any(v) for v in got["commit_rebalance_in_progress"].values()), "G5", "a commit list holds 27")
    expect(all(not any(kinds(x["consumer"]["steady_run"]).values()) for x in every), "G5", "a steady run is not quiet in both configurations")
    expect(all(x["counts"]["ok"] == 600 and x["counts"]["loss"] == 0 and x["counts"]["phantom"] == 0 and x["counts"]["reported_failure"] == 0
               and x["counts"]["duplicate"] == 0 for x in every), "G5", "producer counts are not 600 ok and no loss, phantom, failure or duplicate")
    expect(all(x["consumer"]["counts"]["processed_again"] == 0 and x["consumer"]["counts"]["committed_never_processed"] == 0 and
               x["consumer"]["counts"]["processed_once"] == 600 for x in every), "G5", "a message was processed again or marked done unprocessed")
    expect(all(x["consumer"]["partition_events"] == {"subject": {"assigned": 0, "revoked": 1, "lost": 0}, "witness": {"assigned": 1, "revoked": 2, "lost": 0}}
               for x in every), "G5", "partition events differ between repeats")
    expect(all(c.stop[(p, n)]["node"].startswith("aks-workload-") for p in CONFIGS for n in REPEATS), "G5", "a member did not run on the workload pool")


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
    return str(int(decimal.Decimal(value) / decimal.Decimal(1000)))


def table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
    return "\n".join(lines)


def ranges(c):
    d = {}
    for p in CONFIGS:
        re_ = [x["consumer"]["reassignment"]["microseconds"] for x in reps(c, p)]
        de = [x["consumer"]["witness_rejoin"]["detection_microseconds"] for x in reps(c, p)]
        gap = [a - b for a, b in zip(re_, de)]
        d[p] = {"re": (micro(min(re_)), micro(max(re_))), "de": (micro(min(de)), micro(max(de))), "gap": (milli(min(gap)), milli(max(gap)))}
    return d


README_ROW = ("| C02 | Heartbeat interval configuration | With `Close`, the other member held a stopped consumer's partitions {c0re0} to {c0re1} s after the stop at "
              "`heartbeat.interval.ms` 3000 and {c1re0} to {c1re1} s after at 10000 with `session.timeout.ms` 30000, and learned of the leave {c0de0} to "
              "{c0de1} s and {c1de0} to {c1de1} s after, in five repeats each. The longer interval had a cost: a later takeover. A steady run at 10000 "
              "had no rebalance and no consumer error. Only a stop with `Close` was tested, and no other heartbeat value; Microsoft gives no reason for "
              "its advice. Synthetic workload. | confirmed | [Report](results/C02/2026-12-08.md) |")


def render_row(c):
    r = ranges(c)
    return README_ROW.format(c0re0=r["C0"]["re"][0], c0re1=r["C0"]["re"][1], c1re0=r["C1"]["re"][0], c1re1=r["C1"]["re"][1],
                             c0de0=r["C0"]["de"][0], c0de1=r["C0"]["de"][1], c1de0=r["C1"]["de"][0], c1de1=r["C1"]["de"][1])


def repeat_rows(c, p):
    rows = []
    for x in reps(c, p):
        k = x["consumer"]
        w = k["witness_rejoin"]
        rows.append([x["repeat"], x["status"], micro(k["reassignment"]["microseconds"]), micro(w["detection_microseconds"]), w["detection_event"],
                     f"{w['commit_rows_to_detection']}/{w['commit_rows_after_detection']}",
                     ",".join(str(e) for e in w["commit_error_codes_to_detection"] + w["commit_error_codes_after_detection"]) or "none",
                     k["counts"]["processed_again"], k["counts"]["committed_never_processed"]])
    return table(["Repeat", "Status", "Takeover (s)", "Detection (s)", "Detection event", "Witness commits to/after detection", "Commit error codes",
                  "Processed again", "Committed, never processed"], rows)


def steady_rows(c):
    rows = []
    for p in CONFIGS:
        for x in reps(c, p):
            s = x["consumer"]["steady_run"]
            e = x["consumer"]["partition_events"]
            m = x["consumer"]["shutdown_margin"]
            rows.append([p, x["repeat"], f"{s['subject']['assigned']}/{s['subject']['revoked']}/{s['subject']['lost']}/{s['subject']['consumer_errors']}",
                         f"{s['witness']['assigned']}/{s['witness']['revoked']}/{s['witness']['lost']}/{s['witness']['consumer_errors']}",
                         f"{e['subject']['assigned']}/{e['subject']['revoked']}/{e['subject']['lost']}", f"{e['witness']['assigned']}/{e['witness']['revoked']}/{e['witness']['lost']}",
                         x["consumer"]["consumer_errors"]["subject"] + x["consumer"]["consumer_errors"]["witness"],
                         micro(m["receipt_microseconds"]), micro(m["process_end_microseconds"]), x["consumer"]["subject_commit_entries_after_stop"]])
    return table(["Configuration", "Repeat", "Steady subject a/r/l/errors", "Steady witness a/r/l/errors", "Subject assigned/revoked/lost after first assignment",
                  "Witness assigned/revoked/lost after first assignment", "Consumer errors (whole run)", "Receipt margin (s)", "Process end margin (s)",
                  "Subject commit entries after stop"], rows)


def producer_rows(c):
    rows = []
    for p in CONFIGS:
        for x in reps(c, p):
            n, b = x["counts"], x["broker_count"]
            rows.append([p, x["repeat"], n["ok"], n["loss"], n["phantom"], n["reported_failure"], n["duplicate"], n["reorder"], b["maximum"], b["first_post_drain"]])
    return table(["Configuration", "Repeat", "ok", "loss", "phantom", "reported_failure", "duplicate", "reorder", "Broker connections (maximum)",
                  "Broker connections (first after drain)"], rows)


def render_md(c, got):
    r = ranges(c)
    a = c.expected_yaml["assessment_rules"]
    reorder = [(p, x["repeat"], x["counts"]["reorder"]) for p in CONFIGS for x in reps(c, p) if x["counts"]["reorder"]]
    reorder_text = ", ".join(f"{p} repeat {n} ({k})" for p, n, k in reorder)
    sm = c.cand["C0"]["repeats"]
    versions = c.cand["C0"]["versions"]
    o = []
    o.append(f"# C02: with Close, the other member held a stopped consumer's partitions {r['C0']['re'][0]} to {r['C0']['re'][1]} s after the stop at `heartbeat.interval.ms` 3000 and {r['C1']['re'][0]} to {r['C1']['re'][1]} s after at 10000; the longer interval delayed the takeover and caused no rebalance or consumer error in a steady run")
    o.append("")
    o.append(f"In run {RUN_ID_NUM} on Event Hubs Premium, a consumer in a two-member group was stopped by deleting its pod 60 s after the start line, and the other member held its partitions {r['C0']['re'][0]} to {r['C0']['re'][1]} s after the stop when every member ran `heartbeat.interval.ms` 3000 (C0) and {r['C1']['re'][0]} to {r['C1']['re'][1]} s after when every member ran 10000 with `session.timeout.ms` 30000 (C1), in five repeats each. The other member learned of the leave {r['C0']['de'][0]} to {r['C0']['de'][1]} s after the stop in C0 and {r['C1']['de'][0]} to {r['C1']['de'][1]} s after in C1, and no member had a rebalance or a consumer error before the stop in any repeat, so the proposed verdict is `confirmed`. The verdict rule asks for a held takeover bound at 10000 and a later detection than at 3000, and both hold: changing the value had an observed cost, a later takeover. A steady run showed no rebalance or consumer error in either setting. The stop was a `Close` in every repeat; the workload is synthetic.")
    o.append("")
    o.append("Proposed verdict: `confirmed`.")
    o.append("")
    o.append("## In plain words")
    o.append("")
    o.append("**What was tested.** Microsoft's client configuration page recommends `heartbeat.interval.ms` 3000 for Event Hubs, \"keep default\", with the note \"Don't change this value\", and gives no reason. Two consumers share a group: the subject and the witness. The workflow deletes the subject's pod 60 s after the start line, which sends it SIGTERM with the chart's 30 s grace. The subject finishes the message in progress, calls `Close` and exits. In C0 both members run `heartbeat.interval.ms` 3000. In C1 both run 10000, with `session.timeout.ms` 30000 in both settings. \"Takeover\" is the time from the subject's stop to the witness holding the subject's partitions. \"Detection\" is the time from the stop to the witness's first revoked or lost partition event after it.")
    o.append("")
    o.append(f"**What was measured.** The takeover was {r['C0']['re'][0]} to {r['C0']['re'][1]} s in C0 and {r['C1']['re'][0]} to {r['C1']['re'][1]} s in C1; the detection was {r['C0']['de'][0]} to {r['C0']['de'][1]} s in C0 and {r['C1']['de'][0]} to {r['C1']['de'][1]} s in C1. The takeover followed the detection by {r['C0']['gap'][0]} to {r['C0']['gap'][1]} ms in C0 and {r['C1']['gap'][0]} to {r['C1']['gap'][1]} ms in C1. Every detection was a revoked event, and no witness commit returned an error code. Before the stop, no member had a partition event or a consumer error in any of the 10 repeats. Each repeat sent 600 synthetic messages over 150 s, and no message was lost, processed twice, or marked done without being processed.")
    o.append("")
    o.append(f"**What the verdict means and does not mean.** The value that Microsoft says not to change had one observed cost in this setup: the other member learned of the leave later, and held the partitions later. This run does not show Microsoft's reason, which Microsoft does not give. It tests one change from 3000 to 10000 with `session.timeout.ms` 30000, and only a stop with `Close`. A member that ends without `Close` (C18 measured that) and every other heartbeat value are not tested. Five repeats per setting are a small sample, and the C1 detection times lie between {r['C1']['de'][0]} and {r['C1']['de'][1]} s, below the 10 s interval; that each is the witness's next heartbeat after the stop is inferred, not recorded, because the run does not record when the witness heartbeats.")
    o.append("")
    o.append("## What was tested")
    o.append("")
    o.append("Stop point (from the expected outcome):")
    o.append("")
    o.append("> " + " ".join(a["stop_point"].split()))
    o.append("")
    o.append("Window policy (from the expected outcome):")
    o.append("")
    o.append("> " + " ".join(a["window_policy"].split()))
    o.append("")
    o.append("The workload is synthetic: 4 messages per second for 150 s, 600 messages per repeat, with a 200 ms processing delay (`scenarios/profiles/c01-consumer.yaml`), the same load as C18's. The stop falls 60 s after the start line, inside the load. Each repeat is a new consumer group of two members on the same node; the consumer window is 360 s (`scenarios/C02/scenario.yaml`).")
    o.append("")
    o.append("The verifier held every member to the configuration's registered effective settings, the witness as well as the subject, and a difference makes a repeat invalid (`docs/operations/verifier-contract.md`, the C02 block); every repeat is valid.")
    o.append("")
    o.append("## What Microsoft, Kafka and librdkafka say")
    o.append("")
    o.append("- Microsoft's [Apache Kafka client configurations for Azure Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations) (read 2026-12-08), librdkafka consumer table: `heartbeat.interval.ms`, default 3000, recommended \"3000 (keep default)\", note \"Don't change this value\". The page gives no reason. It also says: \"Use defaults unless you have a specific need\", and for `session.timeout.ms` a recommended 30000 with a constraint of 6000 to 300000.")
    o.append("- Apache Kafka's [`CommonClientConfigs.java`](https://github.com/apache/kafka/blob/57babd98dbd6c80b55d98790ec29f25ff88bc09e/clients/src/main/java/org/apache/kafka/clients/CommonClientConfigs.java) lines 217 to 222, `HEARTBEAT_INTERVAL_MS_DOC`: \"Heartbeats are used to ensure that the consumer's session stays active and to facilitate rebalancing when new consumers join or leave the group\", and \"It can be adjusted even lower to control the expected time for normal rebalances.\"")
    o.append("- librdkafka v2.16.0 [`CONFIGURATION.md`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md) line 132: `heartbeat.interval.ms` default 3000. Line 131: `session.timeout.ms` default 45000.")
    o.append("- librdkafka v2.16.0 [`src/rdkafka_cgrp.c`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_cgrp.c): the heartbeat response handler `rd_kafka_cgrp_handle_Heartbeat` (line 3820) acts on `REBALANCE_IN_PROGRESS` at line 3900 by calling `rd_kafka_cgrp_group_is_rebalancing` (line 5525), which revokes and rejoins. The offset commit response handler `rd_kafka_cgrp_op_handle_OffsetCommit` (line 4441) acts on `UNKNOWN_MEMBER_ID` (line 4488) and `ILLEGAL_GENERATION` (line 4503), by marking the assignment lost and rejoining, and has no case for `REBALANCE_IN_PROGRESS`. So in this client version a rejoin started by a commit response needs error 22 or 25, and error 27 in a commit response starts none.")
    o.append("")
    o.append("The last point answers the control session's question whether an offset commit can start a rejoin before the next heartbeat ([control note 7461519262](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461519262)). From the source it can only on error 22 or 25. The run shows no such code in any commit of the witness, and every detection was a revoked event.")
    o.append("")
    o.append("## Results by repeat")
    o.append("")
    o.append("**C0, `heartbeat.interval.ms` 3000**")
    o.append("")
    o.append(repeat_rows(c, "C0"))
    o.append("")
    o.append("**C1, `heartbeat.interval.ms` 10000**")
    o.append("")
    o.append(repeat_rows(c, "C1"))
    o.append("")
    o.append("Takeover is the verifier's `reassignment`, from the subject's `stop_observed` row to the witness's first assignment that holds the subject's partitions. Detection is `witness_rejoin.detection_microseconds`. Both come from the verifier result of each repeat, are floored to a microsecond there, and are rounded here to a millisecond. The gap in \"What was measured\" is the difference of the two microsecond values, floored to a millisecond.")
    o.append("")
    o.append("## Hypotheses")
    o.append("")
    mx0 = micro(max(got_re(c, "C0")))
    mx1 = micro(max(got_re(c, "C1")))
    o.append(f"- H1, the takeover is within the interval plus the rebalance allowance. C0: {got['H1_C0']}. The largest takeover, {mx0} s, is below 8 s. C1: {got['H1_C1']}. The largest takeover, {mx1} s, is below 15 s.")
    d0 = [x["consumer"]["witness_rejoin"]["detection_microseconds"] for x in reps(c, "C0")]
    d1 = [x["consumer"]["witness_rejoin"]["detection_microseconds"] for x in reps(c, "C1")]
    expect(max(d0) > 3000000, "G8", "the text on the C0 detection above the interval no longer holds")
    over = milli(max(d0) - 3000000)
    o.append(f"- H2, the witness learns of the leave later at 10000 than a 3000 ms interval allows: {got['H2']}. Every C0 detection, at most {micro(max(d0))} s, is below 4 s (the largest is above the 3 s interval by {over} ms, inside the 1000 ms policy allowance), and {sum(1 for v in d1 if v >= H2_BOUND)} of 5 C1 detections, from {micro(min(d1))} s, are at or above 4 s.")
    o.append(f"- H3, a steady run at 10000 has no rebalance or consumer error that the default lacks: {got['H3']}. Every steady-run count of both members is 0 in all 5 C1 repeats, and in all 5 C0 repeats.")
    o.append(f"- Verdict rule: H1 holds in C1 and H2 holds, so the verdict is `{got['verdict']}` (`scenarios/C02/expected.yaml` `verdict.confirmed_when`).")
    o.append("- H1 in C0, the takeover and detection values, steady_run in C0, the commit findings and the committed-never-processed finding are on their own lines and do not change the verdict, except as H2's reading notes.")
    o.append("- Commit rejoin signal, a finding on its own line: none. No detection event is `lost`, and no commit error code list holds 22 or 25.")
    o.append("- Commit `REBALANCE_IN_PROGRESS` (27), recorded only: no witness commit list holds 27 in any repeat of either configuration.")
    o.append("- Committed, never processed, a finding on its own line: none. The count is 0 in all 10 repeats.")
    o.append("")
    o.append("## Shutdown and partition events")
    o.append("")
    o.append(steady_rows(c))
    o.append("")
    o.append("Steady-run columns count a member's partition events (assigned, revoked, lost) and consumer errors after the start snapshot and before the subject's stop. The next two columns count each member's events after its first assignment to the end of the run. They are the same in all 10 repeats, 0/1/0 for the subject and 1/2/0 for the witness; which event is which is not checked here. The process end margin compares two clocks at one-second precision, so a small negative value is expected.")
    o.append("")
    o.append("## Producer side and broker connections")
    o.append("")
    o.append(producer_rows(c))
    o.append("")
    o.append("Broker connection counts are the load generator producer's only, and are lower bounds, as each repeat's `broker_count.lower_bound` records.")
    o.append("")
    o.append(f"Reorder: {reorder_text}. Reorder counts a key's sequence numbers that appear below an earlier maximum when the records of a partition are read in offset order (`docs/operations/verifier-contract.md`, line 432). It is not part of any C02 rule. The run does not attribute it, and it was not investigated. The producer settings are the same in both configurations.")
    o.append("")
    o.append("## Run validity and evidence")
    o.append("")
    o.append(f"- Run [{RUN_ID_NUM}]({RUN_URL}), attempt 1, event `workflow_dispatch`, ref `main`, head `{HEAD}`, created {RUN_CREATED}, conclusion `success`. The `probe` job ran C0 and `full-C3` ran C1; `batch`, `batch-stop` and `full-C0` were skipped. Dispatched once, with Hari's thumbs-up on [request 7507793793]({DISPATCH_REQUEST_URL}), recorded in [control action 7508432381]({DISPATCH_URL}).")
    o.append("- Both candidates are `complete_valid` with no reasons and `gate` null.")
    for p in CONFIGS:
        o.append(f"- {p} archive receipt: `archive_complete` true, no gaps, manifest SHA-256 `{c.receipt[p]['manifest']['sha256']}`.")
    o.append("")
    o.append("Artifacts of the run (each ZIP's SHA-256 is in the JSON `inputs` list):")
    o.append("")
    for p in CONFIGS:
        for kind, aid, name, _ in ARTIFACTS[p]:
            o.append(f"- {p} {kind}: [{aid}]({RUN_URL}/artifacts/{aid}), `{name}`.")
    o.append("")
    o.append("Per-repeat stop evidence: the subject's `pod-stop.json` and `pods.stop.json`, and the witness's `pods.json`, in each pods artifact, under `c02-48003688179-1-<c0|c1>-r<N>-consumer-subject/` and `...-consumer-witness/`, for N from 1 to 5. The pod logs are in the same folders.")
    o.append("")
    o.append("Both members of every repeat ran on the same `workload` node, which the takeover and detection times need. Every subject pod was deleted with a 30 s grace and its container terminated with exit code 0, and every witness container exited with code 0 (`pod-stop.json` and `pods.json`). The end-of-run pod collection of the subject reports the gap `no_pods` in each of the 10 repeats, because the workflow deleted that pod; its pod log, `pod-stop.json` and `pods.stop.json` were captured at the stop, and the witness collections report no gap. The archive receipts report no gap.")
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
    o.append(f"C5 mutation run [{MUTATION_RUN}]({REPO}/actions/runs/{MUTATION_RUN}) on `{MUTATION_COMMIT}`, the merge commit of the verifier pull request of this item, reports `measurement_complete` true and `break_passed` true (summary SHA-256 `{MEMBER_PINS[('c5', 'summary.json')]}`, artifact [{MUTATION_ARTIFACT}]({REPO}/actions/runs/{MUTATION_RUN}/artifacts/{MUTATION_ARTIFACT}), raw score {s['numerator']}/{s['denominator']}). The mutation relevance check from that commit to the run head `{HEAD}` and to `main` at the time of this report reports `not_applicable`, so no mutation input changed in between (docs/agents/factory-scenarios.md \"Evidence pack\").")
    o.append("")
    o.append("## Not tested")
    o.append("")
    o.append("- Every heartbeat value but 3000 and 10000, and 10000 with any `session.timeout.ms` but 30000.")
    o.append("- A heartbeat interval against a `session.timeout.ms` near its 6000 floor (docs/blueprint.md section 12, C02 note).")
    o.append("- Any leave without `Close`: C18's C1 measured a member that ends without `Close`, and it is not repeated here.")
    o.append("- Microsoft's reason for \"Don't change this value\": Microsoft gives none, so the verdict judges the observed cost of one change.")
    o.append("- A mixed group, where members run different heartbeat values.")
    o.append("")
    o.append("## Sources")
    o.append("")
    o.append(f"- Run [{RUN_ID_NUM}]({RUN_URL}), its artifacts and job logs, as listed above and in the JSON `inputs`.")
    o.append(f"- Control session reading of the run: [control action 7512946943]({CONTROL_ACTION_URL}). It is preliminary; this report recomputes every value from the pinned inputs.")
    o.append(f"- Scenario definition and expected outcome at the run head: [scenarios/C02/scenario.yaml]({REPO}/blob/{HEAD}/scenarios/C02/scenario.yaml) (SHA-256 `{SCENARIO_SHA}`) and [scenarios/C02/expected.yaml]({REPO}/blob/{HEAD}/scenarios/C02/expected.yaml) (SHA-256 `{EXPECTED_SHA}`).")
    o.append("- The sources listed in `expected.yaml`: Microsoft's client configuration page, Apache Kafka `CommonClientConfigs.java` at `57babd98dbd6c80b55d98790ec29f25ff88bc09e`, and librdkafka v2.16.0 `CONFIGURATION.md`, `src/rdkafka_cgrp.c` and `src/rdkafka.h`.")
    o.append("")
    return "\n".join(o)


def got_re(c, p):
    return [x["consumer"]["reassignment"]["microseconds"] for x in reps(c, p)]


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
    inputs.append({"name": EXPECTED_PATH, "source": f"working tree, equal to the run head; the expected outcome the run was judged against", "sha256": EXPECTED_SHA})
    inputs.append({"name": SCENARIO_PATH, "source": "working tree, equal to the run head", "sha256": SCENARIO_SHA})
    per = lambda fn: {p: [fn(x) for x in reps(c, p)] for p in CONFIGS}
    pub = {
        "item": "C02",
        "workload": "synthetic",
        "run": {"workflow_run_id": RUN_ID_NUM, "attempt": 1, "event": "workflow_dispatch", "ref": "main", "head_sha": HEAD,
                "created_at": RUN_CREATED, "conclusion": "success", "run_id": RUN_ID},
        "expected_outcome": {"path": EXPECTED_PATH, "sha256": EXPECTED_SHA},
        "scenario_definition": {"path": SCENARIO_PATH, "sha256": SCENARIO_SHA},
        "proposed_verdict": got["verdict"],
        "rule": "scenarios/C02/expected.yaml verdict.confirmed_when: H1 holds in C1, and H2 holds or H3 is contradicted.",
        "stop_point": c.expected_yaml["assessment_rules"]["stop_point"],
        "window_policy": c.expected_yaml["assessment_rules"]["window_policy"],
        "hypotheses": {
            "H1_C0": got["H1_C0"], "H1_C1": got["H1_C1"], "H2_detection_follows_interval": got["H2"], "H3_steady_run_quiet": got["H3"]},
        "reassignment_microseconds": per(lambda x: {"repeat": x["repeat"], "microseconds": x["consumer"]["reassignment"]["microseconds"]}),
        "detection": per(lambda x: {"repeat": x["repeat"], "microseconds": x["consumer"]["witness_rejoin"]["detection_microseconds"],
                                    "event": x["consumer"]["witness_rejoin"]["detection_event"]}),
        "steady_run": per(lambda x: {"repeat": x["repeat"], **x["consumer"]["steady_run"]}),
        "commit_rejoin_signal": {"mode": "finding", "separate_line": True, "present": got["commit_rejoin_signal"]},
        "commit_rebalance_in_progress": {"mode": "recorded_only", "separate_line": True, **got["commit_rebalance_in_progress"]},
        "committed_never_processed": {"mode": "finding", "separate_line": True, "present": got["finding_committed_never_processed"],
                                      **got["committed_never_processed"]},
        "witness_commits": per(lambda x: {"repeat": x["repeat"], "rows_to_detection": x["consumer"]["witness_rejoin"]["commit_rows_to_detection"],
                                          "rows_after_detection": x["consumer"]["witness_rejoin"]["commit_rows_after_detection"]}),
        "stops": {p: [{"repeat": n, "issued_at": c.stop[(p, n)]["issued_at"], "start_line_returned_at": c.stop[(p, n)]["start_line_returned_at"],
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
    expect(lines[README_LINE - 1].startswith("| C02 |"), "G1", f"README.md line {README_LINE} is not the C02 row")
    (ROOT / "results" / "C02").mkdir(parents=True, exist_ok=True)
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
# Self-test: the predicates at, below and above each boundary, with empty input and a null value.


def self_test(raw, expected_text, scenario_text):
    cases = []

    def case(name, got, want):
        cases.append((name, got == want, got, want))

    for p in CONFIGS:
        b = H1_BOUND[p]
        case(f"h1_{p}_below", h1([b - 1] * 5, b), "holds")
        case(f"h1_{p}_at", h1([b - 1] * 4 + [b], b), "contradicted")
        case(f"h1_{p}_above", h1([b + 1] + [0] * 4, b), "contradicted")
        case(f"h1_{p}_null", h1([b - 1] * 4 + [None], b), "inconclusive")
        case(f"h1_{p}_four_repeats", h1([b - 1] * 4, b), "inconclusive")
        case(f"h1_{p}_empty", h1([], b), "inconclusive")
        case(f"h1_{p}_null_and_high", h1([None, b], b), "inconclusive")
    low, high = [H2_BOUND - 1] * 5, [H2_BOUND - 1] * 4 + [H2_BOUND]
    case("h2_holds_at_bound", h2(low, high), "holds")
    case("h2_c1_all_below", h2(low, low), "contradicted")
    case("h2_c1_above", h2(low, [H2_BOUND + 1] * 5), "holds")
    case("h2_c0_at_bound", h2([H2_BOUND] + low[1:], high), "inconclusive")
    case("h2_c0_null", h2([None] + low[1:], high), "inconclusive")
    case("h2_c1_null_one_high", h2(low, [None] * 4 + [H2_BOUND]), "holds")
    case("h2_c1_null_none_high", h2(low, [None] + low[1:]), "inconclusive")
    case("h2_empty", h2([], []), "inconclusive")
    quiet = {m: {"assigned": 0, "revoked": 0, "lost": 0, "consumer_errors": 0} for m in ("subject", "witness")}

    def with_(base, member, key):
        out = json.loads(json.dumps(base))
        out[member][key] = 1
        return out
    case("h3_holds", h3([quiet] * 5, [quiet] * 5), "holds")
    case("h3_c1_rebalance_c0_quiet", h3([quiet] * 5, [with_(quiet, "witness", "revoked")] + [quiet] * 4), "contradicted")
    case("h3_c1_error_c0_quiet", h3([quiet] * 5, [with_(quiet, "subject", "consumer_errors")] + [quiet] * 4), "contradicted")
    case("h3_c1_rebalance_c0_also", h3([with_(quiet, "witness", "assigned")] + [quiet] * 4, [with_(quiet, "witness", "revoked")] + [quiet] * 4), "inconclusive")
    case("h3_c1_lost_counts", h3([quiet] * 5, [with_(quiet, "subject", "lost")] + [quiet] * 4), "contradicted")
    case("h3_c0_four_repeats_c1_shows", h3([quiet] * 4, [with_(quiet, "witness", "revoked")] + [quiet] * 4), "inconclusive")
    case("h3_c1_four_repeats_shows", h3([quiet] * 5, [with_(quiet, "witness", "revoked")] + [quiet] * 3), "contradicted")
    case("h3_c0_shows_other_kind", h3([with_(quiet, "witness", "consumer_errors")] + [quiet] * 4, [with_(quiet, "witness", "revoked")] + [quiet] * 4), "contradicted")
    case("h2_c0_four_repeats_c1_all_below", h2(low[:4], low), "contradicted")
    case("h3_four_repeats", h3([quiet] * 5, [quiet] * 4), "inconclusive")
    case("h3_empty", h3([], []), "inconclusive")
    case("verdict_confirmed_by_h2", verdict("holds", "holds", "holds"), "confirmed")
    case("verdict_confirmed_by_h3", verdict("holds", "inconclusive", "contradicted"), "confirmed")
    case("verdict_contradicted", verdict("holds", "contradicted", "holds"), "contradicted")
    case("verdict_h1_contradicted", verdict("contradicted", "holds", "holds"), "no_verdict")
    case("verdict_h1_inconclusive", verdict("inconclusive", "holds", "holds"), "no_verdict")
    case("verdict_no_rule", verdict("holds", "inconclusive", "holds"), "no_verdict")
    failed = [x for x in cases if not x[1]]
    for name, ok, got, want in cases:
        print(f"{'PASS' if ok else 'FAIL'} {name}" + ("" if ok else f": got {got!r}, want {want!r}"))
    if failed:
        return 1
    result = pipeline(raw, expected_text, scenario_text)
    print("PASS real_inputs", result["row"][:40])
    # A changed input must fail its check: flip one pinned value in memory.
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
