Revision: 1

# Plan: the verifier reads C09's commit records (c09-verifier-records)

One pull request lets the verifier read the two row shapes that C09 members already write: the explicit commit row with its start and end times, and the commit-statistics row. It judges nothing, admits no C09 run, and changes nothing for any other scenario. It needs no number from the smoke that is dispatched now.

**Read this first.** Two missing keys are not the only gap. The worker writes `submitted` as one object, and the verifier accepts only an array. Adding the two keys alone would still make every C1 record invalid. Section 3.1 fixes the shape to what the worker writes.

Base commit: `main` at `746687b4e9afeb48d300496a02858a66859d5152`. Every repository citation is read at that commit. Plan branch `claude/1066-plan`.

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

This plan completes none of them. It is preparation for criteria 3 and 4: the commit rate, the throttle time and the last commit can only be judged from rows that the verifier can read. It names no Azure run. Criteria 5 to 7 belong to the [c09-commit-smoke plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8149457348).

Goal. After the pull request merges, the verifier's record reader returns every value of a C09 member's explicit commit rows, callback commit rows, commit-statistics rows and consumer-error rows, and refuses a row of another shape.

Reading taken (docs/agents/factory.md "Act or ask"). The verifier support splits in two. This pull request is the reading. The judging waits for the C09 run plan. Two reasons:
- The rate rules, the last commit and the order of incomplete reasons meet in one judgement, and the stop is one of their inputs. The [control action 8162123418](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8162123418) asks this plan not to fix the stop.
- A new judgement class is a mutation target, as each K item's is (`tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py`, `TARGETS`), and needs a sizing run. Judging in two pull requests would pay for that twice. The reader's files are not targets, so this pull request needs no sizing run.

Authority, in creation order (`scripts/decision-log.py --issue 1066 --issue 1061`, 2026-12-28, exit 0):
- The issue body of #1066, split entry 4 of #1061. Its predecessor, [#1070](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/1070), has merged. `ready-for-agent` is on #1061.
- [Decision 8147203951](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8147203951), which adopts [8143867528](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8143867528) points 1 and 2 and [8147126914](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8147126914) points 1, 3 and 4.
- [Approval 8152061944](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8152061944) of the c09-commit-smoke plan, revision 2. Its section 3A.6 fixes the rows, and its section 11 gives the verifier support to later C09 work. Its three pull requests have merged.
- docs/adr/ADR-022.md "Record" (line 21) and "Amendment 4: C09" (lines 184 to 232).

The control action above is context, not authority. It suggests this scope.

Approval route. The plan changes `src/Parchwell.Verifier/`, a protected path, so it is reserved to Hari (docs/agents/factory-control.md "Plan approval", reserved item 2). It names no run in the `parchwell-scenarios` environment, so its `## Approval` needs no thumbs-up.

## 1a. Plan template

```
Item: C09 offset commits throttled at 2 per second per partition: verifier records (preparation for the C09 run plan)
Hypothesis: none. The run plan sets them.
Decision rules: none. The run plan sets them.
Configurations: none changed.
Fault injected: none.
Measures: none. Nothing runs on Azure.
Repeats: none.
Repeat timeline: not applicable; no configuration, stop, load or window changes.
Harness changes needed: the verifier's consumer record reader accepts C09's rows (section 3).
Enforced checks: (1) the closed shape of a C09 commit row, by its source; (2) the closed shape and value types of a commit_statistics row; (3) both only in a C09 record; (4) no stop receipt in a C09 record. Inputs in section 8a (e).
Expected outcome file: none.
```

## 2. Scope

One pull request, `c09-verifier-records`. Files allowed to change:

1. `src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactCodec.cs`, `ConsumerArtifactReader.cs`, `ConsumerArtifacts.cs` and `ConsumerVerificationPlan.cs` (section 3).
2. `tests/Parchwell.Verifier.Tests/Consumer/C09ArtifactCodecTests.cs` (new).
3. `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/C09ExplicitCommitTests.cs` and `C09CommitStatisticsRowTests.cs`: added tests only (section 6, T1).
4. `docs/operations/verifier-contract.md`: a new section `## C09 consumer records`, directly before `## C5 phase, blob and receipt contract` (section 3.4).
5. `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, only as `renew` writes it (section 3.5).

Hari merges it.

Paths that must not change: `results/`, `scenarios/`, `src/Parchwell.Enrichment/`, `src/Parchwell.Scenarios/`, `src/Parchwell.Kafka/`, every other file of `src/Parchwell.Verifier/`, every existing test method, `infra/`, `charts/`, `.github/`, `docs/adr/`, `docs/blueprint.md`, and every other file under `tests/Parchwell.Verifier.Tests/Mutation/`.

## 3. External contracts

A record is a C09 record when its registration's `scenario_id` is `C09`. Rows below hold exactly the keys named, in any order. A row that breaks a rule makes the member's record invalid with today's reason, `consumer_record_invalid`.

### 3.1 The commit row in a C09 record

The common keys are `schema_version`, `kind`, `instance_id` and `row_sequence`.

| `source` | Keys after the common ones | `submitted` |
|---|---|---|
| `explicit` | `source`, `outcome`, `error_code`, `error_reason`, `submitted`, `offsets`, `commit_started_utc`, `commit_ended_utc`, `event_utc` | one object with exactly `topic`, `partition`, `offset` |
| `callback` | today's: `source`, `outcome`, `error_code`, `error_reason`, `submitted`, `offsets`, `event_utc` | null |

- The two times use the format of every other time in a record. The reader returns both.
- The reader returns the submitted object as a list of one entry, so later code sees one form.
- Every rule that the reader applies today to the pair of `source`, `outcome`, `error_code`, `submitted` and `offsets` stays and applies to these rows.
- An explicit row whose end is before its start is read, not refused. docs/adr/ADR-022.md "Invalid run" gives that case its own reason, `consumer_explicit_commit_record_invalid`, and refusing it here would hide that reason behind `consumer_record_invalid`.
- An explicit row is read in both configurations. The ADR gives an explicit row in C0 the same reason, so that too is for the judgement.

### 3.2 The commit-statistics row

`kind` is `commit_statistics`. After the common keys it holds `report_time`, `offset_commit_requests`, `throttle_max_ms`, `throttle_count` and `event_utc`.

Each of the four values is a non-negative 64-bit integer or null, and each may be null by itself. The reader returns null as null, never as 0. A count, an epoch time and a window's largest value cannot be negative in the client's statistics (S1, S2).

### 3.3 Where the rows are allowed

- A C09 record also admits `consumer_error` rows, in today's shape, because C09 members record consumer errors.
- A C09 registration holds the common keys only.
- A C09 record with a stop receipt is invalid. C09 declares no stop yet. The run plan adds the stop, and with it the stop rows, the stop receipt and the shutdown mode (section 11).
- In every other scenario's record, a `commit_statistics` row and an explicit commit row with the two times stay invalid, and an explicit commit row keeps today's shape, with `submitted` as an array.
- C09 is not added to any list that admits a verify run: `IsConsumerScenario`, `ScenarioConsumerVerificationPlanSource` and `PhaseWireCodec` stay as they are. So a C09 verify is still refused, and until the run plan's verifier work merges only tests reach these rules.

### 3.4 The contract text

`## C09 consumer records` in `docs/operations/verifier-contract.md` opens with this text, and then states 3.1 to 3.3:

> The verifier can read the records of a C09 member, but it does not judge a C09 repeat yet. A C09 consumer verify is refused at startup.

### 3.5 Mutation qualification

The pull request changes shared mutation inputs and no mutation target. After the cold review clears it, the implementer fetches full history (`git fetch --unshallow` in a shallow clone), then runs `c5_runtime.py renew` with the basis `C09 verifier records (issue 1066, items/1066/plan-c09-verifier-records.md): shared inputs only; no target changes.` and commits what it writes. In a shallow clone the command fails with `missing_measurement` and `stale_inputs`; that is not a finding about the change.

## 4. Requirements

- R1. WHEN a C09 record holds an explicit commit row of 3.1 THEN the reader returns its outcome, error, submitted entry, offsets, start and end.
- R2. WHEN a C09 commit row lacks a key of its source's shape, has another key, or has `submitted` in another form THEN the record is invalid.
- R3. WHEN the end of an explicit row is before its start, or the row is in a C0 record, THEN the row is read and the record stays valid.
- R4. WHEN a C09 record holds a `commit_statistics` row of 3.2 THEN the reader returns its four values, with null as null.
- R5. WHEN a `commit_statistics` value is negative, is not an integer, or its key is missing, or the row has another key, THEN the record is invalid.
- R6. WHEN a C09 record holds a `consumer_error` row THEN it is read. WHEN it holds a stop receipt THEN the record is invalid.
- R7. WHEN another scenario's record holds a row that only C09 may have THEN that record is invalid, and every row it accepts today is still accepted.
- R8. WHEN a registration names C09 but the judged run is another scenario THEN the repeat is invalid with `consumer_registration_invalid`, as today.
- R9. WHEN the worker writes the rows of section 6 "Literal lines" THEN their bytes are those lines, and the reader accepts the same lines.

## 5. Invariants and safety rules

- No workflow is dispatched, and nothing touches Azure or holds a credential (AGENTS.md hard safety rules 2 and 3).
- No expected outcome, result, verdict or judgement changes.
- The reader never turns a missing value into 0.
- The verifier does not reference the worker's project. Section 6 ties the two through the same literal lines, so no assembly reference is added.
- Standing fixture rule. When an existing test's fixture is rejected by a check this plan adds or tightens, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The implementation notes list each change with the check that forces it, and the cold review and Codex review check each ([#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2). None is expected, because every new rule applies to C09 records only and no existing verifier test has one.

## 6. Test map

### Literal lines

Each is one line, without its line feed. I produced them on 2026-12-28 by calling `ConsumerRecordCodec` at the base commit in a scratch clone.

L1, returned:

```json
{"schema_version":1,"kind":"commit","instance_id":"subject","row_sequence":2,"source":"explicit","outcome":"returned","error_code":0,"error_reason":null,"submitted":{"topic":"document-events","partition":16,"offset":42},"offsets":[{"topic":"document-events","partition":16,"offset":42,"error_code":0}],"commit_started_utc":"2026-12-28T12:00:00.0000000Z","commit_ended_utc":"2026-12-28T12:00:00.7000000Z","event_utc":"2026-12-28T12:00:00.7000000Z"}
```

L2, partition exception with code 25:

```json
{"schema_version":1,"kind":"commit","instance_id":"subject","row_sequence":2,"source":"explicit","outcome":"partition_exception","error_code":0,"error_reason":null,"submitted":{"topic":"document-events","partition":16,"offset":42},"offsets":[{"topic":"document-events","partition":16,"offset":42,"error_code":25}],"commit_started_utc":"2026-12-28T12:00:00.0000000Z","commit_ended_utc":"2026-12-28T12:00:00.7000000Z","event_utc":"2026-12-28T12:00:00.7000000Z"}
```

L3, request exception with code 16 and reason `synthetic`:

```json
{"schema_version":1,"kind":"commit","instance_id":"subject","row_sequence":2,"source":"explicit","outcome":"request_exception","error_code":16,"error_reason":"synthetic","submitted":{"topic":"document-events","partition":16,"offset":42},"offsets":[],"commit_started_utc":"2026-12-28T12:00:00.0000000Z","commit_ended_utc":"2026-12-28T12:00:00.7000000Z","event_utc":"2026-12-28T12:00:00.7000000Z"}
```

L4, statistics with values:

```json
{"schema_version":1,"kind":"commit_statistics","instance_id":"subject","row_sequence":3,"report_time":1798459200,"offset_commit_requests":42,"throttle_max_ms":120,"throttle_count":2,"event_utc":"2026-12-28T12:00:00.7000000Z"}
```

L5, statistics from text that is not a report:

```json
{"schema_version":1,"kind":"commit_statistics","instance_id":"subject","row_sequence":3,"report_time":null,"offset_commit_requests":null,"throttle_max_ms":null,"throttle_count":null,"event_utc":"2026-12-28T12:00:00.7000000Z"}
```

### Worker side (`tests/Parchwell.Enrichment.Tests/`)

- T1 (R9). In `C09ExplicitCommitTests`: `ConsumerRecordCodec.ExplicitCommit` for instance `subject`, row 2, topic `document-events`, partition 16, submitted offset 42, start 2026-12-28T12:00:00Z, end and row time 700 ms later, gives L1 with no failure, L2 with a `TopicPartitionOffsetException` of code 25 at offset 42, and L3 with a `KafkaException` of code 16 and reason `synthetic`, each followed by one line feed. In `C09CommitStatisticsRowTests`: `CommitStatistics` for row 3 gives L4 from a report with `time` 1798459200 and a `GroupCoordinator` entry with `req.OffsetCommit` 42, `throttle.max` 120 and `throttle.cnt` 2, and L5 from `not json`.

### Verifier side (`C09ArtifactCodecTests`)

The tests load records through `ConsumerArtifactReader`, as `K04ArtifactCodecTests` does, except where one is named otherwise. The literal lines are used with their `row_sequence` set to their place in the record; nothing else in them changes.

- T2 (R1, R9). A C1 record with L1 is valid. The row has outcome `returned`, error code 0, submitted `[(document-events, 16, 42)]`, one offset with error code 0, start 12:00:00.0000000 and end 12:00:00.7000000. L2 gives `partition_exception`, 0 and an offset with code 25. L3 gives `request_exception`, 16, `synthetic` and no offset.
- T3 (R1). A callback row of today's shape in the same C1 record is valid and returns no start and no end.
- T4 (R2). L1 is refused, one case each: without `commit_started_utc`; without `commit_ended_utc`; with an extra key `extra`; with `submitted` as an array of that one entry; with `submitted` null; with `submitted` lacking `partition`; with an extra key inside `submitted`; with `submitted.partition` -1; with `commit_started_utc` null; with `commit_ended_utc` `2026-12-28T12:00:00Z`; with `submitted.offset` 43, which then differs from the returned offset. A callback row with both times is refused. L1 with `source` changed to `callback` is refused. L3 with `error_code` 0 is refused.
- T5 (R3). L1 with the end 1 tick (100 ns) before the start is read, and the record is valid. So is one with the end equal to the start. L1 in a record of configuration C0 is read, and the record is valid.
- T6 (R4, R9). L4 gives 1798459200, 42, 120 and 2. L5 gives four nulls. Four more cases set one of L4's values to null each, and only that one is null. All four values 0 are read as 0. `throttle_max_ms` 9223372036854775807 is read as that value.
- T7 (R5). L4 is refused, one case each for every one of the four keys: missing; -1; `"1"`; 1.5. It is also refused with an extra key `broker`, and with `throttle_max_ms` 9223372036854775808.
- T8 (R6). A C09 record with a `consumer_error` row (source `error_handler`, code -195, not fatal, reason `synthetic`) is valid and returns it. A C09 record with a `stop-receipt.json` is invalid.
- T9 (R7). L4 in a record of C03, C18 and K04 is refused, and so is L1, one case each. An explicit row of today's shape, with `submitted` as an array and no times, is still read in a C03 record. The existing tests of `tests/Parchwell.Verifier.Tests/Consumer/` pass unchanged.
- T10 (R8). In a judged C03 repeat of `ConsumerJudgementFixture`, a subject registration whose scenario is `C09` gives an invalid result with reason `consumer_registration_invalid`.

No test pins that a C09 stop row is refused, or that a C09 verify is refused at startup. Both rules are temporary, and a test would have to be changed by the run plan.

## 7. Deployment assumptions

None. The rows a deployed member writes come from `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerRecordCodec.cs` in the image, and T1 covers their bytes offline. Which values Event Hubs causes in them, such as an error code or a throttle time, does not affect the reader, because every value the worker can write is accepted or is refused by a rule above. Nothing in this pull request is deployed for C09 until the run plan.

Live fact. The smoke is not finished. Read: `GET /repos/{owner}/{repo}/actions/runs/52369573744` on 2026-12-28: status `waiting`, no conclusion. No part of this plan depends on it.

## 8. Acceptance commands

- A1: `./scripts/verify-dotnet.sh --tier fast`. Evidence: exit 0 and the test counts.
- A2: `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, in a clone with full history, after 3.5. Evidence: `"status": "qualified"`.
- A3: `python3 scripts/mutation-gate-inputs.py check --base origin/main --head HEAD`. Evidence: `mutation-gate-inputs: pass`.
- A4: `npm run check:docs`. Evidence: exit 0.
- A5: the required checks of the pull request on its final head.

## 8a. Plan-check answers

- (a) Effort that scales with an unknown number: none. The fixture changes are bounded by the rule of section 5, and none is expected. No mutation run and no sizing run is part of this plan (section 11).
- (b) Stricter or broader than the authority: `submitted` is one object, as the approved smoke plan 3A.6 sets and the worker writes. ADR-022 "Record" speaks of "submitted entries" and names no JSON form. The value rules of 3.2 are stricter than the smoke module's, which accepts any integer; no authority sets a sign. The criteria of section 1 are deferred, not dropped.
- (c) Tests that depend on something neither on `main` nor in the pull request: none. The literal lines come from the worker's code on `main`, and T1 checks them.
- (d) Routes, read at the base commit:
  1. `.NET verification`, `.github/workflows/dotnet-verification.yml`: builds and tests the change. A new test class needs no line in `scripts/dotnet-test-shards.tsv`, whose header says that the implicit shard "rest" runs every class not named.
  2. The C5 qualification (`c5_runtime.py`, `check` and `renew_v2`): accepts. I dry-ran it in a scratch clone with full history on 2026-12-28, with a comment line added to each of the four source files of section 2 and a new test file. `renew` answered `renewed` for those five paths, and `check` then answered `qualified`.
  3. The mutation-input gate (`scripts/mutation-gate-inputs.py`, rules R1 to R10): accepts, because no threshold, target, exclusion or budget changes.
  4. The verifier-test gate (`scripts/check-verifier-tests.py`): it fails on deleted or changed tests, and this plan only adds a file there. Any finding goes to Hari through `scripts/gate-route.py`, and he merges this pull request anyway.
  5. Later step, the judged C09 repeat: rejects today. `IsConsumerScenario` (`ConsumerVerificationPlan.cs` line 93), `TryGetPlan` (`ScenarioConsumerVerificationPlanSource.cs` line 28) and `MatchesPhaseConfiguration` (`PhaseWireCodec.cs` line 350) do not name C09. The goal of this plan does not need them. The run plan changes them (section 11).
- (e) Inputs of each check:
  - Which record is a C09 record: the registration's `scenario_id`, read from the data. This cannot let wrongly formed data through: the judgement compares that ID with the scenario of the verify run, an option fixed outside the data, and makes the repeat invalid when they differ (`ConsumerJudgement.cs` lines 40 and 41). T10 shows it. The reader chooses every scenario's rules this way today.
  - Which commit shape applies: the row's own `source`. This cannot let wrongly formed data through, because each source has one closed shape, and the outcome, `submitted` and the times must all fit it. A row that names the wrong source fails (T4: a callback row with times, and L1 renamed to `callback`).
  - The key sets, value types and sign rules: constants of the reader.
- (f) none.

## 9. Sources

- S1: librdkafka v2.16.0, [STATISTICS.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md) lines 56 (`time`, "Wall clock time in seconds since the epoch"), 106 (`req`, "value is the number of requests sent"), 115 (`throttle`, in milliseconds), 126 (`max`, "Largest value") and 129 (`cnt`, "Number of values sampled"). Read with `curl` on 2026-12-28.
- S2: librdkafka v2.16.0, [src/rdavg.h](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdavg.h), `rd_avg_init` (line 234) and the rollover (line 169) set the window to 0, and `rd_avg_add` (line 83) changes the largest value only when a new value is greater than it. So it is never negative. ADR-022 Amendment 4 "Context" adds that only throttle times above 0 are recorded (its source S72).
- Repository: `ConsumerRecordCodec.cs`, `ExplicitCommit` and `CommitStatistics`; `ConsumerArtifactCodec.cs` line 82 onward (`case "commit"`); `ConsumerArtifactReader.cs` lines 23 to 30 (which rows a scenario admits).

## 10. Open questions for Hari

None.

## 11. Deferred work

| Item | On the verdict path? | Responsible step | Prerequisites and why deferred | Completion evidence | Gate it blocks |
|---|---|---|---|---|---|
| Judging C09: rate state, published rate, failed commits, durations, throttle time and its coverage, last commit, the invalid conditions and the order of incomplete reasons; the projected keys; admitting C09 to a verify run | Yes | The C09 run plan, a `plan-pr` session on #1066 | The smoke's result and the stop. One judgement change costs one sizing run (section 1) | Its merged pull request with tests | The C09 dispatch |
| Tests for two rules that the cold review of [#1075](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/1075) found untested in `infra/scripts/phase/c09_commit_smoke.py`, as [control action 8162123418](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8162123418) records: the statistics coverage cases, and leaving out the time of commit calls on another partition | Yes | The C09 run plan, whose test map gives each rule its own case with literal values | This pull request implements neither rule | Those tests in the judging pull request | The C09 dispatch |
| The stop in C09's record: stop rows, stop receipt, shutdown mode | Yes | The C09 run plan | The scenario file declares no stop yet | The same pull request | The C09 dispatch |
| Mutation acceptance on `main` for this change | Yes | The control session dispatches it after the judging pull request merges | One passing run on a later `main` commit covers both changes (docs/agents/factory-scenarios.md "Evidence pack"). A run for this change alone would be repeated. The run plan sets its cap | A passing applicable run whose commit contains this change | Publication of the C09 evidence pack, not this merge |

Cost and cap of mutation acceptance. This plan's cap is 0 runs, so there is no exhaustion action. For the run plan's budget: the last two full `verifier-c5-mutation.yml` runs took 56 and 142 minutes from creation to last update ([52074046038](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52074046038) and [52079986856](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52079986856), 2026-12-27, read from the runs API). They use GitHub runners, not Azure. The weekly sweep of factory-scenarios.md is separate and unchanged.

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it would need to change a contract of section 3, a requirement or the scope; when T1 shows that the worker writes other bytes than L1 to L5; or when `renew` or `check` of 3.5 rejects the change in a clone with full history.

## 13. Size estimate

Estimate, 2026-12-28, by comparison with `K04ArtifactCodecTests.cs` and the K04 parts of the reader; not measured: 9 files, 350 to 500 changed lines, of which about 60 are product code. The lines that `renew` writes are extra.

## Reading list

```reading-list
base 746687b4e9afeb48d300496a02858a66859d5152
change src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactCodec.cs
change src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactReader.cs
change src/Parchwell.Verifier/Common/Consumer/ConsumerArtifacts.cs
change src/Parchwell.Verifier/Common/Consumer/ConsumerVerificationPlan.cs
change tests/Parchwell.Verifier.Tests/Consumer/C09ArtifactCodecTests.cs
change tests/Parchwell.Enrichment.Tests/ConsumerProcessing/C09ExplicitCommitTests.cs
change tests/Parchwell.Enrichment.Tests/ConsumerProcessing/C09CommitStatisticsRowTests.cs
change docs/operations/verifier-contract.md
change tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
section src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactCodec.cs lines 10-34
section src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactCodec.cs lines 65-135
section src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactReader.cs lines 18-50
section src/Parchwell.Verifier/Common/Consumer/ConsumerArtifacts.cs lines 21-34
section src/Parchwell.Verifier/Common/Consumer/ConsumerVerificationPlan.cs lines 92-121
section src/Parchwell.Verifier/Common/Consumer/ScenarioConsumerVerificationPlanSource.cs lines 25-30
section src/Parchwell.Verifier/Common/Phase/PhaseWireCodec.cs lines 349-351
section src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs lines 36-43
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerRecordCodec.cs lines 274-337
section tests/Parchwell.Verifier.Tests/Consumer/K04ArtifactCodecTests.cs lines 1-75
section tests/Parchwell.Verifier.Tests/Consumer/ConsumerWireFixture.cs lines 28-90
section tests/Parchwell.Verifier.Tests/Consumer/ConsumerJudgementFixture.cs lines 30-65
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py lines 27-67
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol renew_v2
section scripts/mutation-gate-inputs.py lines 1-66
section scripts/check-verifier-tests.py lines 1-24
section scripts/gate-route.py lines 1-30
section scripts/dotnet-test-shards.tsv lines 1-9
section scripts/decision-log.py lines 1-40
section infra/scripts/phase/c09_commit_smoke.py symbol throttle_time
section infra/scripts/phase/c09_commit_smoke.py symbol demand_sets
section docs/operations/verifier-contract.md heading K04 consumer verify
section docs/adr/ADR-022.md line 21
section docs/adr/ADR-022.md lines 184-232
section docs/agents/factory.md heading Item lifecycle
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-planning.md heading Item lifecycle step 1: Plan and plan check
section docs/agents/factory-scenarios.md heading Evidence pack
section AGENTS.md heading Hard safety rules
section .github/workflows/dotnet-verification.yml lines 1-60
```
