"""The C06 static smoke: stop the group leader three times, start a successor with the same group.instance.id, and record what happens.

Each trial reads both members' group roles from their logs and stops whichever member is the leader, the subject or the witness. It
answers whether Event Hubs honours group.instance.id (the successor gets the stopped member's partitions and the other member sees no
rebalance), whether librdkafka sent the ID at all, and how long the takeover takes. It changes no worker, chart or scenario, judges nothing
and publishes no result. The sequence, the bounds, the evidence file and the labels are set by plan c06-leader-smoke (issue 650), sections
3.1 to 3.4, which changes plan c06-static-smoke, pull request 2, sections 3.3 to 3.6; docs/operations/c06-static-smoke.md describes the
evidence. The workflow alone creates and deletes every Job and pod (ADR-020).
"""
import importlib.util
import json
import math
import os
import re
import sys
import time
import types
from datetime import datetime, timezone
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
CONTAINER, MIB = _pod_watch.CONTAINER, _pod_watch.MIB
Watch, LogStream, terminated_state, utc = _pod_watch.Watch, _pod_watch.LogStream, _pod_watch.terminated_state, _pod_watch.utc

TRIALS = (1, 2, 3)
SUBJECT_MODE = "consumer-subject"
WITNESS_MODE = "consumer-witness"
RECORD_CONTAINER = "consumer-record"
# Policy values set by Hari (decision 7260632673, point 2), not measurements. POLL_INTERVAL_SECONDS and SUBJECT_END_POLL_SECONDS are
# the cadence of polls, not bounds the plan sets a value for beyond "every 5 s" and the C18 watch loop's 1 s.
# REBALANCE_THRESHOLD_WITNESS_STOP_SECONDS is a policy value set by Hari (decision 7271619655, point 2).
READINESS_CAP_SECONDS = 120
POLL_INTERVAL_SECONDS = 5
DELAY_AFTER_READY_SECONDS = 30
SUBJECT_END_CAP_SECONDS = 60
SUBJECT_END_POLL_SECONDS = 1
SUCCESSOR_CAP_SECONDS = 180
QUIET_SECONDS = 60
MINIMUM_AFTER_DELETE_SECONDS = 150
DEADLINE_AFTER_WITNESS_APPLY_SECONDS = 350
REBALANCE_THRESHOLD_SECONDS = 110
REBALANCE_THRESHOLD_WITNESS_STOP_SECONDS = 25
GRACE_SECONDS = 30  # charts/parchwell/values.yaml termination_grace_seconds, which the chart renders as the pod's terminationGracePeriodSeconds
SUBJECT_SESSION_TIMEOUT_MS = 120000
WITNESS_SESSION_TIMEOUT_MS = 30000
TERMINATION_RESERVE = 5  # equals phase.py TERMINATION_RESERVE: Phase.run refuses a command with this many seconds or fewer left
PARTITIONS = 32  # infra/ephemeral/eventhubs.tf, document-events partition_count
RECORD_BLOB_MAXIMUM = 65536 * 40000  # the worker's row cap times rows per blob (ConsumerRecordLimits.cs)
SMALL_BLOB_MAXIMUM = 65536  # registration.json and stop-receipt.json are one JSON object of at most 64 KiB (ConsumerRecordCodec.Json)
LIST_LIMIT = 1000
LOG_BYTE_LIMIT = 1048576
ROW_LIMIT = 64
JOIN_LIMIT = 16
RECORD_BLOB = r"[^/]+/record/[0-9]{6}\.jsonl"
STORAGE_NOT_READY = "consumer_storage_access_not_ready"
KIP345_TEXT = "Broker does not support KIP-345"
JOIN_LINE = re.compile(r"JoinGroup response: GenerationId (-?[0-9]+), Protocol [^,]*, LeaderId [^ ,]*( \(me\))?, my MemberId [^ ,]*, "
                       r"member metadata count (-?[0-9]+): \(no error\)$")
TIME = re.compile(r"([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})(?:\.([0-9]{1,7}))?Z")
SUBJECT_IDENTITY = ("c06-subject", str(SUBJECT_SESSION_TIMEOUT_MS), "cgrp")
WITNESS_IDENTITY = ("c06-witness", str(WITNESS_SESSION_TIMEOUT_MS), "cgrp")
IDENTITIES = {"subject": SUBJECT_IDENTITY, "witness": WITNESS_IDENTITY}
REASONS = ("run_not_started", STORAGE_NOT_READY, "safety_stop", "render_failed", "apply_failed", "readiness_not_observed", "pod_not_running",
           "leader_not_identified", "rebalanced_before_delete", "delete_failed", "stopped_end_unconfirmed", "job_still_present",
           "successor_render_failed", "successor_apply_failed")
END_REASONS = ("quiet", "successor_cap", "deadline")
ROLES = ("leader", "follower", "unknown")
MEMBER_ROLES = ("subject", "witness")
MEMBERSHIPS = ("not_sent", "not_honoured", "honoured", "undetermined")

# Closed shapes of the evidence file (plan section 3.4). None is a leaf; a dict is a closed object; a list holds one shape.
MEMBER_SHAPE = {
    "pod": None, "pod_uid": None, "node": None, "registered_utc": None, "group_instance_id": None, "session_timeout_ms": None, "debug": None,
    "readiness_row": {"row_sequence": None, "partitions": [None]},
    "partition_events": [{"row_sequence": None, "event": None, "partitions": [None], "event_utc": None}],
    "consumer_errors": [{"row_sequence": None, "source": None, "error_code": None, "is_fatal": None, "event_utc": None}],
    "rows_truncated": None, "stop_observed_utc": None,
    "stop_receipt": {"shutdown_mode": None, "shutdown_outcome": None, "stop_observed_utc": None, "shutdown_started_utc": None,
                     "shutdown_ended_utc": None},
    "log_read": None, "log_truncated": None, "kip345_notices": None,
    "joins": [{"generation_id": None, "leader": None, "member_count": None}], "joins_truncated": None}
TERMINATED = {"exit_code": None, "signal": None, "reason": None, "started_at": None, "finished_at": None}
TRIAL_SHAPE = {
    "trial": None, "outcome": None, "reason": None, "subject_job": None, "witness_job": None, "stopped_member": None,
    "roles_before_delete": {"subject": None, "witness": None},
    "readiness": {"outcome": None, "polls": None, "elapsed_seconds": None, "last_condition": None},
    "delete": {"issued_at": None, "exit_code": None, "deletion_timestamp": None, "deletion_grace_period_seconds": None},
    "stopped_end": {"watch_started": None, "terminated": TERMINATED, "terminated_received_at": None, "deleted_received_at": None,
                    "job_confirmed_at": None, "job_absent": None},
    "successor_applied_at": None,
    "observation": {"polls": None, "end_reason": None, "ended_at": None, "successor_registered_seen_at": None,
                    "successor_assigned_seen_at": None, "observer_event_seen_at": None},
    "members": {"subject": MEMBER_SHAPE, "witness": MEMBER_SHAPE, "successor": MEMBER_SHAPE},
    "member_count": None, "new_pod": None, "fidelity": None, "kip345_notices": None, "observer_rebalanced": None, "same_partitions": None,
    "same_node": None, "stop_to_successor_assigned_seconds": None, "issued_to_successor_assigned_seen_seconds": None,
    "stopped_member_role": None, "static_membership": None}
STORAGE_SHAPE = {"outcome": None, "attempts": None, "elapsed_seconds": None, "last_failure": None, "probe_delete_failed": None}
BOUNDS = {"trials": len(TRIALS), "readiness_cap_seconds": READINESS_CAP_SECONDS, "poll_interval_seconds": POLL_INTERVAL_SECONDS,
          "delay_after_ready_seconds": DELAY_AFTER_READY_SECONDS, "subject_end_cap_seconds": SUBJECT_END_CAP_SECONDS,
          "successor_cap_seconds": SUCCESSOR_CAP_SECONDS, "quiet_seconds": QUIET_SECONDS,
          "minimum_after_delete_seconds": MINIMUM_AFTER_DELETE_SECONDS,
          "deadline_after_witness_apply_seconds": DEADLINE_AFTER_WITNESS_APPLY_SECONDS,
          "rebalance_threshold_seconds": REBALANCE_THRESHOLD_SECONDS,
          "rebalance_threshold_witness_stop_seconds": REBALANCE_THRESHOLD_WITNESS_STOP_SECONDS}


# -- pure helpers -------------------------------------------------------------------------------------------------------


def stamp(moment):
    """A runner time as RFC 3339 UTC with milliseconds; None stays None."""
    if moment is None:
        return None
    moment = moment.astimezone(timezone.utc)
    return moment.strftime("%Y-%m-%dT%H:%M:%S") + f".{moment.microsecond // 1000:03d}Z"


def parse_time(text):
    """A UTC time from RFC 3339 text with 0 to 7 fractional digits and a trailing Z, or None. At most 6 digits are kept (plan 3.4).

    datetime.fromisoformat is not used: the worker writes seven fractional digits, which Python 3.10 refuses.
    """
    found = TIME.fullmatch(text) if isinstance(text, str) else None
    if found is None:
        return None
    year, month, day, hour, minute, second = (int(found.group(index)) for index in range(1, 7))
    try:
        return datetime(year, month, day, hour, minute, second, int(((found.group(7) or "") + "000000")[:6]), tzinfo=timezone.utc)
    except ValueError:
        return None


def seconds_between(later, earlier, digits):
    """later minus earlier in seconds, rounded to digits places, or None when either time does not parse."""
    later, earlier = parse_time(later), parse_time(earlier)
    return None if later is None or earlier is None else round((later - earlier).total_seconds(), digits)


def clean(value, shape):
    """Copy value into the closed shape: keys outside it are dropped, absent keys and non-objects are None, a leaf keeps only a JSON scalar."""
    if isinstance(shape, dict):
        return {key: clean(value.get(key), sub) for key, sub in shape.items()} if isinstance(value, dict) else None
    if isinstance(shape, list):
        return [clean(item, shape[0]) for item in value] if isinstance(value, list) else []
    return value if value is None or isinstance(value, (str, int, float, bool)) else None


def first_deletion(objects):
    """(deletionTimestamp, deletionGracePeriodSeconds) of the first pod object, in time order, that carries a deletionTimestamp."""
    for _, pod in sorted(objects, key=lambda item: item[0]):
        metadata = pod.get("metadata") if isinstance(pod, dict) else None
        if isinstance(metadata, dict) and metadata.get("deletionTimestamp"):
            return metadata["deletionTimestamp"], metadata.get("deletionGracePeriodSeconds")
    return None, None


def scan_log(text):
    """(KIP-345 notice count, JoinGroup entries, entries cut) of one member's log. Only counts and three numbers per join are kept.

    A join entry is generation_id, leader and member_count. A log with more than JOIN_LIMIT joins keeps the last JOIN_LIMIT, in log
    order, so the last entry is always the member's latest join, which is the one a member's role reads.
    """
    notices, joins = 0, []
    for line in text.splitlines():
        if KIP345_TEXT in line:
            notices += 1
        found = JOIN_LINE.search(line)
        if found:
            joins.append({"generation_id": int(found.group(1)), "leader": found.group(2) is not None, "member_count": int(found.group(3))})
    return notices, joins[-JOIN_LIMIT:], len(joins) > JOIN_LIMIT


def read_log(path, started):
    """The log fields of one member (plan 3.4). A log that was not read gives log_read false, null counts and no joins."""
    result = {"log_read": False, "log_truncated": None, "kip345_notices": None, "joins": [], "joins_truncated": None}
    if not started:
        return result
    try:
        size = path.stat().st_size
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return result
    notices, joins, cut = scan_log(text)
    result.update(log_read=True, log_truncated=size >= LOG_BYTE_LIMIT, kip345_notices=notices, joins=joins, joins_truncated=cut)
    return result


def counted(value):
    return type(value) is int


def registration_unread(member):
    """True when none of the fields that come from a member's registration is set, so its registration was not read."""
    return all(member.get(key) is None for key in ("pod", "pod_uid", "node", "registered_utc", "group_instance_id", "session_timeout_ms", "debug"))


def role_of(member):
    """leader or follower from the last join entry of a member's log, or unknown when the log was not read, was truncated or has no join."""
    joins = member.get("joins") if member is not None and member.get("log_read") is True and member.get("log_truncated") is False else None
    return "unknown" if not joins else "leader" if joins[-1].get("leader") is True else "follower"


def classify(trial):
    """The labels of plan c06-leader-smoke section 3.3, from the trial's members, stopped_member, member_count, delete.issued_at and observation.

    They decide nothing. A member is None when it was never seen; one whose registration was not read has the registration fields null. A
    member's partition_events is None when its record rows were not read. With stopped_member null no label that names the stopped member is
    set except stopped_member_role, which is unknown (plan check P2-2), and static_membership is undetermined. This is new code, not the C18 verifier; its unit tests cover it (decision 7260632673 point 4).
    """
    members = trial.get("members") or {}
    subject, witness, successor = members.get("subject"), members.get("witness"), members.get("successor")
    observation = trial.get("observation") or {}
    issued_at = (trial.get("delete") or {}).get("issued_at")
    stopped_role = trial.get("stopped_member") if trial.get("stopped_member") in MEMBER_ROLES else None
    stopped = members.get(stopped_role) if stopped_role is not None else None
    observer = members.get("witness" if stopped_role == "subject" else "subject") if stopped_role is not None else None
    present = [member for member in (subject, witness, successor) if member is not None]
    labels = dict.fromkeys(("new_pod", "fidelity", "kip345_notices", "observer_rebalanced", "same_partitions", "same_node",
                            "stop_to_successor_assigned_seconds", "issued_to_successor_assigned_seen_seconds"))
    if stopped is not None and successor is not None:
        pairs = ((stopped.get("pod"), successor.get("pod")), (stopped.get("pod_uid"), successor.get("pod_uid")))
        labels["new_pod"] = None if any(value is None for pair in pairs for value in pair) else all(a != b for a, b in pairs)
        labels["same_node"] = (None if stopped.get("node") is None or successor.get("node") is None
                               else stopped["node"] == successor["node"])
    if len(present) == 3:
        if stopped_role is not None and not any(registration_unread(member) for member in present):
            found = [(member.get("group_instance_id"), member.get("session_timeout_ms"), member.get("debug"))
                     for member in (subject, witness, successor)]
            labels["fidelity"] = (found[0] == SUBJECT_IDENTITY and found[1] == WITNESS_IDENTITY
                                  and found[2] == IDENTITIES[stopped_role])
        counts = [member.get("kip345_notices") for member in present]
        labels["kip345_notices"] = sum(counts) if all(counted(count) for count in counts) else None
    if observer is not None and observer.get("partition_events") is not None and isinstance(observer.get("readiness_row"), dict):
        ready = observer["readiness_row"].get("row_sequence")
        if counted(ready):
            labels["observer_rebalanced"] = any(counted(row.get("row_sequence")) and row["row_sequence"] > ready
                                                for row in observer["partition_events"])
    assigned = None
    if successor is not None:
        assigned = next((row for row in successor.get("partition_events") or [] if row.get("event") == "assigned"), None)
    if assigned is not None and stopped is not None and isinstance(stopped.get("readiness_row"), dict):
        labels["same_partitions"] = set(assigned.get("partitions") or []) == set(stopped["readiness_row"].get("partitions") or [])
    if assigned is not None and stopped is not None:
        labels["stop_to_successor_assigned_seconds"] = seconds_between(assigned.get("event_utc"), stopped.get("stop_observed_utc"), 3)
    labels["issued_to_successor_assigned_seen_seconds"] = seconds_between(observation.get("successor_assigned_seen_at"), issued_at, 1)
    labels["stopped_member_role"] = role_of(stopped)
    labels["static_membership"] = membership(trial, labels, observation, issued_at, stopped_role)
    return labels


def membership(trial, labels, observation, issued_at, stopped_role):
    """The first rule that matches, of plan c06-static-smoke section 3.5 as plan c06-leader-smoke section 3.3 changes it."""
    if stopped_role is None:
        return "undetermined"
    notices, count, fidelity = labels["kip345_notices"], trial.get("member_count"), labels["fidelity"]
    if notices is not None and notices >= 1:
        return "not_sent"
    threshold = REBALANCE_THRESHOLD_SECONDS if stopped_role == "subject" else REBALANCE_THRESHOLD_WITNESS_STOP_SECONDS
    seen, issued = parse_time(observation.get("observer_event_seen_at")), parse_time(issued_at)
    early = seen is not None and issued is not None and (seen - issued).total_seconds() < threshold
    if fidelity is True and count == 3 and notices == 0 and labels["observer_rebalanced"] is True and early:
        return "not_honoured"
    if (fidelity is True and count == 3 and labels["new_pod"] is True and notices == 0 and labels["observer_rebalanced"] is False
            and labels["same_partitions"] is True and observation.get("end_reason") == "quiet"):
        return "honoured"
    return "undetermined"


def exit_status(trials):
    """1 when any trial is not observed or undetermined; not_honoured, not_sent and any role are findings, not failures."""
    return int(any(trial["outcome"] != "observed" or trial["static_membership"] == "undetermined" for trial in trials))


def parse_rows(content, strict_json):
    """The partition_event, consumer_error and stop_observed rows of one record blob, each cut to the keys the evidence keeps.

    Raises ValueError for a row that is not valid JSON or lacks a type the labels need. Other row kinds are ignored.
    """
    events, errors, stops = [], [], []
    try:
        for line in content.split(b"\n"):
            if not line:
                continue
            row = strict_json(line)
            if not isinstance(row, dict):
                raise ValueError("row")
            kind = row.get("kind")
            if kind not in ("partition_event", "consumer_error", "stop_observed"):
                continue
            sequence = row.get("row_sequence")
            if type(sequence) is not int:
                raise ValueError("row_sequence")
            if kind == "partition_event":
                partitions = row.get("partitions")
                if (not isinstance(row.get("event"), str) or not isinstance(partitions, list)
                        or not all(type(item) is int for item in partitions)):
                    raise ValueError("partition_event")
                events.append({"row_sequence": sequence, "event": row["event"], "partitions": partitions, "event_utc": row.get("event_utc")})
            elif kind == "consumer_error":
                errors.append({"row_sequence": sequence, "source": row.get("source"), "error_code": row.get("error_code"),
                               "is_fatal": row.get("is_fatal"), "event_utc": row.get("event_utc")})
            else:
                stops.append({"row_sequence": sequence, "event_utc": row.get("event_utc")})
    except ValueError:
        raise
    except Exception as error:  # invalid JSON, duplicate keys, bad UTF-8: phase.strict_json raises phase.Failure, which this module cannot import
        raise ValueError("row") from error
    return events, errors, stops


# -- the smoke ----------------------------------------------------------------------------------------------------------


class Smoke:
    def __init__(self, phase, failure):
        self.p = phase
        self.failure = failure
        self.cr = None

    def consumer(self):
        if self.cr is None:
            self.cr = self.p.consumer_repeats()
        return self.cr

    # The clock and the sleep are methods so that a test can replace them with a fake clock.

    def monotonic(self):
        return time.monotonic()

    def utcnow(self):
        return utc()

    def sleep(self, seconds):
        self.p.sleep(seconds)

    # -- commands ---------------------------------------------------------------------------------------------------

    def prepare(self):
        return self.p.prepare_shared("C06", "C1", "C1", "c06s", purpose="c06_static_smoke", run_kind="smoke")

    def run(self):
        consumer = self.consumer()
        phase = self.p.read("phase.json")
        if not consumer.storage_access():
            reason = "safety_stop" if consumer.safety_stop() else STORAGE_NOT_READY
            trials = [self.not_attempted(number, phase, reason) for number in TRIALS]
            for trial in trials:
                self.save_trial(trial)
            return exit_status(trials)
        trials = []
        for number in TRIALS:
            if consumer.safety_stop():
                trial = self.not_attempted(number, phase, "safety_stop")
            else:
                trial = self.trial(number, phase)
            self.save_trial(trial)
            trials.append(trial)
        return exit_status(trials)

    def collect(self):
        try:
            phase = self.p.read("phase.json")
            try:
                state = self.p.state()
            except (OSError, ValueError, KeyError, TypeError, UnicodeError, self.failure):
                state = {}
            saved = {}
            block = state.get("c06_static_smoke")
            for trial in block.get("trials", []) if isinstance(block, dict) else []:
                if isinstance(trial, dict) and trial.get("trial") in TRIALS:
                    saved[trial["trial"]] = trial
            trials = []
            for number in TRIALS:
                trial = saved.get(number)
                trials.append(self.not_attempted(number, phase, "run_not_started") if trial is None
                              else self.closed(clean(trial, TRIAL_SHAPE), number, phase))
            access = state.get("consumer_storage_access") if saved else None  # no saved trial: plan 3.4 says null
            document = {"dialect": "c06_static_smoke", "schema_version": 2, "run_id": phase["run_id"],
                        "source_commit": phase["source_commit"], "scenario": "C06", "configuration": "C1",
                        "grace_seconds": GRACE_SECONDS, "subject_session_timeout_ms": SUBJECT_SESSION_TIMEOUT_MS,
                        "witness_session_timeout_ms": WITNESS_SESSION_TIMEOUT_MS, "bounds": BOUNDS,
                        "consumer_storage_access": clean(access, STORAGE_SHAPE) if isinstance(access, dict) else None,
                        "trials": trials}
            directory = self.p.artifacts / "c06-static-smoke"
            directory.mkdir(mode=0o700, exist_ok=True)
            self.write(directory / "c06-static-smoke.json", json.dumps(document, sort_keys=True, indent=2, allow_nan=False) + "\n")
            return 0
        except (OSError, ValueError, KeyError, TypeError, UnicodeError, self.failure) as error:
            print("c06_static_smoke collect failed: " + type(error).__name__, flush=True)
            return 1

    @staticmethod
    def write(path, text):
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(text)

    def closed(self, trial, number, phase):
        """A saved trial for the evidence file: its number and jobs are this run's, and every enumerated value is one the plan allows."""
        trial["trial"] = number
        trial["subject_job"] = self.p.mode_job(phase, SUBJECT_MODE, number)
        trial["witness_job"] = self.p.mode_job(phase, WITNESS_MODE, number)
        if trial["outcome"] not in ("observed", "not_attempted"):
            trial["outcome"], trial["reason"] = "not_attempted", "run_not_started"
        if trial["reason"] not in REASONS:
            trial["reason"] = None if trial["outcome"] == "observed" else "run_not_started"
        if trial["outcome"] == "observed":
            trial["reason"] = None
        for key, allowed in (("stopped_member", MEMBER_ROLES), ("stopped_member_role", ROLES), ("static_membership", MEMBERSHIPS)):
            trial[key] = trial[key] if trial[key] in allowed else None
        if isinstance(trial["roles_before_delete"], dict):
            trial["roles_before_delete"] = {role: value if value in ROLES else None for role, value in trial["roles_before_delete"].items()}
        if isinstance(trial["observation"], dict) and trial["observation"]["end_reason"] not in END_REASONS:
            trial["observation"]["end_reason"] = None
        if not isinstance(trial["members"], dict):
            trial["members"] = {"subject": None, "witness": None, "successor": None}
        for member in trial["members"].values():
            if member is not None:
                member["partition_events"] = member["partition_events"][:ROW_LIMIT]
                member["consumer_errors"] = member["consumer_errors"][:ROW_LIMIT]
                member["joins"] = member["joins"][-JOIN_LIMIT:]
        return trial

    # -- records ----------------------------------------------------------------------------------------------------

    def save_trial(self, trial):
        state = self.p.state()
        block = state.setdefault("c06_static_smoke", {"trials": []})
        block["trials"] = [saved for saved in block["trials"] if saved["trial"] != trial["trial"]] + [trial]
        self.p.save_state(state)

    @staticmethod
    def new_trial(number, subject_job, witness_job):
        """A trial with every key of the evidence file: null where no step ran, and the three role keys of members, each null."""
        trial = dict.fromkeys(TRIAL_SHAPE)
        trial.update(trial=number, outcome="not_attempted", subject_job=subject_job, witness_job=witness_job,
                     members={"subject": None, "witness": None, "successor": None})
        return trial

    def not_attempted(self, number, phase, reason):
        trial = self.new_trial(number, self.p.mode_job(phase, SUBJECT_MODE, number), self.p.mode_job(phase, WITNESS_MODE, number))
        trial["reason"] = reason
        return trial

    # -- one trial --------------------------------------------------------------------------------------------------

    def start_watch(self, args):
        return Watch(args, self.p.repo)

    def start_log(self, args, path):
        return LogStream(args, path, self.p.repo)

    def trial(self, number, phase):
        """Run steps 1 to 13 of plan c06-leader-smoke 3.1. Every Job the trial may have created is deleted and confirmed on every path out."""
        subject_job = self.p.mode_job(phase, SUBJECT_MODE, number)
        witness_job = self.p.mode_job(phase, WITNESS_MODE, number)
        context = types.SimpleNamespace(
            number=number, trial=self.new_trial(number, subject_job, witness_job), subject_job=subject_job, witness_job=witness_job,
            prefix=f"{phase['run_id']}/{phase['phase'].upper()}/r{number}/consumer/", pending=[], watch=None, log=None,
            streams_stopped=False, witness_apply_started=None, ready_at=None, subject_dir=None, witness_dir=None, subject_ready=None,
            witness_ready=None, pods=None, stopped=None, stopped_job=None, stopped_mode=None, stopped_dir=None, stopped_ready=None,
            observer_dir=None, observer_ready=None, pod=None, pod_uid=None, node=None, log_path=None, issued=None, issued_utc=None,
            stopped_log=None, successor_applied=None, assigned_seen=None, successor_dir=None)
        try:
            for stage in (self.start_members, self.await_readiness, self.read_pods, self.read_roles, self.start_streams, self.pre_delete,
                          self.delete_pod, self.stopped_end, self.check_job_absent, self.start_successor):
                reason = stage(context)
                self.save_partial(context)
                if reason is not None:
                    context.trial["reason"] = reason
                    return context.trial
            self.observe(context)
            self.final_read(context)
            context.trial.update(outcome="observed", reason=None)
            return context.trial
        finally:
            self.stop_streams(context)
            for job in context.pending:
                self.consumer().delete_check_job(job)

    @staticmethod
    def blank_member(**fields):
        """A member object with every key of the evidence file: null, or empty for the lists, where nothing was recorded."""
        member = dict.fromkeys(MEMBER_SHAPE)
        member.update(partition_events=[], consumer_errors=[], joins=[], log_read=False)
        member.update(fields)
        return member

    def save_partial(self, context):
        """Keep what steps 2 to 8 recorded for the two members, including both pods' name, UID and node from step 3, so a trial that stops before step 12 still holds it (plan c06-static-smoke 3.4)."""
        if context.subject_ready is None and context.witness_ready is None:
            return
        members = {"successor": None}
        for role, ready in (("subject", context.subject_ready), ("witness", context.witness_ready)):
            if ready is None:
                members[role] = None
                continue
            pod = (context.pods or {}).get(role) or {}
            fields = {"pod": pod.get("name"), "pod_uid": pod.get("uid"), "node": pod.get("node")}
            members[role] = self.blank_member(readiness_row=ready, **fields)
            if role == context.stopped and context.stopped_log is not None:
                members[role].update(context.stopped_log)
        context.trial["members"] = {"subject": members["subject"], "witness": members["witness"], "successor": None}

    def apply(self, job):
        return self.p.run(["kubectl", "apply", "-f", str(self.p.private / f"rendered-{job}.yaml"), "--request-timeout=30s"], 60)

    def start_members(self, context):
        """Step 1: render and apply the subject Job, then the witness Job. A failed apply may still have created the Job."""
        for mode, job in ((SUBJECT_MODE, context.subject_job), (WITNESS_MODE, context.witness_job)):
            if self.p.render(mode, context.number) is None:
                return "render_failed"
            context.pending.append(job)
            if mode == WITNESS_MODE:
                context.witness_apply_started = self.monotonic()
            if self.apply(job):
                return "apply_failed"
        return None

    def stop_streams(self, context):
        if not context.streams_stopped:
            context.streams_stopped = True
            for stream in (context.watch, context.log):
                if stream is not None:
                    stream.stop()

    # -- record reads -----------------------------------------------------------------------------------------------

    def read_record(self, prefix, tag):
        """One read of the record prefix. Returns (failure, members); it never raises and never keeps blob contents.

        failure is None, list_failed, download_failed or row_invalid. members maps each member prefix that holds registration.json to
        {"receipt": bool, "events", "errors", "stops"}; the three lists are None when that member's record blobs were not read.
        """
        strict_json = self.consumer().strict_json
        account = self.p.blob_host().split(".")[0]
        listing = self.p.private / f"{tag}-list.json"
        args = ["az", "storage", "blob", "list", "--account-name", account, "--container-name", RECORD_CONTAINER, "--prefix", prefix,
                "--auth-mode", "login", "--num-results", str(LIST_LIMIT), "--only-show-errors", "-o", "json"]
        if self.p.run(args, 60, output=listing, maximum=4 * MIB):
            return "list_failed", {}
        try:
            names = [entry["name"] for entry in strict_json(listing.read_bytes())]
            if not all(isinstance(name, str) and name.startswith(prefix) for name in names):
                return "list_failed", {}
        except Exception:  # a malformed listing is a failed poll, not a crash
            return "list_failed", {}
        listed = {}
        for name in names:
            listed.setdefault(name[len(prefix):].split("/", 1)[0], []).append(name)
        failure, members = None, {}
        for directory in sorted(listed):
            if f"{prefix}{directory}/registration.json" not in listed[directory]:
                continue
            member = {"receipt": f"{prefix}{directory}/stop-receipt.json" in listed[directory], "events": None, "errors": None, "stops": None}
            events, errors, stops = [], [], []
            for name in sorted(blob for blob in listed[directory] if re.fullmatch(re.escape(prefix) + RECORD_BLOB, blob)):
                content = self.p.download_blob(name, self.p.private / f"{tag}-record.jsonl", RECORD_BLOB_MAXIMUM, self.p.command_deadline,
                                               container=RECORD_CONTAINER, minimum=0)
                if content is None:
                    failure = failure or "download_failed"
                    break
                try:
                    found = parse_rows(content, strict_json)
                except ValueError:
                    failure = failure or "row_invalid"
                    break
                for target, rows in zip((events, errors, stops), found):
                    target.extend(rows)
            else:
                member.update(events=sorted(events, key=lambda row: row["row_sequence"]),
                              errors=sorted(errors, key=lambda row: row["row_sequence"]),
                              stops=sorted(stops, key=lambda row: row["row_sequence"]))
            members[directory] = member
        return failure, members

    def read_object(self, name, tag):
        """One small JSON blob as an object, or None."""
        content = self.p.download_blob(name, self.p.private / f"{tag}.json", SMALL_BLOB_MAXIMUM, None, container=RECORD_CONTAINER, minimum=1)
        if content is None:
            return None
        try:
            found = self.consumer().strict_json(content)
        except Exception:
            return None
        return found if isinstance(found, dict) else None

    # -- steps 2 and 3 -----------------------------------------------------------------------------------------------

    def await_readiness(self, context):
        """Step 2: poll every 5 s, for at most 120 s after the witness apply began, until two disjoint assignments cover 0 to 31."""
        record = context.trial["readiness"] = {"outcome": "not_observed", "polls": 0, "elapsed_seconds": None, "last_condition": "member_count"}
        started = context.witness_apply_started
        previous = self.p.command_deadline
        self.p.command_deadline = started + READINESS_CAP_SECONDS
        try:
            while self.monotonic() - started < READINESS_CAP_SECONDS:
                record["polls"] += 1
                record["last_condition"] = self.readiness_condition(context)
                if record["last_condition"] == "ready":
                    context.ready_at = self.monotonic()
                    break
                if started + READINESS_CAP_SECONDS - self.monotonic() <= TERMINATION_RESERVE:
                    break  # Phase.run would refuse every further command, so stop instead of spinning until the cap
                self.sleep(POLL_INTERVAL_SECONDS)
        finally:
            self.p.command_deadline = previous
        record["elapsed_seconds"] = max(0, math.floor(self.monotonic() - started))
        record["outcome"] = "ready" if context.ready_at is not None else "not_observed"
        return None if context.ready_at is not None else "readiness_not_observed"

    def readiness_condition(self, context):
        """One readiness poll. Returns "ready" or the first failing condition, and on "ready" records the readiness rows."""
        failure, members = self.read_record(context.prefix, f"{context.subject_job}-ready")
        if failure is not None:
            return failure
        subjects = [name for name in members if name.startswith(context.subject_job + "-")]
        witnesses = [name for name in members if name.startswith(context.witness_job + "-")]
        if len(members) != 2 or len(subjects) != 1 or len(witnesses) != 1:
            return "member_count"
        last = {name: members[name]["events"][-1] if members[name]["events"] else None for name in members}
        if any(row is None or row["event"] != "assigned" for row in last.values()):
            return "not_assigned"
        first, second = (set(last[name]["partitions"]) for name in (subjects[0], witnesses[0]))
        if first & second:
            return "overlap"
        if first | second != set(range(PARTITIONS)):
            return "coverage"
        context.subject_dir, context.witness_dir = subjects[0], witnesses[0]
        context.subject_ready = {"row_sequence": last[subjects[0]]["row_sequence"], "partitions": last[subjects[0]]["partitions"]}
        context.witness_ready = {"row_sequence": last[witnesses[0]]["row_sequence"], "partitions": last[witnesses[0]]["partitions"]}
        return "ready"

    def running_pod(self, job):
        """The one Running pod of the Job as {name, uid, node}, or None when the Job has not exactly one Running pod."""
        path = self.p.private / f"{job}-pods.json"
        if self.p.run(["kubectl", "get", "pods", "-n", "parchwell", "-l", f"job-name={job}", "-o", "json", "--request-timeout=30s"], 30,
                      output=path, maximum=4 * MIB):
            return None
        try:
            items = self.consumer().strict_json(path.read_bytes())["items"]
            if not isinstance(items, list) or len(items) != 1 or (items[0].get("status") or {}).get("phase") != "Running":
                return None
            name, uid = items[0]["metadata"]["name"], items[0]["metadata"]["uid"]
            node = (items[0].get("spec") or {}).get("nodeName")
        except Exception:
            return None
        if not isinstance(name, str) or not name or not isinstance(uid, str) or not uid:
            return None
        return {"name": name, "uid": uid, "node": node if isinstance(node, str) else None}

    def read_pods(self, context):
        """Step 3: each Job has exactly one Running pod. Records each pod's name, UID and node."""
        subject, witness = self.running_pod(context.subject_job), self.running_pod(context.witness_job)
        if subject is None or witness is None:
            return "pod_not_running"
        context.pods = {"subject": subject, "witness": witness}
        return None

    def read_roles(self, context):
        """Step 4: read each pod's log once, subject first, and stop the member that leads, only when the other follows in the same generation."""
        roles, last = {}, {}
        for role in MEMBER_ROLES:
            pod = context.pods[role]["name"]
            path = self.p.private / f"{pod}-role.log"
            code = self.p.run(["kubectl", "logs", "-n", "parchwell", pod, "-c", CONTAINER, f"--limit-bytes={LOG_BYTE_LIMIT}",
                               "--request-timeout=30s"], 60, output=path, maximum=LOG_BYTE_LIMIT)
            fields = read_log(path, code == 0)
            roles[role] = role_of(fields)
            last[role] = fields["joins"][-1]["generation_id"] if roles[role] != "unknown" else None
        context.trial["roles_before_delete"] = roles
        leaders = [role for role in MEMBER_ROLES if roles[role] == "leader"]
        other = {"subject": "witness", "witness": "subject"}
        if len(leaders) != 1 or roles[other[leaders[0]]] != "follower" or last["subject"] != last["witness"]:
            return "leader_not_identified"
        stopped = leaders[0]
        pod = context.pods[stopped]
        context.stopped = context.trial["stopped_member"] = stopped
        context.stopped_job = context.subject_job if stopped == "subject" else context.witness_job
        context.stopped_mode = SUBJECT_MODE if stopped == "subject" else WITNESS_MODE
        context.pod, context.pod_uid, context.node = pod["name"], pod["uid"], pod["node"]
        context.stopped_dir, context.stopped_ready = ((context.subject_dir, context.subject_ready) if stopped == "subject"
                                                      else (context.witness_dir, context.witness_ready))
        context.observer_dir, context.observer_ready = ((context.witness_dir, context.witness_ready) if stopped == "subject"
                                                        else (context.subject_dir, context.subject_ready))
        return None

    def start_streams(self, context):
        """Step 5: start the stopped member's log stream and pod watch."""
        context.log_path = self.p.private / f"{context.stopped_job}-stream.log"
        context.log = self.start_log(["kubectl", "logs", "-f", "-n", "parchwell", context.pod, "-c", CONTAINER,
                                      f"--limit-bytes={LOG_BYTE_LIMIT}", "--request-timeout=0"], context.log_path)
        context.watch = self.start_watch(["kubectl", "get", "pod", context.pod, "-n", "parchwell", "--watch", "--output-watch-events",
                                          "-o", "json", "--request-timeout=0"])
        return None

    # -- steps 6 to 10 -----------------------------------------------------------------------------------------------

    def pre_delete(self, context):
        """Step 6: wait 30 s after readiness, poll once, and refuse to delete if either member has a partition event after its readiness row."""
        wait = context.ready_at + DELAY_AFTER_READY_SECONDS - self.monotonic()
        if wait > 0:
            self.sleep(wait)
        _, members = self.read_record(context.prefix, f"{context.subject_job}-pre")
        for directory, ready in ((context.subject_dir, context.subject_ready), (context.witness_dir, context.witness_ready)):
            if any(row["row_sequence"] > ready["row_sequence"] for row in (members.get(directory) or {}).get("events") or []):
                return "rebalanced_before_delete"
        return None

    def delete_pod(self, context):
        """Step 7: delete the stopped member's pod with the chart's own grace (no --grace-period) and do not wait for it."""
        context.issued_utc = self.utcnow()
        context.issued = self.monotonic()
        code = self.p.run(["kubectl", "delete", "pod", context.pod, "-n", "parchwell", "--wait=false", "--request-timeout=30s"], 60)
        context.trial["delete"] = {"issued_at": stamp(context.issued_utc), "exit_code": code, "deletion_timestamp": None,
                                   "deletion_grace_period_seconds": None}
        return "delete_failed" if code else None

    @staticmethod
    def pod_ended(events, uid):
        return any(event["type"] == "DELETED" or ((event["object"].get("metadata") or {}).get("uid") == uid
                                                   and terminated_state(event["object"]) is not None) for event in events)

    def stopped_end(self, context):
        """Step 8: wait for the stopped member's end, parse its log, delete and confirm its Job. The cap is the same for either member."""
        trial, consumer = context.trial, self.consumer()
        while not self.pod_ended(list(context.watch.events), context.pod_uid):
            remaining = context.issued + SUBJECT_END_CAP_SECONDS - self.monotonic()
            if remaining <= 0:
                break
            self.sleep(min(SUBJECT_END_POLL_SECONDS, remaining))
        self.stop_streams(context)
        events = list(context.watch.events)
        terminated = next(((event, terminated_state(event["object"])) for event in events
                           if (event["object"].get("metadata") or {}).get("uid") == context.pod_uid
                           and terminated_state(event["object"]) is not None), None)
        deleted = next((event for event in events if event["type"] == "DELETED"), None)
        trial["stopped_end"] = {
            "watch_started": context.watch.started, "terminated": None if terminated is None else terminated[1],
            "terminated_received_at": None if terminated is None else stamp(terminated[0]["received_at"]),
            "deleted_received_at": None if deleted is None else stamp(deleted["received_at"]), "job_confirmed_at": None, "job_absent": None}
        timestamp, grace = first_deletion([(event["received_at"], event["object"]) for event in events
                                           if event["received_at"] >= context.issued_utc])
        trial["delete"].update(deletion_timestamp=timestamp, deletion_grace_period_seconds=grace)
        context.stopped_log = read_log(context.log_path, context.log.started)
        consumer.delete_check_job(context.stopped_job)
        context.pending.remove(context.stopped_job)
        if consumer.safety_stop():
            return "stopped_end_unconfirmed"
        trial["stopped_end"]["job_confirmed_at"] = stamp(self.utcnow())
        return None

    def check_job_absent(self, context):
        """Step 9: the stopped member's Job object must be gone before a successor with the same name starts (ADR-022 Amendment 1)."""
        path = self.p.private / f"{context.stopped_job}-job.json"
        code = self.p.run(["kubectl", "get", "job", context.stopped_job, "-n", "parchwell", "--ignore-not-found", "-o", "json",
                           "--request-timeout=30s"], 30, output=path, maximum=4 * MIB)
        try:
            absent = code == 0 and path.read_bytes().strip() == b""
        except OSError:
            absent = False
        context.trial["stopped_end"]["job_absent"] = absent
        return None if absent else "job_still_present"

    def start_successor(self, context):
        """Step 10: render the stopped member's Job again with the same name and apply it."""
        if self.p.render(context.stopped_mode, context.number) is None:
            return "successor_render_failed"
        context.pending.insert(0, context.stopped_job)
        code = self.apply(context.stopped_job)
        context.successor_applied = self.monotonic()
        if code:
            return "successor_apply_failed"
        context.trial["successor_applied_at"] = stamp(self.utcnow())
        return None

    # -- step 11 -----------------------------------------------------------------------------------------------------

    def successor_directory(self, context, members):
        """The member whose prefix starts with the stopped Job name plus a dash and is not the stopped member's pod, or None."""
        found = [name for name in sorted(members) if name.startswith(context.stopped_job + "-") and name not in (context.stopped_dir, context.pod)]
        return found[0] if found else None

    def observe(self, context):
        """Step 11: poll every 5 s until quiet, successor_cap or deadline, and record the first sightings."""
        observation = context.trial["observation"] = {
            "polls": 0, "end_reason": None, "ended_at": None, "successor_registered_seen_at": None, "successor_assigned_seen_at": None,
            "observer_event_seen_at": None}
        deadline = context.witness_apply_started + DEADLINE_AFTER_WITNESS_APPLY_SECONDS
        while True:
            _, members = self.read_record(context.prefix, f"{context.stopped_job}-observe")
            at, now = self.utcnow(), self.monotonic()
            observation["polls"] += 1
            successor_name = self.successor_directory(context, members)
            successor = members.get(successor_name)
            if successor_name is not None:
                context.successor_dir = successor_name
            if successor is not None and observation["successor_registered_seen_at"] is None:
                observation["successor_registered_seen_at"] = stamp(at)
            if (successor is not None and context.assigned_seen is None
                    and any(row["event"] == "assigned" for row in successor["events"] or [])):
                observation["successor_assigned_seen_at"], context.assigned_seen = stamp(at), now
            observer = members.get(context.observer_dir)
            if (observer is not None and observation["observer_event_seen_at"] is None
                    and any(row["row_sequence"] > context.observer_ready["row_sequence"] for row in observer["events"] or [])):
                observation["observer_event_seen_at"] = stamp(at)
            if (context.assigned_seen is not None and now - context.assigned_seen >= QUIET_SECONDS
                    and now - context.issued >= MINIMUM_AFTER_DELETE_SECONDS):
                reason = "quiet"
            elif context.assigned_seen is None and now - context.successor_applied >= SUCCESSOR_CAP_SECONDS:
                reason = "successor_cap"
            elif now >= deadline:
                reason = "deadline"
            else:
                reason = None
            if reason is not None:
                observation["end_reason"], observation["ended_at"] = reason, stamp(at)
                return
            # Sleep at most one poll interval, and not past the next time an end condition can become true.
            due = [deadline, max(context.assigned_seen + QUIET_SECONDS, context.issued + MINIMUM_AFTER_DELETE_SECONDS)
                   if context.assigned_seen is not None else context.successor_applied + SUCCESSOR_CAP_SECONDS]
            self.sleep(min(POLL_INTERVAL_SECONDS, min(due) - now))

    # -- step 12 -----------------------------------------------------------------------------------------------------

    def final_read(self, context):
        """Step 12: read the three members, and the observer's and successor's logs while their pods exist, then label the trial."""
        trial = context.trial
        failure, members = self.read_record(context.prefix, f"{context.subject_job}-final")
        trial["member_count"] = None if failure == "list_failed" else len(members)
        successor_directory = self.successor_directory(context, members) or context.successor_dir
        if failure == "list_failed":
            # The listing failed, so no member's records or registration can be read. Keep what steps 2 to 10 recorded, and still
            # read the logs, because the pod names are known (plan c06-static-smoke 3.3 step 11; decision 7260728144 point 3).
            subject, witness = ((self.blank_member(**{key: value for key, value in (member or {}).items() if key in MEMBER_SHAPE})
                                 if member is not None else None) for member in (trial["members"]["subject"], trial["members"]["witness"]))
            successor = None if successor_directory is None else self.blank_member()
            for member in (subject, witness, successor):
                if member is not None:
                    member.update(partition_events=None, consumer_errors=None, rows_truncated=None)
        else:
            subject = self.member(context, members, context.subject_dir, context.subject_ready, first=context.stopped == "subject")
            witness = self.member(context, members, context.witness_dir, context.witness_ready, first=context.stopped == "witness")
            successor = self.member(context, members, successor_directory, None)
        stopped = subject if context.stopped == "subject" else witness
        observer, observer_dir = (witness, context.witness_dir) if context.stopped == "subject" else (subject, context.subject_dir)
        if stopped is not None:
            stopped.update(context.stopped_log)
        for member, directory in ((observer, observer_dir), (successor, successor_directory)):
            if member is not None:
                member.update(self.pod_log(directory))
        trial["members"] = {"subject": subject, "witness": witness, "successor": successor}
        trial.update(classify(trial))

    def pod_log(self, pod):
        """Read one pod's container log into a private file and return its log fields."""
        path = self.p.private / f"{pod}-final.log"
        code = self.p.run(["kubectl", "logs", "-n", "parchwell", pod, "-c", CONTAINER, f"--limit-bytes={LOG_BYTE_LIMIT}",
                           "--request-timeout=30s"], 60, output=path, maximum=LOG_BYTE_LIMIT)
        return read_log(path, code == 0)

    def member(self, context, members, directory, readiness_row, first=False):
        """One member object of the evidence file from its registration and records, or None when the member was never seen.

        first is true for the stopped member, whose stop-receipt.json is read when it is listed.

        A member whose registration listed but could not be read keeps its records and has the registration fields null.
        """
        info = members.get(directory) if directory is not None else None
        if info is None:
            return None
        registration = self.read_object(f"{context.prefix}{directory}/registration.json", f"{directory}-registration") or {}
        settings = registration.get("effective_settings")
        settings = settings if isinstance(settings, dict) else {}

        def text(value):
            return value if isinstance(value, str) else None

        receipt = self.read_object(f"{context.prefix}{directory}/stop-receipt.json", f"{directory}-receipt") if first and info["receipt"] else None
        events, errors, stops = info["events"], info["errors"], info["stops"]
        return {
            "pod": text(registration.get("pod_name")), "pod_uid": text(registration.get("pod_uid")), "node": text(registration.get("node_name")),
            "registered_utc": text(registration.get("registered_utc")), "group_instance_id": text(settings.get("group.instance.id")),
            "session_timeout_ms": text(settings.get("session.timeout.ms")), "debug": text(settings.get("debug")),
            "readiness_row": readiness_row, "partition_events": events, "consumer_errors": errors,
            "rows_truncated": None if events is None or errors is None else len(events) > ROW_LIMIT or len(errors) > ROW_LIMIT,
            "stop_observed_utc": stops[0]["event_utc"] if stops else None,
            "stop_receipt": None if receipt is None else {key: receipt.get(key) for key in MEMBER_SHAPE["stop_receipt"]},
            "log_read": False, "log_truncated": None, "kip345_notices": None, "joins": [], "joins_truncated": None}
