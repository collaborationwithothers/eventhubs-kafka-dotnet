"""Run the five repeats of a consumer scenario (C01, C02, C03, C04, C06, C07, C09, C10, C14, C18, H02, K02, K03, K04) with a subject and a witness member Job per repeat (and a zombie member Job in phase C0 of C14).

Each repeat starts the two consumer members, polls their records until both hold an assignment, then runs the
start line, the load generator, the member waits and the verifier. The workflow alone creates, waits for and
deletes every Job (ADR-020). The order and the records are set by docs/operations/consumer-workflow.md; this
module records what happened and judges nothing.
"""
import importlib.util
import json
import math
import os
import re
import sys
import threading
import time
from datetime import timedelta, timezone
from pathlib import Path


def load_pod_watch():
    """The shared watch and log-stream module, loaded by path as phase.py loads its siblings, once per process."""
    module = sys.modules.get("parchwell_pod_watch")
    if module is None:
        spec = importlib.util.spec_from_file_location("parchwell_pod_watch", Path(__file__).with_name("pod_watch.py"))
        module = importlib.util.module_from_spec(spec)
        sys.modules["parchwell_pod_watch"] = module
        spec.loader.exec_module(module)
    return module


_pod_watch = load_pod_watch()
Watch, LogStream, terminated_state, utc = _pod_watch.Watch, _pod_watch.LogStream, _pod_watch.terminated_state, _pod_watch.utc


def load_coredns_logging():
    """The shared CoreDNS logging module (K04), loaded by path as load_pod_watch does, once per process."""
    module = sys.modules.get("parchwell_coredns_logging")
    if module is None:
        spec = importlib.util.spec_from_file_location("parchwell_coredns_logging", Path(__file__).with_name("coredns_logging.py"))
        module = importlib.util.module_from_spec(spec)
        sys.modules["parchwell_coredns_logging"] = module
        spec.loader.exec_module(module)
    return module


dns = load_coredns_logging()


def load_pod_snapshot():
    """The pod snapshot redaction module of the lifecycle scripts, loaded by path, once per process."""
    module = sys.modules.get("parchwell_pod_snapshot")
    if module is None:
        source = Path(__file__).resolve().parents[1] / "lifecycle/pod_snapshot.py"
        spec = importlib.util.spec_from_file_location("parchwell_pod_snapshot", source)
        module = importlib.util.module_from_spec(spec)
        sys.modules["parchwell_pod_snapshot"] = module
        spec.loader.exec_module(module)
    return module


pod_snapshot = load_pod_snapshot()

SLOTS = (1, 2, 3, 4, 5)
BAD_OUTCOMES = frozenset(("render_failed", "apply_failed", "unknown", "collect_error", "not_attempted"))  # equals phase.py BAD_OUTCOMES
MEMBERS = (("subject", "consumer-subject"), ("witness", "consumer-witness"))
# C14 phase C0 only (plan c14-run 3C.2 Z1): a third member joins the group and consumes but never processes. Its Job is applied after the witness's.
ZOMBIE_SCENARIOS = ("C14",)
ZOMBIE_PHASE = "C0"
ZOMBIE_MEMBERS = MEMBERS + (("zombie", "consumer-zombie"),)
READINESS_MODE = "consumer-readiness"
CONTAINER = "consumer-record"
# Policy values set by Hari (decision 6925863575 and the readiness answer of decision 6915070211), not measurements.
CONSUMER_PHASE_SECONDS = 7200
CONSUMER_REPEAT_RESERVE_SECONDS = 5100
READINESS_CAP_SECONDS = 300
READINESS_INTERVAL_SECONDS = 5
# Policy values set by Hari on 2026-11-19 (issue 556 decision), not measurements: the write check before the repeats.
STORAGE_CHECK_INTERVAL_SECONDS = 60
STORAGE_CHECK_CAP_SECONDS = 1800
STORAGE_CHECK_MODE = "consumer-storage-check"
STORAGE_CHECK_NOT_READY = "consumer_storage_access_not_ready"
REPEAT_NOT_COUNTED = "consumer_repeat_not_counted"
# The pod prints cause= from ExceptionSummary.Describe, which never copies an exception message; its characters are fixed.
STORAGE_CHECK_RESULT = re.compile(
    r"consumer_storage_check result=(ok|failed|probe_delete_failed|configuration_invalid)(?: cause=([A-Za-z0-9._`+?>()= -]{1,1024}))?")
TERMINATION_RESERVE = 5  # equals phase.py TERMINATION_RESERVE: Phase.run refuses a command with this many seconds or fewer left
PARTITIONS = 32  # infra/ephemeral/eventhubs.tf, document-events partition_count
# The subject CPU limit in millicores that a (scenario, phase) renders with, where the chart default does not apply. K02 C1 is the
# `subject_cpu_limit_millicores` of scenarios/K02/scenario.yaml consumer_processing.configurations.C1 (plan k02-run 3A.1); a test compares the two.
SUBJECT_CPU_LIMITS = {("K02", "C1"): 200}
# The subject memory limit in MiB that a (scenario, phase) renders with, where the chart default does not apply. K03 C1 is the
# `subject_memory_limit_mib` of scenarios/K03/scenario.yaml consumer_processing.configurations.C1 (plan k03-run 3B.0, 3C.3); a test compares the two.
SUBJECT_MEMORY_LIMITS = {("K03", "C1"): 192}
RECORD_BLOB_MAXIMUM = 65536 * 40000  # the worker's row cap times rows per blob (ConsumerRecordLimits.cs)
LIST_LIMIT = 1000
WAIT_MARGIN_SECONDS = 90
COLLECT_SECONDS = 210
RECORD_BLOB = r"[^/]+/record/[0-9]{6}\.jsonl"
# C18, C06, C02, C07 and C09 (docs/operations/consumer-workflow.md "Order of one repeat", S3a and S4a). The 60 s is the policy value of decision 7239828212, point 2;
# the 180 s of C07 is scenarios/C07/scenario.yaml, consumer_processing.configurations.C0.stop.after_start_line_ms, a test compares the two (plan c07-run 3C.2 O0).
STOP_SCENARIOS = ("C18", "C06", "C02", "C07", "C09")
# C07, and C14 in phase C1 only (S3a to S6o): 60 s after the start line returned, a second subject instance, the overlap Job, is applied while the first
# runs. C07 stops the first instance by a pod delete; C14 does not stop it: a fenced first instance ends by itself (plan c14-run 3C.2 V1).
OVERLAP_SCENARIOS = ("C07", "C14")
OVERLAP_PHASES = {"C07": ("C0", "C1"), "C14": ("C1",)}
OVERLAP_MODE = "consumer-overlap"
OVERLAP_DIALECT = "c07_overlap_start"
OVERLAP_DIALECTS = {"C07": OVERLAP_DIALECT, "C14": "c14_overlap_start"}
OVERLAP_AFTER_START_LINE_SECONDS = 60  # scenarios/C07/scenario.yaml, overlap.after_start_line_ms divided by 1000; a test compares
OVERLAP_RENDER_FAILED = "consumer_overlap_render_failed"
OVERLAP_APPLY_FAILED = "consumer_overlap_apply_failed"
OVERLAP_NOT_APPLIED = "consumer_overlap_not_applied"
OVERLAP_KEYS = frozenset(("schema_version", "dialect", "first_pod", "first_pod_uid", "overlap_job", "start_line_returned_at", "scheduled_at",
                          "read_started_at", "read_exit_code", "first_running", "apply_started_at", "apply_exit_code", "confirmed"))
# C06 only (S4b to S4d): after the stop, the first subject instance's Job is replaced by a successor Job with the same name.
SUCCESSOR_SCENARIOS = ("C06",)
# C04 in phase C0 only (docs/operations/consumer-workflow.md "C04 C0 repeat"): the subject runs as SUBJECT_INSTANCES sequential instances. Every
# instance is the subject Job of the repeat, started again under the same name after the previous instance ended and its Job was deleted.
INSTANCE_SCENARIOS = ("C04",)
INSTANCE_PHASE = "C0"
SUBJECT_INSTANCES = 3  # scenarios/C04/scenario.yaml, consumer_processing.configurations.C0.subject_instances; a test compares the two
INSTANCE_MODE = "consumer-instance-{}"  # the state record of instance k, for k from 2
INSTANCE_END_UNCONFIRMED = "consumer_instance_end_unconfirmed"
INSTANCE_END_DIALECT = "c04_instance_end"
SUBJECT_MODE = "consumer-subject"
SUCCESSOR_MODE = "consumer-successor"
END_CONFIRM_SECONDS = 60  # policy values of decision 7277628363 point 4: the cap and the poll of step S4b, not measurements
END_POLL_SECONDS = 1
SAFETY_READ_ATTEMPTS = 20
SAFETY_READ_RETRY_SECONDS = 0.05
WAIT_EXHAUSTED = "consumer_wait_exhausted"
DELETE_UNCONFIRMED = "consumer_delete_unconfirmed"
SUCCESSOR_APPLY_FAILED = "consumer_apply_failed"
STOP_AFTER_START_LINE_SECONDS = {"C18": 60, "C06": 60, "C02": 60, "C07": 180, "C09": 60}  # seconds after the start line returned, per scenario
SUBJECT_CONTAINER = "enrichment-consumer"
STOP_LOG_BYTE_LIMIT = 1048576
STOP_POD_UNAVAILABLE = "consumer_stop_pod_unavailable"
STOP_UNCONFIRMED = "consumer_stop_unconfirmed"
# Command bounds, from phase.py (render 120 s, apply 60 s, wait deadline + WAIT_MARGIN_SECONDS, collect COLLECT_SECONDS), delete_confirm below
# (120 s and 30 s) and the member Job deadlines of charts/parchwell/values.yaml. The worst case of a repeat is a sum of these bounds, not a measurement.
RENDER_SECONDS = 120
APPLY_SECONDS = 60
DELETE_CONFIRM_SECONDS = 150
MEMBER_DEADLINE_SECONDS = 1800
START_LINE_DEADLINE_SECONDS = 150
LOADGEN_DEADLINE_SECONDS = 1140
VERIFY_DEADLINE_SECONDS = 750
POD_READ_SECONDS = 30  # the C18 and C06 read of the subject's pod
STREAM_STOP_SECONDS = 25  # the bounded stop of the watch (15 s) and of the log stream (10 s)
POD_DELETE_SECONDS = 60  # the command bound of the pod delete
# C04 in phase C1 only (docs/operations/consumer-workflow.md "Order of one repeat", the C04 phase C1 bullet): the workflow stops the subject's process twice with SIGSTOP and resumes it
# with SIGCONT, so that its session times out (plan c04-redesign 3.7). The 60 s, 150 s, 15 s, 10.0 s and 20.0 s are policy values of decision 7438691182; the exec bound, the retries and their spacing are set by plan 3.7. None is a measurement.
PAUSE_SCENARIOS = ("C04",)
PAUSE_PHASE = "C1"
PAUSE_AFTER_START_LINE_SECONDS = (60, 150)  # scenarios/C04/scenario.yaml, configurations.C1.pause.after_start_line_ms divided by 1000; a test compares
PAUSE_SECONDS = 15  # scenarios/C04/scenario.yaml, configurations.C1.pause.duration_ms divided by 1000; a test compares
PAUSE_STOP_LENGTH_MINIMUM = 10.0  # a pause counts when its stop length, on the pod's clock, is in this range, ends included
PAUSE_STOP_LENGTH_MAXIMUM = 20.0
PAUSE_EXEC_SECONDS = 60  # the command bound of one exec
PAUSE_CONT_RETRIES = 2  # a failed CONT is retried at most this many times, PAUSE_CONT_RETRY_SECONDS apart
PAUSE_CONT_RETRY_SECONDS = 5
PAUSE_FAILED = "consumer_pause_failed"
EVICTION_SCENARIOS = ("K02", "K03", "K04")
# K04 (plan k04-run 3B.3 and 3B.4): every repeat runs with CoreDNS query logging on, and counts each member's DNS queries.
DNS_SCENARIOS = ("K04",)
DNS_DIALECT = "k04_dns_evidence"
DNS_STATE_KEY = "k04_dns"
DNS_NOT_COUNTED = "consumer_dns_not_counted"
# Caps of plan k04-run 3B.3, not measurements. The start read's cap is dns.START_READ_CAP_SECONDS.
DNS_ADDRESS_CAP_SECONDS = 60  # the two members' pod address and UID, after readiness
DNS_END_CAP_SECONDS = 150  # the start-line and load generator addresses and the end read, together
POD_EVICTED = "consumer_pod_evicted"  # a K02, K03 or K04 member's pod was evicted from its node: the repeat is invalid and is not verified (plan k02-run 3C.3)
PAUSE_DIALECT = "c04_pause"
PAUSE_PROGRAM = "Parchwell.Enrichment"
# Run inside the subject's container by `bash -c`. A process matches when its program (first `cmdline` field) has the basename of the worker, or
# the basename `dotnet` and the second field is exactly the worker's library: the published image's entrypoint is
# ["dotnet", "/app/Parchwell.Enrichment.dll"] (decision 7443482174). The exec's own bash has the first field `bash`, so it cannot match.
# Zero or several matches exit 3.
STOP_SCRIPT = """m=""
for d in /proc/[0-9]*; do
  p=${d#/proc/}
  [ "$p" = "$$" ] && continue
  a0="" a1=""
  { IFS= read -r -d '' a0; IFS= read -r -d '' a1; } 2>/dev/null < "$d/cmdline"
  b=${a0##*/}
  if [ "$b" = "Parchwell.Enrichment" ] || { [ "$b" = "dotnet" ] && [ "$a1" = "/app/Parchwell.Enrichment.dll" ]; }; then m="$m $p"; fi
done
set -- $m
[ "$#" -eq 1 ] || exit 3
echo "$1"
date +%s.%N
kill -STOP "$1"
"""
CONT_SCRIPT = """a0="" a1=""
{ IFS= read -r -d '' a0; IFS= read -r -d '' a1; } 2>/dev/null < "/proc/$1/cmdline"
b=${a0##*/}
[ "$b" = "Parchwell.Enrichment" ] || { [ "$b" = "dotnet" ] && [ "$a1" = "/app/Parchwell.Enrichment.dll" ]; } || exit 3
date +%s.%N
kill -CONT "$1"
"""
CONT_ANY_SCRIPT = STOP_SCRIPT.replace("kill -STOP", "kill -CONT")  # when the STOP printed no PID
FAILURE_LINE = re.compile(r"consumer_processing_failed reason=([a-z_]{1,64}) ")


def worst_case_seconds(scenario, phase="C0"):
    """The configured worst case of one repeat, from command bounds: every step takes its maximum.

    A member wait is the rest of its Job deadline (at least 1 s) plus WAIT_MARGIN_SECONDS, so a wait that starts late is short.
    Run as a script, this module prints the sums for C01, C18, C06, C04, C02, C07, C09 and H02; docs/operations/consumer-workflow.md records them.
    The C04 sum is the C0 repeat. A C04 C1 repeat is a C01 repeat plus the pause thread, which runs beside the load generator (phase="C1"). The sum does not count the 30 s command bound
    of the pod read before the start line, because the plan fixes the sum (plan c04-redesign 3.7 P4); with it a C1 repeat is 30 s longer, still within the reserve.
    For C04 phase C0 it does not count the 30 s command bound of each end-confirmation
    read (instance_confirm_end), because the plan fixes the sum.
    """
    def job(deadline):  # render, apply, wait to the deadline plus the margin, collect
        return RENDER_SECONDS + APPLY_SECONDS + deadline + WAIT_MARGIN_SECONDS + COLLECT_SECONDS

    def wait_end(start, applied):
        return start + max(1, MEMBER_DEADLINE_SECONDS - (start - applied)) + WAIT_MARGIN_SECONDS

    if scenario in DNS_SCENARIOS:  # C01's steps, plus the start read, the address read and the end read (plan k04-run 3B.6)
        return worst_case_seconds("C01", phase) + dns.START_READ_CAP_SECONDS + DNS_ADDRESS_CAP_SECONDS + DNS_END_CAP_SECONDS
    stop = scenario in STOP_SCENARIOS
    subject_applied = RENDER_SECONDS + APPLY_SECONDS
    witness_applied = subject_applied + RENDER_SECONDS + APPLY_SECONDS
    if scenario in ZOMBIE_SCENARIOS and phase == "C1":
        # C14 phase C1 (plan c14-run 3C.2 Z5): C01's steps, the pod read before the start line, the overlap's render, and the overlap thread (the 60 s
        # delay, the pod read and the apply) beside S5, without a stream stop, a pod delete or a stop delay. S6o follows S6 and precedes S7.
        now = witness_applied + READINESS_CAP_SECONDS + POD_READ_SECONDS + RENDER_SECONDS
        start_line_returns = now + job(START_LINE_DEADLINE_SECONDS)
        loadgen_ends = start_line_returns + job(LOADGEN_DEADLINE_SECONDS)
        overlap_applied = start_line_returns + OVERLAP_AFTER_START_LINE_SECONDS + POD_READ_SECONDS + APPLY_SECONDS
        now = max(loadgen_ends, overlap_applied)
        for applied in (subject_applied, overlap_applied, witness_applied):
            now = wait_end(now, applied) + COLLECT_SECONDS + DELETE_CONFIRM_SECONDS
        return now + job(VERIFY_DEADLINE_SECONDS)
    if scenario in ZOMBIE_SCENARIOS:
        # C14 phase C0: C01's steps with a third member's render, apply, wait, collection and delete after the witness's.
        zombie_applied = witness_applied + RENDER_SECONDS + APPLY_SECONDS
        now = zombie_applied + READINESS_CAP_SECONDS
        start_line_returns = now + job(START_LINE_DEADLINE_SECONDS)
        now = start_line_returns + job(LOADGEN_DEADLINE_SECONDS)
        for applied in (subject_applied, witness_applied, zombie_applied):
            now = wait_end(now, applied) + COLLECT_SECONDS + DELETE_CONFIRM_SECONDS
        return now + job(VERIFY_DEADLINE_SECONDS)
    now = witness_applied + READINESS_CAP_SECONDS + (POD_READ_SECONDS if stop else 0)
    if scenario in OVERLAP_SCENARIOS:
        now += RENDER_SECONDS  # O1: the overlap Job is rendered on the main thread before the start line
    start_line_returns = now + job(START_LINE_DEADLINE_SECONDS)
    loadgen_ends = start_line_returns + job(LOADGEN_DEADLINE_SECONDS)
    if scenario in INSTANCE_SCENARIOS and phase == INSTANCE_PHASE:
        # The instance thread starts when the start line returns and runs beside S5: for each instance I1 (the wait, anchored to that
        # instance's apply), I2 (the end confirmation), I3 (the collection) and the delete and confirm; before the next instance it also renders
        # and applies. The main thread then continues at the later of the two, with the witness.
        thread = start_line_returns
        applied = subject_applied
        for instance in range(1, SUBJECT_INSTANCES + 1):
            thread = wait_end(thread, applied) + END_CONFIRM_SECONDS + COLLECT_SECONDS + DELETE_CONFIRM_SECONDS
            if instance < SUBJECT_INSTANCES:
                thread += RENDER_SECONDS + APPLY_SECONDS
                applied = thread
        now = max(loadgen_ends, thread)
        now = wait_end(now, witness_applied) + COLLECT_SECONDS + DELETE_CONFIRM_SECONDS
    elif scenario in SUCCESSOR_SCENARIOS:
        # The stop thread runs beside S5: 60 s delay, the pod delete, S4b, the stream stops, S4c (wait, collect, delete_confirm) and S4d.
        thread = start_line_returns + STOP_AFTER_START_LINE_SECONDS[scenario] + POD_DELETE_SECONDS + END_CONFIRM_SECONDS + STREAM_STOP_SECONDS
        thread = wait_end(thread, subject_applied) + COLLECT_SECONDS + DELETE_CONFIRM_SECONDS + RENDER_SECONDS + APPLY_SECONDS
        successor_applied = thread
        now = max(loadgen_ends, thread)
        for applied in (successor_applied, witness_applied):  # S6 (successor), then S7 (witness)
            now = wait_end(now, applied) + COLLECT_SECONDS + DELETE_CONFIRM_SECONDS
    else:
        now = loadgen_ends + (STREAM_STOP_SECONDS if stop else 0)
        if scenario in OVERLAP_SCENARIOS:
            # The overlap thread runs beside S5: the 60 s delay, the pod read and the apply. The stop thread: its delay and the pod delete.
            # S6o (the overlap Job's wait, anchored to its own apply, its collection and its delete and confirm) follows S6 and precedes S7.
            overlap_applied = start_line_returns + OVERLAP_AFTER_START_LINE_SECONDS + POD_READ_SECONDS + APPLY_SECONDS
            threads_end = start_line_returns + max(OVERLAP_AFTER_START_LINE_SECONDS + POD_READ_SECONDS + APPLY_SECONDS,
                                                   STOP_AFTER_START_LINE_SECONDS[scenario] + POD_DELETE_SECONDS)
            now = max(now, threads_end)
            now = wait_end(now, subject_applied) + COLLECT_SECONDS + DELETE_CONFIRM_SECONDS
            now = wait_end(now, overlap_applied) + COLLECT_SECONDS + DELETE_CONFIRM_SECONDS
            now = wait_end(now, witness_applied) + COLLECT_SECONDS + DELETE_CONFIRM_SECONDS
            return now + job(VERIFY_DEADLINE_SECONDS)
        if scenario in PAUSE_SCENARIOS and phase == PAUSE_PHASE:
            # The pause thread starts when the start line returns: for each pause the wait for its time (or the end of the earlier pause, if later),
            # one bounded STOP exec, and one CONT exec with its retries. The main thread continues at the later of the thread's end and S5's end.
            thread = 0
            for delay in PAUSE_AFTER_START_LINE_SECONDS:
                thread = (max(thread, delay) + PAUSE_EXEC_SECONDS
                          + (PAUSE_CONT_RETRIES + 1) * PAUSE_EXEC_SECONDS + PAUSE_CONT_RETRIES * PAUSE_CONT_RETRY_SECONDS)
            now = max(loadgen_ends, start_line_returns + thread)
        for applied in (subject_applied, witness_applied):
            now = wait_end(now, applied) + COLLECT_SECONDS + DELETE_CONFIRM_SECONDS
    return now + job(VERIFY_DEADLINE_SECONDS)


# Policy values (decision 7277628363 point 5), not measurements: the C06 reserve is worst_case_seconds("C06") rounded up to 100 s,
# and the C06 phase budget is that reserve plus 2800 s. Every other consumer scenario keeps the two values above.
C06_REPEAT_RESERVE_SECONDS = 6600
C06_PHASE_SECONDS = C06_REPEAT_RESERVE_SECONDS + 2800
# C04 phase C0 (decision 7406390957, Q6), not measurements: the reserve is worst_case_seconds("C04") rounded up to 100 s, and the phase budget is
# that reserve plus 2800 s. C04 phase C1 and every other consumer scenario keep the two values above.
C04_REPEAT_RESERVE_SECONDS = 9200
C04_PHASE_SECONDS = C04_REPEAT_RESERVE_SECONDS + 2800
# C07 (decisions 7466001297 point 4 and 7466468646), policy values, not measurements: the reserve of 6600 s is the decided value, not a rounding of
# worst_case_seconds("C07"), which is below it; the phase budget is the reserve plus four repeats of 1300 s.
C07_REPEAT_RESERVE_SECONDS = 6600
C07_PHASE_SECONDS = 11800
# C14, both phases (plan c14-run Q3, decision 7580778876 point 7), policy values, not measurements: the values C07 has, as a decided choice of its own.
C14_REPEAT_RESERVE_SECONDS = 6600
C14_PHASE_SECONDS = 11800
# K03, both phases (plan k03-run Q4 (A)), policy values of plan k03-run Q4, not measurements: the default reserve, and a phase budget that starts a repeat
# while at most 2400 s of the phase have passed.
K03_REPEAT_RESERVE_SECONDS = 5100
K03_PHASE_SECONDS = K03_REPEAT_RESERVE_SECONDS + 4 * 600
# K04, both phases (plan k04-run Q5), policy values, not measurements: the reserve is worst_case_seconds("K04") rounded up to 100 s,
# and the phase budget is that reserve plus four repeats of 600 s.
K04_REPEAT_RESERVE_SECONDS = 5400
K04_PHASE_SECONDS = K04_REPEAT_RESERVE_SECONDS + 4 * 600
# C09, both phases (plan c09-run Q4), policy values, not measurements: the default reserve, and a phase budget of that reserve plus four repeats of
# 1000 s, because the default budget would not let the last repeats start.
C09_REPEAT_RESERVE_SECONDS = 5100
C09_PHASE_SECONDS = C09_REPEAT_RESERVE_SECONDS + 4 * 1000
# H02 (plan h02-run Q4), policy values, not measurements: the default reserve, and a phase budget of that reserve plus four repeats of 1100 s,
# because its member window is longer than the default budget allows five repeats for.
H02_REPEAT_RESERVE_SECONDS = 5100
H02_PHASE_SECONDS = H02_REPEAT_RESERVE_SECONDS + 4 * 1100


def budget(scenario, phase="C0"):
    """(phase budget, repeat reserve) in seconds."""
    if scenario == "C06":
        return C06_PHASE_SECONDS, C06_REPEAT_RESERVE_SECONDS
    if scenario in ZOMBIE_SCENARIOS:  # before the OVERLAP_SCENARIOS branch below, which would return C07's pair for C14
        return C14_PHASE_SECONDS, C14_REPEAT_RESERVE_SECONDS
    if scenario in OVERLAP_SCENARIOS:
        return C07_PHASE_SECONDS, C07_REPEAT_RESERVE_SECONDS
    if scenario in INSTANCE_SCENARIOS and phase == INSTANCE_PHASE:
        return C04_PHASE_SECONDS, C04_REPEAT_RESERVE_SECONDS
    if scenario == "K03":
        return K03_PHASE_SECONDS, K03_REPEAT_RESERVE_SECONDS
    if scenario == "C09":
        return C09_PHASE_SECONDS, C09_REPEAT_RESERVE_SECONDS
    if scenario == "H02":
        return H02_PHASE_SECONDS, H02_REPEAT_RESERVE_SECONDS
    if scenario in DNS_SCENARIOS:
        return K04_PHASE_SECONDS, K04_REPEAT_RESERVE_SECONDS
    return CONSUMER_PHASE_SECONDS, CONSUMER_REPEAT_RESERVE_SECONDS


class ConsumerRepeats:
    def __init__(self, phase, strict_json):
        self.p = phase
        self.strict_json = strict_json
        self.coredns_pods = []  # K04: the (name, UID) of the CoreDNS pods recorded when logging was enabled
        self.coredns_log_bytes = None

    # -- records -----------------------------------------------------------------------------------------

    def blank(self, mode, repeat, job):
        return {"job": job, "repeat": repeat, "mode": mode,
                **{step: None for step in ("render", "apply", "wait", "collect", "delete", "confirm")},
                "deadline": None, "outcome": "not_attempted"}

    def append(self, record):
        state = self.p.state()
        state["modes"].append(record)
        self.p.save_state(state)
        return len(state["modes"]) - 1

    def save(self, index, record, **state_changes):
        state = self.p.state()
        state["modes"][index] = record
        state.update(state_changes)
        self.p.save_state(state)

    def safety_stop(self):
        return bool(self.p.state().get("safety_stop", False))

    def safety_stop_from_thread(self):
        """safety_stop() for the C06 stop thread, as (safety stop, file unreadable). The main thread rewrites phase-status.json in place
        (truncate, then write), so a read from this thread can see a torn file; it is retried, and a file that stays unreadable counts as
        a safety stop (no new Job). The main thread then sets the safety stop itself, so that the record and the state agree."""
        for _ in range(SAFETY_READ_ATTEMPTS):
            try:
                return self.safety_stop(), False
            except Exception:  # phase.Failure from the strict JSON reader; this module cannot import it
                time.sleep(SAFETY_READ_RETRY_SECONDS)
        return True, True

    def job(self, mode, repeat):
        return self.p.mode_job(self.p.read("phase.json"), mode, repeat)

    def scenario(self):
        return self.p.read("phase.json")["scenario"]

    def repeat_members(self):
        """The member Jobs of a repeat, in the order they are applied: subject and witness, and C14 in phase C0 adds the zombie."""
        phase = self.p.read("phase.json")
        return ZOMBIE_MEMBERS if phase["scenario"] in ZOMBIE_SCENARIOS and phase["phase"] == ZOMBIE_PHASE else MEMBERS

    def overlap_repeat(self):
        """True for a repeat that applies the overlap Job: C07 in both phases, C14 in phase C1."""
        phase = self.p.read("phase.json")
        return phase["scenario"] in OVERLAP_SCENARIOS and phase["phase"] in OVERLAP_PHASES[phase["scenario"]]

    def instance_repeat(self):
        """True for a repeat that runs the subject as sequential instances: C04 in phase C0."""
        phase = self.p.read("phase.json")
        return phase["scenario"] in INSTANCE_SCENARIOS and phase["phase"] == INSTANCE_PHASE

    def instance_record(self, repeat, instance, **fields):
        """The state record of subject instance 2 or later. Its rendered Job is the subject Job of the repeat, so it has that Job's name."""
        record = self.blank(INSTANCE_MODE.format(instance), repeat, self.job(SUBJECT_MODE, repeat))
        record.update(fields)
        return record

    def overlap_record(self, repeat, **fields):
        """The state record of the C07 or C14 overlap Job: its own Job, mode consumer-overlap."""
        record = self.blank(OVERLAP_MODE, repeat, self.job(OVERLAP_MODE, repeat))
        record.update(fields)
        return record

    def successor_record(self, repeat, **fields):
        """The state record of a C06 successor. Its rendered Job is the subject Job of the repeat, so it has that Job's name."""
        record = self.blank(SUCCESSOR_MODE, repeat, self.job(SUBJECT_MODE, repeat))
        record.update(fields)
        return record

    # -- the phase -------------------------------------------------------------------------------------------

    def run(self):
        reason = self.enable_dns_logging() if self.scenario() in DNS_SCENARIOS else None
        if reason is None and not self.storage_access():
            reason = STORAGE_CHECK_NOT_READY
        if reason is None and self.scenario() in DNS_SCENARIOS:
            reason = self.confirm_dns_logging()
        if reason is not None:
            for repeat in SLOTS:
                self.skip_repeat(repeat, "safety_stop" if self.safety_stop() else reason)
            return int(any(record["outcome"] in BAD_OUTCOMES for record in self.p.state()["modes"]))
        started = time.monotonic()  # the check above is not part of the consumer phase budget
        phase = self.p.read("phase.json")
        phase_seconds, reserve_seconds = budget(phase["scenario"], phase["phase"])
        for repeat in SLOTS:
            if self.safety_stop():
                self.skip_repeat(repeat, "safety_stop")
            elif repeat > SLOTS[0] and self.first_repeat_not_counted():
                self.skip_repeat(repeat, REPEAT_NOT_COUNTED)
            elif started + phase_seconds - time.monotonic() < reserve_seconds:
                self.skip_repeat(repeat, "orchestration_deadline")
            else:
                self.repeat(repeat)
        return int(any(record["outcome"] in BAD_OUTCOMES for record in self.p.state()["modes"]))

    def first_repeat_not_counted(self):
        """True when the verify of repeat 1 did not end with exit 0, or never ran (its wait is null): repeat 1 is then not counted, and
        the later repeats of the configuration are skipped (issue 736, decision 7439120105 point 6)."""
        verify = [record for record in self.p.state()["modes"] if record["repeat"] == SLOTS[0] and record["mode"] == "verify"]
        return not verify or verify[-1]["wait"] != 0

    # -- K04 DNS evidence (plan k04-run 3B.3 and 3B.4) -----------------------------------------------------

    def coredns(self):
        return dns.CoreDNS(self.p, self.strict_json, time.monotonic, self.p.sleep)

    def save_dns_record(self, record):
        state = self.p.state()
        state[DNS_STATE_KEY] = record
        self.p.save_state(state)

    def enable_dns_logging(self):
        """Step 1: turn query logging on. The reason no repeat may start, or None."""
        reason, record, pods = self.coredns().enable()
        self.save_dns_record(record)
        self.coredns_pods = pods
        return reason

    def confirm_dns_logging(self):
        """Step 3: wait for the first query line. The reason no repeat may start, or None."""
        record = self.p.state()[DNS_STATE_KEY]
        record["confirmed"] = self.coredns().confirm(self.coredns_pods)
        self.save_dns_record(record)
        return None if record["confirmed"] else "query_logging_not_confirmed"

    def note_log_bytes(self, logs):
        """`log_bytes`: the largest total size of the CoreDNS logs that one read returned."""
        if logs:
            record = self.p.state()[DNS_STATE_KEY]
            record["log_bytes"] = max(record.get("log_bytes") or 0, sum(len(content) for content in logs.values()))
            self.save_dns_record(record)

    def dns_start_read(self):
        """Step 4: one read of the CoreDNS logs before the subject's render. A failed read does not stop the repeat."""
        reader = self.coredns()
        causes, logs = reader.capped(dns.START_READ_CAP_SECONDS, reader.read, self.coredns_pods)
        self.note_log_bytes(logs)
        return {"causes": causes, "logs": logs, "addresses": {}, "uids": {}}

    def job_pod(self, job):
        """(address, UID) of the Job's one pod; each is None when the Job has not exactly one pod or the read failed."""
        listing = self.p.private / f"{job}-dns-pods.json"
        if self.p.run(["kubectl", "get", "pods", "-n", "parchwell", "-l", f"job-name={job}", "-o", "json", "--request-timeout=30s"],
                      30, output=listing, maximum=4 * 1024 * 1024):
            return None, None
        try:
            items = self.strict_json(listing.read_bytes())["items"]
            if len(items) != 1:
                return None, None
            address, uid = dns.pod_address(items[0]["status"]["podIP"]), items[0]["metadata"]["uid"]
        except Exception:  # phase.strict_json raises phase.Failure, which this module cannot import
            return None, None
        return address, uid if isinstance(uid, str) and uid else None

    def dns_member_addresses(self, evidence, members):
        """Step 5, after readiness: the two members' pod address and pod UID. The addresses stay in memory and are never saved."""
        def read():
            for role, _ in MEMBERS:
                address, uid = self.job_pod(members[role]["record"]["job"])
                evidence["addresses"][role] = address if uid is not None else None
                evidence["uids"][role] = uid
        self.coredns().capped(DNS_ADDRESS_CAP_SECONDS, read)

    def dns_finish(self, repeat, evidence):
        """Step 6, after both members are collected: the other two pods' addresses and the end read; then the outcome, the counts and
        the repeat's evidence file. Returns the outcome. No log line, DNS name or address leaves this method."""
        reader = self.coredns()

        def read():
            for role, mode in (("start_line", "start-line"), ("loadgen", "loadgen")):
                evidence["addresses"][role] = self.job_pod(self.job(mode, repeat))[0]
            return reader.read(self.coredns_pods)

        causes, logs = reader.capped(DNS_END_CAP_SECONDS, read)
        self.note_log_bytes(logs)
        outcome = dns.dns_outcome(evidence["causes"] | causes, evidence["logs"], logs, evidence["addresses"])
        members = {"subject": None, "witness": None}
        if outcome == "counted":
            host = self.p.read("ephemeral-output.json")["eventhubs"]["value"]["bootstrap_servers"].rsplit(":", 1)[0]
            new_lines = [line for _, uid in self.coredns_pods
                         for line in logs[uid][len(dns.complete_lines(evidence["logs"][uid])):].split(b"\n") if line]
            for role, _ in MEMBERS:
                counts = dns.count_queries(new_lines, evidence["addresses"][role], host)
                members[role] = {"pod_uid": evidence["uids"][role], **{key: counts[key] for key in ("unparsed", "distinct_search_names", "rows")}}
        document = {"dialect": DNS_DIALECT, "schema_version": 1, "repeat": repeat, "outcome": outcome, "members": members}
        directory = self.p.artifacts / "k04-dns"
        directory.mkdir(mode=0o700, exist_ok=True)
        self.write_text(directory / f"r{repeat}.json", json.dumps(document, sort_keys=True, indent=2, allow_nan=False) + "\n")
        return outcome

    # -- storage access check ------------------------------------------------------------------------------

    def storage_access(self):
        """Write one probe blob as the consumer identity until it works or 1800 s have passed. Returns True when ready.

        Each attempt is one short Job of the Enrichment image under the enrichment-consumer service account.
        The attempt number takes the place of the repeat number in the Job name. The result goes to the phase
        state under consumer_storage_access, not to the records of a repeat.
        """
        began = time.monotonic()
        result = {"outcome": "not_ready", "attempts": 0, "elapsed_seconds": 0, "last_failure": None, "probe_delete_failed": False}
        ready = False
        while True:
            result["attempts"] += 1
            outcome, summary = self.storage_attempt(result["attempts"])
            result["probe_delete_failed"] |= outcome == "probe_delete_failed"
            ready = outcome in ("ok", "probe_delete_failed")
            result["last_failure"] = None if ready else summary
            result["elapsed_seconds"] = max(0, math.floor(time.monotonic() - began))
            result["outcome"] = "ready" if ready else "not_ready"
            self.save_storage_access(result)
            if ready or self.safety_stop():
                break
            self.p.sleep(STORAGE_CHECK_INTERVAL_SECONDS)
            if time.monotonic() - began >= STORAGE_CHECK_CAP_SECONDS:
                result["elapsed_seconds"] = max(0, math.floor(time.monotonic() - began))
                self.save_storage_access(result)
                break
        return ready

    def save_storage_access(self, result):
        state = self.p.state()
        state["consumer_storage_access"] = dict(result)
        self.p.save_state(state)

    def storage_attempt(self, attempt):
        """One attempt. Returns (ok | probe_delete_failed | failed, safe summary). It never raises."""
        job = self.p.mode_job(self.p.read("phase.json"), STORAGE_CHECK_MODE, attempt)
        if self.p.render(STORAGE_CHECK_MODE, attempt) is None:
            return "failed", "render_failed"
        rendered = self.p.private / f"rendered-{job}.yaml"
        outcome, summary = "failed", "apply_failed"
        if not self.p.run(["kubectl", "apply", "-f", str(rendered), "--request-timeout=30s"], 60):
            code = self.p.run(["bash", "infra/scripts/lifecycle/lifecycle.sh", "wait-job", job, "120"], 210)
            log = self.p.private / f"{job}.log"
            logged = self.p.run(["kubectl", "logs", f"job/{job}", "-n", "parchwell", "--request-timeout=30s"], 30, output=log, maximum=65536)
            outcome, summary = self.storage_result(code, log if not logged else None)
        self.delete_check_job(job)
        return outcome, summary

    def storage_result(self, wait_code, log):
        """Read the result line of the check pod. Only a line that matches the fixed grammar is kept."""
        line = None
        if log is not None:
            try:
                lines = [text for text in log.read_text(encoding="utf-8", errors="replace").splitlines()
                         if text.startswith("consumer_storage_check ")]
                line = STORAGE_CHECK_RESULT.fullmatch(lines[-1]) if lines else None
            except OSError:
                line = None
        if line is None:
            return "failed", f"wait_exit_{wait_code}_no_result"
        result, detail = line.group(1), line.group(2)
        if (result, wait_code) in (("ok", 0), ("probe_delete_failed", 1)):  # the pod exits 0 and 3; the wait reports Failed as 1
            return result, detail or ""
        return "failed", (detail or result)

    def delete_check_job(self, job):
        """Delete the check Job and confirm no pod remains; any failure sets safety_stop (as delete_confirm does)."""
        deleted = self.p.run(["kubectl", "delete", "job", job, "-n", "parchwell", "--ignore-not-found",
                              "--cascade=foreground", "--wait=true", "--timeout=90s", "--request-timeout=30s"], 120)
        confirmation = self.p.private / f"confirm-{job}.json"
        confirmed = self.p.run(["kubectl", "get", "pods", "-n", "parchwell", "-l", f"job-name={job}", "-o", "json",
                                "--request-timeout=30s"], 30, output=confirmation, maximum=4 * 1024 * 1024)
        empty = False
        if not confirmed:
            try:
                data = self.strict_json(confirmation.read_bytes())
                empty = isinstance(data, dict) and data.get("items") == []
            except Exception:  # phase.strict_json raises phase.Failure, which this module cannot import
                empty = False
        if deleted or confirmed or not empty:
            state = self.p.state()
            state["safety_stop"] = True
            self.p.save_state(state)
            print(f"safety_stop: pods of {job} may still run", flush=True)

    def skip_repeat(self, repeat, reason):
        """Append the records of a repeat that runs no command: six, seven for C06, C07 and C14 (in phase C1 its overlap record, in phase C0
        the zombie's), and eight for C04 in phase C0."""
        for _, mode in self.repeat_members():
            record = self.blank(mode, repeat, self.job(mode, repeat))
            record["reason"] = reason
            self.append(record)
        self.append(self.readiness_record(repeat, outcome="not_attempted", reason=reason))
        self.skip_modes(repeat, reason)

    def skip_modes(self, repeat, reason):
        """Append the start-line, load generator and verify records as not attempted; C06 adds its successor record between the last two,
        C07 its overlap record there, and C04 in phase C0 adds the records of subject instances 2 and later."""
        for mode in ("start-line", "loadgen"):
            self.p.run_mode(mode, repeat, skip_reason=reason)
        if self.scenario() in SUCCESSOR_SCENARIOS:
            self.append(self.successor_record(repeat, outcome="not_attempted", reason=reason))
        if self.overlap_repeat():
            self.append(self.overlap_record(repeat, outcome="not_attempted", reason=reason))
        if self.instance_repeat():
            for instance in range(2, SUBJECT_INSTANCES + 1):
                self.append(self.instance_record(repeat, instance, outcome="not_attempted", reason=reason))
        self.p.run_mode("verify", repeat, skip_reason=reason)

    def readiness_record(self, repeat, **fields):
        record = {"job": self.job(READINESS_MODE, repeat), "repeat": repeat, "mode": READINESS_MODE,
                  "polls": None, "elapsed_seconds": None, "last_condition": None, "outcome": "not_attempted"}
        record.update(fields)
        return record

    def repeat(self, repeat):
        members = {}
        applied_at = {}
        roster = self.repeat_members()
        evidence = self.dns_start_read() if self.scenario() in DNS_SCENARIOS else None
        for role, mode in roster:
            members[role] = self.start_member(role, mode, repeat, applied_at)
            if members[role]["record"]["outcome"] in ("render_failed", "apply_failed"):
                break
        if len(members) < len(roster) or any(member["record"]["outcome"] in ("render_failed", "apply_failed")
                                             for member in members.values()):
            self.not_started(repeat, members, "consumer_apply_failed")
            return
        readiness = self.readiness(repeat, applied_at[roster[-1][0]])  # the anchor is the last member's apply (plan c14-run 3C.2 Z2)
        if readiness != "ready":
            self.skip_modes(repeat, "consumer_assignment_not_observed")
            self.stop_members(members, "consumer_assignment_not_observed")
            return
        if evidence is not None:
            self.dns_member_addresses(evidence, members)
        stop = None
        chain = None
        pause = self.pause_prepare(members["subject"]["record"]["job"]) if self.pause_repeat() else None
        instances = self.instance_repeat()
        successor = self.scenario() in SUCCESSOR_SCENARIOS
        if self.scenario() in STOP_SCENARIOS:
            stop = self.stop_prepare(members["subject"]["record"]["job"])
            if successor:  # set before the pod-unavailable path below: it writes pod-stop.json, whose dialect is C06's
                stop["c06"] = {"repeat": repeat, "applied_at": applied_at["subject"], "deadline": members["subject"]["record"]["deadline"], "wait": None, "collect": None, "delete": None,
                               "confirm": None, "delete_confirmed": None, "outcome": None, "skipped": None, "safety_unreadable": False,
                               "successor": None}
            if stop["pod"] is None:
                self.stop_write(stop)
                self.skip_modes(repeat, STOP_POD_UNAVAILABLE)
                self.stop_members(members, STOP_POD_UNAVAILABLE)
                return
        overlap = None
        if self.overlap_repeat():
            first = stop
            if first is None:  # C14: no stop state; the first instance's running pod is read for the overlap's own record (plan c14-run 3C.2 V1)
                found = self.running_pod(members["subject"]["record"]["job"], "first")
                first = {"job": members["subject"]["record"]["job"], "pod": found[0] if found else None, "pod_uid": found[1] if found else None}
            overlap = self.overlap_prepare(repeat, first)
            if overlap is None:  # O1: no overlap Job could be rendered; nothing has started that the stop below does not undo
                if stop is not None:
                    self.stop_observe(stop)
                    self.stop_write(stop)
                self.skip_modes(repeat, OVERLAP_RENDER_FAILED)
                self.stop_members(members, OVERLAP_RENDER_FAILED)
                return
        try:
            start = self.p.run_mode("start-line", repeat)
            if stop is not None:
                self.stop_schedule(stop, start["outcome"] == "complete")
            if overlap is not None:
                self.overlap_schedule(overlap, stop, start["outcome"] == "complete")
            if pause is not None:
                self.pause_schedule(pause, start["outcome"] == "complete")
            if instances:
                chain = self.instance_start(repeat, members, applied_at)
            self.p.run_mode("loadgen", repeat)
            if stop is not None and stop["thread"] is not None:
                stop["thread"].join()
            if overlap is not None and overlap["thread"] is not None:
                overlap["thread"].join()
            if pause is not None and pause["thread"] is not None:
                pause["thread"].join()
            if chain is not None:
                exhausted, reason = self.finish_instance_repeat(repeat, members, applied_at, chain)
            elif successor:
                exhausted, reason = self.finish_successor_repeat(repeat, members, applied_at, stop)
            else:
                exhausted, reason = False, None
                for role, _ in roster:
                    after_wait = (lambda: self.stop_s6_ended(stop)) if stop is not None and role == "subject" else None
                    exhausted |= self.finish_member(members[role], applied_at[role], after_wait)
                    member_record = members[role]["record"]
                    # C14 phase C0 (R3-1): a member that was waited for and whose end is known is deleted and confirmed gone after its collection. An
                    # unknown end was deleted by finish_member, and a member skipped by a safety stop (no wait) is left alone, as in every other scenario.
                    if len(roster) > len(MEMBERS) and member_record["wait"] is not None and member_record["outcome"] != "unknown":
                        self.delete_confirm(members[role])
                    if overlap is not None and role == "subject":  # S6o, between S6 and S7
                        exhausted |= self.finish_overlap(repeat, overlap)
                if self.scenario() in EVICTION_SCENARIOS and self.evicted(members):
                    reason = POD_EVICTED
        finally:
            if overlap is not None:
                self.overlap_end(overlap)
            if chain is not None:
                chain["thread"].join()  # an error before the join above must not leave the thread running
            if pause is not None:
                self.pause_end(pause)
            if stop is not None:
                self.stop_end(stop)
        if not successor and stop is not None and not stop["confirmed"]:
            reason = STOP_UNCONFIRMED
        if pause is not None and pause["outcome"] == "pause_failed":
            reason = PAUSE_FAILED
        reason = WAIT_EXHAUSTED if exhausted else reason
        if evidence is not None and self.dns_finish(repeat, evidence) != "counted" and reason is None:
            reason = DNS_NOT_COUNTED
        if chain is not None and reason is not None:
            # A delete that was not confirmed has set the safety stop, and run_mode would then record "safety_stop" in place of this reason.
            record = self.blank("verify", repeat, self.job("verify", repeat))
            record["reason"] = reason
            self.append(record)
        else:
            self.p.run_mode("verify", repeat, skip_reason=reason)

    def not_started(self, repeat, members, reason):
        """Rule 2: a member did not start. Missing member records, the later records (four, five for C06 and C07, six for C04 in phase C0), then stop the members."""
        for role, mode in self.repeat_members():
            if role not in members:
                record = self.blank(mode, repeat, self.job(mode, repeat))
                record["reason"] = reason
                members[role] = {"index": self.append(record), "record": record, "role": role, "mode": mode}
        self.append(self.readiness_record(repeat, outcome="not_attempted", reason=reason))
        self.skip_modes(repeat, reason)
        self.stop_members(members, reason)

    # -- the C18 stop (docs/operations/consumer-workflow.md "Order of one repeat", S3a, S4a and S6) ------------------------------------

    def start_watch(self, args):
        return Watch(args, self.p.repo)

    def start_log(self, args, path):
        return LogStream(args, path, self.p.repo)

    def wait_until(self, target):
        """Sleep until the runner clock reaches target, a UTC datetime."""
        while True:
            remaining = (target - utc()).total_seconds()
            if remaining <= 0:
                return
            time.sleep(min(remaining, 1.0))

    def running_pod(self, job, purpose):
        """The subject's one Running pod as (name, uid, node or None), or None when the Job has not exactly one Running pod or the read failed."""
        listing = self.p.private / f"{job}-{purpose}-pods.json"
        if self.p.run(["kubectl", "get", "pods", "-n", "parchwell", "-l", f"job-name={job}", "-o", "json", "--request-timeout=30s"],
                      30, output=listing, maximum=4 * 1024 * 1024):
            return None
        try:
            items = self.strict_json(listing.read_bytes())["items"]
            if len(items) != 1 or (items[0].get("status") or {}).get("phase") != "Running":
                return None
            name, uid = items[0]["metadata"]["name"], items[0]["metadata"]["uid"]
            node = (items[0].get("spec") or {}).get("nodeName")
        except Exception:  # phase.strict_json raises phase.Failure, which this module cannot import
            return None
        if not isinstance(name, str) or not name or not isinstance(uid, str) or not uid:
            return None
        return name, uid, node if isinstance(node, str) else None

    def stop_prepare(self, job):
        """Read the subject's pod and start the watch and the log stream before the start line (steps 1 and 2).

        Returns the stop state. Its pod is None when the Job has not exactly one Running pod, or the pod read failed.
        """
        stop = {"job": job, "pod": None, "pod_uid": None, "node": None, "watch": None, "log": None, "log_path": None,
                "thread": None, "start_line_returned_at": None, "scheduled_at": None, "issued_at": None, "delete_exit_code": None,
                "confirmed": False, "end_confirmed_at": None, "written": False}
        found = self.running_pod(job, "stop")
        if found is None:
            return stop
        name, uid, node = found
        stop.update(pod=name, pod_uid=uid, node=node)
        directory = self.p.artifacts / job
        directory.mkdir(parents=True, exist_ok=True)
        stop["log_path"] = directory / f"{name}.containers.{SUBJECT_CONTAINER}.log"
        # collect-job reads this marker and leaves the streamed leaf alone while it holds bytes (infra/scripts/lifecycle/lifecycle.sh collect_job).
        self.write_text(self.p.private / f"{job}.streamed-log", stop["log_path"].name + "\n")
        stop["log"] = self.start_log(["kubectl", "logs", "-f", "-n", "parchwell", name, "-c", SUBJECT_CONTAINER,
                                      f"--limit-bytes={STOP_LOG_BYTE_LIMIT}", "--request-timeout=0"], stop["log_path"])
        stop["watch"] = self.start_watch(["kubectl", "get", "pod", name, "-n", "parchwell", "--watch", "--output-watch-events",
                                          "-o", "json", "--request-timeout=0"])
        return stop

    def stop_schedule(self, stop, start_line_complete):
        """Step 3: when the start line step has returned, delete the pod 60 s later (180 s for C07) on its own thread, while S5 runs."""
        stop["start_line_returned_at"] = utc()
        stop["scheduled_at"] = stop["start_line_returned_at"] + timedelta(seconds=STOP_AFTER_START_LINE_SECONDS[self.scenario()])
        if not start_line_complete:
            return  # a start line that did not complete leaves the subject to end by itself; the end is then never confirmed
        stop["thread"] = threading.Thread(target=self.c06_stop if stop.get("c06") is not None else self.stop_delete, args=(stop,))
        stop["thread"].start()

    def stop_delete(self, stop):
        """Wait for the scheduled time, then delete the pod with its own grace. A safety stop does not prevent it: deleting only stops the subject."""
        try:
            self.wait_until(stop["scheduled_at"])
            stop["issued_at"] = utc()
            stop["delete_exit_code"] = self.p.run(["kubectl", "delete", "pod", stop["pod"], "-n", "parchwell", "--wait=false",
                                                   "--request-timeout=30s"], 60)
        except Exception as error:  # the end stays unconfirmed; the Job path below still deletes and confirms both members
            print("stop thread failed: " + type(error).__name__, flush=True)

    def stop_s6_ended(self, stop):
        """The runner time at which the subject's wait (S6) returned: a `terminated` state after it does not confirm the end."""
        stop["s6_ended_at"] = utc()

    def stop_end(self, stop):
        """Steps 4 to 6: stop the streams, decide whether the process end is confirmed, and write the stop evidence."""
        if stop["thread"] is not None:
            stop["thread"].join()  # an error before S6 must not leave the delete unrecorded
        if stop.get("c06") is not None:
            if not stop["written"]:  # the stop thread did not get as far as writing the evidence: the end is then not confirmed
                self.stop_observe(stop)
                self.stop_write(stop)
            return
        if stop.get("s6_ended_at") is None:
            stop["s6_ended_at"] = utc()
        terminated = self.stop_observe(stop)
        issued = stop["issued_at"]
        stop["confirmed"] = (issued is not None and stop["delete_exit_code"] == 0 and terminated is not None
                             and issued < terminated[0]["received_at"] <= stop["s6_ended_at"])
        self.stop_write(stop)

    def stop_observe(self, stop):
        """Stop the watch and the log stream and read the watch's events into the stop state. Returns the first terminated event, or None."""
        for stream in (stop["watch"], stop["log"]):
            if stream is not None:
                stream.stop()
        events = stop["watch"].events if stop["watch"] is not None else []
        issued = stop["issued_at"]
        terminated = next(((event, terminated_state(event["object"])) for event in events
                           if (event["object"].get("metadata") or {}).get("uid") == stop["pod_uid"]
                           and terminated_state(event["object"]) is not None), None)
        stop["terminated"] = None if terminated is None else terminated[1]
        stop["terminated_received_at"] = None if terminated is None else terminated[0]["received_at"]
        deleted = next((event for event in events if event["type"] == "DELETED"), None)
        stop["deleted_received_at"] = None if deleted is None else deleted["received_at"]
        stop["deletion_timestamp"] = stop["deletion_grace_period_seconds"] = None
        for event in events:
            metadata = event["object"].get("metadata") or {}
            if issued is not None and event["received_at"] >= issued and metadata.get("deletionTimestamp"):
                stop["deletion_timestamp"] = metadata["deletionTimestamp"]
                stop["deletion_grace_period_seconds"] = metadata.get("deletionGracePeriodSeconds")
                break
        return terminated

    @staticmethod
    def stamp(moment):
        """A runner time as RFC 3339 UTC with milliseconds."""
        if moment is None:
            return None
        moment = moment.astimezone(timezone.utc)
        return moment.strftime("%Y-%m-%dT%H:%M:%S") + f".{moment.microsecond // 1000:03d}Z"

    @staticmethod
    def failure_reason(path):
        """The captured group of the first worker failure line in the log, or None. No other log text is kept."""
        try:
            for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
                found = FAILURE_LINE.match(line)
                if found:
                    return found.group(1)
        except OSError:
            return None
        return None

    def stop_write(self, stop):
        """Write pod-stop.json, and pods.stop.json when the watch delivered a pod object, beside the subject's other files."""
        directory = self.p.artifacts / stop["job"]
        directory.mkdir(parents=True, exist_ok=True)
        watch, log = stop["watch"], stop["log"]
        events = watch.events if watch is not None else []
        terminated = stop.get("terminated")
        document = {
            "schema_version": 1, "dialect": "c06_pod_stop" if stop.get("c06") is not None else "c18_pod_stop", "pod": stop["pod"], "pod_uid": stop["pod_uid"], "node": stop["node"],
            "start_line_returned_at": self.stamp(stop["start_line_returned_at"]), "scheduled_at": self.stamp(stop["scheduled_at"]),
            "issued_at": self.stamp(stop["issued_at"]), "delete_exit_code": stop["delete_exit_code"],
            "deletion_timestamp": stop.get("deletion_timestamp"),
            "deletion_grace_period_seconds": stop.get("deletion_grace_period_seconds"),
            "watch_started": bool(watch is not None and watch.started), "watch_events": len(events),
            "watch_malformed": bool(watch is not None and watch.malformed),
            "terminated": None if terminated is None else {key: terminated.get(key) for key in
                                                         ("exit_code", "signal", "reason", "started_at", "finished_at")},
            "terminated_received_at": self.stamp(stop.get("terminated_received_at")),
            "deleted_received_at": self.stamp(stop.get("deleted_received_at")),
            "log_stream_started": bool(log is not None and log.started),
            "failure_line_reason": self.failure_reason(stop["log_path"]) if log is not None and log.started else None}
        if stop.get("c06") is not None:
            document["end_confirmed_at"] = self.stamp(stop["end_confirmed_at"])
        self.write_text(directory / "pod-stop.json", json.dumps(document, sort_keys=True, indent=2, allow_nan=False) + "\n")
        stop["written"] = True
        last = [event for event in events if event["type"] != "DELETED"]
        if last:
            stopped = pod_snapshot.redact({"items": [last[-1]["object"]]})  # the directory is uploaded as a public artifact
            self.write_text(directory / "pods.stop.json", json.dumps(stopped, sort_keys=True, indent=2,
                                                                      allow_nan=False) + "\n")

    @staticmethod
    def write_text(path, text):
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(text)

    # -- the C07 overlap (docs/operations/consumer-workflow.md "Order of one repeat", S3a, S4f and S6o) -----------------------------------------------

    @staticmethod
    def first_instance_running(items, pod_uid):
        """True only when the list holds exactly one pod, the first instance's (by uid), Running, not being deleted, with the subject container
        running and not terminated (plan c07-run 3C.2 O3)."""
        if len(items) != 1:
            return False
        pod = items[0]
        metadata, status = pod.get("metadata") or {}, pod.get("status") or {}
        if metadata.get("uid") != pod_uid or status.get("phase") != "Running" or metadata.get("deletionTimestamp"):
            return False
        for container in status.get("containerStatuses") or []:
            if container.get("name") == SUBJECT_CONTAINER:
                state = container.get("state") or {}
                return "running" in state and "terminated" not in state
        return False

    def overlap_prepare(self, repeat, stop):
        """O1: render the overlap Job in S3a, before the start line, so that no render runs on the overlap thread while S5 renders the load
        generator (they share Phase.render_code). Returns the overlap state, or None when the render failed."""
        job = self.job(OVERLAP_MODE, repeat)
        deadline = self.p.render(OVERLAP_MODE, repeat)
        render = self.p.render_code
        if deadline is None:
            return None
        return {"job": job, "repeat": repeat, "subject_job": stop["job"], "first_pod": stop["pod"], "first_pod_uid": stop["pod_uid"],
                "render": render, "deadline": deadline, "thread": None, "written": False, "applied_at": None,
                "start_line_returned_at": None, "scheduled_at": None, "read_started_at": None, "read_exit_code": None,
                "first_running": False, "apply_started_at": None, "apply_exit_code": None,
                "safety_stopped": False, "safety_unreadable": False}

    def overlap_schedule(self, overlap, stop, start_line_complete):
        """O2: one anchor. The overlap thread schedules from the value stop_schedule set, so the stop and the overlap share one start line time."""
        if stop is None:  # C14: no stop state; the anchor is the time the start line step returned, as pause_schedule sets its own
            overlap["start_line_returned_at"] = utc()
        else:
            overlap["start_line_returned_at"] = stop["start_line_returned_at"]
        overlap["scheduled_at"] = overlap["start_line_returned_at"] + timedelta(seconds=OVERLAP_AFTER_START_LINE_SECONDS)
        if not start_line_complete:
            return  # nothing is applied; the evidence below records confirmed false
        overlap["thread"] = threading.Thread(target=self.overlap_run, args=(overlap,))
        overlap["thread"].start()

    def overlap_run(self, overlap):
        """O3 and O4, on the overlap thread: at the scheduled time read the first instance's pod and, only when it is running, apply the overlap Job.

        The thread writes nothing to phase-status.json: the main thread reads what it recorded after the join (finish_overlap).
        """
        try:
            self.wait_until(overlap["scheduled_at"])
            overlap["read_started_at"] = utc()
            listing = self.p.private / f"{overlap['job']}-overlap-pods.json"
            overlap["read_exit_code"] = self.p.run(["kubectl", "get", "pods", "-n", "parchwell", "-l", f"job-name={overlap['subject_job']}", "-o", "json",
                                                    "--request-timeout=30s"], POD_READ_SECONDS, output=listing, maximum=4 * 1024 * 1024)
            if overlap["read_exit_code"] == 0:
                try:
                    overlap["first_running"] = self.first_instance_running(self.strict_json(listing.read_bytes())["items"], overlap["first_pod_uid"])
                except Exception:  # phase.strict_json raises phase.Failure, which this module cannot import
                    overlap["first_running"] = False
            if overlap["first_running"]:
                stopped, unreadable = self.safety_stop_from_thread()
                overlap["safety_stopped"], overlap["safety_unreadable"] = stopped, unreadable
                if not stopped:  # a safety stop refuses every new Job; the evidence then records that nothing was applied
                    overlap["apply_started_at"] = utc()
                    overlap["apply_exit_code"] = self.p.run(["kubectl", "apply", "-f", str(self.p.private / f"rendered-{overlap['job']}.yaml"),
                                                             "--request-timeout=30s"], APPLY_SECONDS)
                    overlap["applied_at"] = time.monotonic()
        except Exception as error:  # the repeat goes on without an overlap; overlap_end writes what the thread recorded
            print("overlap thread failed: " + type(error).__name__, flush=True)
        finally:
            self.overlap_write(overlap)

    @staticmethod
    def overlap_stamp(moment):
        """A runner time as UTC with seven fractional digits and Z (plan c07-run 3C.2 O4)."""
        if moment is None:
            return None
        moment = moment.astimezone(timezone.utc)
        return moment.strftime("%Y-%m-%dT%H:%M:%S") + f".{moment.microsecond:06d}0Z"

    def overlap_write(self, overlap):
        """Write overlap-start.json beside the first instance's pod-stop.json, once. Never raises: an unwritten file fails the verify render."""
        if overlap["written"]:
            return
        applied = overlap["apply_started_at"] is not None
        document = {"schema_version": 1, "dialect": OVERLAP_DIALECTS[self.scenario()], "first_pod": overlap["first_pod"], "first_pod_uid": overlap["first_pod_uid"],
                    "overlap_job": overlap["job"], "start_line_returned_at": self.overlap_stamp(overlap["start_line_returned_at"]),
                    "scheduled_at": self.overlap_stamp(overlap["scheduled_at"]), "read_started_at": self.overlap_stamp(overlap["read_started_at"]),
                    "read_exit_code": overlap["read_exit_code"], "first_running": overlap["first_running"],
                    "apply_started_at": self.overlap_stamp(overlap["apply_started_at"]),
                    "apply_exit_code": overlap["apply_exit_code"] if applied else None,
                    "confirmed": bool(overlap["first_running"] and applied and overlap["apply_exit_code"] == 0)}
        try:
            directory = self.p.artifacts / overlap["subject_job"]
            directory.mkdir(parents=True, exist_ok=True)
            self.write_text(directory / "overlap-start.json", json.dumps(document, sort_keys=True, indent=2, allow_nan=False) + "\n")
            overlap["written"] = True
        except Exception as error:
            print("overlap evidence not written: " + type(error).__name__, flush=True)

    def overlap_end(self, overlap):
        """Join the overlap thread (an error before the join in repeat() must not leave it running) and write the evidence when it did not."""
        if overlap["thread"] is not None:
            overlap["thread"].join()
        self.overlap_write(overlap)

    def finish_overlap(self, repeat, overlap):
        """S6o: after the first instance's wait. Appends the `consumer-overlap` record, then waits for the overlap Job when it was applied,
        anchored to its own apply, collects it under its own Job name, and deletes it and confirms it gone. Returns True when its end is not known."""
        applied = overlap["apply_started_at"] is not None
        record = self.overlap_record(repeat, render=overlap["render"], deadline=overlap["deadline"], apply=overlap["apply_exit_code"] if applied else None)
        if not applied:
            record["reason"] = "safety_stop" if overlap["safety_stopped"] else OVERLAP_NOT_APPLIED
            index = self.append(record)
            if overlap["safety_unreadable"]:  # the thread could not read the flag and treated it as set: the state agrees, as for the C06 successor
                self.save(index, record, safety_stop=True)
                print("safety_stop: the safety stop could not be read during the C07 overlap", flush=True)
            return False
        # An apply that exited non-zero, or whose command raised, may have left a Job: it is deleted and confirmed below.
        record["outcome"] = "apply_failed" if overlap["apply_exit_code"] != 0 else "not_attempted"
        member = {"record": record, "index": self.append(record), "role": "overlap", "mode": OVERLAP_MODE}
        exhausted = False
        if overlap["apply_exit_code"] == 0:
            exhausted = self.finish_member(member, overlap["applied_at"])
        else:
            record["reason"] = OVERLAP_APPLY_FAILED
            self.save(member["index"], record)
        if not exhausted:  # an unknown end was deleted and confirmed by finish_member already
            confirmed = self.delete_confirm(member, persist=False)
            if confirmed:
                self.save(member["index"], record)
            else:
                self.save(member["index"], record, safety_stop=True)
                print(f"safety_stop: pods of {record['job']} may still run", flush=True)
        return exhausted

    # -- the C04 phase C1 pauses (docs/operations/consumer-workflow.md "Order of one repeat", the C04 phase C1 bullet) ---------------------------------------------

    def pause_repeat(self):
        """True for a repeat whose subject is paused twice: C04 in phase C1."""
        phase = self.p.read("phase.json")
        return phase["scenario"] in PAUSE_SCENARIOS and phase["phase"] == PAUSE_PHASE

    def pause_prepare(self, job):
        """P0: read the subject's pod before the start line. Its pod is None when the Job has not exactly one Running pod, or the read failed.

        Such a repeat still runs its start line, load generator and members; no exec is sent, and its verifier is not attempted (P6).
        """
        pause = {"job": job, "pod": None, "pod_uid": None, "start_line_returned_at": None, "thread": None, "written": False,
                 "pauses": [{"index": index, "scheduled_at": None, "stop_sent_at": None, "stop_exit_code": None, "pid": None,
                             "stop_pod_time": None, "stop_length_seconds": None, "cont_attempts": []}
                            for index in range(1, len(PAUSE_AFTER_START_LINE_SECONDS) + 1)],
                 "outcome": "pause_failed"}
        found = self.running_pod(job, "pause")
        if found is not None:
            pause.update(pod=found[0], pod_uid=found[1])
        return pause

    def pause_schedule(self, pause, start_line_complete):
        """P1: when the start line step has returned complete, run the pauses on their own thread, while S5 runs."""
        if pause["pod"] is None:
            return  # P0 found no single Running pod: the outcome stays pause_failed
        if not start_line_complete:
            pause["outcome"] = "not_run"  # the repeat follows today's path; nothing is sent
            return
        pause["start_line_returned_at"] = utc()
        pause["thread"] = threading.Thread(target=self.pause_run, args=(pause,))
        pause["thread"].start()

    def pause_run(self, pause):
        """The pause thread: each pause at its time after the start line returned; a failed pause ends the thread, and the later pause does not run."""
        try:
            for entry, delay in zip(pause["pauses"], PAUSE_AFTER_START_LINE_SECONDS):
                scheduled = pause["start_line_returned_at"] + timedelta(seconds=delay)
                entry["scheduled_at"] = scheduled
                self.wait_until(scheduled)
                if not self.pause_once(pause, entry):
                    return  # the outcome stays pause_failed; the later pause keeps its null times
            pause["outcome"] = "complete"
        except Exception as error:  # the outcome stays pause_failed
            print("pause thread failed: " + type(error).__name__, flush=True)

    def pause_exec(self, pause, script, name, *arguments):
        """One exec into the subject's container. Returns (send time, exit code, the exec's output as text)."""
        output = self.p.private / f"{pause['job']}-pause-{name}.txt"
        output.unlink(missing_ok=True)
        sent = utc()
        code = self.p.run(["kubectl", "exec", "-n", "parchwell", pause["pod"], "-c", SUBJECT_CONTAINER, "--request-timeout=30s", "--",
                           "bash", "-c", script, *(["_", *arguments] if arguments else [])], PAUSE_EXEC_SECONDS, output=output, maximum=4096)
        try:
            text = output.read_text(encoding="ascii", errors="replace")
        except OSError:
            text = ""
        return sent, code, text

    @staticmethod
    def pod_time(line):
        """The pod's clock as seconds since the epoch from one printed line, or None."""
        found = re.fullmatch(r"([0-9]{1,12})\.([0-9]{1,9})", line.strip())
        return None if found is None else float(found.group(1) + "." + found.group(2))

    def pause_once(self, pause, entry):
        """P2 and P3 for one pause. Returns True when the pause counts (P6): STOP exit 0, a CONT within three attempts, and the stop length in range."""
        sent, code, text = self.pause_exec(pause, STOP_SCRIPT, f"{entry['index']}-stop")
        lines = text.split()
        entry["stop_sent_at"], entry["stop_exit_code"] = sent, code
        if code == 0 and len(lines) == 2 and re.fullmatch(r"[0-9]{1,10}", lines[0]):
            entry["pid"] = int(lines[0])
            entry["stop_pod_time"] = self.pod_time(lines[1])
        self.wait_until(sent + timedelta(seconds=PAUSE_SECONDS))  # whatever the STOP's exit code: a stop may have taken effect
        resumed = None
        for attempt in range(PAUSE_CONT_RETRIES + 1):
            if attempt:
                self.p.sleep(PAUSE_CONT_RETRY_SECONDS)
            script, arguments = (CONT_SCRIPT, (str(entry["pid"]),)) if entry["pid"] is not None else (CONT_ANY_SCRIPT, ())
            cont_sent, cont_code, cont_text = self.pause_exec(pause, script, f"{entry['index']}-cont-{attempt + 1}", *arguments)
            cont_lines = cont_text.split()
            cont_time = self.pod_time(cont_lines[-1]) if cont_code == 0 and cont_lines else None
            entry["cont_attempts"].append({"sent_at": cont_sent, "exit_code": cont_code, "pod_time": cont_time})
            if cont_code == 0:
                resumed = cont_time
                break
        if entry["stop_exit_code"] != 0 or not entry["cont_attempts"] or entry["cont_attempts"][-1]["exit_code"] != 0:
            return False
        if entry["stop_pod_time"] is None or resumed is None:
            return False
        entry["stop_length_seconds"] = round(resumed - entry["stop_pod_time"], 3)
        return PAUSE_STOP_LENGTH_MINIMUM <= entry["stop_length_seconds"] <= PAUSE_STOP_LENGTH_MAXIMUM

    def pause_end(self, pause):
        """Join the thread and write pause.json (P5), once."""
        if pause["thread"] is not None:
            pause["thread"].join()
        if pause["written"]:
            return
        directory = self.p.artifacts / pause["job"]
        directory.mkdir(parents=True, exist_ok=True)
        document = {"dialect": PAUSE_DIALECT, "pod": pause["pod"], "pod_uid": pause["pod_uid"],
                    "start_line_returned_at": self.stamp(pause["start_line_returned_at"]),
                    "pauses": [{"index": entry["index"], "scheduled_at": self.stamp(entry["scheduled_at"]), "stop_sent_at": self.stamp(entry["stop_sent_at"]),
                                "stop_exit_code": entry["stop_exit_code"], "pid": entry["pid"], "stop_pod_time": entry["stop_pod_time"],
                                "stop_length_seconds": entry["stop_length_seconds"],
                                "cont_attempts": [{"sent_at": self.stamp(attempt["sent_at"]), "exit_code": attempt["exit_code"], "pod_time": attempt["pod_time"]}
                                                  for attempt in entry["cont_attempts"]]}
                               for entry in pause["pauses"]],
                    "outcome": pause["outcome"]}
        self.write_text(directory / "pause.json", json.dumps(document, sort_keys=True, indent=2, allow_nan=False) + "\n")
        pause["written"] = True

    # -- the C06 replacement of the first subject instance (docs/operations/consumer-workflow.md S4b to S4d) -----------------------

    def c06_stop(self, stop):
        """S4a to S4d on one thread: delete the pod, confirm its end, close the streams, then replace the first Job by a successor.

        The thread writes nothing to phase-status.json: the main thread merges its results after S5 and the join (finish_successor_repeat).
        """
        try:
            self.stop_delete(stop)
            self.c06_confirm_end(stop)
            self.stop_observe(stop)  # the streams stop after S4b, not at the end of the repeat
            self.stop_write(stop)
            if stop["confirmed"]:
                self.c06_replace(stop)
        except Exception as error:  # the repeat goes on without a successor; the main thread reads what the thread recorded
            print("c06 stop thread failed: " + type(error).__name__, flush=True)

    def c06_confirm_end(self, stop):
        """S4b: poll the watch every END_POLL_SECONDS for a terminated state of the recorded pod uid, received after the delete was issued
        and at most END_CONFIRM_SECONDS after it. The end is confirmed only when the delete's exit code was 0."""
        issued = stop["issued_at"]
        if issued is None or stop["delete_exit_code"] != 0:
            return
        limit = issued + timedelta(seconds=END_CONFIRM_SECONDS)
        while True:
            events = stop["watch"].events if stop["watch"] is not None else []
            if any((event["object"].get("metadata") or {}).get("uid") == stop["pod_uid"] and terminated_state(event["object"]) is not None
                   and issued < event["received_at"] <= limit for event in events):
                stop["confirmed"] = True
                stop["end_confirmed_at"] = utc()
                return
            if utc() >= limit:
                return
            self.p.sleep(END_POLL_SECONDS)

    def c06_replace(self, stop):
        """S4c and S4d: wait for the first Job, collect it, delete it and confirm it gone; then render and apply the successor."""
        state = stop["c06"]
        job = stop["job"]
        remaining = max(1, math.ceil(state["applied_at"] + state["deadline"] - time.monotonic()))
        state["wait"] = self.p.run(["bash", "infra/scripts/lifecycle/lifecycle.sh", "wait-job", job, str(remaining)], remaining + WAIT_MARGIN_SECONDS)
        state["outcome"] = "complete" if state["wait"] == 0 else "failed" if state["wait"] == 1 else "unknown"
        state["collect"] = self.p.run(["bash", "infra/scripts/lifecycle/lifecycle.sh", "collect-job", job], COLLECT_SECONDS)
        scratch = {"job": job, "delete": None, "confirm": None}
        state["delete_confirmed"] = self.delete_confirm({"record": scratch, "index": None}, persist=False)
        state["delete"], state["confirm"] = scratch["delete"], scratch["confirm"]
        if state["outcome"] == "unknown":
            state["skipped"] = WAIT_EXHAUSTED
        elif not state["delete_confirmed"]:
            state["skipped"] = DELETE_UNCONFIRMED
        else:
            stopped, state["safety_unreadable"] = self.safety_stop_from_thread()
            if stopped:
                state["skipped"] = "safety_stop"
            else:
                self.c06_apply_successor(stop)

    def c06_apply_successor(self, stop):
        """S4d: the successor is the subject Job of the repeat again, so it has the same name.

        The render shares Phase.render_code with the main thread's render of the load generator Job (S5). The two renders are about 60 s apart,
        because this thread starts S4d only after the 60 s delay, S4b and S4c; a change that renders here earlier would need its own copy.
        """
        state = stop["c06"]
        job = stop["job"]
        successor = state["successor"] = {"render": None, "deadline": None, "apply": None, "applied_at": None, "delete": None,
                                          "confirm": None, "delete_confirmed": None}
        successor["deadline"] = self.p.render(SUBJECT_MODE, state["repeat"])
        successor["render"] = self.p.render_code
        if successor["deadline"] is None:
            return
        successor["apply"] = self.p.run(["kubectl", "apply", "-f", str(self.p.private / f"rendered-{job}.yaml"), "--request-timeout=30s"], 60)
        successor["applied_at"] = time.monotonic()
        if successor["apply"]:
            scratch = {"job": job, "delete": None, "confirm": None}
            successor["delete_confirmed"] = self.delete_confirm({"record": scratch, "index": None}, persist=False)
            successor["delete"], successor["confirm"] = scratch["delete"], scratch["confirm"]

    def finish_successor_repeat(self, repeat, members, applied_at, stop):
        """S6 and S7 of a C06 repeat, after S5 and the join. Returns (a wait was exhausted, the reason verify and the successor are skipped)."""
        state = stop["c06"]
        subject, record = members["subject"], members["subject"]["record"]
        job = record["job"]
        if state["wait"] is not None:  # the stop thread ran S4c: merge its results into the first instance's record
            record.update(wait=state["wait"], collect=state["collect"], delete=state["delete"], confirm=state["confirm"], outcome=state["outcome"])
            if state["collect"] == 1:
                record["collect_gap"] = True
            elif state["collect"] and record["outcome"] != "unknown":
                record["outcome"] = "collect_error"
            if state["delete_confirmed"]:
                self.save(subject["index"], record)
            else:
                self.save(subject["index"], record, safety_stop=True)
                print(f"safety_stop: pods of {job} may still run", flush=True)
            if state["safety_unreadable"] and state["delete_confirmed"]:  # the thread could not read the flag: treat it as set, as the thread did
                self.save(subject["index"], record, safety_stop=True)
                print("safety_stop: the safety stop could not be read during the C06 stop", flush=True)
            exhausted = record["outcome"] == "unknown"
        else:  # S4b did not confirm the end, or the thread did not run: the first Job is collected, deleted and confirmed as for C18
            exhausted = self.finish_member(subject, applied_at["subject"])
            if not exhausted and not self.safety_stop():
                self.delete_confirm(subject)
        reason = (WAIT_EXHAUSTED if exhausted else STOP_UNCONFIRMED if not stop["confirmed"] else DELETE_UNCONFIRMED if not state["delete_confirmed"]
                  else state["skipped"])
        sent = state["successor"]
        if reason is None and sent is None:  # the thread ended before S4d finished
            sent = {"render": None, "deadline": None, "apply": None, "applied_at": None, "delete": None, "confirm": None, "delete_confirmed": None}
        if reason is not None:
            self.append(self.successor_record(repeat, outcome="not_attempted", reason=reason))
            successor = None
        else:
            fields = {key: sent[key] for key in ("render", "deadline", "apply", "delete", "confirm")}
            # An apply that returned nothing (the command raised) is a failed apply: no Job is known to exist, and none is known to be gone.
            outcome = "render_failed" if sent["deadline"] is None else "apply_failed" if sent["apply"] != 0 else "not_attempted"
            successor = {"record": self.successor_record(repeat, outcome=outcome, **fields), "role": "successor", "mode": SUCCESSOR_MODE}
            successor["index"] = self.append(successor["record"])
            if outcome != "not_attempted":
                reason = SUCCESSOR_APPLY_FAILED
                # A render that failed applied nothing. After any other failure (an apply that exited non-zero or never ran) a Job may exist,
                # so the safety stop is set unless its delete was confirmed; a delete that never ran is not confirmed either.
                if sent["deadline"] is not None and sent["delete_confirmed"] is not True:
                    self.save(successor["index"], successor["record"], safety_stop=True)
                    print(f"safety_stop: pods of {job} may still run", flush=True)
        if successor is not None and reason is None:  # S6: the successor's wait is anchored to its own apply
            exhausted |= self.finish_member(successor, sent["applied_at"], collect_destination=job + ".successor")
        exhausted |= self.finish_member(members["witness"], applied_at["witness"])  # S7
        return exhausted, reason

    # -- the C04 sequence of subject instances (docs/operations/consumer-workflow.md "C04 C0 repeat") -----------------------------------

    @staticmethod
    def instance_destination(job, instance):
        """The artifact directory of subject instance k: the Job name for the first instance, then "<job>.i<k>"."""
        return job if instance == 1 else f"{job}.i{instance}"

    @staticmethod
    def new_instance(**fields):
        return {"render": None, "deadline": None, "apply": None, "applied_at": None, "wait": None, "outcome": None, "collect": None,
                "collect_gap": False, "delete": None, "confirm": None, "delete_confirmed": None, "end_confirmed": None, **fields}

    def instance_start(self, repeat, members, applied_at):
        """Start the thread that runs I1 to I4 for each subject instance beside S5. The thread writes nothing to phase-status.json:
        the main thread merges its results after S5 and the join (finish_instance_repeat), as for C06."""
        record = members["subject"]["record"]
        chain = {"repeat": repeat, "job": record["job"], "reason": None, "exhausted": False, "crashed": False, "safety_unreadable": False,
                 "instances": [self.new_instance(render=record["render"], deadline=record["deadline"], apply=record["apply"],
                                                 applied_at=applied_at["subject"])], "thread": None}
        chain["thread"] = threading.Thread(target=self.instance_chain, args=(chain,))
        chain["thread"].start()
        return chain

    def instance_chain(self, chain):
        try:
            for instance in range(1, SUBJECT_INSTANCES + 1):
                if not self.instance_run(chain, instance):
                    break
        except Exception as error:  # the repeat goes on without the later instances; the main thread reads what the thread recorded
            chain["crashed"] = True
            print("instance thread failed: " + type(error).__name__, flush=True)

    def instance_run(self, chain, instance):
        """I1 to I4 for one instance. Returns True when the next instance was applied."""
        job = chain["job"]
        state = chain["instances"][instance - 1]
        last = instance == SUBJECT_INSTANCES
        remaining = max(1, math.ceil(state["applied_at"] + state["deadline"] - time.monotonic()))  # I1
        state["wait"] = self.p.run(["bash", "infra/scripts/lifecycle/lifecycle.sh", "wait-job", job, str(remaining)], remaining + WAIT_MARGIN_SECONDS)
        state["outcome"] = "complete" if state["wait"] == 0 else "failed" if state["wait"] == 1 else "unknown"
        destination = self.instance_destination(job, instance)
        state["end_confirmed"] = self.instance_confirm_end(job, instance, destination)  # I2
        state["collect"] = self.p.run(["bash", "infra/scripts/lifecycle/lifecycle.sh", "collect-job", job, *([] if instance == 1 else [destination])],
                                      COLLECT_SECONDS)  # I3
        if state["collect"] == 1:
            state["collect_gap"] = True
        elif state["collect"] and state["outcome"] != "unknown":
            state["outcome"] = "collect_error"
        deleted = self.instance_delete(job, state)  # I4's delete, and the end-of-repeat delete of the last instance
        if state["outcome"] == "unknown":
            chain["exhausted"], chain["reason"] = True, WAIT_EXHAUSTED
        elif not state["end_confirmed"]:
            chain["reason"] = INSTANCE_END_UNCONFIRMED
        elif not deleted:
            chain["reason"] = DELETE_UNCONFIRMED
        elif not last:
            stopped, chain["safety_unreadable"] = self.safety_stop_from_thread()
            if stopped:
                chain["reason"] = "safety_stop"
            else:
                return self.instance_apply(chain, instance + 1)
        return False

    def instance_delete(self, job, state):
        """Delete the Job and confirm it gone, in memory only (delete_confirm with persist=False). Returns True when confirmed."""
        scratch = {"job": job, "delete": None, "confirm": None}
        state["delete_confirmed"] = self.delete_confirm({"record": scratch, "index": None}, persist=False)
        state["delete"], state["confirm"] = scratch["delete"], scratch["confirm"]
        return state["delete_confirmed"]

    def instance_apply(self, chain, instance):
        """I4: the next instance is the subject Job of the repeat again, so it has the same name.

        The render shares Phase.render_code with the main thread's render of the load generator Job (S5), and nothing locks it. S5's render is made
        right when S5 starts. This one comes only after the previous instance's wait, end confirmation, collection and delete, which take several
        seconds even for an instance that ends at once, so the two renders do not normally overlap. That is a timing margin, not a guarantee.
        """
        job = chain["job"]
        state = self.new_instance()
        chain["instances"].append(state)
        state["deadline"] = self.p.render(SUBJECT_MODE, chain["repeat"])
        state["render"] = self.p.render_code
        if state["deadline"] is None:
            chain["reason"] = SUCCESSOR_APPLY_FAILED
            return False
        state["apply"] = self.p.run(["kubectl", "apply", "-f", str(self.p.private / f"rendered-{job}.yaml"), "--request-timeout=30s"], 60)
        state["applied_at"] = time.monotonic()
        if state["apply"]:
            self.instance_delete(job, state)  # a Job may exist after a failed apply
            chain["reason"] = SUCCESSOR_APPLY_FAILED
            return False
        return True

    def instance_confirm_end(self, job, instance, destination):
        """I2: poll the Job's pods every END_POLL_SECONDS until the end is confirmed or END_CONFIRM_SECONDS have passed since I1 returned.
        The last read starts at most END_CONFIRM_SECONDS after I1 returned; each read has its own 30 s command bound, so I2 can take up to 30 s
        longer than END_CONFIRM_SECONDS, which worst_case_seconds does not count (the plan fixes that sum).

        The end is confirmed when the list holds exactly one pod, its phase is Failed or Succeeded, and its container enrichment-consumer has a
        terminated state. Kubernetes defines both phases as every container having terminated ("Pod phase" in
        https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/, checked at kubernetes/website commit 38552b318453cbf9e282f36262a6f163bb7a8017).
        The workflow does not require a particular exit code: whether the instance ended at its kill-intent row is the verifier's judgement.
        instance-end.json is written whether or not the end is confirmed. Returns True when it is.
        """
        listing = self.p.private / f"{job}-i{instance}-end-pods.json"
        began = time.monotonic()
        pod = None
        confirmed = False
        confirmed_at = None
        while True:
            polled = self.instance_end_poll(job, listing)
            if polled is not None:
                pod = polled
            confirmed = polled is not None and (polled.get("status") or {}).get("phase") in ("Failed", "Succeeded") and terminated_state(polled) is not None
            if confirmed:
                confirmed_at = utc()
                break
            if time.monotonic() - began + END_POLL_SECONDS > END_CONFIRM_SECONDS:  # the next read would start after the cap
                break
            self.p.sleep(END_POLL_SECONDS)
        metadata = (pod or {}).get("metadata") or {}
        document = {"dialect": INSTANCE_END_DIALECT, "instance": instance, "job": job, "pod": metadata.get("name"), "pod_uid": metadata.get("uid"),
                    "phase": ((pod or {}).get("status") or {}).get("phase"), "terminated": terminated_state(pod) if pod else None,
                    "end_confirmed": confirmed, "end_confirmed_at": self.stamp(confirmed_at)}
        directory = self.p.artifacts / destination
        directory.mkdir(parents=True, exist_ok=True)
        self.write_text(directory / "instance-end.json", json.dumps(document, sort_keys=True, indent=2, allow_nan=False) + "\n")
        return confirmed

    def instance_end_poll(self, job, listing):
        """One read of the Job's pods. Returns the pod object when the list holds exactly one pod, else None (also for a failed read)."""
        if self.p.run(["kubectl", "get", "pods", "-n", "parchwell", "-l", f"job-name={job}", "-o", "json", "--request-timeout=30s"],
                      30, output=listing, maximum=4 * 1024 * 1024):
            return None
        try:
            items = self.strict_json(listing.read_bytes())["items"]
        except Exception:  # phase.strict_json raises phase.Failure, which this module cannot import
            return None
        return items[0] if isinstance(items, list) and len(items) == 1 and isinstance(items[0], dict) else None

    def finish_instance_repeat(self, repeat, members, applied_at, chain):
        """S6 and S7 of a C04 C0 repeat, after S5 and the join. Returns (a wait was exhausted, the reason verify is skipped).

        The first instance's results go to its `consumer-subject` record; each later instance has a `consumer-instance-<k>` record, appended
        in order, with its reason when it was not started. A Job whose delete was not confirmed, or that a thread failure left unconfirmed,
        sets the safety stop here, before the witness, as for C06.
        """
        chain["thread"].join()
        subject, record = members["subject"], members["subject"]["record"]
        job = record["job"]
        instances = chain["instances"]
        reason = chain["reason"]
        if reason is None and chain["crashed"]:
            reason = chain["reason"] = SUCCESSOR_APPLY_FAILED  # the thread ended before it finished: the instances it did not reach are not attempted
        first = instances[0]
        if first["wait"] is not None:
            record.update(wait=first["wait"], collect=first["collect"], delete=first["delete"], confirm=first["confirm"], outcome=first["outcome"])
            if first["collect_gap"]:
                record["collect_gap"] = True
        self.instance_save(subject["index"], record, first, job)
        for instance in range(2, SUBJECT_INSTANCES + 1):
            if instance > len(instances):
                self.append(self.instance_record(repeat, instance, outcome="not_attempted", reason=reason))
                continue
            state = instances[instance - 1]
            outcome = ("render_failed" if state["deadline"] is None else "apply_failed" if state["apply"] != 0
                       else state["outcome"] if state["outcome"] is not None else "not_attempted")
            fields = {key: state[key] for key in ("render", "deadline", "apply", "wait", "collect", "delete", "confirm")}
            if state["collect_gap"]:
                fields["collect_gap"] = True
            later = self.instance_record(repeat, instance, outcome=outcome, **fields)
            index = self.append(later)
            self.instance_save(index, later, state, job)
        exhausted = chain["exhausted"]
        if chain["safety_unreadable"]:  # the thread could not read the flag: it treated it as set, so the state is set to agree
            self.save(subject["index"], record, safety_stop=True)
            print("safety_stop: the safety stop could not be read during the C04 instances", flush=True)
        exhausted |= self.finish_member(members["witness"], applied_at["witness"])  # S7
        return exhausted, reason

    def instance_save(self, index, record, state, job):
        """Save a record, with the safety stop when its Job was rendered and its delete was not confirmed."""
        if state["deadline"] is not None and state["delete_confirmed"] is not True:
            self.save(index, record, safety_stop=True)
            print(f"safety_stop: pods of {job} may still run", flush=True)
        else:
            self.save(index, record)

    # -- members -----------------------------------------------------------------------------------------------

    def start_member(self, role, mode, repeat, applied_at):
        record = self.blank(mode, repeat, self.job(mode, repeat))
        member = {"role": role, "mode": mode, "record": record, "index": self.append(record)}
        key = (self.scenario(), self.p.read("phase.json")["phase"])
        limit = SUBJECT_CPU_LIMITS.get(key) if mode == "consumer-subject" else None
        memory = SUBJECT_MEMORY_LIMITS.get(key) if mode == "consumer-subject" else None
        if limit is not None:
            deadline = self.p.render(mode, repeat, subject_cpu_limit_millicores=limit)
        elif memory is not None:
            deadline = self.p.render(mode, repeat, subject_memory_limit_mib=memory)
        else:
            deadline = self.p.render(mode, repeat)
        record["render"] = self.p.render_code
        record["deadline"] = deadline
        if deadline is None:
            record["outcome"] = "render_failed"
            self.save(member["index"], record)
            return member
        self.save(member["index"], record)
        rendered = self.p.private / f"rendered-{record['job']}.yaml"
        record["apply"] = self.p.run(["kubectl", "apply", "-f", str(rendered), "--request-timeout=30s"], 60)
        applied_at[role] = time.monotonic()
        if record["apply"]:
            record["outcome"] = "apply_failed"
        self.save(member["index"], record)
        return member

    def finish_member(self, member, applied_at, after_wait=None, collect_destination=None):
        """S6 and S7: wait for the member Job, then collect it. Returns True when its end is not known.

        after_wait, when given, is called as soon as the wait has returned, before the collection.
        collect_destination, when given, names the artifact directory the collection writes to (a C06 successor's).
        """
        record = member["record"]
        if self.safety_stop():
            record["reason"] = "safety_stop"
            self.save(member["index"], record)
            return False
        remaining = max(1, math.ceil(applied_at + record["deadline"] - time.monotonic()))
        record["wait"] = self.p.run(["bash", "infra/scripts/lifecycle/lifecycle.sh", "wait-job", record["job"], str(remaining)],
                                    remaining + WAIT_MARGIN_SECONDS)
        record["outcome"] = "complete" if record["wait"] == 0 else "failed" if record["wait"] == 1 else "unknown"
        self.save(member["index"], record)
        if after_wait is not None:
            after_wait()
        destination = [] if collect_destination is None else [collect_destination]
        record["collect"] = self.p.run(["bash", "infra/scripts/lifecycle/lifecycle.sh", "collect-job", record["job"], *destination], COLLECT_SECONDS)
        if record["collect"] == 1:
            record["collect_gap"] = True
        elif record["collect"] and record["outcome"] != "unknown":
            record["outcome"] = "collect_error"
        self.save(member["index"], record)
        if record["outcome"] == "unknown":
            self.delete_confirm(member)
        return record["outcome"] == "unknown"

    def stop_members(self, members, reason):
        """Rules 2a: stop every member without a wait, collecting each applied member before its delete."""
        for role, _ in self.repeat_members():
            member = members[role]
            record = member["record"]
            if record["apply"] == 0:
                record["collect"] = self.p.run(["bash", "infra/scripts/lifecycle/lifecycle.sh", "collect-job", record["job"]], COLLECT_SECONDS)
                record["reason"] = reason
                if record["collect"] == 1:
                    record["collect_gap"] = True
                elif record["collect"]:
                    record["outcome"] = "collect_error"
                self.save(member["index"], record)
            self.delete_confirm(member)

    def delete_confirm(self, member, persist=True):
        """Delete the member Job and confirm no pod remains; any failure sets safety_stop (as run_mode does).

        With persist=False (the C06 stop thread, which must not write phase-status.json) the two commands run with the same bounds and
        the same emptiness check and set record["delete"] and record["confirm"] in memory only; nothing is saved or printed. Returns True
        when the delete was confirmed and False otherwise, and the caller sets safety_stop when it is False.
        """
        record = member["record"]
        job = record["job"]
        record["delete"] = self.p.run(["kubectl", "delete", "job", job, "-n", "parchwell", "--ignore-not-found",
                                       "--cascade=foreground", "--wait=true", "--timeout=90s", "--request-timeout=30s"], 120)
        confirmation = self.p.private / f"confirm-{job}.json"
        record["confirm"] = self.p.run(["kubectl", "get", "pods", "-n", "parchwell", "-l", f"job-name={job}", "-o", "json",
                                        "--request-timeout=30s"], 30, output=confirmation, maximum=4 * 1024 * 1024)
        empty = False
        if not record["confirm"]:
            try:
                data = self.strict_json(confirmation.read_bytes())
                empty = isinstance(data, dict) and data.get("items") == []
            except Exception:  # phase.strict_json raises phase.Failure, which this module cannot import
                empty = False
        confirmed = not (record["delete"] or record["confirm"] or not empty)
        if persist:
            if confirmed:
                self.save(member["index"], record)
            else:
                self.save(member["index"], record, safety_stop=True)
                print(f"safety_stop: pods of {job} may still run", flush=True)
        return confirmed

    # -- readiness (S3) ------------------------------------------------------------------------------------

    def readiness(self, repeat, applied):
        """Poll the member records until every member of the repeat holds disjoint assignments, together covering every partition."""
        job = self.job(READINESS_MODE, repeat)
        record = self.readiness_record(repeat, polls=0)
        index = self.append(record)
        phase = self.p.read("phase.json")
        prefix = f"{phase['run_id']}/{phase['phase'].upper()}/r{repeat}/consumer/"
        previous = self.p.command_deadline
        self.p.command_deadline = applied + READINESS_CAP_SECONDS
        condition = "member_count"
        try:
            while time.monotonic() - applied < READINESS_CAP_SECONDS:
                record["polls"] += 1
                condition = self.poll(prefix, job)
                if condition == "ready":
                    break
                if applied + READINESS_CAP_SECONDS - time.monotonic() <= TERMINATION_RESERVE:
                    break  # Phase.run would refuse every further command, so stop instead of spinning until the cap
                self.p.sleep(READINESS_INTERVAL_SECONDS)
        finally:
            self.p.command_deadline = previous
        record["elapsed_seconds"] = max(0, math.floor(time.monotonic() - applied))
        record["last_condition"] = condition
        record["outcome"] = "ready" if condition == "ready" else "not_observed"
        self.save(index, record)
        return record["outcome"]

    def evicted(self, members):
        """True when a collected pod of a member has `status.reason` `Evicted` (ADR-022 Amendment 3 "Invalid run"). A missing or malformed pods.json is not an eviction."""
        for member in members.values():
            try:
                items = self.strict_json((self.p.artifacts / member["record"]["job"] / "pods.json").read_bytes())["items"]
                if any(isinstance(item, dict) and isinstance(item.get("status"), dict) and item["status"].get("reason") == "Evicted" for item in items):
                    return True
            except Exception:  # collect-job records an unreadable pod list as a gap
                continue
        return False

    def read_range(self, name, target, account):
        """The first L bytes of a record blob, where L is the length `show` reported, or None when the read fails; it never raises.

        A member appends rows while it runs, and every append changes the blob's ETag, so an ETag-checked download fails whenever a row
        arrives between its `show` and its download. An append blob's existing bytes never change, so bytes 0 to L-1 hold the same rows
        however many are appended after the `show`. The commands are those of k02_cpu_smoke.py `Smoke.read_range`.
        """
        properties = target.with_name(target.name + ".properties.json")
        try:
            args = ["az", "storage", "blob", "show", "--account-name", account, "--container-name", CONTAINER, "--name", name,
                    "--auth-mode", "login", "--query", "properties", "--only-show-errors", "-o", "json"]
            if self.p.run(args, 60, output=properties, maximum=1024 * 1024):
                return None
            length = self.strict_json(properties.read_bytes())["contentLength"]
            if type(length) is not int or not 0 <= length <= RECORD_BLOB_MAXIMUM:
                return None
            if length == 0:
                return b""
            args = ["az", "storage", "blob", "download", "--account-name", account, "--container-name", CONTAINER, "--name", name,
                    "--file", str(target), "--auth-mode", "login", "--start-range", "0", "--end-range", str(length - 1),
                    "--overwrite", "false", "--only-show-errors", "-o", "none"]
            if self.p.run(args, 60) or target.stat().st_size != length:
                return None
            return target.read_bytes()
        except Exception:  # a failed read is a failed poll, not a crash
            return None
        finally:
            target.unlink(missing_ok=True)
            properties.unlink(missing_ok=True)

    def poll(self, prefix, job):
        """One poll. Returns "ready" or the first failing condition; it never raises and never keeps blob contents."""
        account = self.p.blob_host().split(".")[0]
        listing = self.p.private / f"{job}-list.json"
        args = ["az", "storage", "blob", "list", "--account-name", account, "--container-name", CONTAINER, "--prefix", prefix,
                "--auth-mode", "login", "--num-results", str(LIST_LIMIT), "--only-show-errors", "-o", "json"]
        if self.p.run(args, 60, output=listing, maximum=4 * 1024 * 1024):
            return "list_failed"
        try:
            names = [entry["name"] for entry in self.strict_json(listing.read_bytes())]
            if not all(isinstance(name, str) and name.startswith(prefix) for name in names):
                return "list_failed"
        except Exception:  # a malformed listing is a failed poll, not a crash
            return "list_failed"
        members = {}
        for name in names:
            members.setdefault(name[len(prefix):].split("/", 1)[0], []).append(name)
        records = {}
        for member, blobs in members.items():
            matched = sorted(name for name in blobs if re.fullmatch(re.escape(prefix) + RECORD_BLOB, name))
            rows = []
            for name in matched:
                target = self.p.private / f"{job}-record.jsonl"
                content = self.read_range(name, target, account)
                if content is None:
                    return "download_failed"
                rows.append(content)
            records[member] = rows
        phase = self.p.read("phase.json")
        # O7: C07 phase C1 only. The members' holdings are incremental there, so a holding is the replay of every partition_event row.
        incremental = phase["scenario"] == "C07" and phase["phase"] == "C1"
        events = {}
        holdings = {}
        for member, contents in records.items():
            last = None
            held = set()
            for content in contents:
                for line in content.split(b"\n"):
                    if not line:
                        continue
                    try:
                        row = self.strict_json(line)
                    except Exception:  # invalid JSON, duplicate keys, bad UTF-8
                        return "row_invalid"
                    if not isinstance(row, dict):
                        return "row_invalid"
                    if row.get("kind") == "partition_event":
                        partitions = row.get("partitions")
                        if (not isinstance(row.get("event"), str) or not isinstance(partitions, list)
                                or not all(type(item) is int for item in partitions)):
                            return "row_invalid"
                        last = row
                        if row["event"] == "assigned":
                            held.update(partitions)
                        elif row["event"] in ("revoked", "lost"):
                            held.difference_update(partitions)
            events[member] = last
            holdings[member] = held
        registered = [member for member, blobs in members.items() if f"{prefix}{member}/registration.json" in blobs]
        expected = len(self.repeat_members())  # N members: 2, and 3 for C14 phase C0 (plan c14-run 3C.2 Z2)
        if len(members) != expected or len(registered) != expected:
            return "member_count"
        if any(row is None or row["event"] != "assigned" for row in events.values()):
            return "not_assigned"
        if incremental:
            held = [holdings[member] for member in events]
        else:
            held = [set(row["partitions"]) for row in events.values()]
        if sum(len(item) for item in held) != len(set().union(*held)):  # pairwise disjoint
            return "overlap"
        if set().union(*held) != set(range(PARTITIONS)):
            return "coverage"
        return "ready"


if __name__ == "__main__":
    for name in ("C01", "C18", "C06", "C04", "C02", "C07", "K02", "K03", "K04", "C09", "H02"):
        print(f"{name} worst_case_seconds={worst_case_seconds(name)}")
    for phase_name in ("C0", "C1"):
        print(f"C14 {phase_name} worst_case_seconds={worst_case_seconds('C14', phase=phase_name)}")
    print(f"C04 C1 worst_case_seconds={worst_case_seconds('C04', phase='C1')}")
