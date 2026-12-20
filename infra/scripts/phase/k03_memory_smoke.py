"""The K03 memory smoke: run a subject and a witness at four subject memory limits under a backlog load, and record what the cgroup shows.

Each trial applies a subject Job with the trial's memory limit and a witness Job on the chart's resources (scenario K03, configuration C0),
waits until both hold disjoint assignments, runs the load generator once, waits for both members to end, and reads each member's
registration marker, memory resource rows, processed rows, partition events, consumer errors, completion receipt and pod status. It
changes no worker, scenario or verifier, judges nothing and publishes no result. The sequence, the bounds and the evidence file are set by
plan k03-memory-smoke (issue 946, revision 2), sections 3B.1 to 3B.5; docs/operations/k03-memory-smoke.md describes the evidence.
The workflow alone creates and deletes every Job and pod (ADR-020).

The module extends the K02 CPU smoke (k02_cpu_smoke.py) and reuses its trial steps, readiness poll, range read and clock unchanged. It
provides its own constants, shapes, row parsing, trial records and commands where the K02 methods read a K02 constant, and it never
patches the K02 module's globals (plan section 2).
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
TRIALS = k02.TRIALS
SUBJECT_MODE, WITNESS_MODE = k02.SUBJECT_MODE, k02.WITNESS_MODE
# Subject memory limits in MiB, one per trial (plan k03-memory-smoke Q2: 4096 is the chart's limit, the K03 C0 baseline).
LIMITS = {1: 4096, 2: 1024, 3: 512, 4: 256}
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
STATE_KEY = "k03_memory_smoke"
# The five K03 registration keys, in the order of plan 3A.5.
REGISTRATION_KEYS = ("cgroup_v2", "cpu_max", "memory_max", "server_gc", "gc_total_available_memory_bytes")
# The eight value keys of a K03 resource row, in the order of plan 3A.5; each is an integer or null.
VALUE_KEYS = ("memory_current", "memory_peak", "memory_events_max", "memory_events_oom", "memory_events_oom_kill",
              "gc_total_memory_bytes", "gc_heap_size_bytes", "gc_committed_bytes")
KINDS = ("partition_event", "consumer_error", "resource", "processed")

# Closed shapes of the evidence file (plan section 3B.4). None is a leaf; a dict is a closed object; a list holds one shape.
RESOURCE_ROW_SHAPE = {"event_utc": None, **dict.fromkeys(VALUE_KEYS)}
MEMBER_SHAPE = {
    "pod": None, "pod_uid": None, "node": None, "registration": dict.fromkeys(REGISTRATION_KEYS), "record_read": None,
    "resource": {"rows": None, "first": RESOURCE_ROW_SHAPE, "last": RESOURCE_ROW_SHAPE, "maximum": dict.fromkeys(VALUE_KEYS)},
    "processed": {"rows": None, "duration_microseconds_min": None, "duration_microseconds_max": None},
    "partition_events": {"assigned": None, "revoked": None, "lost": None},
    "consumer_errors": {"rows": None, "fatal_rows": None, "codes": [None]},
    "completion_receipt": None, "job_end": None, "container": {"state": None, "reason": None, "exit_code": None},
    "pod_phase": None, "pod_reason": None}
TRIAL_SHAPE = {
    "trial": None, "subject_memory_limit_mib": None, "outcome": None, "reason": None, "subject_job": None, "witness_job": None,
    "readiness": {"outcome": None, "polls": None, "elapsed_seconds": None, "last_condition": None, "condition_counts": dict.fromkeys(CONDITIONS)},
    "loadgen": {"outcome": None, "started_at": None, "finished_at": None},
    "members": {"subject": MEMBER_SHAPE, "witness": MEMBER_SHAPE}}
BOUNDS = {"trials": len(TRIALS), "limits_mib": [LIMITS[number] for number in TRIALS], "readiness_cap_seconds": READINESS_CAP_SECONDS,
          "poll_interval_seconds": POLL_INTERVAL_SECONDS, "member_end_cap_seconds": MEMBER_END_CAP_SECONDS,
          "final_read_cap_seconds": FINAL_READ_CAP_SECONDS, "trial_worst_case_seconds": TRIAL_WORST_CASE_SECONDS,
          "run_budget_seconds": RUN_BUDGET_SECONDS, "row_limit": ROW_LIMIT}

exit_status = k02.exit_status
container_fields = k02.container_fields


# -- pure helpers -------------------------------------------------------------------------------------------------------


def parse_rows(content, strict_json, found):
    """Append the rows of one record blob to the lists of `found`, in blob order, each cut to the keys the evidence keeps.

    `found` has the lists events, errors, resource and processed. Rows before a bad row stay appended. Raises ValueError for a row that is
    not valid JSON, lacks a row_sequence, or is a partition_event, consumer_error, resource or processed row without the fields the
    evidence reads or with a value of the wrong type. A resource row needs a string event_utc and, for each of the eight value keys, an
    integer or null (plan 3B.4). Rows of another kind, a statistics row included, are ignored.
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
                                                                   for key in VALUE_KEYS):
                    raise ValueError("resource")
                found["resource"].append({"row_sequence": sequence, "event_utc": row["event_utc"], **{key: row[key] for key in VALUE_KEYS}})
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
    """The five K03 registration keys of a registration.json object, or None when it was not read or lacks one of them."""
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

    def largest(key):
        values = [row[key] for row in resource if row[key] is not None]
        return max(values) if values else None

    codes = sorted({row["error_code"] for row in errors if type(row.get("error_code")) is int})
    return {
        "resource": {"rows": len(resource), "first": kept(resource[0] if resource else None), "last": kept(resource[-1] if resource else None),
                     "maximum": {key: largest(key) for key in VALUE_KEYS}},
        "processed": {"rows": len(processed), "duration_microseconds_min": min(durations) if durations else None,
                      "duration_microseconds_max": max(durations) if durations else None},
        "partition_events": {name: sum(1 for row in events if row["event"] == name) for name in ("assigned", "revoked", "lost")},
        "consumer_errors": {"rows": len(errors), "fatal_rows": sum(1 for row in errors if row.get("is_fatal") is True), "codes": codes[:ROW_LIMIT]},
        "completion_receipt": bool(info is not None and info["completion"])}


# -- the smoke ----------------------------------------------------------------------------------------------------------


class Smoke(k02.Smoke):
    """The K02 smoke's trial steps, with the constants, shapes, rows and evidence file of plan k03-memory-smoke section 3B."""

    # -- commands ---------------------------------------------------------------------------------------------------

    def prepare(self):
        return self.p.prepare_shared("K03", "C0", "C0", "k03s", purpose="k03_memory_smoke", run_kind="smoke")

    # `run` is the K02 method: the storage access check, then four trials with the run budget and the safety stop (3B.2).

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
            access = state.get("consumer_storage_access") if saved else None  # no saved trial: plan 3B.4 says null
            document = {"dialect": "k03_memory_smoke", "schema_version": 1, "run_id": phase["run_id"], "source_commit": phase["source_commit"],
                        "scenario": "K03", "configuration": "C0", "bounds": BOUNDS,
                        "consumer_storage_access": clean(access, STORAGE_SHAPE) if isinstance(access, dict) else None, "trials": trials}
            directory = self.p.artifacts / "k03-memory-smoke"
            directory.mkdir(mode=0o700, exist_ok=True)
            self.write(directory / "k03-memory-smoke.json", json.dumps(document, sort_keys=True, indent=2, allow_nan=False) + "\n")
            return 0
        except (OSError, ValueError, KeyError, TypeError, UnicodeError, self.failure) as error:
            print("k03_memory_smoke collect failed: " + type(error).__name__, flush=True)
            return 1

    def closed(self, trial, number, phase):
        """A saved trial for the evidence file: its number, limit and jobs are this run's, and every enumerated value is one the plan allows."""
        trial["trial"], trial["subject_memory_limit_mib"] = number, LIMITS[number]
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
        block = state.setdefault(STATE_KEY, {"trials": []})
        block["trials"] = [saved for saved in block["trials"] if saved["trial"] != trial["trial"]] + [trial]
        self.p.save_state(state)

    @staticmethod
    def new_trial(number, subject_job, witness_job):
        """A trial with every key of the evidence file: null where no step ran, and the two keys of members, each null."""
        trial = dict.fromkeys(TRIAL_SHAPE)
        trial.update(trial=number, subject_memory_limit_mib=LIMITS[number], outcome="not_attempted", subject_job=subject_job,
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

    # -- step 1 -----------------------------------------------------------------------------------------------------

    def start_members(self, context):
        """Step 1: render and apply the subject Job with the trial's memory limit, then the witness Job. A failed apply may still have created the Job."""
        for mode, job in ((SUBJECT_MODE, context.subject_job), (WITNESS_MODE, context.witness_job)):
            rendered = (self.p.render(mode, context.number, subject_memory_limit_mib=LIMITS[context.number]) if mode == SUBJECT_MODE
                        else self.p.render(mode, context.number))
            if rendered is None:
                return "render_failed"
            context.pending.append(job)
            if mode == WITNESS_MODE:
                context.witness_apply_started = self.monotonic()
            if self.apply(job):
                return "apply_failed"
        return None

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
