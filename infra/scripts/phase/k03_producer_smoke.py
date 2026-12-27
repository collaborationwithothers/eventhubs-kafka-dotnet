"""The K03 producer smoke: stall a producer's delivery to Event Hubs four times and record what its pod leaves behind.

Each trial applies the producer subject Job (a `producer` container and a `publisher` container, chart mode `producer-subject`) with one stall
mode and one producer memory limit, cuts its egress to the Event Hubs private endpoint with a NetworkPolicy, waits for the pod to end, and
reads the pod's status and the four objects its publisher uploaded. It records whether the queue filled, which container was killed and
whether the journal survived. It judges nothing and publishes no result. The sequence, the bounds and the evidence file are set by plan
k03-producer-smoke (issue 982, revision 2), sections 3C.1 to 3C.5; docs/operations/k03-producer-smoke.md describes the evidence. The workflow
alone creates and deletes every Job and pod (ADR-020), and the policy.

The module extends the K02 CPU smoke (k02_cpu_smoke.py) for its clock, pod reads and file writes. It replaces the whole trial sequence and
never patches that module's globals.
"""
import hashlib
import importlib.util
import json
import math
import os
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
stamp, parse_time, clean, container_fields = k02.stamp, k02.parse_time, k02.clean, k02.container_fields
exit_status, LIFECYCLE, MIB = k02.exit_status, k02.LIFECYCLE, k02.MIB

SCENARIO = "K03-producer"
MODE = "producer-subject"
TOPIC = "k03-producer"
RECORD_CONTAINER = "ledger"
STATE_KEY = "k03_producer_smoke"
# The smoke's runs, the heap-limit cluster trial's (k03_heap_cluster_trial.py) and the two scenarios' (k03_producer_run.py).
RUN_PATTERN = r"k03(?:p|h|-producer|-heap-limit)-[0-9]+-[0-9]+"
CONTAINERS = ("producer", "publisher")
TRIALS = (1, 2, 3, 4)
# Stall mode and producer memory limit of each trial (plan 3C.3). Trial n is repeat n.
STALL_MODES = {1: "from_start", 2: "from_start", 3: "after_warmup", 4: "after_warmup"}
LIMITS = {1: 4096, 2: 512, 3: 4096, 4: 512}

# The fixed values of the pod, plan 3B.2; the chart's `bounds.producer_subject` holds the same ones.
SUBJECT_BOUNDS = {
    "payload_bytes": 65536, "rate_per_second": 200, "window_seconds": 120, "warmup_cap_seconds": 45, "window_delay_seconds": 150,
    "memory_interval_ms": 1000, "partition_count": 32, "max_journal_bytes": 67108864, "max_record_bytes": 262144,
    "producer_process_lifetime_seconds": 600, "publisher_process_lifetime_seconds": 840}
# Policy values of plan 3C.3, not measurements.
START_POLL_SECONDS = 2
START_CAP_SECONDS = 300
POLICY_DELAY_SECONDS = 60
APPLIED_LATE_SECONDS = 120
JOB_WAIT_SECONDS = 900
WAIT_MARGIN_SECONDS = 90
COLLECT_SECONDS = 210
BLOB_CAP_SECONDS = 300
TRIAL_WORST_CASE_SECONDS = 2370
RUN_BUDGET_SECONDS = 12000
# The producer's baseline settings the registration record must show (src/Parchwell.Kafka BaselineSettingsCatalog; a test compares them).
BASELINE_SETTINGS = {"queue.buffering.max.kbytes": 1048576, "queue.buffering.max.messages": 100000,
                     "message.timeout.ms": 300000, "statistics.interval.ms": 15000}

VERBS = ("create", "get", "delete")
REASONS = ("run_not_started", "network_policy_not_permitted", "safety_stop", "run_budget_exhausted", "render_failed", "policy_apply_failed",
           "apply_failed", "producer_not_started", "pod_not_ended")
ENDINGS = ("queuefull_before_oom", "oom_before_queuefull", "managed_oom", "neither")
JOURNAL_STATUSES = ("published", "missing", "too_large")
PRODUCER_PROCESS = ("ended", "not_observed")
QUEUE_FULL = "Local_QueueFull"
NO_ERROR = "NoError"
WARMUP_INDEX = -1
NAME_PATTERN = r"[A-Za-z0-9_]{1,80}"

REGISTRATION_KEYS = ("configured_memory_limit_mib", "cgroup_v2", "memory_max", "cpu_max", "server_gc", "gc_total_available_memory_bytes",
                     "gc_environment")
MEMORY_KEYS = ("memory_current", "memory_peak", "memory_stat_anon", "memory_stat_file", "gc_heap_size_bytes", "gc_committed_bytes",
               "msg_cnt", "msg_size", "statistics_age_ms")

# Closed shapes of the evidence file (plan 3C.4). None is a leaf; a dict is a closed object; MAP is an object with any names and scalar values.
MAP = "map"
CONTAINER_SHAPE = dict.fromkeys(("state", "reason", "exit_code", "started_at", "finished_at"))
TRIAL_SHAPE = {
    **dict.fromkeys(("trial", "stall_mode", "memory_limit_mib", "outcome", "reason", "job")),
    "policy": dict.fromkeys(("name", "applied_utc", "confirmed", "apply_elapsed_seconds", "applied_late", "deleted_utc", "delete_confirmed")),
    "pod": dict.fromkeys(("name", "uid", "node", "phase", "reason")),
    "containers": {name: CONTAINER_SHAPE for name in CONTAINERS},
    "publication": dict.fromkeys(("registration", "completion", "journal_status", "journal_valid", "journal_bytes", "producer_process",
                                  "oom_kill_before", "oom_kill_after")),
    "journal": {**dict.fromkeys(("records", "torn_final_record", "gap", "settings_match_baseline", "warmup_delivered", "window_started",
                                 "window_ended", "producer_ended", "managed_out_of_memory")),
                "registration": {**dict.fromkeys(REGISTRATION_KEYS), "gc_environment": MAP}},
    "produce": {**dict.fromkeys(("prepared", "accepted", "first_queue_full_ms", "accepted_before_queue_full", "outstanding_max",
                                 "delivered_in_window", "last_delivered_prepared_ms")), "rejections": MAP, "failed_terminals": MAP},
    "memory": {"rows": None, "last": dict.fromkeys(MEMORY_KEYS), "maximum": dict.fromkeys(MEMORY_KEYS)},
    "statistics": dict.fromkeys(("reports", "msg_cnt_max", "msg_size_max")),
    "ending": None}

BOUNDS = {
    **SUBJECT_BOUNDS, "trials": len(TRIALS), "stall_modes": [STALL_MODES[number] for number in TRIALS],
    "limits_mib": [LIMITS[number] for number in TRIALS], "start_poll_seconds": START_POLL_SECONDS, "start_cap_seconds": START_CAP_SECONDS,
    "policy_delay_seconds": POLICY_DELAY_SECONDS, "applied_late_seconds": APPLIED_LATE_SECONDS, "job_wait_seconds": JOB_WAIT_SECONDS,
    "wait_margin_seconds": WAIT_MARGIN_SECONDS, "collect_seconds": COLLECT_SECONDS, "blob_cap_seconds": BLOB_CAP_SECONDS, "trial_worst_case_seconds": TRIAL_WORST_CASE_SECONDS, "run_budget_seconds": RUN_BUDGET_SECONDS}


# -- pure helpers -------------------------------------------------------------------------------------------------------


def closed_copy(value, shape):
    """Copy value into the closed shape, as the K02 `clean` does, but keep the names and scalar values of a MAP."""
    if shape == MAP:
        if not isinstance(value, dict):
            return None
        return {name: item for name, item in value.items() if item is None or isinstance(item, (str, int, float, bool))}
    if isinstance(shape, dict):
        return {key: closed_copy(value.get(key), sub) for key, sub in shape.items()} if isinstance(value, dict) else None
    return clean(value, shape)


def unwrap(value):
    return value["value"] if isinstance(value, dict) and "value" in value else value


def stall_policy(job, run_id, address):
    """The NetworkPolicy of plan 3C.3: all egress of the Job's pod except to the Event Hubs private endpoint address."""
    dns = {"namespaceSelector": {"matchLabels": {"kubernetes.io/metadata.name": "kube-system"}},
           "podSelector": {"matchLabels": {"k8s-app": "kube-dns"}}}
    return {
        "apiVersion": "networking.k8s.io/v1", "kind": "NetworkPolicy",
        "metadata": {"name": job + "-stall", "namespace": "parchwell",
                     "labels": {"app.kubernetes.io/name": "parchwell", "app.kubernetes.io/instance": run_id}},
        "spec": {"podSelector": {"matchLabels": {"batch.kubernetes.io/job-name": job}}, "policyTypes": ["Egress"],
                 "egress": [{"to": [dns], "ports": [{"protocol": "UDP", "port": 53}, {"protocol": "TCP", "port": 53}]},
                            {"to": [{"ipBlock": {"cidr": "0.0.0.0/0", "except": [address + "/32"]}}]}]}}


def pod_fields(pod):
    """{name, uid, node, phase, reason} of one pod object."""
    metadata, spec, status = (pod.get(key) if isinstance(pod.get(key), dict) else {} for key in ("metadata", "spec", "status"))
    found = {"name": metadata.get("name"), "uid": metadata.get("uid"), "node": spec.get("nodeName"), "phase": status.get("phase"),
             "reason": status.get("reason")}
    return {key: value if isinstance(value, str) else None for key, value in found.items()}


def container_state(pod, name):
    """{state, reason, exit_code, started_at, finished_at} of the named container, or None when the pod holds no status for it."""
    found = container_fields(pod, name)
    if found is None:
        return None
    entry = next(entry for entry in pod["status"]["containerStatuses"] if isinstance(entry, dict) and entry.get("name") == name)
    detail = (entry.get("state") or {}).get(found["state"]) or {}
    return {**found, "started_at": detail.get("startedAt"), "finished_at": detail.get("finishedAt")}


def parse_journal(content, strict_json):
    """(records, fragment, broken): the parsed lines, whether bytes follow the last newline, and whether a whole line is not a record."""
    *lines, rest = content.split(b"\n")
    records, broken = [], False
    for line in lines:
        try:
            record = strict_json(line)
            if not (isinstance(record, dict) and isinstance(record.get("kind"), str) and isinstance(record.get("writer"), str)
                    and type(record.get("sequence")) is int):
                raise ValueError("record")
        except Exception:  # phase.strict_json raises phase.Failure, which this module cannot import
            broken = True
            continue
        records.append(record)
    return records, bool(rest), broken


def has_gap(records):
    """True unless each writer's `sequence` runs 1, 2, 3 and so on in file order."""
    expected = {}
    for record in records:
        writer = record["writer"]
        if record["sequence"] != expected.get(writer, 1):
            return True
        expected[writer] = record["sequence"] + 1
    return False


def name_of(value):
    return value if isinstance(value, str) and re.fullmatch(NAME_PATTERN, value) else "unrecognised"


def integer(value):
    return value if type(value) is int else None


def largest(values):
    found = [value for value in values if value is not None]
    return max(found) if found else None


def summarise(records, stall_mode):
    """The `journal`, `produce`, `memory` and `statistics` parts that come from the records alone (plan 3C.4).

    Times ending in `_ms` count from the journal's own `window_start` record. Produce counts leave the warm-up message (index -1) out.
    """
    registration = records[0] if records and records[0]["kind"] == "registration" else {}
    start = next((parse_time(record.get("written_utc")) for record in records if record["kind"] == "window_start"), None)

    def since_start(record):
        at = parse_time(record.get("written_utc")) if record is not None else None
        return None if start is None or at is None else (at - start) // timedelta(milliseconds=1)

    prepared, accepted, rejections, failed, outstanding, ended, delivered = {}, 0, {}, {}, set(), set(), []
    first_full, accepted_before_full, outstanding_max, warmup_delivered = None, None, 0, False
    for record in records:
        kind, index = record["kind"], integer(record.get("index"))
        if kind == "synchronous_rejection":
            code = name_of(record.get("error_code"))
            if index is not None and index >= 0:
                rejections[code] = rejections.get(code, 0) + 1
                if code == QUEUE_FULL and first_full is None:
                    first_full, accepted_before_full = record, accepted
        if kind == "terminal" and index == WARMUP_INDEX:
            warmup_delivered = warmup_delivered or record.get("error_code") == NO_ERROR
        if index is None or index < 0:
            continue
        if kind == "prepared":
            prepared[index] = record
        elif kind == "accepted":
            accepted += 1
            # The delivery thread can write a message's terminal record before the producing thread writes `accepted`.
            if index not in ended:
                outstanding.add(index)
                outstanding_max = max(outstanding_max, len(outstanding))
        elif kind == "terminal":
            ended.add(index)
            outstanding.discard(index)
            code = name_of(record.get("error_code"))
            if code == NO_ERROR:
                delivered.append(index)
            else:
                failed[code] = failed.get(code, 0) + 1

    memory = [{key: integer(record.get(key)) for key in MEMORY_KEYS} for record in records if record["kind"] == "memory"]
    reports = [record["report"] if isinstance(record.get("report"), dict) else {} for record in records if record["kind"] == "statistics"]
    settings = registration.get("effective_settings")
    kinds = {record["kind"] for record in records}
    environment = registration.get("gc_environment")
    return {
        "journal": {
            "records": len(records),
            "registration": {**{key: registration.get(key) for key in REGISTRATION_KEYS},
                             "gc_environment": environment if isinstance(environment, dict) else None} if registration else None,
            "settings_match_baseline": isinstance(settings, dict)
            and all(str(settings.get(key)) == str(value) for key, value in BASELINE_SETTINGS.items()),
            "warmup_delivered": warmup_delivered if stall_mode == "after_warmup" else None,
            "window_started": "window_start" in kinds, "window_ended": "window_end" in kinds, "producer_ended": "producer_end" in kinds,
            "managed_out_of_memory": "managed_out_of_memory" in kinds},
        "produce": {
            "prepared": len(prepared), "accepted": accepted, "rejections": rejections,
            "first_queue_full_ms": since_start(first_full), "accepted_before_queue_full": accepted_before_full,
            "outstanding_max": outstanding_max, "delivered_in_window": len(delivered),
            "last_delivered_prepared_ms": largest(since_start(prepared.get(index)) for index in delivered),
            "failed_terminals": failed},
        "memory": {"rows": len(memory), "last": memory[-1] if memory else dict.fromkeys(MEMORY_KEYS),
                   "maximum": {key: largest(row[key] for row in memory) for key in MEMORY_KEYS}},
        "statistics": {"reports": len(reports), "msg_cnt_max": largest(integer(report.get("msg_cnt")) for report in reports),
                       "msg_size_max": largest(integer(report.get("msg_size")) for report in reports)}}


def ending_of(records, producer):
    """ADR-024's ending of a repeat with a valid journal, in the ADR's order, or None when none of the four holds."""
    queue_full = any(record["kind"] == "synchronous_rejection" and record.get("error_code") == QUEUE_FULL for record in records)
    if queue_full:
        return "queuefull_before_oom"
    reason, code = (producer or {}).get("reason"), (producer or {}).get("exit_code")
    if reason == "OOMKilled":
        return "oom_before_queuefull"
    if code == 70:
        return "managed_oom"
    return "neither" if any(record["kind"] == "producer_end" for record in records) else None


def journal_evidence(journal, manifest_bytes, manifest, receipt, identity, producer, stall_mode, strict_json):
    """The journal parts of one trial and the publication's `journal_valid` and `ending` (plan 3C.4, enforced check 5).

    `identity` is what the registration record must say: the run's own `phase.json` values and the trial's job and pod. `journal`,
    `manifest_bytes`, `manifest` and `receipt` are None when the object was not downloaded. A torn final line is dropped only when the
    pod shows the producer ended `OOMKilled`; any other fragment makes the journal invalid.
    """
    if journal is None:
        return {"journal_valid": False, "journal": None, "produce": None, "memory": None, "statistics": None, "ending": None}
    records, fragment, broken = parse_journal(journal, strict_json)
    torn = fragment and (producer or {}).get("reason") == "OOMKilled"
    gap = has_gap(records)
    ended = next((position for position, record in enumerate(records) if record["kind"] == "producer_end"), None)
    first = records[0] if records else {}
    valid = bool(
        isinstance(manifest, dict) and isinstance(receipt, dict)
        and manifest.get("journal_bytes") == len(journal)
        and manifest.get("journal_sha256") == hashlib.sha256(journal).hexdigest()
        and receipt.get("manifest_sha256") == hashlib.sha256(manifest_bytes).hexdigest()
        and first.get("kind") == "registration"
        and all(value is not None and first.get(key) == value for key, value in identity.items())
        and not gap and not broken and (torn or not fragment)
        and (ended is None or ended == len(records) - 1))
    parts = summarise(records, stall_mode)
    parts["journal"].update(torn_final_record=torn, gap=gap)
    return {"journal_valid": valid, **parts, "ending": ending_of(records, producer) if valid else None}


# -- the smoke ----------------------------------------------------------------------------------------------------------


class Smoke(k02.Smoke):
    """The four trials of plan k03-producer-smoke section 3C.3, with the K02 smoke's clock, pod reads and file writes."""

    # The scenario a trial's journal must name, and the journal of the last read publication. A subclass runs the same
    # trial steps for another scenario (k03_heap_cluster_trial.py).
    scenario_id = SCENARIO
    journal_bytes = None

    def subject(self, trial):
        """The chart's `runtime.producer_subject` of one trial."""
        return {"memory_limit_mib": trial["memory_limit_mib"], "stall_mode": trial["stall_mode"]}

    # -- commands ---------------------------------------------------------------------------------------------------

    def prepare(self):
        return self.p.prepare_shared(SCENARIO, "C0", "C0", "k03p", purpose="k03_producer_smoke", run_kind="smoke")

    def run(self):
        started = self.monotonic()
        phase = self.p.read("phase.json")
        permissions = {verb: self.permission(verb) for verb in VERBS}
        self.save("permissions", permissions)
        permitted = all(answer == "yes" for answer in permissions.values())
        trials, exhausted = [], False
        for number in TRIALS:
            if not permitted:
                trial = self.not_attempted(number, phase, "network_policy_not_permitted")
            elif self.consumer().safety_stop():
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
                block = self.p.state().get(STATE_KEY)
            except (OSError, ValueError, KeyError, TypeError, UnicodeError, self.failure):
                block = None
            block = block if isinstance(block, dict) else {}
            saved = {trial["trial"]: trial for trial in block.get("trials", []) if isinstance(trial, dict) and trial.get("trial") in TRIALS}
            trials = [self.not_attempted(number, phase, "run_not_started") if number not in saved
                      else self.closed(closed_copy(saved[number], TRIAL_SHAPE), number, phase) for number in TRIALS]
            permissions = block.get("permissions") if isinstance(block.get("permissions"), dict) else {}
            document = {"dialect": "k03_producer_smoke", "schema_version": 1, "run_id": phase["run_id"],
                        "source_commit": phase["source_commit"], "scenario": SCENARIO, "bounds": BOUNDS,
                        "permissions": {verb: permissions.get(verb) if permissions.get(verb) in ("yes", "no") else None for verb in VERBS},
                        "trials": trials}
            directory = self.p.artifacts / "k03-producer-smoke"
            directory.mkdir(mode=0o700, exist_ok=True)
            self.write(directory / "k03-producer-smoke.json", json.dumps(document, sort_keys=True, indent=2, allow_nan=False) + "\n")
            return 0
        except (OSError, ValueError, KeyError, TypeError, UnicodeError, self.failure) as error:
            print("k03_producer_smoke collect failed: " + type(error).__name__, flush=True)
            return 1

    def cleanup(self, run_id=None):
        """Delete every network policy of this run and confirm none remains. It reads no phase file, so both workflow jobs can run it.

        The run is `run_id`, or the environment's PARCHWELL_RUN_ID when the workflow calls it as a command.
        """
        run_id = os.environ.get("PARCHWELL_RUN_ID", "") if run_id is None else run_id
        if not re.fullmatch(RUN_PATTERN, run_id):
            print("k03_producer_smoke cleanup: invalid run id", flush=True)
            return 1
        selector = "app.kubernetes.io/instance=" + run_id
        self.p.run(["kubectl", "delete", "networkpolicies", "-n", "parchwell", "-l", selector, "--ignore-not-found", "--wait=true",
                    "--timeout=60s", "--request-timeout=30s"], 90)
        listing = self.p.private / "policies.json"
        if self.p.run(["kubectl", "get", "networkpolicies", "-n", "parchwell", "-l", selector, "-o", "json", "--request-timeout=30s"], 30,
                      output=listing, maximum=4 * MIB):
            return 1
        try:
            empty = json.loads(listing.read_bytes())["items"] == []
        except (OSError, ValueError, KeyError, TypeError):
            empty = False
        if not empty:
            print("k03_producer_smoke cleanup: a network policy remains", flush=True)
        return int(not empty)

    def closed(self, trial, number, phase):
        """A saved trial for the evidence file: its number, settings and job are this run's, and every enumerated value is one the plan allows."""
        trial.update(trial=number, stall_mode=STALL_MODES[number], memory_limit_mib=LIMITS[number], job=self.job_name(phase, number))
        if trial["outcome"] != "observed":
            trial["outcome"] = "not_attempted"
            trial["reason"] = trial["reason"] if trial["reason"] in REASONS else "run_not_started"
        else:
            trial["reason"] = None
        if trial["publication"] is not None:
            publication = trial["publication"]
            if publication["journal_status"] not in JOURNAL_STATUSES:
                publication["journal_status"] = None
            if publication["producer_process"] not in PRODUCER_PROCESS:
                publication["producer_process"] = None
        if trial["ending"] not in ENDINGS:
            trial["ending"] = None
        return trial

    # -- records ----------------------------------------------------------------------------------------------------

    def save(self, key, value):
        state = self.p.state()
        state.setdefault(STATE_KEY, {})[key] = value
        self.p.save_state(state)

    def save_trial(self, trial):
        saved = self.p.state().get(STATE_KEY, {}).get("trials", [])
        self.save("trials", [item for item in saved if item["trial"] != trial["trial"]] + [trial])

    def job_name(self, phase, number):
        return self.p.mode_job(phase, MODE, number)

    def new_trial(self, number, phase):
        """A trial with every key of the evidence file, null where no step ran."""
        trial = dict.fromkeys(TRIAL_SHAPE)
        trial.update(trial=number, stall_mode=STALL_MODES[number], memory_limit_mib=LIMITS[number], outcome="not_attempted",
                     job=self.job_name(phase, number))
        return trial

    def not_attempted(self, number, phase, reason):
        trial = self.new_trial(number, phase)
        trial["reason"] = reason
        return trial

    def permission(self, verb):
        """`yes`, `no`, or None when kubectl gave neither answer."""
        output = self.p.private / f"can-{verb}.txt"
        output.unlink(missing_ok=True)
        self.p.run(["kubectl", "auth", "can-i", verb, "networkpolicies.networking.k8s.io", "-n", "parchwell", "--request-timeout=30s"], 60,
                   output=output, maximum=4096)
        try:
            words = output.read_text(encoding="utf-8").split()
        except (OSError, UnicodeError):
            return None
        return words[0] if words and words[0] in ("yes", "no") else None

    # -- one trial --------------------------------------------------------------------------------------------------

    def trial(self, number, phase):
        """Steps 1 to 6 of plan 3C.3. The policy and the Job are deleted and confirmed on every path out."""
        trial = self.new_trial(number, phase)
        job = trial["job"]
        policy = trial["policy"] = dict.fromkeys(TRIAL_SHAPE["policy"])
        policy["name"] = job + "-stall"
        try:
            trial["reason"] = self.stall_and_wait(number, phase, trial)
            if trial["reason"] is None:
                trial["outcome"] = "observed"
                self.read_publication(number, phase, trial)
        finally:
            self.delete_policy(policy)
            self.consumer().delete_check_job(job)
        return trial

    def stall_and_wait(self, number, phase, trial):
        """Steps 1 to 4: render, apply the Job and the policy in the order of the stall mode, and wait for the pod to end."""
        job, after_warmup = trial["job"], trial["stall_mode"] == "after_warmup"
        self.codes = codes = {"render": None, "apply": None, "wait": None, "collect": None, "deadline": None}
        codes["deadline"] = self.p.render(MODE, number, producer_subject=self.subject(trial))
        codes["render"] = self.p.render_code
        if codes["deadline"] is None:
            return "render_failed"
        if not after_warmup and not self.apply_policy(phase, job, trial["policy"]):
            return "policy_apply_failed"
        job_applied = self.monotonic()
        codes["apply"] = self.apply(job)
        if codes["apply"]:
            return "apply_failed"
        started = self.await_producer(job, job_applied)
        if started is None:
            return "producer_not_started"
        if after_warmup:
            first_seen, not_seen = started
            self.sleep(max(0, first_seen + POLICY_DELAY_SECONDS - self.monotonic()))
            applied = self.apply_policy(phase, job, trial["policy"])
            # From the last poll that did not see the producer running, and rounded up, so it is never too small.
            elapsed = math.ceil(self.monotonic() - not_seen)
            trial["policy"].update(apply_elapsed_seconds=elapsed, applied_late=elapsed > APPLIED_LATE_SECONDS)
            if not applied:
                return "policy_apply_failed"
        # A failed Job is expected when the producer is killed, so the wait's exit code is not read: the pod's phase is.
        codes["wait"] = self.p.run(["bash", LIFECYCLE, "wait-job", job, str(JOB_WAIT_SECONDS)], JOB_WAIT_SECONDS + WAIT_MARGIN_SECONDS)
        codes["collect"] = self.p.run(["bash", LIFECYCLE, "collect-job", job], COLLECT_SECONDS)
        pod = next(iter(self.pod_objects(job)), None)
        if pod is None:
            return "pod_not_ended"
        trial["pod"] = pod_fields(pod)
        trial["containers"] = {name: container_state(pod, name) for name in CONTAINERS}
        return None if trial["pod"]["phase"] in ("Succeeded", "Failed") else "pod_not_ended"

    def await_producer(self, job, job_applied):
        """Step 2: poll every 2 s, for at most 300 s, until the producer container runs or has ended.

        Returns (when a poll first saw it, when the last poll that did not see it started), or None. When the first poll already sees it,
        the second value is the time of the Job apply, which is earlier than any start.
        """
        path = self.p.private / f"{job}-pods.json"
        previous = self.p.command_deadline
        self.p.command_deadline = job_applied + START_CAP_SECONDS
        not_seen = job_applied
        try:
            while self.monotonic() - job_applied < START_CAP_SECONDS:
                asked = self.monotonic()
                if not self.p.run(["kubectl", "get", "pods", "-n", "parchwell", "-l", f"job-name={job}", "-o", "json",
                                   "--request-timeout=30s"], 30, output=path, maximum=4 * MIB):
                    try:
                        pods = self.consumer().strict_json(path.read_bytes())["items"]
                        found = any((container_fields(pod, "producer") or {}).get("state") in ("running", "terminated") for pod in pods)
                    except Exception:  # an unreadable list is a poll that did not see the producer
                        found = False
                    if found:
                        return self.monotonic(), not_seen
                not_seen = asked
                if job_applied + START_CAP_SECONDS - self.monotonic() <= k02.c06.TERMINATION_RESERVE:
                    break  # Phase.run would refuse every further command, so stop instead of spinning until the cap
                self.sleep(START_POLL_SECONDS)
        finally:
            self.p.command_deadline = previous
        return None

    def apply_policy(self, phase, job, policy):
        """Apply the stall policy and read it back. True only when the read shows a policy of that name."""
        address = unwrap(self.p.read("ephemeral-output.json")["private_endpoint_ips"])["eventhubs"]
        path = self.p.private / f"policy-{job}.json"
        self.write(path, json.dumps(stall_policy(job, phase["run_id"], address)) + "\n")
        policy["confirmed"] = False
        if self.p.run(["kubectl", "apply", "-f", str(path), "--request-timeout=30s"], 60):
            return False
        policy["applied_utc"] = stamp(self.utcnow())
        found = self.p.private / f"policy-{job}-applied.json"
        if self.p.run(["kubectl", "get", "networkpolicy", policy["name"], "-n", "parchwell", "-o", "json", "--request-timeout=30s"], 30,
                      output=found, maximum=MIB):
            return False
        try:
            policy["confirmed"] = self.consumer().strict_json(found.read_bytes())["metadata"]["name"] == policy["name"]
        except Exception:  # an unreadable answer confirms nothing
            return False
        return policy["confirmed"]

    def delete_policy(self, policy):
        """Delete the policy and confirm it is gone: the read succeeds and returns nothing. A policy that may remain sets the safety stop."""
        name = policy["name"]
        self.p.run(["kubectl", "delete", "networkpolicy", name, "-n", "parchwell", "--ignore-not-found", "--wait=true", "--timeout=60s",
                    "--request-timeout=30s"], 60)
        found = self.p.private / f"{name}-deleted.json"
        found.unlink(missing_ok=True)
        code = self.p.run(["kubectl", "get", "networkpolicy", name, "-n", "parchwell", "--ignore-not-found", "-o", "json",
                           "--request-timeout=30s"], 30, output=found, maximum=MIB)
        gone = not code and found.is_file() and not found.read_bytes().strip()
        policy["delete_confirmed"] = gone
        if gone:
            policy["deleted_utc"] = stamp(self.utcnow())
            return
        state = self.p.state()
        state["safety_stop"] = True
        self.p.save_state(state)
        print(f"safety_stop: network policy {name} may remain", flush=True)

    def read_publication(self, number, phase, trial):
        """Step 5: download what the publisher uploaded, within 300 s, and judge the journal."""
        job, pod = trial["job"], trial["pod"]
        prefix = f"{phase['run_id']}/{phase['phase'].upper()}/r{number}/producer-subject/{pod['name']}/"
        deadline = self.monotonic() + BLOB_CAP_SECONDS
        blobs = {}
        for name, maximum in (("registration.json", MIB), ("manifest.json", MIB), ("completion.json", MIB),
                              ("journal.jsonl", SUBJECT_BOUNDS["max_journal_bytes"])):
            blobs[name] = self.p.download_blob(prefix + name, self.p.private / f"{job}-{name}", maximum, deadline,
                                               container=RECORD_CONTAINER)

        def document(name):
            try:
                found = self.consumer().strict_json(blobs[name]) if blobs[name] is not None else None
            except Exception:  # an unreadable object is an absent one
                return None
            return found if isinstance(found, dict) else None

        manifest, receipt = document("manifest.json"), document("completion.json")
        self.journal_bytes = blobs["journal.jsonl"]
        identity = {"run_id": phase["run_id"], "scenario_id": self.scenario_id, "configuration_id": phase["configuration"],
                    "phase": phase["phase"], "repeat": number, "job_name": job, "pod_name": pod["name"], "pod_uid": pod["uid"],
                    "source_commit": phase["source_commit"]}
        evidence = journal_evidence(blobs["journal.jsonl"], blobs["manifest.json"], manifest, receipt, identity,
                                    (trial["containers"] or {}).get("producer"), trial["stall_mode"], self.consumer().strict_json)
        published = manifest or {}
        trial["publication"] = {
            "registration": blobs["registration.json"] is not None, "completion": blobs["completion.json"] is not None,
            "journal_valid": evidence.pop("journal_valid"),
            **{key: published.get(key) for key in ("journal_status", "journal_bytes", "producer_process", "oom_kill_before",
                                                   "oom_kill_after")}}
        trial.update(evidence)
