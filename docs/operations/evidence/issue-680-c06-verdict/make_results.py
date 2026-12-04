#!/usr/bin/env python3
"""Writes the C06 evidence pack and verdict inputs for run 47200909496.

Run it with `python3 -I`. The inputs are the artifacts and job logs of the run and the mutation summary of
the accepted C5 mutation run 47182649063, all downloaded to one directory outside the repository
(INPUT_FILES names the files). The four archive objects of plan section 4.3.1 are not inputs: their values are
constants checked by G12.

  make_results.py --inputs DIR               check everything, then write results/C06/2026-12-03.json and .md
                                             and README.md line 35, and print the README row
  make_results.py --inputs DIR --check       re-render and require byte equality with the committed files
  make_results.py --inputs DIR --self-test   run the real inputs, then each single-change case; each must
                                             fail at its named check

Checks run in this order: G1 (hashes), G2 to G5, G10, G11 and G12, then rendering, G8 and G9 on the rendered
files, and G7 (byte equality with the committed files) only with --check. G6 is not used. A failure prints
`FAIL G<n>: <reason>` and exits 1. The generator reads no network and holds no secret.
"""

import argparse
import calendar
import copy
import datetime
import decimal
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
RUN_ID_NUM = 47200909496
RUN_URL = f"{REPO}/actions/runs/{RUN_ID_NUM}"
RUN_ID = "c06-47200909496-1"
HEAD = "e59c6641598022e9530733a679f4a6cc8c275a91"
BASE = HEAD  # the plan's base commit, which is the run head
MUTATION_RUN = 47182649063
MUTATION_ARTIFACT = 15767051505
MUTATION_COMMIT = HEAD
MUTATION_ZIP_SHA = "4d3b265a6e19c705a8b093667d7401c943035734b1e694735cf241f1aa8e3335"
MUTATION_SUMMARY_SHA = "8e989314a86bdf226e56a4760e354bdb98a34fd8b1a8994e239326f3d964bad2"
JSON_PATH = "results/C06/2026-12-03.json"
MD_PATH = "results/C06/2026-12-03.md"
README_LINE = 35
ARTIFACT_EXPIRY = "2027-03-03T20:54:23Z"
RUN_CREATED = "2026-12-03T20:54:22Z"
DECISION_URL = f"{REPO}/issues/680#issuecomment-7402762348"
ROWS_URL = f"{REPO}/issues/680#issuecomment-7402770461"

EXPECTED_PATH = "scenarios/C06/expected.yaml"
EXPECTED_SHA = "c5e262e6b6d16f1193ae7d7d76d47442498683ea741b2b7d477a652ef233159d"
SCENARIO_PATH = "scenarios/C06/scenario.yaml"
SCENARIO_SHA = "f24899c64177ec481d7cc4b14d4fb3f138319adceddab1bf0f0f71c8d2bbd83d"
CONFIGS = ("C0", "C1")
REPEATS = [1, 2, 3, 4, 5]
BOUND = 117000000

# Input files: key -> (file name in the inputs directory, SHA-256).
INPUT_FILES = {
    "c0cand": ("c06-C0-candidate.zip", "3f3e142c804d2f9f7813c070b6f28be3d09870e0f416b0b2d901d1872cc3a53c"),
    "c1cand": ("c06-C1-candidate.zip", "f48902fbb41ffdcb413acae3ed7b0bb12d1e4a552fb9b7c0fc4ddcf19f2d41be"),
    "c0arch": ("c06-C0-archive.zip", "d7046d38a05b9c75d680d53760a98a335d84847cf46f03f0e854cac68182a9c4"),
    "c1arch": ("c06-C1-archive.zip", "872e2a65d65a905950f6268efabc45a84f74ce03bc14391d218772f147a31064"),
    "c0pods": ("c06-C0-pods.zip", "3b2d55a9dc7a5f2dc0eb60c55ce0836c79555657ac3ae0bfdfc02a85682fb8ab"),
    "c1pods": ("c06-C1-pods.zip", "067918e1e3f118d4e1892483be3c1bf65ae8c5229af51fc3dea43abdd8fa7e87"),
    "c0log": ("probe.log", "46a943e90462fb78f571987ec65c0ef987f37199baad3baa7c6c7961e514cdf7"),
    "c1log": ("full-C3.log", "78027d978234ab051c4e85df3b0783ea940b4c6e31ad5564ac70e6203b146e7f"),
    "c5": ("c5-summary.zip", MUTATION_ZIP_SHA),
}
ZIP_KEYS = ("c0cand", "c1cand", "c0arch", "c1arch", "c0pods", "c1pods", "c5")
MEMBER_PINS = {
    ("c0cand", "candidate.json"): "1ec29156ec12c2ddfb8598e4de6fb1ef2fde48d3bba7c59920f790edd5b06c67",
    ("c1cand", "candidate.json"): "9761e7726b9611b70687845988afd4bb966d601cb006e3f49946e06c900577b0",
    ("c0arch", "archive-receipt.json"): "41271c7c8aa0f341afde9825f303a1de99919d2ac292561944a7e83dea99660f",
    ("c0arch", "archive-manifest.json"): "55190d1ae02ea223f1adea335a5299e7dd486ea799c41b2acb17fc37779260b5",
    ("c1arch", "archive-receipt.json"): "0fe172b7d464cfa0993bd436cb9522e653df627ba17e3e0108d26ef20b4ec56a",
    ("c1arch", "archive-manifest.json"): "4b1a953b56cedec7fc91ffe442256d9ffeeeddd394191dd515f06db93582c50d",
    ("c5", "summary.json"): MUTATION_SUMMARY_SHA,
}
ARTIFACTS = {
    "C0": [("candidate", 15779791027, "c06-C0-candidate-47200909496-1", "c0cand"),
           ("archive", 15777759271, "c06-C0-archive-47200909496-1", "c0arch"),
           ("pods", 15779816011, "c06-C0-pods-47200909496-1", "c0pods")],
    "C1": [("candidate", 15785132085, "c06-C1-candidate-47200909496-1", "c1cand"),
           ("archive", 15786842098, "c06-C1-archive-47200909496-1", "c1arch"),
           ("pods", 15785391747, "c06-C1-pods-47200909496-1", "c1pods")],
}
LOGS = {"C0": (144591970822, "probe", "c0log"), "C1": (144653711959, "full-C3", "c1log")}
# Log line numbers of the Terraform plan lines (sku, capacity, location), cited by number and never quoted.
LOG_LINES = {"C0": (1607, 1592, 1601), "C1": (1414, 1399, 1408)}

# Pinned outcomes of the rules of the expected outcome (plan section 4.2), in the order G3 compares them.
SAME = [{"assigned": 0, "revoked": 1, "lost": 0}, {"assigned": 1, "revoked": 2, "lost": 0}]
EVENTS_C0 = {"subject": SAME[0], "successor": SAME[1], "witness": {"assigned": 2, "revoked": 3, "lost": 0}}
EVENTS_C1 = {"subject": SAME[0], "successor": SAME[1], "witness": {"assigned": 0, "revoked": 1, "lost": 0}}
PINNED = [
    ("configurations.C1.H1_static_successor_rejoins_without_rebalance", "holds"),
    ("configurations.C1.successor_late", None),
    ("configurations.C0.H2_dynamic_stop_rebalances", "holds"),
    ("both.committed_never_processed", {"C0": [0, 2, 0, 0, 0], "C1": [0, 0, 0, 0, 0]}),
    ("both.processed_again", {"C0": [0, 0, 0, 0, 0], "C1": [0, 0, 0, 0, 0]}),
    ("both.reassignment", {
        "C0": {"microseconds": [1986679, 738089, 1284248, 2768708, 1173507], "member": ["witness"] * 5},
        "C1": {"microseconds": [7537339, 7420698, 7392152, 7651681, 7649473], "member": ["successor"] * 5}}),
    ("both.shutdown_margin", {
        "receipt": {"C0": [303143, 233106, 82117, 132778, 34620], "C1": [155151, 143876, 103133, 110819, 71737]},
        "process_end": {"C0": [39432, 463656, 292907, 37652, -290834], "C1": [440071, -512895, -357847, -377216, 112903]},
        "outcome": {"C0": ["ok"] * 5, "C1": ["ok"] * 5}}),
    ("both.consumer_errors", {"C0": [[0, 0, 0]] * 5, "C1": [[0, 0, 0]] * 5}),
    ("both.partition_events", {"C0": [EVENTS_C0] * 5, "C1": [EVENTS_C1] * 5}),
    ("verdict", "confirmed"),
    ("witness_rebalance", {
        "C0": [{"assigned": 2, "revoked": 2, "lost": 0, "observed_microseconds": BOUND}] * 5,
        "C1": [{"assigned": 0, "revoked": 0, "lost": 0, "observed_microseconds": BOUND}] * 5}),
    ("successor_same_partitions", {"C0": [True] * 5, "C1": [True] * 5}),
    ("subject_commit_entries_after_stop", {"C0": [15] * 5, "C1": [15] * 5}),
]

# Section 4.3.2: partitions assigned after the stop with no committed offset, with the 1-based log line numbers.
P0_TABLE = {
    ("C0", 1): {12: [("successor", 153), ("witness", 1283)], 26: [("witness", 1297), ("witness", 1943)]},
    ("C0", 2): {12: [("successor", 153), ("witness", 1244)], 26: [("witness", 1258), ("witness", 1833)]},
    ("C0", 3): {12: [("witness", 1244)], 26: [("witness", 1258), ("witness", 1833)]},
    ("C0", 4): {12: [("successor", 153), ("witness", 1245)], 26: [("witness", 1259), ("witness", 1833)]},
    ("C0", 5): {12: [("witness", 1289)], 26: [("witness", 1303), ("witness", 1878)]},
    ("C1", 1): {12: [("successor", 153)]},
    ("C1", 2): {12: [("successor", 152)]},
    ("C1", 3): {12: [("successor", 152)]},
    ("C1", 4): {12: [("successor", 152)]},
    ("C1", 5): {12: [("successor", 152)]},
}
OFFSETFETCH = re.compile(
    r"^%7\|(\d+\.\d+)\|OFFSETFETCH\|[^|]*\| \[thrd:main\]: Adding document-events \[(\d+)\] back to pending list with offset (\S+)$")

# Section 4.3.1: the rows Hari extracted by hand, as pinned constants (checked by G12).
ARCHIVE_PREFIX = "v1/e59c6641598022e9530733a679f4a6cc8c275a91/47200909496/1/c06-47200909496-1/C0/"
C0R2 = "objects/consumer-record/c06-47200909496-1/C0/r2/consumer/c06-47200909496-1-c0-r2-consumer-"
ROWS = {
    "partition": 12,
    "window": {"start": 15, "end": 30},
    "never_processed": [15, 16],
    "successor_first_processed": 17,
    "reassignment": {"microseconds": 738089, "member": "witness"},
    "objects": [
        {"path": "objects/verifier/c06-47200909496-1/C0/r2/result.json", "bytes": 8239,
         "sha256": "52f98822928b0b9f6c96a0ddc66535a7d17f0b9b858ef4e0153326b0f6af4f05"},
        {"path": C0R2 + "subject-lcjq5/record/000000.jsonl", "bytes": 71659,
         "sha256": "4d1d7f272cde22f7f78049cdcabeb4bc170ba8edfed6abcf8aa803a9cbfbee82"},
        {"path": C0R2 + "subject-m9bxw/record/000000.jsonl", "bytes": 102384,
         "sha256": "cf074c24ade25cb445ec2d14f75490ad9f56ad29cc2ee7ad6f5f23a74914fc9e"},
        {"path": C0R2 + "witness-svbr5/record/000000.jsonl", "bytes": 193599,
         "sha256": "7e27085a97eacd40f09dba4aa0b895dd35f76e352d544140ff177a3afb022c1e"},
    ],
    "timeline": [
        ("21:36:38.153", "subject-lcjq5", "0", "assigned partitions 0 to 15", None),
        ("21:36:59.960 to 21:37:54.968", "subject-lcjq5", "6 to 127", "12 commit callbacks", "offset -1001 each"),
        ("21:37:55.536", "subject-lcjq5", "130", "stop_observed", None),
        ("21:37:55.744", "subject-lcjq5", "131", "revoked partitions 0 to 15", None),
        ("21:37:55.758", "subject-lcjq5", "132", "commit callback", "-1001"),
        ("21:37:56.274", "witness-svbr5", "130", "assigned partitions 0 to 31", None),
        ("21:38:01.059", "witness-svbr5", "151", "commit callback", "-1001"),
        ("21:38:05.293", "witness-svbr5", "168", "revoked partitions 0 to 31", None),
        ("21:38:05.307", "witness-svbr5", "169", "commit callback", "-1001"),
        ("21:38:05.327", "subject-m9bxw", "0", "assigned partitions 0 to 15", None),
        ("21:38:06.887 to 21:38:07.306", "subject-m9bxw", "3 to 5", "processed", "offsets 17, 18 and 19"),
        ("21:38:08.111", "subject-m9bxw", "7", "commit callback", "20"),
    ],
}
MEMBER_NAMES = {"subject-lcjq5": "first subject instance", "subject-m9bxw": "successor", "witness-svbr5": "witness"}

# ----------------------------------------------------------------------------------------------
# Published text of the report, as the plan gives it (sections 4.4 to 4.6). Fields in braces are filled from the data.

TITLE = (
    "# C06: with a shared group.instance.id the restarted consumer got its partitions back {c1h} s after the stop "
    "and the other member saw no rebalance; without it the other member took them over {c0t} s after the stop "
    "through a rebalance"
)
SUMMARY = (
    "In run 47200909496 on Event Hubs Premium, a consumer in a two-member group was stopped by deleting its pod "
    "60 s after the start line and then replaced by a new Job with the same name, in five repeats for each of two "
    "settings. With a shared `group.instance.id` (C1) the replacement held the stopped consumer's partitions {c1h} s "
    "after the stop and the other member saw no partition change for 117 s, and without it (C0) the other member took "
    "them over {c0t} s after the stop through a rebalance, so both predictions held and the proposed verdict is "
    "`confirmed`. Separately, in one repeat without `group.instance.id`, 2 messages were marked done without being "
    "processed, which does not change the verdict; the workload is synthetic, and the result covers one stop and one "
    "rejoin, not a rolling deploy."
)
VERDICT_LINE = "Proposed verdict: `confirmed`."
PLAIN_WORDS = [
    (
        "**What was tested.** Two consumers share a group: the subject and the witness. The subject's pod is deleted "
        "60 s after the start line, which sends it SIGTERM with the chart's 30 s grace. It finishes the message in "
        "progress, calls `Close` and exits. The workflow then starts a replacement, a new Job with the same name. In "
        "the first setting (C0) no member sets `group.instance.id`, so the subject's `Close` tells the group it is "
        "leaving. In the second (C1) the subject and its replacement share one `group.instance.id` and the witness has "
        "its own; librdkafka documents that such a static member sends no leave request on close and can rejoin within "
        "`session.timeout.ms`, 120000 ms for the subject here, without a rebalance. \"Marked done\" means the group's "
        "committed offset for a partition has moved past a message, so no member will read it again."
    ),
    (
        "**What was measured.** With a shared `group.instance.id`, the replacement held the subject's partitions {c1h} s "
        "after the stop, and the witness's partitions did not change in the 117 s after the stop. Without it, the "
        "witness took over the subject's partitions {c0t} s after the stop, and the witness was assigned partitions "
        "twice and had them revoked twice in those 117 s. No message was processed twice in any repeat. Each repeat "
        "sent 600 synthetic messages over 150 s."
    ),
    (
        "**Messages marked done without being processed.** In repeat 2 without `group.instance.id`, 2 messages were "
        "marked done without being processed: partition 12, offsets 15 and 16. The subject had processed nothing on "
        "partition 12 when it stopped, and the members that took the partition after the stop found no committed "
        "offset for it. That the next member then started after those two messages, because of `auto.offset.reset` "
        "`latest`, is inferred from the client's documented reset rule; the run does not record the reset. See "
        "\"Messages marked done without being processed\"."
    ),
    (
        "**What the verdict means and does not mean.** The 117 s window is the subject's 120000 ms session timeout less "
        "the 3000 ms heartbeat interval; the 120000 ms is a policy value sized from the C06 smokes, not a measurement "
        "of this run. The result shows that on Event Hubs, in this setup, a static member that stops and comes back as "
        "a new Job with the same `group.instance.id` gets its partitions back without the other member seeing a "
        "rebalance, and a dynamic member's stop makes the group rebalance. It covers one stop and one rejoin of Job "
        "members, not a rolling deploy."
    ),
]
STOP_LABEL = "Stop point (from the expected outcome):"
WINDOW_LABEL = "Window policy (from the expected outcome):"
WHAT_TESTED_NOTE = "The workload is synthetic and its load lasts 150 s, the same as C01's."
WHAT_TESTED_NOTE_2 = (
    "The result covers one stop and one rejoin of Job members, not a rolling deploy. That a successor Job looks the "
    "same to the broker as a rolled pod is inference."
)
MS_ITEMS = [
    "- Microsoft's [Apache Kafka client configurations for Azure Event Hubs]"
    "(https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations) (read 2026-12-04), troubleshooting "
    "row \"Frequent consumer rebalancing\": \"Consider setting unique `group.instance.id` per consumer instance to reduce "
    "rebalances from transient disconnections\". The same page gives `session.timeout.ms` a constraint of 6000 to "
    "300000 and recommends 30000.",
    "- librdkafka v2.16.0 `CONFIGURATION.md` line 129, `group.instance.id`: \"Static group members are able to leave "
    "and rejoin a group within the configured `session.timeout.ms` without prompting a group rebalance.\"",
    "- librdkafka v2.16.0 `INTRODUCTION.md` lines 1688 to 1691: \"Consumers with `group.instance.id` set will not send "
    "a leave group request on close - session timeout, change of subscription, or a new group member joining the "
    "group, are the only mechanisms that will trigger a group rebalance for static consumer groups.\"",
    "- Microsoft's [Frequently asked questions - Event Hubs for Apache Kafka]"
    "(https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-frequently-asked-questions) (read 2026-12-04) "
    "says Event Hubs \"doesn't use any Apache Kafka code\", so librdkafka's description of static membership "
    "describes the client, not the broker.",
]
RESULTS_SENTENCE = (
    "Held after is the verifier's `reassignment`, from the subject's `stop_observed` row to the earliest assignment, "
    "at the witness or the successor, that holds every partition the subject held. The witness columns count its "
    "partition events from the stop for 117 s. The process-end margin compares two clocks at one-second precision, "
    "so a small negative value is expected."
)
HYPOTHESES = [
    "- H1, a static successor rejoins without a rebalance (C1): holds. In all five repeats the successor held the same "
    "partitions {c1h} s after the stop, below 117 s, and the witness had no partition event in the 117 s.",
    "- H2, a dynamic stop rebalances (C0): holds. In all five repeats the witness held the subject's partitions {c0t} s "
    "after the stop, below 117 s, and was assigned partitions at least once.",
    "- Successor late, a finding on its own line: none. No successor under C1 was assigned at or after 117 s.",
    "- Committed, never processed, a finding on its own line: present without group.instance.id only "
    "([0, 2, 0, 0, 0] under C0, [0, 0, 0, 0, 0] under C1), partition 12 offsets 15 and 16 in repeat 2. See "
    "\"Messages marked done without being processed\".",
]
DONE_TEXT_1 = (
    "In repeat 2 without `group.instance.id`, the 2 messages were partition 12, offsets 15 and 16. Partition 12's "
    "window in that repeat ran from offset 15 up to 30, and no member has a processed row for offsets 15 or 16. Hari "
    "extracted the repeat's verifier result and the three consumer record files from the run's private evidence "
    "archive by hand. The control session checked each file's SHA-256 against the run's published archive manifest, "
    "and the generator checks that those four entries are in the pinned manifest; this pull request did not read the "
    "files again."
)
DONE_TEXT_2 = (
    "Each commit by the subject listed partition 12 with offset -1001, which librdkafka v2.16.0 defines as an invalid "
    "offset (`src/rdkafka.h` line 3918). Inferred, not measured: the subject had stored no offset there, because it "
    "has no processed row for partition 12 and the worker stores an offset only after it writes the processed row "
    "(`src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs` lines 282 to 288); a member assigned a "
    "partition with no committed offset starts where `auto.offset.reset` says (librdkafka v2.16.0 `INTRODUCTION.md` "
    "lines 1648 to 1651), here `latest` (`src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` line 185), the "
    "next message to be produced, so offsets 15 and 16 were written after the subject stopped reading and before a "
    "later member took its start position; the successor's first message there was offset 17. The producer ledger was "
    "not extracted, so their write times are not shown."
)
DONE_TEXT_3 = (
    "Each listed line is written when the committed offset a member fetched for the partition after the stop was "
    "INVALID, which the librdkafka v2.16.0 source states means there was no committed offset for this partition "
    "(`src/rdkafka_assignment.c` lines 215 to 220). Partitions 12 and 26 appear in every repeat without "
    "`group.instance.id`, but only repeat 2 lost messages, and only on partition 12, so these lines corroborate the "
    "archive rows and do not by themselves name the partition."
)
LEADER_SENTENCE = (
    "- Which member led the group: the scientific run does not judge it; no step reads the role from the members' logs. "
    "The two C06 smokes, runs 46363532853 and 46386950289, saw no rebalance on a static restart in three trials with "
    "the stopped member a follower and three with the stopped member the leader (once the subject, twice the witness "
    "through its failure path). Those are smoke observations, not this verdict."
)
NOT_TESTED = [
    "- Deployment versus StatefulSet for group.instance.id (K-23): not tested.",
    "- Rolling update surge (K-22): not tested.",
    "- Node drain and AKS upgrade with a PodDisruptionBudget (K-29, K-30): not tested.",
    "- Duplicate group.instance.id fencing (K-24): not tested.",
    LEADER_SENTENCE,
]
CONSUMER_ERROR_SENTENCE = "The consumer-error count is 0 for the subject, the successor and the witness in every repeat."
REBALANCE_SENTENCE = "In C0 the successor's join and the witness's own close are expected to add rebalances; they are not judged."
BROKER_SENTENCE = (
    "Broker connection counts are the load generator producer's only, and are lower bounds, as each repeat's "
    "`broker_count.lower_bound` records."
)
NODE_SENTENCE = (
    "All three consumers of every repeat ran on the same `workload` node; every subject, successor and witness "
    "container exited with code 0."
)
MUTATION_SENTENCE = (
    "The mutation campaign measured the run head itself, so the relevance check from that commit to the run head "
    "reports `not_applicable` (docs/agents/factory.md \"Evidence pack\")."
)
README_ROW = (
    "| C06 | Static group membership | With a shared `group.instance.id`, a consumer stopped by SIGTERM and replaced by a "
    "new Job got its partitions back {c1h} s after the stop and the other member saw no rebalance; without it, the "
    "other member took them over {c0t} s after the stop through a rebalance. One stop and one rejoin of Job members, "
    "not a rolling deploy. Separately, in one repeat without `group.instance.id`, 2 messages on one partition were "
    "marked done without being processed; that partition had no committed offset when it changed hands, and the skip "
    "is inferred to be `auto.offset.reset` `latest`. Synthetic workload. | confirmed | [Report](results/C06/2026-12-03.md) |"
)
VERIFIER_TERMS = ("committed_never_processed", "reassignment", "complete_valid", "witness_rebalance", "H1", "processed_again")
BLOB = f"{REPO}/blob/{BASE}/"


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
        return {name: archive.read(name) for name in archive.namelist() if not name.endswith("/")}
    except (zipfile.BadZipFile, OSError, ValueError, EOFError, RuntimeError):
        fail("G1", f"{key} is not a readable ZIP file")


def check_g1_files(ctx):
    for key, (name, pin) in INPUT_FILES.items():
        expect(sha256(ctx.raw[key]) == pin, "G1", f"{name} differs from its pinned SHA-256")


def check_g1_members(ctx):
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


def role_dir(phase, repeat, role):
    return f"{RUN_ID}-{phase.lower()}-r{repeat}-consumer-{role}"


def pods_members(ctx, phase):
    return ctx.members["c0pods" if phase == "C0" else "c1pods"]


def pod_member(ctx, phase, repeat, role, name):
    path = f"{role_dir(phase, repeat, role)}/{name}"
    members = pods_members(ctx, phase)
    expect(path in members, "G1", f"the {phase} pods artifact has no member {path}")
    return path, strict_json(members[path], path)


def log_member(ctx, phase, repeat, role):
    prefix = role_dir(phase, repeat, role) + "/"
    names = [n for n in pods_members(ctx, phase) if n.startswith(prefix) and n.endswith(".containers.enrichment-consumer.log")]
    expect(len(names) == 1, "G1", f"the {phase} pods artifact has {len(names)} enrichment-consumer logs under {prefix}")
    return names[0]


def parse(ctx):
    pick = lambda phase, a, b: ctx.members[("c0" if phase == "C0" else "c1") + a][b]
    ctx.cand = {p: strict_json(pick(p, "cand", "candidate.json"), f"{p} candidate") for p in CONFIGS}
    ctx.receipt = {p: strict_json(pick(p, "arch", "archive-receipt.json"), f"{p} archive receipt") for p in CONFIGS}
    ctx.manifest = {p: strict_json(pick(p, "arch", "archive-manifest.json"), f"{p} archive manifest") for p in CONFIGS}
    ctx.summary = strict_json(ctx.members["c5"]["summary.json"], "C5 summary")
    ctx.expected_yaml = yaml.safe_load(ctx.working_expected.decode("utf-8"))
    ctx.stop, ctx.pods_stop, ctx.successor_pods, ctx.witness_pods, ctx.stop_members = {}, {}, {}, {}, {}
    for phase in CONFIGS:
        for repeat in REPEATS:
            a, ctx.stop[(phase, repeat)] = pod_member(ctx, phase, repeat, "subject", "pod-stop.json")
            b, ctx.pods_stop[(phase, repeat)] = pod_member(ctx, phase, repeat, "subject", "pods.stop.json")
            c, ctx.successor_pods[(phase, repeat)] = pod_member(ctx, phase, repeat, "subject.successor", "pods.json")
            d, ctx.witness_pods[(phase, repeat)] = pod_member(ctx, phase, repeat, "witness", "pods.json")
            ctx.stop_members[(phase, repeat)] = (a, b, c, d)
    ctx.rows = copy.deepcopy(ROWS)


def valid(r):
    return r.get("status") == "complete_valid" and r["consumer"].get("status") == "complete_valid"


def check_g2(ctx):
    for phase in CONFIGS:
        c = ctx.cand[phase]
        expect(c.get("scenario_id") == "C06" and c.get("configuration_id") == phase and c.get("phase") == phase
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


def reps(ctx, phase):
    return ctx.cand[phase]["repeats"]


def recompute(ctx):
    """Each rule of the expected outcome, from the candidates, as written there (plan section 4.2). Values in PINNED order."""
    r = {p: reps(ctx, p) for p in CONFIGS}
    counted = {p: [x for x in r[p] if valid(x) and x["consumer"]["reassignment"]["microseconds"] is not None] for p in CONFIGS}
    all_counted = {p: len(r[p]) == 5 and len(counted[p]) == 5 for p in CONFIGS}

    def verdict_of(holds, contradicted):
        return "holds" if holds else "contradicted" if contradicted else "inconclusive"

    def quiet(w):
        return w["assigned"] == 0 and w["revoked"] == 0 and w["lost"] == 0

    def ra(x):
        return x["consumer"]["reassignment"]

    def w(x):
        return x["consumer"]["witness_rebalance"]

    h1_holds = all_counted["C1"] and all(
        ra(x)["member"] == "successor" and ra(x)["microseconds"] < BOUND and x["consumer"]["successor_same_partitions"] is True
        and w(x)["observed_microseconds"] == BOUND and quiet(w(x)) for x in r["C1"])
    h1_contra = any(valid(x) and w(x)["observed_microseconds"] == BOUND and w(x)["assigned"] + w(x)["revoked"] + w(x)["lost"] >= 1
                    for x in r["C1"])
    h1 = verdict_of(h1_holds, h1_contra)
    late = [x["repeat"] for x in counted["C1"] if ra(x)["microseconds"] >= BOUND and quiet(w(x))]
    h2_holds = all_counted["C0"] and all(
        ra(x)["member"] == "witness" and ra(x)["microseconds"] < BOUND and w(x)["assigned"] >= 1 for x in r["C0"])
    h2_contra = all_counted["C0"] and any(w(x)["observed_microseconds"] == BOUND and quiet(w(x)) for x in r["C0"])
    h2 = verdict_of(h2_holds, h2_contra)
    cnp = {p: [x["consumer"]["counts"]["committed_never_processed"] for x in r[p]] for p in CONFIGS}
    finding = any(x["consumer"]["counts"]["committed_never_processed"] >= 1 for p in CONFIGS for x in counted[p])
    again = {p: [x["consumer"]["counts"]["processed_again"] for x in r[p]] for p in CONFIGS}
    reassign = {p: {"microseconds": [ra(x)["microseconds"] for x in r[p]], "member": [ra(x)["member"] for x in r[p]]} for p in CONFIGS}
    margin = {
        "receipt": {p: [x["consumer"]["shutdown_margin"]["receipt_microseconds"] for x in r[p]] for p in CONFIGS},
        "process_end": {p: [x["consumer"]["shutdown_margin"]["process_end_microseconds"] for x in r[p]] for p in CONFIGS},
        "outcome": {p: [x["consumer"]["shutdown_margin"]["shutdown_outcome"] for x in r[p]] for p in CONFIGS},
    }
    errors = {p: [[x["consumer"]["consumer_errors"][k] for k in ("subject", "successor", "witness")] for x in r[p]] for p in CONFIGS}
    events = {p: [x["consumer"]["partition_events"] for x in r[p]] for p in CONFIGS}
    verdict = "confirmed" if (h1, h2) == ("holds", "holds") else "contradicted" if (h1, h2) == ("contradicted", "holds") else "no_verdict"
    return [h1, late or None, h2, cnp if finding else None, again, reassign, margin, errors, events, verdict,
            {p: [w(x) for x in r[p]] for p in CONFIGS},
            {p: [x["consumer"]["successor_same_partitions"] for x in r[p]] for p in CONFIGS},
            {p: [x["consumer"]["subject_commit_entries_after_stop"] for x in r[p]] for p in CONFIGS}]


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
    all_repeats = [(p, x) for p in CONFIGS for x in reps(ctx, p)]
    for _p, x in all_repeats:
        consumer = x["consumer"]
        o = consumer["offset_read"]
        if not (consumer["kill_count"] is None and consumer["reassignment"]["unavailable_reason"] is None
                and o["outcome"] == "success" and len(o["offsets"]) == 32
                and all(e["offset"] >= 0 and e["error_code"] == 0 for e in o["offsets"])):
            return 1
    for _p, x in all_repeats:
        c = x["consumer"]["counts"]
        if not (c["processed_once"] + c["processed_again"] + c["committed_never_processed"] == x["counts"]["ok"] == 600
                and c["processed_again_extra_rows"] == c["processed_again"]):
            return 2
    for p, x in all_repeats:
        n = x["repeat"]
        stop = ctx.stop[(p, n)]
        facts = [pod_facts(d[(p, n)]) for d in (ctx.pods_stop, ctx.successor_pods, ctx.witness_pods)]
        if not (stop.get("delete_exit_code") == 0 and stop.get("deletion_grace_period_seconds") == 30
                and stop.get("terminated", {}).get("exit_code") == 0
                and all(len(items) == 1 and codes == [0] for items, _nodes, codes in facts)):
            return 3
        succ_nodes, wit_nodes = facts[1][1], facts[2][1]
        if not (len(succ_nodes) == 1 and succ_nodes == wit_nodes and None not in wit_nodes and stop.get("node") in wit_nodes):
            return 3
    for p in CONFIGS:
        m = ctx.manifest[p]
        if not (m.get("archive_complete") is True and all(o.get("gap_code") is None for o in m["objects"])):
            return 4
    return 0


def check_g3(ctx):
    got = recompute(ctx)
    for (rule, pinned), computed in zip(PINNED, got):
        if computed != pinned:
            if isinstance(pinned, str) or pinned is None:
                fail("G3", f"{rule} {computed}, expected {pinned}")
            fail("G3", f"{rule} {json.dumps(computed, sort_keys=True)}, expected {json.dumps(pinned, sort_keys=True)}")
    number = check_preconditions(ctx)
    if number:
        fail("G3", f"precondition {number}")


def check_g4(ctx):
    for phase in CONFIGS:
        c = ctx.cand[phase]
        for key in c["counts"]:
            expect(c["counts"][key] == sum(x["counts"][key] for x in c["repeats"]), "G4", f"{phase} root counts.{key} is not the sum over repeats")
        for key in c["consumer"]["counts"]:
            expect(c["consumer"]["counts"][key] == sum(x["consumer"]["counts"][key] for x in c["repeats"]), "G4",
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


def check_g10(ctx):
    s = ctx.summary
    expect(s.get("measurement_complete") is True and s.get("break_passed") is True, "G10", "mutation summary measurement_complete or break_passed")
    expect(s.get("commit") == MUTATION_COMMIT, "G10", "mutation summary commit differs from the accepted run's commit")


# ----------------------------------------------------------------------------------------------
# Partition evidence (plan sections 4.3.1 and 4.3.2)


def epoch_ms(stamp):
    parsed = datetime.datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%S.%fZ")
    return calendar.timegm(parsed.utctimetuple()) * 1000 + parsed.microsecond // 1000


def scan_p0(ctx):
    """For each repeat, the partitions assigned after the stop with no committed offset, with the log line numbers."""
    found = {}
    for phase in CONFIGS:
        for repeat in REPEATS:
            stop_ms = epoch_ms(ctx.stop[(phase, repeat)]["issued_at"])
            partitions, paths = {}, []
            for role in ("subject.successor", "witness"):
                name = log_member(ctx, phase, repeat, role)
                paths.append(name)
                text = pods_members(ctx, phase)[name].decode("utf-8", errors="replace")
                for number, line in enumerate(text.split("\n"), 1):
                    m = OFFSETFETCH.match(line.rstrip("\r"))
                    if m and m.group(3) == "INVALID" and int(decimal.Decimal(m.group(1)) * 1000) >= stop_ms:
                        partitions.setdefault(int(m.group(2)), []).append((role.split(".")[-1], number))
            found[(phase, repeat)] = {"partitions": dict(sorted(partitions.items())), "members": paths}
    return found


def check_g11(ctx):
    found = scan_p0(ctx)
    for key, expected in P0_TABLE.items():
        expect(found[key]["partitions"] == expected, "G11", f"{key[0]} repeat {key[1]}: the partitions or log lines differ from the pinned table")
    for phase in CONFIGS:
        for x in reps(ctx, phase):
            if x["consumer"]["counts"]["committed_never_processed"] >= 1:
                expect(found[(phase, x["repeat"])]["partitions"], "G11", f"{phase} repeat {x['repeat']} lost messages but has no partition in P0")
    ctx.p0 = found


def check_g12(ctx):
    rows = ctx.rows
    entries = ctx.manifest["C0"]["objects"]
    for obj in rows["objects"]:
        name = ARCHIVE_PREFIX + obj["path"]
        hits = [e for e in entries if e.get("destination_name") == name]
        expect(len(hits) == 1 and hits[0].get("bytes") == obj["bytes"] and hits[0].get("sha256") == obj["sha256"]
               and hits[0].get("state") == "verified" and hits[0].get("gap_code") is None, "G12",
               f"the pinned C0 manifest has no verified entry for {obj['path']} with its bytes and SHA-256")
    never = rows["never_processed"]
    expect(len(never) == ctx.cand["C0"]["repeats"][1]["consumer"]["counts"]["committed_never_processed"]
           and all(x["consumer"]["counts"]["committed_never_processed"] == 0
                   for p in CONFIGS for x in reps(ctx, p) if not (p == "C0" and x["repeat"] == 2)), "G12",
           "the never-processed count differs from the candidates")
    part = rows["partition"]

    def offset_of(phase, repeat):
        found = [e["offset"] for e in reps(ctx, phase)[repeat - 1]["consumer"]["offset_read"]["offsets"] if e["partition"] == part]
        return found[0] if len(found) == 1 else None

    expect(rows["window"]["end"] == offset_of("C0", 2) and rows["window"]["start"] == offset_of("C0", 1), "G12",
           "the window differs from the candidates' offset reads")
    expect(all(rows["window"]["start"] <= o < rows["window"]["end"] and o < rows["successor_first_processed"] for o in never), "G12",
           "a never-processed offset is outside the window or not before the successor's first processed offset")
    got = ctx.cand["C0"]["repeats"][1]["consumer"]["reassignment"]
    expect(rows["reassignment"] == {"microseconds": got["microseconds"], "member": got["member"]}, "G12",
           "the reassignment differs from the C0 repeat 2 candidate")
    expect(part in ctx.p0[("C0", 2)]["partitions"], "G12", "the partition is not in P0 of C0 repeat 2")


# ----------------------------------------------------------------------------------------------
# Rendering


def seconds(values):
    return [v / 1e6 for v in values]


def rng(values, fmt=".3f"):
    values = seconds(values)
    return f"{format(min(values), fmt)} to {format(max(values), fmt)}"


def sec(value):
    return format(value / 1e6, ".3f")


def derived(ctx):
    return {"c1h": rng([x["consumer"]["reassignment"]["microseconds"] for x in reps(ctx, "C1")]),
            "c0t": rng([x["consumer"]["reassignment"]["microseconds"] for x in reps(ctx, "C0")])}


def fill(template, values):
    return template.format(**values)


def table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
    return "\n".join(lines)


def render_row(ctx):
    return fill(README_ROW, derived(ctx))


def results_table(ctx, phase):
    rows = []
    for x in reps(ctx, phase):
        k = x["consumer"]
        c, m, w = k["counts"], k["shutdown_margin"], k["witness_rebalance"]
        rows.append([x["repeat"], x["status"], k["reassignment"]["member"], sec(k["reassignment"]["microseconds"]),
                     str(k["successor_same_partitions"]).lower(), w["assigned"], w["revoked"], w["lost"], sec(w["observed_microseconds"]),
                     c["processed_again"], c["committed_never_processed"], m["shutdown_outcome"], sec(m["receipt_microseconds"]),
                     sec(m["process_end_microseconds"])])
    return table(["Repeat", "Status", "Partitions held by", "Held after (s)", "Same partitions", "Witness assigned", "Witness revoked",
                  "Witness lost", "Observed (s)", "Processed again", "Committed, never processed", "Shutdown outcome",
                  "Receipt margin (s)", "Process end margin (s)"], rows)


def line_cell(partitions):
    cells = []
    for partition, lines in partitions.items():
        parts, last = [], None
        for role, number in lines:
            parts.append(f"{role} {number}" if role != last else str(number))
            last = role
        cells.append(f"{partition}: " + ", ".join(parts))
    return "; ".join(cells)


def p0_table(ctx):
    rows = []
    for phase in CONFIGS:
        for repeat in REPEATS:
            e = ctx.p0[(phase, repeat)]
            roles = {role for lines in e["partitions"].values() for role, _n in lines}
            used = [log_member(ctx, phase, repeat, "subject.successor" if role == "successor" else "witness")
                    for role in ("successor", "witness") if role in roles]
            rows.append([phase, repeat, ", ".join(str(p) for p in e["partitions"]), line_cell(e["partitions"]),
                         "; ".join(f"`{n}`" for n in used)])
    return table(["Configuration", "Repeat", "Partitions with no committed offset when assigned after the stop", "Log lines",
                  "Log members (paths inside the pods artifact)"], rows)


def render_md(ctx, document):
    publication = document["publication"]
    values = derived(ctx)
    rows = ctx.rows
    out = [fill(TITLE, values), "", fill(SUMMARY, values), "", VERDICT_LINE, "", "## In plain words", ""]
    for paragraph in PLAIN_WORDS:
        out += [fill(paragraph, values), ""]

    out += ["## What was tested", "", STOP_LABEL, "", "> " + publication["stop_point"], "", WINDOW_LABEL, "",
            "> " + publication["window_policy"], "", WHAT_TESTED_NOTE, "", WHAT_TESTED_NOTE_2, ""]
    out += ["## What Microsoft and librdkafka say", ""] + MS_ITEMS + [""]
    out += ["## Results by repeat", "", "**C0, no group.instance.id**", "", results_table(ctx, "C0"), "",
            "**C1, shared group.instance.id**", "", results_table(ctx, "C1"), "", RESULTS_SENTENCE, ""]
    out += ["## Hypotheses", ""] + [fill(h, values) for h in HYPOTHESES] + [""]

    out += ["## Messages marked done without being processed", "", "Expected outcome text:", "",
            "> " + ctx.expected_yaml["configurations"]["both"]["committed_never_processed"]["text"], "", DONE_TEXT_1, "",
            table(["Object (under the archive prefix `" + ARCHIVE_PREFIX + "`)", "Bytes", "SHA-256"],
                  [[f"`{o['path']}`", o["bytes"], f"`{o['sha256']}`"] for o in rows["objects"]]), "",
            table(["Time (UTC, 2026-12-03)", "Member", "Row", "Event", "Partition 12"],
                  [[t, MEMBER_NAMES[i], r, e, "-" if d is None else d] for t, i, r, e, d in rows["timeline"]]), "",
            DONE_TEXT_2, "", "Public log evidence:", "", p0_table(ctx), "", DONE_TEXT_3, ""]

    out += ["## Shutdown and partition events", ""]
    body = []
    for phase in CONFIGS:
        for x in reps(ctx, phase):
            k = x["consumer"]
            e, ce = k["partition_events"], k["consumer_errors"]
            fmt = lambda who: f"{e[who]['assigned']}/{e[who]['revoked']}/{e[who]['lost']}"
            body.append([phase, x["repeat"], sec(k["shutdown_margin"]["receipt_microseconds"]),
                         sec(k["shutdown_margin"]["process_end_microseconds"]), 30, ce["subject"], ce["successor"], ce["witness"],
                         fmt("subject"), fmt("successor"), fmt("witness"), k["successor_same_partitions"] and "true" or "false",
                         k["subject_commit_entries_after_stop"]])
    out += [table(["Configuration", "Repeat", "Receipt margin (s)", "Process end margin (s)", "Grace (s)", "Subject consumer errors",
                   "Successor consumer errors", "Witness consumer errors", "Subject assigned/revoked/lost",
                   "Successor assigned/revoked/lost", "Witness assigned/revoked/lost", "Successor same partitions",
                   "Subject commit entries after stop"], body), "", CONSUMER_ERROR_SENTENCE, "", REBALANCE_SENTENCE, ""]

    out += ["## Producer side and broker connections", ""]
    body = []
    for phase in CONFIGS:
        for x in reps(ctx, phase):
            c, b = x["counts"], x["broker_count"]
            body.append([phase, x["repeat"], c["ok"], c["loss"], c["phantom"], c["reported_failure"], c["duplicate"], c["reorder"],
                         b["maximum"], b["first_post_drain"]])
    out += [table(["Configuration", "Repeat", "ok", "loss", "phantom", "reported_failure", "duplicate", "reorder",
                   "Broker connections (maximum)", "Broker connections (first after drain)"], body), "", BROKER_SENTENCE, ""]

    out += ["## Run validity and evidence", ""]
    out += [f"- Run [{RUN_ID_NUM}]({RUN_URL}), attempt 1, event `workflow_dispatch`, ref `main`, head `{HEAD}`, created {RUN_CREATED}, "
            "conclusion `success`.", "- Both candidates are `complete_valid` with no reasons."]
    for phase in CONFIGS:
        rc = ctx.receipt[phase]
        out += [f"- {phase} archive receipt: `archive_complete` true, no gaps, manifest SHA-256 `{rc['manifest']['sha256']}`."]
    out += ["", "Artifacts of the run (each ZIP's SHA-256 is in the JSON `inputs` list):", ""]
    for phase in CONFIGS:
        for kind, artifact_id, name, _key in ARTIFACTS[phase]:
            out += [f"- {phase} {kind}: [{artifact_id}]({RUN_URL}/artifacts/{artifact_id}), `{name}`."]
    out += ["", "Per-repeat stop evidence: the member paths inside each pods artifact.", ""]
    body = []
    for phase in CONFIGS:
        for repeat in REPEATS:
            a, b, c, d = ctx.stop_members[(phase, repeat)]
            body.append([phase, repeat, f"`{a}`", f"`{b}`", f"`{c}`", f"`{d}`"])
    out += [table(["Phase", "Repeat", "pod-stop.json member", "pods.stop.json member", "Successor pods.json member",
                   "Witness pods.json member"], body), "", NODE_SENTENCE, "", f"Artifacts expire {ARTIFACT_EXPIRY}.", ""]

    out += ["## Environment and versions", ""]
    v = publication["versions"]
    out += [
        "- Event Hubs namespace SKU Premium, 1 processing unit and region uksouth, from the Terraform plan lines of the job logs: "
        f"`{LOGS['C0'][1]}.log` (C0) lines {LOG_LINES['C0'][0]}, {LOG_LINES['C0'][1]} and {LOG_LINES['C0'][2]}; "
        f"`{LOGS['C1'][1]}.log` (C1) lines {LOG_LINES['C1'][0]}, {LOG_LINES['C1'][1]} and {LOG_LINES['C1'][2]} "
        "(`sku`, `capacity`, `location`; cited by number and not quoted).",
        "- AKS node size Standard_D4ds_v5 is inferred from `infra/cluster/aks.tf` lines 35, 44 and 51 at the base commit, not captured from the run.",
        f"- Versions: Confluent.Kafka `{v['confluent_kafka']}`, librdkafka `{v['librdkafka']}`, .NET `{v['dotnet']}`, verifier `{v['verifier']}`, workload generator `{v['workload_generator']}`.",
        f"- Source commit: `{HEAD}`.",
    ]
    for phase in CONFIGS:
        t = ctx.cand[phase]["timings"]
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
    lib = "https://github.com/confluentinc/librdkafka/blob/v2.16.0/"
    repo_files = [("src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs", "line 185"),
                  ("src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs", "lines 282 to 288"),
                  ("infra/cluster/aks.tf", "lines 35, 44 and 51")]
    return [
        f"- Run [{RUN_ID_NUM}]({RUN_URL}), its artifacts and job logs, as listed above and in the JSON `inputs`.",
        f"- Scenario definition and expected outcome at the run head: [scenarios/C06/scenario.yaml]({BLOB}scenarios/C06/scenario.yaml) "
        f"(SHA-256 `{SCENARIO_SHA}`; `debug: cgrp` at lines 43 and 47) and [scenarios/C06/expected.yaml]({BLOB}scenarios/C06/expected.yaml) "
        f"(SHA-256 `{EXPECTED_SHA}`).",
        f"- Requirement sources: [issue 680, comment 7402762348]({DECISION_URL}) (the partitions concerned, decision), "
        f"[issue 680, comment 7402770461]({ROWS_URL}) (the extracted rows) and the parent decisions "
        f"[#597 7254869823]({REPO}/issues/597#issuecomment-7254869823), [#597 7235680921]({REPO}/issues/597#issuecomment-7235680921) "
        f"and [#597 7236013792]({REPO}/issues/597#issuecomment-7236013792).",
        "- Archive objects extracted by Hari, with their bytes and SHA-256, as listed in \"Messages marked done without being processed\".",
        f"- librdkafka v2.16.0 [`CONFIGURATION.md`]({lib}CONFIGURATION.md) lines 129 and 206, [`INTRODUCTION.md`]({lib}INTRODUCTION.md) "
        f"lines 1648 to 1651, 1655, 1681 to 1683 and 1688 to 1691, [`src/rdkafka_assignment.c`]({lib}src/rdkafka_assignment.c) lines 215 to 220 "
        "(SHA-256 `315e5b2a8ca68c974c9048ac8647aee6202d2e84a3c5215b05871a2d49fecb6f`; source text, not documentation) and "
        f"[`src/rdkafka.h`]({lib}src/rdkafka.h) line 3918 (SHA-256 `09f5d9bf81240b985d1adb83d1cb4e84faa7d0591de01478b2a47e776550cd1a`).",
        "- Microsoft, [Apache Kafka client configurations for Azure Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations) "
        "and [Frequently asked questions - Event Hubs for Apache Kafka](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-frequently-asked-questions), read 2026-12-04.",
        f"- This repository at `{BASE}`: " + "; ".join(f"[`{p.rsplit('/', 1)[-1]}`]({BLOB}{p}) {l}" for p, l in repo_files)
        + f"; docs/blueprint.md lines 1227 and 1334.",
        f"- C5 mutation run [{MUTATION_RUN}]({REPO}/actions/runs/{MUTATION_RUN}) and its `summary.json`, as in Mutation acceptance.",
        "- Generator and receipt: [make_results.py](../../docs/operations/evidence/issue-680-c06-verdict/make_results.py) and "
        "[receipt.md](../../docs/operations/evidence/issue-680-c06-verdict/receipt.md).",
    ]


def build_publication(ctx):
    cands = ctx.cand
    assess = ctx.expected_yaml["assessment_rules"]
    inputs = []
    for key in ZIP_KEYS:
        if key == "c5":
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
    inputs.append({"name": EXPECTED_PATH, "source": f"working tree, equal to {HEAD}; the expected outcome the run was judged against", "sha256": EXPECTED_SHA})
    inputs.append({"name": SCENARIO_PATH, "source": f"working tree, equal to {HEAD}", "sha256": SCENARIO_SHA})

    got = dict(zip([name for name, _ in PINNED], recompute(ctx)))
    rows = ctx.rows
    entries = {p: [{"repeat": n, "partitions": list(ctx.p0[(p, n)]["partitions"]),
                    "lines": [{"partition": part, "member": role, "line": line}
                              for part, lines in ctx.p0[(p, n)]["partitions"].items() for role, line in lines]} for n in REPEATS]
               for p in CONFIGS}
    per = lambda fn: {p: [fn(x) for x in reps(ctx, p)] for p in CONFIGS}
    publication = {
        "item": "C06",
        "workload": "synthetic",
        "run": {"workflow_run_id": RUN_ID_NUM, "attempt": 1, "event": "workflow_dispatch", "ref": "main", "head_sha": HEAD,
                "created_at": RUN_CREATED, "conclusion": "success", "run_id": RUN_ID},
        "expected_outcome": {"path": EXPECTED_PATH, "sha256": EXPECTED_SHA},
        "scenario_definition": {"path": SCENARIO_PATH, "sha256": SCENARIO_SHA},
        "proposed_verdict": got["verdict"],
        "rule": "scenarios/C06/expected.yaml verdict.confirmed_when: H1 and H2 each hold.",
        "stop_point": assess["stop_point"],
        "window_policy": assess["window_policy"],
        "hypotheses": {
            "H1_static_successor_rejoins_without_rebalance": {"configuration": "C1", "result": got["configurations.C1.H1_static_successor_rejoins_without_rebalance"],
                                                              "below_microseconds": BOUND},
            "H2_dynamic_stop_rebalances": {"configuration": "C0", "result": got["configurations.C0.H2_dynamic_stop_rebalances"],
                                           "below_microseconds": BOUND},
        },
        "successor_late": {"C1": {"finding": got["configurations.C1.successor_late"] is not None,
                                  "repeats": got["configurations.C1.successor_late"] or []}, "separate_line": True},
        "committed_never_processed": {
            "finding": got["both.committed_never_processed"] is not None, "separate_line": True,
            "C0": [x["consumer"]["counts"]["committed_never_processed"] for x in reps(ctx, "C0")],
            "C1": [x["consumer"]["counts"]["committed_never_processed"] for x in reps(ctx, "C1")],
            "partitions_concerned": [{"configuration": "C0", "repeat": 2, "partition": rows["partition"],
                                      "never_processed_offsets": rows["never_processed"], "window": rows["window"]}],
            "extracted_rows": {
                "decision": DECISION_URL, "rows": ROWS_URL,
                "extracted_by": "Hari, by hand, from the private run-evidence archive",
                "verified_by": "the control session, SHA-256 against archive-manifest.json; the generator checks the four entries in the pinned manifest",
                "reread_by_implementer": False,
                "objects": [{"path": o["path"], "bytes": o["bytes"], "sha256": o["sha256"]} for o in rows["objects"]],
                "timeline": [{"time": t, "instance": i, "rows": r, "event": e, "partition_12": d} for t, i, r, e, d in rows["timeline"]]},
            "partition_evidence": {"rule": "items/680/plan-c06-verdict.md section 4.3.2", "inference": True, "entries": entries}},
        "processed_again": {"mode": "recorded_only", "C0": got["both.processed_again"]["C0"], "C1": got["both.processed_again"]["C1"]},
        "reassignment": {"mode": "recorded_only", "separate_line": True,
                         **{p: [{"repeat": x["repeat"], "microseconds": x["consumer"]["reassignment"]["microseconds"],
                                 "member": x["consumer"]["reassignment"]["member"]} for x in reps(ctx, p)] for p in CONFIGS}},
        "witness_rebalance": per(lambda x: {"repeat": x["repeat"], **x["consumer"]["witness_rebalance"]}),
        "shutdown_margin": {"mode": "recorded_only", "separate_line": True, "grace_seconds": 30,
                            **per(lambda x: {"repeat": x["repeat"], "shutdown_outcome": x["consumer"]["shutdown_margin"]["shutdown_outcome"],
                                             "receipt_microseconds": x["consumer"]["shutdown_margin"]["receipt_microseconds"],
                                             "process_end_microseconds": x["consumer"]["shutdown_margin"]["process_end_microseconds"]})},
        "consumer_errors": per(lambda x: {"repeat": x["repeat"], **{k: x["consumer"]["consumer_errors"][k] for k in ("subject", "successor", "witness")}}),
        "partition_events": per(lambda x: {"repeat": x["repeat"], "partition_events": x["consumer"]["partition_events"],
                                           "successor_same_partitions": x["consumer"]["successor_same_partitions"],
                                           "subject_commit_entries_after_stop": x["consumer"]["subject_commit_entries_after_stop"]}),
        "archives": {p: {"archive_complete": ctx.receipt[p]["archive_complete"], "gaps": ctx.receipt[p]["gaps"],
                         "manifest_sha256": ctx.receipt[p]["manifest"]["sha256"]} for p in CONFIGS},
        "pod_stop": {p: [{"repeat": n, "issued_at": ctx.stop[(p, n)]["issued_at"], "finished_at": ctx.stop[(p, n)]["terminated"]["finished_at"],
                          "exit_code": ctx.stop[(p, n)]["terminated"]["exit_code"], "node": ctx.stop[(p, n)]["node"]} for n in REPEATS]
                     for p in CONFIGS},
        "producer_counts": per(lambda x: {"repeat": x["repeat"], **{k: x["counts"][k] for k in ("ok", "loss", "phantom", "reported_failure", "duplicate", "reorder")}}),
        "broker_connection_counts": per(lambda x: {"repeat": x["repeat"], **{k: x["broker_count"][k] for k in ("role", "maximum", "first_post_drain", "lower_bound")}}),
        "environment": {"namespace_sku": "Premium", "processing_units": 1, "region": "uksouth", "node_size": "Standard_D4ds_v5",
                        "node_size_source": "inferred from infra/cluster/aks.tf lines 35, 44 and 51 at the base commit; not captured by the run"},
        "versions": cands["C0"]["versions"],
        "mutation_acceptance": {"workflow_run_id": MUTATION_RUN, "commit": ctx.summary["commit"], "measurement_complete": ctx.summary["measurement_complete"],
                                "break_passed": ctx.summary["break_passed"], "summary_sha256": MUTATION_SUMMARY_SHA,
                                "relevance_check": {"base": MUTATION_COMMIT, "head": HEAD, "status": "not_applicable"}},
        "inputs": inputs,
    }
    return {"publication": publication, "candidates": {"C0": cands["C0"], "C1": cands["C1"]}}


def check_g8(md, row):
    expect(md.isascii() and row.isascii(), "G8", "the rendered report or README row has a byte outside ASCII")


def check_g9(ctx, md, row):
    values = derived(ctx)
    opening = fill(TITLE, values) + "\n\n" + fill(SUMMARY, values) + "\n\n" + VERDICT_LINE + "\n\n## In plain words\n\n"
    expect(md.startswith(opening), "G9", "the report opening differs from the title, summary, verdict line and plain-words heading")
    before = md[:md.index("\n## In plain words\n")]
    expect(not any(term in before for term in VERIFIER_TERMS), "G9", "a verifier term appears before the plain words")
    expect(md.index("\n## In plain words\n") < md.index("\n## What was tested\n"), "G9", "the plain words do not come before the first verifier section")
    position = md.index("\n## In plain words\n")
    for number, paragraph in enumerate(PLAIN_WORDS, 1):
        text = fill(paragraph, values)
        at = md.find(text + "\n\n", position)
        expect(at >= 0, "G9", f"plain-words paragraph {number} is missing or out of order")
        position = at + len(text)
    assess = ctx.expected_yaml["assessment_rules"]
    required = [WHAT_TESTED_NOTE, WHAT_TESTED_NOTE_2, "> " + assess["stop_point"], "> " + assess["window_policy"], RESULTS_SENTENCE,
                DONE_TEXT_1, DONE_TEXT_2, DONE_TEXT_3, BROKER_SENTENCE, NODE_SENTENCE, MUTATION_SENTENCE, REBALANCE_SENTENCE,
                "> " + ctx.expected_yaml["configurations"]["both"]["committed_never_processed"]["text"]]
    required += MS_ITEMS + [fill(h, values) for h in HYPOTHESES] + NOT_TESTED
    for text in required:
        expect(text in md, "G9", f"required text is missing: {text[:60]}")
    expect(row.startswith("| C06 |"), "G9", "the README row does not start with the C06 cell")


# ----------------------------------------------------------------------------------------------
# Pipeline


def new_context(raw):
    ctx = Ctx()
    ctx.raw = raw
    ctx.working_expected = (ROOT / EXPECTED_PATH).read_bytes()
    ctx.working_scenario = (ROOT / SCENARIO_PATH).read_bytes()
    return ctx


def pipeline(raw, mode="render", hooks=None, committed=None):
    hooks = hooks or {}

    def hook(stage, *args):
        if stage in hooks:
            hooks[stage](*args)

    ctx = new_context(raw)
    hook("raw", ctx)
    hook("working", ctx)
    check_g1_files(ctx)
    ctx.members = {key: open_zip(raw[key], key) for key in ZIP_KEYS}
    hook("members", ctx)
    check_g1_members(ctx)
    parse(ctx)
    hook("parsed", ctx)
    check_g2(ctx)
    check_g3(ctx)
    check_g4(ctx)
    check_g5(ctx)
    check_g10(ctx)
    check_g11(ctx)
    check_g12(ctx)
    document = build_publication(ctx)
    md_box = [render_md(ctx, document)]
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
    return result


def read_committed():
    readme = (ROOT / "README.md").read_text(encoding="utf-8").split("\n")
    return {
        "md": (ROOT / MD_PATH).read_text(encoding="utf-8") if (ROOT / MD_PATH).exists() else "",
        "json": (ROOT / JSON_PATH).read_text(encoding="utf-8") if (ROOT / JSON_PATH).exists() else "",
        "readme": readme[README_LINE - 1],
    }


def write_outputs(result):
    readme_path = ROOT / "README.md"
    lines = readme_path.read_text(encoding="utf-8").split("\n")
    expect(lines[README_LINE - 1].startswith("| C06 |"), "G1", f"README.md line {README_LINE} is not the C06 row")
    (ROOT / "results" / "C06").mkdir(parents=True, exist_ok=True)
    (ROOT / MD_PATH).write_text(result["md"], encoding="utf-8", newline="\n")
    (ROOT / JSON_PATH).write_text(result["json"], encoding="utf-8", newline="\n")
    lines[README_LINE - 1] = result["row"]
    readme_path.write_text("\n".join(lines), encoding="utf-8", newline="\n")


# ----------------------------------------------------------------------------------------------
# Self-test: each case changes one value in memory and must fail at its named check (plan section 7).


def flip(data, index=10):
    buffer = bytearray(data)
    buffer[index] ^= 1
    return bytes(buffer)


def case_table():
    """Each case: (name, expected check code or None, expected message prefix or None, hooks, mode)."""

    def at(stage, fn):
        return {stage: fn}

    def rep(ctx, phase, number):
        return ctx.cand[phase]["repeats"][number - 1]

    def reassign(phase, number, value):
        return at("parsed", lambda ctx: rep(ctx, phase, number)["consumer"]["reassignment"].__setitem__("microseconds", value))

    def consumer_set(phase, number, key, value):
        return at("parsed", lambda ctx: rep(ctx, phase, number)["consumer"].__setitem__(key, value))

    def witness_set(phase, number, **changes):
        return at("parsed", lambda ctx: rep(ctx, phase, number)["consumer"]["witness_rebalance"].update(changes))

    def h1_null(ctx):
        rep(ctx, "C1", 1)["consumer"]["reassignment"].update({"microseconds": None, "unavailable_reason": "different_nodes"})

    def cnp_zero(ctx):
        counts = rep(ctx, "C0", 2)["consumer"]["counts"]
        counts["processed_once"] += counts["committed_never_processed"]
        counts["committed_never_processed"] = 0

    def processed_again_one(ctx):
        counts = rep(ctx, "C1", 1)["consumer"]["counts"]
        counts["processed_again"] = counts["processed_again_extra_rows"] = 1
        counts["processed_once"] -= 1

    def offsets_short(ctx):
        rep(ctx, "C0", 1)["consumer"]["offset_read"]["offsets"].pop()

    def count_sum_short(ctx):
        counts = rep(ctx, "C0", 3)["consumer"]["counts"]
        expect(counts["processed_once"] == 600, "SELFTEST", "C0 repeat 3 processed_once is not 600")
        counts["processed_once"] = 599

    def manifest_gap(ctx):
        ctx.manifest["C1"]["objects"][0]["gap_code"] = "x"

    def successor_exit(ctx):
        ctx.successor_pods[("C1", 2)]["items"][0]["status"]["containerStatuses"][0]["state"]["terminated"]["exitCode"] = 1

    def line_removed(ctx):
        name = log_member(ctx, "C0", 2, "witness")
        lines = ctx.members["c0pods"][name].decode("utf-8").split("\n")
        expect(OFFSETFETCH.match(lines[1257].rstrip("\r")) is not None, "SELFTEST", "C0 repeat 2 witness line 1258 is not an OFFSETFETCH line")
        lines[1257] = ""
        ctx.members["c0pods"][name] = "\n".join(lines).encode("utf-8")

    def object_missing(ctx):
        name = ARCHIVE_PREFIX + ROWS["objects"][0]["path"]
        ctx.manifest["C0"]["objects"] = [e for e in ctx.manifest["C0"]["objects"] if e.get("destination_name") != name]

    def object_hash(ctx):
        name = ARCHIVE_PREFIX + ROWS["objects"][3]["path"]
        next(e for e in ctx.manifest["C0"]["objects"] if e.get("destination_name") == name)["sha256"] = "0" * 64

    def rows_set(key, value):
        return at("parsed", lambda ctx: ctx.rows.__setitem__(key, value))

    def md_replace(old, new):
        def apply(box):
            expect(old in box[0], "SELFTEST", f"case text not found: {old[:40]}")
            box[0] = box[0].replace(old, new, 1)

        return {"md": apply}

    def committed_edit(files):
        expect("| 1 | complete_valid |" in files["md"], "SELFTEST", "committed report has no repeat 1 row")
        files["md"] = files["md"].replace("| 1 | complete_valid |", "| 1 | complete_invalid |", 1)

    def pods_change(store, phase, repeat, change):
        return at("parsed", lambda ctx: change(getattr(ctx, store)[(phase, repeat)]))

    def raw_flip(key):
        return at("raw", lambda ctx: ctx.raw.__setitem__(key, flip(ctx.raw[key])))

    members = lambda key, member: at("members", lambda ctx: ctx.members[key].__setitem__(member, flip(ctx.members[key][member])))
    h1_name = "configurations.C1.H1_static_successor_rejoins_without_rebalance"
    h2_name = "configurations.C0.H2_dynamic_stop_rebalances"
    return [
        ("hash_c0_candidate", "G1", None, members("c0cand", "candidate.json")),
        ("expected_yaml_edit", "G1", None, at("working", lambda ctx: setattr(ctx, "working_expected", flip(ctx.working_expected)))),
        ("mutation_hash", "G1", None, members("c5", "summary.json")),
        ("pods_hash", "G1", None, raw_flip("c0pods")),
        ("c1_repeat_status", "G2", None, at("parsed", lambda ctx: rep(ctx, "C1", 3)["consumer"].__setitem__("status", "incomplete"))),
        ("versions_differ", "G2", None, at("parsed", lambda ctx: ctx.cand["C1"]["versions"].__setitem__("librdkafka", "2.15.0"))),
        ("h1_at_bound", "G3", f"{h1_name} inconclusive, expected holds", reassign("C1", 5, BOUND)),
        ("h1_below_bound", "G3", "both.reassignment", reassign("C1", 5, BOUND - 1)),
        ("h1_witness_event", "G3", f"{h1_name} contradicted, expected holds", witness_set("C1", 2, revoked=1)),
        ("h1_short_window", "G3", f"{h1_name} inconclusive, expected holds", witness_set("C1", 2, observed_microseconds=BOUND - 1)),
        ("h1_member_witness", "G3", f"{h1_name} inconclusive, expected holds",
         at("parsed", lambda ctx: rep(ctx, "C1", 1)["consumer"]["reassignment"].__setitem__("member", "witness"))),
        ("h1_not_same", "G3", f"{h1_name} inconclusive, expected holds", consumer_set("C1", 4, "successor_same_partitions", False)),
        ("h1_null", "G3", f"{h1_name} inconclusive, expected holds", at("parsed", h1_null)),
        ("h2_at_bound", "G3", f"{h2_name} inconclusive, expected holds", reassign("C0", 4, BOUND)),
        ("h2_below_bound", "G3", "both.reassignment", reassign("C0", 4, BOUND - 1)),
        ("h2_no_assign", "G3", f"{h2_name} contradicted, expected holds", witness_set("C0", 3, assigned=0, revoked=0, lost=0, observed_microseconds=BOUND)),
        ("h2_assign_one", "G3", "witness_rebalance", witness_set("C0", 3, assigned=1)),
        ("h2_member_successor", "G3", f"{h2_name} inconclusive, expected holds",
         at("parsed", lambda ctx: rep(ctx, "C0", 2)["consumer"]["reassignment"].__setitem__("member", "successor"))),
        ("cnp_zero", "G3", "both.committed_never_processed", at("parsed", cnp_zero)),
        ("processed_again_one", "G3", "both.processed_again", at("parsed", processed_again_one)),
        ("margin_changed", "G3", "both.shutdown_margin",
         at("parsed", lambda ctx: rep(ctx, "C1", 3)["consumer"]["shutdown_margin"].__setitem__("process_end_microseconds", -357846))),
        ("error_counted", "G3", "both.consumer_errors",
         at("parsed", lambda ctx: rep(ctx, "C0", 1)["consumer"]["consumer_errors"].__setitem__("successor", 1))),
        ("kill_count_set", "G3", "precondition 1", consumer_set("C1", 4, "kill_count", 1)),
        ("offsets_short", "G3", "precondition 1", at("parsed", offsets_short)),
        ("count_sum_short", "G3", "precondition 2", at("parsed", count_sum_short)),
        ("delete_failed", "G3", "precondition 3", pods_change("stop", "C0", 2, lambda d: d.__setitem__("delete_exit_code", 1))),
        ("successor_exit", "G3", "precondition 3", at("parsed", successor_exit)),
        ("node_split", "G3", "precondition 3",
         pods_change("witness_pods", "C1", 1, lambda d: d["items"][0]["spec"].__setitem__("nodeName", "another-node"))),
        ("manifest_gap", "G3", "precondition 4", at("parsed", manifest_gap)),
        ("root_sum", "G4", None, at("parsed", lambda ctx: ctx.cand["C0"]["consumer"]["counts"].__setitem__("committed_never_processed", 1))),
        ("archive_gap", "G5", None, at("parsed", lambda ctx: ctx.receipt["C0"].__setitem__("gaps", ["x"]))),
        ("receipt_phase", "G5", None, at("parsed", lambda ctx: ctx.receipt["C1"]["identity"].__setitem__("phase", "C0"))),
        ("mutation_incomplete", "G10", None, at("parsed", lambda ctx: ctx.summary.__setitem__("measurement_complete", False))),
        ("mutation_commit", "G10", None, at("parsed", lambda ctx: ctx.summary.__setitem__("commit", "9cb8e4907db9a0fbe6e886b32b999ce1cfba424e"))),
        ("p0_line_removed", "G11", None, at("parsed", line_removed)),
        ("p0_before_stop", "G11", None, pods_change("stop", "C0", 2, lambda d: d.__setitem__("issued_at", "2026-12-03T21:37:56.300Z"))),
        ("p0_at_stop", "NOT_G11", None, pods_change("stop", "C0", 2, lambda d: d.__setitem__("issued_at", "2026-12-03T21:37:56.290Z"))),
        ("rows_object_missing", "G12", None, at("parsed", object_missing)),
        ("rows_object_hash", "G12", None, at("parsed", object_hash)),
        ("rows_offsets_extra", "G12", None, rows_set("never_processed", [15, 16, 17])),
        ("rows_window_end", "G12", None, rows_set("window", {"start": 15, "end": 31})),
        ("rows_window_start", "G12", None, rows_set("window", {"start": 14, "end": 30})),
        ("rows_offset_below_start", "G12", None, rows_set("never_processed", [14, 16])),
        ("rows_reassignment", "G12", None, rows_set("reassignment", {"microseconds": 738090, "member": "witness"})),
        ("rows_partition", "G12", None, rows_set("partition", 5)),
        ("non_ascii", "G8", None, md_replace("## Sources", "## Sources " + chr(0x2013))),
        ("verifier_term_early", "G9", "the report opening differs", md_replace("In run 47200909496 on", "In run 47200909496 reassignment on")),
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
    cases = case_table()
    print(f"{len(cases)} cases")
    for name, code, prefix, hooks in cases:
        mode = "check" if code == "G7" else "render"
        try:
            pipeline(copy.deepcopy(raw), mode=mode, hooks=hooks)
        except Fail as error:
            if code == "NOT_G11":
                ok = error.code != "G11"
            else:
                ok = error.code == code and (prefix is None or error.text.startswith(prefix))
            if ok:
                print(f"PASS {name}")
            else:
                print(f"FAIL {name}: failed at {error.code}, expected {code} {prefix or ''}: {error}")
                problems += 1
        else:
            if code == "NOT_G11":
                print(f"PASS {name}")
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
