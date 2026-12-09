"""The C14 fencing smoke: start a second subject instance with the same group.instance.id while the first still runs, three times.

Each trial applies a subject Job and a witness Job (the borrowed identity of scenario C06, configuration C1), waits until both hold
assignments, and 30 s later applies a second subject Job (mode consumer-overlap) with the same group.instance.id while the first runs.
It then records, for 150 s at most, which subject instance gets a fatal consumer error and with what code, whether either instance's
container ends, whether the witness sees a rebalance, and whether the instance that stays holds the first instance's partitions. It
changes no worker, scenario or verifier, judges nothing and publishes no result. The sequence, the bounds, the evidence file and the
labels are set by plan c14-fencing-smoke (issue 846, revision 3 for the pre-overlap check), sections 3.2 to 3.7; docs/operations/c14-fencing-smoke.md describes the evidence.
The workflow alone creates and deletes every Job and pod (ADR-020).

The module extends the C06 static smoke (c06_static_smoke.py) and reuses its record reads, readiness poll and pod reads unchanged.
"""
import importlib.util
import json
import sys
import types
from pathlib import Path


def load_c06():
    """The C06 smoke module, loaded by path as phase.py loads its siblings, once per process."""
    module = sys.modules.get("parchwell_c06_static_smoke")
    if module is None:
        spec = importlib.util.spec_from_file_location("parchwell_c06_static_smoke", Path(__file__).with_name("c06_static_smoke.py"))
        module = importlib.util.module_from_spec(spec)
        sys.modules["parchwell_c06_static_smoke"] = module
        spec.loader.exec_module(module)
    return module


c06 = load_c06()
CONTAINER, MIB, ROW_LIMIT, LOG_BYTE_LIMIT, PARTITIONS = c06.CONTAINER, c06.MIB, c06.ROW_LIMIT, c06.LOG_BYTE_LIMIT, c06.PARTITIONS
stamp, parse_time, clean, scan_log = c06.stamp, c06.parse_time, c06.clean, c06.scan_log
SUBJECT_IDENTITY, WITNESS_IDENTITY, STORAGE_SHAPE = c06.SUBJECT_IDENTITY, c06.WITNESS_IDENTITY, c06.STORAGE_SHAPE
SUBJECT_SESSION_TIMEOUT_MS, WITNESS_SESSION_TIMEOUT_MS = c06.SUBJECT_SESSION_TIMEOUT_MS, c06.WITNESS_SESSION_TIMEOUT_MS

TRIALS = (1, 2, 3)
SUBJECT_MODE = "consumer-subject"
WITNESS_MODE = "consumer-witness"
OVERLAP_MODE = "consumer-overlap"
# Policy values set by Hari (approval 7560970533, Q1), not measurements. POLL_INTERVAL_SECONDS is the cadence of polls.
# The readiness loop is the C06 smoke's, which reads its own module's values; these are bound to them so the evidence's bounds are what ran.
READINESS_CAP_SECONDS = c06.READINESS_CAP_SECONDS  # 120
POLL_INTERVAL_SECONDS = c06.POLL_INTERVAL_SECONDS  # 5
DELAY_AFTER_READY_SECONDS = 30
OBSERVATION_CAP_SECONDS = 150
SETTLE_SECONDS = 60
DEADLINE_AFTER_SUBJECT_APPLY_SECONDS = 330
STORAGE_NOT_READY = "consumer_storage_access_not_ready"
REASONS = ("run_not_started", STORAGE_NOT_READY, "safety_stop", "render_failed", "apply_failed", "readiness_not_observed", "pod_not_running",
           "rebalanced_before_overlap", "first_not_running", "overlap_render_failed", "overlap_apply_failed")
END_REASONS = ("settled", "cap", "deadline")
FENCED = ("first", "second", "both", "neither", "undetermined")
# What the pre-overlap poll (plan 3.3 step 4) found: a rebalance, a failed record read (the failure of c06 read_record), or neither.
PRE_OVERLAP_CHECKS = ("passed", "rebalanced", "list_failed", "download_failed", "row_invalid")
CONTAINER_STATES = ("running", "terminated", "waiting")

# Closed shapes of the evidence file (plan section 3.4). None is a leaf; a dict is a closed object; a list holds one shape.
MEMBER_SHAPE = {
    "pod": None, "pod_uid": None, "node": None, "registered_utc": None, "group_instance_id": None, "session_timeout_ms": None, "debug": None,
    "readiness_row": {"row_sequence": None, "partitions": [None]},
    "partition_events": [{"row_sequence": None, "event": None, "partitions": [None], "event_utc": None}],
    "consumer_errors": [{"row_sequence": None, "source": None, "error_code": None, "is_fatal": None, "event_utc": None}],
    "rows_truncated": None, "fatal_error_codes": [None],
    "container": {"state": None, "exit_code": None, "reason": None, "finished_at": None},
    "log_read": None, "log_truncated": None, "kip345_notices": None}
TRIAL_SHAPE = {
    "trial": None, "outcome": None, "reason": None, "subject_job": None, "witness_job": None, "overlap_job": None,
    "readiness": {"outcome": None, "polls": None, "elapsed_seconds": None, "last_condition": None},
    "overlap_applied_at": None,
    "observation": {"polls": None, "end_reason": None, "ended_at": None, "overlap_registered_seen_at": None, "overlap_assigned_seen_at": None,
                    "first_fatal_seen_at": None, "overlap_fatal_seen_at": None, "first_ended_seen_at": None, "overlap_ended_seen_at": None,
                    "witness_event_seen_at": None, "first_running_at_end": None, "overlap_running_at_end": None},
    "members": {"first": MEMBER_SHAPE, "witness": MEMBER_SHAPE, "overlap": MEMBER_SHAPE},
    "member_count": None, "new_pod": None, "fidelity": None, "kip345_notices": None, "first_fatal": None, "overlap_fatal": None,
    "overlap_assigned": None, "witness_rebalanced": None, "survivor_holds_first_partitions": None,
    "overlap_to_first_fatal_seen_seconds": None, "pre_overlap_check": None, "fenced": None}
BOUNDS = {"trials": len(TRIALS), "readiness_cap_seconds": READINESS_CAP_SECONDS, "poll_interval_seconds": POLL_INTERVAL_SECONDS,
          "delay_after_ready_seconds": DELAY_AFTER_READY_SECONDS, "observation_cap_seconds": OBSERVATION_CAP_SECONDS,
          "settle_seconds": SETTLE_SECONDS, "deadline_after_subject_apply_seconds": DEADLINE_AFTER_SUBJECT_APPLY_SECONDS}


# -- pure helpers -------------------------------------------------------------------------------------------------------


def fatal_codes(errors):
    """The sorted distinct error codes of the consumer_error rows with is_fatal true, or None when the rows were not read."""
    if errors is None:
        return None
    return sorted({row.get("error_code") for row in errors if row.get("is_fatal") is True and type(row.get("error_code")) is int})


def flag(codes):
    """True when a member's fatal error codes are not empty, False when empty, None when its record was not read."""
    return None if codes is None else bool(codes)


def holding(events):
    """The partitions a member holds after its partition_event rows in order: an assigned row replaces the holding (C06 C1 is eager), a
    revoked or lost row removes its partitions."""
    held = set()
    for row in sorted(events, key=lambda item: item["row_sequence"]):
        if row.get("event") == "assigned":
            held = set(row.get("partitions") or [])
        elif row.get("event") in ("revoked", "lost"):
            held -= set(row.get("partitions") or [])
    return held


def survivor_holds(fenced, members):
    """The survivor's holding at the final read equals the first instance's readiness partitions; None unless exactly one instance was fenced."""
    if fenced not in ("first", "second"):
        return None
    survivor = members.get("overlap" if fenced == "first" else "first")
    first = members.get("first") or {}
    ready = first.get("readiness_row")
    if (survivor is None or survivor.get("partition_events") is None or survivor.get("rows_truncated") is not False
            or not isinstance(ready, dict) or not isinstance(ready.get("partitions"), list)):
        return None
    return holding(survivor["partition_events"]) == set(ready["partitions"])


def classify(trial):
    """The labels of plan c14-fencing-smoke section 3.5, from the trial's members, member_count, overlap_applied_at, observation and pre_overlap_check.

    They decide nothing. A member is None when it was never seen; one whose registration was not read has the registration fields null.
    This is new code, not the verifier; its unit tests cover it.
    """
    members = trial.get("members") or {}
    first, witness, overlap = members.get("first"), members.get("witness"), members.get("overlap")
    observation = trial.get("observation") or {}
    present = [member for member in (first, witness, overlap) if member is not None]
    labels = dict.fromkeys(("new_pod", "fidelity", "kip345_notices", "first_fatal", "overlap_fatal", "overlap_assigned", "witness_rebalanced",
                            "survivor_holds_first_partitions", "overlap_to_first_fatal_seen_seconds"))
    if first is not None and overlap is not None:
        pairs = ((first.get("pod"), overlap.get("pod")), (first.get("pod_uid"), overlap.get("pod_uid")))
        labels["new_pod"] = None if any(value is None for pair in pairs for value in pair) else all(a != b for a, b in pairs)
    if len(present) == 3:
        if not any(all(member.get(key) is None for key in ("pod", "pod_uid", "node", "registered_utc", "group_instance_id", "session_timeout_ms",
                                                            "debug")) for member in present):
            found = [(member.get("group_instance_id"), member.get("session_timeout_ms"), member.get("debug")) for member in (first, witness, overlap)]
            labels["fidelity"] = found[0] == SUBJECT_IDENTITY and found[1] == WITNESS_IDENTITY and found[2] == SUBJECT_IDENTITY
        counts = [member.get("kip345_notices") for member in present]
        labels["kip345_notices"] = sum(counts) if all(type(count) is int for count in counts) else None
    if first is not None:
        labels["first_fatal"] = flag(first.get("fatal_error_codes"))
    if overlap is not None:
        labels["overlap_fatal"] = flag(overlap.get("fatal_error_codes"))
        if overlap.get("partition_events") is not None:
            labels["overlap_assigned"] = any(row.get("event") == "assigned" for row in overlap["partition_events"])
    if witness is not None and witness.get("partition_events") is not None and isinstance(witness.get("readiness_row"), dict):
        ready = witness["readiness_row"].get("row_sequence")
        if type(ready) is int:
            labels["witness_rebalanced"] = any(type(row.get("row_sequence")) is int and row["row_sequence"] > ready
                                               for row in witness["partition_events"])
    seen = [parse_time(observation.get(key)) for key in ("first_fatal_seen_at", "overlap_fatal_seen_at")]
    seen, applied = [moment for moment in seen if moment is not None], parse_time(trial.get("overlap_applied_at"))
    if seen and applied is not None:
        labels["overlap_to_first_fatal_seen_seconds"] = round((min(seen) - applied).total_seconds(), 1)
    labels["fenced"] = fenced_label(trial, labels)
    labels["survivor_holds_first_partitions"] = survivor_holds(labels["fenced"], members)
    return labels


def fenced_label(trial, labels):
    """The first rule that matches, of plan section 3.5."""
    observation = trial.get("observation") or {}
    if (labels["fidelity"] is not True or trial.get("member_count") != 3 or labels["new_pod"] is not True
            or labels["kip345_notices"] != 0 or trial.get("pre_overlap_check") != "passed"):
        return "undetermined"
    first, overlap = labels["first_fatal"], labels["overlap_fatal"]
    if first is True and overlap is True:
        return "both"
    if first is True and overlap is False:
        return "first"
    if overlap is True and first is False:
        return "second"
    if (first is False and overlap is False and observation.get("end_reason") == "cap" and observation.get("first_running_at_end") is True
            and observation.get("overlap_running_at_end") is True):
        return "neither"
    return "undetermined"


def exit_status(trials):
    """1 when any trial is not observed or undetermined; first, second, both and neither are findings, not failures."""
    return int(any(trial["outcome"] != "observed" or trial["fenced"] == "undetermined" for trial in trials))


def pod_summary(item):
    """One pod object of `kubectl get pods -o json` as the fields the smoke reads, or None when it lacks a name or UID."""
    metadata, status = item.get("metadata") or {}, item.get("status") or {}
    name, uid = metadata.get("name"), metadata.get("uid")
    if not isinstance(name, str) or not name or not isinstance(uid, str) or not uid:
        return None
    node = (item.get("spec") or {}).get("nodeName")
    container = {"state": None, "exit_code": None, "reason": None, "finished_at": None}
    for entry in status.get("containerStatuses") or []:
        if isinstance(entry, dict) and entry.get("name") == CONTAINER and isinstance(entry.get("state"), dict):
            for state in CONTAINER_STATES:
                if isinstance(entry["state"].get(state), dict):
                    container["state"] = state
                    if state == "terminated":
                        found = entry["state"]["terminated"]
                        container.update(exit_code=found.get("exitCode"), reason=found.get("reason"), finished_at=found.get("finishedAt"))
    return {"name": name, "uid": uid, "node": node if isinstance(node, str) else None, "phase": status.get("phase"),
            "deleting": bool(metadata.get("deletionTimestamp")), "container": container}


# -- the smoke ----------------------------------------------------------------------------------------------------------


class Smoke(c06.Smoke):
    """The C06 smoke's record reads, readiness poll and pod reads, with the sequence of plan c14-fencing-smoke section 3.3."""

    # -- commands ---------------------------------------------------------------------------------------------------

    def prepare(self):
        return self.p.prepare_shared("C06", "C1", "C1", "c14f", purpose="c14_fencing_smoke", run_kind="smoke")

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
            trial = self.not_attempted(number, phase, "safety_stop") if consumer.safety_stop() else self.trial(number, phase)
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
            block = state.get("c14_fencing_smoke")
            for trial in block.get("trials", []) if isinstance(block, dict) else []:
                if isinstance(trial, dict) and trial.get("trial") in TRIALS:
                    saved[trial["trial"]] = trial
            trials = [self.not_attempted(number, phase, "run_not_started") if saved.get(number) is None
                      else self.closed(clean(saved[number], TRIAL_SHAPE), number, phase) for number in TRIALS]
            access = state.get("consumer_storage_access") if saved else None  # no saved trial: plan 3.4 says null
            document = {"dialect": "c14_fencing_smoke", "schema_version": 1, "run_id": phase["run_id"], "source_commit": phase["source_commit"],
                        "scenario": "C06", "configuration": "C1", "subject_session_timeout_ms": SUBJECT_SESSION_TIMEOUT_MS,
                        "witness_session_timeout_ms": WITNESS_SESSION_TIMEOUT_MS, "bounds": BOUNDS,
                        "consumer_storage_access": clean(access, STORAGE_SHAPE) if isinstance(access, dict) else None, "trials": trials}
            directory = self.p.artifacts / "c14-fencing-smoke"
            directory.mkdir(mode=0o700, exist_ok=True)
            self.write(directory / "c14-fencing-smoke.json", json.dumps(document, sort_keys=True, indent=2, allow_nan=False) + "\n")
            return 0
        except (OSError, ValueError, KeyError, TypeError, UnicodeError, self.failure) as error:
            print("c14_fencing_smoke collect failed: " + type(error).__name__, flush=True)
            return 1

    def closed(self, trial, number, phase):
        """A saved trial for the evidence file: its number and jobs are this run's, and every enumerated value is one the plan allows."""
        trial["trial"] = number
        trial["subject_job"] = self.p.mode_job(phase, SUBJECT_MODE, number)
        trial["witness_job"] = self.p.mode_job(phase, WITNESS_MODE, number)
        trial["overlap_job"] = self.p.mode_job(phase, OVERLAP_MODE, number)
        if trial["outcome"] not in ("observed", "not_attempted"):
            trial["outcome"], trial["reason"] = "not_attempted", "run_not_started"
        if trial["reason"] not in REASONS:
            trial["reason"] = None if trial["outcome"] == "observed" else "run_not_started"
        if trial["outcome"] == "observed":
            trial["reason"] = None
        trial["fenced"] = trial["fenced"] if trial["fenced"] in FENCED else None
        trial["pre_overlap_check"] = trial["pre_overlap_check"] if trial["pre_overlap_check"] in PRE_OVERLAP_CHECKS else None
        if isinstance(trial["observation"], dict) and trial["observation"]["end_reason"] not in END_REASONS:
            trial["observation"]["end_reason"] = None
        for member in trial["members"].values():
            if member is not None:
                member["partition_events"] = member["partition_events"][:ROW_LIMIT]
                member["consumer_errors"] = member["consumer_errors"][:ROW_LIMIT]
                if member["container"] is not None and member["container"]["state"] not in CONTAINER_STATES:
                    member["container"]["state"] = None
        return trial

    # -- records ----------------------------------------------------------------------------------------------------

    def save_trial(self, trial):
        state = self.p.state()
        block = state.setdefault("c14_fencing_smoke", {"trials": []})
        block["trials"] = [saved for saved in block["trials"] if saved["trial"] != trial["trial"]] + [trial]
        self.p.save_state(state)

    @staticmethod
    def new_trial(number, subject_job, witness_job, overlap_job):
        """A trial with every key of the evidence file: null where no step ran, and the three keys of members, each null."""
        trial = dict.fromkeys(TRIAL_SHAPE)
        trial.update(trial=number, outcome="not_attempted", subject_job=subject_job, witness_job=witness_job, overlap_job=overlap_job,
                     members={"first": None, "witness": None, "overlap": None})
        return trial

    def not_attempted(self, number, phase, reason):
        trial = self.new_trial(number, *(self.p.mode_job(phase, mode, number) for mode in (SUBJECT_MODE, WITNESS_MODE, OVERLAP_MODE)))
        trial["reason"] = reason
        return trial

    @staticmethod
    def blank_member(**fields):
        """A member object with every key of the evidence file: null, or empty for the lists, where nothing was recorded."""
        member = dict.fromkeys(MEMBER_SHAPE)
        member.update(partition_events=[], consumer_errors=[], fatal_error_codes=[], log_read=False)
        member.update(fields)
        return member

    # -- one trial --------------------------------------------------------------------------------------------------

    def trial(self, number, phase):
        """Run steps 1 to 9 of plan c14-fencing-smoke 3.3. Every Job the trial may have created is deleted and confirmed on every path out."""
        jobs = [self.p.mode_job(phase, mode, number) for mode in (SUBJECT_MODE, WITNESS_MODE, OVERLAP_MODE)]
        context = types.SimpleNamespace(
            number=number, trial=self.new_trial(number, *jobs), subject_job=jobs[0], witness_job=jobs[1], overlap_job=jobs[2],
            prefix=f"{phase['run_id']}/{phase['phase'].upper()}/r{number}/consumer/", pending=[], subject_apply_started=None,
            witness_apply_started=None, ready_at=None, subject_dir=None, witness_dir=None, subject_ready=None, witness_ready=None, pods=None,
            overlap_applied=None, overlap_dir=None)
        try:
            for stage in (self.start_members, self.await_readiness, self.read_pods, self.quiet_check, self.first_running, self.start_overlap):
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
            for job in (context.overlap_job, context.subject_job, context.witness_job):  # step 9: overlap, subject, witness
                if job in context.pending:
                    self.consumer().delete_check_job(job)

    def save_partial(self, context):
        """Keep what steps 2 and 3 recorded for the two members, so a trial that stops before the final read still holds it."""
        if context.subject_ready is None and context.witness_ready is None:
            return
        members = {"overlap": None}
        for role, key, ready in (("subject", "first", context.subject_ready), ("witness", "witness", context.witness_ready)):
            pod = (context.pods or {}).get(role) or {}
            members[key] = None if ready is None else self.blank_member(readiness_row=ready, pod=pod.get("name"), pod_uid=pod.get("uid"),
                                                                       node=pod.get("node"))
        context.trial["members"] = {"first": members["first"], "witness": members["witness"], "overlap": None}

    def start_members(self, context):
        """Step 1: render and apply the subject Job, then the witness Job. A failed apply may still have created the Job."""
        for mode, job in ((SUBJECT_MODE, context.subject_job), (WITNESS_MODE, context.witness_job)):
            if self.p.render(mode, context.number) is None:
                return "render_failed"
            context.pending.append(job)
            if mode == SUBJECT_MODE:
                context.subject_apply_started = self.monotonic()
            else:
                context.witness_apply_started = self.monotonic()
            if self.apply(job):
                return "apply_failed"
        return None

    def quiet_check(self, context):
        """Step 4: wait 30 s after readiness, poll once, and stop if either member has a partition event after its readiness row.

        Otherwise record what the poll's read reported in pre_overlap_check: passed, or its failure (list_failed, download_failed or
        row_invalid). A failed read is not retried and does not stop the trial, but it leaves the rebalance test unanswered for the rows it
        did not read, so classify makes the trial's fenced label undetermined (plan c14-fencing-smoke revision 3, 3D.1).
        """
        wait = context.ready_at + DELAY_AFTER_READY_SECONDS - self.monotonic()
        if wait > 0:
            self.sleep(wait)
        failure, members = self.read_record(context.prefix, f"{context.subject_job}-pre")
        for directory, ready in ((context.subject_dir, context.subject_ready), (context.witness_dir, context.witness_ready)):
            if any(row["row_sequence"] > ready["row_sequence"] for row in (members.get(directory) or {}).get("events") or []):
                context.trial["pre_overlap_check"] = "rebalanced"
                return "rebalanced_before_overlap"
        context.trial["pre_overlap_check"] = failure if failure is not None else "passed"
        return None

    def read_pods_of(self, job):
        """The pods of a Job as pod_summary dicts, or None when the read failed or its output does not parse."""
        path = self.p.private / f"{job}-pods.json"
        if self.p.run(["kubectl", "get", "pods", "-n", "parchwell", "-l", f"job-name={job}", "-o", "json", "--request-timeout=30s"], 30,
                      output=path, maximum=4 * MIB):
            return None
        try:
            items = self.consumer().strict_json(path.read_bytes())["items"]
            summaries = [pod_summary(item) for item in items]
        except Exception:  # a malformed pod list is a failed read, not a crash
            return None
        return None if not isinstance(items, list) or any(summary is None for summary in summaries) else summaries

    def first_running(self, context):
        """Step 5: the first subject's pod is Running, its container is running and it has no deletion timestamp (ADR-022 Amendment 2 "Invalid run")."""
        pods = self.read_pods_of(context.subject_job)
        first = None if not pods else next((pod for pod in pods if pod["uid"] == context.pods["subject"]["uid"]), None)
        if first is None or first["phase"] != "Running" or first["container"]["state"] != "running" or first["deleting"]:
            return "first_not_running"
        return None

    def start_overlap(self, context):
        """Step 6: render the overlap Job (mode consumer-overlap) and apply it while the first subject runs."""
        if self.p.render(OVERLAP_MODE, context.number) is None:
            return "overlap_render_failed"
        context.pending.append(context.overlap_job)
        code = self.apply(context.overlap_job)
        context.overlap_applied = self.monotonic()
        if code:
            return "overlap_apply_failed"
        context.trial["overlap_applied_at"] = stamp(self.utcnow())
        return None

    # -- step 7 -------------------------------------------------------------------------------------------------------

    def observe(self, context):
        """Step 7: poll every 5 s until settled, cap or deadline, and record the first sightings."""
        observation = context.trial["observation"] = dict.fromkeys(TRIAL_SHAPE["observation"])
        observation["polls"] = 0
        deadline = context.subject_apply_started + DEADLINE_AFTER_SUBJECT_APPLY_SECONDS
        cap = context.overlap_applied + OBSERVATION_CAP_SECONDS
        earliest = None  # the monotonic time of the first sighting of a fatal row or an end
        while True:
            _, members = self.read_record(context.prefix, f"{context.overlap_job}-observe")
            first_pods, overlap_pods = self.read_pods_of(context.subject_job), self.read_pods_of(context.overlap_job)
            at, now = self.utcnow(), self.monotonic()
            observation["polls"] += 1
            context.overlap_dir = self.overlap_directory(context, members) or context.overlap_dir
            first, witness, overlap = (members.get(name) for name in (context.subject_dir, context.witness_dir, context.overlap_dir))
            first_pod = None if not first_pods else next((pod for pod in first_pods if pod["uid"] == context.pods["subject"]["uid"]), None)
            overlap_pod = overlap_pods[0] if overlap_pods else None
            sightings = (
                ("overlap_registered_seen_at", overlap is not None),
                ("overlap_assigned_seen_at", overlap is not None and any(row["event"] == "assigned" for row in overlap["events"] or [])),
                ("first_fatal_seen_at", first is not None and bool(fatal_codes(first["errors"]))),
                ("overlap_fatal_seen_at", overlap is not None and bool(fatal_codes(overlap["errors"]))),
                ("first_ended_seen_at", first_pod is not None and first_pod["container"]["state"] == "terminated"),
                ("overlap_ended_seen_at", overlap_pod is not None and overlap_pod["container"]["state"] == "terminated"),
                ("witness_event_seen_at", witness is not None
                 and any(row["row_sequence"] > context.witness_ready["row_sequence"] for row in witness["events"] or [])))
            for key, seen in sightings:
                if seen and observation[key] is None:
                    observation[key] = stamp(at)
                    if earliest is None and key in ("first_fatal_seen_at", "overlap_fatal_seen_at", "first_ended_seen_at", "overlap_ended_seen_at"):
                        earliest = now
            observation["first_running_at_end"] = first_pod is not None and first_pod["container"]["state"] == "running"
            observation["overlap_running_at_end"] = overlap_pod is not None and overlap_pod["container"]["state"] == "running"
            if earliest is not None and now - earliest >= SETTLE_SECONDS:
                reason = "settled"
            elif now >= cap:
                reason = "cap"
            elif now >= deadline:
                reason = "deadline"
            else:
                reason = None
            if reason is not None:
                observation["end_reason"], observation["ended_at"] = reason, stamp(at)
                return
            # Sleep at most one poll interval, and not past the next time an end condition can become true.
            due = [cap, deadline] + ([earliest + SETTLE_SECONDS] if earliest is not None else [])
            self.sleep(min(POLL_INTERVAL_SECONDS, min(due) - now))

    def overlap_directory(self, context, members):
        """The member whose prefix starts with the overlap Job name plus a dash, or None."""
        found = [name for name in sorted(members) if name.startswith(context.overlap_job + "-")]
        return found[0] if found else None

    # -- step 8 -------------------------------------------------------------------------------------------------------

    def final_read(self, context):
        """Step 8: read the three members, their pods and their logs while every pod still exists, then label the trial."""
        trial = context.trial
        failure, members = self.read_record(context.prefix, f"{context.overlap_job}-final")
        trial["member_count"] = None if failure == "list_failed" else len(members)
        overlap_dir = self.overlap_directory(context, members) or context.overlap_dir
        if failure == "list_failed":
            # The listing failed, so no member's records or registration can be read. Keep what the earlier steps recorded, and still read
            # the pods and the logs, because the Job names are known.
            first, witness = (None if member is None else self.blank_member(**{key: value for key, value in member.items() if key in MEMBER_SHAPE})
                              for member in (trial["members"]["first"], trial["members"]["witness"]))
            overlap = None if overlap_dir is None else self.blank_member()
            for member in (first, witness, overlap):
                if member is not None:
                    member.update(partition_events=None, consumer_errors=None, rows_truncated=None, fatal_error_codes=None)
        else:
            first = self.member(context, members, context.subject_dir, context.subject_ready)
            witness = self.member(context, members, context.witness_dir, context.witness_ready)
            overlap = self.member(context, members, overlap_dir, None)
        for member, job in ((first, context.subject_job), (witness, context.witness_job), (overlap, context.overlap_job)):
            if member is not None:
                member.update(self.pod_fields(job))
                member.update(self.log_fields(job))
        trial["members"] = {"first": first, "witness": witness, "overlap": overlap}
        trial.update(classify(trial))

    def pod_fields(self, job):
        """The container fields of a member from its Job's pod, read while it still exists."""
        pods = self.read_pods_of(job)
        return {"container": dict(pods[0]["container"]) if pods else {"state": None, "exit_code": None, "reason": None, "finished_at": None}}

    def log_fields(self, job):
        """Read one Job's log into a private file and return its log fields: whether it was read, whether it was cut, and its KIP-345 notices."""
        path = self.p.private / f"{job}-final.log"
        code = self.p.run(["kubectl", "logs", f"job/{job}", "-n", "parchwell", "--request-timeout=30s"], 60, output=path, maximum=LOG_BYTE_LIMIT)
        result = {"log_read": False, "log_truncated": None, "kip345_notices": None}
        if code:
            return result
        try:
            size = path.stat().st_size
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return result
        result.update(log_read=True, log_truncated=size >= LOG_BYTE_LIMIT, kip345_notices=scan_log(text)[0])
        return result

    def member(self, context, members, directory, readiness_row):
        """One member object of the evidence file from its registration and records, or None when the member was never seen.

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

        events, errors = info["events"], info["errors"]
        return self.blank_member(
            pod=text(registration.get("pod_name")), pod_uid=text(registration.get("pod_uid")), node=text(registration.get("node_name")),
            registered_utc=text(registration.get("registered_utc")), group_instance_id=text(settings.get("group.instance.id")),
            session_timeout_ms=text(settings.get("session.timeout.ms")), debug=text(settings.get("debug")), readiness_row=readiness_row,
            partition_events=events, consumer_errors=errors,
            rows_truncated=None if events is None or errors is None else len(events) > ROW_LIMIT or len(errors) > ROW_LIMIT,
            fatal_error_codes=fatal_codes(errors))
