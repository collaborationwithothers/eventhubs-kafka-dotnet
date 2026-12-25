# K03 producer run

`K03-producer` runs the [K03 producer subject](k03-producer-subject.md) five times in each of two phases and then judges the phase.
The two phases differ only in the producer's memory limit.
The scenario workflow does not offer `K03-producer` yet, so only the rehearsal and the tests run this path.

`K03-producer` is the harness name for the producer half of inventory item K03, not a new inventory item.
The design is plan k03-producer-run (issue 982, revision 2).

## Phases

| Phase | Producer memory limit |
|---|---|
| `C0` | 4096 MiB |
| `C1` | 512 MiB |

Both limits are the values of `scenarios/K03-producer/scenario.yaml`, and a test compares them with the run module's.

## Repeats

`phase.py run-repeats` sends this scenario to `infra/scripts/phase/k03_producer_run.py`.
The module reuses the policy, polling, pod and cleanup steps of the [producer smoke](k03-producer-smoke.md).
It runs repeats 1 to 5 in order, each as an `after_warmup` trial: the delivery to Event Hubs is blocked after the producer's warm-up.
No repeat is replaced or retried.
It reads no journal, and it gives no ending and no verdict.

Before repeat 1 the module checks three NetworkPolicy permissions.
It then waits 600 s.
Each phase creates a new Data Sender role grant, and such a grant "can take up to 10 minutes" to take effect
([Azure RBAC troubleshooting](https://learn.microsoft.com/en-us/azure/role-based-access-control/troubleshooting#symptom---role-assignment-changes-are-not-being-detected), read 2026-12-23).
600 s is a policy value, not a measurement.
The phase budget of 12000 s starts after the wait.

A repeat is not attempted when a permission is missing, when the safety stop is set or when the budget left is below one repeat's worst case.

## Records

Each repeat adds one record to `modes` in `phase-status.json`, with `mode` `producer-subject`.

| `outcome` | Meaning |
|---|---|
| `complete` | the pod ended and succeeded |
| `failed` | the pod ended and did not succeed; a producer that was killed gives this |
| `unknown` | the producer did not start, or the pod did not end |
| `render_failed`, `apply_failed` | the Job or the policy was not rendered or applied |
| `collect_error` | the pod's diagnostics were not collected |
| `not_attempted` | the repeat did not run; `reason` says why |

The record's `producer_subject` object holds what the judge cannot read from the publisher's files: the pod's name, UID and reason, each
container's end, and whether the policy was confirmed, deleted and late.
The step exits 1 when any repeat was not observed.

## Policy cleanup

Each repeat deletes its NetworkPolicy and confirms that it is gone, on every path out.
A delete that is not confirmed sets the safety stop, so no later repeat runs.
The workflow step that deletes the Jobs (`delete-workload`) first deletes every policy of the run and lists them.
It deletes the Jobs whatever that gave.
The step fails when a policy remains, when the policy list cannot be read or when the Job delete fails.
A failed policy delete command alone does not fail it, if the list then shows no policy.

## Judge

The phase judge is the Job `<run_id>-<lowercase phase>-judge`, which runs the verifier with `--producer-subject-judge`.
The chart passes it the five repeats' `producer_subject` objects as `runtime.producer_subject_repeats`.
A repeat with no record is passed with `observed` false.
The judge reads each pod's files from the `ledger` container and writes `candidate.json`, then `judge-completion.json`.
It exits 1 when the phase is not `complete_valid`.

## Evidence archive

[Archive smoke](archive-smoke.md), "Phase evidence retention", describes what is kept.

## Rehearsal

[Rehearsal](rehearsal.md), "The K03 producer rehearsal", describes the local run.
It is never evidence.
