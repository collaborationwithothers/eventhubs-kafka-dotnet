Revision: 2

Changes since revision 1 (`771d135525657d0aa9a3b55418fa188d9e4c0174`), for its [plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8149627528):
- Finding 1: the log query no longer hides the resource columns, and a "no" needs every listed column to be looked at (3E).
- Finding 2: the plan states that its gate can open without a measured rate above 2 per second, and asks Hari to confirm it (sections 1 and 8a (b), Q5).
- Finding 3: section 7 states how the evidence for D1 to D5 was taken.
- Non-blocking: both forms of the coordinator's log name, all collected log files, the code that `failed` counts, a cap on query runs, and the routes that answer (d) omitted.

Finding 1 changes how an answer is reached, so this revision gets a new check. `main` has moved to `6a5ac572` since the base commit; it changed only `README.md` and `results/B09/2026-12-28.md`, which this plan does not touch.

# Plan: C09 offset commit smoke and log format test (c09-commit-smoke)

This plan builds and runs one diagnostic smoke for C09. Two consumers commit after every message, and the smoke measures how fast they commit on one partition and what the client sees. The same run writes the Event Hubs logs in the older `AzureDiagnostics` format, so that one query can show whether a lag row names its partition and consumer group. It publishes nothing and decides no verdict.

**Read this first.** The usual load cannot do this test. It fills all 32 partitions, so each member spreads its commits over 16 of them. A member would need about 32 commits per second to pass 2 per second on each (16 x 2). This plan sends the load to two partitions instead, one in each member's half. That is a new, optional field of the load profile, and Q1 asks Hari to accept it.

Base commit: `main` at `5350fc1f1a095e87b5caea1c01c49ade57dd806b`. Every repository citation is read at that commit. Plan branch `claude/1066-plan`.

## 1. Goal and authority

The issue's `Outcome`, quoted:

> A published result says what a consumer sees when it commits more often than 2 times per second on a partition, and what happens to its last commit at shutdown with auto-commit on and off. Separately, the project knows whether the older log format lets a lag row be matched to a partition and a consumer group.

The issue's `Acceptance criteria`, quoted and numbered by this plan:

> 1. A smoke has shown more than 2 commit calls per second on at least one partition before the full dispatch.
> 2. The dispatch has two configurations, as [decision 8143867528](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8143867528) point 2 sets, and the two-configuration limit of the scenario workflow is unchanged.
> 3. The result rests on a measured commit rate. If the limit was exceeded and the client saw nothing, the result says so.
> 4. The result states what happened to the last commit in each configuration.
> 5. The smoke's log format test has a recorded yes or no for each of partition and consumer group.
> 6. The log format is back to its current setting after that smoke, whether the smoke passed or failed, and no later run uses the older format without a further decision.
> 7. The plan shows by search what reads the current log tables.
> 8. Every Azure run is named, with its cap, in an approved plan or in a decision by Hari, and followed a passing local rehearsal of the same `main` commit.
> 9. The result states as not tested the 1 MB internal log size.
> 10. Hari has approved the expected outcome before the dispatch, and the verdict after it.

This plan meets 5, 6 and 7, and meets 8 for the smoke. It meets 1 when a trial reaches `above_limit`. When the gate opens on `demand_above_limit` instead, no rate above 2 calls per second was measured, and criterion 1 is met only if Hari agrees (Q5). Criteria 2, 3, 4, 9 and 10, and 8 for the full dispatch, belong to the C09 run plan (section 11).

Goal. After three pull requests merge, one `Rehearsal C09` run passes on a `main` commit, and one dispatch of `.github/workflows/c09-commit-smoke.yml` on that commit produces `c09-commit-smoke.json` with two trials. One query then answers the log format question.

Reading taken (docs/agents/factory.md "Act or ask"). I read the issue as two plans: this one, then the run plan. ADR-022 Amendment 4 "Load" sizes the scored run from a smoke, and allows no full dispatch before a C1 smoke repeat has the right rate state. K02, K03 and K04 were split the same way.

Authority, in creation order (`scripts/decision-log.py --issue 1066 --issue 1061`, 2026-12-28, exit 0):
- The issue body of #1066: split entry 4 of #1061. Its one predecessor is the pull request of #1065, which is [#1070](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/1070), merged 2026-12-28T11:46:32Z.
- [Decision 8147203951](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8147203951) on #1066 adopts:
  - [8143867528](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8143867528) points 1 and 2: one dispatch of two configurations, K-56 included, the two-configuration limit not lifted.
  - [8147126914](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8147126914) points 1, 3 and 4: C09 comes after the amendment; its smoke also tests the `AzureDiagnostics` format, for that smoke only, after a check that nothing else reads the current tables.
- `ready-for-agent` is on #1061 since 2026-12-28T11:23:09Z (recorded in [approval 8148635433](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1065#issuecomment-8148635433)).
- docs/adr/ADR-022.md "Amendment 4: C09" (lines 184 to 232). It sets the commit order, the rows, the rate states and the gate. This plan restates none of them; it cites the bullet.

Approval route. The plan names a run in the `parchwell-scenarios` environment and changes `/scenarios/` and protected paths, so it is reserved to Hari (docs/agents/factory-control.md "Plan approval", reserved items 2, 4 and 9). Its `## Approval` needs his thumbs-up (docs/agents/factory.md "Item lifecycle" step 3).

## 1a. Plan template

```
Item: C09 offset commits throttled at 2 per second per partition: smoke (diagnostic, before the C09 run plan)
Hypothesis: none decided. Recorded only.
Decision rules: recorded only; the evidence decides no validity and no verdict. It opens or keeps shut the gate of ADR-022 Amendment 4 "Load".
Configurations: one: C1 (enable.auto.commit false, explicit commit after each message), for both members.
Fault injected: none. No stop is made (section 3B.3).
Measures: the evidence file of 3B.5, and one Log Analytics query (3E).
Repeats: 2 trials in one dispatch (a diagnostic, not a scientific run).
Repeat timeline: section 3B.3, "Timeline".
Harness changes needed: C09 in the override policy, loader, worker, load generator and chart; the explicit commit mode and its rows; target partitions in the load profile (3A); the smoke module and its rehearsal (3B); the smoke workflow and the log format switch (3C).
Enforced checks: (1) the loader's C09 entry; (2) the profile reader's target_partitions; (3) the worker's setting and mode check; (4) the chart's scenario list. Inputs in 8a (e).
Expected outcome file: none; the smoke is not scientific.
```

## 1b. Why the load goes to two partitions

- The load generator starts a new document every five messages, and the key is tenant plus document (`src/Parchwell.LoadGen/Run/Workload/WorkloadGenerator.cs` lines 134 to 145). By script, 240 documents of the profile in 3A.2 fall on all 32 partitions.
- The baseline assignor is `range,roundrobin` (`src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs`, `PartitionAssignmentStrategy`). librdkafka's range assignor lays the partitions out in numeric order and divides them by the number of consumers (L4). So of 32 partitions one member gets 0 to 15 and the other 16 to 31. Which member gets which half does not matter.
- With the load on partitions 0 and 16, each member commits on one partition only. Every set of 21 calls is then uninterrupted, and a member passes the limit when one whole message cycle takes less than 0.5 s.
- The keys stay as they are, so ADR-001 holds and each key still goes to one partition.

By script, the 1200 messages of 3A.2 split 590 to partition 0 and 610 to partition 16.

## 1c. What reads the current log tables (criterion 7)

Command, at the base commit:

`git grep -nE 'AZMS|AzureDiagnostics|log_analytics|LogAnalytics|log-analytics|OperationalInsights|loganalytics' origin/main -- . ':!evals' ':!items'`

Result: no program, workflow, script or alert reads an `AZMS` table. The matches are:
- operator example queries and text in `docs/blueprint.md` (lines 179, 332, 340, 469, 539, 547, 552, 554, 719 and 853). Its section 10 queries "remain unvalidated operator examples" (line 179);
- Terraform that creates the workspace or points at its ID, `docs/operations/terraform.md` line 96, and the Terraform tests. `tests/terraform/ephemeral/main.tftest.hcl` line 551 pins the format to `Dedicated`.

Application Insights and Container Insights have their own settings and do not change. The search cannot see saved queries, workbooks or alerts made in the Azure portal (section 7, D2).

## 2. Scope

Three pull requests, in this order: `c09-member`, `c09-smoke-script`, `c09-smoke-workflow`. Each merges green on its own, and each is built after the one before it has merged. Where a pinned list has gained another entry by then, C09 is added after it.

### 2.1 Pull request 1: `c09-member`

1. `scenarios/C09/scenario.yaml` and `scenarios/profiles/c09-consumer.yaml` (new; 3A.1, 3A.2).
2. `src/Parchwell.Kafka/Configuration/KafkaScenarioOverrideSetting.cs` (3A.3).
3. `src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs`, `src/Parchwell.Scenarios/Loading/ProfileReader.cs` and `src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs` (3A.2, 3A.4).
4. `src/Parchwell.Enrichment/ConsumerProcessing/`: `ConsumerProcessingOptions.cs`, `ScenarioConsumerProcessingPlanSource.cs`, `ConsumerProcessingPlan.cs`, `ConsumerProcessingWorker.cs` and `ConsumerRecordCodec.cs` (3A.5, 3A.6).
5. `src/Parchwell.LoadGen/Run/Input/LoadGenHostOptions.cs` (`IsAcceptedPair`), and under `src/Parchwell.LoadGen/Run/Execution/` and `Run/Workload/` what 3A.7 needs.
6. `src/Parchwell.Enrichment/Parchwell.Enrichment.csproj` and `src/Parchwell.LoadGen/Parchwell.LoadGen.csproj`: `Content` lines for the two new scenario files.
7. `charts/parchwell/templates/_consumer.tpl`, `charts/parchwell/values.schema.json` and `charts/parchwell/tests/test_consumer_chart.py` (3A.8).
8. Tests under `tests/Parchwell.Kafka.Tests/Configuration/`, `tests/Parchwell.Scenarios.Tests/`, `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/`, `tests/Parchwell.LoadGen.Tests/` and `tests/Parchwell.ArchitectureTests/DeploymentContracts/`.
9. `docs/operations/scenario-contract.md` and `docs/operations/chart-contract.md`.
10. `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, only as `renew` writes it (3A.9).

Hari merges it, because it changes `*.csproj` and `Parchwell.Verifier*/`.

### 2.2 Pull request 2: `c09-smoke-script`

1. `infra/scripts/phase/c09_commit_smoke.py` (new).
2. `infra/scripts/phase/phase.py`: `SCENARIOS`, `CONSUMER_SCENARIOS` and the `smoke` table in `main` (3B.1). Nothing else.
3. `infra/scripts/phase/rehearsal.py` (3B.6).
4. Tests: `infra/scripts/phase/tests/test_c09_commit_smoke.py` (new); `test_rehearsal.py` (new cases, and `test_h1_no_smoke_path_remains` as 3B.6 sets); and the pinned lists: `test_workflow.py` line 141 (`'C09'` in sorted place), `test_c06_static_smoke.py` line 411 (`'C09'` at the end), and `test_k02_cpu_smoke.py` line 336 and `test_k03_memory_smoke.py` line 360, which become `[-4:]` with `('K02', 'K03', 'K04', 'C09')`.
5. `docs/operations/c09-commit-smoke.md` (new) and `docs/operations/rehearsal.md`.

### 2.3 Pull request 3: `c09-smoke-workflow`

1. `.github/workflows/c09-commit-smoke.yml` (new; 3C.1) and `.github/workflows/scenario-rehearsal.yml` (the option `- C09` at the end of the list, and nothing else). Hari merges both.
2. `infra/ephemeral/variables.tf`, `infra/ephemeral/observability.tf` and `tests/terraform/ephemeral/main.tftest.hcl` (3C.2).
3. `infra/scripts/phase/phase.py`: `REHEARSAL_GATED` gains `"C09"` at its end.
4. `infra/scripts/lifecycle/dispatch-state.py`: `WORKFLOWS` gains `"c09-commit-smoke.yml"` at its end. `infra/scripts/lifecycle/check-offline.sh`: the new workflow joins the three lists at lines 58, 166 and 169.
5. Tests: `infra/scripts/tests/test_c09_commit_smoke_workflow.py` (new); `infra/scripts/tests/test_dispatch_state.py` (the `WORKFLOWS` assertion at line 196, one empty page beside line 94, and each request count that now includes the new workflow, plus one); `infra/scripts/phase/tests/test_storage_readiness_workflow.py` (one map entry); `test_workflow.py` line 1091 (`'C09'` at the end); `test_phase.py` line 2752, which becomes `[-5:]` with `'C09'` at the end, and one gate case.
6. `docs/operations/c09-commit-smoke.md` ("Workflow", "Log format query"), `docs/operations/rehearsal.md` and `docs/operations/terraform.md` (the new variable).

Paths that must not change in any of the three: `results/`, every `expected.yaml`, every other `scenario.yaml` and profile, `src/Parchwell.Verifier/`, `.github/workflows/scenario.yml`, `infra/persistent/`, `infra/cluster/`, `infra/ephemeral/identity.tf`, `infra/ephemeral/network.tf`, `infra/scripts/lifecycle/lifecycle.sh`, `infra/scripts/phase/archive.py`, `docs/adr/`, `docs/blueprint.md`, `AGENTS.md`, `CLAUDE.md`, and the other smoke modules. The new module may import and call `k02_cpu_smoke.py`, as `k03_memory_smoke.py` does, and never patches it.

## 3. External contracts

### 3A. `c09-member`

#### 3A.1 `scenarios/C09/scenario.yaml`

Byte-equal to `scenarios/C18/scenario.yaml` except: `id: C09`; `profile: profiles/c09-consumer.yaml`; and these two blocks:

```yaml
configurations:
  C0: {}
  C1:
    EnrichmentConsumer:
      enable.auto.commit: false
```

```yaml
consumer_processing:
  window_ms: 480000
  completion_deadline_ms: 30000
  configurations:
    C0:
      commit_mode: auto
      record_commit_statistics: true
      debug: feature
    C1:
      commit_mode: explicit
      record_commit_statistics: true
      debug: feature
```

The stop is not declared yet. The run plan adds it to both configurations, as K04 added its pauses after its smoke.

#### 3A.2 `scenarios/profiles/c09-consumer.yaml`

Byte-equal to `scenarios/profiles/c07-consumer.yaml` except: `id: c09-consumer`; `seed: 1409`; the one stage is `{id: backlog20, offered_attempts_per_second: 20, duration_seconds: 60}`; and, directly after `documents_per_burst`, the new field `target_partitions: [0, 16]`. The processing delay stays 100 ms and every payload 1024 bytes.

`target_partitions` is optional. When present it is a list of 1 to 32 different plain integers from 0 to 31. An empty list, a repeated value, or an element that is not such an integer is an error with code `profile_target_partitions`. The loaded profile exposes the list in file order, and an absent field as null.

#### 3A.3 Override policy

`enable.auto.commit` becomes a boolean scenario override for role `EnrichmentConsumer`, inventory item `C09`, with the pinned `CONFIGURATION.md` as its source.

#### 3A.4 Loader

C09 is a new item kind with window 480000. Each configuration entry holds exactly `commit_mode`, `record_commit_statistics` and `debug`. A missing or extra key, a `record_commit_statistics` that is not a plain boolean, or a `commit_mode` or `debug` that is not a string is `consumer_processing_shape`. A wrong value is `consumer_processing_literal`: the mode is `auto` for C0 and `explicit` for C1, the boolean is `true`, and debug is `feature`. The expected overrides are none for C0 and `EnrichmentConsumer:enable.auto.commit=false` for C1. The definition sets `EveryMemberSettings` for C09, so the witness gets the override too (ADR-022 Amendment 4 "Group settings").

#### 3A.5 Worker: admission and settings

`ConsumerProcessingOptions`, the plan source and `IsAcceptedPair` admit C09 with C0 or C1, for roles `subject` and `witness`. C09 members record consumer errors. The worker accepts `enable.auto.commit` with value `false` as a configured setting, and debug context `feature` beside `cgrp`. WHEN the commit mode is explicit and the effective `enable.auto.commit` is not `false`, or the mode is automatic and it is `false`, THEN the member fails with `consumer_plan_invalid` before it builds a consumer.

#### 3A.6 Worker: rows

**Explicit commit.** The order is that of ADR-022 Amendment 4 "Explicit commit", and what follows a failure is that of "Failed commit". The row has the keys of today's commit row, with two more before `event_utc`:

`schema_version`, `kind` (`"commit"`), `instance_id`, `row_sequence`, `source` (`"explicit"`), `outcome`, `error_code`, `error_reason`, `submitted`, `offsets`, `commit_started_utc`, `commit_ended_utc`, `event_utc`.

`submitted` is one entry `{topic, partition, offset}` with the message offset plus 1.

| What `Commit(ConsumeResult)` did | `outcome` | `error_code`, `error_reason` | `offsets` |
|---|---|---|---|
| returned | `returned` | 0, null | the submitted entry with `error_code` 0 |
| threw `TopicPartitionOffsetException` | `partition_exception` | 0, null | the exception's results, each with its own `error_code` |
| threw another `KafkaException` | `request_exception` | the exception's code and reason | empty |

C09 commits one partition at a time, and librdkafka returns the partition's error for the whole request when every partition fails. So a partition error probably arrives as `request_exception` (inference, L1); the table covers both.

The start is taken just before the call and the end just after it returns or throws. WHEN the exception is fatal, THEN the row is appended and the member then ends with its present `consumer_fatal_error`. A callback commit row stays byte-equal to today's.

**Commit statistics.** Each C09 member writes the row of ADR-022 Amendment 4 "Commit-statistics rows" for each statistics callback it gets before `Close` returns: `schema_version` 1, `kind` `"commit_statistics"`, `instance_id`, `row_sequence`, `report_time`, `offset_commit_requests`, `throttle_max_ms`, `throttle_count`, `event_utc`. The values come from the report's `time`, and from `req.OffsetCommit`, `throttle.max` and `throttle.cnt` of the broker entry whose `name` is `GroupCoordinator` (L2). A report without that entry gives nulls for the last three. WHEN that entry has no `req.OffsetCommit` key, THEN `offset_commit_requests` is null. Text that is not JSON gives four nulls. The row never holds a broker or host name.

Every other scenario's marker and rows stay byte-equal.

#### 3A.7 Load generator

WHEN the profile has `target_partitions` with n entries, THEN each message is produced to the partition `target_partitions[crc32(UTF-8 key) mod n]`, through the `Produce` overload that takes a `TopicPartition` (L3), on first attempts and retries alike. CRC-32 is the IEEE form that `C03AdmissionTests.cs` checks with `0xCBF43926`. WHEN the field is absent, THEN the call is today's, and the client's partitioner chooses. Keys, schedule, payloads and ledger rows do not change.

#### 3A.8 Chart

C09 joins the consumer scenario list and the two `fail` messages of `_consumer.tpl` (lines 2, 14 and 139), and each scenario list of `values.schema.json` that names K04 for the consumer route. It gets no new runtime value.

#### 3A.9 Mutation qualification

`c09-member` changes shared mutation inputs (`src/Parchwell.Scenarios/`, `src/Parchwell.Kafka/`, scenario and profile files) and no mutation target. After the cold review clears it, the implementer runs acceptance command A3. WHEN it reports only shared inputs, THEN the implementer runs `c5_runtime.py renew` with the basis `C09 member (issue 1066, items/1066/plan-c09-commit-smoke.md): shared inputs only; no consumer target changes.` and commits what it writes. WHEN it reports a target re-measurement, THEN the implementer stops (section 12).

### 3B. `c09-smoke-script`

#### 3B.1 phase.py

`SCENARIOS` gains `"C09": {"C1": "C1"}` at its end, and `CONSUMER_SCENARIOS` gains `"C09"` at its end. The `smoke` table gains `prepare-c09-commit-smoke`, `run-c09-commit-smoke` and `collect-c09-commit-smoke`. `prepare` calls `prepare_shared("C09", "C1", "C1", "c09s", purpose="c09_commit_smoke", run_kind="smoke")`. The run plan adds C0.

#### 3B.2 Trials

Two identical trials of C1. The second shows whether the first one's rate and commit times repeat. C0 is not run on Azure here, because the gate concerns C1 only and C0 adds nothing to the log format test. C0's rows are covered by unit tests (M5, M6).

#### 3B.3 One run

`run` does the consumer storage check of the K02 module, then the two trials, each saved before the next starts. A trial is the K02 module's steps 1 to 7 (`docs/operations/k02-cpu-smoke.md` "Trials and bounds") with these changes: neither member gets a CPU limit, and the final read also takes the rows of 3A.6 and the version of 3B.4. The caps are the K02 module's: readiness 300 s, member end 900 s, final read 300 s, trial worst case 4410 s, run budget 16200 s. Two trials at their worst case after an 1800 s storage check are 10620 s, inside the budget.

No pod is deleted. The stop is C18's existing path, and the full dispatch is where C09 needs it. The smoke's commit durations tell the run plan whether a commit can outlast the 30 s grace.

Timeline, from each member's start (480 s window):
- Both members are ready, then the load runs for 60 s at 20 messages per second.
- Expected: about 130 ms per message, so 610 messages take about 80 s (estimate, 2026-12-28: 100 ms delay plus an assumed 30 ms for two appends and one commit; not measured).
- If every commit takes 500 ms, one message takes 600 ms, so 610 messages take 366 s. A member that became ready more than 114 s after it started would then not finish. That does not harm the smoke, because 21 calls take only about 13 s. No verifier runs, so no completion rule applies.

Expected time: 25 to 45 min for the whole workflow (estimate, 2026-12-28, from the K03 memory smoke, whose `smoke` job 156345419919 took 2959 s with four trials of the same window; not measured).

#### 3B.4 The OffsetCommit version

With `debug` `feature`, librdkafka logs `  ApiKey OffsetCommit (8) Versions <min>..<max>` for each connection, and it uses the highest version that both it (0 to 9) and the broker support (L1). The module reads every `*.log` file that `collect-job` wrote for the member's Job, because the live collection writes one file per container and the rehearsal writes separate files for standard output and standard error. It takes the lines whose handle name is `GroupCoordinator` or `GroupCoordinator/<node ID>`; librdkafka adds the node ID to the log name once it knows the coordinator (L1). `used` is the smaller of 9 and the broker's `max`. WHEN no such line exists, or two lines differ, THEN the version is null. So the version is read from what the broker offers and the client's source, not from a request on the wire.

The container log stays in the job's directory and is not uploaded, because its lines hold the namespace host name.

#### 3B.5 Evidence file

`c09-commit-smoke/c09-commit-smoke.json`, strict JSON with sorted keys: `dialect` `"c09_commit_smoke"`, `schema_version` 1, `run_id`, `source_commit`, `scenario`, `configuration`, `bounds` and `consumer_storage_access`, as the K02 smoke has them; `gate`; and `trials`, two objects.

A trial holds the K02 smoke's trial keys without the CPU limit, plus:
- `rate_state`: `above_limit`, `demand_above_limit` or `not_reached`, by ADR-022 Amendment 4 "Commit rate"; null when the trial is not `observed` or a member's record could not be read;
- `demand_uninterrupted`: whether some set that meets `demand_above_limit` has no call for another partition between its calls;
- `throttle_time_ms`: a positive integer, `"none_recorded"` or `"unavailable"`, by "What the client saw" and "Commit-statistics rows".

`gate` is `"open"` when some trial has `above_limit`, or `demand_above_limit` with `demand_uninterrupted` true. Otherwise it is `"shut"`.

A member holds the K02 member keys without `registration` and `resource`, plus:
- `partitions`: one object per partition with an explicit commit: `partition`, `calls`, `successful`, `max_successful_in_10_s`;
- `commits`: `explicit_rows`, `callback_rows`, `failed` (a list of `{"error_code", "count"}`, where the code is the row's own for `request_exception` and the entry's for `partition_exception`), `duration_microseconds_median`, `duration_microseconds_max`;
- `cycle_microseconds_median`: the median time from one explicit commit's start to the next one's;
- `commit_statistics`: `rows`, `last_report_time`, `offset_commit_requests_max`;
- `offset_commit_version`: `{"broker_min", "broker_max", "used"}` or null.

A median of an even count is the mean of the two middle values, rounded down. An interval of 10 s includes both of its ends.

`run` exits 1 when a trial is not `observed`. A rate state, an error or a throttle time is a finding, not a failure.

#### 3B.6 Rehearsal

`SUPPORTED` gains `"C09"`. Its rehearsal runs the smoke's `run` and `collect` against the emulator, with one configuration, C1. The runner method is `rehearse_commit_smoke`. The run plan replaces it with the scenario's rehearsal. The members run the real worker and librdkafka against the local broker, so the commits, their durations, the statistics and the version line are real for that broker.

The entry is `counted` when `run` and `collect` exit 0, `gate` is `open`, no trial's `throttle_time_ms` is `"unavailable"`, every member has an `offset_commit_version`, and the partitions of the two members' commits are 0 and 16, one each.

`test_h1_no_smoke_path_remains` (`test_rehearsal.py` line 496) keeps every assertion but one. The list compared with `[]` at line 515 is compared with `['rehearse_commit_smoke']` instead. It gains one assertion: a K02 or K03 rehearsal never calls that method. This changes an existing assertion, so Q3 asks Hari. K04's smoke did the same with his approval.

What this rehearsal cannot show: the commit limit, a throttle time, any Event Hubs answer or its OffsetCommit version, commit and append times over the private endpoints, the diagnostic setting, or any log row.

### 3C. `c09-smoke-workflow`

#### 3C.1 Workflow

`.github/workflows/c09-commit-smoke.yml` is `.github/workflows/k02-cpu-smoke.yml` at the base commit with exactly these changes:
- `name: C09 commit smoke`; the one input `confirm_commit_smoke`, described as `Confirm the C09 commit smoke, which applies and destroys the ephemeral environment and sends its Event Hubs logs in the AzureDiagnostics format`; and its guard variable `PARCHWELL_CONFIRM_COMMIT_SMOKE`.
- `PARCHWELL_SCENARIO: C09` in both jobs and the gate step; `PARCHWELL_PHASE: C1` in both jobs and `PARCHWELL_CONFIGURATION: C1`; `PARCHWELL_PURPOSE: c09_commit_smoke`.
- The `smoke` job's `env` gains `TF_VAR_eventhubs_legacy_log_format_enabled: "true"`.
- The step names `Run the four CPU trials`, `Collect the CPU smoke evidence` and `Upload the CPU smoke evidence` become `Run the two commit trials`, `Collect the commit smoke evidence` and `Upload the commit smoke evidence`. The three commands are the `-c09-commit-smoke` ones, and the artifact and its path are named `c09-commit-smoke`.

The only trigger is `workflow_dispatch`.

#### 3C.2 Log format switch

`infra/ephemeral` gains the variable `eventhubs_legacy_log_format_enabled`, `bool`, default `false`. `log_analytics_destination_type` is `"AzureDiagnostics"` when it is true and `"Dedicated"` otherwise. The provider documents both values (L6). Nothing else in the root changes.

How criterion 6 is met. The setting belongs to the namespace, which each run creates and destroys. Only this workflow sets the variable, and a test checks that no other workflow does (W3). Any other run therefore applies `Dedicated`, also when this smoke failed or its destroy did not finish.

### 3D. The dispatches

After pull request 3 merges, under Hari's approval with its thumbs-up, the control session dispatches:
1. up to 2 runs of `scenario-rehearsal.yml` on `main` with `scenario` `C09`, to reach one `success` on the commit to be dispatched. They use no Azure resource;
2. one run of `c09-commit-smoke.yml` on `main` at that commit, with `confirm_commit_smoke` true.

Exhaustion action for both caps: `push -wip and hand off to the next session`. No code is in progress then, so the session only posts its handoff, naming the runs used and the decision Hari must take. Each dispatch is recorded in a `## Control action` with the run link. A second smoke would use the older log format again, so it needs a new decision by Hari (criterion 6).

### 3E. The log format query

Hari runs this in the Log Analytics workspace, at least 2 hours after the smoke ends (Q2). `START` and `END` are the smoke job's start and end from the control action.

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

`RUN_ID` is the smoke's run ID. The query names no unconfirmed column, so it does not depend on the lead in the issue. It leaves out only three ID columns, and it masks every GUID, so no subscription or tenant ID is shown. Resource columns stay in, because the format may name a partition or a group in a resource path. The functions are documented for Azure Monitor (L7). The query itself has not been run. WHEN it fails, THEN the control session corrects it without changing what it asks.

Cap: 5 runs of the query in all, failed and corrected ones included. Exhaustion action: `record the gap and continue`. The gap goes to Hari, because criterion 5 is then not met.

How the answer is read, over the lag rows of this run and every column that the query lists, resource columns included:
- **Consumer group: yes** when some column has `RowsWithGroup` above 0. The group IDs of this run are `<run id>-c1-r1-consumers` and `<run id>-c1-r2-consumers`.
- **Partition: yes** when the values of some column name partitions 0 and 16 and no other partition, as the whole value or as a part of it that stands for the partition, such as the end of a resource path. These are the only partitions with a committed offset, and Microsoft states that lag is emitted per partition for groups with a committed offset there (L5). A lag value that happens to be 0 or 16 does not count.
- **No** only when lag rows exist and every listed column was looked at without a yes. WHEN `AdditionalFields` is listed, or a column has more than 16 distinct values and the column's name does not settle what it holds, THEN its values are looked at too, in one more query within the cap, before a "no" is recorded.
- WHEN there is no lag row, THEN Hari runs the query once more, at least 24 hours after the smoke. WHEN there is still none, THEN neither question has an answer, criterion 5 is not met, and the control session hands that to Hari. It is not recorded as `no`.

The control session records the two answers, with the column names, in a comment on #1066 and links it on #1061, where H02 is on hold. Hari posts the rows for columns that name a partition or a group, without resource names, and the list of all `key` values.

## 4. Requirements

- M1. WHEN C09 loads THEN it has window 480000, deadline 30000, the modes of 3A.1, debug `feature`, the C1 override, `EveryMemberSettings` and profile `c09-consumer` with target partitions 0 and 16.
- M2. WHEN a C09 entry or `target_partitions` is malformed THEN the load fails with the code of 3A.4 or 3A.2.
- M3. WHEN the commit mode and the effective `enable.auto.commit` disagree THEN the member fails with `consumer_plan_invalid` before it builds a consumer.
- M4. WHEN a C1 member handles a message THEN it appends the processed row, calls `Commit` once, appends one explicit row by the table of 3A.6, never calls `StoreOffset`, and only then consumes again. WHEN the commit fails without being fatal THEN it goes on. WHEN the failure is fatal THEN the row is written first.
- M5. WHEN a C0 member handles a message THEN it calls `StoreOffset`, never `Commit`, and writes no explicit row.
- M6. WHEN a statistics callback arrives before `Close` returns THEN one `commit_statistics` row follows 3A.6.
- M7. WHEN the profile has target partitions THEN every attempt goes to the partition of 3A.7. WHEN it has none THEN the produce call is unchanged.
- M8. WHEN the chart renders C09 THEN the Job is that of any consumer scenario without a limit value.
- S1. WHEN explicit rows are read THEN `rate_state`, `demand_uninterrupted` and `max_successful_in_10_s` follow ADR-022 Amendment 4 "Commit rate", for one member and one partition at a time.
- S2. WHEN statistics rows are read THEN `throttle_time_ms` follows "What the client saw" and "Commit-statistics rows", and is never 0.
- S3. WHEN a member's log is read THEN `offset_commit_version` follows 3B.4.
- S4. WHEN the trials end THEN `gate` follows 3B.5, and the evidence has exactly the keys of 3B.5 and no host name.
- S5. WHEN C09 is rehearsed THEN 3B.6 holds, and every other rehearsal is unchanged.
- W1. WHEN the workflow is compared with `k02-cpu-smoke.yml` THEN it differs only as 3C.1 lists.
- W2. WHEN the lists of 2.3 are read THEN each holds the C09 entry, and a dispatch without a passing `Rehearsal C09` on its commit is refused.
- W3. WHEN the workflows are read THEN only `c09-commit-smoke.yml` sets the variable of 3C.2.
- W4. WHEN the variable is absent or false THEN the format is `Dedicated`. WHEN it is true THEN it is `AzureDiagnostics`, and the log categories, metrics, target and workspace are the same.

## 5. Invariants and safety rules

- No pull request dispatches a workflow, touches Azure or holds a credential (AGENTS.md hard safety rules 2 and 3).
- No role, network or private endpoint change. The smoke needs no new read role, because Hari runs the query.
- No baseline Kafka setting changes. Only C09 sets `enable.auto.commit` or debug `feature`.
- The smoke writes nothing under `results/`, has no `expected.yaml`, and runs no judge or archive.
- `scenario.yml` does not offer C09 until the run plan adds it.
- One ephemeral environment at a time, with the always-run destroy and stop (hard safety rules 5 and 6).
- Standing fixture rule. When an existing test's fixture is rejected by a check this plan adds or tightens, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The implementation notes list each change with the check that forces it, and the cold review and Codex review check each ([#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2).

## 6. Test map

`c09-member`:
- M1, M2 (`C09ConsumerProcessingDefinitionTests`): the packaged file loads with M1's values. Refused, one case each: a missing `debug`; an extra `stop`; `record_commit_statistics` as `"true"` and as `false`; C0 with `explicit`; `debug: cgrp`; C1 without the override; C0 with it. Profile: `[0, 16]`, `[31]` and an absent field load; `[]`, `[0, 0]`, `[32]`, `[-1]`, `["0"]` and `0` give `profile_target_partitions`. `ScenarioOverrideMetadataTests` gains the entry of 3A.3.
- M3, M4, M5 (`C09ExplicitCommitTests`, with a fake consumer and test clock): one message at partition 16, offset 41 gives the call order append processed, `Commit`, append commit, `Consume`, and a row with `submitted` offset 42. A commit that takes 700 ms on the test clock gives an end 700 ms after its start. `TopicPartitionOffsetException` with code 25 gives `partition_exception`, `error_code` 0 and the entry's code 25; the next message is processed. `KafkaException` with code 16 gives `request_exception`, 16 and empty `offsets`; the next message is processed. A fatal `KafkaException` gives its row, then exit 1 with `consumer_fatal_error`. A C0 member with the same message makes one `StoreOffset` and no `Commit`. Explicit mode with `enable.auto.commit` `true`, and automatic mode with `false`, each fail with no consumer built. The witness of C1 has `enable.auto.commit` `false` in `effective_settings`.
- M6 (`C09CommitStatisticsRowTests`): a report with `time` 1798459200 and brokers `sasl_ssl://ns.example:9093/0` (throttle max 900, cnt 3) and `GroupCoordinator` (`req.OffsetCommit` 42, throttle max 120, cnt 2) gives 1798459200, 42, 120 and 2. Without the second broker the last three are null. Without `req.OffsetCommit` only that one is null. `not json` gives four nulls. `ns.example` appears in no row. A callback after `Close` returned writes no row.
- M7 (`TargetPartitionTests`): the committed profile gives 1200 messages, 590 for partition 0 and 610 for partition 16; the first for each is due at 1000000 and 0 microseconds; all messages of one key go to one partition; a retry goes to the same partition as its first attempt. A profile without the field uses the topic overload. `C03AdmissionTests` gains the C09 pairs.
- M8 (`test_consumer_chart.py`): C09 renders in modes `consumer-subject`, `consumer-witness` and `loadgen` for C1, and is refused with a CPU or memory limit value.
- Other scenarios: the existing byte-equality tests of markers and rows pass unchanged.

`c09-smoke-script` (`test_c09_commit_smoke.py`, with stub commands and a fake clock). Calls are for one member and one partition unless stated, and "at 0.5 s steps" means start to start:
- S1, `above_limit`: 21 successful calls whose last one ends exactly 10.000000 s after the first one starts. With calls of 10 ms and the last end one microsecond later, it is `demand_above_limit`, not `above_limit`. 21 calls of 10 ms with 600 ms between them are `not_reached`, because 12 s lie outside calls. 20 calls in 1 s are `not_reached`. 21 calls in 1 s, of which one failed, are not `above_limit` and are `demand_above_limit`. 21 calls split over two members, or over two partitions, are `not_reached`.
- S1, `demand_above_limit`: 21 calls of 500 ms each with 100 ms between them span 12.5 s, with 2.0 s outside calls. The state is `demand_above_limit` and uninterrupted. The same set with one call for another partition in one gap is `demand_above_limit` and not uninterrupted. Time outside calls of exactly 10.000000 s counts, and one microsecond more does not.
- S1, maximum: 30 successful calls of 10 ms at 0.5 s steps give `max_successful_in_10_s` 20.
- S2: a covering report with maximum 120 gives 120. Covering reports with maximum 0 and count 0 give `"none_recorded"`. A report one second before the end of the first qualifying set, and none later, gives `"unavailable"`. Two members with sets and only one covered give `"unavailable"`. A covering row with nulls gives `"unavailable"`. No set gives `"unavailable"`.
- S3: a log with the `GroupCoordinator` line `Versions 0..8` gives 0, 8 and 8, and so does the same line with `GroupCoordinator/0`, and when it stands in a second log file of the Job; `0..12` gives 0, 12 and 9; the line only on another handle gives null; two different ranges give null.
- S4: the key sets equal 3B.5. One trial `above_limit` and one `not_reached` give `open`. `demand_above_limit` interrupted in both gives `shut`. The serialized file does not contain `servicebus`. A trial that is not `observed` makes `run` return 1; two `not_reached` trials make it return 0.
- S5 (`test_rehearsal.py`): a C09 rehearsal with scripted hosts is `counted`. It is `not_counted`, one case each, with `gate` `shut`, an `"unavailable"` throttle time, a null version, and both members on partition 0. `runner.phases('C09')` is `['C1']`, and `test_h1_no_smoke_path_remains` is as 3B.6 sets.

`c09-smoke-workflow`:
- W1 is a structural comparison of the two parsed workflows with the 3C.1 changes applied. W2 is the list edits of 2.3, and gate cases for a run titled `Rehearsal C09` (pass), one titled `Rehearsal C07` (fail) and an empty list (fail). W3 reads every file in `.github/workflows/`.
- W4 (`main.tftest.hcl`): the existing assertion at line 551 stays as it is and covers the default. A new run `eventhubs_legacy_log_format` with the variable true asserts `AzureDiagnostics` and the other values of that assertion.

## 7. Deployment assumptions

Live facts read for this plan (docs/agents/factory-planning.md "Live facts"):
- The current format writes lag rows that name no partition or group, and `OffsetCommit` rows arrive. Read: Hari's query results in [8146879466](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8146879466) and [8147117015](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8147117015), 2026-12-28.
- The smoke path this plan copies works on our cluster. Read: `GET /repos/{owner}/{repo}/actions/runs/50668005092/jobs`, 2026-12-20: job `smoke` 156345419919 from 19:32:49Z to 20:22:08Z; the run concluded `success`.

Assumptions that no test covers and no read shows. Q4 asks Hari to accept each by name, for this smoke only. No live evidence was taken for any of them, on an open or a fresh connection, idle or under load: each rests only on the source, search or reasoning it gives. The smoke observes D1, D3, D4 and D5:
- D1. Event Hubs accepts the `AzureDiagnostics` destination. Microsoft lists `AzureDiagnostics` as a table for each Event Hubs log category (L5). If Azure refuses it, `apply-ephemeral` fails, no trial runs, and the environment is destroyed.
- D2. Nobody reads the `AZMS` tables from outside this repository, for example with a saved query, workbook or alert. For this one run those tables get no Event Hubs rows.
- D3. The older format adds columns to the shared `AzureDiagnostics` table of the persistent workspace. Microsoft states that a new column is added the first time data for it arrives, and that data beyond 500 columns goes to `AdditionalFields` (L8). Destroying the environment does not remove them. The rows expire after 30 days (`infra/persistent/observability.tf` line 10).
- D4. The range assignor puts partitions 0 and 16 with different members on Event Hubs, as it does by its source (section 1b). If one member held both, `partitions` would show it and the gate could still open.
- D5. The `feature` lines reach the pod log and are inside the first 1 MiB, which is all that `collect-job` keeps. If not, the version is null, and the run plan must find another source.

## 8. Acceptance commands

- A1 (each pull request): `python3 -m unittest discover -s infra/scripts/phase/tests -p 'test_*.py'` and `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'`; on `c09-member` also `./scripts/verify-dotnet.sh --tier fast`. Evidence: exit 0 and the test counts.
- A2 (`c09-member`): `bash charts/parchwell/tests/check.sh`. Evidence: exit 0.
- A3 (`c09-member`): `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`. Evidence: `qualified` after 3A.9.
- A4 (`c09-smoke-script`): `PARCHWELL_SCENARIO=C09 PARCHWELL_REHEARSAL_ROOT=<new directory> PARCHWELL_REHEARSAL_BUILD=Release python3 infra/scripts/phase/phase.py rehearse` on a host with Docker. Evidence: `counted`, with both trials' rate states. Without Docker, the hosted rehearsal of 3D is the evidence, and the notes say so.
- A5 (`c09-smoke-workflow`): `bash infra/scripts/lifecycle/check-offline.sh`, and `terraform -chdir=infra/ephemeral test -test-directory=tests -no-color` after an init with `-backend=false`. Evidence: exit 0.
- A6 (each pull request): `npm run check:docs`.
- A7 (after merge): the 3D runs and the 3E answers, linked in a control action.

## 8a. Plan-check answers

- (a) Effort that scales with an unknown number: the dispatches (capped in 3D), the log query (5 runs, 3E), and the fixture changes (bounded by the files of section 2). No other.
- (b) Stricter or broader than the authority. The gate is that of ADR-022 Amendment 4 "Load" ([#1065 decision 8148360020](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1065#issuecomment-8148360020) point 4). It is stricter than criterion 1 in one way: it needs 21 successful calls within 10 s, not a short burst. It is looser in another: an uninterrupted `demand_above_limit` opens it without a measured rate above 2 calls per second. No decision on #1066 adopts that, so Q5 asks. It adds `target_partitions`, which "Load" leaves to the item plan (Q1). It runs no C0 and no stop on Azure, which no decision asks of the smoke. Criteria 2, 3, 4, 9 and 10 are deferred, not dropped (section 11).
- (c) Tests that depend on something neither on `main` nor in the pull requests: the version line and the `GroupCoordinator` entry come from librdkafka 2.16.0, read in its source (L1, L2) and exercised by the rehearsal's real client.
- (d) Routes: (1) `.NET verification`, `.github/workflows/dotnet-verification.yml`; (2) `Lifecycle verification`, which runs `check-offline.sh`; its lists at lines 58, 166 and 169 are extended by 2.3; (3) the C5 qualification, by 3A.9; (4) `scenario-rehearsal.yml` and `require_rehearsal` (`phase.py` lines 1947 to 1995), extended by 2.3; (5) `dispatch-state.py` line 19, extended by 2.3, so that the sweeper sees the run; (6) the `parchwell-scenarios` environment, which admits only `main` (docs/adr/ADR-023.md); (7) `test_h1_no_smoke_path_remains`, which rejects a smoke path today and changes by 3B.6; (8) `prepare_shared` (`phase.py` lines 494 to 520), which accepts any selected name and a run ID of at most 29 characters. (9) `Terraform verification`, covered by A5 and W4; (10) the build-file, verifier-test, wider-test and mutation-input gates of `.NET verification`, which send a finding to Hari (`scripts/gate-route.py`); the new `Content` lines of `c09-member` are such a finding, and that pull request already needs his approval; (11) `scripts/azure-trigger-gate.py`, which accepts a workflow with only `workflow_dispatch`; (12) `test_rehearsal_jobs_render_with_pinned_helm` (`test_rehearsal.py` line 1672), which renders every mode of each supported scenario, `verify` included; C09 adds no input that a mode requires. The plan check of revision 1 read routes 9 to 12 at the base commit and found that they accept. The later scored run also depends on the verifier, `scenario.yml` and `archive.py`, none of which admits C09 today; the run plan changes them (section 11).
- (e) Inputs of each check. (1) The loader takes its expected values from reader constants and selects the rule by the requested inventory ID. (2) The profile reader's range 0 to 31 is a constant; the topic's partition count is fixed in `infra/ephemeral/eventhubs.tf` line 15. (3) The worker compares the declared mode, from the scenario file, with the effective setting of the client configuration. (4) The chart's list is in the chart. The smoke's rate and throttle rules read the rows they describe, but the limit of 21 calls, the 10 s and the coverage rule are constants from the ADR, and they decide no validity. The log format answer compares with the run ID and the two partitions, both fixed before the logs are read.
- (f) none.

## 9. Sources

Read on 2026-12-28 with `curl`. GitHub access in this session covers this repository only, so librdkafka 2.16.0 was read from the source tree inside the npm package `@confluentinc/kafka-javascript` 1.11.1 (`rdkafka.h` line 170, `RD_KAFKA_VERSION 0x021000ff`). The [#1065 plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1065#issuecomment-8147954600) compared that tree's `rdkafka_request.c`, `rdkafka_broker.c`, `STATISTICS.md` and others with tag v2.16.0 and found them identical. It did not compare `rdkafka_range_assignor.c`.
- L1: `rdkafka_request.c` lines 3304 to 3318 (the `ApiKey` lines, debug context `feature`), line 1819 (OffsetCommit versions 0 to 9), lines 1713 and 1714 (throttle time from version 3); `rdkafka_conf.c` line 559 (`feature`); `rdkafka_cgrp.c` line 550 (`GroupCoordinator`); `rdkafka_broker.c` lines 5349 to 5358 (a logical handle's name) and 5686 to 5691 (the node ID in its log name); `rdkafka_request.c`, comment "If all partitions failed use error code from last partition as the global error".
- L2: `STATISTICS.md` lines 56 (`time`), 84 (`name`), 106 (`req`), 115 (`throttle`, in milliseconds) and 119 to 129 (`max`, `cnt`); `rdkafka_op.c` lines 1022 to 1031 (only values above 0 are added).
- L3: Confluent.Kafka 2.16.0, `lib/net8.0/Confluent.Kafka.xml` in its NuGet package: `IConsumer.Commit(ConsumeResult)` ("commits an offset of result.Offset + 1", `KafkaException` "if the request failed", `TopicPartitionOffsetException` "if the result is in error"), `TopicPartitionOffsetException.Results`, and `IProducer.Produce(TopicPartition, ...)`.
- L4: `rdkafka_range_assignor.c`, header comment: partitions "in numeric order", consumers "in lexicographic order".
- L5: Microsoft, [Event Hubs monitoring data reference](https://learn.microsoft.com/en-us/azure/event-hubs/monitor-event-hubs-reference): the table for each log category, and "Consumer lag is reported per partition and per consumer group". It shows no example lag row and lists no partition or group column for application metrics logs.
- L6: AzureRM provider, [azurerm_monitor_diagnostic_setting](https://github.com/hashicorp/terraform-provider-azurerm/blob/main/website/docs/r/monitor_diagnostic_setting.html.markdown), `log_analytics_destination_type`: "Possible values are `AzureDiagnostics` and `Dedicated`". Read on branch `main`, not at the pinned version; the offline Terraform test A5 validates the value with the pinned provider.
- L7: Microsoft, Kusto: [pack_all()](https://learn.microsoft.com/en-us/kusto/query/pack-all-function), [bag_keys()](https://learn.microsoft.com/en-us/kusto/query/bag-keys-function), [mv-expand](https://learn.microsoft.com/en-us/kusto/query/mv-expand-operator), [make_set()](https://learn.microsoft.com/en-us/kusto/query/make-set-aggregation-function), [replace_regex()](https://learn.microsoft.com/en-us/kusto/query/replace-regex-function).
- L8: Microsoft, [AzureDiagnostics table](https://learn.microsoft.com/en-us/azure/azure-monitor/reference/tables/azurediagnostics).
- L9: Microsoft, [Kafka troubleshooting guide](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-troubleshooting-guide): "Offset commits are throttled to 2 calls/second per partition with a maximum internal log size of 1 MB".

## 10. Open questions for Hari

- **Q1. How does the load go over the limit?** Recommended: the new optional profile field `target_partitions`, with partitions 0 and 16 (3A.2, 3A.7). Alternative: keep 32 partitions and remove the processing delay. A member would then need about 32 commits per second, or 31 ms for two appends and one commit. No measurement shows that it can, and a failed smoke costs a run. The cost of the recommendation is that the load generator chooses the partition for C09, so the result covers a load on two partitions.
- **Q2. Who reads the log?** Recommended: Hari runs the one query of 3E and posts its result, as he did for the step 0 check. Alternative: a workflow that queries the workspace. That needs a new workflow, and probably a read role that Hari would add in `infra/persistent`, for a single yes or no. If H02 goes ahead, its own plan builds that workflow.
- **Q3. May `test_h1_no_smoke_path_remains` admit one smoke method?** Recommended: yes, as 3B.6 sets, until the run plan removes it again. Without it, the smoke cannot be rehearsed and criterion 8 cannot be met.
- **Q4. Does Hari accept D1 to D5 of section 7 by name, for this smoke only?** Recommended: yes. D3 is the one with a lasting effect: new, empty columns stay in a shared table.
- **Q5. Does the ADR's gate satisfy criterion 1?** Recommended: yes. If Event Hubs throttles by delaying its answers, the measured rate falls to about 2 per second, and a smoke could then never show more. The ADR accepts an uninterrupted `demand_above_limit` for that reason. The scored result would still publish the measured rate and say which state it reached. Alternative: require `above_limit`, and stop C09 for a new decision when the smoke does not reach it.

## 11. Deferred work

| Item | On the verdict path? | Responsible step | Prerequisites and why deferred | Completion evidence | Gate it blocks |
|---|---|---|---|---|---|
| C09 run plan: hypotheses, decision rules, expected outcome, the stop in both configurations, the load and window, C0 in `phase.py`, verifier, `scenario.yml`, archive and scenario rehearsal | Yes | A `plan-pr` session on #1066 | The smoke's rate state, commit durations and cycle time; ADR-022 "Load" sizes the run from them | An approved plan on #1066 | The C09 dispatch |
| Verifier support for the two new commit keys and the `commit_statistics` row. `ConsumerArtifactCodec.cs` line 83 accepts exactly today's keys | Yes | The run plan | No verifier runs in the smoke | Its merged pull request with tests | The C09 dispatch |
| Whether the published pod logs may hold the namespace host name, which the `feature` lines contain | Yes | The run plan asks Hari or picks another source | The smoke uploads no pod log | A decision or a contract in that plan | The C09 dispatch |
| Statement that the count of `consumer_commit_unresolved_at_stop` repeats can miss some ([#1065 check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1065#issuecomment-8148565933)) | Yes | The run plan's published wording | It concerns the stop | The approved wording | The C09 verdict |
| Mutation acceptance on `main` for the shared inputs of `c09-member` and the later verifier change | Yes | The run plan budgets it; the control session dispatches | The C09 verifier pull request | A passing applicable run (docs/agents/factory-scenarios.md "Evidence pack") | Publication of the C09 evidence pack |
| Removing `rehearse_commit_smoke` and retiring the smoke workflow with its log format variable | No | The run plan's pull requests | The scenario rehearsal replaces it | `test_h1_no_smoke_path_remains` back to an empty list | None |
| H02: go ahead or publish the gap | No, for C09 | The control session of #1061, by [decision 8147126914](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8147126914) point 3 | The 3E answers | The recorded answers | H02's start |

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it would need to change a contract of section 3, a requirement or the scope; when A3 reports a target re-measurement; or when the rehearsal's gate stays `shut`, because the load of section 1b then does not work even without a limit.

## 13. Size estimate

Estimates, 2026-12-28, by comparison with the planned sizes of the K04 smoke pull requests; not measured:
- `c09-member`: about 30 files, 900 to 1200 changed lines.
- `c09-smoke-script`: about 11 files, 1000 to 1400 changed lines.
- `c09-smoke-workflow`: about 16 files, 500 to 650 changed lines.

## Reading list

```reading-list
base 5350fc1f1a095e87b5caea1c01c49ade57dd806b
change scenarios/C09/scenario.yaml
change scenarios/profiles/c09-consumer.yaml
change src/Parchwell.Kafka/Configuration/KafkaScenarioOverrideSetting.cs
change src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs
change src/Parchwell.Scenarios/Loading/ProfileReader.cs
change src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs
change src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingOptions.cs
change src/Parchwell.Enrichment/ConsumerProcessing/ScenarioConsumerProcessingPlanSource.cs
change src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingPlan.cs
change src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs
change src/Parchwell.Enrichment/ConsumerProcessing/ConsumerRecordCodec.cs
change src/Parchwell.Enrichment/Parchwell.Enrichment.csproj
change src/Parchwell.LoadGen/Parchwell.LoadGen.csproj
change src/Parchwell.LoadGen/Run/Input/LoadGenHostOptions.cs
change src/Parchwell.LoadGen/Run/Execution/RunExecutor.cs
change src/Parchwell.LoadGen/Run/Workload/WorkloadGenerator.cs
change charts/parchwell/templates/_consumer.tpl
change charts/parchwell/values.schema.json
change charts/parchwell/tests/test_consumer_chart.py
change tests/Parchwell.Kafka.Tests/Configuration/ScenarioOverrideMetadataTests.cs
change tests/Parchwell.Scenarios.Tests/C09ConsumerProcessingDefinitionTests.cs
change tests/Parchwell.Enrichment.Tests/ConsumerProcessing/C09ExplicitCommitTests.cs
change tests/Parchwell.Enrichment.Tests/ConsumerProcessing/C09CommitStatisticsRowTests.cs
change tests/Parchwell.LoadGen.Tests/Workload/TargetPartitionTests.cs
change tests/Parchwell.LoadGen.Tests/Host/C03AdmissionTests.cs
change tests/Parchwell.ArchitectureTests/DeploymentContracts/EnrichmentScenarioPackagingTests.cs
change tests/Parchwell.ArchitectureTests/DeploymentContracts/ChartContractTests.cs
change tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
change docs/operations/scenario-contract.md
change docs/operations/chart-contract.md
change infra/scripts/phase/c09_commit_smoke.py
change infra/scripts/phase/phase.py
change infra/scripts/phase/rehearsal.py
change infra/scripts/phase/tests/test_c09_commit_smoke.py
change infra/scripts/phase/tests/test_rehearsal.py
change infra/scripts/phase/tests/test_phase.py
change infra/scripts/phase/tests/test_workflow.py
change infra/scripts/phase/tests/test_c06_static_smoke.py
change infra/scripts/phase/tests/test_k02_cpu_smoke.py
change infra/scripts/phase/tests/test_k03_memory_smoke.py
change infra/scripts/phase/tests/test_storage_readiness_workflow.py
change docs/operations/c09-commit-smoke.md
change docs/operations/rehearsal.md
change docs/operations/terraform.md
change .github/workflows/c09-commit-smoke.yml
change .github/workflows/scenario-rehearsal.yml
change infra/ephemeral/variables.tf
change infra/ephemeral/observability.tf
change tests/terraform/ephemeral/main.tftest.hcl
change infra/scripts/lifecycle/dispatch-state.py
change infra/scripts/lifecycle/check-offline.sh
change infra/scripts/tests/test_c09_commit_smoke_workflow.py
change infra/scripts/tests/test_dispatch_state.py
section AGENTS.md heading Hard safety rules
section CLAUDE.md heading Model bindings
section docs/agents/factory.md heading Item lifecycle
section charts/parchwell/tests/check.sh lines 1-16
section infra/ephemeral/network.tf lines 1-1
section scripts/decision-log.py lines 1-40
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol input_maps
section scripts/gate-route.py lines 1-30
section scripts/azure-trigger-gate.py lines 1-30
section docs/adr/ADR-022.md lines 184-232
section docs/adr/ADR-001.md lines 1-18
section docs/adr/ADR-023.md lines 1-16
section docs/agents/factory-planning.md heading Item lifecycle step 1: Plan and plan check
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/blueprint.md line 179
section docs/blueprint.md lines 536-558
section docs/blueprint.md line 652
section docs/blueprint.md line 770
section scenarios/C18/scenario.yaml lines 1-39
section scenarios/profiles/c07-consumer.yaml lines 1-21
section src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs lines 140-188
section src/Parchwell.LoadGen/Run/Workload/WorkloadGenerator.cs lines 116-160
section src/Parchwell.LoadGen/Run/Execution/RunExecutor.cs lines 150-185
section src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs lines 46-240
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingPlan.cs lines 45-97
section src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactCodec.cs lines 82-90
section charts/parchwell/templates/_consumer.tpl lines 1-20
section infra/scripts/phase/k02_cpu_smoke.py lines 1-90
section infra/scripts/phase/k03_memory_smoke.py lines 1-40
section infra/scripts/phase/archive.py lines 312-312
section infra/scripts/phase/phase.py lines 28-46
section infra/scripts/phase/phase.py lines 494-520
section infra/scripts/phase/phase.py lines 1946-2035
section infra/scripts/phase/tests/test_rehearsal.py lines 494-530
section infra/scripts/lifecycle/lifecycle.sh lines 110-155
section .github/workflows/k02-cpu-smoke.yml lines 1-60
section .github/workflows/scenario.yml lines 88-94
section .github/workflows/dotnet-verification.yml lines 1-60
section docs/operations/k02-cpu-smoke.md heading Trials and bounds
section infra/ephemeral/eventhubs.tf lines 13-20
section infra/ephemeral/identity.tf lines 1-30
section infra/persistent/observability.tf lines 1-20
```
