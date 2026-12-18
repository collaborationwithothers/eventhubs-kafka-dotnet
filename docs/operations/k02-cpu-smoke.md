# K02 CPU smoke

The K02 CPU smoke runs a subject and a witness consumer member four times, with the subject's CPU limit at 1500, 400, 200 and 100 millicores, under the C-series load. It records how much CPU the subject used, how often its cgroup was throttled, what `Environment.ProcessorCount` and the thread pool reported, and whether the group lost partitions or raised errors. It is a diagnostic, not a scientific run, and it writes nothing under `results/`.

The smoke has no `expected.yaml` and produces no archive, judge or candidate. Its result decides the lower CPU limit (C1) of the K02 scenario plan, which is written after the result exists. Its run IDs start `k02s-`, and its telemetry carries `scenario_id` K02 and configuration C0.

The sequence, the bounds and the evidence file are set by plan k02-cpu-smoke of [issue 922](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922), revision 3, `items/922/plan-k02-cpu-smoke.md` at commit `d46b061b8f9b80e0948e636a21e74950329b0354` on branch `claude/922-plan`, sections 3B.2 to 3B.8 of revision 2 and R3.4 of revision 3. Revision 2 is approved in [approval 7760241445](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7760241445) and revision 3 in [approval 7785811152](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7785811152). The code is `infra/scripts/phase/k02_cpu_smoke.py`. It extends the [C06 static smoke](c06-static-smoke.md) module and reuses its readiness condition and pod reads. It replaces the record read, because this smoke also reads the `resource` and `processed` rows and the completion receipt.

## Commands

`phase.py` has three commands, each without an argument: `prepare-k02-cpu-smoke`, `run-k02-cpu-smoke` and `collect-k02-cpu-smoke`. `prepare` records scenario K02, phase C0 and configuration C0 with purpose `k02_cpu_smoke` and run kind `smoke`. `run` runs the consumer storage access check and then the four trials, and saves each trial in the phase state before the next starts. `collect` writes the evidence file from the saved trials.

## Trials and bounds

Trial n is repeat n of scenario K02, configuration C0. The subject's CPU limit is the trial's: 1500, 400, 200 and 100 millicores for trials 1 to 4. The witness keeps the chart's resources. The subject computes on the CPU for each message's 200 ms of processing time; the witness waits.

1. Render and apply the subject Job with the trial's limit (`consumer_cpu_limit_millicores`), then the witness Job. A failed render or apply ends the trial with `render_failed` or `apply_failed`.
2. Poll the record prefix every 5 s, for at most 300 s after the witness apply started, until the two members hold disjoint assignments that cover partitions 0 to 31. No poll other than the first starts when fewer than 6 s remain before the 300 s cap, because `Phase.run` refuses a command then. Otherwise the reason is `readiness_not_observed`. The cap is 300 s, not the 120 s of the C06 and C14 smokes, because a .NET start under a 100 millicore limit may be slow (inference; no start time under a limit is measured).
3. Read each Job's pods. Each must have exactly one pod in phase `Running`, or the trial is `not_attempted` with reason `pod_not_running`.
4. Run the load generator once (the `c01-consumer` profile: 4 offered attempts per second for 150 s). Its outcome and the load generator container's start and end time are kept. A load that does not complete does not end the trial.
5. Wait for the subject's Job to end and collect it, then the same for the witness, with the wait asked for the seconds left of 900 s after the witness apply (at least 1). `wait-job` gives up 60 s after the asked time and the command is stopped 90 s after it, so a wait can end up to 90 s later than asked, and so later than 900 s after the apply. The wait's exit code gives `job_end`: 0 `complete`, 1 `failed`, any other `unknown`.
6. Final read, within 300 s: each member's `registration.json`, record blobs, `completion.json` presence and `pods.json`.
7. Delete and confirm the subject and witness Jobs, in that order, on every path out. A failed delete sets the safety stop, and every later trial is `not_attempted` with reason `safety_stop`.

A trial whose steps 1 to 3 succeeded is `observed`, whatever steps 4 to 6 found. Any other trial is `not_attempted` with the reason of the step that stopped it, or `run_not_started`, `consumer_storage_access_not_ready`, `safety_stop` or `run_budget_exhausted`.

The bounds are configured caps, not measurements. The worst case of one trial is 4410 s (the sum of the caps, computed by script on 2026-12-15 for the plan). It counts the member waits as 900 s in total, so it does not include the margins of step 5, which add up to about 180 s per trial. The run has a budget of 16200 s: before a trial, if the time since `run` started plus 4410 s exceeds 16200 s, that trial and every later one are `not_attempted` with reason `run_budget_exhausted` and none of their Jobs is applied. The expected time was about 10 min per trial with the 360 s window of the 2026-12-16 runs (estimate, 2026-12-15, from that window plus readiness and collection; not measured); from pull request 1 of plan k02-run the packaged K02 window is 480 s, which adds about 2 min (estimate, 2026-12-17, from the 120 s difference).

Whether the load falls inside both members' windows is not guaranteed. The windows start before readiness, and the 150 s of load lies inside both only when the time from the later member's `Subscribe` to the start of the load is at most the window less 150 s: 210 s with the 360 s window of the 2026-12-16 runs, and 330 s with the 480 s window that pull request 1 of plan k02-run packages (computed by script). The evidence records each member's first resource row, which directly precedes its `Subscribe`, and the load generator container's start and end, so a reader can tell for each trial. Such a trial still counts as `observed`.

## Record read

The smoke reads each member's record blob as bytes 0 to L-1, where L is the `contentLength` that `az storage blob show` reported, with `az storage blob download --start-range 0 --end-range <L-1>` and no ETag precondition. A member appends a row every second and each append changes the blob's ETag, so the ETag-checked read of `Phase.download_blob` failed on most polls in run 49884512136 (167 of 197 record downloads, counted by script). Azure Storage updates the ETag "every time a write operation is performed on an object" ([Manage concurrency in Blob Storage](https://learn.microsoft.com/en-us/azure/storage/blobs/concurrency-manage), "Optimistic concurrency", read 2026-12-16). The rows of an append blob never change once written ([Understanding block blobs, append blobs, and page blobs](https://learn.microsoft.com/en-us/rest/api/storageservices/understanding-block-blobs--append-blobs--and-page-blobs), "About append blobs"), so the first L bytes are the same whenever they are read. This holds only while the range fits in the first request of the storage SDK that `az` uses. For a longer range the SDK locks the remaining chunks to the first response's ETag (`azure-storage-blob` `_download.py`, `_initial_request`, [`main`](https://github.com/Azure/azure-sdk-for-python/blob/main/sdk/storage/azure-storage-blob/azure/storage/blob/_download.py), read 2026-12-16), so the race would return. The SDK version bundled with CLI 2.93.0 and its single-request size were not read. A record blob of this smoke is far smaller than one request (inference; not measured). `registration.json` is written once and keeps the ETag-checked read.

## Evidence file

`collect` writes `k02-cpu-smoke.json` to `<artifacts>/k02-cpu-smoke/`: strict JSON, UTF-8, keys sorted, `dialect` `k02_cpu_smoke`, `schema_version` 1, with `run_id`, `source_commit`, `scenario` `K02`, `configuration` `C0`, `bounds`, `consumer_storage_access` (null when no trial was saved) and four trials.

A trial holds `trial`, `subject_cpu_limit_millicores`, `outcome`, `reason`, `subject_job`, `witness_job`, `readiness` (`outcome`, `polls`, `elapsed_seconds`, `last_condition` and `condition_counts`, the number of polls per condition `ready`, `list_failed`, `download_failed`, `row_invalid`, `member_count`, `not_assigned`, `overlap` and `coverage`; null when step 2 did not run), `loadgen` (`outcome`, `started_at`, `finished_at`; null when step 4 did not run) and `members` (`subject` and `witness`, each a member object, or null when its step 3 read did not happen).

A member object holds:

| Key | Meaning |
|---|---|
| `pod`, `pod_uid`, `node` | from step 3 |
| `registration` | the six registration keys `cgroup_v2`, `cpu_max`, `memory_max`, `processor_count`, `thread_pool_min_worker_threads`, `thread_pool_max_worker_threads`, or null when `registration.json` was not read or lacks one |
| `record_read` | null when every record blob was read, else `list_failed`, `download_failed` or `row_invalid` |
| `resource` | `rows`, and `first` and `last` (by `row_sequence`) with `event_utc`, `usage_usec`, `nr_periods`, `nr_throttled`, `throttled_usec` |
| `processed` | `rows`, and the smallest and largest `duration_microseconds` of `processing_ended_utc` minus `processing_started_utc` |
| `partition_events` | the numbers of `assigned`, `revoked` and `lost` rows |
| `consumer_errors` | `rows`, `fatal_rows` and the distinct `error_code` values (at most 64) |
| `completion_receipt` | whether `completion.json` exists |
| `job_end` | `complete`, `failed`, `unknown`, or null |
| `container`, `pod_phase`, `pod_reason` | the member container's state, reason and exit code, and the pod's `status.phase` and `status.reason` (for example `Evicted`), from `pods.json` |

A row of an unknown kind is ignored. A `resource` or `processed` row without the fields above, or with a value of the wrong type, makes the member's read `row_invalid`; its row-derived keys then hold what was read before the row. Counters that a cgroup file did not expose are null. The module writes no row, log or blob content into the evidence beyond these keys.

## Reading the counters

The counters are the kernel's cgroup v2 `cpu.stat` values for the member's own cgroup ([cgroup-v2.rst](https://github.com/torvalds/linux/blob/e1a93c1918306748a44cba93fdb3acc0cbfc2c68/Documentation/admin-guide/cgroup-v2.rst), `cpu.stat`: "All time durations are in microseconds"). The difference of `usage_usec` between `first` and `last`, divided by the microseconds between their `event_utc`, is the mean CPU in cores over the member's run. This states what the counters mean; it is not a result.

## Exit status

`run-k02-cpu-smoke` exits 1 when any trial is `not_attempted`, and 0 otherwise. Throttling, partition loss and consumer errors are findings, not failures. `collect-k02-cpu-smoke` writes the file from saved state even after a failed run, and exits 1 only when it cannot write it.

## Rehearsal

`PARCHWELL_SCENARIO=K02 python3 infra/scripts/phase/phase.py rehearse` rehearses this smoke, not a scenario, against a local Apache Kafka broker; [rehearsal](rehearsal.md) describes the runner. It shows that the module's sequence, the worker's CPU-bound path, the resource rows, the registration fields and the evidence file work end to end. It cannot show a CPU limit, throttling, the `workload` pool's cgroup files, `Environment.ProcessorCount` under a limit or pod status: the members run as host processes without a limit and read the runner host's own cgroup files, and the emulator writes no `pods.json`. A rehearsal is never evidence about K02.

The paragraph above describes the rehearsal until pull request 5 of plan k02-run merges. From that pull request, `Rehearsal K02` rehearses the K02 scenario, not this smoke, and its success also satisfies this smoke workflow's gate: `require_rehearsal` of `infra/scripts/phase/phase.py` matches the run title only.

## Workflow

`.github/workflows/k02-cpu-smoke.yml` runs the smoke. It is the C14 fencing smoke workflow with the K02 names. Its only trigger is `workflow_dispatch`, with one input, `confirm_cpu_smoke`, a boolean that must be true. Its `guard` step refuses a run that is not on `main`, without the confirmation or with a malformed Azure identifier. Its `smoke` job uses the `parchwell-scenarios` environment, and both jobs run in the `parchwell-ephemeral` concurrency group, so at most one ephemeral environment exists. The `prepare`, `smoke_run` and `collect` steps run `prepare-k02-cpu-smoke`, `run-k02-cpu-smoke` and `collect-k02-cpu-smoke`, and the evidence directory is uploaded as artifact `k02-cpu-smoke-<run id>-<attempt>`.

The rehearsal gate runs as step `rehearsal` of the `smoke` job, before any step that installs a tool, logs in or applies infrastructure. It passes only when a `scenario-rehearsal.yml` run titled `Rehearsal K02` concluded `success` on the dispatched commit (`REHEARSAL_GATED` holds K02; [rehearsal](rehearsal.md#the-gate)). What an operator must do: dispatch `scenario-rehearsal.yml` with `scenario` K02 on `main`, wait for `success`, then dispatch this workflow on `main` at the same commit. After any merge to `main` the rehearsal is repeated.

`dispatch-state.py` lists `k02-cpu-smoke.yml` in `WORKFLOWS`, so the sweeper waits for a running smoke before it destroys the ephemeral layer. Only a merged workflow on `main` is dispatched, and only under an approved plan that names the run or a `## Decision` with Hari's thumbs-up (AGENTS.md hard safety rule 8).

## Offline checks

`infra/scripts/phase/tests/test_k02_cpu_smoke.py` runs the module against stub commands and a fake clock, and `infra/scripts/phase/tests/test_rehearsal.py` covers the rehearsal of K02.
