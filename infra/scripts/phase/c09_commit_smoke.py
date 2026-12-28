"""The C09 offset commit smoke: two consumers commit after every message, and the smoke records how fast, and what the client sees.

Each of two trials applies a subject and a witness Job (scenario C09, configuration C1), waits until they hold disjoint assignments, runs
the load generator once, waits for both members to end, and reads each member's record and container log. The load goes to partitions 0
and 16 only, so each member commits on one partition. The smoke changes no worker, scenario or verifier, judges no run and publishes no
result. The sequence, the bounds and the evidence file are set by plan c09-commit-smoke (issue 1066, revision 2), section 3B; the commit
rate and throttle time rules are those of ADR-022 Amendment 4, "Commit rate", "What the client saw" and "Commit-statistics rows".
docs/operations/c09-commit-smoke.md describes the evidence. The workflow alone creates and deletes every Job and pod (ADR-020).

The module extends the K02 CPU smoke (k02_cpu_smoke.py) and reuses its trial steps, readiness poll, range read and clock unchanged. It
never patches the K02 module's globals.
"""
import importlib.util
import json
import re
import sys
from datetime import timedelta
from pathlib import Path


def load_k02():
    """The K02 smoke module, loaded by path as that module loads the C06 module, once per process."""
    module = sys.modules.get("parchwell_k02_cpu_smoke")
    if module is None:
        spec = importlib.util.spec_from_file_location("parchwell_k02_cpu_smoke", Path(__file__).with_name("k02_cpu_smoke.py"))
        module = importlib.util.module_from_spec(spec)
        sys.modules["parchwell_k02_cpu_smoke"] = module
        spec.loader.exec_module(module)
    return module


k02 = load_k02()
c06 = k02.c06
CONTAINER, ROW_LIMIT = k02.CONTAINER, k02.ROW_LIMIT
clean, parse_time = k02.clean, k02.parse_time
STORAGE_SHAPE = k02.STORAGE_SHAPE
SUBJECT_MODE, WITNESS_MODE = k02.SUBJECT_MODE, k02.WITNESS_MODE
# Two identical trials, so the second shows whether the first one's rate and commit times repeat (plan 3B.2).
TRIALS = (1, 2)
# Policy values of plan section 3B.3, the K02 module's values; not measurements.
READINESS_CAP_SECONDS = k02.READINESS_CAP_SECONDS
POLL_INTERVAL_SECONDS = k02.POLL_INTERVAL_SECONDS
MEMBER_END_CAP_SECONDS = k02.MEMBER_END_CAP_SECONDS
FINAL_READ_CAP_SECONDS = k02.FINAL_READ_CAP_SECONDS
TRIAL_WORST_CASE_SECONDS = k02.TRIAL_WORST_CASE_SECONDS
RUN_BUDGET_SECONDS = k02.RUN_BUDGET_SECONDS
REASONS = k02.REASONS
LOADGEN_OUTCOMES = k02.LOADGEN_OUTCOMES
RECORD_READS = k02.RECORD_READS
CONDITIONS = k02.CONDITIONS
JOB_ENDS = k02.JOB_ENDS
CONTAINER_STATES = k02.CONTAINER_STATES
STATE_KEY = "c09_commit_smoke"

# ADR-022 Amendment 4, "Commit rate". Microsoft's limit is 2 commit calls per second per partition, so 21 calls in 10 s exceed it. The
# interval is a policy value of the ADR, not a measurement.
CALLS_OVER_LIMIT = 21
INTERVAL = timedelta(seconds=10)
RATE_STATES = ("above_limit", "demand_above_limit", "not_reached")
NONE_RECORDED, UNAVAILABLE = "none_recorded", "unavailable"
OUTCOMES = ("returned", "partition_exception", "request_exception")
STATISTICS_VALUES = ("offset_commit_requests", "throttle_max_ms", "throttle_count")
# The highest OffsetCommit version librdkafka 2.16.0 can use (ADR-022 Amendment 4, "Context"; rdkafka_request.c).
CLIENT_MAXIMUM_VERSION = 9
# librdkafka prints one such line per API for each connection, after the handle's log name (plan 3B.4).
VERSION_LINE = re.compile(r"(\S+):\s+ApiKey OffsetCommit \(8\) Versions ([0-9]+)\.\.([0-9]+)")
COORDINATOR = re.compile(r"GroupCoordinator(/-?[0-9]+)?")
KINDS = ("partition_event", "consumer_error", "processed", "commit", "commit_statistics")

# Closed shapes of the evidence file (plan section 3B.5). None is a leaf; a dict is a closed object; a list holds one shape.
MEMBER_SHAPE = {
    "pod": None, "pod_uid": None, "node": None, "record_read": None,
    "processed": {"rows": None, "duration_microseconds_min": None, "duration_microseconds_max": None},
    "partition_events": {"assigned": None, "revoked": None, "lost": None},
    "consumer_errors": {"rows": None, "fatal_rows": None, "codes": [None]},
    "completion_receipt": None, "job_end": None, "container": {"state": None, "reason": None, "exit_code": None},
    "pod_phase": None, "pod_reason": None,
    "partitions": [{"partition": None, "calls": None, "successful": None, "max_successful_in_10_s": None}],
    "commits": {"explicit_rows": None, "callback_rows": None, "failed": [{"error_code": None, "count": None}],
                "duration_microseconds_median": None, "duration_microseconds_max": None},
    "cycle_microseconds_median": None,
    "commit_statistics": {"rows": None, "last_report_time": None, "offset_commit_requests_max": None},
    "offset_commit_version": {"broker_min": None, "broker_max": None, "used": None}}
TRIAL_SHAPE = {
    "trial": None, "outcome": None, "reason": None, "subject_job": None, "witness_job": None,
    "readiness": {"outcome": None, "polls": None, "elapsed_seconds": None, "last_condition": None, "condition_counts": dict.fromkeys(CONDITIONS)},
    "loadgen": {"outcome": None, "started_at": None, "finished_at": None},
    "members": {"subject": MEMBER_SHAPE, "witness": MEMBER_SHAPE},
    "rate_state": None, "demand_uninterrupted": None, "throttle_time_ms": None}
BOUNDS = {"trials": len(TRIALS), "readiness_cap_seconds": READINESS_CAP_SECONDS, "poll_interval_seconds": POLL_INTERVAL_SECONDS,
          "member_end_cap_seconds": MEMBER_END_CAP_SECONDS, "final_read_cap_seconds": FINAL_READ_CAP_SECONDS,
          "trial_worst_case_seconds": TRIAL_WORST_CASE_SECONDS, "run_budget_seconds": RUN_BUDGET_SECONDS, "row_limit": ROW_LIMIT}

exit_status = k02.exit_status
container_fields = k02.container_fields


# -- pure helpers: record rows ----------------------------------------------------------------------------------------


def microseconds(span):
    return span // timedelta(microseconds=1)


def integer_or_null(row, key):
    if key not in row or not (row[key] is None or type(row[key]) is int):
        raise ValueError(key)
    return row[key]


def explicit_call(row, sequence):
    """One Commit call from an explicit commit row. A partition error's code is the entry's, because the row's own code is 0 (plan 3B.5)."""
    submitted, offsets = row.get("submitted"), row.get("offsets")
    started, ended = parse_time(row.get("commit_started_utc")), parse_time(row.get("commit_ended_utc"))
    outcome, code = row.get("outcome"), row.get("error_code")
    if (not isinstance(submitted, dict) or type(submitted.get("partition")) is not int or started is None or ended is None
            or outcome not in OUTCOMES or type(code) is not int or not isinstance(offsets, list)
            or not all(isinstance(entry, dict) and type(entry.get("error_code")) is int for entry in offsets)):
        raise ValueError("commit")
    if outcome == "partition_exception":
        errors = [entry["error_code"] for entry in offsets if entry["error_code"] != 0]
        if not errors:
            raise ValueError("commit")
        code = errors[0]
    return {"row_sequence": sequence, "partition": submitted["partition"], "started": started, "ended": ended,
            "successful": outcome == "returned", "error_code": code}


def parse_rows(content, strict_json, found):
    """Append the rows of one record blob to the lists of `found`, in blob order, each cut to the keys the evidence reads.

    `found` has the lists events, errors, processed, calls, callbacks and statistics. Rows before a bad row stay appended. Raises
    ValueError for a row that is not valid JSON, or is a row of a kind above without the fields the evidence reads or with a value of
    the wrong type. Rows of another kind are ignored.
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
                found["errors"].append({"row_sequence": sequence, "error_code": row.get("error_code"), "is_fatal": row.get("is_fatal")})
            elif kind == "processed":
                started, ended = parse_time(row.get("processing_started_utc")), parse_time(row.get("processing_ended_utc"))
                if started is None or ended is None:
                    raise ValueError("processed")
                found["processed"].append({"row_sequence": sequence, "microseconds": microseconds(ended - started)})
            elif kind == "commit":
                if row.get("source") == "explicit":
                    found["calls"].append(explicit_call(row, sequence))
                elif row.get("source") == "callback":
                    found["callbacks"].append({"row_sequence": sequence})
                else:
                    raise ValueError("commit")
            else:
                found["statistics"].append({"row_sequence": sequence, **{key: integer_or_null(row, key)
                                                                         for key in ("report_time", *STATISTICS_VALUES)}})
    except ValueError:
        raise
    except Exception as error:  # invalid JSON, duplicate keys, bad UTF-8: phase.strict_json raises phase.Failure, which this module cannot import
        raise ValueError("row") from error


def empty_record():
    return {"events": [], "errors": [], "processed": [], "calls": [], "callbacks": [], "statistics": []}


# -- pure helpers: commit rate and throttle time ----------------------------------------------------------------------


def ordered(calls):
    """One member's calls in the order it made them: a member commits one message at a time, so row order is call order."""
    return sorted(calls, key=lambda call: call["row_sequence"])


def by_partition(calls):
    found = {}
    for index, call in enumerate(calls):
        found.setdefault(call["partition"], []).append(index)
    return dict(sorted(found.items()))


def most_successful(calls):
    """The largest number of successful calls of one partition that started and ended within one interval of 10 s."""
    best = first = 0
    successful = [call for call in calls if call["successful"]]
    for last, call in enumerate(successful):
        while first <= last and call["ended"] - successful[first]["started"] > INTERVAL:
            first += 1
        best = max(best, last - first + 1)
    return best


def above_sets(calls):
    """The end of the last call of every set of one member that shows `above_limit`, for any one partition."""
    ends = []
    for indexes in by_partition(calls).values():
        successful = [calls[index] for index in indexes if calls[index]["successful"]]
        for first, last in zip(successful, successful[CALLS_OVER_LIMIT - 1:]):
            if last["ended"] - first["started"] <= INTERVAL:
                ends.append(last["ended"])
    return ends


def demand_sets(calls):
    """(end of the last call, uninterrupted) of every set of one member that shows `demand_above_limit`.

    A set is 21 consecutive calls of one partition, failed ones included. The time outside commit calls, from the start of the first to
    the end of the last, leaves out every commit call the member made in between, for any partition. A set is uninterrupted when the
    member made no call for another partition between its calls.
    """
    sets = []
    for indexes in by_partition(calls).values():
        for first, last in zip(indexes, indexes[CALLS_OVER_LIMIT - 1:]):
            span = calls[first:last + 1]
            inside = sum((call["ended"] - call["started"] for call in span), timedelta())
            if calls[last]["ended"] - calls[first]["started"] - inside <= INTERVAL:
                sets.append((calls[last]["ended"], len(span) == CALLS_OVER_LIMIT))
    return sets


def rate_fields(records):
    """(rate_state, demand_uninterrupted, the set ends of each member that has a set of the trial's state) from both members' records."""
    calls = [ordered(record["calls"]) for record in records]
    above = [above_sets(member) for member in calls]
    demand = [demand_sets(member) for member in calls]
    uninterrupted = any(flag for member in demand for _, flag in member)
    if any(above):
        return "above_limit", uninterrupted, above
    ends = [[end for end, _ in member] for member in demand]
    return ("demand_above_limit" if any(ends) else "not_reached"), uninterrupted, ends


def throttle_time(records, ends):
    """The largest throttle time above 0 in both members' statistics rows; else whether those rows cover the calls. Never 0."""
    values = [row["throttle_max_ms"] for record in records for row in record["statistics"] if (row["throttle_max_ms"] or 0) > 0]
    if values:
        return max(values)
    if ends is None or not any(ends):
        return UNAVAILABLE
    for record, member_ends in zip(records, ends):
        if not member_ends:
            continue
        # The report time is in whole seconds, rounded down, so a report at or after the end of a call was built after the call.
        reports = [row["report_time"] for row in record["statistics"]
                   if row["report_time"] is not None and all(row[key] is not None for key in STATISTICS_VALUES)]
        if not reports or max(reports) < min(member_ends).timestamp():
            return UNAVAILABLE
    return NONE_RECORDED


def gate(trials):
    """Plan 3B.5: open when some trial exceeded the limit, or asked for more than it with no call for another partition in between."""
    return "open" if any(trial["rate_state"] == "above_limit"
                         or trial["rate_state"] == "demand_above_limit" and trial["demand_uninterrupted"] is True
                         for trial in trials) else "shut"


def median(values):
    """The median as an integer; of an even count, the mean of the two middle values rounded down. None for no value."""
    if not values:
        return None
    values = sorted(values)
    middle = len(values) // 2
    return values[middle] if len(values) % 2 else (values[middle - 1] + values[middle]) // 2


# -- pure helpers: member fields and the log ----------------------------------------------------------------------------


def record_fields(info):
    """The row-derived keys of a member object from one member's record read (`info` of read_record), or their empty values for None."""
    info = info if info is not None else {**empty_record(), "completion": False}
    calls = ordered(info["calls"])
    durations = [row["microseconds"] for row in info["processed"]]
    commit_durations = [microseconds(call["ended"] - call["started"]) for call in calls]
    cycles = [microseconds(later["started"] - earlier["started"]) for earlier, later in zip(calls, calls[1:])]
    failed = [call["error_code"] for call in calls if not call["successful"]]
    requests = [row["offset_commit_requests"] for row in info["statistics"] if row["offset_commit_requests"] is not None]
    reports = [row["report_time"] for row in info["statistics"] if row["report_time"] is not None]
    partitions = []
    for partition, indexes in by_partition(calls).items():
        own = [calls[index] for index in indexes]
        partitions.append({"partition": partition, "calls": len(own), "successful": sum(1 for call in own if call["successful"]),
                           "max_successful_in_10_s": most_successful(own)})
    codes = sorted({row["error_code"] for row in info["errors"] if type(row.get("error_code")) is int})
    return {
        "processed": {"rows": len(durations), "duration_microseconds_min": min(durations) if durations else None,
                      "duration_microseconds_max": max(durations) if durations else None},
        "partition_events": {name: sum(1 for row in info["events"] if row["event"] == name) for name in ("assigned", "revoked", "lost")},
        "consumer_errors": {"rows": len(info["errors"]), "fatal_rows": sum(1 for row in info["errors"] if row.get("is_fatal") is True),
                            "codes": codes[:ROW_LIMIT]},
        "completion_receipt": bool(info["completion"]),
        "partitions": partitions,
        "commits": {"explicit_rows": len(calls), "callback_rows": len(info["callbacks"]),
                    "failed": [{"error_code": code, "count": failed.count(code)} for code in sorted(set(failed))][:ROW_LIMIT],
                    "duration_microseconds_median": median(commit_durations),
                    "duration_microseconds_max": max(commit_durations) if commit_durations else None},
        "cycle_microseconds_median": median(cycles),
        "commit_statistics": {"rows": len(info["statistics"]), "last_report_time": max(reports) if reports else None,
                              "offset_commit_requests_max": max(requests) if requests else None}}


def offset_commit_version(texts):
    """{broker_min, broker_max, used} from the coordinator handle's version lines in a member's log files, or None (plan 3B.4).

    The version is read from what the broker offers and the client's source, not from a request on the wire. None when no such line
    exists or two lines differ.
    """
    ranges = {(int(found.group(2)), int(found.group(3))) for text in texts for found in VERSION_LINE.finditer(text)
              if COORDINATOR.fullmatch(found.group(1))}
    if len(ranges) != 1:
        return None
    lowest, highest = ranges.pop()
    return {"broker_min": lowest, "broker_max": highest, "used": min(CLIENT_MAXIMUM_VERSION, highest)}


# -- the smoke ----------------------------------------------------------------------------------------------------------


class Smoke(k02.Smoke):
    """The K02 smoke's trial steps, with the trials, rows and evidence file of plan c09-commit-smoke section 3B."""

    # -- commands ---------------------------------------------------------------------------------------------------

    def prepare(self):
        return self.p.prepare_shared("C09", "C1", "C1", "c09s", purpose="c09_commit_smoke", run_kind="smoke")

    def run(self):
        started = self.monotonic()
        consumer = self.consumer()
        phase = self.p.read("phase.json")
        if not consumer.storage_access():
            reason = "safety_stop" if consumer.safety_stop() else k02.STORAGE_NOT_READY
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
            block = state.get(STATE_KEY)
            for trial in block.get("trials", []) if isinstance(block, dict) else []:
                if isinstance(trial, dict) and trial.get("trial") in TRIALS:
                    saved[trial["trial"]] = trial
            trials = [self.not_attempted(number, phase, "run_not_started") if saved.get(number) is None
                      else self.closed(clean(saved[number], TRIAL_SHAPE), number, phase) for number in TRIALS]
            access = state.get("consumer_storage_access") if saved else None  # no saved trial: null, as the K02 smoke has it
            document = {"dialect": "c09_commit_smoke", "schema_version": 1, "run_id": phase["run_id"], "source_commit": phase["source_commit"],
                        "scenario": "C09", "configuration": "C1", "bounds": BOUNDS,
                        "consumer_storage_access": clean(access, STORAGE_SHAPE) if isinstance(access, dict) else None,
                        "gate": gate(trials), "trials": trials}
            directory = self.p.artifacts / "c09-commit-smoke"
            directory.mkdir(mode=0o700, exist_ok=True)
            self.write(directory / "c09-commit-smoke.json", json.dumps(document, sort_keys=True, indent=2, allow_nan=False) + "\n")
            return 0
        except (OSError, ValueError, KeyError, TypeError, UnicodeError, self.failure) as error:
            print("c09_commit_smoke collect failed: " + type(error).__name__, flush=True)
            return 1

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
        if isinstance(trial["loadgen"], dict) and trial["loadgen"]["outcome"] not in LOADGEN_OUTCOMES:
            trial["loadgen"]["outcome"] = None
        if trial["rate_state"] not in RATE_STATES:
            trial["rate_state"], trial["demand_uninterrupted"] = None, None
        throttle = trial["throttle_time_ms"]
        if throttle != NONE_RECORDED and not (type(throttle) is int and throttle > 0):
            trial["throttle_time_ms"] = UNAVAILABLE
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
        return trial

    # -- records ----------------------------------------------------------------------------------------------------

    def save_trial(self, trial):
        state = self.p.state()
        block = state.setdefault(STATE_KEY, {"trials": []})
        block["trials"] = [saved for saved in block["trials"] if saved["trial"] != trial["trial"]] + [trial]
        self.p.save_state(state)

    @staticmethod
    def new_trial(number, subject_job, witness_job):
        """A trial with every key of the evidence file: null where no step ran, and the two keys of members, each null."""
        trial = dict.fromkeys(TRIAL_SHAPE)
        trial.update(trial=number, outcome="not_attempted", subject_job=subject_job, witness_job=witness_job,
                     members={"subject": None, "witness": None}, throttle_time_ms=UNAVAILABLE)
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

    # -- step 1 -----------------------------------------------------------------------------------------------------

    # Neither member gets a limit, so the C06 step, which renders both Jobs as the chart sets them, is this smoke's step 1.
    start_members = c06.Smoke.start_members

    # -- step 6 ---------------------------------------------------------------------------------------------------------

    def read_record(self, prefix, tag):
        """One read of the record prefix, as the K02 method reads it, with this module's rows. Returns (failure, members); it never raises."""
        strict_json = self.consumer().strict_json
        account = self.p.blob_host().split(".")[0]
        listing = self.p.private / f"{tag}-list.json"
        args = ["az", "storage", "blob", "list", "--account-name", account, "--container-name", c06.RECORD_CONTAINER, "--prefix", prefix,
                "--auth-mode", "login", "--num-results", str(c06.LIST_LIMIT), "--only-show-errors", "-o", "json"]
        if self.p.run(args, 60, output=listing, maximum=4 * c06.MIB):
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
            member = {"completion": f"{prefix}{directory}/completion.json" in listed[directory], "failure": None, **empty_record()}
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

    def log_texts(self, job):
        """The text of every log file collect-job wrote for a Job. A live Job has one per container; a rehearsal one per output stream."""
        texts = []
        for path in sorted((self.p.artifacts / job).glob("*.log")):
            try:
                texts.append(path.read_bytes().decode("utf-8", errors="replace"))
            except OSError:
                pass
        return texts

    def final_read(self, context):
        """Step 6: read both members' records, completion receipt, pod status and log, and judge the trial's commit rate."""
        trial = context.trial
        previous = self.p.command_deadline
        self.p.command_deadline = self.monotonic() + FINAL_READ_CAP_SECONDS
        try:
            failure, found = self.read_record(context.prefix, f"{context.subject_job}-final")
        finally:
            self.p.command_deadline = previous
        records = []
        for role, directory, job in (("subject", context.subject_dir, context.subject_job), ("witness", context.witness_dir, context.witness_job)):
            member, info = trial["members"][role], found.get(directory)
            member.update(record_fields(info), record_read=(failure if failure == "list_failed" else "list_failed" if info is None else info["failure"]),
                          job_end=context.job_ends.get(role), offset_commit_version=offset_commit_version(self.log_texts(job)))
            if info is not None:
                records.append(info)
            pod = self.member_pod(job, member["pod_uid"])
            status = (pod or {}).get("status")
            member.update(container=container_fields(pod, CONTAINER),
                          pod_phase=status.get("phase") if isinstance(status, dict) and isinstance(status.get("phase"), str) else None,
                          pod_reason=status.get("reason") if isinstance(status, dict) and isinstance(status.get("reason"), str) else None)
        # A rate state from a part of the calls could be wrong, so it stays null unless both members' records were read whole.
        ends = None
        if all(member["record_read"] is None for member in trial["members"].values()):
            trial["rate_state"], trial["demand_uninterrupted"], ends = rate_fields(records)
        trial["throttle_time_ms"] = throttle_time(records, ends)
