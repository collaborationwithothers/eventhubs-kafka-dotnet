#!/usr/bin/env python3
"""Writes the C04 evidence pack and verdict inputs for run 47620005983.

Run it with `python3 -I`. The inputs are the artifacts and job logs of the run and the mutation summary of
the accepted C5 mutation run 47582836865, all downloaded to one directory outside the repository
(INPUT_FILES names the files). The partition rows of plan section 4.4 are not inputs: they are constants
checked by G11 against the candidates.

  make_results.py --inputs DIR               check everything, then write results/C04/2026-12-06.json and .md
                                             and README.md line 33, and print the README row
  make_results.py --inputs DIR --check       re-render and require byte equality with the committed files
  make_results.py --inputs DIR --self-test   run the real inputs, then each single-change case; each must
                                             fail at its named check

Checks run in this order: G1 (hashes), G2, G3 (preconditions first), G4, G5, G6, G10, G11, then rendering, G8
and G9 on the rendered files, and G7 (byte equality with the committed files) only with --check. G12 is not
used. A failure prints `FAIL G<n>: <reason>` and exits 1. The generator reads no network and holds no secret.
"""

import argparse
import copy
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
RUN_ID_NUM = 47620005983
RUN_URL = f"{REPO}/actions/runs/{RUN_ID_NUM}"
RUN_ID = "c04-47620005983-1"
HEAD = "d6cecec5e7b76fbfb7d982d499d22a9d1f5605e8"
BASE = "3e91b3b7e5d3b97c902f7c45accc42a7b16334f7"  # the plan's base commit
MUTATION_RUN = 47582836865
MUTATION_ARTIFACT = 15960763792
MUTATION_COMMIT = "8ecbbe26c0b180d97ed6a1fe54a58bb672a35788"
MUTATION_ZIP_SHA = "c89b1d52114f4ed0b5c284852ca46196859511844324a4eb82ac422ad7ceab61"
MUTATION_SUMMARY_SHA = "443588b8c8de9cc07fd73863356dcdb8285c3e70e2aa499ee67bced511569251"
JSON_PATH = "results/C04/2026-12-06.json"
MD_PATH = "results/C04/2026-12-06.md"
README_LINE = 33
ARTIFACT_EXPIRY = "2027-03-06T06:51:41Z"
RUN_CREATED = "2026-12-06T06:51:40Z"
DECISION_URL = f"{REPO}/issues/782#issuecomment-7456358983"
DOWNLOAD_URL = f"{REPO}/issues/782#issuecomment-7456397026"
ROWS_URL = f"{REPO}/issues/782#issuecomment-7456994684"

EXPECTED_PATH = "scenarios/C04/expected.yaml"
EXPECTED_SHA = "15ecedd227dbdb410c04164b55325026fab8b81c99ef92f1fc04a7a042801abe"
SCENARIO_PATH = "scenarios/C04/scenario.yaml"
SCENARIO_SHA = "84ad9201f16759b2d984761012c4c489089d7a5a8127060dbb76a135bfaff1f9"
CONFIGS = ("C0", "C1")
REPEATS = [1, 2, 3, 4, 5]
PRODUCER_OK = 1320

# Input files: key -> (file name in the inputs directory, SHA-256).
INPUT_FILES = {
    "c0cand": ("c04-C0-candidate.zip", "af950b62e62331368308efcefed2e796c230ee1c7978e3676c6348c63a20b04b"),
    "c1cand": ("c04-C1-candidate.zip", "a5fd9b34bc5f0abcb53b9d960da95832c6fbf9db6866772c61635ac5eb4abf9d"),
    "c0arch": ("c04-C0-archive.zip", "582dde23b519082b4ea91047f1388239778849cdae71371b599e9ab436d87812"),
    "c1arch": ("c04-C1-archive.zip", "82a812dbaaf47ba4a4d19ec00a13b5a9da1a299289a0273ea6c0b62efc035e5f"),
    "c0pods": ("c04-C0-pods.zip", "ced77a25a67fdb2bd2088e9af34f1d1742fdd189d29df8fbfd13e65664cad3c5"),
    "c1pods": ("c04-C1-pods.zip", "299e301fd119284b3bc4391cad026784883872a5453ac4fcb3272bfb18551137"),
    "c0log": ("probe.log", "01be97f87260b521cbd2eeb06679e6fa5c169d1376abac56528e97ba1085ce1e"),
    "c1log": ("full-C3.log", "81c675ecddefbb802b99b5c959f198112307c0348e1dbff999a6c911ae73ae89"),
    "c5": ("c5-summary.zip", MUTATION_ZIP_SHA),
}
ZIP_KEYS = ("c0cand", "c1cand", "c0arch", "c1arch", "c0pods", "c1pods", "c5")
C0_MANIFEST_SHA = "4cea1d104abcbd227680d0dc7b6d20902fcc1edf4ffd74ff6ce662b5a5c164d2"
C1_MANIFEST_SHA = "776aedc752de948a487574d87bddad90cd6e5b9110094b2e297fd6546d141f52"
MEMBER_PINS = {
    ("c0cand", "candidate.json"): "7c356c52b423873a1052bc6e1d89052f22ff2035420ccaf6586658dc533534c5",
    ("c1cand", "candidate.json"): "2858ee4781d5f26660b6e3a02103dc211678da4281d4d51764942b300f20f098",
    ("c0arch", "archive-receipt.json"): "898cc276d9aa74d09b71421e20b094ee4429f698441589678fff3f786bc2c305",
    ("c0arch", "archive-manifest.json"): C0_MANIFEST_SHA,
    ("c1arch", "archive-receipt.json"): "fa4d469235fc228415679964ddedc3f1301bbfb870e868a22365c798fbd93555",
    ("c1arch", "archive-manifest.json"): C1_MANIFEST_SHA,
    ("c5", "summary.json"): MUTATION_SUMMARY_SHA,
}
PAUSE_PINS = {
    1: "1210ecffcb64573a0ade34dac5e09491d0d7acbb3af33a5a25251249f043eeb4",
    2: "ae3e05b9bb9f4163867715de93dc20f60adf3512210c2c184c4a9aad477e5b84",
    3: "3baddb91919ce9002934b936354490b1801a801ea16a5c8a877eb28c2b853c11",
    4: "8dcf63dfbaa8a996d825ad555a62ad62c5fa3c7c999bd20bbbfd60ab55333df2",
    5: "0d0cdbc11b25895132860c83325d0d0b1e49fc5ce39f13e147ece776d190d94f",
}
ARTIFACTS = {
    "C0": [("candidate", 15977486598, "c04-C0-candidate-47620005983-1", "c0cand"),
           ("archive", 15978357033, "c04-C0-archive-47620005983-1", "c0arch"),
           ("pods", 15977935203, "c04-C0-pods-47620005983-1", "c0pods")],
    "C1": [("candidate", 15981205527, "c04-C1-candidate-47620005983-1", "c1cand"),
           ("archive", 15981595696, "c04-C1-archive-47620005983-1", "c1arch"),
           ("pods", 15980493608, "c04-C1-pods-47620005983-1", "c1pods")],
}
LOGS = {"C0": (145988724324, "probe", "c0log"), "C1": (146012685303, "full-C3", "c1log")}
# Log line numbers of the Terraform plan lines (sku, capacity, location), cited by number and never quoted.
LOG_LINES = {"C0": (1600, 1585, 1594), "C1": (1412, 1397, 1406)}

# Plan section 4.2: pinned outcomes in the order G3 compares them.
EVENTS_LOOP = {"assigned": 4, "revoked": 4, "lost": 0}
SUBJECT_LOOP = {"assigned": 2, "revoked": 0, "lost": 2}
ZERO_ERRORS = {"C0": [{"witness": 0, "subject_1": 0, "subject_2": 0, "subject_3": 0}] * 5,
               "C1": [{"witness": 0, "subject_1": 0}] * 5}
PINNED = [
    ("configurations.C0.H1_restart_rebalances", "holds"),
    ("configurations.C1.H2_low_timeout_rebalances",
     {"loop_repeats": [1, 2, 3, 4, 5], "witness": [EVENTS_LOOP] * 5, "subject_1": [SUBJECT_LOOP] * 5}),
    ("configurations.C1.H3_no_error_during_loop", "holds"),
    ("configurations.C1.records_during_c1",
     {"processed_once": [1306, 1313, 1313, 1314, 1317], "processed_again": [9, 3, 3, 3, 3]}),
    ("both.committed_never_processed",
     {"finding": True, "C0": [366, 391, 381, 396, 391], "C1": [5, 4, 4, 3, 0]}),
    ("both.processed_again", {"C0": [24, 28, 23, 24, 25], "C1": [9, 3, 3, 3, 3]}),
    ("both.consumer_errors", ZERO_ERRORS),
    ("verdict", "confirmed"),
    ("restart_rebalance", [
        [(2, 33336221, 1, 1, 0), (3, 46647655, 1, 1, 0)],
        [(2, 46597068, 1, 1, 0), (3, 44586642, 1, 1, 0)],
        [(2, 41941566, 1, 1, 0), (3, 45768120, 1, 1, 0)],
        [(2, 47791474, 1, 1, 0), (3, 45550628, 1, 1, 0)],
        [(2, 46299927, 1, 1, 0), (3, 44358328, 1, 1, 0)]]),
    ("rebalance_events", {
        "C0": [{"witness": {"assigned": 3, "revoked": 3, "lost": 0},
                **{f"subject_{i}": {"assigned": 0, "revoked": 0, "lost": 0} for i in (1, 2, 3)}}] * 5,
        "C1": [{"witness": EVENTS_LOOP, "subject_1": SUBJECT_LOOP}] * 5}),
    ("kill_count", {"C0": [20] * 5, "C1": [None] * 5}),
    ("stop_length_seconds", [[15.966, 14.972], [14.743, 14.715], [14.825, 14.729], [14.797, 14.989], [14.899, 14.654]]),
]

# Plan section 4.4: partition rows, pinned as posted in control action 7456994684, and their totals.
ROW_TEXT = {
    ("C0", 1): "0: 25, 1: 25, 2: 20, 3: 30, 4: 25, 5: 20, 6: 20, 8: 21, 9: 15, 10: 20, 12: 15, 13: 15, 14: 15, 15: 20, 16: 5, 19: 10, 20: 15, 22: 15, 23: 5, 24: 15, 28: 10, 31: 5",
    ("C0", 2): "0: 30, 1: 25, 2: 20, 3: 30, 5: 20, 6: 20, 8: 21, 9: 15, 10: 20, 12: 20, 13: 15, 14: 15, 15: 25, 16: 10, 19: 10, 20: 15, 21: 10, 22: 5, 23: 20, 24: 15, 27: 15, 28: 10, 31: 5",
    ("C0", 3): "0: 25, 1: 25, 2: 20, 3: 30, 5: 20, 6: 20, 8: 21, 9: 15, 10: 20, 12: 20, 13: 15, 14: 15, 15: 25, 16: 10, 19: 10, 20: 15, 21: 5, 22: 5, 23: 20, 24: 15, 27: 15, 28: 10, 31: 5",
    ("C0", 4): "0: 30, 1: 25, 2: 25, 3: 30, 5: 20, 6: 20, 8: 21, 9: 15, 10: 20, 12: 20, 13: 15, 14: 15, 15: 25, 16: 10, 19: 10, 20: 15, 21: 10, 22: 5, 23: 20, 24: 15, 27: 15, 28: 10, 31: 5",
    ("C0", 5): "0: 30, 1: 25, 2: 20, 3: 30, 5: 20, 6: 20, 8: 21, 9: 15, 10: 20, 12: 20, 13: 15, 14: 15, 15: 25, 16: 10, 19: 10, 20: 15, 21: 10, 22: 5, 23: 20, 24: 15, 27: 15, 28: 10, 31: 5",
    ("C1", 1): "12: 5",
    ("C1", 2): "12: 4",
    ("C1", 3): "12: 4",
    ("C1", 4): "12: 3",
}
ROW_TOTALS = {("C0", 1): 366, ("C0", 2): 391, ("C0", 3): 381, ("C0", 4): 396, ("C0", 5): 391,
              ("C1", 1): 5, ("C1", 2): 4, ("C1", 3): 4, ("C1", 4): 3, ("C1", 5): 0}


def parse_rows(text):
    return [(int(a), int(b)) for a, b in (part.split(": ") for part in text.split(", "))]


ROWS = {key: {"total": ROW_TOTALS[key], "partitions": parse_rows(text)} for key, text in ROW_TEXT.items()}
ROWS[("C1", 5)] = {"total": 0, "partitions": []}

TITLE = (
    "# C04: a consumer at session.timeout.ms 6000 whose process was stopped twice lost its partitions twice and the "
    "other member's partitions were revoked 4 times, with no consumer error in five repeats; each restart of a "
    "crashing consumer caused a rebalance"
)
SUMMARY = (
    "In run 47620005983 on Event Hubs Premium, five repeats tested each of two settings with a synthetic load: a "
    "consumer that killed itself after 20 messages and was started again twice as a new Job (C0), and a consumer at "
    "`session.timeout.ms` 6000 whose process the workflow stopped twice, for {c1stop} s as measured, beside a second "
    "member at the baseline 30000 (C1). Each restart was followed by a rebalance the other member saw, and in C1 the "
    "stopped consumer lost its partitions twice and the other member's partitions were revoked 4 times in every "
    "repeat, with no consumer error recorded by any member, so the proposed verdict is `confirmed` for the guide's "
    "statement that constant rebalancing raises no error. The rebalances in C1 were induced by stopping the process, "
    "so the run does not show that a low session timeout alone causes a self-sustaining loop; separately, messages "
    "were marked done without being processed in 9 of the 10 repeats, which does not change the verdict."
)
VERDICT_LINE = "Proposed verdict: `confirmed`."
PLAIN_WORDS = [
    "**What was tested.** Microsoft's troubleshooting guide says consumers that get no records and constantly "
    "rebalance raise no exception or error, and that a `session.timeout.ms` below 30000 could cause time-outs, then "
    "rebalances, then more time-outs. Two consumers share a group: the subject and the witness. In the first setting "
    "(C0) the subject kills itself after its 20th message, and the workflow starts it again as a new Job with the same "
    "name, twice, so three subject instances run in turn. In the second (C1) the subject runs `session.timeout.ms` "
    "6000 and the witness the baseline 30000; the workflow stops the subject's process 60 s and 150 s after the "
    "start, for about 15 s each time, which is longer than the subject's session timeout and shorter than the "
    "witness's. \"Marked done\" means the group's committed offset for a partition has moved past a message, so no "
    "member will read it again.",
    "**What was measured.** In C0, each subject instance after the first was assigned partitions {c0restart} s after "
    "it registered, and in that time the witness had its partitions revoked once and was assigned partitions once, in "
    "every restart of every repeat. In C1 the two stops lasted {c1stop} s as measured. In every repeat the subject "
    "lost its partitions twice and was assigned partitions twice, and the witness was assigned partitions 4 times and "
    "had them revoked 4 times, within 420 s of the first member joining. No member recorded a consumer error in any "
    "repeat. Each repeat sent 1320 synthetic messages over 330 s.",
    "**Messages marked done without being processed.** In C0, 366 to 396 messages per repeat were marked done "
    'without being processed, 1925 in all; in C1, 0 to 5 per repeat, 16 in all. For each of these messages, the '
    'log of the member that took the partition over records the reply `INVALID` to its request for the committed '
    'offset (measured: '
    '[analysis](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7968124545), '
    '[second '
    'reading](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/989#issuecomment-8186481638)), '
    'which means that the group had none for that partition (cited: [librdkafka '
    'v2.16.0](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_assignment.c#L215-L220)). That '
    'the member then started at the end of the partition, because of `auto.offset.reset` `latest`, is an '
    "inference from the client's documented reset rule, as for C01, C18 and C06; the run does not record the "
    'reset. See '
    "\"Messages marked done without being processed\".",
    "**What the verdict means and does not mean.** The rebalances in C1 were induced by stopping the subject's "
    "process; the run does not show that a low session timeout alone causes a self-sustaining loop. A confirmed "
    "verdict covers the constant-rebalance half of the guidance, not the \"don't get any records\" half: the verdict "
    "is judged on rebalances alone, and the C1 record counts are reported separately. A process stop is not a "
    "platform or VM freeze. Kubernetes restart back-off is not tested; the restarts are new Jobs started by the "
    "workflow.",
]
CRASH_LABEL = "Crash point (from the expected outcome):"
LOW_LABEL = "Low timeout (from the expected outcome):"
WHAT_TESTED_1 = (
    "The workload is synthetic: 4 messages per second for 330 s with a 100 ms processing delay, longer and faster "
    "than C01's 150 s at 200 ms, so that every partition receives messages after the last restart."
)
WHAT_TESTED_2 = (
    "The witness runs the baseline session.timeout.ms 30000, not 6000. The verifier held every member to its "
    "registered effective settings: the subject to the configuration's settings and the witness to the baseline "
    "(`src/Parchwell.Verifier/Common/Consumer/ScenarioConsumerVerificationPlanSource.cs` lines 32 to 35; "
    "`src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs` lines 143 to 151), and a difference "
    "makes a repeat invalid; every repeat is valid."
)
WHAT_TESTED_3 = "The declared stop is 15 s; the measured stops were {c1stop} s, from the workflow's pause record of each repeat."
MS_ITEMS = [
    "- Microsoft's [Apache Kafka troubleshooting guide for Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-troubleshooting-guide) "
    "(read 2026-12-06), \"No records received\": \"You might see consumers not getting any records and constantly "
    "rebalancing. In this scenario, consumers don't get any records and constantly rebalance. There's no exception or "
    "error when it happens, but the Kafka logs will show that the consumers are stuck trying to rejoin the group and "
    "assign partitions.\"",
    "- The same section: \"Make sure that your `request.timeout.ms` is at least the recommended value of 60000 and "
    "your `session.timeout.ms` is at least the recommended value of 30000. Having these settings too low could cause "
    "consumer time-outs, which then cause rebalances (which then cause more time-outs, which cause more rebalancing, "
    "and so on)\".",
    "- Microsoft's [Apache Kafka client configurations for Azure Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations) "
    "(read 2026-12-06), librdkafka consumer table: `session.timeout.ms` recommended 30000, with a constraint from "
    "6000 to 300000; `heartbeat.interval.ms` 3000, \"Don't change this value\".",
    "- librdkafka v2.16.0 `CONFIGURATION.md` line 191 lists `request.timeout.ms` as a producer property (`P`; legend at "
    "line 212), so for a librdkafka consumer only the `session.timeout.ms` half of the guide's advice applies "
    "(inference from CONFIGURATION.md).",
    "- librdkafka v2.16.0 `CONFIGURATION.md` line 131, `session.timeout.ms`: \"If no hearts are received by the broker "
    "for a group member within the session timeout, the broker will remove the consumer from the group and trigger a "
    "rebalance.\"",
]
RESULTS_NOTE = (
    "Assigned after is the verifier's `restart_rebalance`, from the instance's registration to its first assignment "
    "that holds a partition; the witness events are counted in that span, both ends included. The member counts are "
    "each member's partition events after its first assignment and before the first member's registration plus "
    "420 s. A repeat shows a loop when the witness's revoked plus lost is at least 2. Stop lengths come from the "
    "workflow's pause record, timed inside the pod."
)
HYPOTHESES = [
    "- H1, each restart of the crashing subject causes a rebalance the witness observes (C0): holds. In all five "
    "repeats both restarted instances were assigned partitions {c0restart} s after registering, and the witness had "
    "at least one partition event in each span.",
    "- H2, the low session timeout rebalances (C1), recorded only: every repeat shows a loop; the witness's "
    "partitions were revoked 4 times and the subject lost its partitions twice in each.",
    "- H3, no consumer error during the loop (C1): holds. All five repeats show a loop, and no member recorded a "
    "consumer error in any of them.",
    "- Records during C1, recorded only: processed once [1306, 1313, 1313, 1314, 1317], processed again [9, 3, 3, 3, 3]. "
    "Whether records were delivered is not part of the loop test.",
    "- Committed, never processed, a finding on its own line: present in both settings ([366, 391, 381, 396, 391] in "
    "C0, [5, 4, 4, 3, 0] in C1). See \"Messages marked done without being processed\".",
]
DONE_1 = (
    "Hari extracted the consumer records, registrations, completions and verifier result of each repeat with a "
    "non-zero count from the run's private evidence archive by hand. The control session checked each file's SHA-256 "
    "against the run's published archive manifest and posted, per repeat, the partitions with at least one message "
    "marked done without being processed and the count on each; this pull request did not read the files again."
)
DONE_2 = (
    "The control session derived the rows from each repeat's verifier windows minus the offsets of processed rows in "
    "the consumer records. That every window offset was a delivered, consumed message is inferred; it is supported by "
    "each repeat's total equalling the verifier's count, and this pull request checks only that agreement."
)
DONE_3 = (
    'Inferred, not measured: a member assigned a partition with no committed offset starts where '
    '`auto.offset.reset` says (librdkafka v2.16.0 `INTRODUCTION.md` lines 1648 to 1651), here `latest` '
    '(`src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` line 185), "the next message to be '
    'produced" (`INTRODUCTION.md` line 1655). So every message before that start position that no member had '
    'processed is skipped: messages already waiting when the previous owner ended or lost the partition, and '
    "messages written between then and the next member's start. The evidence for waiting messages is from K03; "
    'this run has no count of them. In K03 C1 repeats 1 to 3, 14, 11 and 13 of the skipped messages were due '
    "before the killed member's last recorded row (inferred from the load schedule, if each message was sent "
    'when due: '
    '[analysis](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7968124545)).'
)
DONE_4 = (
    "Measured: for each of the 1941 messages (1925 in C0, 16 in C1), no member's commit row held an offset of 0 "
    'or more on the partition before the next member took it over '
    '([analysis](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7968124545), '
    'reproduced by the [plan '
    'check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7966591046)). '
    "For each of them, the next member's log also holds a committed-offset reply between that takeover and the "
    'next message it processed on the partition, and every such reply is `INVALID` ([second '
    'reading](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/989#issuecomment-8186481638)). '
    'librdkafka v2.16.0 says that this reply means "there was no committed offset for this partition" (cited: '
    '[`src/rdkafka_assignment.c` lines 215 to '
    '220](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_assignment.c#L215-L220)). The '
    "broker's answer to the query for the end of the partition is not recorded "
    '([analysis](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7968124545)), '
    'so the start at the end stays inferred.'
)
DONE_5 = (
    'In C0 each subject instance processes only 19 messages before it kills itself '
    '(`docs/operations/verifier-contract.md` line 128: a C0 instance ends at its `kill_intent` row with '
    '`kill_count` less 1 `processed` rows). That this early kill is why these partitions had no committed offset '
    'is inferred. The measurements above cover the partitions that lost messages, not every partition that a '
    'killed member held.'
)
REBALANCE_SENTENCE = (
    "In C0 the witness's three revocations and three assignments per repeat are reported and not judged; the verifier "
    "does not record which membership change each belongs to."
)
BROKER_SENTENCE = (
    "Broker connection counts are the load generator producer's only, and are lower bounds, as each repeat's "
    "`broker_count.lower_bound` records."
)
ARCHIVE_SENTENCE = (
    "Both archive receipts report the archive as incomplete. Every expected evidence object was archived and "
    "verified, including every consumer record, registration, completion, verifier result and pause record. The gaps "
    "are the witness's pod logs in 9 of the 10 repeats (all but C0 repeat 3), which the collector cut at 1048576 "
    "bytes; the verifier computes the counts from the consumer records, the producer ledger and its own read of the "
    "topic, and the consumer errors and rebalance events from the consumer records "
    "(`src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs` lines 122 to 133 and 299 to 326), "
    "not from pod logs, so the counts and the verdict do not depend on them. The collector of consumer Job logs caps "
    "each container log at 1048576 bytes (`infra/scripts/lifecycle/lifecycle.sh` lines 18 and 354)."
)
MUTATION_SENTENCE = (
    "The mutation campaign measured commit 8ecbbe26c0b180d97ed6a1fe54a58bb672a35788, before the run head; the "
    "relevance check from that commit to the run head reports `not_applicable`, so no mutation input changed in "
    "between (docs/agents/factory.md \"Evidence pack\")."
)
NOT_TESTED = [
    "- The Kubernetes restart back-off itself (first half of K-09): not tested; the restarts are new Jobs started by "
    "the workflow (docs/blueprint.md section 12, C04 row).",
    "- A platform or VM freeze (inventory item K08): not tested; a process stop is not a platform freeze.",
    "- Whether a low session timeout alone, with no induced stop, causes a self-sustaining loop: not tested.",
    "- The guide's \"don't get any records\" half: not judged; the C1 record counts are reported separately.",
]
README_ROW = (
    "| C04 | Rebalancing without application errors | A consumer at `session.timeout.ms` 6000 whose process the "
    "workflow stopped twice, for {c1stop} s, lost its partitions twice and the other member's partitions were revoked "
    "4 times, and no member recorded a consumer error, in all five repeats. The rebalances were induced by the stops; "
    "a self-sustaining loop from a low timeout alone was not shown, and the \"no records\" half of the guidance was "
    "not judged. Each of two restarts of a crashing consumer, run as new Jobs, caused a rebalance the other member "
    "saw; Kubernetes restart back-off was not tested. Separately, messages were marked done without being processed "
    "in 9 of 10 repeats (1925 in C0, 16 in C1). Synthetic workload. | confirmed | [Report](results/C04/2026-12-06.md) |"
)
VERIFIER_TERMS = ("committed_never_processed", "restart_rebalance", "rebalance_events", "complete_valid", "H1", "H3",
                  "processed_again")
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
    skip = frozenset()


LAST = []  # the context of the latest pipeline run, for self-test assertions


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


def pod_path(phase, repeat, role, name):
    return f"{RUN_ID}-{phase.lower()}-r{repeat}-consumer-{role}/{name}"


def pods(ctx, phase):
    return ctx.members["c0pods" if phase == "C0" else "c1pods"]


def pod_json(ctx, phase, repeat, role, name):
    path = pod_path(phase, repeat, role, name)
    expect(path in pods(ctx, phase), "G1", f"the {phase} pods artifact has no member {path}")
    return path, strict_json(pods(ctx, phase)[path], path)


def parse(ctx):
    pick = lambda phase, a, b: ctx.members[("c0" if phase == "C0" else "c1") + a][b]
    ctx.cand = {p: strict_json(pick(p, "cand", "candidate.json"), f"{p} candidate") for p in CONFIGS}
    ctx.receipt = {p: strict_json(pick(p, "arch", "archive-receipt.json"), f"{p} archive receipt") for p in CONFIGS}
    ctx.manifest = {p: strict_json(pick(p, "arch", "archive-manifest.json"), f"{p} archive manifest") for p in CONFIGS}
    ctx.summary = strict_json(ctx.members["c5"]["summary.json"], "C5 summary")
    ctx.expected_yaml = yaml.safe_load(ctx.working_expected.decode("utf-8"))
    ctx.instance_end, ctx.instance_path, ctx.pause, ctx.pause_path, ctx.pause_raw, ctx.witness_status = {}, {}, {}, {}, {}, {}
    for repeat in REPEATS:
        for instance, role in ((1, "subject"), (2, "subject.i2"), (3, "subject.i3")):
            path, data = pod_json(ctx, "C0", repeat, role, "instance-end.json")
            ctx.instance_end[(repeat, instance)], ctx.instance_path[(repeat, instance)] = data, path
        path, data = pod_json(ctx, "C1", repeat, "subject", "pause.json")
        ctx.pause[repeat], ctx.pause_path[repeat], ctx.pause_raw[repeat] = data, path, pods(ctx, "C1")[path]
        for phase in CONFIGS:
            ctx.witness_status[(phase, repeat)] = pod_json(ctx, phase, repeat, "witness", "collection-status.json")[1]
    ctx.rows = copy.deepcopy(ROWS)
    ctx.row_totals = copy.deepcopy(ROW_TOTALS)


def valid(r):
    return r.get("status") == "complete_valid" and r["consumer"].get("status") == "complete_valid"


def reps(ctx, phase):
    return ctx.cand[phase]["repeats"]


def check_g2(ctx):
    for phase in CONFIGS:
        c = ctx.cand[phase]
        expect(c.get("scenario_id") == "C04" and c.get("configuration_id") == phase and c.get("phase") == phase
               and c.get("run_id") == RUN_ID, "G2", f"{phase} candidate identity")
        expect(c.get("source_commit") == HEAD and c.get("synthetic") is True and c.get("gate") is None, "G2",
               f"{phase} candidate source commit, synthetic flag or gate")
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


# ----------------------------------------------------------------------------------------------
# G3: recompute the rules of expected.yaml


def counted(ctx, phase):
    return [r for r in reps(ctx, phase) if valid(r)]


def loops(ctx):
    return [r["repeat"] for r in counted(ctx, "C1")
            if r["consumer"]["rebalance_events"]["witness"]["revoked"] + r["consumer"]["rebalance_events"]["witness"]["lost"] >= 2]


def recompute(ctx):
    """Every rule of expected.yaml and the recorded values, in the order G3 compares them (plan section 4.2)."""
    c0, c1 = counted(ctx, "C0"), counted(ctx, "C1")
    h1 = "inconclusive"
    entries = [e for r in c0 for e in r["consumer"]["restart_rebalance"]]
    if any(e["registered_to_assigned_microseconds"] is not None
           and e["witness_assigned"] == 0 and e["witness_revoked"] == 0 and e["witness_lost"] == 0 for e in entries):
        h1 = "contradicted"
    elif len(c0) == 5 and all(e["registered_to_assigned_microseconds"] is not None
                              and e["witness_assigned"] + e["witness_revoked"] + e["witness_lost"] >= 1 for e in entries):
        h1 = "holds"
    loop = loops(ctx)
    errors_in_loop = [any(v != 0 for v in r["consumer"]["member_consumer_errors"].values())
                      for r in c1 if r["repeat"] in loop]
    if loop and not any(errors_in_loop):
        h3 = "holds"
    elif any(errors_in_loop):
        h3 = "contradicted"
    else:
        h3 = "not_tested"
    if len(c1) < 5:
        verdict = "no_verdict"
    else:
        verdict = {"holds": "confirmed", "contradicted": "contradicted", "not_tested": "untestable"}[h3]
    cnp = {p: [r["consumer"]["counts"]["committed_never_processed"] for r in reps(ctx, p)] for p in CONFIGS}
    return [
        h1,
        {"loop_repeats": loop,
         "witness": [r["consumer"]["rebalance_events"]["witness"] for r in c1],
         "subject_1": [r["consumer"]["rebalance_events"]["subject_1"] for r in c1]},
        h3,
        {"processed_once": [r["consumer"]["counts"]["processed_once"] for r in reps(ctx, "C1")],
         "processed_again": [r["consumer"]["counts"]["processed_again"] for r in reps(ctx, "C1")]},
        {"finding": any(v >= 1 for p in CONFIGS for r in counted(ctx, p) for v in [r["consumer"]["counts"]["committed_never_processed"]]),
         "C0": cnp["C0"], "C1": cnp["C1"]},
        {p: [r["consumer"]["counts"]["processed_again"] for r in reps(ctx, p)] for p in CONFIGS},
        {p: [r["consumer"]["member_consumer_errors"] for r in reps(ctx, p)] for p in CONFIGS},
        verdict,
        [[(e["instance"], e["registered_to_assigned_microseconds"], e["witness_assigned"], e["witness_revoked"], e["witness_lost"])
          for e in r["consumer"]["restart_rebalance"]] for r in reps(ctx, "C0")],
        {p: [r["consumer"]["rebalance_events"] for r in reps(ctx, p)] for p in CONFIGS},
        {p: [r["consumer"]["kill_count"] for r in reps(ctx, p)] for p in CONFIGS},
        [[x["stop_length_seconds"] for x in ctx.pause[n]["pauses"]] for n in REPEATS],
    ]


def check_preconditions(ctx):
    def pre(n, condition, what):
        expect(condition, "G3", f"precondition {n}: {what}")

    for phase in CONFIGS:
        for r in reps(ctx, phase):
            k, tag = r["consumer"], f"{phase} repeat {r['repeat']}"
            read = k["offset_read"]
            offsets = read.get("offsets", [])
            pre(1, read.get("outcome") == "success" and len(offsets) == 32
                and all(isinstance(o["offset"], int) and o["offset"] >= 0 and o["error_code"] == 0 for o in offsets),
                f"{tag} offset read")
            if phase == "C0":
                pre(1, k["kill_count"] == 20, f"{tag} kill_count")
                pre(1, [e["instance"] for e in k.get("restart_rebalance", [])] == [2, 3], f"{tag} restart_rebalance entries")
                names = ["witness", "subject_1", "subject_2", "subject_3"]
            else:
                pre(1, k["kill_count"] is None, f"{tag} kill_count")
                pre(1, "restart_rebalance" not in k, f"{tag} has restart_rebalance")
                names = ["witness", "subject_1"]
            pre(1, list(k["member_consumer_errors"]) == names and list(k["rebalance_events"]) == names, f"{tag} member keys")
    for phase in CONFIGS:
        for r in reps(ctx, phase):
            c = r["consumer"]["counts"]
            pre(2, c["processed_once"] + c["processed_again"] + c["committed_never_processed"] == r["counts"]["ok"] == PRODUCER_OK
                and c["processed_again_extra_rows"] >= c["processed_again"], f"{phase} repeat {r['repeat']} counts")
    for repeat in REPEATS:
        for instance in (1, 2, 3):
            d = ctx.instance_end[(repeat, instance)]
            pre(3, d.get("dialect") == "c04_instance_end" and d.get("instance") == instance and d.get("end_confirmed") is True
                and d.get("phase") == "Failed" and d.get("terminated", {}).get("exit_code") == 137,
                f"C0 repeat {repeat} instance {instance} instance-end")
    for repeat in REPEATS:
        d = ctx.pause[repeat]
        p = d.get("pauses", [])
        ok = (d.get("dialect") == "c04_pause" and d.get("outcome") == "complete" and [x.get("index") for x in p] == [1, 2]
              and all(x["stop_exit_code"] == 0 and len(x["cont_attempts"]) == 1 and x["cont_attempts"][0]["exit_code"] == 0
                      and 10.0 <= x["stop_length_seconds"] <= 20.0 for x in p))
        if ok:
            start = parse_utc_ms(d["start_line_returned_at"])
            ok = [parse_utc_ms(x["scheduled_at"]) for x in p] == [start + 60000, start + 150000]
        pre(4, ok, f"C1 repeat {repeat} pause record")


def parse_utc_ms(stamp):
    import calendar
    import datetime
    parsed = datetime.datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%S.%fZ")
    return calendar.timegm(parsed.utctimetuple()) * 1000 + parsed.microsecond // 1000


def check_g3(ctx):
    check_preconditions(ctx)
    got = recompute(ctx)
    for (name, pinned), value in zip(PINNED, got):
        expect(value == pinned, "G3", f"{name} {value}, expected {pinned}")


def check_g4(ctx):
    for phase in CONFIGS:
        c = ctx.cand[phase]
        for key in c["counts"]:
            expect(c["counts"][key] == sum(r["counts"][key] for r in c["repeats"]), "G4", f"{phase} root counts.{key} is not the sum of the repeats")
        for key in c["consumer"]["counts"]:
            expect(c["consumer"]["counts"][key] == sum(r["consumer"]["counts"][key] for r in c["repeats"]), "G4",
                   f"{phase} root consumer.counts.{key} is not the sum of the repeats")


def check_g5(ctx):
    expected_gap_units = {"C0": [1, 2, 4, 5], "C1": [1, 2, 3, 4, 5]}
    manifest_pin = {"C0": C0_MANIFEST_SHA, "C1": C1_MANIFEST_SHA}
    totals = {"C0": (251, 251), "C1": (221, 221)}
    for phase in CONFIGS:
        rc, mf = ctx.receipt[phase], ctx.manifest[phase]
        ident = rc.get("identity", {})
        expect(rc.get("archive_complete") is False and rc.get("kind") == "run_evidence_archive_receipt", "G5", f"{phase} receipt kind or archive_complete")
        expect(ident.get("github_run_id") == str(RUN_ID_NUM) and ident.get("github_run_attempt") == 1 and ident.get("phase") == phase
               and ident.get("run_id") == RUN_ID and ident.get("source_commit") == HEAD, "G5", f"{phase} receipt identity")
        expect(rc.get("manifest", {}).get("sha256") == manifest_pin[phase], "G5", f"{phase} receipt manifest hash")
        gaps = [{"boundary": b, "code": "monitoring_incomplete", "expected_unit": f"{RUN_ID}-{phase.lower()}-r{n}-consumer-witness", "object_name": None}
                for b in ("job collection failed", "job collection incomplete") for n in expected_gap_units[phase]]
        expect(rc.get("gaps") == gaps and mf.get("gaps") == rc.get("gaps"), "G5", f"{phase} gaps differ from plan section 4.3")
        selfkill = [o for o in mf["objects"] if o["state"] != "verified"]
        if phase == "C0":
            expect(len(selfkill) == 15 and all(o["kind"] == "native_monitoring_index" and o["state"] == "missing" and o["required"] is False
                                               and o["gap_code"] == "configured_self_kill" for o in selfkill), "G5", "C0 missing objects")
        else:
            expect(not selfkill, "G5", "C1 has an object that is not verified")
        t = mf["totals"]
        expect((t["expected_objects"], t["verified_objects"]) == totals[phase], "G5", f"{phase} manifest totals")
    for phase in CONFIGS:
        for n in REPEATS:
            s = ctx.witness_status[(phase, n)]
            cut = n in expected_gap_units[phase]
            expect(list(s) == ["complete", "smoke_marker_valid", "gaps"] or sorted(s) == ["complete", "gaps", "smoke_marker_valid"], "G5",
                   f"{phase} repeat {n} witness collection-status keys")
            if cut:
                g = s["gaps"]
                expect(s["complete"] is False and s["smoke_marker_valid"] is False and len(g) == 1
                       and sorted(g[0]) == ["container", "kind", "pod", "status"] and g[0]["kind"] == "truncated_log"
                       and g[0]["container"] == "enrichment-consumer" and g[0]["status"] == 125
                       and g[0]["pod"].startswith(f"{RUN_ID}-{phase.lower()}-r{n}-consumer-witness-"), "G5",
                       f"{phase} repeat {n} witness collection-status")
            else:
                expect(s["complete"] is True and s["smoke_marker_valid"] is False and s["gaps"] == [], "G5",
                       f"{phase} repeat {n} witness collection-status")
            name = [m for m in pods(ctx, phase) if m.startswith(f"{RUN_ID}-{phase.lower()}-r{n}-consumer-witness/")
                    and m.endswith(".containers.enrichment-consumer.log")]
            if cut:
                expect(len(name) == 1 and len(pods(ctx, phase)[name[0]]) == 1048576, "G5", f"{phase} repeat {n} witness log is not 1048576 bytes")


def check_g6(ctx):
    objects = [o for o in ctx.manifest["C1"]["objects"] if o["kind"] == "consumer_pause"]
    for n in REPEATS:
        digest = sha256(ctx.pause_raw[n])
        hits = [o for o in objects if o["source"]["name"] == ctx.pause_path[n]]
        expect(digest == PAUSE_PINS[n] and len(hits) == 1 and hits[0]["sha256"] == digest and hits[0]["state"] == "verified", "G6",
               f"C1 repeat {n} pause.json differs from its pin or from the manifest")


def check_g10(ctx):
    s = ctx.summary
    expect(s.get("measurement_complete") is True and s.get("break_passed") is True, "G10", "mutation summary measurement_complete or break_passed")
    expect(s.get("commit") == MUTATION_COMMIT, "G10", "mutation summary commit differs from the accepted run's commit")


def check_g11(ctx):
    for phase in CONFIGS:
        for r in reps(ctx, phase):
            key, cnp = (phase, r["repeat"]), r["consumer"]["counts"]["committed_never_processed"]
            rows = ctx.rows[key]["partitions"]
            expect(sum(c for _p, c in rows) == cnp, "G11", f"{phase} repeat {r['repeat']}: the row counts do not sum to the candidate count")
    for phase in CONFIGS:
        for r in reps(ctx, phase):
            key = (phase, r["repeat"])
            rows = ctx.rows[key]["partitions"]
            known = {o["partition"] for o in r["consumer"]["offset_read"]["offsets"]}
            parts = [p for p, _c in rows]
            expect(parts == sorted(set(parts)) and all(isinstance(p, int) and 0 <= p <= 31 and p in known for p in parts)
                   and all(c >= 1 for _p, c in rows), "G11", f"{phase} repeat {r['repeat']}: partitions or counts are invalid")
    for phase in CONFIGS:
        for r in reps(ctx, phase):
            key, cnp = (phase, r["repeat"]), r["consumer"]["counts"]["committed_never_processed"]
            rows = ctx.rows[key]["partitions"]
            expect(all(c <= cnp for _p, c in rows) and sum(c for _p, c in rows) == ctx.row_totals[key], "G11",
                   f"{phase} repeat {r['repeat']}: a count exceeds the candidate count or the rows differ from the pinned total")


# ----------------------------------------------------------------------------------------------
# Rendering


def micro(value):
    return format((decimal.Decimal(value) / decimal.Decimal(1000000)).quantize(decimal.Decimal("0.001"), rounding=decimal.ROUND_HALF_EVEN), "f")


def fmt_s(value):
    return format(decimal.Decimal(str(value)).quantize(decimal.Decimal("0.001")), "f")


def derived(ctx):
    times = [e["registered_to_assigned_microseconds"] for r in reps(ctx, "C0") for e in r["consumer"]["restart_rebalance"]]
    stops = [x["stop_length_seconds"] for n in REPEATS for x in ctx.pause[n]["pauses"]]
    return {"c0restart": f"{micro(min(times))} to {micro(max(times))}", "c1stop": f"{fmt_s(min(stops))} to {fmt_s(max(stops))}"}


def fill(template, values):
    return template.format(**values)


def table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
    return "\n".join(lines)


def render_row(ctx):
    return fill(README_ROW, derived(ctx))


def events(e):
    return f"{e['assigned']}/{e['revoked']}/{e['lost']}"


def c0_table(ctx):
    rows = []
    for x in reps(ctx, "C0"):
        k = x["consumer"]
        a, b = k["restart_rebalance"]
        w, c = k["rebalance_events"]["witness"], k["counts"]
        rows.append([x["repeat"], x["status"], micro(a["registered_to_assigned_microseconds"]),
                     f"{a['witness_assigned']}/{a['witness_revoked']}/{a['witness_lost']}", micro(b["registered_to_assigned_microseconds"]),
                     f"{b['witness_assigned']}/{b['witness_revoked']}/{b['witness_lost']}", w["assigned"], w["revoked"], w["lost"],
                     sum(k["member_consumer_errors"].values()), c["processed_again"], c["committed_never_processed"]])
    return table(["Repeat", "Status", "Instance 2 assigned after (s)", "Witness events at restart 2", "Instance 3 assigned after (s)",
                  "Witness events at restart 3", "Witness assigned", "Witness revoked", "Witness lost", "Consumer errors",
                  "Processed again", "Committed, never processed"], rows)


def c1_table(ctx):
    rows = []
    for x in reps(ctx, "C1"):
        k = x["consumer"]
        w, s, c = k["rebalance_events"]["witness"], k["rebalance_events"]["subject_1"], k["counts"]
        stops = [fmt_s(p["stop_length_seconds"]) for p in ctx.pause[x["repeat"]]["pauses"]]
        rows.append([x["repeat"], x["status"], stops[0], stops[1], s["assigned"], s["lost"], w["assigned"], w["revoked"], w["lost"],
                     "yes" if x["repeat"] in loops(ctx) else "no", sum(k["member_consumer_errors"].values()),
                     c["processed_once"], c["processed_again"], c["committed_never_processed"]])
    return table(["Repeat", "Status", "Stop 1 (s)", "Stop 2 (s)", "Subject assigned", "Subject lost", "Witness assigned", "Witness revoked",
                  "Witness lost", "Loop", "Consumer errors", "Processed once", "Processed again", "Committed, never processed"], rows)


def rows_text(key, ctx):
    return ", ".join(f"{p}: {c}" for p, c in ctx.rows[key]["partitions"])


def render_md(ctx, document):
    values = derived(ctx)
    assess = ctx.expected_yaml["assessment_rules"]
    out = [fill(TITLE, values), "", fill(SUMMARY, values), "", VERDICT_LINE, "", "## In plain words", ""]
    for paragraph in PLAIN_WORDS:
        out += [fill(paragraph, values), ""]

    out += ["## What was tested", "", CRASH_LABEL, "", "> " + assess["crash_point"], "", LOW_LABEL, "", "> " + assess["low_timeout"], "",
            WHAT_TESTED_1, "", WHAT_TESTED_2, "", fill(WHAT_TESTED_3, values), ""]
    out += ["## What Microsoft and librdkafka say", ""] + MS_ITEMS + [""]
    out += ["## Results by repeat", "", "**C0, crash restarts**", "", c0_table(ctx), "",
            "**C1, session.timeout.ms 6000, process stopped twice**", "", c1_table(ctx), "", RESULTS_NOTE, ""]
    out += ["## Hypotheses", ""] + [fill(h, values) for h in HYPOTHESES] + [""]

    cnp = ctx.expected_yaml["configurations"]["both"]["committed_never_processed"]["text"]
    pr = document["publication"]["committed_never_processed"]
    out += ["## Messages marked done without being processed", "", "Expected outcome text:", "", "> " + cnp, "",
            f"Per repeat, committed but never processed: C0 {pr['C0']}, C1 {pr['C1']}.", "", DONE_1, "", DONE_2, "",
            f"The rows below come from [control action 7456994684]({ROWS_URL}), under [decision 7456358983]({DECISION_URL}) and the "
            f"[download list]({DOWNLOAD_URL}).", ""]
    body = [[phase, n, ctx.rows[(phase, n)]["total"], rows_text((phase, n), ctx)]
            for phase in CONFIGS for n in REPEATS if ctx.rows[(phase, n)]["partitions"]]
    out += [table(["Configuration", "Repeat", "Total", "Partitions (partition: messages)"], body), "",
            "C1 repeat 5 has no row because its count is 0.", "", DONE_3, "", DONE_4, "", DONE_5, ""]

    out += ["## Rebalance and error counts", ""]
    body = []
    for phase in CONFIGS:
        for x in reps(ctx, phase):
            k = x["consumer"]
            for member in k["rebalance_events"]:
                body.append([phase, x["repeat"], member, events(k["rebalance_events"][member]), k["member_consumer_errors"][member]])
    out += [table(["Configuration", "Repeat", "Member", "Assigned/revoked/lost", "Consumer errors"], body), "", REBALANCE_SENTENCE, ""]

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
        rc, mf = ctx.receipt[phase], ctx.manifest[phase]
        out += [f"- {phase} archive receipt: `archive_complete` false, gaps {json.dumps(rc['gaps'], separators=(',', ':'))}, manifest SHA-256 "
                f"`{rc['manifest']['sha256']}`, `expected_objects` {mf['totals']['expected_objects']}, `verified_objects` "
                f"{mf['totals']['verified_objects']}" + (", 15 `native_monitoring_index` objects absent as `configured_self_kill`." if phase == "C0" else ".")]
    out += ["", ARCHIVE_SENTENCE, "", "Artifacts of the run (each ZIP's SHA-256 is in the JSON `inputs` list):", ""]
    for phase in CONFIGS:
        for kind, artifact_id, name, _key in ARTIFACTS[phase]:
            out += [f"- {phase} {kind}: [{artifact_id}]({RUN_URL}/artifacts/{artifact_id}), `{name}`."]
    out += ["", "Per-repeat member paths inside each pods artifact:", ""]
    body = []
    for n in REPEATS:
        body.append(["C0", n, "; ".join(f"`{ctx.instance_path[(n, i)]}`" for i in (1, 2, 3)) + " (phase `Failed`, exit code 137, end confirmed)"])
    for n in REPEATS:
        body.append(["C1", n, f"`{ctx.pause_path[n]}`"])
    out += [table(["Phase", "Repeat", "instance-end.json (C0) or pause.json (C1) members"], body), "",
            f"Artifacts expire {ARTIFACT_EXPIRY}.", ""]

    out += ["## Environment and versions", ""]
    v = ctx.cand["C0"]["versions"]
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

    out += ["## Mutation acceptance", "",
            f"C5 mutation run [{MUTATION_RUN}]({REPO}/actions/runs/{MUTATION_RUN}) on `{ctx.summary['commit']}` reports `measurement_complete` "
            f"{str(ctx.summary['measurement_complete']).lower()} and `break_passed` {str(ctx.summary['break_passed']).lower()} "
            f"(summary SHA-256 `{MUTATION_SUMMARY_SHA}`). " + MUTATION_SENTENCE, ""]
    out += ["## Not tested", ""] + NOT_TESTED + [""]
    out += ["## Sources", ""] + sources() + [""]
    return "\n".join(out).rstrip("\n") + "\n"


def sources():
    lib = "https://github.com/confluentinc/librdkafka/blob/v2.16.0/"
    repo_files = [
        ("src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs", "lines 149, 151 and 185"),
        ("src/Parchwell.Verifier/Common/Consumer/ScenarioConsumerVerificationPlanSource.cs", "lines 32 to 35"),
        ("src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs", "lines 117, 122 to 133, 143 to 151 and 299 to 326"),
        ("infra/scripts/lifecycle/lifecycle.sh", "lines 18, 354, 358 and 367"),
        ("docs/operations/archive-smoke.md", "line 113"),
        ("docs/operations/verifier-contract.md", "line 128"),
        ("infra/cluster/aks.tf", "lines 35, 44 and 51"),
    ]
    return [
        f"- Run [{RUN_ID_NUM}]({RUN_URL}), its artifacts and job logs, as listed above and in the JSON `inputs`.",
        f"- Scenario definition and expected outcome at the run head: [scenarios/C04/scenario.yaml]({REPO}/blob/{HEAD}/scenarios/C04/scenario.yaml) "
        f"(SHA-256 `{SCENARIO_SHA}`) and [scenarios/C04/expected.yaml]({REPO}/blob/{HEAD}/scenarios/C04/expected.yaml) (SHA-256 `{EXPECTED_SHA}`).",
        f"- Requirement sources: [issue 782, comment 7456358983]({DECISION_URL}) (the partitions concerned and the archive receipts, decision), "
        f"[issue 782, comment 7456397026]({DOWNLOAD_URL}) (the download list), [issue 782, comment 7456994684]({ROWS_URL}) (the rows), "
        f"[#651 7440582594]({REPO}/issues/651#issuecomment-7440582594), [#651 7437844333]({REPO}/issues/651#issuecomment-7437844333), [#651 7438691182]({REPO}/issues/651#issuecomment-7438691182), "
        f"[#597 7254869823]({REPO}/issues/597#issuecomment-7254869823), [#597 7235680921]({REPO}/issues/597#issuecomment-7235680921) "
        f"and [#597 7236013792]({REPO}/issues/597#issuecomment-7236013792).",
        "- Microsoft, [Apache Kafka troubleshooting guide for Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-troubleshooting-guide) "
        "and [Apache Kafka client configurations for Azure Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations), read 2026-12-06.",
        f"- librdkafka v2.16.0 [`CONFIGURATION.md`]({lib}CONFIGURATION.md) (SHA-256 `b68b3e195018f0b77f32ddf9f2dde9c71642631e963571e5e382255a5d326f89`) "
        f"lines 131, 191 and 212, and [`INTRODUCTION.md`]({lib}INTRODUCTION.md) (SHA-256 `109a00994a9c8eed91564b11af7b95251363dac6e514740563fb4f69b378de31`) "
        "lines 1648 to 1651 and 1655.",
        f"- This repository at commit `{BASE}`: " + "; ".join(f"[`{p}`]({BLOB}{p}) {l}" for p, l in repo_files)
        + f"; docs/blueprint.md lines 806, 1230, 1323 and 1338 ([file]({BLOB}docs/blueprint.md)).",
        f"- C5 mutation run [{MUTATION_RUN}]({REPO}/actions/runs/{MUTATION_RUN}) and its `summary.json`, as in Mutation acceptance.",
        "- Generator and receipt: [make_results.py](../../docs/operations/evidence/issue-782-c04-verdict/make_results.py) and "
        "[receipt.md](../../docs/operations/evidence/issue-782-c04-verdict/receipt.md).",
        '- Evidence on the skipped messages, added after publication under [issue '
        '989](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/989): the issue 977 '
        '[analysis](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7968124545) '
        'and [plan '
        'check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7966591046), '
        'the [second '
        'reading](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/989#issuecomment-8186481638) '
        'of the consumer logs, and librdkafka v2.16.0 '
        '[`src/rdkafka_assignment.c`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_assignment.c#L215-L220) '
        '(SHA-256 `315e5b2a8ca68c974c9048ac8647aee6202d2e84a3c5215b05871a2d49fecb6f`) lines 215 to 220.',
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
    for n in REPEATS:
        inputs.append({"name": f"C1 repeat {n} pause.json", "source": f"member {ctx.pause_path[n]} of the C1 pods artifact", "sha256": PAUSE_PINS[n]})
    for phase in CONFIGS:
        job_id, job_key, key = LOGS[phase]
        inputs.append({"name": f"{phase} job log", "source": f"job {job_id} ({job_key})", "sha256": INPUT_FILES[key][1]})
    inputs.append({"name": "mutation summary artifact ZIP", "source": f"artifact {MUTATION_ARTIFACT}, c5-summary-{ctx.summary['run_id']}-{ctx.summary['run_attempt']}",
                   "sha256": MUTATION_ZIP_SHA})
    inputs.append({"name": "mutation summary.json", "source": f"member summary.json of artifact {MUTATION_ARTIFACT}", "sha256": MUTATION_SUMMARY_SHA})
    inputs.append({"name": EXPECTED_PATH, "source": f"working tree, equal to {BASE} and the run head; the expected outcome the run was judged against", "sha256": EXPECTED_SHA})
    inputs.append({"name": SCENARIO_PATH, "source": f"working tree, equal to {BASE} and the run head", "sha256": SCENARIO_SHA})

    got = dict(zip([name for name, _ in PINNED], recompute(ctx)))
    per = lambda fn: {p: [fn(x) for x in reps(ctx, p)] for p in CONFIGS}
    stops = {n: ctx.pause[n] for n in REPEATS}
    derived_stops = [x["stop_length_seconds"] for n in REPEATS for x in stops[n]["pauses"]]
    publication = {
        "item": "C04",
        "workload": "synthetic",
        "run": {"workflow_run_id": RUN_ID_NUM, "attempt": 1, "event": "workflow_dispatch", "ref": "main", "head_sha": HEAD,
                "created_at": RUN_CREATED, "conclusion": "success", "run_id": RUN_ID},
        "expected_outcome": {"path": EXPECTED_PATH, "sha256": EXPECTED_SHA},
        "scenario_definition": {"path": SCENARIO_PATH, "sha256": SCENARIO_SHA},
        "proposed_verdict": got["verdict"],
        "rule": "scenarios/C04/expected.yaml verdict.confirmed_when: H3 holds.",
        "crash_point": assess["crash_point"],
        "low_timeout": assess["low_timeout"],
        "hypotheses": {
            "H1_restart_rebalances": {"configuration": "C0", "result": got["configurations.C0.H1_restart_rebalances"]},
            "H3_no_error_during_loop": {"configuration": "C1", "result": got["configurations.C1.H3_no_error_during_loop"],
                                        "loop_repeats": got["configurations.C1.H2_low_timeout_rebalances"]["loop_repeats"]},
        },
        "H2_low_timeout_rebalances": {
            "mode": "recorded_only", "separate_line": True, "loop_threshold": "witness revoked + lost >= 2",
            "C1": [{"repeat": x["repeat"], "loop": x["repeat"] in loops(ctx), "witness": x["consumer"]["rebalance_events"]["witness"],
                    "subject_1": x["consumer"]["rebalance_events"]["subject_1"]} for x in reps(ctx, "C1")]},
        "restart_rebalance": {"mode": "recorded_only", "separate_line": True,
                              "C0": [{"repeat": x["repeat"], "entries": x["consumer"]["restart_rebalance"]} for x in reps(ctx, "C0")]},
        "rebalance_events": per(lambda x: {"repeat": x["repeat"], **x["consumer"]["rebalance_events"]}),
        "records_during_c1": {"mode": "recorded_only", "separate_line": True, **got["configurations.C1.records_during_c1"]},
        "committed_never_processed": {
            "finding": got["both.committed_never_processed"]["finding"], "separate_line": True,
            "C0": got["both.committed_never_processed"]["C0"], "C1": got["both.committed_never_processed"]["C1"],
            "partitions_concerned": {
                "decision": DECISION_URL, "download_list": DOWNLOAD_URL, "rows_comment": ROWS_URL,
                "extracted_by": "Hari, by hand, from the private run-evidence archive",
                "verified_by": "the control session, SHA-256 against archive-manifest.json",
                "reread_by_implementer": False,
                "method": "window [start, end) of each partition from the verifier result.json, minus the distinct offsets of processed rows in all consumer records of the repeat",
                "inference": "assumes every window offset is a delivered, consumed record; supported by each repeat total equalling the candidate count",
                "rows": {p: [{"repeat": n, "total": ctx.rows[(p, n)]["total"],
                              "partitions": [{"partition": a, "never_processed": b} for a, b in ctx.rows[(p, n)]["partitions"]]}
                             for n in REPEATS if ctx.rows[(p, n)]["partitions"]] for p in CONFIGS}}},
        "processed_again": {"mode": "recorded_only", **got["both.processed_again"]},
        "consumer_errors": {"mode": "recorded_only", **per(lambda x: {"repeat": x["repeat"], **x["consumer"]["member_consumer_errors"]})},
        "pauses": {"declared": {"after_start_line_ms": [60000, 150000], "duration_ms": 15000}, "bounds_seconds": [10.0, 20.0],
                   "C1": [{"repeat": n, "start_line_returned_at": stops[n]["start_line_returned_at"],
                           "pauses": [{"index": x["index"], "scheduled_at": x["scheduled_at"], "stop_sent_at": x["stop_sent_at"],
                                       "stop_length_seconds": x["stop_length_seconds"], "stop_exit_code": x["stop_exit_code"],
                                       "cont_exit_code": x["cont_attempts"][0]["exit_code"]} for x in stops[n]["pauses"]]} for n in REPEATS],
                   "range_seconds": [min(derived_stops), max(derived_stops)], "archived": True},
        "instance_ends": {"C0": [{"repeat": n, "instances": [
            {"instance": i, "phase": ctx.instance_end[(n, i)]["phase"], "exit_code": ctx.instance_end[(n, i)]["terminated"]["exit_code"],
             "end_confirmed_at": ctx.instance_end[(n, i)]["end_confirmed_at"], "finished_at": ctx.instance_end[(n, i)]["terminated"]["finished_at"]}
            for i in (1, 2, 3)]} for n in REPEATS]},
        "archives": {
            "C0": {"archive_complete": ctx.receipt["C0"]["archive_complete"], "gaps": ctx.receipt["C0"]["gaps"],
                   "expected_objects": ctx.manifest["C0"]["totals"]["expected_objects"], "verified_objects": ctx.manifest["C0"]["totals"]["verified_objects"],
                   "configured_self_kill_absences": 15, "manifest_sha256": ctx.receipt["C0"]["manifest"]["sha256"]},
            "C1": {"archive_complete": ctx.receipt["C1"]["archive_complete"], "gaps": ctx.receipt["C1"]["gaps"],
                   "expected_objects": ctx.manifest["C1"]["totals"]["expected_objects"], "verified_objects": ctx.manifest["C1"]["totals"]["verified_objects"],
                   "configured_self_kill_absences": 0, "manifest_sha256": ctx.receipt["C1"]["manifest"]["sha256"]},
            "truncated_witness_logs": {"C0": [1, 2, 4, 5], "C1": [1, 2, 3, 4, 5]},
            "truncated_log_bytes": 1048576},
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


def check_g9(ctx, md, row, json_text):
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
    required = [WHAT_TESTED_1, WHAT_TESTED_2, fill(WHAT_TESTED_3, values), "> " + assess["crash_point"], "> " + assess["low_timeout"],
                DONE_1, DONE_2, DONE_3, DONE_4, DONE_5, ARCHIVE_SENTENCE, MUTATION_SENTENCE, REBALANCE_SENTENCE, BROKER_SENTENCE,
                "> " + ctx.expected_yaml["configurations"]["both"]["committed_never_processed"]["text"]]
    required += MS_ITEMS + [fill(h, values) for h in HYPOTHESES] + NOT_TESTED
    for text in required:
        expect(text in md, "G9", f"required text is missing: {text[:60]}")
    expect("47503551219" not in md and "47503551219" not in row and "47503551219" not in json_text, "G9",
           "the diagnosis run is named in the report or the JSON")
    expect(row.startswith("| C04 |"), "G9", "the README row does not start with the C04 cell")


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
    LAST[:] = [ctx]
    hook("raw", ctx)
    hook("working", ctx)
    check_g1_files(ctx)
    ctx.members = {key: open_zip(raw[key], key) for key in ZIP_KEYS}
    hook("members", ctx)
    check_g1_members(ctx)
    parse(ctx)
    hook("parsed", ctx)
    check_g2(ctx)
    hook("after_g2", ctx)
    if "G3" not in ctx.skip:
        check_g3(ctx)
    if "G4" not in ctx.skip:
        check_g4(ctx)
    check_g5(ctx)
    check_g6(ctx)
    check_g10(ctx)
    check_g11(ctx)
    document = build_publication(ctx)
    md_box = [render_md(ctx, document)]
    hook("md", md_box)
    md = md_box[0]
    json_text = json.dumps(document, indent=2, ensure_ascii=True) + "\n"
    row = render_row(ctx)
    json_box = [json_text]
    hook("json", json_box)
    json_text = json_box[0]
    check_g8(md, row)
    check_g9(ctx, md, row, json_text)
    result = {"md": md, "json": json_text, "row": row}
    if mode == "check":
        files = committed if committed is not None else read_committed()
        hook("committed", files)
        expect(files["md"] == md, "G7", f"{MD_PATH} differs from the re-rendered report")
        expect(files["json"] == json_text, "G7", f"{JSON_PATH} differs from the re-rendered JSON")
        expect(files["readme"] == row, "G7", f"README.md line {README_LINE} differs from the re-rendered row")
    return result


def read_committed():
    readme = (ROOT / "README.md").read_bytes().decode("utf-8").split("\n")
    return {
        "md": (ROOT / MD_PATH).read_bytes().decode("utf-8") if (ROOT / MD_PATH).exists() else "",
        "json": (ROOT / JSON_PATH).read_bytes().decode("utf-8") if (ROOT / JSON_PATH).exists() else "",
        "readme": readme[README_LINE - 1],
    }


def write_outputs(result):
    readme_path = ROOT / "README.md"
    lines = readme_path.read_text(encoding="utf-8").split("\n")
    expect(lines[README_LINE - 1].startswith("| C04 |"), "G1", f"README.md line {README_LINE} is not the C04 row")
    (ROOT / "results" / "C04").mkdir(parents=True, exist_ok=True)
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
    """Each case: (name, expected check code, expected message prefix or None, hooks, extra check or None)."""

    def at(stage, fn):
        return {stage: fn}

    def rep(ctx, phase, number):
        return ctx.cand[phase]["repeats"][number - 1]

    def events_set(phase, number, who, **changes):
        return at("parsed", lambda ctx: rep(ctx, phase, number)["consumer"]["rebalance_events"][who].update(changes))

    def count_set(phase, number, **changes):
        return at("parsed", lambda ctx: rep(ctx, phase, number)["consumer"]["counts"].update(changes))

    def restart(number, index, **changes):
        return at("parsed", lambda ctx: rep(ctx, "C0", number)["consumer"]["restart_rebalance"][index].update(changes))

    def pause_pause(number, index, **changes):
        return at("parsed", lambda ctx: ctx.pause[number]["pauses"][index].update(changes))

    def all_c1_witness(ctx):
        for x in reps(ctx, "C1"):
            x["consumer"]["rebalance_events"]["witness"].update({"assigned": 1, "revoked": 1, "lost": 0})

    def error_outside(ctx):
        rep(ctx, "C1", 4)["consumer"]["rebalance_events"]["witness"].update({"assigned": 1, "revoked": 1, "lost": 0})
        rep(ctx, "C1", 4)["consumer"]["member_consumer_errors"]["witness"] = 1

    def four_counted(ctx):
        rep(ctx, "C1", 5)["consumer"]["status"] = "incomplete"

    def cnp_zero(ctx):
        for phase in CONFIGS:
            for x in reps(ctx, phase):
                c = x["consumer"]["counts"]
                c["processed_once"] += c["committed_never_processed"]
                c["committed_never_processed"] = 0

    def records_changed(ctx):
        rep(ctx, "C1", 2)["consumer"]["counts"].update({"processed_once": 1312, "processed_again": 4, "processed_again_extra_rows": 4})

    def offsets_short(ctx):
        rep(ctx, "C0", 1)["consumer"]["offset_read"]["offsets"].pop()

    def count_moved(ctx):
        ctx.skip = frozenset({"G3", "G4"})
        c = rep(ctx, "C1", 4)["consumer"]["counts"]
        c["committed_never_processed"] = 2
        c["processed_once"] = 1315

    def pause_late(ctx):
        stamp = ctx.pause[2]["pauses"][0]["scheduled_at"]
        ctx.pause[2]["pauses"][0]["scheduled_at"] = stamp[:-4] + format(int(stamp[-4:-1]) + 1, "03d") + "Z"

    def swap_rows(ctx):
        r = ctx.rows[("C0", 3)]["partitions"]
        r[0], r[1] = r[1], r[0]

    def rows_add(key, entry):
        def go(ctx):
            rows = ctx.rows[key]["partitions"]
            rows.insert(sum(1 for p, _c in rows if p < entry[0]), entry)
        return at("parsed", go)

    def rows_move(ctx):
        ctx.rows[("C1", 1)]["partitions"] = [(32, 5)]

    def rows_short(ctx):
        r = ctx.rows[("C0", 2)]["partitions"]
        i = [p for p, _c in r].index(21)
        r[i] = (21, 9)

    def md_replace(old, new):
        def go(box):
            assert old in box[0]
            box[0] = box[0].replace(old, new, 1)
        return {"md": go}

    def committed_edit(files):
        files["md"] = files["md"] + " "

    def raw_flip(key):
        return at("raw", lambda ctx: ctx.raw.__setitem__(key, flip(ctx.raw[key])))

    def member_flip(key, name):
        return at("members", lambda ctx: ctx.members[key].__setitem__(name, flip(ctx.members[key][name])))

    g3 = lambda name: name
    H1, H2, H3 = ("configurations.C0.H1_restart_rebalances", "configurations.C1.H2_low_timeout_rebalances",
                  "configurations.C1.H3_no_error_during_loop")

    return [
        ("hash_c1_candidate", "G1", None, member_flip("c1cand", "candidate.json"), None),
        ("expected_yaml_edit", "G1", None, at("working", lambda ctx: setattr(ctx, "working_expected", flip(ctx.working_expected))), None),
        ("mutation_hash", "G1", None, member_flip("c5", "summary.json"), None),
        ("pods_hash", "G1", None, raw_flip("c1pods"), None),
        ("c1_repeat_status", "G2", None, at("parsed", lambda ctx: rep(ctx, "C1", 3)["consumer"].__setitem__("status", "incomplete")), None),
        ("versions_differ", "G2", None, at("parsed", lambda ctx: ctx.cand["C1"]["versions"].__setitem__("librdkafka", "2.15.0")), None),
        ("gate_set", "G2", None, at("parsed", lambda ctx: ctx.cand["C0"].__setitem__("gate", {})), None),
        ("h1_no_witness_event", "G3", g3(H1 + " contradicted, expected holds"),
         restart(2, 1, witness_assigned=0, witness_revoked=0), None),
        ("h1_one_witness_event", "G3", g3("restart_rebalance"), restart(2, 1, witness_assigned=0), None),
        ("h1_null", "G3", g3(H1 + " inconclusive, expected holds"), restart(4, 0, registered_to_assigned_microseconds=None), None),
        ("loop_at_threshold", "G3", g3(H2), events_set("C1", 1, "witness", assigned=2, revoked=2, lost=0),
         lambda ctx: loops(ctx) == [1, 2, 3, 4, 5] and recompute(ctx)[2] == "holds"),
        ("loop_below_threshold", "G3", g3(H2), events_set("C1", 1, "witness", assigned=1, revoked=1, lost=0),
         lambda ctx: loops(ctx) == [2, 3, 4, 5] and recompute(ctx)[2] == "holds"),
        ("loop_by_lost", "G3", g3(H2), events_set("C1", 1, "witness", assigned=4, revoked=0, lost=2),
         lambda ctx: loops(ctx) == [1, 2, 3, 4, 5]),
        ("no_loop_any", "G3", g3(H2), at("parsed", all_c1_witness),
         lambda ctx: recompute(ctx)[2] == "not_tested" and recompute(ctx)[7] == "untestable"),
        ("error_in_loop", "G3", g3(H3 + " contradicted, expected holds"),
         at("parsed", lambda ctx: rep(ctx, "C1", 4)["consumer"]["member_consumer_errors"].__setitem__("subject_1", 1)), None),
        ("error_outside_loop", "G3", g3(H2), at("parsed", error_outside), lambda ctx: recompute(ctx)[2] == "holds"),
        ("error_c0", "G3", g3("both.consumer_errors"),
         at("parsed", lambda ctx: rep(ctx, "C0", 1)["consumer"]["member_consumer_errors"].__setitem__("subject_2", 1)),
         lambda ctx: recompute(ctx)[0] == "holds" and recompute(ctx)[2] == "holds"),
        ("c1_four_counted", "G3", g3(H2), {"after_g2": four_counted}, lambda ctx: recompute(ctx)[7] == "no_verdict"),
        ("cnp_zero", "G3", g3("configurations.C1.records_during_c1"), at("parsed", cnp_zero),
         lambda ctx: recompute(ctx)[4]["finding"] is False),
        ("records_changed", "G3", g3("configurations.C1.records_during_c1"), at("parsed", records_changed), None),
        ("kill_count_c1", "G3", g3("precondition 1"), at("parsed", lambda ctx: rep(ctx, "C1", 2)["consumer"].__setitem__("kill_count", 20)), None),
        ("offsets_short", "G3", g3("precondition 1"), at("parsed", offsets_short), None),
        ("count_sum_short", "G3", g3("precondition 2"), count_set("C0", 3, processed_once=915), None),
        ("instance_exit", "G3", g3("precondition 3"),
         at("parsed", lambda ctx: ctx.instance_end[(2, 2)]["terminated"].__setitem__("exit_code", 0)), None),
        ("instance_unconfirmed", "G3", g3("precondition 3"),
         at("parsed", lambda ctx: ctx.instance_end[(5, 1)].__setitem__("end_confirmed", False)), None),
        ("pause_cont_failed", "G3", g3("precondition 4"),
         at("parsed", lambda ctx: ctx.pause[3]["pauses"][1]["cont_attempts"][0].__setitem__("exit_code", 1)), None),
        ("pause_short", "G3", g3("precondition 4"), pause_pause(5, 1, stop_length_seconds=9.999), None),
        ("pause_at_lower", "G3", g3("stop_length_seconds"), pause_pause(5, 1, stop_length_seconds=10.0), None),
        ("pause_long", "G3", g3("precondition 4"), pause_pause(1, 0, stop_length_seconds=20.001), None),
        ("pause_at_upper", "G3", g3("stop_length_seconds"), pause_pause(1, 0, stop_length_seconds=20.0), None),
        ("pause_late", "G3", g3("precondition 4"), at("parsed", pause_late), None),
        ("root_sum", "G4", None, at("parsed", lambda ctx: ctx.cand["C0"]["consumer"]["counts"].__setitem__("committed_never_processed", 1924)), None),
        ("archive_complete_true", "G5", None, at("parsed", lambda ctx: ctx.receipt["C0"].__setitem__("archive_complete", True)), None),
        ("extra_gap", "G5", None, at("parsed", lambda ctx: ctx.receipt["C1"]["gaps"].append(copy.deepcopy(ctx.receipt["C1"]["gaps"][0]))), None),
        ("object_missing", "G5", None,
         at("parsed", lambda ctx: next(o for o in ctx.manifest["C1"]["objects"] if o["kind"] == "consumer_record").__setitem__("state", "missing")), None),
        ("witness_r3_cut", "G5", None, at("parsed", lambda ctx: ctx.witness_status[("C0", 3)].__setitem__("complete", False)), None),
        ("receipt_phase", "G5", None, at("parsed", lambda ctx: ctx.receipt["C1"]["identity"].__setitem__("phase", "C0")), None),
        ("pause_manifest_hash", "G6", None,
         at("parsed", lambda ctx: next(o for o in ctx.manifest["C1"]["objects"]
                                       if o["kind"] == "consumer_pause" and o["source"]["name"] == ctx.pause_path[4]).__setitem__("sha256", "0" * 64)), None),
        ("mutation_incomplete", "G10", None, at("parsed", lambda ctx: ctx.summary.__setitem__("measurement_complete", False)), None),
        ("mutation_commit", "G10", None, at("parsed", lambda ctx: ctx.summary.__setitem__("commit", HEAD)), None),
        ("rows_sum_short", "G11", None, at("parsed", rows_short), None),
        ("rows_c1r5_extra", "G11", None, at("parsed", lambda ctx: ctx.rows[("C1", 5)]["partitions"].append((12, 1))), None),
        ("rows_partition_32", "G11", None, at("parsed", rows_move), None),
        ("rows_zero_count", "G11", None, rows_add(("C0", 1), (7, 0)), None),
        ("diagnosis_run_in_json", "G9", None, {"json": lambda box: box.__setitem__(0, box[0] + "47503551219")}, None),
        ("rows_unsorted", "G11", None, at("parsed", swap_rows), None),
        ("candidate_count_moved", "G11", None, at("parsed", count_moved), None),
        ("non_ascii", "G8", None, md_replace("## Sources", "## Sources " + chr(0x2013)), None),
        ("verifier_term_early", "G9", "the report opening differs", md_replace("In run 47620005983 on", "In run 47620005983 restart_rebalance on"), None),
        ("diagnosis_run_named", "G9", None, md_replace("## Sources\n", "## Sources\n\n47503551219\n"), None),
        ("report_edit", "G7", None, {"committed": committed_edit}, None),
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
    for name, code, prefix, hooks, extra in cases:
        mode = "check" if code == "G7" else "render"
        try:
            pipeline(copy.deepcopy(raw), mode=mode, hooks=hooks)
        except Fail as error:
            ok = error.code == code and (prefix is None or error.text.startswith(prefix))
            if ok and extra is not None:
                ok = bool(extra(LAST[0]))
                if not ok:
                    print(f"FAIL {name}: the extra assertion on the recomputed values did not hold")
                    problems += 1
                    continue
            if ok:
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
