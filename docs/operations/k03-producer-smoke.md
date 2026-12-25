# K03 producer smoke

The producer smoke stalls a Kafka producer's delivery to Event Hubs four times and records what its pod leaves behind.
It records whether the producer's queue filled, which container the kernel killed and whether the journal survived.
It judges nothing and publishes no result, and nothing on this page is a measured result.

A journal is a file with one JSON record for each thing the producer did.
The pod, its two containers and the journal format are in [k03-producer-subject.md](k03-producer-subject.md).
The sequence and the bounds are set by plan k03-producer-smoke (issue 982, revision 2), sections 3C.1 to 3C.5.
The code is `infra/scripts/phase/k03_producer_smoke.py`.

## Commands

All four are commands of `infra/scripts/phase/phase.py`.
Only a workflow runs them against Azure ([ADR-020](../adr/ADR-020.md)).

| Command | What it does |
|---|---|
| `prepare-k03-producer-smoke` | Prepares the shared run for scenario `K03-producer`, phase `C0`, with a run ID that starts `k03p-`. |
| `run-k03-producer-smoke` | Runs the four trials. Exits 0 only when all four are observed. |
| `collect-k03-producer-smoke` | Writes the evidence file. |
| `cleanup-k03-producer-smoke` | Deletes this run's network policies and confirms none remains. It reads no phase file, only `PARCHWELL_RUN_ID`. |

## Trials

A stall mode says when delivery is cut off relative to the start of the load.

| Trial | Stall mode | Producer memory limit (MiB) |
|---|---|---|
| 1 | `from_start` | 4096 |
| 2 | `from_start` | 512 |
| 3 | `after_warmup` | 4096 |
| 4 | `after_warmup` | 512 |

Each trial applies one Job, chart mode `producer-subject`.
The stall is a NetworkPolicy named `<job>-stall`.
It allows all egress of the Job's pod except to the Event Hubs private endpoint address, and allows DNS.

With `from_start` the policy is applied and read back before the Job.
With `after_warmup` the Job is applied first.
The smoke polls every 2 s, for at most 300 s, until the producer container runs.
It applies the policy 60 s after that.

The smoke then waits at most 900 s for the Job, collects it, reads the pod and downloads the publisher's four objects.
The policy and the Job are deleted and confirmed gone on every path.
A policy or Job that may remain sets the safety stop, and no later trial starts.

## Before the first trial

The smoke asks `kubectl auth can-i` whether it may `create`, `get` and `delete` network policies in namespace `parchwell`.
Unless all three answer `yes`, no trial starts.

A trial is not started when the time already used plus 2370 s would pass 12000 s.
Both are policy values of the plan, not measurements.

## Evidence

`collect` writes `k03-producer-smoke/k03-producer-smoke.json` under the artifact directory.
The file has `dialect` `k03_producer_smoke` and `schema_version` 1, then `run_id`, `source_commit`, `scenario`, `bounds`, `permissions` and `trials`.
Its keys are closed: it holds only the keys listed here, and no address or host name of the Event Hubs namespace.

`bounds` holds the fixed values of the run. From the pod: `payload_bytes`, `rate_per_second`, `window_seconds`, `warmup_cap_seconds`, `window_delay_seconds`, `memory_interval_ms`, `partition_count`, `max_journal_bytes`, `max_record_bytes`, `producer_process_lifetime_seconds` and `publisher_process_lifetime_seconds`. From the smoke: `trials`, `stall_modes`, `limits_mib`, `start_poll_seconds`, `start_cap_seconds`, `policy_delay_seconds`, `applied_late_seconds`, `job_wait_seconds`, `wait_margin_seconds`, `collect_seconds`, `blob_cap_seconds`, `trial_worst_case_seconds` and `run_budget_seconds`. They do not list each command's own time limit, so `trial_worst_case_seconds` is not a sum of the others.

`permissions` holds `yes`, `no` or null for each of the three verbs.
`trials` holds four entries.

| Key | Holds |
|---|---|
| `trial`, `stall_mode`, `memory_limit_mib`, `job` | the trial's settings |
| `outcome` | `observed` or `not_attempted` |
| `reason` | null when observed, else one of the reasons below |
| `policy` | `name`, `applied_utc`, `confirmed`, `apply_elapsed_seconds`, `applied_late`, `deleted_utc`, `delete_confirmed` |
| `pod` | `name`, `uid`, `node`, `phase`, `reason` |
| `containers` | for `producer` and `publisher`: `state`, `reason`, `exit_code`, `started_at`, `finished_at` |
| `publication` | `registration`, `completion`, `journal_status`, `journal_valid`, `journal_bytes`, `producer_process`, `oom_kill_before`, `oom_kill_after` |
| `journal` | `records`, `torn_final_record`, `gap`, `settings_match_baseline`, `warmup_delivered`, `window_started`, `window_ended`, `producer_ended`, `managed_out_of_memory`, and `registration`, whose keys are `configured_memory_limit_mib`, `cgroup_v2`, `memory_max`, `cpu_max`, `server_gc`, `gc_total_available_memory_bytes` and `gc_environment` |
| `produce` | `prepared`, `accepted`, `rejections`, `first_queue_full_ms`, `accepted_before_queue_full`, `outstanding_max`, `delivered_in_window`, `last_delivered_prepared_ms`, `failed_terminals` |
| `memory` | `rows`, and `last` and `maximum`, each with `memory_current`, `memory_peak`, `memory_stat_anon`, `memory_stat_file`, `gc_heap_size_bytes`, `gc_committed_bytes`, `msg_cnt`, `msg_size` and `statistics_age_ms` |
| `statistics` | `reports`, `msg_cnt_max`, `msg_size_max` |
| `ending` | see below, or null |

Keys ending `_ms` count from the journal's `window_start` record.
The produce counts leave out the warm-up message.
`delivered_in_window` counts the window's messages whose delivery report is `NoError`, even when the journal records that report after `window_end`.
`warmup_delivered` is null for `from_start`.
`applied_late` is true when `apply_elapsed_seconds` is above 120.
The elapsed time runs from the last poll that did not see the producer to the confirmed policy.
Both keys are null for `from_start`.

A null means the step that would fill the value did not run or could not read it.

### Reasons

| Reason | Meaning |
|---|---|
| `run_not_started` | The run saved nothing for this trial. |
| `network_policy_not_permitted` | A `can-i` answer was not `yes`. |
| `safety_stop` | An earlier step set the safety stop. |
| `run_budget_exhausted` | Too little of the run's time was left. |
| `render_failed` | The chart did not render the Job. |
| `policy_apply_failed` | The policy was not applied or not read back. |
| `apply_failed` | The Job was not applied. |
| `producer_not_started` | The producer container did not run within 300 s. |
| `pod_not_ended` | The pod could not be read, or had not ended. |

### A valid journal

`journal_valid` is true only when all of these hold.

- The manifest and the receipt were read.
- The journal's length and SHA-256 match the manifest.
- The receipt's SHA-256 matches the manifest.
- The first record is a `registration` of this run, trial, Job, pod and source commit.
- Each writer's `sequence` runs 1, 2, 3 and so on.
- Every whole line is a record.
- Nothing follows `producer_end`.
- The file ends with a newline.

One exception covers the last rule.
A half-written last line is dropped when the pod shows the producer ended `OOMKilled`.

### Endings

The ending follows [ADR-024](../adr/ADR-024.md), tried in this order, and only for a valid journal.

| Ending | When |
|---|---|
| `queuefull_before_oom` | a `synchronous_rejection` with `Local_QueueFull` |
| `oom_before_queuefull` | the producer was `OOMKilled` |
| `managed_oom` | the producer exited 70 |
| `neither` | the journal holds `producer_end` |

An observed trial with no valid journal, or with none of the four, has a null ending.

## Workflow

`.github/workflows/k03-producer-smoke.yml` runs the smoke.
It is the [K03 memory smoke](k03-memory-smoke.md) workflow with the producer names.
It adds the producer's topic switch and two network policy cleanups, one in each job.
Its only trigger is `workflow_dispatch`, with one input, `confirm_producer_smoke`, a boolean that must be true.
Its `smoke` job uses the `parchwell-scenarios` environment.
That job sets `TF_VAR_k03_producer_topic_enabled`, so the ephemeral layer creates the producer's topic and its grant.
The evidence directory is uploaded as artifact `k03-producer-smoke-<run id>-<attempt>`.

What an operator must do:

1. Dispatch `scenario-rehearsal.yml` on `main` with `scenario` `K03-producer`, and wait for `success`.
2. Dispatch this workflow on `main` at the same commit.

The smoke dispatch needs an approval that names it (AGENTS.md hard safety rule 8).
Rule 8 sets no such requirement for the rehearsal, which uses no Azure environment.
The [approval of plan k03-producer-smoke](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-7963104511) allows at most 2 rehearsals and 1 smoke run.
After any merge to `main`, repeat the rehearsal.

The network policies of a run are deleted twice.
The `smoke` job deletes them in step `delete_policies`, and a policy that remains fails the job.
The `stop` job then deletes them again, before it stops the cluster.
That second pass covers a lost `smoke` runner.
It selects only the run ID of its own attempt.
A failed cleanup does not keep the cluster running.
Each of its three steps has a 10 minute timeout, a policy value and not a measurement.

If both jobs are lost, a policy can remain until the next run resets the namespace.
Plan k03-producer-smoke names this as accepted risk D8.

`dispatch-state.py` lists `k03-producer-smoke.yml` in `WORKFLOWS`, so the sweeper waits for a running smoke before it destroys the ephemeral layer.

## Rehearsal

The `K03-producer` rehearsal no longer runs this smoke.
It runs the [scenario's repeat and judge](k03-producer-run.md), as [rehearsal.md](rehearsal.md) "The K03 producer rehearsal" describes.
The smoke's gate step still passes on a `Rehearsal K03-producer` run, so a smoke dispatch is no longer preceded by a local run of the smoke itself.
A rehearsal result is never evidence.
