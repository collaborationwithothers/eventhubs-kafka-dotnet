"""The K03 heap-limit cluster trial: at which queue limit does the default .NET heap limit get a producer killed and a lowered one not?

Each trial is one producer subject Job of scenario K03-heap-limit, run as an `after_warmup` trial of the producer smoke
(k03_producer_smoke.py): the Job is applied, its delivery to Event Hubs is stalled by a NetworkPolicy after the warm-up, and
the pod's ending and published journal are read. The sequence of trials, their end states and their validity are set by plan
k03-heap-cluster-trial (issue 1024, revision 2), sections 4.3 to 4.7; docs/operations/k03-heap-cluster-trial.md describes the
commands and the evidence. It judges nothing and publishes no result. The workflow alone creates and deletes every Job, pod
and policy (ADR-020).
"""
import importlib.util
import json
import sys
from datetime import timedelta
from pathlib import Path


def load_heap_trial():
    """The first trial's module, loaded by path, for the journal's registration and memory keys. It loads the producer smoke."""
    module = sys.modules.get("parchwell_k03_heap_trial")
    if module is None:
        spec = importlib.util.spec_from_file_location("parchwell_k03_heap_trial", Path(__file__).with_name("k03_heap_trial.py"))
        module = importlib.util.module_from_spec(spec)
        sys.modules["parchwell_k03_heap_trial"] = module
        spec.loader.exec_module(module)
    return module


heap = load_heap_trial()
smoke = heap.smoke

SCENARIO = "K03-heap-limit"
DIALECT = "k03_heap_cluster_trial"
STATE_KEY = "k03_heap_cluster_trial"
ARTIFACT = "k03-heap-cluster-trial"
MIB = heap.MIB
POD_LIMIT_MIB = 512
POD_LIMIT_BYTES = POD_LIMIT_MIB * MIB
DEFAULT_PERCENT = heap.DEFAULT_HEAP_PERCENT
HEAP_VARIABLE = heap.HEAP_VARIABLE
STALL_MODE = "after_warmup"
# The queue limits in MiB, each with its lowered percent: the smallest whole percent whose limit is at least 24 MiB above the
# queue limit (plan 4.4).
LOWERED = {208: 46, 212: 47, 216: 47, 220: 48, 224: 49}
# Trial 1: a heap limit below its queue limit, to see what a managed out-of-memory error leaves behind.
OOM_CASE = (224, 40)
PAIRS = 5  # the scenario's repeat count
ROUNDS = PAIRS
MAX_TRIALS = 31  # the largest `repeat` the chart takes
# Each run creates its own Data Sender grant, which can take this long to act (docs/operations/k03-producer-run.md).
GRANT_WAIT_SECONDS = 600

END_STATES = ("killed", "managed_oom", "completed", "other")
STATUSES = ("separated", "failed", "unsettled")
OUTCOMES = ("separated", "none_separated", "unsettled")
REASONS = ("not_observed", "end_state_other", "journal_invalid", "publisher_failed", "policy_invalid", "warmup_missing",
           "delivered", "cgroup_mismatch", "queue_limit_mismatch", "heap_limit_mismatch")

BOUNDS = {
    **smoke.SUBJECT_BOUNDS, "memory_limit_mib": POD_LIMIT_MIB, "stall_mode": STALL_MODE,
    "queue_limits_kbytes": [queue * 1024 for queue in LOWERED], "lowered_percents": list(LOWERED.values()),
    "oom_queue_limit_kbytes": OOM_CASE[0] * 1024, "oom_percent": OOM_CASE[1], "default_percent": DEFAULT_PERCENT,
    "pairs": PAIRS, "max_trials": MAX_TRIALS, "grant_wait_seconds": GRANT_WAIT_SECONDS,
    "start_poll_seconds": smoke.START_POLL_SECONDS, "start_cap_seconds": smoke.START_CAP_SECONDS,
    "policy_delay_seconds": smoke.POLICY_DELAY_SECONDS, "applied_late_seconds": smoke.APPLIED_LATE_SECONDS,
    "job_wait_seconds": smoke.JOB_WAIT_SECONDS, "wait_margin_seconds": smoke.WAIT_MARGIN_SECONDS,
    "collect_seconds": smoke.COLLECT_SECONDS, "blob_cap_seconds": smoke.BLOB_CAP_SECONDS,
    "trial_worst_case_seconds": smoke.TRIAL_WORST_CASE_SECONDS, "run_budget_seconds": smoke.RUN_BUDGET_SECONDS}

# Closed shapes of the evidence file (plan 4.7).
LIMIT_SHAPE = dict.fromkeys(("queue_limit_kbytes", "heap_limit_percent", "status", "separating_pairs"))
TRIAL_SHAPE = {
    **dict.fromkeys(("trial", "case", "round", "queue_limit_kbytes", "heap_limit_percent", "job", "outcome", "reason", "valid",
                     "end_state", "queue_full", "survived", "accepted", "first_queue_full_ms", "last_record_ms",
                     "managed_out_of_memory_record")),
    "reasons": [None], "rejections": smoke.MAP, "client_errors": smoke.MAP,
    **{key: smoke.TRIAL_SHAPE[key] for key in ("policy", "pod", "containers", "publication")},
    "registration": {**dict.fromkeys(heap.REGISTRATION_KEYS), "gc_environment": smoke.MAP},
    "memory": {"rows": None, "last": dict.fromkeys(heap.MEMORY_KEYS), "maximum": dict.fromkeys(heap.MEMORY_KEYS)}}


def case_name(queue_mib, percent):
    return f"q{queue_mib}-default" if percent is None else f"q{queue_mib}-h{percent}"


def journal_facts(content, strict_json):
    """What the trial reads from the published journal itself. Times ending in `_ms` count from the `window_start` record."""
    records = smoke.parse_journal(content, strict_json)[0] if content is not None else []
    registration = records[0] if records and records[0]["kind"] == "registration" else {}
    start = next((smoke.parse_time(record.get("written_utc")) for record in records if record["kind"] == "window_start"), None)

    def since_start(record):
        at = smoke.parse_time(record.get("written_utc")) if record is not None else None
        return None if start is None or at is None else (at - start) // timedelta(milliseconds=1)

    accepted, rejections, errors, first_full, out_of_memory, warmup, delivered, rows = 0, {}, {}, None, False, False, False, []
    for record in records:
        kind, index = record["kind"], smoke.integer(record.get("index"))
        of_window = index is not None and index >= 0
        if kind == "accepted" and of_window:
            accepted += 1
        elif kind == "synchronous_rejection" and of_window:
            code = smoke.name_of(record.get("error_code"))
            rejections[code] = rejections.get(code, 0) + 1
            if code == smoke.QUEUE_FULL and first_full is None:
                first_full = record
        elif kind == "terminal" and record.get("error_code") == smoke.NO_ERROR:
            warmup = warmup or index == smoke.WARMUP_INDEX
            delivered = delivered or of_window
        elif kind == "client_error":
            code = smoke.name_of(record.get("error_code"))
            errors[code] = errors.get(code, 0) + 1
        elif kind == "managed_out_of_memory":
            out_of_memory = True
        elif kind == "memory":
            rows.append({key: smoke.integer(record.get(key)) for key in heap.MEMORY_KEYS})
    environment = registration.get("gc_environment")
    settings = registration.get("effective_settings")
    return {
        "accepted": accepted, "rejections": rejections, "client_errors": errors, "queue_full": first_full is not None,
        "first_queue_full_ms": since_start(first_full),
        "last_record_ms": max((at for at in map(since_start, records) if at is not None), default=None),
        "managed_out_of_memory_record": out_of_memory, "warmup_delivered": warmup, "delivered": delivered,
        "producer_ended": bool(records) and records[-1]["kind"] == "producer_end",
        "queue_setting": settings.get("queue.buffering.max.kbytes") if isinstance(settings, dict) else None,
        "registration": {**{key: registration.get(key) for key in heap.REGISTRATION_KEYS},
                         "gc_environment": environment if isinstance(environment, dict) else None},
        "memory": {"rows": len(rows), "last": rows[-1] if rows else dict.fromkeys(heap.MEMORY_KEYS),
                   "maximum": {key: smoke.largest(row[key] for row in rows) for key in heap.MEMORY_KEYS}}}


def end_state_of(producer, producer_ended):
    """The end state of plan 4.5, from the `producer` container's status and whether its journal ends with `producer_end`."""
    reason, code = (producer or {}).get("reason"), (producer or {}).get("exit_code")
    if reason == "OOMKilled":
        return "killed"
    if code == 70:
        return "managed_oom"
    return "completed" if code == 0 and producer_ended else "other"


def reasons_of(trial, facts, end_state):
    """Every reason of plan 4.6 that applies to an observed trial, in the plan's order."""
    publication, policy = trial["publication"] or {}, trial["policy"] or {}
    publisher = (trial["containers"] or {}).get("publisher") or {}
    percent, registration = trial["heap_limit_percent"], facts["registration"]
    expected_heap = POD_LIMIT_BYTES * (DEFAULT_PERCENT if percent is None else percent) // 100
    expected_variables = {} if percent is None else {HEAP_VARIABLE: f"0x{percent:02X}"}
    heap_bytes = smoke.integer(registration["gc_total_available_memory_bytes"])
    failed = (
        ("end_state_other", end_state == "other"),
        ("journal_invalid", publication.get("journal_valid") is not True),
        ("publisher_failed", publisher.get("exit_code") != 0
         or publication.get("oom_kill_after") != publication.get("oom_kill_before")),
        ("policy_invalid", policy.get("confirmed") is not True or policy.get("applied_late") is not False
         or policy.get("delete_confirmed") is not True),
        ("warmup_missing", not facts["warmup_delivered"]),
        ("delivered", facts["delivered"]),
        ("cgroup_mismatch", registration["cgroup_v2"] is not True or registration["memory_max"] != POD_LIMIT_BYTES),
        ("queue_limit_mismatch", facts["queue_setting"] != str(trial["queue_limit_kbytes"])),
        ("heap_limit_mismatch", registration["gc_environment"] != expected_variables or heap_bytes is None
         or abs(heap_bytes - expected_heap) > heap.HEAP_TOLERANCE_BYTES),
    )
    return [name for name, found in failed if found]


def separates(default, lowered):
    """True when the pair ended as the trial looks for: the default is killed and the lowered limit survives, both valid."""
    return separating_end(default) and separating_end(lowered)


def separating_end(trial):
    if not trial or not trial["valid"]:
        return False
    return trial["end_state"] == "killed" if trial["heap_limit_percent"] is None else trial["survived"]


def limit_results(trials):
    """One entry for each queue limit, with its `status` (plan 4.4). Trial 1 belongs to no limit."""
    found = []
    for queue, percent in LOWERED.items():
        mine = [trial for trial in trials if trial["round"] is not None and trial["queue_limit_kbytes"] == queue * 1024]
        pairs = 0
        for number in range(1, ROUNDS + 1):
            pair = {trial["heap_limit_percent"] is None: trial for trial in mine if trial["round"] == number}
            pairs += separates(pair.get(True), pair.get(False))
        status = ("separated" if pairs >= PAIRS else
                  "failed" if any(trial["valid"] and not separating_end(trial) for trial in mine) else "unsettled")
        found.append({"queue_limit_kbytes": queue * 1024, "heap_limit_percent": percent, "status": status,
                      "separating_pairs": pairs})
    return found


def outcome_of(limits):
    if any(limit["status"] == "separated" for limit in limits):
        return "separated"
    return "none_separated" if all(limit["status"] == "failed" for limit in limits) else "unsettled"


class Smoke(smoke.Smoke):
    """The sequence of plan 4.4, with the producer smoke's trial steps."""

    scenario_id = SCENARIO

    # -- commands ---------------------------------------------------------------------------------------------------

    def prepare(self):
        return self.p.prepare_shared(SCENARIO, "C0", "C0", "k03h", purpose="k03_heap_cluster_trial", run_kind="smoke")

    def run(self, queue_limits=tuple(LOWERED), rounds=ROUNDS, oom_trial=True, grant_wait_seconds=GRANT_WAIT_SECONDS):
        """Run the sequence and save each trial before the next starts. Returns 0 when the outcome settles the question.

        The rehearsal runs one queue limit for one round, without trial 1, and waits for no grant.
        """
        phase = self.p.read("phase.json")
        permissions = {verb: self.permission(verb) for verb in smoke.VERBS}
        self.save("permissions", permissions)
        trials = []
        if all(answer == "yes" for answer in permissions.values()):
            self.sleep(grant_wait_seconds)
            self.sequence(phase, trials, queue_limits, rounds, oom_trial)
        return int(outcome_of(limit_results(trials)) == "unsettled")

    def sequence(self, phase, trials, queue_limits, rounds, oom_trial):
        # The budget starts after the wait.
        started = self.monotonic()

        def run_one(queue, percent, number):
            """The trial's record, or None when no further trial may start."""
            if (len(trials) >= MAX_TRIALS or self.consumer().safety_stop()
                    or self.monotonic() - started + smoke.TRIAL_WORST_CASE_SECONDS > smoke.RUN_BUDGET_SECONDS):
                return None
            trial = self.run_trial(len(trials) + 1, phase, queue, percent, number)
            trials.append(trial)
            self.save("trials", trials)
            return trial

        if oom_trial and run_one(*OOM_CASE, None) is None:
            return
        candidates = []
        for queue in queue_limits:
            default = run_one(queue, None, 1)
            lowered = default and run_one(queue, LOWERED[queue], 1)
            if lowered is None:
                return
            if separates(default, lowered):
                candidates.append(queue)
        for queue in candidates:
            for number in range(2, rounds + 1):
                default = run_one(queue, None, number)
                if default is None:
                    return
                if not separating_end(default):
                    break
                lowered = run_one(queue, LOWERED[queue], number)
                if lowered is None:
                    return
                if not separating_end(lowered):
                    break
            else:
                return

    def collect(self):
        try:
            phase = self.p.read("phase.json")
            try:
                block = self.p.state().get(STATE_KEY)
            except (OSError, ValueError, KeyError, TypeError, UnicodeError, self.failure):
                block = None
            block = block if isinstance(block, dict) else {}
            trials = [smoke.closed_copy(trial, TRIAL_SHAPE) for trial in block.get("trials", []) if isinstance(trial, dict)]
            permissions = block.get("permissions") if isinstance(block.get("permissions"), dict) else {}
            limits = limit_results(trials)
            document = {
                "dialect": DIALECT, "schema_version": 1, "run_id": phase["run_id"], "source_commit": phase["source_commit"],
                "scenario": SCENARIO, "bounds": BOUNDS,
                "permissions": {verb: permissions.get(verb) if permissions.get(verb) in ("yes", "no") else None
                                for verb in smoke.VERBS},
                "outcome": outcome_of(limits), "limits": [smoke.closed_copy(limit, LIMIT_SHAPE) for limit in limits],
                "trials": trials}
            directory = self.p.artifacts / ARTIFACT
            directory.mkdir(mode=0o700, exist_ok=True)
            self.write(directory / f"{ARTIFACT}.json", json.dumps(document, sort_keys=True, indent=2, allow_nan=False) + "\n")
            self.write(directory / f"{ARTIFACT}.md", markdown(document))
            return 0
        except (OSError, ValueError, KeyError, TypeError, UnicodeError, self.failure) as error:
            print("k03_heap_cluster_trial collect failed: " + type(error).__name__, flush=True)
            return 1

    # -- records ----------------------------------------------------------------------------------------------------

    def save(self, key, value):
        state = self.p.state()
        state.setdefault(STATE_KEY, {})[key] = value
        self.p.save_state(state)

    # -- one trial --------------------------------------------------------------------------------------------------

    def subject(self, trial):
        return {"memory_limit_mib": POD_LIMIT_MIB, "stall_mode": STALL_MODE, "queue_limit_kbytes": trial["queue_limit_kbytes"],
                "heap_limit_percent": trial["heap_limit_percent"]}

    def new_trial(self, number, phase):
        """A trial with every key of the evidence file, and the keys the smoke's steps read and fill."""
        trial = dict.fromkeys((*smoke.TRIAL_SHAPE, *TRIAL_SHAPE))
        trial.update(trial=number, stall_mode=STALL_MODE, memory_limit_mib=POD_LIMIT_MIB, outcome="not_attempted",
                     job=self.job_name(phase, number), queue_limit_kbytes=self.case[0] * 1024, heap_limit_percent=self.case[1])
        return trial

    def run_trial(self, number, phase, queue, percent, pair):
        self.case, self.journal_bytes = (queue, percent), None
        trial = self.trial(number, phase)  # the smoke's steps: it deletes the policy and the Job on every path out
        trial.update(case=case_name(queue, percent), round=pair)
        self.judge(trial)
        print(f"trial {number} {trial['case']}: end_state={trial['end_state']} valid={trial['valid']} "
              f"{','.join(trial['reasons'])}", flush=True)
        return trial

    def judge(self, trial):
        """Fill the end state, the validity and what the journal holds (plan 4.5 and 4.6)."""
        if trial["outcome"] != "observed":
            trial.update(valid=False, reasons=["not_observed"], end_state=None, queue_full=False, survived=False,
                         registration=None, memory=None)
            return
        facts = journal_facts(self.journal_bytes, self.consumer().strict_json)
        end_state = end_state_of((trial["containers"] or {}).get("producer"), facts["producer_ended"])
        reasons = reasons_of(trial, facts, end_state)
        trial.update({key: value for key, value in facts.items() if key in TRIAL_SHAPE})
        trial.update(valid=not reasons, reasons=reasons, end_state=end_state,
                     survived=end_state == "completed" and facts["queue_full"])


# -- the table ----------------------------------------------------------------------------------------------------------


def markdown(document):
    """The evidence as one row for each trial, then the invalid trials, the queue limits and the outcome."""
    def yes(value):
        return "-" if value is None else "yes" if value else "no"

    def shown(value):
        return "-" if value is None else str(value)

    columns = ("trial", "case", "round", "valid", "end_state", "queue full", "survived", "accepted", "first queue full ms",
               "last record ms", "greatest memory_peak MiB", "last gen0", "last gen1", "last gen2", "managed_oom record")
    lines = ["| " + " | ".join(columns) + " |", "|" + "---|" * len(columns)]
    for trial in document["trials"]:
        memory = trial["memory"] or {}
        peak = (memory.get("maximum") or {}).get("memory_peak")
        cells = (trial["trial"], trial["case"], shown(trial["round"]), yes(trial["valid"]), shown(trial["end_state"]),
                 yes(trial["queue_full"]), yes(trial["survived"]), shown(trial["accepted"]),
                 shown(trial["first_queue_full_ms"]), shown(trial["last_record_ms"]),
                 "-" if peak is None else f"{peak / MIB:.1f}",
                 *(shown((memory.get("last") or {}).get(f"gc_gen{generation}_collections")) for generation in range(3)),
                 yes(trial["managed_out_of_memory_record"]))
        lines.append("| " + " | ".join(map(str, cells)) + " |")
    lines.append("")
    lines += [f"Invalid: trial {trial['trial']} {trial['case']}: {', '.join(trial['reasons'])}"
              for trial in document["trials"] if not trial["valid"]]
    lines += [f"Queue limit {limit['queue_limit_kbytes']} KiB against {limit['heap_limit_percent']} percent: "
              f"{limit['status']}, {limit['separating_pairs']} separating pairs" for limit in document["limits"]]
    lines.append(f"Outcome: {document['outcome']}")
    return "\n".join(lines) + "\n"
