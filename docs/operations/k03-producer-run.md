# K03 producer run

`K03-producer` and `K03-heap-limit` run the [K03 producer subject](k03-producer-subject.md) five times in each of two phases and then judge the phase.
In `K03-producer` the two phases differ only in the producer's memory limit.
In `K03-heap-limit` they differ only in the producer's .NET garbage collector (GC) heap hard limit.
`.github/workflows/scenario.yml` offers both, as "Dispatch" describes.

Both are harness names for inventory item K03, not new inventory items.
The design is plan k03-producer-run (issue 982, revision 2); for `K03-heap-limit`, plan k03-heap-limit-run (issue 1024, revision 2), section 4.4.

## Phases

| Scenario | Phase | Producer memory limit | Queue limit (`queue.buffering.max.kbytes`) | Heap hard limit |
|---|---|---|---|---|
| `K03-producer` | `C0` | 4096 MiB | baseline | the runtime's default |
| `K03-producer` | `C1` | 512 MiB | baseline | the runtime's default |
| `K03-heap-limit` | `C0` | 512 MiB | 217088 | the runtime's default |
| `K03-heap-limit` | `C1` | 512 MiB | 217088 | 47 percent |

The values are those of each scenario's `scenario.yaml`, and a test compares them with the run module's.
The run ID is `<lowercase scenario>-<run id>-<run attempt>`.

## Dispatch

A dispatch of `scenario.yml` with scenario `K03-producer` or `K03-heap-limit` runs `C0` in job `probe` and `C1` in job `full-C3`, and skips job `full-C0`, as K03 does.
Both jobs set `TF_VAR_k03_producer_topic_enabled` to `true`, so their environment has the `k03-producer` topic.
The artifacts' names start with `k03-producer-C0` and `k03-producer-C1`, or with `k03-heap-limit-C0` and `k03-heap-limit-C1`.
Dispatch once under [ADR-023](../adr/ADR-023.md#rehearsal-gate). Before Azure admission, `authorize` verifies the [rehearsal](rehearsal.md#the-gate) for the selected scenario in this run and attempt. Job `probe` checks the authorized proof before Azure login.

Job `full-C3` has one more cleanup for a network policy that job `C0` left.
Suppose job `probe` sends no image digests, for example because its runner is lost.
Job `full-C3` then skips its workload steps, `delete-workload` included.
It can also skip them after it receives the digests, when it fails before its step `credentials` succeeds.
Two steps before "Stop the cluster at dispatch end" cover both cases:

| Step | Runs when | What it does |
|---|---|---|
| `leftover_credentials` | the scenario is `K03-producer` or `K03-heap-limit`, step `credentials` did not succeed, and `azure_session` and `tools` did | `lifecycle.sh credentials` |
| `leftover_policies` | the scenario is one of the two and `leftover_credentials` succeeded | the policy cleanup, with run ID `<lowercase scenario>-<run id>-<run attempt>` |

For this, step `tools` of job `full-C3` also runs for the two scenarios when the workload does not.
A failure of either step fails the job, and the cluster is still stopped.
A failed rehearsal or authorization skips both Azure jobs, including this cleanup. After admission and route resolution, the fallback can run even if the cluster never started. In that case cleanup may fail (inferred, untested).
The workflow cannot cover the loss of job `C1`'s own runner.
A policy can then remain until the next run resets the namespace; Hari accepted this risk for `K03-producer` (plan k03-producer-run, risk R2) and, for one run, for `K03-heap-limit` (plan k03-heap-limit-run, risk R4).

## Repeats

`phase.py run-repeats` sends this scenario to `infra/scripts/phase/k03_producer_run.py`.
It sends `K03-heap-limit` there too, with the same sequence, grant wait, budget, records and cleanup.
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

[Rehearsal](rehearsal.md), "The K03 producer rehearsal" and "The K03 heap-limit rehearsal", describes the local run.
It is never evidence.
