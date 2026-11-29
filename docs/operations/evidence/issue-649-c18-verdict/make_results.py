#!/usr/bin/env python3
"""Writes the C18 evidence pack and verdict inputs for run 46239450604.

Run it with `python3 -I`. The inputs are the artifacts and job logs of the run, the mutation summary of
the accepted C5 mutation run 46235885927 and the artifact of the one C18 attribution extract run
46281980490, all downloaded to one directory outside the repository (INPUT_FILES names the files).

  make_results.py --inputs DIR               check everything, then write results/C18/2026-11-29.json
                                             and .md, README.md line 47 and docs/operations/consumer-workflow.md
                                             line 57, and print the README row
  make_results.py --inputs DIR --check       re-render and require byte equality with the committed files
  make_results.py --inputs DIR --self-test   run the real inputs, then each single-change case; each must
                                             fail at its named check, and each attribution case must give its labels

Checks run in this order: G1 (hashes), G2 to G6, G10 and G11, then rendering, G8 and G9 on the rendered
files, and G7 (byte equality with the committed files) only with --check. A failure prints
`FAIL G<n>: <reason>` and exits 1. The generator reads no network and holds no secret.
"""

import argparse
import copy
import hashlib
import io
import json
import pathlib
import re
import sys
import zipfile

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[4]
REPO = "https://github.com/collaborationwithothers/eventhubs-kafka-dotnet"
RUN_ID_NUM = 46239450604
RUN_URL = f"{REPO}/actions/runs/{RUN_ID_NUM}"
RUN_ID = "c18-46239450604-1"
HEAD = "0f16553f64a0a636e0699c58c06b9f7f941dc2d4"
BASE = "ff68862d3e89bde9b1dad6a5a08597180fbb59f3"  # the plan's base commit, used for the repository links of the report
MUTATION_RUN = 46235885927
MUTATION_ARTIFACT = 15301210690
MUTATION_COMMIT = "fa38b1caa7d9cd64ff6fdbb9d7f38d39e9ecd465"
MUTATION_ZIP_SHA = "746bc82280530d0c99b2baff7160d6f2b82b8b45dbb20a183418c5b802e5d5e4"
MUTATION_SUMMARY_SHA = "ace69c3296789a1ad556cb1d4873262e6b0fdf5dc8c11b6a73cbca95cf657a19"
EXTRACT_RUN = 46281980490
EXTRACT_ARTIFACT = 15319471272
EXTRACT_ARTIFACT_NAME = "c18-attribution-46239450604-46281980490-1"
EXTRACT_EXPIRY = "2027-02-27T16:05:01Z"
JSON_PATH = "results/C18/2026-11-29.json"
MD_PATH = "results/C18/2026-11-29.md"
README_LINE = 47
WORKFLOW_DOC = "docs/operations/consumer-workflow.md"
WORKFLOW_LINE = 57
OLD_SENTENCE = ("It and the verifier do not accept C18 yet: they do after pull request 5 of the C18 split, "
                "and C18 can run only after both pull requests merge.")
NEW_SENTENCE = "The `judge` step and the verifier accept C01, C03, C10 and C18."
ARTIFACT_EXPIRY = "2027-02-27T07:45:34Z"

EXPECTED_PATH = "scenarios/C18/expected.yaml"
EXPECTED_SHA = "dd5d9774e505b64fe2250ec0f7f42ee209ba6b639f7168d9572877047596acde"
SCENARIO_PATH = "scenarios/C18/scenario.yaml"
SCENARIO_SHA = "46a8156d23528db53064f69ac3a201ff4411f26a586a34c3f6003108ff427f72"
CONFIGS = ("C0", "C1")
REPEATS = [1, 2, 3, 4, 5]
LOWER, UPPER = 27000000, 45000000
ATTRIBUTION_REPEATS = [("C0", 1)] + [("C1", n) for n in REPEATS]
EXTRACT_ROLES = ("subject", "witness", "result")

# Input files: key -> (file name in the inputs directory, SHA-256).
INPUT_FILES = {
    "c0cand": ("c18-C0-candidate.zip", "9775ae41bcb4bb7476db53999400ec6e1452f228b34b08c1095eef2f672ac31d"),
    "c1cand": ("c18-C1-candidate.zip", "6ba3be45016ebb2e0ac864d1f35edca11e0b880e40895180ea5657c5c83ea89f"),
    "c0arch": ("c18-C0-archive.zip", "1de85e7c720a47275162d7f18cfb4e0a92ea307bcf8608b39cd75f63f71c5424"),
    "c1arch": ("c18-C1-archive.zip", "a606592e668f0905af4132a43c86742e7e5039c8fb3a907b71e3fbde3ab3ba45"),
    "c0pods": ("c18-C0-pods.zip", "bf823e3386b9134b5c67af353e6a1ed6c2b09e79d6a81adf52377e15a1e2fae8"),
    "c1pods": ("c18-C1-pods.zip", "11e938fdf10df69037355c63a37982adb87feef67159ebba59227323882024fe"),
    "c0log": ("probe.log", "8da7fc71625e91d1e4d84d22b2b259289cdf7f2d2449351a4f004d21e3f38d72"),
    "c1log": ("full-C3.log", "383b6a308c7e5c55d3ace93d48ec19f43a0a75d043085cf93ae147e8c254ecca"),
    "c5": ("c5-summary.zip", MUTATION_ZIP_SHA),
    "extract": ("c18-attribution.zip", "7b4013218cd20056cb6bddee9e8080b394536b46b56f240cf53596ccacb69186"),
}
ZIP_KEYS = ("c0cand", "c1cand", "c0arch", "c1arch", "c0pods", "c1pods", "c5", "extract")
MEMBER_PINS = {
    ("c0cand", "candidate.json"): "abd69e3d603ec6f92e8b43977549661ab9705ba452fc0124b7db11ff4470c328",
    ("c1cand", "candidate.json"): "24ee54646c1b5651f6b417f4e057240bd6d621bf70a8a9dd1eae8a7a044250ba",
    ("c0arch", "archive-receipt.json"): "e30cefefc6ccd7ef817d7825c0069f1778567d6c70d7eb3dc40b70dac016ac10",
    ("c0arch", "archive-manifest.json"): "5c1ed1f49c056fe5183a25e7813e37af51a9a66f1a5355f7400cc2d05734a274",
    ("c1arch", "archive-receipt.json"): "c9a0054317a424a4bf0a1ef974ea8a0dec283a488cdb3d0c156227bd0cf05a70",
    ("c1arch", "archive-manifest.json"): "112552bff324adbd1a26131c770fcce045b5164212167948620ead5724621f21",
    ("c5", "summary.json"): MUTATION_SUMMARY_SHA,
    ("extract", "c18-attribution-rows.json"): "d0210bbfbb7db5db0e88234bcdaf7ab35125e80b557a19c760ffd792c87cea26",
    ("extract", "extract-receipt.json"): "36c6048f68f611358707958718a1eec01131fb24ee3bbc93e7eeaa5089910924",
}
ARTIFACTS = {
    "C0": [("candidate", 15303795772, "c18-C0-candidate-46239450604-1", "c0cand"),
           ("archive", 15303504765, "c18-C0-archive-46239450604-1", "c0arch"),
           ("pods", 15303641709, "c18-C0-pods-46239450604-1", "c0pods")],
    "C1": [("candidate", 15305504614, "c18-C1-candidate-46239450604-1", "c1cand"),
           ("archive", 15306881303, "c18-C1-archive-46239450604-1", "c1arch"),
           ("pods", 15305409764, "c18-C1-pods-46239450604-1", "c1pods")],
}
LOGS = {"C0": (141272716754, "probe", "c0log"), "C1": (141293866451, "full-C3", "c1log")}
# Log line numbers of the Terraform plan lines (sku, capacity, location), cited by number and never quoted.
LOG_LINES = {"C0": (1605, 1590, 1599), "C1": (1411, 1396, 1405)}

# Pinned outcomes of the rules of the expected outcome (plan section 4.2), in the order G3 compares them.
PINNED = [
    ("configurations.C0.H1_close_hands_over_before_session_timeout", "holds"),
    ("configurations.C0.H3_close_commits_final_offsets", "holds"),
    ("configurations.C1.H2_dispose_waits_for_session_timeout", "holds"),
    ("configurations.C1.early_removal", None),
    ("configurations.C1.H4_dispose_skips_final_commit", "holds"),
    ("both.committed_never_processed", {"C0": [6, 0, 0, 0, 0], "C1": [20, 10, 10, 10, 20]}),
    ("both.reassignment", {"C0": [1340736, 883708, 1045788, 229922, 2985770],
                           "C1": [37008312, 34790002, 40611114, 39646183, 40808314]}),
    ("both.shutdown_margin", {
        "receipt": {"C0": [193520, 91581, 101138, 114808, 198167], "C1": [74534, 55547, 19649, 273695, 78182]},
        "process_end": {"C0": [190296, -33507, 415486, 377337, -101787], "C1": [344387, 193229, -248719, 150317, 389560]},
        "outcome": {"C0": ["ok"] * 5, "C1": ["ok"] * 5}}),
    ("both.consumer_errors", {"C0": [[0, 0]] * 5, "C1": [[0, 0]] * 5}),
    ("both.partition_events", {
        "C0": {"subject": {"assigned": 0, "revoked": 1, "lost": 0}, "witness": {"assigned": 1, "revoked": 2, "lost": 0},
               "commits_after_stop": [14, 15, 15, 15, 15]},
        "C1": {"subject": {"assigned": 0, "revoked": 0, "lost": 0}, "witness": {"assigned": 1, "revoked": 2, "lost": 0},
               "commits_after_stop": [0, 0, 0, 0, 0]}}),
    ("verdict", "confirmed"),
]
PROCESSED_AGAIN = {"C0": [0, 0, 0, 0, 0], "C1": [1, 1, 0, 1, 2]}

# ----------------------------------------------------------------------------------------------
# Published text of the report, as the plan gives it (sections 4.4, 4.6 and 4.7). Fields in braces are filled from the data.

TITLE = (
    "# C18: with Close the other member took over {c0t} s after the stop and processed nothing twice; "
    "with Dispose only it took over {c1t} s after and processed {again} messages again; "
    "in both, some messages were marked done without being processed"
)

SUMMARY = (
    "In run 46239450604 on Event Hubs Premium, a consumer in a two-member group was stopped by deleting its pod "
    "60 s after the start line, and the other member took over its partitions {c0t} s after the stop when the "
    "stopped consumer called `Close`, and {c1t} s after when it called only `Dispose`, in five repeats each. "
    "All four predictions held, so the proposed verdict is `confirmed`: `Close` handed over before the session "
    "timeout and committed its final offsets, and `Dispose` waited for the session timeout and left {again} "
    "processed messages to be processed again. Separately, {cnp0} messages under `Close` and {cnp1} under "
    "`Dispose` were marked done without being processed, which does not change the verdict; the workload is synthetic."
)

VERDICT_LINE = "Proposed verdict: `confirmed`."

PLAIN_WORDS = [
    (
        "**What was tested.** Two consumers share a group. The subject's pod is deleted 60 s after the start line, "
        "which sends it SIGTERM with the chart's 30 s grace. It finishes the message in progress and shuts down. "
        "In the first setting (C0) it calls `Close`, which commits its offsets and tells the group it is leaving. "
        "In the second (C1) it calls only `Dispose`, which does neither, so the group waits for the session timeout "
        'of 30000 ms to remove it. "Marked done" means the group\'s committed offset for a partition has moved past a '
        "message, so no member will read it again."
    ),
    (
        "**What was measured.** With `Close`, the other member held the subject's partitions {c0t} s after the stop, "
        "and no message was processed twice. With `Dispose` only, it held them {c1t} s after the stop, and {again} "
        "messages were processed again over the five repeats. In each repeat the subject wrote its shutdown receipt "
        "{receipt} s after the stop and its process ended {process_end} s after, against the 30 s grace. "
        "Each repeat sent 600 synthetic messages over 150 s."
    ),
    (
        "**Messages marked done without being processed.** {cnp0} such messages under `Close` and {cnp1} under "
        "`Dispose` were traced message by message to the partition they were on, what the subject last processed and "
        "committed there, and where the other member started. {label_sentence}"
    ),
    (
        "**What the verdict means and does not mean.** The 27 s and 45 s bounds come from the session timeout, the "
        "heartbeat interval and a 15 s rebalance allowance; the allowance is a policy value chosen before the run, "
        "not a measurement. The result shows how `Close` and `Dispose` hand over partitions on Event Hubs in this "
        "setup. It does not test a grace period shorter than the shutdown, so it does not show what happens when "
        "SIGKILL arrives before `Close` returns."
    ),
]
ALL_A_SENTENCE = (
    "Every one fits the same pattern: the partition had no committed offset when it changed hands, and the other "
    "member's first message there came after them. That it started at the partition's end because of "
    "`auto.offset.reset` `latest` is inferred from the client's documented reset rule; the run does not record the reset."
)
MIXED_PARTS = {
    "A": "{n} were on a partition with no committed offset when it changed hands, with the other member's first message there after them",
    "B": "{n} had a commit pass them although the subject never processed them",
    "neither": "{n} fit neither",
}
SEE_TABLE = " See the table below."

WHAT_TESTED_NOTE = "The workload is synthetic and its load lasts 150 s, the same as C01's."
STOP_LABEL = "Stop point (from the expected outcome):"
WINDOW_LABEL = "Window policy (from the expected outcome):"
RESULTS_SENTENCE = (
    "Takeover is the verifier's `reassignment`, from the subject's `stop_observed` row to the witness's first assignment "
    "that holds the subject's partitions. The process-end margin compares two clocks at one-second precision, so a "
    "small negative value is expected."
)
HYPOTHESES = [
    "- H1, Close hands over before the session timeout (C0): holds. All five takeovers, {c0t} s, are below 27 s.",
    "- H3, Close commits final offsets (C0): holds. No message was processed twice in any repeat.",
    "- H2, Dispose waits for the session timeout (C1): holds. All five takeovers, {c1t} s, are in the window from 27 s up to but not including 45 s.",
    "- H4, Dispose skips the final commit (C1): holds. {again} messages were processed again over the five repeats.",
    "- Early removal, a finding on its own line: none. No takeover under Dispose came before 27 s.",
    "- Committed, never processed, a finding on its own line: present in both configurations ([6, 0, 0, 0, 0] under Close, "
    '[20, 10, 10, 10, 20] under Dispose). See "Messages marked done without being processed".',
]
SMOKE_SENTENCE = "The C18 smoke measured an idle member only; the margins here are the first measurement with a message in flight."
BROKER_SENTENCE = (
    "Broker connection counts are the load generator producer's only, and are lower bounds, as each repeat's "
    "`broker_count.lower_bound` records."
)
EXTRACT_SENTENCE = (
    "The attribution rows were copied from the run's evidence archive by the C18 attribution extract workflow, each "
    "object checked against the archive manifest's SHA-256."
)
NODE_SENTENCE = (
    "Both consumers of every repeat ran on the same `workload` node; every subject and witness container exited with code 0."
)
MUTATION_SENTENCE = (
    "The mutation relevance check from that commit to the run head `0f16553f64a0a636e0699c58c06b9f7f941dc2d4` reports "
    '`not_applicable`, so no mutation input changed in between (docs/agents/factory.md "Evidence pack").'
)
NOT_TESTED = [
    "- A grace period shorter than the shutdown (K-03): not tested; only the margin is measured.",
    "- A shell-form `ENTRYPOINT` image (K-02): not tested.",
    "- Producer flush on shutdown (K-04): not tested.",
    "- Shutdown commit with auto-commit off (K-56): not tested.",
    "- The lost half of K-28: not tested; no configuration loses its partitions while still running.",
]
MECHANISM_B_SENTENCE = (
    "Mechanism B's stated cause, `enable.auto.offset.store` at its default, did not apply: both members ran it `false` "
    "(`BaselineSettingsCatalog.cs` line 183)."
)
LABEL_RULE = (
    "Each message that was never processed is labelled by this rule, tested in order. `B`: the subject's last "
    "successful commit on the partition before the handover passed the message, so a commit moved past a message the "
    "subject never processed. `A`: the partition had a handover, neither member had a successful commit on it before "
    "the handover, and the other member's first message on it after the handover came after this one or never came. "
    "`neither`: every other case. A committed offset is the next offset to read, because the worker stores "
    "`result.Offset + 1` (Confluent.Kafka v2.16.0 `src/Confluent.Kafka/Consumer.cs` lines 470 to 478), and the offset "
    'store holds "the next offset to (auto-)commit" (librdkafka v2.16.0 `CONFIGURATION.md` line 140). The handover is '
    "the other member's first `assigned` row for the partition after the subject's `stop_observed` row. "
    "Commit entries with a negative offset, such as -1001, do not count; only offsets of 0 or more do."
)
GUIDANCE_1 = (
    "**`enable.auto.offset.store`.** Microsoft's [Apache Kafka client configurations for Azure Event Hubs]"
    "(https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations) (read 2026-11-29) does not "
    "mention it. The page says: \"If a configuration isn't listed here, use the Kafka client default value.\" The "
    "librdkafka v2.16.0 default is `true` (\"Automatically store offset of last message provided to application\", "
    "`CONFIGURATION.md` line 140). C18 ran `false` on both members, set explicitly in this repository "
    "(`src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` line 183, ADR-005), which differs from that default."
)
GUIDANCE_2 = (
    "**`auto.offset.reset`.** The same page names it only in its troubleshooting table, row \"Unexpected offset "
    "reset\": \"Ensure `auto.offset.reset` is configured appropriately; increase retention or process data before "
    "offsets expire.\" It recommends no value. [Migrate to Azure Event Hubs for Apache Kafka]"
    "(https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-migration-guide) (read 2026-11-29), step 4, "
    "says \"Configure `auto.offset.reset` based on your needs\" and lists `earliest` and `latest` without "
    "recommending either. The librdkafka v2.16.0 default is `largest`, for which `latest` is an alias "
    "(`CONFIGURATION.md` line 206). C18 ran `latest` on both members, set explicitly in this repository to the "
    "default's alias (`BaselineSettingsCatalog.cs` line 185)."
)
GUIDANCE_QUOTE_1 = "If a configuration isn't listed here, use the Kafka client default value."
GUIDANCE_QUOTE_2 = ("Ensure `auto.offset.reset` is configured appropriately; increase retention or process data before "
                    "offsets expire.")
CLASSIFICATION = {
    "A": (
        "The messages labelled A are against a client default that Microsoft's page does not name, although its general "
        "rule is to keep unlisted settings at their defaults. Inferred, not measured: with no committed offset on the "
        "partition, `auto.offset.reset` `latest` started the other member at its end (librdkafka v2.16.0 "
        "`CONFIGURATION.md` line 206); the run records where the other member's first message was, not the reset."
    ),
    "B": (
        "The messages labelled B are not explained by either setting: `enable.auto.offset.store` ran `false`, so the "
        "worker stored an offset only after processing, and `auto.offset.reset` applies only to a partition with no "
        "committed offset. The run does not show their cause."
    ),
    "neither": "The messages labelled neither fit neither mechanism. The run does not show their cause.",
}
README_ROW = (
    "| C18 | Graceful shutdown | With `Close` the other member took over {c0t} s after a SIGTERM stop and processed "
    "nothing twice; with `Dispose` only it took over {c1t} s after, once the session timeout had removed the stopped "
    "member, and {again} messages were processed again. Separately, {cnp0} messages under `Close` and {cnp1} under "
    "`Dispose` were marked done without being processed; {readme_attribution}. Synthetic workload. | confirmed | "
    "[Report](results/C18/2026-11-29.md) |"
)
README_ALL_A = (
    "each was on a partition with no committed offset when it changed hands, and the other member started after it, "
    "inferred to be `auto.offset.reset` `latest`, the client default"
)
LABELS = ("A", "B", "neither")
VERIFIER_TERMS = ("committed_never_processed", "reassignment", "complete_valid", "H1", "processed_again")
BLOB = f"{REPO}/blob/{BASE}/"
BLOB_HEAD = f"{REPO}/blob/{HEAD}/"


class Fail(Exception):
    def __init__(self, code, message):
        super().__init__(f"FAIL {code}: {message}")
        self.code = code
        self.text = message


def fail(code, message):
    raise Fail(code, message)


def expect(condition, code, message):
    if not condition:
        fail(code, message)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


class Ctx:
    pass


# ----------------------------------------------------------------------------------------------
# Loading


def read_inputs(directory):
    raw = {}
    for key, (name, _pin) in INPUT_FILES.items():
        path = pathlib.Path(directory) / name
        if not path.is_file():
            fail("G1", f"missing input file {name}")
        raw[key] = path.read_bytes()
    return raw


def open_zip(data, key):
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        fail("G1", f"{key} is not a ZIP file")
    return {name: archive.read(name) for name in archive.namelist() if not name.endswith("/")}


def new_context(raw):
    ctx = Ctx()
    ctx.raw = raw
    ctx.members = {key: open_zip(raw[key], key) for key in ZIP_KEYS}
    ctx.working_expected = (ROOT / EXPECTED_PATH).read_bytes()
    ctx.working_scenario = (ROOT / SCENARIO_PATH).read_bytes()
    return ctx


def check_g1(ctx):
    for key, (name, pin) in INPUT_FILES.items():
        expect(sha256(ctx.raw[key]) == pin, "G1", f"{name} differs from its pinned SHA-256")
    for (key, member), pin in MEMBER_PINS.items():
        expect(member in ctx.members[key], "G1", f"{key} has no member {member}")
        expect(sha256(ctx.members[key][member]) == pin, "G1", f"member {member} of {key} differs from its pin")
    expect(sha256(ctx.working_expected) == EXPECTED_SHA, "G1", f"{EXPECTED_PATH} in the working tree differs from its pin")
    expect(sha256(ctx.working_scenario) == SCENARIO_SHA, "G1", f"{SCENARIO_PATH} in the working tree differs from its pin")


def strict_json(data, label):
    def no_constant(name):
        raise ValueError(name)

    try:
        return json.loads(data.decode("utf-8"), parse_constant=no_constant)
    except (ValueError, UnicodeDecodeError) as error:
        fail("G1", f"{label} is not strict JSON: {error}")


def stop_dir(phase, repeat, role):
    return f"{RUN_ID}-{phase.lower()}-r{repeat}-consumer-{role}"


def pods_members(ctx, phase):
    return ctx.members["c0pods" if phase == "C0" else "c1pods"]


def pod_member(ctx, phase, repeat, role, name):
    members = pods_members(ctx, phase)
    path = f"{stop_dir(phase, repeat, role)}/{name}"
    expect(path in members, "G1", f"the {phase} pods artifact has no member {path}")
    return path, strict_json(members[path], path)


def parse(ctx):
    pick = lambda phase, a, b: ctx.members[("c0" if phase == "C0" else "c1") + a][b]
    ctx.cand = {p: strict_json(pick(p, "cand", "candidate.json"), f"{p} candidate") for p in CONFIGS}
    ctx.receipt = {p: strict_json(pick(p, "arch", "archive-receipt.json"), f"{p} archive receipt") for p in CONFIGS}
    ctx.manifest = {p: strict_json(pick(p, "arch", "archive-manifest.json"), f"{p} archive manifest") for p in CONFIGS}
    ctx.summary = strict_json(ctx.members["c5"]["summary.json"], "C5 summary")
    ctx.extract_rows = strict_json(ctx.members["extract"]["c18-attribution-rows.json"], "extract rows")
    ctx.extract_receipt = strict_json(ctx.members["extract"]["extract-receipt.json"], "extract receipt")
    ctx.expected_yaml = yaml.safe_load(ctx.working_expected.decode("utf-8"))
    ctx.stop = {}
    ctx.stop_members = {}
    ctx.pods_stop = {}
    ctx.witness_pods = {}
    for phase in CONFIGS:
        for repeat in REPEATS:
            path, data = pod_member(ctx, phase, repeat, "subject", "pod-stop.json")
            ctx.stop[(phase, repeat)] = data
            ctx.stop_members[(phase, repeat)] = (path,)
            path2, data2 = pod_member(ctx, phase, repeat, "subject", "pods.stop.json")
            ctx.pods_stop[(phase, repeat)] = data2
            path3, data3 = pod_member(ctx, phase, repeat, "witness", "pods.json")
            ctx.witness_pods[(phase, repeat)] = data3
            ctx.stop_members[(phase, repeat)] = (path, path2, path3)


def valid(r):
    return r.get("status") == "complete_valid" and r["consumer"].get("status") == "complete_valid"


def check_g2(ctx):
    for phase in CONFIGS:
        c = ctx.cand[phase]
        expect(c.get("scenario_id") == "C18" and c.get("configuration_id") == phase and c.get("phase") == phase
               and c.get("run_id") == RUN_ID, "G2", f"{phase} candidate identity")
        expect(c.get("source_commit") == HEAD and c.get("synthetic") is True, "G2", f"{phase} candidate source commit or synthetic flag")
        expect(c.get("status") == "complete_valid" and c.get("reasons") == [], "G2", f"{phase} candidate status or reasons")
        consumer = c.get("consumer", {})
        expect(consumer.get("status") == "complete_valid" and consumer.get("reasons") == [], "G2", f"{phase} root consumer status or reasons")
        repeats = c.get("repeats")
        expect(isinstance(repeats, list) and [r.get("repeat") for r in repeats] == REPEATS, "G2", f"{phase} repeats are not 1 to 5")
        for r in repeats:
            expect(r.get("status") == "complete_valid" and r.get("reasons") == [], "G2", f"{phase} repeat {r.get('repeat')} status or reasons")
            expect(r["consumer"].get("status") == "complete_valid" and r["consumer"].get("reasons") == [], "G2",
                   f"{phase} repeat {r['repeat']} consumer status or reasons")
    expect(ctx.cand["C0"]["versions"] == ctx.cand["C1"]["versions"], "G2", "the two candidates' versions differ")


def micro(ctx, phase):
    return [r["consumer"]["reassignment"]["microseconds"] for r in ctx.cand[phase]["repeats"]]


def recompute(ctx):
    """Each rule of the expected outcome, from the candidates, as written there (plan section 4.2). Returns values in PINNED order."""
    reps = {p: ctx.cand[p]["repeats"] for p in CONFIGS}
    all_valid = {p: len(reps[p]) == 5 and all(valid(r) for r in reps[p]) for p in CONFIGS}
    counted = {p: [r for r in reps[p] if valid(r) and r["consumer"]["reassignment"]["microseconds"] is not None] for p in CONFIGS}
    all_counted = {p: len(reps[p]) == 5 and len(counted[p]) == 5 for p in CONFIGS}
    again = {p: [r["consumer"]["counts"]["processed_again"] for r in reps[p]] for p in CONFIGS}

    def verdict_of(holds, contradicted):
        return "holds" if holds else "contradicted" if contradicted else "inconclusive"

    m0, m1 = micro(ctx, "C0"), micro(ctx, "C1")
    h1 = verdict_of(all_counted["C0"] and all(v < LOWER for v in m0), all_counted["C0"] and any(v >= LOWER for v in m0))
    h3 = verdict_of(all_valid["C0"] and all(v == 0 for v in again["C0"]), all_valid["C0"] and any(v >= 1 for v in again["C0"]))
    h2 = verdict_of(all_counted["C1"] and all(LOWER <= v < UPPER for v in m1), all_counted["C1"] and any(v >= UPPER for v in m1))
    early = [r["repeat"] for r in counted["C1"] if r["consumer"]["reassignment"]["microseconds"] < LOWER]
    h4 = verdict_of(all_valid["C1"] and sum(again["C1"]) >= 1, all_valid["C1"] and all(v == 0 for v in again["C1"]))
    cnp = {p: [r["consumer"]["counts"]["committed_never_processed"] for r in reps[p]] for p in CONFIGS}
    cnp_finding = any(v >= 1 for p in CONFIGS for r in counted[p] for v in [r["consumer"]["counts"]["committed_never_processed"]])
    margin = {
        "receipt": {p: [r["consumer"]["shutdown_margin"]["receipt_microseconds"] for r in reps[p]] for p in CONFIGS},
        "process_end": {p: [r["consumer"]["shutdown_margin"]["process_end_microseconds"] for r in reps[p]] for p in CONFIGS},
        "outcome": {p: [r["consumer"]["shutdown_margin"]["shutdown_outcome"] for r in reps[p]] for p in CONFIGS},
    }
    errors = {p: [[r["consumer"]["consumer_errors"]["subject"], r["consumer"]["consumer_errors"]["witness"]] for r in reps[p]] for p in CONFIGS}

    def events(p):
        first = reps[p][0]["consumer"]["partition_events"]
        same = all(r["consumer"]["partition_events"] == first for r in reps[p])
        return {"subject": first["subject"] if same else None, "witness": first["witness"] if same else None,
                "commits_after_stop": [r["consumer"]["subject_commit_entries_after_stop"] for r in reps[p]]}

    verdict = ("confirmed" if (h1, h2, h3, h4) == ("holds",) * 4
               else "contradicted" if "contradicted" in (h1, h2, h3, h4) else "no_verdict")
    return [h1, h3, h2, early or None, h4,
            cnp if cnp_finding else None, {"C0": m0, "C1": m1}, margin, errors, {"C0": events("C0"), "C1": events("C1")}, verdict]


def pod_facts(pods):
    items = pods.get("items", [])
    nodes = {i["spec"].get("nodeName") for i in items}
    codes = []
    for i in items:
        for status in i.get("status", {}).get("containerStatuses", []):
            if status.get("name") == "enrichment-consumer":
                terminated = status.get("state", {}).get("terminated")
                codes.append(terminated.get("exitCode") if terminated else None)
    return items, nodes, codes


def check_preconditions(ctx):
    """The four preconditions of plan section 4.2; returns the number of the first that fails, or 0."""
    all_repeats = [(p, r) for p in CONFIGS for r in ctx.cand[p]["repeats"]]
    for _p, r in all_repeats:
        consumer = r["consumer"]
        o = consumer["offset_read"]
        if not (consumer["kill_count"] is None and consumer["reassignment"]["unavailable_reason"] is None
                and o["outcome"] == "success" and len(o["offsets"]) == 32
                and all(e["offset"] >= 0 and e["error_code"] == 0 for e in o["offsets"])):
            return 1
    for _p, r in all_repeats:
        c = r["consumer"]["counts"]
        if not (c["processed_once"] + c["processed_again"] + c["committed_never_processed"] == r["counts"]["ok"] == 600
                and c["processed_again_extra_rows"] == c["processed_again"]):
            return 2
    for p, r in all_repeats:
        n = r["repeat"]
        stop = ctx.stop[(p, n)]
        s_items, s_nodes, s_codes = pod_facts(ctx.pods_stop[(p, n)])
        w_items, w_nodes, w_codes = pod_facts(ctx.witness_pods[(p, n)])
        if not (stop.get("delete_exit_code") == 0 and stop.get("deletion_grace_period_seconds") == 30
                and stop.get("terminated", {}).get("exit_code") == 0
                and len(s_items) == 1 and len(w_items) == 1 and s_codes == [0] and w_codes == [0]
                and len(w_nodes) == 1 and None not in w_nodes and stop.get("node") in w_nodes):
            return 3
    for p in CONFIGS:
        m = ctx.manifest[p]
        if not (m.get("archive_complete") is True and all(o.get("gap_code") is None for o in m["objects"])):
            return 4
    return 0


def fmt_rule(value):
    return json.dumps(value) if not isinstance(value, str) else value


def check_g3(ctx):
    got = recompute(ctx)
    for (rule, pinned), computed in zip(PINNED, got):
        if computed != pinned:
            if rule.endswith("early_removal"):
                fail("G3", f"{rule} " + ("no finding" if computed is None else f"finding at repeats {computed}") + ", expected no finding")
            if isinstance(pinned, str) or pinned is None:
                fail("G3", f"{rule} {computed}, expected {pinned}")
            fail("G3", f"{rule}")
    number = check_preconditions(ctx)
    if number:
        fail("G3", f"precondition {number}")


def check_g4(ctx):
    for phase in CONFIGS:
        c = ctx.cand[phase]
        for key in c["counts"]:
            expect(c["counts"][key] == sum(r["counts"][key] for r in c["repeats"]), "G4", f"{phase} root counts.{key} is not the sum over repeats")
        for key in c["consumer"]["counts"]:
            expect(c["consumer"]["counts"][key] == sum(r["consumer"]["counts"][key] for r in c["repeats"]), "G4",
                   f"{phase} root consumer.counts.{key} is not the sum over repeats")


def check_g5(ctx):
    for phase in CONFIGS:
        rc = ctx.receipt[phase]
        manifest_pin = MEMBER_PINS[("c0arch" if phase == "C0" else "c1arch", "archive-manifest.json")]
        ident = rc.get("identity", {})
        expect(rc.get("archive_complete") is True and rc.get("gaps") == [] and rc.get("kind") == "run_evidence_archive_receipt",
               "G5", f"{phase} archive receipt is not complete with no gaps")
        expect(ident.get("github_run_id") == str(RUN_ID_NUM) and ident.get("github_run_attempt") == 1 and ident.get("phase") == phase
               and ident.get("run_id") == RUN_ID and ident.get("source_commit") == HEAD, "G5", f"{phase} archive receipt identity")
        expect(rc.get("manifest", {}).get("sha256") == manifest_pin, "G5", f"{phase} receipt manifest hash differs from the manifest member")


def check_g6(ctx):
    rc, rows = ctx.extract_receipt, ctx.extract_rows
    expect(rc.get("kind") == "c18_attribution_extract_receipt" and rc.get("source_run_id") == str(RUN_ID_NUM), "G6", "extract receipt kind or source run")
    expect(rc.get("github_run_id") == str(EXTRACT_RUN), "G6", "extract receipt github_run_id")
    pins = {p: MEMBER_PINS[("c0arch" if p == "C0" else "c1arch", "archive-manifest.json")] for p in CONFIGS}
    expect(sorted((m.get("phase"), m.get("sha256")) for m in rc.get("manifests", [])) == sorted(pins.items()), "G6",
           "extract receipt manifest hashes differ from the pinned manifests")
    wanted = [(p, n, role) for p, n in ATTRIBUTION_REPEATS for role in EXTRACT_ROLES]
    got = [(o.get("phase"), o.get("repeat"), o.get("role")) for o in rc.get("objects", [])]
    expect(sorted(got, key=str) == sorted(wanted, key=str), "G6", "extract receipt objects are not exactly the 18 objects")
    for o in rc["objects"]:
        entries = [e for e in ctx.manifest[o["phase"]]["objects"] if e.get("destination_name") == o["destination_name"]]
        expect(len(entries) == 1 and entries[0]["bytes"] == o["bytes"] and entries[0]["sha256"] == o["sha256"], "G6",
               f"extract object {o['phase']} r{o['repeat']} {o['role']} differs from the manifest")
    expect(rows.get("kind") == "c18_attribution_rows" and rows.get("run_id") == RUN_ID, "G6", "extract rows kind or run_id")
    expect([(e.get("phase"), e.get("repeat")) for e in rows.get("repeats", [])] == ATTRIBUTION_REPEATS, "G6",
           "extract rows are not exactly the six repeats")


def check_g10(ctx):
    s = ctx.summary
    expect(s.get("measurement_complete") is True and s.get("break_passed") is True, "G10", "mutation summary measurement_complete or break_passed")
    expect(s.get("commit") == MUTATION_COMMIT, "G10", "mutation summary commit differs from the accepted run's commit")


def check_g8(md, row):
    expect(md.isascii() and row.isascii(), "G8", "the rendered report or README row has a byte outside ASCII")


# ----------------------------------------------------------------------------------------------
# Attribution (plan section 4.3)


def attribute(partitions, subject, witness):
    """Returns the per-message labels as a list of dicts, one per never-processed (partition, offset)."""
    processed = {(r["partition"], r["offset"]) for member in (subject, witness) for r in member if r["kind"] == "processed"}
    stops = [r["event_utc"] for r in subject if r["kind"] == "stop_observed"]
    stop = stops[0] if stops else None

    def handover(p):
        if stop is None:
            return None
        times = sorted(r["event_utc"] for r in witness if r["kind"] == "partition_event" and r["event"] == "assigned"
                       and r["event_utc"] > stop and p in r["partitions"])
        return times[0] if times else None

    def commit_max(member, p, before):
        best = None
        for r in member:
            if r["kind"] != "commit" or r["error_code"] != 0:
                continue
            if before is not None and not r["event_utc"] < before:
                continue
            for e in r["offsets"]:
                if e["partition"] == p and e["error_code"] == 0 and e["offset"] >= 0:
                    best = e["offset"] if best is None else max(best, e["offset"])
        return best

    out = []
    for part in partitions:
        p = part["partition"]
        h = handover(p)
        s_last = max((o for (q, o) in processed if q == p and any(r["kind"] == "processed" and r["partition"] == p and r["offset"] == o
                                                                      for r in subject)), default=None)
        c_sub = commit_max(subject, p, h)
        c_wit = commit_max(witness, p, h) if h is not None else None
        w_first = min((r["offset"] for r in witness if r["kind"] == "processed" and r["partition"] == p
                       and h is not None and r["processing_started_utc"] >= h), default=None)
        for o in range(part["start"], part["end"]):
            if (p, o) in processed:
                continue
            if c_sub is not None and c_sub > o:
                label = "B"
            elif h is not None and c_sub is None and c_wit is None and (w_first is None or w_first > o):
                label = "A"
            else:
                label = "neither"
            out.append({"partition": p, "offset": o, "label": label, "subject_last_processed": s_last,
                        "subject_committed_before_handover": c_sub, "witness_committed_before_handover": c_wit,
                        "witness_first_after_handover": w_first, "handover_utc": h})
    return out


def group_entries(messages):
    """One entry per partition and label, in partition order."""
    entries = []
    for p in sorted({m["partition"] for m in messages}):
        for label in LABELS:
            group = [m for m in messages if m["partition"] == p and m["label"] == label]
            if not group:
                continue
            first = group[0]
            entries.append({
                "partition": p,
                "never_processed_offsets": {"first": min(m["offset"] for m in group), "last": max(m["offset"] for m in group), "count": len(group)},
                "subject_last_processed": first["subject_last_processed"],
                "subject_committed_before_handover": first["subject_committed_before_handover"],
                "witness_committed_before_handover": first["witness_committed_before_handover"],
                "witness_first_after_handover": first["witness_first_after_handover"],
                "handover_utc": first["handover_utc"],
                "label": label,
            })
    return entries


def compute_attribution(ctx):
    ctx.attr = []
    for entry in ctx.extract_rows["repeats"]:
        phase, repeat = entry["phase"], entry["repeat"]
        messages = attribute(entry["partitions"], entry["subject"], entry["witness"])
        cnp = ctx.cand[phase]["repeats"][repeat - 1]["consumer"]["counts"]["committed_never_processed"]
        expect(len(messages) == cnp, "G11", f"{phase} repeat {repeat}: the never-processed set has {len(messages)} messages, the candidate {cnp}")
        expect(all(m["label"] in LABELS for m in messages), "G11", f"{phase} repeat {repeat}: a message has no label")
        for e in group_entries(messages):
            ctx.attr.append({"phase": phase, "repeat": repeat, **e})
    ctx.label_counts = {p: {l: sum(e["never_processed_offsets"]["count"] for e in ctx.attr if e["phase"] == p and e["label"] == l)
                            for l in LABELS} for p in CONFIGS}
    ctx.label_totals = {l: sum(ctx.label_counts[p][l] for p in CONFIGS) for l in LABELS}


# ----------------------------------------------------------------------------------------------
# Derived values and rendering


def seconds(values):
    return [v / 1e6 for v in values]


def rng(values, fmt=".3f"):
    values = seconds(values)
    return f"{format(min(values), fmt)} to {format(max(values), fmt)}"


def derived(ctx):
    cnp0 = sum(r["consumer"]["counts"]["committed_never_processed"] for r in ctx.cand["C0"]["repeats"])
    cnp1 = sum(r["consumer"]["counts"]["committed_never_processed"] for r in ctx.cand["C1"]["repeats"])
    again = sum(r["consumer"]["counts"]["processed_again"] for r in ctx.cand["C1"]["repeats"])

    def margin(key):
        return [r["consumer"]["shutdown_margin"][key] for p in CONFIGS for r in ctx.cand[p]["repeats"]]

    totals = ctx.label_totals
    a, b, n = totals["A"], totals["B"], totals["neither"]
    if a and not b and not n:
        label_sentence = ALL_A_SENTENCE
        readme_attribution = README_ALL_A
    else:
        parts = [MIXED_PARTS[l].format(n=totals[l]) for l in LABELS if totals[l]]
        label_sentence = (parts[0] if len(parts) == 1 else "; ".join(parts[:-1]) + "; and " + parts[-1]) + "." + SEE_TABLE
        readme_parts = []
        if a:
            readme_parts.append(f"{a} were on a partition with no committed offset when it changed hands")
        if b + n:
            readme_parts.append(f"{b + n} have no cause the run shows")
        readme_attribution = ", and ".join(readme_parts)
    return {
        "c0t": rng(micro(ctx, "C0")), "c1t": rng(micro(ctx, "C1")), "again": again, "cnp0": cnp0, "cnp1": cnp1,
        "receipt": rng(margin("receipt_microseconds")), "process_end": rng(margin("process_end_microseconds")),
        "label_sentence": label_sentence, "readme_attribution": readme_attribution,
    }


def fill(template, values):
    return template.format(**values)


def plain_paragraphs(values):
    return [fill(p, values) for p in PLAIN_WORDS]


def classification_sentences(ctx):
    return [(l, ctx.label_totals[l], CLASSIFICATION[l]) for l in LABELS if ctx.label_totals[l]]


def table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
    return "\n".join(lines)


def render_row(ctx):
    return fill(README_ROW, derived(ctx))


def sec(value):
    return format(value / 1e6, ".3f")


def results_table(ctx, phase):
    rows = []
    for r in ctx.cand[phase]["repeats"]:
        c, m = r["consumer"]["counts"], r["consumer"]["shutdown_margin"]
        rows.append([r["repeat"], r["status"], sec(r["consumer"]["reassignment"]["microseconds"]), c["processed_again"],
                     c["committed_never_processed"], m["shutdown_outcome"], sec(m["receipt_microseconds"]),
                     sec(m["process_end_microseconds"]), r["consumer"]["subject_commit_entries_after_stop"]])
    return table(["Repeat", "Status", "Takeover (s)", "Processed again", "Committed, never processed", "Shutdown outcome",
                  "Receipt margin (s)", "Process end margin (s)", "Subject commits after stop"], rows)


def none_text(value):
    return "none" if value is None else value


def attribution_table(ctx):
    rows = []
    for e in ctx.attr:
        o = e["never_processed_offsets"]
        offsets = str(o["first"]) if o["first"] == o["last"] else f"{o['first']} to {o['last']}"
        rows.append([e["phase"], e["repeat"], e["partition"], offsets, o["count"], none_text(e["subject_last_processed"]),
                     none_text(e["subject_committed_before_handover"]), none_text(e["witness_committed_before_handover"]),
                     none_text(e["witness_first_after_handover"]), none_text(e["handover_utc"]), e["label"]])
    return table(["Configuration", "Repeat", "Partition", "Offsets", "Count", "Subject last processed", "Subject committed before handover",
                  "Other member committed before handover", "Other member first after handover", "Handover (UTC)", "Label"], rows)


def render_md(ctx, document):
    publication = document["publication"]
    cands = ctx.cand
    values = derived(ctx)
    out = [fill(TITLE, values), "", fill(SUMMARY, values), "", VERDICT_LINE, "", "## In plain words", ""]
    for paragraph in plain_paragraphs(values):
        out += [paragraph, ""]
        if paragraph.startswith("**Messages marked done"):
            for label, count, sentence in classification_sentences(ctx):
                out += [f"Messages labelled {label}: {count}.", "", sentence, ""]

    out += ["## What was tested", "", STOP_LABEL, "", "> " + publication["stop_point"], "", WINDOW_LABEL, "",
            "> " + publication["window_policy"], "", WHAT_TESTED_NOTE, ""]

    out += ["## Results by repeat", "", "**C0, Close**", "", results_table(ctx, "C0"), "",
            "**C1, Dispose only**", "", results_table(ctx, "C1"), "", RESULTS_SENTENCE, ""]

    out += ["## Hypotheses", ""] + [fill(h, values) for h in HYPOTHESES] + [""]

    out += ["## Messages marked done without being processed", "", attribution_table(ctx), "",
            "Totals by label, Close (C0): " + ", ".join(f"{l} {ctx.label_counts['C0'][l]}" for l in LABELS)
            + "; Dispose only (C1): " + ", ".join(f"{l} {ctx.label_counts['C1'][l]}" for l in LABELS)
            + "; both: " + ", ".join(f"{l} {ctx.label_totals[l]}" for l in LABELS) + ".", "",
            LABEL_RULE, "", GUIDANCE_1, "", GUIDANCE_2, ""]
    for label, count, sentence in classification_sentences(ctx):
        out += [f"Messages labelled {label}: {count}.", "", sentence, ""]
    out += [MECHANISM_B_SENTENCE, ""]
    out = [x for i, x in enumerate(out) if not (x == "" and i and out[i - 1] == "")]

    out += ["## Shutdown and partition events", ""]
    rows = []
    for phase in CONFIGS:
        for r in cands[phase]["repeats"]:
            c, e = r["consumer"], r["consumer"]["partition_events"]
            s, w = e["subject"], e["witness"]
            rows.append([phase, r["repeat"], sec(c["shutdown_margin"]["receipt_microseconds"]), sec(c["shutdown_margin"]["process_end_microseconds"]),
                         30, c["consumer_errors"]["subject"], c["consumer_errors"]["witness"],
                         f"{s['assigned']}/{s['revoked']}/{s['lost']}", f"{w['assigned']}/{w['revoked']}/{w['lost']}",
                         c["subject_commit_entries_after_stop"]])
    out += [table(["Configuration", "Repeat", "Receipt margin (s)", "Process end margin (s)", "Grace (s)", "Subject consumer errors",
                   "Witness consumer errors", "Subject assigned/revoked/lost", "Witness assigned/revoked/lost",
                   "Subject commit entries after stop"], rows), "", SMOKE_SENTENCE, "",
            "The consumer-error count is 0 for the subject and the witness in every repeat.", "",
            publication["_k28"], ""]

    out += ["## Producer side and broker connections", ""]
    rows = []
    for phase in CONFIGS:
        for r in cands[phase]["repeats"]:
            c, b = r["counts"], r["broker_count"]
            rows.append([phase, r["repeat"], c["ok"], c["loss"], c["phantom"], c["reported_failure"], c["duplicate"], c["reorder"],
                         b["maximum"], b["first_post_drain"]])
    out += [table(["Configuration", "Repeat", "ok", "loss", "phantom", "reported_failure", "duplicate", "reorder",
                   "Broker connections (maximum)", "Broker connections (first after drain)"], rows), "", BROKER_SENTENCE, ""]

    out += ["## Run validity and evidence", ""]
    out += [
        f"- Run [{RUN_ID_NUM}]({RUN_URL}), attempt 1, event `workflow_dispatch`, ref `main`, head `{HEAD}`, created 2026-11-29T07:45:33Z, conclusion `success`.",
        "- Both candidates are `complete_valid` with no reasons.",
    ]
    for phase in CONFIGS:
        rc = ctx.receipt[phase]
        out += [f"- {phase} archive receipt: `archive_complete` true, no gaps, manifest SHA-256 `{rc['manifest']['sha256']}`."]
    out += ["", "Artifacts of the run (each ZIP's SHA-256 is in the JSON `inputs` list):", ""]
    for phase in CONFIGS:
        for kind, artifact_id, name, _key in ARTIFACTS[phase]:
            out += [f"- {phase} {kind}: [{artifact_id}]({RUN_URL}/artifacts/{artifact_id}), `{name}`."]
    out += ["", "Per-repeat stop evidence: the member paths inside each pods artifact.", ""]
    rows = []
    for phase in CONFIGS:
        for repeat in REPEATS:
            a, b, c = ctx.stop_members[(phase, repeat)]
            rows.append([phase, repeat, f"`{a}`", f"`{b}`", f"`{c}`"])
    out += [table(["Phase", "Repeat", "pod-stop.json member", "pods.stop.json member", "Witness pods.json member"], rows), "",
            f"- Extract run [{EXTRACT_RUN}]({REPO}/actions/runs/{EXTRACT_RUN}), artifact [{EXTRACT_ARTIFACT}]"
            f"({REPO}/actions/runs/{EXTRACT_RUN}/artifacts/{EXTRACT_ARTIFACT}), `{EXTRACT_ARTIFACT_NAME}`, ZIP SHA-256 "
            f"`{INPUT_FILES['extract'][1]}`; its two members are in the JSON `inputs` list. It expires {EXTRACT_EXPIRY}.", "",
            EXTRACT_SENTENCE, "", NODE_SENTENCE, "", f"Artifacts expire {ARTIFACT_EXPIRY}.", ""]

    out += ["## Environment and versions", ""]
    v = publication["versions"]
    out += [
        "- Event Hubs namespace SKU Premium, 1 processing unit and region uksouth, from the Terraform plan lines of the job logs: "
        f"`{LOGS['C0'][1]}` log (C0) lines {LOG_LINES['C0'][0]}, {LOG_LINES['C0'][1]} and {LOG_LINES['C0'][2]}; "
        f"`{LOGS['C1'][1]}` log (C1) lines {LOG_LINES['C1'][0]}, {LOG_LINES['C1'][1]} and {LOG_LINES['C1'][2]} "
        "(`sku`, `capacity`, `location`; the lines carry colour escapes and are cited by number, not quoted).",
        "- AKS node size Standard_D4ds_v5 is inferred from `infra/cluster/aks.tf` lines 35, 44 and 51 at the base commit, not captured from the run.",
        f"- Versions: Confluent.Kafka `{v['confluent_kafka']}`, librdkafka `{v['librdkafka']}`, .NET `{v['dotnet']}`, verifier `{v['verifier']}`, workload generator `{v['workload_generator']}`.",
        f"- Source commit: `{HEAD}`.",
    ]
    for phase in CONFIGS:
        t = cands[phase]["timings"]
        out += [f"- {phase}: worker started {t['worker_started_utc']}, judge completed {t['judge_completed_utc']}."]
    out += [""]

    m = publication["mutation_acceptance"]
    out += ["## Mutation acceptance", "",
            f"C5 mutation run [{m['workflow_run_id']}]({REPO}/actions/runs/{m['workflow_run_id']}) on `{m['commit']}` "
            f"reports `measurement_complete` {str(m['measurement_complete']).lower()} and `break_passed` {str(m['break_passed']).lower()} "
            f"(summary SHA-256 `{m['summary_sha256']}`). " + MUTATION_SENTENCE, ""]

    out += ["## Not tested", ""] + NOT_TESTED + [""]
    out += ["## Sources", ""] + sources() + [""]
    return "\n".join(out).rstrip("\n") + "\n"


def sources():
    cfg = "https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md"
    repo_files = [("src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs", "lines 179, 181, 183, 185 and 207 to 214"),
                  ("src/Parchwell.Kafka/Configuration/KafkaSettingDefinition.cs", "line 38"),
                  ("src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs", "lines 79 to 96 and 282 to 289"),
                  ("src/Parchwell.Enrichment/ConsumerProcessing/ConsumerRecordCodec.cs", "lines 49 to 53 and 75 to 106"),
                  ("src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs", "lines 94, 99 to 110 and 118 to 126"),
                  ("infra/cluster/aks.tf", "lines 35, 44 and 51")]
    return [
        f"- Run [{RUN_ID_NUM}]({RUN_URL}), its artifacts and job logs, as listed above and in the JSON `inputs`.",
        f"- Extract run [{EXTRACT_RUN}]({REPO}/actions/runs/{EXTRACT_RUN}) and its artifact {EXTRACT_ARTIFACT}.",
        f"- Scenario definition and expected outcome at the run head: [scenarios/C18/scenario.yaml]({BLOB_HEAD}scenarios/C18/scenario.yaml) "
        f"(SHA-256 `{SCENARIO_SHA}`) and [scenarios/C18/expected.yaml]({BLOB_HEAD}scenarios/C18/expected.yaml) (SHA-256 `{EXPECTED_SHA}`).",
        f"- Requirement sources: [{REPO.split('/')[-1]} issue 613, comment 7254741536]({REPO}/issues/613#issuecomment-7254741536) (attribution), "
        f"[issue 613, comment 7254840798]({REPO}/issues/613#issuecomment-7254840798) (guidance status) and "
        f"[issue 649, comment 7255375561]({REPO}/issues/649#issuecomment-7255375561) (decision).",
        f"- librdkafka v2.16.0 [`CONFIGURATION.md`]({cfg}) lines 138, 139, 140 and 206; Confluent.Kafka v2.16.0 "
        "[`src/Confluent.Kafka/Consumer.cs`](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/Consumer.cs) lines 470 to 478; "
        "and the sources listed in `expected.yaml`: "
        "[IConsumer.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/IConsumer.cs), "
        "[SafeKafkaHandle.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/Impl/SafeKafkaHandle.cs) "
        "and librdkafka [INTRODUCTION.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/INTRODUCTION.md).",
        "- Microsoft, [Apache Kafka client configurations for Azure Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations) "
        "and [Migrate to Azure Event Hubs for Apache Kafka](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-migration-guide), read 2026-11-29.",
        f"- This repository at `{BASE}`: " + "; ".join(f"[`{p.rsplit('/', 1)[-1]}`]({BLOB}{p}) {l}" for p, l in repo_files) + ".",
        f"- C5 mutation run [{MUTATION_RUN}]({REPO}/actions/runs/{MUTATION_RUN}) and its `summary.json`, as in Mutation acceptance.",
        "- Generator and receipt: [make_results.py](../../docs/operations/evidence/issue-649-c18-verdict/make_results.py) and "
        "[receipt.md](../../docs/operations/evidence/issue-649-c18-verdict/receipt.md).",
    ]


def build_publication(ctx):
    cands = ctx.cand
    judged = ctx.expected_yaml
    inputs = []
    for key in ZIP_KEYS:
        if key in ("c5", "extract"):
            continue
        phase = "C0" if key.startswith("c0") else "C1"
        for kind, artifact_id, name, k in ARTIFACTS[phase]:
            if k != key:
                continue
            inputs.append({"name": f"{phase} {kind} artifact ZIP", "source": f"artifact {artifact_id}, {name}", "sha256": INPUT_FILES[key][1]})
            for (mk, member), pin in MEMBER_PINS.items():
                if mk == key:
                    inputs.append({"name": f"{phase} {kind} member {member}", "source": f"member {member} of artifact {artifact_id}", "sha256": pin})
    for phase in CONFIGS:
        job_id, job_key, key = LOGS[phase]
        inputs.append({"name": f"{phase} job log", "source": f"job {job_id} ({job_key})", "sha256": INPUT_FILES[key][1]})
    inputs.append({"name": "mutation summary artifact ZIP", "source": f"artifact {MUTATION_ARTIFACT}, c5-summary-{ctx.summary['run_id']}-{ctx.summary['run_attempt']}",
                   "sha256": MUTATION_ZIP_SHA})
    inputs.append({"name": "mutation summary.json", "source": f"member summary.json of artifact {MUTATION_ARTIFACT}", "sha256": MUTATION_SUMMARY_SHA})
    inputs.append({"name": "attribution extract artifact ZIP", "source": f"artifact {EXTRACT_ARTIFACT}, {EXTRACT_ARTIFACT_NAME}, run {EXTRACT_RUN} attempt 1",
                   "sha256": INPUT_FILES["extract"][1]})
    for (mk, member), pin in MEMBER_PINS.items():
        if mk == "extract":
            inputs.append({"name": f"attribution extract member {member}", "source": f"member {member} of artifact {EXTRACT_ARTIFACT}", "sha256": pin})
    inputs.append({"name": EXPECTED_PATH, "source": f"working tree, equal to {HEAD}; the expected outcome the run was judged against", "sha256": EXPECTED_SHA})
    inputs.append({"name": SCENARIO_PATH, "source": f"working tree, equal to {HEAD}", "sha256": SCENARIO_SHA})

    got = dict(zip([r for r, _ in PINNED], recompute(ctx)))
    assess = judged["assessment_rules"]
    text_must_state = judged["verdict"]["text_must_state"]
    totals = {p: dict(ctx.label_counts[p]) for p in CONFIGS}
    totals["both"] = dict(ctx.label_totals)
    publication = {
        "item": "C18",
        "workload": "synthetic",
        "run": {"workflow_run_id": RUN_ID_NUM, "attempt": 1, "event": "workflow_dispatch", "ref": "main", "head_sha": HEAD,
                "created_at": "2026-11-29T07:45:33Z", "conclusion": "success", "run_id": RUN_ID},
        "expected_outcome": {"path": EXPECTED_PATH, "sha256": EXPECTED_SHA},
        "scenario_definition": {"path": SCENARIO_PATH, "sha256": SCENARIO_SHA},
        "requirement_sources": [
            {"comment_id": 7254741536, "url": f"{REPO}/issues/613#issuecomment-7254741536"},
            {"comment_id": 7254840798, "url": f"{REPO}/issues/613#issuecomment-7254840798"},
            {"comment_id": 7255375561, "url": f"{REPO}/issues/649#issuecomment-7255375561"},
        ],
        "proposed_verdict": got["verdict"],
        "rule": "scenarios/C18/expected.yaml verdict.confirmed_when: H1, H2, H3 and H4 each hold.",
        "stop_point": assess["stop_point"],
        "window_policy": assess["window_policy"],
        "hypotheses": {
            "H1_close_hands_over_before_session_timeout": {"configuration": "C0", "result": got["configurations.C0.H1_close_hands_over_before_session_timeout"],
                                                           "below_microseconds": LOWER},
            "H3_close_commits_final_offsets": {"configuration": "C0", "result": got["configurations.C0.H3_close_commits_final_offsets"]},
            "H2_dispose_waits_for_session_timeout": {"configuration": "C1", "result": got["configurations.C1.H2_dispose_waits_for_session_timeout"],
                                                     "window_microseconds": [LOWER, UPPER]},
            "H4_dispose_skips_final_commit": {"configuration": "C1", "result": got["configurations.C1.H4_dispose_skips_final_commit"],
                                              "processed_again_sum": sum(PROCESSED_AGAIN["C1"])},
        },
        "early_removal": {"C1": {"finding": got["configurations.C1.early_removal"] is not None,
                                 "repeats": got["configurations.C1.early_removal"] or []}, "separate_line": True},
        "committed_never_processed": {"finding": got["both.committed_never_processed"] is not None, "separate_line": True,
                                      "C0": [r["consumer"]["counts"]["committed_never_processed"] for r in cands["C0"]["repeats"]],
                                      "C1": [r["consumer"]["counts"]["committed_never_processed"] for r in cands["C1"]["repeats"]]},
        "attribution": {"rule": "items/649/plan-c18-verdict.md section 4.3", "extract_run_id": EXTRACT_RUN, "entries": ctx.attr, "totals": totals},
        "guidance_status": [
            {"setting": "enable.auto.offset.store", "guidance_quote": None, "general_rule_quote": GUIDANCE_QUOTE_1,
             "pages": ["https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations (read 2026-11-29)"],
             "client_default": "true", "value_run": "false",
             "value_source": "src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs line 183"},
            {"setting": "auto.offset.reset", "guidance_quote": GUIDANCE_QUOTE_2, "general_rule_quote": GUIDANCE_QUOTE_1,
             "pages": ["https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations (read 2026-11-29)",
                       "https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-migration-guide (read 2026-11-29)"],
             "client_default": "largest", "value_run": "latest",
             "value_source": "src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs line 185"},
        ],
        "classification": [{"label": l, "count": c, "sentence": s} for l, c, s in classification_sentences(ctx)],
        "reassignment_microseconds": {"mode": "recorded_only", "separate_line": True, "C0": got["both.reassignment"]["C0"], "C1": got["both.reassignment"]["C1"]},
        "shutdown_margin": {"mode": "recorded_only", "separate_line": True, "grace_seconds": 30, **{
            p: [{"repeat": r["repeat"], "shutdown_outcome": r["consumer"]["shutdown_margin"]["shutdown_outcome"],
                 "receipt_microseconds": r["consumer"]["shutdown_margin"]["receipt_microseconds"],
                 "process_end_microseconds": r["consumer"]["shutdown_margin"]["process_end_microseconds"]} for r in cands[p]["repeats"]]
            for p in CONFIGS}},
        "consumer_errors": {p: [{"repeat": r["repeat"], **r["consumer"]["consumer_errors"]} for r in cands[p]["repeats"]] for p in CONFIGS},
        "partition_events": {p: [{"repeat": r["repeat"], "partition_events": r["consumer"]["partition_events"],
                                 "subject_commit_entries_after_stop": r["consumer"]["subject_commit_entries_after_stop"]}
                                for r in cands[p]["repeats"]] for p in CONFIGS},
        "archives": {p: {"archive_complete": ctx.receipt[p]["archive_complete"], "gaps": ctx.receipt[p]["gaps"],
                         "manifest_sha256": ctx.receipt[p]["manifest"]["sha256"]} for p in CONFIGS},
        "pod_stop": {p: [{"repeat": n, "issued_at": ctx.stop[(p, n)]["issued_at"], "finished_at": ctx.stop[(p, n)]["terminated"]["finished_at"],
                          "exit_code": ctx.stop[(p, n)]["terminated"]["exit_code"], "node": ctx.stop[(p, n)]["node"]} for n in REPEATS]
                     for p in CONFIGS},
        "broker_connection_counts": {p: [{"repeat": r["repeat"], **{k: r["broker_count"][k] for k in ("role", "maximum", "first_post_drain", "lower_bound")}}
                                         for r in cands[p]["repeats"]] for p in CONFIGS},
        "environment": {"namespace_sku": "Premium", "processing_units": 1, "region": "uksouth", "node_size": "Standard_D4ds_v5",
                        "node_size_source": "inferred from infra/cluster/aks.tf lines 35, 44 and 51 at the base commit; not captured by the run"},
        "versions": cands["C0"]["versions"],
        "mutation_acceptance": {"workflow_run_id": MUTATION_RUN, "commit": ctx.summary["commit"], "measurement_complete": ctx.summary["measurement_complete"],
                                "break_passed": ctx.summary["break_passed"], "summary_sha256": MUTATION_SUMMARY_SHA,
                                "relevance_check": {"base": MUTATION_COMMIT, "head": HEAD, "status": "not_applicable"}},
        "inputs": inputs,
    }
    k28 = text_must_state[-1]
    smoke = text_must_state[-2]
    expect(smoke == SMOKE_SENTENCE, "G9", "the smoke sentence differs from the expected outcome's text_must_state")
    # Rendering-only values, removed from the JSON below.
    publication["_k28"] = k28
    return {"publication": publication, "candidates": {"C0": cands["C0"], "C1": cands["C1"]}}


def check_g9(ctx, md, row):
    values = derived(ctx)
    title = fill(TITLE, values)
    heading = "\n## In plain words\n"
    expect(md.startswith(title + "\n\n" + fill(SUMMARY, values) + "\n\n" + VERDICT_LINE + "\n\n## In plain words\n\n"), "G9",
           "the report opening differs from the title, summary, verdict line and plain-words heading")
    before = md[:md.index(heading)]
    expect(not any(term in before for term in VERIFIER_TERMS), "G9", "a verifier term appears before the plain words")
    expect(md.index("\n## In plain words\n") < md.index("\n## What was tested\n"), "G9", "the plain words do not come before the first verifier section")
    position = md.index(heading)
    for number, paragraph in enumerate(plain_paragraphs(values), 1):
        at = md.find(paragraph + "\n\n", position)
        expect(at >= 0, "G9", f"plain-words paragraph {number} is missing or out of order")
        position = at + len(paragraph)
    assess = ctx.expected_yaml["assessment_rules"]
    required = [WHAT_TESTED_NOTE, "> " + assess["stop_point"], "> " + assess["window_policy"], RESULTS_SENTENCE, BROKER_SENTENCE,
                EXTRACT_SENTENCE, NODE_SENTENCE, MUTATION_SENTENCE, GUIDANCE_1, GUIDANCE_2, LABEL_RULE, MECHANISM_B_SENTENCE,
                SMOKE_SENTENCE, ctx.expected_yaml["verdict"]["text_must_state"][-1]]
    required += [fill(h, values) for h in HYPOTHESES] + NOT_TESTED + [s for _l, _c, s in classification_sentences(ctx)]
    for text in required:
        expect(text in md, "G9", f"required text is missing: {text[:60]}")
    expect(row.startswith("| C18 |"), "G9", "the README row does not start with the C18 cell")


# ----------------------------------------------------------------------------------------------
# Pipeline


def pipeline(raw, mode="render", hooks=None, committed=None):
    hooks = hooks or {}

    def hook(stage, *args):
        if stage in hooks:
            hooks[stage](*args)

    ctx = new_context(raw)
    hook("members", ctx)
    hook("working", ctx)
    check_g1(ctx)
    parse(ctx)
    hook("parsed", ctx)
    check_g2(ctx)
    check_g3(ctx)
    check_g4(ctx)
    check_g5(ctx)
    check_g6(ctx)
    check_g10(ctx)
    compute_attribution(ctx)
    document = build_publication(ctx)
    md_box = [render_md(ctx, document)]
    del document["publication"]["_k28"]
    hook("md", md_box)
    md = md_box[0]
    json_text = json.dumps(document, indent=2, ensure_ascii=True) + "\n"
    row = render_row(ctx)
    check_g8(md, row)
    check_g9(ctx, md, row)
    result = {"md": md, "json": json_text, "row": row}
    if mode == "check":
        files = committed if committed is not None else read_committed()
        hook("committed", files)
        expect(files["md"] == md, "G7", f"{MD_PATH} differs from the re-rendered report")
        expect(files["json"] == json_text, "G7", f"{JSON_PATH} differs from the re-rendered JSON")
        expect(files["readme"] == row, "G7", f"README.md line {README_LINE} differs from the re-rendered row")
        expect(NEW_SENTENCE in files["workflow_line"], "G7", f"{WORKFLOW_DOC} line {WORKFLOW_LINE} lacks the new sentence")
    return result


def read_committed():
    readme = (ROOT / "README.md").read_text(encoding="utf-8").split("\n")
    workflow = (ROOT / WORKFLOW_DOC).read_text(encoding="utf-8").split("\n")
    return {
        "md": (ROOT / MD_PATH).read_text(encoding="utf-8") if (ROOT / MD_PATH).exists() else "",
        "json": (ROOT / JSON_PATH).read_text(encoding="utf-8") if (ROOT / JSON_PATH).exists() else "",
        "readme": readme[README_LINE - 1],
        "workflow_line": workflow[WORKFLOW_LINE - 1],
    }


def write_outputs(result):
    readme_path = ROOT / "README.md"
    lines = readme_path.read_text(encoding="utf-8").split("\n")
    expect(lines[README_LINE - 1].startswith("| C18 |"), "G1", f"README.md line {README_LINE} is not the C18 row")
    workflow_path = ROOT / WORKFLOW_DOC
    workflow = workflow_path.read_text(encoding="utf-8").split("\n")
    line = workflow[WORKFLOW_LINE - 1]
    expect(OLD_SENTENCE in line or NEW_SENTENCE in line, "G1", f"{WORKFLOW_DOC} line {WORKFLOW_LINE} lacks the sentence to replace")
    (ROOT / "results" / "C18").mkdir(parents=True, exist_ok=True)
    (ROOT / MD_PATH).write_text(result["md"], encoding="utf-8", newline="\n")
    (ROOT / JSON_PATH).write_text(result["json"], encoding="utf-8", newline="\n")
    lines[README_LINE - 1] = result["row"]
    readme_path.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    workflow[WORKFLOW_LINE - 1] = line.replace(OLD_SENTENCE, NEW_SENTENCE)
    workflow_path.write_text("\n".join(workflow), encoding="utf-8", newline="\n")


# ----------------------------------------------------------------------------------------------
# Self-test


def flip(data, index=10):
    buffer = bytearray(data)
    buffer[index] ^= 1
    return bytes(buffer)


def fixture(subject_processed=(), commits=(), witness_commits=(), never=None, assigned=True, witness_processed=(15,)):
    """One repeat on partition 4 with window [10, 16); times are in 2026-01-01, as plan section 7 gives them."""
    t = lambda s: f"2026-01-01T{s}Z"
    subject = [{"kind": "processed", "partition": 4, "offset": o, "processing_started_utc": t("00:00:50.0000000")} for o in subject_processed]
    for when, offset in commits:
        subject.append({"kind": "commit", "error_code": 0, "event_utc": t(when or "00:00:59.0000000"),
                        "offsets": [{"topic": "document-events", "partition": 4, "offset": offset, "error_code": 0}]})
    subject.append({"kind": "stop_observed", "event_utc": t("00:01:00.0000000")})
    witness = [{"kind": "processed", "partition": 4, "offset": o, "processing_started_utc": t("00:01:02.0000000")} for o in witness_processed]
    if assigned:
        witness.append({"kind": "partition_event", "event": "assigned", "partitions": [4], "event_utc": t("00:01:01.0000000")})
    for when, offset in witness_commits:
        witness.append({"kind": "commit", "error_code": 0, "event_utc": t(when),
                        "offsets": [{"topic": "document-events", "partition": 4, "offset": offset, "error_code": 0}]})
    return [{"partition": 4, "start": 10, "end": 16, "observed": 6}], subject, witness


ATTRIBUTION_CASES = [
    ("attr_a", dict(), ["A"] * 5),
    ("attr_b", dict(subject_processed=(10, 11), commits=[(None, 14)]), ["B", "B", "neither"]),
    ("attr_b_boundary", dict(subject_processed=(10, 11), commits=[(None, 13)]), ["B", "neither", "neither"]),
    ("attr_neither", dict(subject_processed=(10, 11), commits=[(None, 12)]), ["neither"] * 3),
    ("attr_no_handover", dict(assigned=False, witness_processed=()), ["neither"] * 6),
    ("attr_late_commit", dict(subject_processed=(10, 11), commits=[("00:01:01.5000000", 14)]), ["A"] * 3),
    ("attr_witness_commit", dict(witness_commits=[("00:00:30.0000000", 10)]), ["neither"] * 5),
]


def attribution_case_labels(options):
    partitions, subject, witness = fixture(**options)
    return [m["label"] for m in attribute(partitions, subject, witness)]


def case_table():
    """Each case: (name, expected check code, expected message prefix or None, hooks). One change each."""

    def at(stage, fn):
        return {stage: fn}

    def rep(ctx, phase, number):
        return ctx.cand[phase]["repeats"][number - 1]

    def reassign(phase, number, value):
        return at("parsed", lambda ctx: rep(ctx, phase, number)["consumer"]["reassignment"].__setitem__("microseconds", value))

    def h1_null(ctx):
        rep(ctx, "C0", 1)["consumer"]["reassignment"].update({"microseconds": None, "unavailable_reason": "different_nodes"})

    def h3_one(ctx):
        counts = rep(ctx, "C0", 2)["consumer"]["counts"]
        counts["processed_again"] = counts["processed_again_extra_rows"] = 1
        counts["processed_once"] -= 1

    def h4_zero(ctx):
        for r in ctx.cand["C1"]["repeats"]:
            counts = r["consumer"]["counts"]
            counts["processed_once"] += counts["processed_again"]
            counts["processed_again"] = counts["processed_again_extra_rows"] = 0

    def cnp_zero(ctx):
        for p in CONFIGS:
            for r in ctx.cand[p]["repeats"]:
                counts = r["consumer"]["counts"]
                counts["processed_once"] += counts["committed_never_processed"]
                counts["committed_never_processed"] = 0

    def offsets_short(ctx):
        rep(ctx, "C0", 1)["consumer"]["offset_read"]["offsets"].pop()

    def count_sum_short(ctx):
        counts = rep(ctx, "C0", 3)["consumer"]["counts"]
        expect(counts["processed_once"] == 600, "SELFTEST", "C0 repeat 3 processed_once is not 600")
        counts["processed_once"] = 599

    def manifest_gap(ctx):
        entry = next(o for o in ctx.manifest["C1"]["objects"] if o.get("kind") == "consumer_record")
        entry["gap_code"] = "x"

    def n_one_more(ctx):
        entry = next(e for e in ctx.extract_rows["repeats"] if e["phase"] == "C1" and e["repeat"] == 2)
        witness_seen = {(r["partition"], r["offset"]) for r in entry["witness"] if r["kind"] == "processed"}
        row = next(r for r in entry["subject"] if r["kind"] == "processed" and (r["partition"], r["offset"]) not in witness_seen)
        entry["subject"].remove(row)

    def md_replace(old, new):
        def apply(box):
            expect(old in box[0], "SELFTEST", f"case text not found: {old[:40]}")
            box[0] = box[0].replace(old, new, 1)

        return {"md": apply}

    def committed_edit(files):
        expect("| 1 | complete_valid |" in files["md"], "SELFTEST", "committed report has no repeat 1 row")
        files["md"] = files["md"].replace("| 1 | complete_valid |", "| 1 | complete_invalid |", 1)

    def bad_pods(phase, repeat, role, name, change):
        def apply(ctx):
            change(ctx.stop[(phase, repeat)] if name == "pod-stop" else ctx.witness_pods[(phase, repeat)])

        return at("parsed", apply)

    members = lambda key, member: at("members", lambda ctx: ctx.members[key].__setitem__(member, flip(ctx.members[key][member])))
    summary_set = lambda key, value: at("parsed", lambda ctx: ctx.summary.__setitem__(key, value))
    return [
        ("hash_c0_candidate", "G1", None, members("c0cand", "candidate.json")),
        ("expected_yaml_edit", "G1", None, at("working", lambda ctx: setattr(ctx, "working_expected", flip(ctx.working_expected)))),
        ("mutation_hash", "G1", None, members("c5", "summary.json")),
        ("extract_hash", "G1", None, members("extract", "c18-attribution-rows.json")),
        ("c1_repeat_status", "G2", None, at("parsed", lambda ctx: rep(ctx, "C1", 3)["consumer"].__setitem__("status", "incomplete"))),
        ("versions_differ", "G2", None, at("parsed", lambda ctx: ctx.cand["C1"]["versions"].__setitem__("librdkafka", "2.15.0"))),
        ("h1_at_bound", "G3", "configurations.C0.H1_close_hands_over_before_session_timeout contradicted, expected holds", reassign("C0", 5, 27000000)),
        ("h1_below_bound", "G3", "both.reassignment", reassign("C0", 5, 26999999)),
        ("h1_null", "G3", "configurations.C0.H1_close_hands_over_before_session_timeout inconclusive, expected holds", at("parsed", h1_null)),
        ("h3_one", "G3", "configurations.C0.H3_close_commits_final_offsets contradicted, expected holds", at("parsed", h3_one)),
        ("h2_lower_bound", "G3", "both.reassignment", reassign("C1", 2, 27000000)),
        ("h2_early", "G3", "configurations.C1.H2_dispose_waits_for_session_timeout inconclusive, expected holds", reassign("C1", 2, 26999999)),
        ("h2_below_upper", "G3", "both.reassignment", reassign("C1", 5, 44999999)),
        ("h2_at_upper", "G3", "configurations.C1.H2_dispose_waits_for_session_timeout contradicted, expected holds", reassign("C1", 5, 45000000)),
        ("h4_zero", "G3", "configurations.C1.H4_dispose_skips_final_commit contradicted, expected holds", at("parsed", h4_zero)),
        ("cnp_zero", "G3", "both.committed_never_processed", at("parsed", cnp_zero)),
        ("margin_changed", "G3", "both.shutdown_margin", at("parsed", lambda ctx: rep(ctx, "C1", 3)["consumer"]["shutdown_margin"].__setitem__("process_end_microseconds", -248718))),
        ("kill_count_set", "G3", "precondition 1", at("parsed", lambda ctx: rep(ctx, "C1", 4)["consumer"].__setitem__("kill_count", 1))),
        ("offsets_short", "G3", "precondition 1", at("parsed", offsets_short)),
        ("count_sum_short", "G3", "precondition 2", at("parsed", count_sum_short)),
        ("delete_failed", "G3", "precondition 3", bad_pods("C0", 2, "subject", "pod-stop", lambda d: d.__setitem__("delete_exit_code", 1))),
        ("node_split", "G3", "precondition 3",
         bad_pods("C1", 1, "witness", "pods", lambda d: d["items"][0]["spec"].__setitem__("nodeName", "another-node"))),
        ("manifest_gap", "G3", "precondition 4", at("parsed", manifest_gap)),
        ("root_sum", "G4", None, at("parsed", lambda ctx: ctx.cand["C1"]["consumer"]["counts"].__setitem__("committed_never_processed", 69))),
        ("archive_gap", "G5", None, at("parsed", lambda ctx: ctx.receipt["C0"].__setitem__("gaps", ["x"]))),
        ("receipt_phase", "G5", None, at("parsed", lambda ctx: ctx.receipt["C1"]["identity"].__setitem__("phase", "C0"))),
        ("extract_object_hash", "G6", None, at("parsed", lambda ctx: ctx.extract_receipt["objects"][0].__setitem__("sha256", "0" * 64))),
        ("extract_repeat_missing", "G6", None,
         at("parsed", lambda ctx: ctx.extract_rows["repeats"].remove(next(e for e in ctx.extract_rows["repeats"] if e["phase"] == "C1" and e["repeat"] == 4)))),
        ("mutation_incomplete", "G10", None, summary_set("measurement_complete", False)),
        ("n_one_more", "G11", None, at("parsed", n_one_more)),
        ("non_ascii", "G8", None, md_replace("## Sources", "## Sources " + chr(0x2013))),
        ("verifier_term_early", "G9", "the report opening differs", md_replace("In run 46239450604 on", "In run 46239450604 reassignment on")),
        ("report_edit", "G7", None, {"committed": committed_edit}),
    ]


def self_test(raw):
    problems = 0
    try:
        pipeline(copy.deepcopy(raw))
        print("PASS real_inputs")
    except Fail as error:
        print(f"FAIL real_inputs: {error}")
        return 1
    for name, options, expected in ATTRIBUTION_CASES:
        got = attribution_case_labels(options)
        if got == expected:
            print(f"PASS {name}")
        else:
            print(f"FAIL {name}: labels {got}, expected {expected}")
            problems += 1
    cases = case_table()
    print(f"{len(cases)} cases")
    for name, code, prefix, hooks in cases:
        mode = "check" if code == "G7" else "render"
        try:
            pipeline(copy.deepcopy(raw), mode=mode, hooks=hooks)
        except Fail as error:
            if error.code == code and (prefix is None or error.text.startswith(prefix)):
                print(f"PASS {name}")
            else:
                print(f"FAIL {name}: failed at {error.code}, expected {code} {prefix or ''}: {error}")
                problems += 1
        else:
            print(f"FAIL {name}: passed unexpectedly, expected {code}")
            problems += 1
    return 1 if problems else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--inputs", required=True, help="directory holding the downloaded artifacts and job logs")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true")
    group.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    try:
        raw = read_inputs(args.inputs)
        if args.self_test:
            return self_test(raw)
        if args.check:
            pipeline(raw, mode="check")
            print("PASS check")
            return 0
        result = pipeline(raw)
        write_outputs(result)
        print(result["row"])
        return 0
    except Fail as error:
        print(error)
        return 1


if __name__ == "__main__":
    sys.exit(main())
