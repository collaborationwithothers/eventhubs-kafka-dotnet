"""The K03-producer and K03-heap-limit scenario runs: five repeats of the producer subject, with its delivery to Event Hubs stalled.

Each repeat is an `after_warmup` trial of the producer smoke (k03_producer_smoke.py), which this module extends for the trial's policy,
polling, pod reads and cleanup. It reads no journal: the phase judge in the verifier does that. What the judge cannot see, the pod's end
and the policy's state, this module records per repeat and hands to the judge Job. It gives no ending and no verdict.

In K03-producer, C0 and C1 differ only in the producer container's memory limit. In K03-heap-limit, they differ only in the producer's
.NET garbage collector (GC) heap hard limit. The sequence, the role grant wait and the records are the same for both scenarios and are
set by plan k03-producer-run (issue 982, revision 2), sections 3D.1 to 3D.3; the K03-heap-limit values are set by plan
k03-heap-limit-run (issue 1024, revision 2), section 4.4. docs/operations/k03-producer-run.md describes them.
"""
import importlib.util
import json
import sys
from pathlib import Path


def load_smoke():
    """The producer smoke module, loaded by path as that module loads the K02 smoke, once per process."""
    module = sys.modules.get("parchwell_k03_producer_smoke")
    if module is None:
        spec = importlib.util.spec_from_file_location("parchwell_k03_producer_smoke", Path(__file__).with_name("k03_producer_smoke.py"))
        module = importlib.util.module_from_spec(spec)
        sys.modules["parchwell_k03_producer_smoke"] = module
        spec.loader.exec_module(module)
    return module


smoke = load_smoke()

STALL_MODE = "after_warmup"
# The chart's `runtime.producer_subject` of each scenario and configuration; a test compares these with both scenario.yaml files.
# A null heap limit is the runtime's default: the producer then has no heap limit variable.
SUBJECTS = {
    "K03-producer": {"C0": {"memory_limit_mib": 4096, "stall_mode": STALL_MODE},
                     "C1": {"memory_limit_mib": 512, "stall_mode": STALL_MODE}},
    "K03-heap-limit": {
        "C0": {"memory_limit_mib": 512, "stall_mode": STALL_MODE, "queue_limit_kbytes": 217088, "heap_limit_percent": None},
        "C1": {"memory_limit_mib": 512, "stall_mode": STALL_MODE, "queue_limit_kbytes": 217088, "heap_limit_percent": 47}}}
REPEATS = (1, 2, 3, 4, 5)
# A policy value, not a measurement: each phase creates its own Data Sender grant, and Azure documents that a role assignment can take
# up to 10 minutes to take effect (plan 3D.2, source P8).
GRANT_WAIT_SECONDS = 600
# The record outcome of a trial that did not reach the end of its pod, by the smoke's reason. Every other reason is `not_attempted`.
FAILED_OUTCOMES = {"render_failed": "render_failed", "policy_apply_failed": "apply_failed", "apply_failed": "apply_failed",
                   "producer_not_started": "unknown", "pod_not_ended": "unknown"}


def text_or_none(value):
    """The judge refuses an empty or non-text value, so anything else is absent."""
    return value if isinstance(value, str) and value.strip() else None


def evidence_of(repeat, trial=None):
    """The closed object of plan 3C.2 for one repeat. A repeat that ran nothing gives `observed` false, nulls and false booleans."""
    trial = trial or {}
    pod, policy = trial.get("pod") or {}, trial.get("policy") or {}
    evidence = {"repeat": repeat, "observed": trial.get("outcome") == "observed",
                "pod_name": text_or_none(pod.get("name")), "pod_uid": text_or_none(pod.get("uid")),
                "pod_reason": text_or_none(pod.get("reason"))}
    for name in smoke.CONTAINERS:
        state = (trial.get("containers") or {}).get(name) or {}
        ended = state if state.get("state") == "terminated" else {}
        evidence[name + "_reason"] = text_or_none(ended.get("reason"))
        evidence[name + "_exit_code"] = smoke.integer(ended.get("exit_code"))
    evidence.update(policy_confirmed=policy.get("confirmed") is True, policy_deleted=policy.get("delete_confirmed") is True,
                    policy_late=policy.get("applied_late"))
    return evidence


def repeat_evidence(modes):
    """The judge's `RepeatEvidence`: compact JSON of five objects, repeat 1 to 5, from the phase's records."""
    saved = {record.get("repeat"): record.get("producer_subject") for record in modes if record.get("mode") == smoke.MODE}
    return json.dumps([saved.get(repeat) or evidence_of(repeat) for repeat in REPEATS], separators=(",", ":"))


class Run(smoke.Smoke):
    """The five repeats of one phase of either scenario, with the smoke's trial steps."""

    def run(self, repeats=REPEATS, grant_wait_seconds=GRANT_WAIT_SECONDS):
        """Run the phase's repeats in order and save each before the next starts. Returns 1 when any repeat was not observed.

        The rehearsal runs only repeat 1 and waits for no grant; the workflow runs all five.
        """
        phase = self.p.read("phase.json")
        permissions = [self.permission(verb) for verb in smoke.VERBS]
        permitted = all(answer == "yes" for answer in permissions)
        if permitted:
            self.sleep(grant_wait_seconds)
        # The budget starts after the wait.
        started, exhausted, observed = self.monotonic(), False, []
        for number in REPEATS:
            self.codes = {}
            if not permitted:
                trial = self.not_attempted(number, phase, "network_policy_not_permitted")
            elif self.consumer().safety_stop():
                trial = self.not_attempted(number, phase, "safety_stop")
            elif number not in repeats:
                trial = self.not_attempted(number, phase, "run_not_started")
            else:
                exhausted = exhausted or self.monotonic() - started + smoke.TRIAL_WORST_CASE_SECONDS > smoke.RUN_BUDGET_SECONDS
                trial = self.not_attempted(number, phase, "run_budget_exhausted") if exhausted else self.trial(number, phase)
            self.save_repeat(number, trial)
            observed.append(trial["outcome"] == "observed")
        return int(not all(observed))

    def subject(self, trial):
        """The chart's `runtime.producer_subject`: the same for every repeat of a phase."""
        phase = self.p.read("phase.json")
        return dict(SUBJECTS[phase["scenario"]][phase["configuration"]])

    def new_trial(self, number, phase):
        trial = dict.fromkeys(smoke.TRIAL_SHAPE)
        trial.update(trial=number, stall_mode=STALL_MODE, memory_limit_mib=SUBJECTS[phase["scenario"]][phase["configuration"]]["memory_limit_mib"], outcome="not_attempted",
                     job=self.job_name(phase, number))
        return trial

    def read_publication(self, number, phase, trial):
        """Nothing: the phase judge reads the publisher's objects, so the run does not download them (plan 3D.2, steps 1 to 4 and 6)."""

    def save_repeat(self, number, trial):
        """Add the repeat's record to `modes`, in the shape `Phase.run_mode` writes, with its pod evidence."""
        codes = self.codes
        if trial["outcome"] == "observed":
            outcome = "complete" if trial["pod"]["phase"] == "Succeeded" else "failed"  # a killed producer gives `failed`
        else:
            outcome = FAILED_OUTCOMES.get(trial["reason"], "not_attempted")
        record = {"job": trial["job"], "repeat": number, "mode": smoke.MODE,
                  **{step: codes.get(step) for step in ("render", "apply", "wait", "collect")}, "delete": None, "confirm": None,
                  "deadline": codes.get("deadline"), "outcome": outcome, "producer_subject": evidence_of(number, trial)}
        # As in run_mode: a collector exit of 1 is a gap in the diagnostics, and any other failure is a collection error.
        if codes.get("collect") == 1:
            record["collect_gap"] = True
        elif codes.get("collect") and outcome != "unknown":
            record["outcome"] = "collect_error"
        if trial["reason"]:
            record["reason"] = trial["reason"]
        state = self.p.state()
        state["modes"].append(record)
        self.p.save_state(state)
