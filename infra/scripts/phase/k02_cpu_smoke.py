"""The K02 CPU smoke: run a subject and a witness at four subject CPU limits under the C-series load, and record what the cgroup shows.

Each trial applies a subject Job with the trial's CPU limit and a witness Job on the chart's resources (scenario K02, configuration C0),
waits until both hold disjoint assignments, runs the load generator once, waits for both members to end, and reads each member's
registration marker, resource rows, processed rows, partition events, consumer errors, completion receipt and pod status. It changes
no worker, scenario or verifier, judges nothing and publishes no result. The sequence, the bounds and the evidence file are set by plan
k02-cpu-smoke (issue 922, revisions 2 and 3), sections 3B.2 to 3B.5 and R3.4; docs/operations/k02-cpu-smoke.md describes the evidence.
The workflow alone creates and deletes every Job and pod (ADR-020).

The module extends the C06 static smoke (c06_static_smoke.py) and reuses its readiness condition, pod reads and clock unchanged. It
replaces the record read, because this smoke also reads the resource and processed rows, and the readiness poll, whose cap is 300 s here.
"""
import importlib.util
import json
import math
import re
import sys
import types
from datetime import timedelta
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
CONTAINER, MIB, ROW_LIMIT = c06.CONTAINER, c06.MIB, c06.ROW_LIMIT
stamp, parse_time, clean = c06.stamp, c06.parse_time, c06.clean
STORAGE_SHAPE = c06.STORAGE_SHAPE

TRIALS = (1, 2, 3, 4)
# Subject CPU limits in millicores, one per trial (plan k02-cpu-smoke Q2: 1500 is the chart's limit, the K02 C0 baseline).
LIMITS = {1: 1500, 2: 400, 3: 200, 4: 100}
SUBJECT_MODE = "consumer-subject"
WITNESS_MODE = "consumer-witness"
LOADGEN_MODE = "loadgen"
LOADGEN_CONTAINER = "loadgen"
LIFECYCLE = "infra/scripts/lifecycle/lifecycle.sh"
# Policy values of plan k02-cpu-smoke 3B.3, not measurements. The readiness cap is longer than the C06 and C14 smokes' 120 s because a
# .NET start under a 100 millicore limit may be slow (inference; no start time under a limit is measured).
READINESS_CAP_SECONDS = 300
POLL_INTERVAL_SECONDS = 5
MEMBER_END_CAP_SECONDS = 900
FINAL_READ_CAP_SECONDS = 300
TRIAL_WORST_CASE_SECONDS = 4410
RUN_BUDGET_SECONDS = 16200
WAIT_MARGIN_SECONDS = 90  # the margin phase.py run_mode and consumer_repeat.py WAIT_MARGIN_SECONDS add to a Job wait
COLLECT_SECONDS = 210  # consumer_repeat.py COLLECT_SECONDS
PARTITIONS = c06.PARTITIONS
STORAGE_NOT_READY = "consumer_storage_access_not_ready"
REASONS = ("run_not_started", STORAGE_NOT_READY, "safety_stop", "run_budget_exhausted", "render_failed", "apply_failed",
           "readiness_not_observed", "pod_not_running")
LOADGEN_OUTCOMES = ("complete", "failed", "unknown", "render_failed", "apply_failed", "collect_error", "not_attempted")
RECORD_READS = ("list_failed", "download_failed", "row_invalid")
# The values of c06.Smoke.readiness_condition and of this module's read_record, each counted per poll in the readiness record.
CONDITIONS = ("ready", "list_failed", "download_failed", "row_invalid", "member_count", "not_assigned", "overlap", "coverage")
JOB_ENDS = ("complete", "failed", "unknown")
CONTAINER_STATES = ("running", "terminated", "waiting")
REGISTRATION_KEYS = ("cgroup_v2", "cpu_max", "memory_max", "processor_count", "thread_pool_min_worker_threads", "thread_pool_max_worker_threads")
COUNTER_KEYS = ("usage_usec", "nr_periods", "nr_throttled", "throttled_usec")
KINDS = ("partition_event", "consumer_error", "resource", "processed")

# Closed shapes of the evidence file (plan section 3B.4). None is a leaf; a dict is a closed object; a list holds one shape.
RESOURCE_ROW_SHAPE = {"event_utc": None, **dict.fromkeys(COUNTER_KEYS)}
MEMBER_SHAPE = {
    "pod": None, "pod_uid": None, "node": None, "registration": dict.fromkeys(REGISTRATION_KEYS), "record_read": None,
    "resource": {"rows": None, "first": RESOURCE_ROW_SHAPE, "last": RESOURCE_ROW_SHAPE},
    "processed": {"rows": None, "duration_microseconds_min": None, "duration_microseconds_max": None},
    "partition_events": {"assigned": None, "revoked": None, "lost": None},
    "consumer_errors": {"rows": None, "fatal_rows": None, "codes": [None]},
    "completion_receipt": None, "job_end": None, "container": {"state": None, "reason": None, "exit_code": None},
    "pod_phase": None, "pod_reason": None}
TRIAL_SHAPE = {
    "trial": None, "subject_cpu_limit_millicores": None, "outcome": None, "reason": None, "subject_job": None, "witness_job": None,
    "readiness": {"outcome": None, "polls": None, "elapsed_seconds": None, "last_condition": None, "condition_counts": dict.fromkeys(CONDITIONS)},
    "loadgen": {"outcome": None, "started_at": None, "finished_at": None},
    "members": {"subject": MEMBER_SHAPE, "witness": MEMBER_SHAPE}}
BOUNDS = {"trials": len(TRIALS), "limits_millicores": [LIMITS[number] for number in TRIALS], "readiness_cap_seconds": READINESS_CAP_SECONDS,
          "poll_interval_seconds": POLL_INTERVAL_SECONDS, "member_end_cap_seconds": MEMBER_END_CAP_SECONDS,
          "final_read_cap_seconds": FINAL_READ_CAP_SECONDS, "trial_worst_case_seconds": TRIAL_WORST_CASE_SECONDS,
          "run_budget_seconds": RUN_BUDGET_SECONDS, "row_limit": ROW_LIMIT}


# -- pure helpers -------------------------------------------------------------------------------------------------------


def exit_status(trials):
    """1 when any trial is not observed. Throttling, partition loss and consumer errors are findings, not failures (plan 3B.5)."""
    return int(any(trial["outcome"] != "observed" for trial in trials))


def parse_rows(content, strict_json, found):
    """Append the rows of one record blob to the lists of `found`, in blob order, each cut to the keys the evidence keeps.

    `found` has the lists events, errors, resource and processed. Rows before a bad row stay appended. Raises ValueError for a row that is
    not valid JSON, lacks a row_sequence, or is a partition_event, consumer_error, resource or processed row without the fields the
    evidence reads or with a value of the wrong type. Rows of another kind are ignored.
    """
    try:
        for line in content.split(b"\n"):
            if not line:
                continue
            row = strict_json(line)
            if not isinstance(row, dict):
                raise ValueError("row")
            kind = row.get("kind")
            if kind not in KINDS:
                continue
            sequence = row.get("row_sequence")
            if type(sequence) is not int:
                raise ValueError("row_sequence")
            if kind == "partition_event":
                partitions = row.get("partitions")
                if not isinstance(row.get("event"), str) or not isinstance(partitions, list) or not all(type(item) is int for item in partitions):
                    raise ValueError("partition_event")
                found["events"].append({"row_sequence": sequence, "event": row["event"], "partitions": partitions, "event_utc": row.get("event_utc")})
            elif kind == "consumer_error":
                found["errors"].append({"row_sequence": sequence, "source": row.get("source"), "error_code": row.get("error_code"),
                                        "is_fatal": row.get("is_fatal"), "event_utc": row.get("event_utc")})
            elif kind == "resource":
                if not isinstance(row.get("event_utc"), str) or any(key not in row or not (row[key] is None or type(row[key]) is int)
                                                                   for key in COUNTER_KEYS):
                    raise ValueError("resource")
                found["resource"].append({"row_sequence": sequence, "event_utc": row["event_utc"], **{key: row[key] for key in COUNTER_KEYS}})
            else:
                started, ended = parse_time(row.get("processing_started_utc")), parse_time(row.get("processing_ended_utc"))
                if started is None or ended is None:
                    raise ValueError("processed")
                found["processed"].append({"row_sequence": sequence, "microseconds": (ended - started) // timedelta(microseconds=1)})
    except ValueError:
        raise
    except Exception as error:  # invalid JSON, duplicate keys, bad UTF-8: phase.strict_json raises phase.Failure, which this module cannot import
        raise ValueError("row") from error


def registration_fields(registration):
    """The six K02 registration keys of a registration.json object, or None when it was not read or lacks one of them."""
    if not isinstance(registration, dict) or any(key not in registration for key in REGISTRATION_KEYS):
        return None
    return clean({key: registration[key] for key in REGISTRATION_KEYS}, dict.fromkeys(REGISTRATION_KEYS))


def record_fields(info):
    """The row-derived keys of a member object from one member's record read (`info` of read_record), or their empty values for None."""
    events, errors, resource, processed = (info[key] if info is not None else [] for key in ("events", "errors", "resource", "processed"))
    resource = sorted(resource, key=lambda row: row["row_sequence"])
    durations = [row["microseconds"] for row in processed]

    def kept(row):
        return None if row is None else {key: row[key] for key in RESOURCE_ROW_SHAPE}

    codes = sorted({row["error_code"] for row in errors if type(row.get("error_code")) is int})
    return {
        "resource": {"rows": len(resource), "first": kept(resource[0] if resource else None), "last": kept(resource[-1] if resource else None)},
        "processed": {"rows": len(processed), "duration_microseconds_min": min(durations) if durations else None,
                      "duration_microseconds_max": max(durations) if durations else None},
        "partition_events": {name: sum(1 for row in events if row["event"] == name) for name in ("assigned", "revoked", "lost")},
        "consumer_errors": {"rows": len(errors), "fatal_rows": sum(1 for row in errors if row.get("is_fatal") is True), "codes": codes[:ROW_LIMIT]},
        "completion_receipt": bool(info is not None and info["completion"])}


def container_fields(pod, name):
    """{state, reason, exit_code} of the named container in one pod object of `kubectl get pods -o json`, or None when it has no status."""
    for entry in (pod.get("status") or {}).get("containerStatuses") or [] if isinstance(pod, dict) else []:
        if isinstance(entry, dict) and entry.get("name") == name:
            found = {"state": None, "reason": None, "exit_code": None}
            state = entry.get("state")
            for kind in CONTAINER_STATES:
                if isinstance(state, dict) and isinstance(state.get(kind), dict):
                    detail = state[kind]
                    found.update(state=kind, reason=detail.get("reason"), exit_code=detail.get("exitCode") if kind == "terminated" else None)
                    break
            return found
    return None


# -- the smoke ----------------------------------------------------------------------------------------------------------


class Smoke(c06.Smoke):
    """The C06 smoke's readiness condition, pod reads and clock, with the sequence of plan k02-cpu-smoke section 3B.3."""

    # -- commands ---------------------------------------------------------------------------------------------------

    def prepare(self):
        return self.p.prepare_shared("K02", "C0", "C0", "k02s", purpose="k02_cpu_smoke", run_kind="smoke")

    def run(self):
        started = self.monotonic()
        consumer = self.consumer()
        phase = self.p.read("phase.json")
        if not consumer.storage_access():
            reason = "safety_stop" if consumer.safety_stop() else STORAGE_NOT_READY
            trials = [self.not_attempted(number, phase, reason) for number in TRIALS]
            for trial in trials:
                self.save_trial(trial)
            return exit_status(trials)
        trials, exhausted = [], False
        for number in TRIALS:
            if consumer.safety_stop():
                trial = self.not_attempted(number, phase, "safety_stop")
            else:
                exhausted = exhausted or self.monotonic() - started + TRIAL_WORST_CASE_SECONDS > RUN_BUDGET_SECONDS
                trial = self.not_attempted(number, phase, "run_budget_exhausted") if exhausted else self.trial(number, phase)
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
            block = state.get("k02_cpu_smoke")
            for trial in block.get("trials", []) if isinstance(block, dict) else []:
                if isinstance(trial, dict) and trial.get("trial") in TRIALS:
                    saved[trial["trial"]] = trial
            trials = [self.not_attempted(number, phase, "run_not_started") if saved.get(number) is None
                      else self.closed(clean(saved[number], TRIAL_SHAPE), number, phase) for number in TRIALS]
            access = state.get("consumer_storage_access") if saved else None  # no saved trial: plan 3B.4 says null
            document = {"dialect": "k02_cpu_smoke", "schema_version": 1, "run_id": phase["run_id"], "source_commit": phase["source_commit"],
                        "scenario": "K02", "configuration": "C0", "bounds": BOUNDS,
                        "consumer_storage_access": clean(access, STORAGE_SHAPE) if isinstance(access, dict) else None, "trials": trials}
            directory = self.p.artifacts / "k02-cpu-smoke"
            directory.mkdir(mode=0o700, exist_ok=True)
            self.write(directory / "k02-cpu-smoke.json", json.dumps(document, sort_keys=True, indent=2, allow_nan=False) + "\n")
            return 0
        except (OSError, ValueError, KeyError, TypeError, UnicodeError, self.failure) as error:
            print("k02_cpu_smoke collect failed: " + type(error).__name__, flush=True)
            return 1

    def closed(self, trial, number, phase):
        """A saved trial for the evidence file: its number, limit and jobs are this run's, and every enumerated value is one the plan allows."""
        trial["trial"], trial["subject_cpu_limit_millicores"] = number, LIMITS[number]
        trial["subject_job"] = self.p.mode_job(phase, SUBJECT_MODE, number)
        trial["witness_job"] = self.p.mode_job(phase, WITNESS_MODE, number)
        if trial["outcome"] not in ("observed", "not_attempted"):
            trial["outcome"], trial["reason"] = "not_attempted", "run_not_started"
        if trial["reason"] not in REASONS:
            trial["reason"] = None if trial["outcome"] == "observed" else "run_not_started"
        if trial["outcome"] == "observed":
            trial["reason"] = None
        if isinstance(trial["loadgen"], dict) and trial["loadgen"]["outcome"] not in LOADGEN_OUTCOMES:
            trial["loadgen"]["outcome"] = None
        if not isinstance(trial["members"], dict):
            trial["members"] = {"subject": None, "witness": None}
        for member in trial["members"].values():
            if member is None:
                continue
            if member["record_read"] not in RECORD_READS:
                member["record_read"] = None
            if member["job_end"] not in JOB_ENDS:
                member["job_end"] = None
            if isinstance(member["container"], dict) and member["container"]["state"] not in CONTAINER_STATES:
                member["container"]["state"] = None
            if isinstance(member["consumer_errors"], dict):
                member["consumer_errors"]["codes"] = member["consumer_errors"]["codes"][:ROW_LIMIT]
        return trial

    # -- records ----------------------------------------------------------------------------------------------------

    def save_trial(self, trial):
        state = self.p.state()
        block = state.setdefault("k02_cpu_smoke", {"trials": []})
        block["trials"] = [saved for saved in block["trials"] if saved["trial"] != trial["trial"]] + [trial]
        self.p.save_state(state)

    @staticmethod
    def new_trial(number, subject_job, witness_job):
        """A trial with every key of the evidence file: null where no step ran, and the two keys of members, each null."""
        trial = dict.fromkeys(TRIAL_SHAPE)
        trial.update(trial=number, subject_cpu_limit_millicores=LIMITS[number], outcome="not_attempted", subject_job=subject_job,
                     witness_job=witness_job, members={"subject": None, "witness": None})
        return trial

    def not_attempted(self, number, phase, reason):
        trial = self.new_trial(number, self.p.mode_job(phase, SUBJECT_MODE, number), self.p.mode_job(phase, WITNESS_MODE, number))
        trial["reason"] = reason
        return trial

    @staticmethod
    def blank_member(**fields):
        """A member object with every key of the evidence file, null where nothing was recorded."""
        member = dict.fromkeys(MEMBER_SHAPE)
        member.update(fields)
        return member

    # -- one trial --------------------------------------------------------------------------------------------------

    def trial(self, number, phase):
        """Run steps 1 to 7 of plan k02-cpu-smoke 3B.3. Every Job the trial may have created is deleted and confirmed on every path out."""
        subject_job, witness_job = (self.p.mode_job(phase, mode, number) for mode in (SUBJECT_MODE, WITNESS_MODE))
        context = types.SimpleNamespace(
            number=number, phase=phase, trial=self.new_trial(number, subject_job, witness_job), subject_job=subject_job,
            witness_job=witness_job, prefix=f"{phase['run_id']}/{phase['phase'].upper()}/r{number}/consumer/", pending=[],
            witness_apply_started=None, ready_at=None, subject_dir=None, witness_dir=None, subject_ready=None, witness_ready=None,
            pods=None, job_ends={})
        try:
            for stage in (self.start_members, self.await_readiness, self.read_pods):
                reason = stage(context)
                if reason is not None:
                    context.trial["reason"] = reason
                    return context.trial
            context.trial.update(outcome="observed", reason=None)
            self.load(context)
            self.member_ends(context)
            self.final_read(context)
            return context.trial
        finally:
            for job in (context.subject_job, context.witness_job):  # step 7: subject, then witness
                if job in context.pending:
                    self.consumer().delete_check_job(job)

    def start_members(self, context):
        """Step 1: render and apply the subject Job with the trial's CPU limit, then the witness Job. A failed apply may still have created the Job."""
        for mode, job in ((SUBJECT_MODE, context.subject_job), (WITNESS_MODE, context.witness_job)):
            rendered = (self.p.render(mode, context.number, subject_cpu_limit_millicores=LIMITS[context.number]) if mode == SUBJECT_MODE
                        else self.p.render(mode, context.number))
            if rendered is None:
                return "render_failed"
            context.pending.append(job)
            if mode == WITNESS_MODE:
                context.witness_apply_started = self.monotonic()
            if self.apply(job):
                return "apply_failed"
        return None

    def await_readiness(self, context):
        """Step 2: poll every 5 s, for at most 300 s after the witness apply began, until two disjoint assignments cover 0 to 31.

        No poll other than the first starts when Phase.run would refuse its list command for the deadline. The record counts each poll's
        condition, so a failed read is not hidden behind the last poll's condition.
        """
        record = context.trial["readiness"] = {"outcome": "not_observed", "polls": 0, "elapsed_seconds": None, "last_condition": "member_count",
                                               "condition_counts": dict.fromkeys(CONDITIONS, 0)}
        started = context.witness_apply_started
        previous = self.p.command_deadline
        self.p.command_deadline = started + READINESS_CAP_SECONDS
        try:
            while self.monotonic() - started < READINESS_CAP_SECONDS:
                if record["polls"] and math.floor(started + READINESS_CAP_SECONDS - self.monotonic() - c06.TERMINATION_RESERVE) <= 0:
                    break  # the condition under which Phase.run refuses a command for the deadline (phase.py)
                record["polls"] += 1
                record["last_condition"] = self.readiness_condition(context)
                if record["last_condition"] in record["condition_counts"]:
                    record["condition_counts"][record["last_condition"]] += 1
                if record["last_condition"] == "ready":
                    context.ready_at = self.monotonic()
                    break
                if started + READINESS_CAP_SECONDS - self.monotonic() <= c06.TERMINATION_RESERVE:
                    break  # Phase.run would refuse every further command, so stop instead of spinning until the cap
                self.sleep(POLL_INTERVAL_SECONDS)
        finally:
            self.p.command_deadline = previous
        record["elapsed_seconds"] = max(0, math.floor(self.monotonic() - started))
        record["outcome"] = "ready" if context.ready_at is not None else "not_observed"
        return None if context.ready_at is not None else "readiness_not_observed"

    def read_pods(self, context):
        """Step 3: each Job has exactly one Running pod. Records each pod's name, UID and node in its member object."""
        pods = {"subject": self.running_pod(context.subject_job), "witness": self.running_pod(context.witness_job)}
        context.trial["members"] = {role: None if pod is None else self.blank_member(pod=pod["name"], pod_uid=pod["uid"], node=pod["node"])
                                    for role, pod in pods.items()}
        if any(pod is None for pod in pods.values()):
            return "pod_not_running"
        context.pods = pods
        return None

    # -- steps 4 and 5 ------------------------------------------------------------------------------------------------

    def load(self, context):
        """Step 4: run the load generator once. Its outcome and the container's start and end are kept; an incomplete load ends nothing."""
        record = self.p.run_mode(LOADGEN_MODE, context.number)
        started, finished = self.loadgen_times(self.p.mode_job(context.phase, LOADGEN_MODE, context.number))
        context.trial["loadgen"] = {"outcome": record.get("outcome"), "started_at": started, "finished_at": finished}

    def loadgen_times(self, job):
        """The load generator container's terminated startedAt and finishedAt from the pods.json that collect-job wrote, each null when absent."""
        for pod in self.pod_objects(job):
            for entry in (pod.get("status") or {}).get("containerStatuses") or []:
                terminated = (entry.get("state") or {}).get("terminated") if isinstance(entry, dict) and entry.get("name") == LOADGEN_CONTAINER else None
                if isinstance(terminated, dict):
                    return tuple(terminated.get(key) if isinstance(terminated.get(key), str) else None for key in ("startedAt", "finishedAt"))
        return None, None

    def member_ends(self, context):
        """Step 5: wait for the subject's and then the witness's Job to end and collect each; each wait is asked for the seconds left of 900 s after the witness apply (wait-job adds its own margin)."""
        for role, job in (("subject", context.subject_job), ("witness", context.witness_job)):
            seconds = max(1, math.ceil(context.witness_apply_started + MEMBER_END_CAP_SECONDS - self.monotonic()))
            code = self.p.run(["bash", LIFECYCLE, "wait-job", job, str(seconds)], seconds + WAIT_MARGIN_SECONDS)
            context.job_ends[role] = "complete" if code == 0 else "failed" if code == 1 else "unknown"
            self.p.run(["bash", LIFECYCLE, "collect-job", job], COLLECT_SECONDS)

    # -- step 6 ---------------------------------------------------------------------------------------------------------

    def read_record(self, prefix, tag):
        """One read of the record prefix. Returns (failure, members); it never raises and never keeps blob contents.

        failure is None, list_failed, download_failed or row_invalid. members maps each member prefix that holds registration.json to
        {"completion": bool, "failure", "events", "errors", "resource", "processed"}; the four lists hold the rows read, in row order, and
        hold the rows before the failure when "failure" is set. The C06 smoke's read, with the resource and processed rows.
        """
        strict_json = self.consumer().strict_json
        account = self.p.blob_host().split(".")[0]
        listing = self.p.private / f"{tag}-list.json"
        args = ["az", "storage", "blob", "list", "--account-name", account, "--container-name", c06.RECORD_CONTAINER, "--prefix", prefix,
                "--auth-mode", "login", "--num-results", str(c06.LIST_LIMIT), "--only-show-errors", "-o", "json"]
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
            member = {"completion": f"{prefix}{directory}/completion.json" in listed[directory], "failure": None,
                      "events": [], "errors": [], "resource": [], "processed": []}
            for name in sorted(blob for blob in listed[directory] if re.fullmatch(re.escape(prefix) + c06.RECORD_BLOB, blob)):
                content = self.read_range(name, f"{tag}-record.jsonl", account)
                if content is None:
                    member["failure"] = "download_failed"
                    break
                try:
                    parse_rows(content, strict_json, member)
                except ValueError:
                    member["failure"] = "row_invalid"
                    break
            failure = failure or member["failure"]
            members[directory] = member
        return failure, members

    def read_range(self, name, tag, account):
        """The first L bytes of a record blob, where L is the length `show` reported, or None when the read fails; it never raises.

        A member appends a row every second, and every append changes the blob's ETag, so the ETag-checked read of Phase.download_blob
        failed most of the time. An append blob's existing bytes never change, so a range read of bytes 0 to L-1 holds the same rows
        however many are appended after the `show`. The range read is atomic only while it fits in one request of the storage SDK.
        """
        partial = self.p.private / f"{tag}.partial"
        properties = self.p.private / f"{tag}.properties.json"
        try:
            args = ["az", "storage", "blob", "show", "--account-name", account, "--container-name", c06.RECORD_CONTAINER, "--name", name,
                    "--auth-mode", "login", "--query", "properties", "--only-show-errors", "-o", "json"]
            if self.p.run(args, 60, output=properties, maximum=MIB):
                return None
            data = self.consumer().strict_json(properties.read_bytes())
            length = data["contentLength"]
            if type(length) is not int or not 0 <= length <= c06.RECORD_BLOB_MAXIMUM:
                return None
            if length == 0:
                return b""
            args = ["az", "storage", "blob", "download", "--account-name", account, "--container-name", c06.RECORD_CONTAINER, "--name", name,
                    "--file", str(partial), "--auth-mode", "login", "--start-range", "0", "--end-range", str(length - 1),
                    "--overwrite", "false", "--only-show-errors", "-o", "none"]
            if self.p.run(args, 60) or partial.stat().st_size != length:
                return None
            return partial.read_bytes()
        except (OSError, ValueError, KeyError, TypeError, UnicodeError, self.failure):
            return None
        finally:
            partial.unlink(missing_ok=True)
            properties.unlink(missing_ok=True)

    def read_object(self, name, tag):
        """One small JSON blob as an object, or None. It honours the command deadline, which the final read sets."""
        content = self.p.download_blob(name, self.p.private / f"{tag}.json", c06.SMALL_BLOB_MAXIMUM, self.p.command_deadline,
                                       container=c06.RECORD_CONTAINER, minimum=1)
        if content is None:
            return None
        try:
            found = self.consumer().strict_json(content)
        except Exception:
            return None
        return found if isinstance(found, dict) else None

    def pod_objects(self, job):
        """The pod objects of a Job from the pods.json that collect-job wrote, or an empty list when it is missing or malformed."""
        try:
            items = self.consumer().strict_json((self.p.artifacts / job / "pods.json").read_bytes())["items"]
        except Exception:  # a missing or malformed file is an absent pod status, not a crash
            return []
        return [item for item in items if isinstance(item, dict)] if isinstance(items, list) else []

    def member_pod(self, job, uid):
        """The pod object of a member's Job whose UID is the one read at step 3, or None."""
        return next((item for item in self.pod_objects(job) if (item.get("metadata") or {}).get("uid") == uid), None)

    def final_read(self, context):
        """Step 6: read both members' registration, records, completion receipt and pod status, within 300 s of its start."""
        trial = context.trial
        previous = self.p.command_deadline
        self.p.command_deadline = self.monotonic() + FINAL_READ_CAP_SECONDS
        try:
            failure, found = self.read_record(context.prefix, f"{context.subject_job}-final")
            registrations = {}
            for role, directory in (("subject", context.subject_dir), ("witness", context.witness_dir)):
                registrations[role] = (self.read_object(f"{context.prefix}{directory}/registration.json", f"{directory}-registration")
                                       if directory in found else None)
        finally:
            self.p.command_deadline = previous
        for role, directory, job in (("subject", context.subject_dir, context.subject_job), ("witness", context.witness_dir, context.witness_job)):
            member, info = trial["members"][role], found.get(directory)
            member.update(record_fields(info), registration=registration_fields(registrations[role]),
                          record_read=(failure if failure == "list_failed" else "list_failed" if info is None else info["failure"]),
                          job_end=context.job_ends.get(role))
            pod = self.member_pod(job, member["pod_uid"])
            status = (pod or {}).get("status")
            member.update(container=container_fields(pod, CONTAINER),
                          pod_phase=status.get("phase") if isinstance(status, dict) and isinstance(status.get("phase"), str) else None,
                          pod_reason=status.get("reason") if isinstance(status, dict) and isinstance(status.get("reason"), str) else None)
