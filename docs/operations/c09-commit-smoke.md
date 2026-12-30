# C09 offset commit smoke

This page is the record of [run 52369573744](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52369573744) (2026-12-28), the one run of this smoke. The smoke's code, commands and workflow are removed, so it cannot be run again. The last commit on `main` that holds them is `3612bc4ef389868e6579a8375302ab8ea6f5dc4c` (plan c09-run of issue 1066, section 3D.3).

The C09 offset commit smoke ran two consumer members that committed after every message, with the load on two partitions, and recorded how fast each member committed on one partition and what the client saw. It was a diagnostic, not a scientific run. It wrote nothing under `results/`, had no `expected.yaml`, and produced no archive, judge or candidate.

Its result was to open or keep shut the gate of ADR-022 Amendment 4 "Load", which the C09 run plan needed before it could size the scored run. Its run IDs start `c09s-`, and its telemetry carries `scenario_id` C09 and configuration C1.

The sequence, the bounds and the evidence file are set by plan c09-commit-smoke of [issue 1066](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066), revision 2, `items/1066/plan-c09-commit-smoke.md` at commit `8b00865f537a46372150dec2c82faceab9d05ea4` on branch `claude/1066-plan`, section 3B, approved in [approval 8152061944](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8152061944). The code was `infra/scripts/phase/c09_commit_smoke.py`. It extended the [K02 CPU smoke](k02-cpu-smoke.md) module and reused its trial steps, readiness poll, record range read and bounds.

## Commands

`phase.py` had three commands, each without an argument: `prepare-c09-commit-smoke`, `run-c09-commit-smoke` and `collect-c09-commit-smoke`. `prepare` recorded scenario C09, phase C1 and configuration C1 with purpose `c09_commit_smoke` and run kind `smoke`. `run` ran the consumer storage access check and then the two trials, and saved each trial before the next started. `collect` wrote the evidence file from the saved trials.

## Trials

The two trials were identical: scenario C09, configuration C1. The second showed whether the first one's rate and commit times repeated. A trial was steps 1 to 7 of [K02 CPU smoke, "Trials and bounds"](k02-cpu-smoke.md#trials-and-bounds), with these changes:

- Neither member got a CPU limit.
- The load was the `c09-consumer` profile as it was for the recorded trials, before plan c09-run changed it and the 480000 ms window: 20 offered attempts per second for 60 s, on partitions 0 and 16 only. The range assignor gave one of them to each member (inference for Event Hubs, from the assignor's source).
- The final read also took the commit rows, the commit-statistics rows and each member's container log, and read no `registration.json`.

The caps were the K02 smoke's: readiness 300 s, member end 900 s, final read 300 s, trial worst case 4410 s and run budget 16200 s. They were configured caps, not measurements. No pod was deleted.

## Evidence file

`collect` wrote `c09-commit-smoke.json` to `<artifacts>/c09-commit-smoke/`: strict JSON, keys sorted, `dialect` `c09_commit_smoke`, `schema_version` 1, with `run_id`, `source_commit`, `scenario`, `configuration`, `bounds`, `consumer_storage_access`, `gate` and two `trials`. It holds no host name. The keys below are those of that file.

A trial holds the K02 smoke's trial keys without the CPU limit, and:

| Key | Meaning |
|---|---|
| `rate_state` | `above_limit`, `demand_above_limit` or `not_reached`, by ADR-022 Amendment 4 "Commit rate"; null when the trial is not `observed` or a member's record could not be read whole |
| `demand_uninterrupted` | whether some set that meets `demand_above_limit` has no call for another partition between its calls; null when `rate_state` is null |
| `throttle_time_ms` | the largest throttle time above 0 in either member's commit-statistics rows; else `none_recorded` when those rows cover the calls, else `unavailable`. Never 0 |

`gate` is `open` when some trial is `above_limit`, or is `demand_above_limit` with `demand_uninterrupted` true. Otherwise it is `shut`.

A statistics row covers a member's calls only when all three of its coordinator values are present and its report time is at or after the end of the last call of one qualifying set.

A member holds the K02 member keys without `registration` and `resource`, and:

| Key | Meaning |
|---|---|
| `partitions` | per partition with an explicit commit: `partition`, `calls`, `successful`, `max_successful_in_10_s` |
| `commits` | `explicit_rows`, `callback_rows`, `failed` (a list of `error_code` and `count`), `duration_microseconds_median`, `duration_microseconds_max` |
| `cycle_microseconds_median` | the median time from one explicit commit's start to the next one's |
| `commit_statistics` | `rows`, `last_report_time`, `offset_commit_requests_max` |
| `offset_commit_version` | `broker_min`, `broker_max` and `used`, or null |

The code in `failed` is the row's own for a request error and the partition entry's for a partition error. A median of an even count is the mean of the two middle values, rounded down. An interval of 10 s includes both of its ends.

## The OffsetCommit version

With `debug` `feature`, librdkafka logs `ApiKey OffsetCommit (8) Versions <min>..<max>` for each connection. The module read every `*.log` file that `collect-job` wrote for the member's Job and took the lines of the handle `GroupCoordinator` or `GroupCoordinator/<node ID>`. `used` is the smaller of 9, the highest version librdkafka 2.16.0 can use, and the broker's maximum. `infra/scripts/phase/commit_version.py` reads the version of the scored run in the same way. When no such line existed, or two lines differed, the value was null. So the version was read from what the broker offers and the client's source, not from a request on the wire. The container log was not uploaded, because its lines hold the namespace host name.

## Exit status

`run-c09-commit-smoke` exited 1 when a trial was not `observed`, and 0 otherwise. A rate state, a commit error or a throttle time was a finding, not a failure. `collect-c09-commit-smoke` exited 1 only when it could not write the file.

## Workflow

`.github/workflows/c09-commit-smoke.yml` ran the smoke. It was the [K02 CPU smoke](k02-cpu-smoke.md) workflow with its own name, input, phase, commands and artifact, and with one more variable in job `smoke`. Its only trigger was `workflow_dispatch` on `main`, and it required a passing run titled `Rehearsal C09` of the same commit. The evidence was uploaded as the artifact `c09-commit-smoke-<run id>-<attempt>`.

Job `smoke` set `TF_VAR_eventhubs_legacy_log_format_enabled` to `true`, so that run sent its Event Hubs logs in the older `AzureDiagnostics` format. The variable stays, with default `false`. `infra/scripts/tests/test_log_format_variable.py` checks that only `.github/workflows/scenario.yml` names it, once, in job `probe`, set to `true` for scenario `H02` and `false` otherwise.

## Log format query

The smoke also tested whether the older format lets a consumer lag row be matched to a partition and a consumer group. Both answers are yes: the group is in `ChildEntityName_s` and the partition in `PartitionId_s`. Hari ran the query once, on 2026-12-28, less than 2 hours after the smoke ended, and [the recorded answers](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8165621164) say what that limits. The rest of this section is the procedure as the plan set it. It had Hari run this query in the Log Analytics workspace, at least 2 hours after the smoke ended. `START` and `END` were the start and end of job `smoke`, and `RUN_ID` the smoke's run ID, `c09s-<GitHub run id>-<attempt>`. The two consumer group IDs of the run were `<RUN_ID>-c1-r1-consumers` and `<RUN_ID>-c1-r2-consumers`.

```kusto
AzureDiagnostics
| where TimeGenerated between (datetime(START) .. datetime(END))
| extend row = pack_all(true)
| where tostring(row) has "ConsumerLag"
| mv-expand key = bag_keys(row) to typeof(string)
| where key !in~ ("TenantId", "SubscriptionId", "_SubscriptionId")
| extend value = replace_regex(tostring(row[key]), "[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", "GUID")
| summarize Rows = count(), RowsWithGroup = countif(value contains "RUN_ID-c1-r"), DistinctValues = dcount(value), Sample = make_set(value, 16) by key
| order by key asc
```

The query was capped at 5 runs, failed and corrected ones included. A cap reached without an answer would have been recorded as a gap for Hari.

The answers were to be read over every column that the query lists, resource columns included:

- Consumer group: yes when some column has `RowsWithGroup` above 0.
- Partition: yes when the values of some column name partitions 0 and 16 and no other partition. A lag value that happens to be 0 or 16 does not count.
- When a column clearly names partitions but not exactly 0 and 16, the values go to Hari and neither yes nor no is recorded.
- No: only when lag rows exist and every listed column was looked at without a yes. When `AdditionalFields` is listed, or a column has more than 16 distinct values and its name does not settle what it holds, its values are looked at first, in one more query within the cap.
- When there is no lag row, the query runs once more at least 24 hours after the smoke. When there is still none, neither question has an answer.

Hari posts the rows for columns that name a partition or a group, without resource names, and the list of all `key` values. The two answers are recorded on issue 1066 and linked on issue 1061.
