# C09 offset commit smoke

The C09 offset commit smoke runs two consumer members that commit after every message, with the load on two partitions, and records how fast each member commits on one partition and what the client sees. It is a diagnostic, not a scientific run. It writes nothing under `results/`, has no `expected.yaml`, and produces no archive, judge or candidate.

Its result opens or keeps shut the gate of ADR-022 Amendment 4 "Load", which the C09 run plan needs before it can size the scored run. Its run IDs start `c09s-`, and its telemetry carries `scenario_id` C09 and configuration C1.

The sequence, the bounds and the evidence file are set by plan c09-commit-smoke of [issue 1066](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066), revision 2, `items/1066/plan-c09-commit-smoke.md` at commit `8b00865f537a46372150dec2c82faceab9d05ea4` on branch `claude/1066-plan`, section 3B, approved in [approval 8152061944](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8152061944). The code is `infra/scripts/phase/c09_commit_smoke.py`. It extends the [K02 CPU smoke](k02-cpu-smoke.md) module and reuses its trial steps, readiness poll, record range read and bounds.

## Commands

`phase.py` has three commands, each without an argument: `prepare-c09-commit-smoke`, `run-c09-commit-smoke` and `collect-c09-commit-smoke`. `prepare` records scenario C09, phase C1 and configuration C1 with purpose `c09_commit_smoke` and run kind `smoke`. `run` runs the consumer storage access check and then the two trials, and saves each trial before the next starts. `collect` writes the evidence file from the saved trials.

## Trials

The two trials are identical: scenario C09, configuration C1. The second shows whether the first one's rate and commit times repeat. A trial is steps 1 to 7 of [K02 CPU smoke, "Trials and bounds"](k02-cpu-smoke.md#trials-and-bounds), with these changes:

- Neither member gets a CPU limit.
- The load is the `c09-consumer` profile: 20 offered attempts per second for 60 s, on partitions 0 and 16 only. The range assignor gives one of them to each member (inference for Event Hubs, from the assignor's source).
- The final read also takes the commit rows, the commit-statistics rows and each member's container log, and reads no `registration.json`.

The caps are the K02 smoke's: readiness 300 s, member end 900 s, final read 300 s, trial worst case 4410 s and run budget 16200 s. They are configured caps, not measurements. No pod is deleted.

## Evidence file

`collect` writes `c09-commit-smoke.json` to `<artifacts>/c09-commit-smoke/`: strict JSON, keys sorted, `dialect` `c09_commit_smoke`, `schema_version` 1, with `run_id`, `source_commit`, `scenario`, `configuration`, `bounds`, `consumer_storage_access`, `gate` and two `trials`. It holds no host name.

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

With `debug` `feature`, librdkafka logs `ApiKey OffsetCommit (8) Versions <min>..<max>` for each connection. The module reads every `*.log` file that `collect-job` wrote for the member's Job and takes the lines of the handle `GroupCoordinator` or `GroupCoordinator/<node ID>`. `used` is the smaller of 9, the highest version librdkafka 2.16.0 can use, and the broker's maximum. When no such line exists, or two lines differ, the value is null. So the version is read from what the broker offers and the client's source, not from a request on the wire. The container log is not uploaded, because its lines hold the namespace host name.

## Exit status

`run-c09-commit-smoke` exits 1 when a trial is not `observed`, and 0 otherwise. A rate state, a commit error or a throttle time is a finding, not a failure. `collect-c09-commit-smoke` exits 1 only when it cannot write the file.

## Rehearsal

`PARCHWELL_SCENARIO=C09 python3 infra/scripts/phase/phase.py rehearse` runs this smoke against a local Apache Kafka broker; [rehearsal](rehearsal.md#the-c09-commit-smoke-rehearsal) says when it counts and what it cannot show.

## Offline checks

`infra/scripts/phase/tests/test_c09_commit_smoke.py` runs the module against stub commands and a fake clock, and `infra/scripts/phase/tests/test_rehearsal.py` covers the rehearsal of C09.
