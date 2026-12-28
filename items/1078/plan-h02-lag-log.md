Revision: 2

# Plan: a read-only workflow that reads the Azure lag log (h02-lag-log)

One pull request adds a manual workflow that reads consumer lag rows from the Log Analytics workspace and publishes only their times, partition, consumer group and count. Its first run reads the rows that the finished C09 smoke left there, so it needs no new Azure environment. What it shows decides how the H02 run can match the two lag values in time.

**Read this first.** This plan does not finish H02. It is the first of two plans. The run plan (section 11) needs facts that only this read can give, above all how precise the log's event time is. The smoke's rows are deleted 30 days after they arrived (`infra/persistent/observability.tf` line 10), so the first read must happen before 2027-01-27.

Base commit: `main` at `746687b4e9afeb48d300496a02858a66859d5152`. Every repository citation is read at that commit. Plan branch `claude/1078-plan`.

## 1. Goal and authority

The issue's `Outcome`, quoted:

> A published result says whether the client's `consumer_lag` agrees with the lag that Azure logs for the same partition and consumer group, while a consumer falls behind and catches up, and what each of the two reports after the consumer group stops.

The issue's `Acceptance criteria`, quoted and numbered by this plan:

> 1. Each compared pair of values is for the same consumer group and partition, and the result states how the two times were matched.
> 2. The result states each side's definition of lag, and separates a difference that the definitions explain from one that they do not.
> 3. The result states what the client and the Azure log each report after the group has stopped.
> 4. The result names the log format and table it used, and says that the format the project normally uses does not name the partition or the consumer group.
> 5. The older log format applies only to the H02 runs that an approved plan names, and every other run keeps the current setting.
> 6. No agent session holds Azure credentials to read the log, and what is published from it holds no subscription or tenant ID.
> 7. Every Azure run is named, with its cap, in an approved plan or in a decision by Hari, and followed a passing local rehearsal of the same `main` commit.
> 8. Hari has approved the expected outcome before the dispatch, and the verdict after it.

Goal of this plan. After the pull request merges and its workflow has run once with success, the project has a tested route from the log to a public artifact, and recorded answers to the five questions of section 3.5. That route meets criterion 6. The answers are what criteria 1 to 3 need. Criteria 1 to 5 and 8 are finished by the run plan.

Reading taken (docs/agents/factory.md "Act or ask"). H02 is planned in two steps, for three reasons:
- The rule that matches a client report to a log row depends on the log's event time. Hari's query result gives those times to the minute only ([log format answers](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8165621164)). A time that is really cut to the minute needs a run with steady lag; a precise one does not.
- Whether the log's count is the client's lag, or one less, can be tested on rows that already exist (section 3.5, question 2). That costs no environment time.
- The H02 run changes the verifier and the scenario workflow. C09's verifier pull request is being built, and its run plan is being written, in the same files ([control action 8165644982](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8165644982)).

Authority, in creation order (`python3 scripts/decision-log.py --issue 1078 --issue 1061`, 2026-12-28, exit 0):
- The issue body of #1078, split entry 5 of #1061, with `Predecessor PRs: none`. `ready-for-agent` is on #1061 (applied by `haripraghash`, 2026-12-28T11:23:09Z).
- [Decision 8165634851](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8165634851), which adopts [8143867528](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8143867528) points 1 and 3, and [8147126914](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8147126914) point 3. Point 3 of the first sets this workflow: "A read-only, dispatch-only workflow queries the Log Analytics workspace with the scenario identity. If that identity needs a read role, Hari adds it in `infra/persistent`."

Approval route. The plan names runs of a workflow that uses the `parchwell-scenarios` environment, and it changes protected paths. So it is reserved to Hari (docs/agents/factory-control.md "Plan approval", items 2 and 4), and his `## Approval` needs the line `Confirmation: thumbs-up required` and his thumbs-up.

## 1a. Plan template

```
Item: H02 client consumer_lag against the Azure lag log: the log reader (preparation for the H02 run plan)
Hypothesis: none. The run plan sets them.
Decision rules: none. The answers of section 3.5 are recorded facts, not a verdict.
Configurations: none changed.
Fault injected: none.
Measures: the ConsumerLag rows of one finished run, by the query of section 3.3.
Repeats: none. Nothing new runs on Event Hubs.
Repeat timeline: not applicable; no configuration, stop, load or window changes.
Harness changes needed: a query script and its manual workflow (section 3).
Enforced checks: (1) the source run ID; (2) the source run's workflow, state and age; (3) the workspace ID; (4) the query's outcome; (5) the result's columns and row count; (6) every value of every row. Section 3.4 gives each its failure name, section 8a (e) its inputs.
Expected outcome file: none.
```

## 2. Scope

One pull request, `h02-lag-log`. Files allowed to change. The first four are new:

1. `.github/workflows/h02-lag-log.yml`
2. `infra/scripts/phase/h02_lag_log.py`
3. `infra/scripts/tests/test_h02_lag_log.py`
4. `docs/operations/h02-lag-log.md`
5. `docs/adr/ADR-020.md`, `docs/adr/ADR-007.md` and `docs/blueprint.md`: only the sentences of section 3.8.
6. `docs/adr/review-map.md`: one added row for file 4, directly after the row of `docs/operations/c05-throttle-extract.md`, with that row's record list plus 007 and with its reason; and in the table "Records", the versions of 007 and 020, as `git hash-object` prints them for the changed files.

Hari merges it, because files 1, 5 and 6 are protected.

Paths that must not change: `infra/persistent/`, `infra/ephemeral/`, `infra/cluster/`, `src/`, `tests/`, `scenarios/`, `results/`, `charts/`, every other line of the blueprint and the ADRs, every other workflow, `scripts/azure-cli-session/az`, and `infra/scripts/phase/c18_attribution_extract.py` and `c05_throttle_extract.py`.

## 3. External contracts

### 3.1 The workflow

`.github/workflows/h02-lag-log.yml`, name `H02 lag log`, equals `.github/workflows/c05-throttle-extract.yml` except for:

- `workflow_dispatch` has one input, `source_run_id`: type `string`, required, description `Run ID whose consumer lag rows to read, for example c09s-52369573744-1`.
- The job's `env` also has `SOURCE_RUN_ID: ${{ inputs.source_run_id }}`. No `run:` text holds an `${{ inputs. }}` expression.
- The step `Require the main branch before login` also checks `SOURCE_RUN_ID` against the pattern of 3.2.
- The step with `id: extract` is named `Read the consumer lag rows`, has `S_PERSISTENT_OUTPUTS: ${{ secrets.PARCHWELL_PERSISTENT_OUTPUTS }}` in its own `env`, and runs `python3 infra/scripts/phase/h02_lag_log.py --source-run-id "$SOURCE_RUN_ID" --out "$RUNNER_TEMP/h02-lag-log"`. No other step gets that secret.
- The upload step is named `Upload the consumer lag rows`. Its artifact is `h02-lag-log-${{ inputs.source_run_id }}-${{ github.run_id }}-${{ github.run_attempt }}` with path `${{ runner.temp }}/h02-lag-log`.

It keeps the trigger `workflow_dispatch` only, the `main` check, the permissions, the environment, the 30-minute timeout and the 90-day retention.

### 3.2 The source run

The ID must match `^(c09s-52369573744-1|h02-[0-9]{1,20}-[1-9][0-9]{0,2})$` in full. The first is the finished smoke. The second is the form that `phase.py` gives a scenario run (`prepare` line 473, `prepare_shared` line 516), so the run plan needs no change here.

The script reads `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/<run>/attempts/<attempt>` with `GH_TOKEN`. It requires `status` `completed`, and `path` `.github/workflows/c09-commit-smoke.yml` for the smoke or `.github/workflows/scenario.yml` for an `h02-` ID. Any `conclusion` is accepted.

START is `run_started_at`. END is `updated_at` plus 2 hours. The script refuses to query before END, so late rows have time to arrive. The 2 hours are a policy value, the same wait as in docs/operations/c09-commit-smoke.md "Log format query".

### 3.3 The query

The workspace resource ID is `log_analytics_workspace_id` in the JSON of `S_PERSISTENT_OUTPUTS`, unwrapped as `phase.py` `unwrap` does. It must have the form `/subscriptions/<GUID>/resourceGroups/<name>/providers/Microsoft.OperationalInsights/workspaces/<name>`, with case ignored. The script then runs two commands and no other `az` command:

```
az monitor log-analytics workspace show --ids <workspace resource ID> --query customerId --output tsv --only-show-errors
az rest --method post --url https://api.loganalytics.azure.com/v1/workspaces/<customerId>/query --resource https://api.loganalytics.azure.com --headers Content-Type=application/json --body @<file> --output json --only-show-errors
```

`customerId` must be a GUID. The body is a JSON object with the one key `query`, whose value is this text, with START, END and RUN replaced:

```kusto
AzureDiagnostics
| where TimeGenerated between (datetime(START) .. datetime(END))
| where ActivityName_s == "ConsumerLag" or TaskName_s == "ConsumerLag"
| where ChildEntityName_s startswith "RUN-c"
| project TimeGenerated, eventTimestamp_s, EntityName_s, ChildEntityType_s, ChildEntityName_s, PartitionId_s, Count_d
| order by ChildEntityName_s asc, PartitionId_s asc, TimeGenerated asc
| take 50001
```

The job's `az` is the session wrapper `scripts/azure-cli-session/az`. It stops each call after 60 s, a login renewal included, and exits 124 (`INVOCATION_SECONDS`, line 23). So 60 s is the time limit of each command. The script's own limit is 90 s, as a backstop for a wrapper that does not return. There is no retry. A slower query is not expected, because the first read has about 50 rows (inference from Hari's 48 rows); if it happens, it ends with `query_failed`. Standard output and standard error of both commands are captured and never printed, because they can hold resource names and IDs.

### 3.4 Failures

On the first failure the script prints `h02_lag_log_failed reason=<reason>` to standard error, exits 1 and writes nothing.

| Reason | When |
|---|---|
| `source_run_invalid` | The ID does not match 3.2, or the run's `path` or `status` is another one. |
| `source_run_unreadable` | The GitHub request fails, or its answer lacks a needed value or holds a time that cannot be read. |
| `source_run_too_recent` | The current time is before END. |
| `workspace_id_invalid` | The secret is missing or not a JSON object, the resource ID is absent or has another form, or `customerId` is not a GUID. |
| `query_forbidden` | Either command exits non-zero and its standard error holds `InsufficientAccessError` or `AuthorizationFailed`. |
| `query_failed` | Either command exits non-zero for another reason, 124 from the wrapper's 60 s limit included, or reaches the script's 90 s limit, or the answer of the query is not JSON. |
| `query_partial` | The answer has an `error` property. |
| `result_shape_invalid` | The answer does not hold exactly one table, its column names are not the seven of 3.3 in that order, or a row does not have seven values. |
| `too_many_rows` | The table has more than 50000 rows. |
| `no_lag_rows` | The table has no row. |
| `row_invalid` | A value breaks a rule of 3.4a. |

### 3.4a Values and output

| Column | Rule | Published as |
|---|---|---|
| `TimeGenerated` | text `YYYY-MM-DDTHH:MM:SS`, with an optional fraction of 1 to 7 digits, then `Z` | `time_generated`, unchanged |
| `eventTimestamp_s` | text of 1 to 40 characters from `0-9 A a P p M m T Z z : . / + -` and space, that holds no GUID | `event_timestamp`, unchanged |
| `EntityName_s` | `document-events` | not published |
| `ChildEntityType_s` | `ConsumerGroup` | not published |
| `ChildEntityName_s` | the run ID, then `-c<digit>-r<1 to 9>-consumers` | `consumer_group` |
| `PartitionId_s` | text that is a whole number from 0 to 31, without a leading zero | `partition`, as an integer |
| `Count_d` | a finite whole number; a negative one is accepted | `count_d`, as an integer |

`count_d` keeps the log's own name, because that it holds the lag is an inference.

The script writes two files, as strict JSON:
- `h02-lag-log-rows.json`: `schema_version` 1, `kind` `h02_lag_log_rows`, `run_id`, and `rows` in the query's order.
- `read-receipt.json`: `schema_version` 1, `kind` `h02_lag_log_receipt`, `github_run_id`, `github_run_attempt`, `source_commit`, `source_run_id`, `source_run_started_at`, `source_run_updated_at`, `queried_at`, `table` `AzureDiagnostics`, `query` (the exact text sent), `rows`, and `repeated_rows`, the number of rows whose consumer group, partition and event time equal those of an earlier row. A repeated row is kept and is not a failure.

### 3.5 What the first read answers

After the first successful run on `c09s-52369573744-1`, the control session of #1061 reads the artifact and posts the five answers on #1078, each with its rows or counts. They are facts for the run plan. They are not a result, and nothing goes under `results/`.

Known from the smoke's artifact `c09-commit-smoke-52369573744-1`: in each of its two trials, partition 0 got 590 messages and partition 16 got 610, one commit per message. Trial 1's load ran from 20:08:29Z to 20:09:33Z and trial 2's from 20:16:49Z to 20:17:52Z. Trial 1's members sent their last statistics report at 20:16:11Z (subject) and 20:15:57Z (witness). So trial 1's group had stopped before trial 2's load began (inference). From the end of trial 2's load, by the client's definition, its lag was constant: 590 on partition 0 and 610 on partition 16.

1. **Time.** How precise is `event_timestamp`, and how far is it from `time_generated`? The largest and smallest difference are given when both can be read as times.
2. **Definition.** What does the log give for trial 1's group (`...-c1-r1-consumers`) in rows whose `time_generated` is 20:19:00Z or later? 589 and 609 mean one less than the client's definition. 590 and 610 mean equal. Any other value, or no such row, is recorded as it is, and neither is concluded.
3. **Caught up.** What does the log give for a group that has committed every message: 0, -1 or something else? Rows of trial 1's group from 20:12:00Z to 20:16:48Z, and rows of trial 2's group (`...-c1-r2-consumers`) from 20:20:00Z, show it. By an estimate of 2026-12-28 (load end plus messages times the artifact's median cycle time), the groups had committed everything by about 20:10:46Z and 20:19:04Z.
4. **Coverage.** For each group and partition: the first and last row, and every gap of more than 90 s between two rows. The 90 s is a policy value.
5. **After the stop.** Did rows for trial 1's group continue after 20:16:12Z, and until when?

A first hint exists. Hari's query found a largest `Count_d` of 609.0 ([log format answers](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8165621164)). That fits "one less" on partition 16, but it names neither its partition nor its time (inference).

### 3.6 Runs

| Run | Workflow and input | Allowed when |
|---|---|---|
| 1 | `h02-lag-log.yml`, `source_run_id` `c09s-52369573744-1`, on `main` | the pull request has merged |
| 2 | the same | run 1 ended without success, under the rules below |
| 3 | the same | run 2 ended without success, under the rules below |

The cap is 3 runs. The control session of #1061 dispatches them and records each in a `## Control action` comment. No run creates, changes or deletes anything in Azure.

- After `query_forbidden`, the next run waits until Hari has added the role of section 11.
- After a failure before the `extract` step, or `source_run_unreadable` or `query_failed`, the next run may follow at once, one time in total.
- After any other reason, no run follows without a new decision by Hari.
- Exhaustion action: record the gap and continue. The gap goes to Hari with the failure names, because the run plan waits for it.

Reads of an H02 run belong to the run plan, which sets their cap.

### 3.7 The document

`docs/operations/h02-lag-log.md` opens with two or three plain sentences, and then states 3.1 to 3.4a, the five questions of 3.5, the cap of 3.6, and that the rows expire 30 days after they arrive. It says that `AZMSApplicationMetricLogs`, the table the project normally fills, names neither the partition nor the consumer group, and links the [full log check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8147117015).

### 3.8 The design records

Today the records say that no KQL is collected: docs/adr/ADR-020.md line 29, docs/adr/ADR-007.md line 12 and docs/blueprint.md line 179. Decision 8143867528 point 3 approves this workflow but names none of them. This plan therefore adds one exception, for H02 only. ADR-020 owns it, and the other two cite it. Hari's approval of this plan adopts the texts.

- ADR-020 line 29: `Automated KQL collection remains removed; Event Hubs diagnostics remain enabled.` becomes:

> Automated KQL collection remains removed, with one exception for H02: the manual, read-only workflow `h02-lag-log.yml` reads the `ConsumerLag` rows of a finished run from Log Analytics ([decision 8143867528](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8143867528), point 3, adopted on #1078 by [decision 8165634851](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8165634851)). Those rows are evidence for H02 only, and only as H02's approved plan and decision rules say. Event Hubs diagnostics remain enabled.

- ADR-007 line 12: `KQL joins remain operator examples and are not collected evidence.` becomes:

> KQL joins remain operator examples and are not collected evidence, except for H02 as ADR-020 sets.

- docs/blueprint.md line 179: `Automated KQL collection is removed; section 10 queries` becomes:

> Automated KQL collection is removed, except for H02 as ADR-020 sets; section 10 queries

## 4. Requirements

- R1. WHEN the workflow file is compared with the C05 extract's THEN only the differences of 3.1 exist.
- R2. WHEN the source run ID, or the run's path, state or age, breaks 3.2 THEN the script fails with the reason of 3.4 and calls no `az` command.
- R3. WHEN the workspace ID or `customerId` breaks 3.3 THEN the script fails with `workspace_id_invalid` and sends no query.
- R4. WHEN every input is valid THEN the script runs exactly the two commands of 3.3, in that order, with the exact query text.
- R5. WHEN a command or the answer fails THEN the reason is the one 3.4 names.
- R6. WHEN a row breaks a rule of 3.4a THEN the whole read fails with `row_invalid`.
- R7. WHEN the answer is valid THEN the two files hold exactly the keys of 3.4a, with negative and zero counts unchanged.
- R8. WHEN the script ends, with success or failure, THEN neither its output files nor its standard output or error hold the workspace name, its IDs, the subscription ID or the text of a command's standard error.
- R9. WHEN the script fails THEN no output file exists.
- R10. WHEN the pull request merges THEN the three records hold the texts of 3.8, no other line of them has changed, and the versions in `docs/adr/review-map.md` are those of the merged files.

## 5. Invariants and safety rules

- The workflow triggers on `workflow_dispatch` only and runs only on `main` (AGENTS.md hard safety rules 8 and 9).
- No agent session holds Azure credentials (rule 3). The tests replace `az`, the GitHub request and the clock with fakes.
- No subscription ID, tenant ID, workspace ID or resource name enters the repository or an artifact (rule 7). The closed value rules of 3.4a enforce it for the artifact: no published column can hold one.
- The script only reads. The query route has no write, and the identity gets no write role from this plan.
- No log format setting changes. Criterion 5 is untouched: only the C09 smoke sets the older format today, and `infra/scripts/tests/test_c09_commit_smoke_workflow.py` checks that.
- A log row is never turned into a verdict here, and a missing row is never read as lag 0. Microsoft says the same of absent AMQP records (S1, line 249).
- Standing fixture rule. When an existing test's fixture is rejected by a check this plan adds or tightens, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The implementation notes list each change with the check that forces it, and the cold review and Codex review check each ([#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2). None is expected, because the plan changes no existing check.

## 6. Test map

All in `infra/scripts/tests/test_h02_lag_log.py`. The fixture, all synthetic: source run ID `c09s-52369573744-1`; run answer with `status` `completed`, `path` `.github/workflows/c09-commit-smoke.yml`, `run_started_at` `2026-12-28T19:33:03Z`, `updated_at` `2026-12-28T20:28:25Z`; clock `2026-12-29T00:00:00Z`; subscription GUID `11111111-2222-3333-4444-555555555555`; workspace name `law-synthetic`; `customerId` `66666666-7777-8888-9999-000000000000`; and three rows for group `c09s-52369573744-1-c1-r1-consumers`, all `document-events` and `ConsumerGroup`:

| `TimeGenerated` | `eventTimestamp_s` | `PartitionId_s` | `Count_d` |
|---|---|---|---|
| `2026-12-28T20:19:01.123Z` | `12/28/2026 8:19:00 PM` | `0` | 589.0 |
| `2026-12-28T20:20:01.123Z` | `12/28/2026 8:20:00 PM` | `0` | 0 |
| `2026-12-28T20:19:01.123Z` | `12/28/2026 8:19:00 PM` | `16` | -1 |

| Req | Test | Input | Expected |
|---|---|---|---|
| R1 | `test_workflow_matches_c05_extract` | both workflow files as YAML, with the values of 3.1 applied to the C05 file | equal |
| R1 | `test_guard_pattern_equals_script_pattern` | the pattern in the guard step and the script's | the same text |
| R2 | `test_source_run_id` | `c09s-52369573744-1`; `h02-1-1` with path `.github/workflows/scenario.yml`; `c09s-52369573744-2`; `c09-52369573744-1`; `h02-1-0`; `h02-1-1000`; `h02-1-1` followed by a line feed; `h02-1-1" or "1`; empty | the first two pass; `source_run_invalid` for the rest, with no request and no command |
| R2 | `test_source_run_record` | `status` `in_progress`; the smoke ID with path `.github/workflows/scenario.yml`; the request fails; `updated_at` absent | `source_run_invalid` twice, then `source_run_unreadable` twice; no command |
| R2 | `test_source_run_age` | clock `2026-12-28T22:28:24Z`; then `2026-12-28T22:28:25Z` | `source_run_too_recent` with no command; then passes |
| R3 | `test_workspace_id` | secret absent; `[]`; key absent; a storage account's resource ID; the ID given bare; the ID given as `{"value": ...}`; `customerId` `none` | `workspace_id_invalid` for all but the bare and the wrapped ID, which pass; never a query command |
| R4 | `test_commands` | the fixture | exactly the two argument lists of 3.3; the body is one object with the key `query` and the text of 3.3 with `2026-12-28T19:33:03Z`, `2026-12-28T22:28:25Z` and `c09s-52369573744-1` |
| R5 | `test_command_failures` | each command: exit 1 with `InsufficientAccessError`; exit 1 with `AuthorizationFailed`; exit 1 with `other`; exit 124 with `azure_cli_session_timeout`; the 90 s limit reached. The query's output `{` | `query_forbidden` for the first two of each; `query_failed` for the rest |
| R5 | `test_answer_shape` | an `error` key beside the tables; no table; two tables; two columns swapped; a row of six values; 50000 rows; 50001 rows; no row | `query_partial`; `result_shape_invalid` four times; passes; `too_many_rows`; `no_lag_rows` |
| R6 | `test_row_rules` | one change each: `TimeGenerated` without `Z`; `eventTimestamp_s` empty, of 41 characters, or `11111111-2222-3333-4444-555555555555`; entity `document-state`; child type `Partition`; the group of another run; the group with `-c1-r0-`; partition `32`, `-1`, `01`, or empty; count 0.5, null, `"5"`, or `NaN` | `row_invalid` each |
| R6 | `test_row_boundaries` | partition `31`; `eventTimestamp_s` of 40 characters `0`; `3/27/2024 1:02:29.126 PM +00:00` | passes, values unchanged |
| R7 | `test_files` | the fixture | the exact two documents; counts 589, 0 and -1; receipt `rows` 3 and `repeated_rows` 0 |
| R7 | `test_repeated_row` | the first row twice | 4 rows, `repeated_rows` 1 |
| R8 | `test_no_names` | the fixture; then the query command failing with standard error that holds the subscription GUID and `law-synthetic` | none of the two GUIDs or `law-synthetic` in either file, standard output or standard error |
| R9 | `test_nothing_written_on_failure` | one case per reason of 3.4 | no output folder; standard error is exactly the one line |

R10 has no unit test. A5 of section 8 shows it.

`eventTimestamp_s` with only digits and signs can still look like a GUID, which is why that case is its own test.

## 7. Deployment assumptions

No offline test covers these. Each fails safely: the job ends with a named reason before the upload, so none can make a result wrong. They wait for Hari (section 10, question 1).

- **D1. The scenario identity may read the workspace.** Not shown. No role assignment on the workspace is in `infra/` (`infra/persistent/observability.tf` has only `Monitoring Metrics Publisher`, for three workload identities, line 18). Roles granted outside this repository cannot be read from its records. Reads tried on 2026-12-28: a search of `infra/` and `docs/` for role assignments and for roles of the workflow identity, which shows registry, archive and run-storage grants only. The newest completed run that bears on it is [run 52369573744](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52369573744) of 2026-12-28 (`GET actions/runs/52369573744/jobs`, then the log of job `smoke`): the same identity created `azurerm_monitor_diagnostic_setting.eventhubs`, complete at 20:04:55Z, which points at this workspace (`infra/ephemeral/observability.tf` line 4). So it holds some access that `infra/` does not show (inference). The log shows no query, so the right to read is still not shown. If the role is missing, run 1 ends with `query_forbidden` and Hari adds it (section 11).
- **D2. The runner reaches `https://api.loganalytics.azure.com`.** Not shown. The newest workflow of this shape, [run 52308901003](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52308901003) on 2026-12-28, ran on the label `gh-linux` and succeeded (`GET actions/runs/52308901003/jobs`), but it called Blob storage and not this host. The workspace accepts queries from public networks (`infra/persistent/observability.tf` line 13).
- **D3. The secret `PARCHWELL_PERSISTENT_OUTPUTS` holds `log_analytics_workspace_id`.** docs/operations/a01-workflow.md line 19 says that it holds the whole `terraform output -json` of `infra/persistent`, and docs/operations/terraform.md "Output contract" lists the key. A secret's content cannot be read. The newest completed run that bears on it is run 52369573744 of 2026-12-28: its step `Materialise and validate private phase inputs` succeeded, and that step needs `evidence_archive` in the same secret (`prepare_shared`, `infra/scripts/phase/phase.py` lines 540 to 549). The workspace output is older than that one: `aa095eb7` of 2026-10-21 against `0d8bad4d` of 2026-11-15 (`git log -S` on `infra/persistent/outputs.tf`). So a whole copy holds both (inference), and only an edited copy would lack it.
- **D4. `ConsumerLag` is in `ActivityName_s` or `TaskName_s`.** Both columns are in Hari's list. Microsoft describes `ActivityName` as the operation name for the other Event Hubs logs (S1, line 157), and gives no `AzureDiagnostics` example for this one (inference). If it is in neither, the read ends with `no_lag_rows`.

Each read would be on a fresh connection, with no other load in the job.

## 8. Acceptance commands

- A1: `python3 infra/scripts/lifecycle/command.py 600 -- python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'`. Evidence: exit 0 and the test count.
- A2: `npm run check:docs`. Evidence: exit 0.
- A3: the required checks of the pull request on its final head.
- A5: `git diff origin/main -- docs/adr/ADR-020.md docs/adr/ADR-007.md docs/blueprint.md` shows the three sentences of 3.8 and nothing else, and `git hash-object docs/adr/ADR-007.md docs/adr/ADR-020.md` prints the two versions in `docs/adr/review-map.md`.
- A4, after the merge, by the control session: a successful run under 3.6, and the comment of 3.5 with all five answers. This is not a condition of the merge.

## 8a. Plan-check answers

- (a) Effort that scales with an unknown number: the rows of one read, at most 50000 (3.3), then `too_many_rows`. Runs: at most 3 (3.6). Nothing else.
- (b) Stricter or broader than the authority: the 2-hour wait, the row cap and the closed value rules are stricter than decision 8143867528 point 3, which names none. They keep IDs out (criterion 6) and incomplete reads out. The workflow also admits `h02-` runs, which the outcome needs and which does not dispatch any. The exception of 3.8 is as narrow as decision 8143867528 point 3: one item and one workflow. Criteria 1 to 5 and 8 are deferred to the run plan, not dropped. Criterion 7 has a reading that Hari confirms (section 10, question 2).
- (c) Tests that depend on something neither on `main` nor in the pull request: the shape of the query's answer. S3 documents it, and Hari's result shows the column names and that `Count_d` is numeric. The exact text of `eventTimestamp_s` is not known, so 3.4a accepts any time-like text and publishes it unchanged. The rest is D1 to D4.
- (d) Routes, read at the base commit:
  1. `.NET verification`, `.github/workflows/dotnet-verification.yml` line 443: runs every `test_*.py` in `infra/scripts/tests`, so it runs the new tests and needs no list entry.
  2. The precedent for the same five kinds of file, commit `78ad3de` (C05 extract), added a workflow, a script, a test, a document and a review-map row, and its pull request #1071 merged. It changed no pinned list. `infra/scripts/lifecycle/dispatch-state.py` line 19 lists only workflows that use the cluster or the ephemeral layer, and this one uses neither.
  3. `infra/scripts/tests/test_c09_commit_smoke_workflow.py`: checks that no other workflow sets the log format variable. This one does not.
  4. `infra/scripts/lifecycle/check-offline.sh` (`dotnet-verification.yml` line 451) and `scripts/azure-trigger-gate.py` (line 309): a job in the scenario environment may have only `workflow_dispatch`. This one has only that.
  5. `scripts/azure-cli-session/az`, on the runner: accepts both commands, each within 60 s (3.3).
  6. `npm run check:docs` (`scripts/check-docs.mjs`): a new document with working links.
  7. The `parchwell-scenarios` environment: admits `main` only, and had a 20-minute wait timer on the smoke. The workflow runs on `main`.
  8. Later step, the H02 run: `phase.py`, the scenario workflow and the verifier do not admit H02 today. This plan's goal does not need them. The run plan changes them (section 11).
- (e) Inputs of each check:
  - Source run ID: a dispatch input, judged against a constant pattern.
  - Path, status and age: GitHub's record of the run and the runner's clock, judged against constants. Which path is right follows from the ID's prefix, which is an input fixed before the read.
  - Workspace ID: the environment secret, judged against a constant form.
  - Query outcome: exit code, standard error and answer, judged against constants.
  - Columns and count: constants.
  - Row values: constants, and the run ID of the dispatch input for the group name. No rule is chosen from a row.
- (f) none.

## 9. Sources

All read with `curl` on 2026-12-28.

- S1: Microsoft, [monitor-event-hubs-reference.md](https://github.com/MicrosoftDocs/azure-docs/blob/1c70df976690543481b719cf55038106e6eb177b/articles/event-hubs/monitor-event-hubs-reference.md). Line 241: for Kafka, lag is "the difference between the last sequence number in the partition and the last offset the consumer group committed for that partition". Line 242: "Lag is evaluated once a minute per partition". Lines 243 and 244: a group that stopped is still reported while some group committed on that partition within the last hour. Line 157: `ActivityName`. Line 249: absent AMQP records do not mean lag 0.
- S2: librdkafka v2.16.0, [src/rdkafka.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka.c) lines 1625 to 1649: `consumer_lag` is the end offset minus the committed offset, and -1 when either is unknown or the committed offset is above the end offset the client knows. With `read_committed` the end offset is `ls_offset`. [STATISTICS.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md) line 189 says the same. The baseline sets `read_committed` (`src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` line 187).
- S3: Microsoft, [Access the Azure Monitor Log Analytics API](https://learn.microsoft.com/en-us/azure/azure-monitor/logs/api/access-api): the endpoint, the request body, and `https://api.loganalytics.azure.com` as the token audience. [Response format](https://learn.microsoft.com/en-us/azure/azure-monitor/logs/api/response-format): `tables`, `columns`, `rows`, and an `error` property with `PartialError` on a 200 answer. [Errors for a missing role](https://learn.microsoft.com/en-us/azure/azure-monitor/logs/api/azure-resource-queries): `InsufficientAccessError` with `AuthorizationFailedError`, shown there for a resource query; that a workspace query answers the same is an inference.
- S4: Microsoft, [az rest](https://learn.microsoft.com/en-us/cli/azure/reference-index#az-rest) and [az monitor log-analytics workspace show](https://learn.microsoft.com/en-us/cli/azure/monitor/log-analytics/workspace): the options used. [az monitor log-analytics](https://learn.microsoft.com/en-us/cli/azure/monitor/log-analytics) lists `query` as an extension command, which is why the script uses `az rest` and installs nothing.
- S5: Microsoft, [service limits](https://learn.microsoft.com/en-us/azure/azure-monitor/fundamentals/service-limits), "Query API": at most 500,000 records and about 100 MiB for one query. The cap of 50000 rows is below it.
- S6: Microsoft, [built-in roles for Monitor](https://learn.microsoft.com/en-us/azure/role-based-access-control/built-in-roles/monitor): `Log Analytics Data Reader` holds `workspaces/query/read`, `workspaces/read` and the data action `workspaces/tables/data/read`, and nothing else.

## 10. Open questions for Hari

1. **Risks.** Do you accept D1 to D4 of section 7 by name, for the runs of 3.6? Recommended: yes. Each one ends the job with a named reason and publishes nothing.
2. **Rehearsal.** Criterion 7 says that every Azure run followed a passing local rehearsal of the same commit. No rehearsal exists for a job that only reads a log. Do you confirm that the criterion means runs that create an environment, and not the reads of 3.6? Recommended: yes. The offline tests run on the merged commit instead, and the C05 extract ran without a rehearsal.

## 11. Deferred work

| Item | On the verdict path? | Responsible step | Prerequisites and why deferred | Completion evidence | Gate it blocks |
|---|---|---|---|---|---|
| The read role, only if run 1 ends with `query_forbidden`: in `infra/persistent/observability.tf`, one role assignment of `Log Analytics Data Reader` (S6) to `var.workflow_principal_id`, scoped to the workspace | Only in that case | Hari adds and applies it (decision 8143867528 point 3; AGENTS.md hard safety rule 1) | Whether it is needed is not known before run 1, and a needless grant widens the identity | A run that gets past `query_forbidden` | Run 2 |
| Runs of 3.6 and the five answers of 3.5 | Yes | The control session of #1061 | The workflow must be on `main`. The rows expire from 2027-01-27 | The run link and the comment on #1078 | The H02 run plan |
| The H02 run plan: the ADR-022 amendment, scenario and load, expected outcome, member and verifier support, the log format setting for H02 runs only, the rehearsal, the dispatch with its cap, the reads of its log, the comparison and the verdict | Yes | A `plan-pr` session on #1078, started by the control session | The five answers, and the merged C09 verifier work, because both change the same verifier files (section 1) | An approved plan | The H02 dispatch |

Notes for the run plan. These come from this session's reading and decide nothing:

- **The whole group can stop without a new workflow action.** Each member closes when its own window ends (docs/adr/ADR-022.md "Stop and observation boundary"), and the load generator is a separate Job. So a load that outlasts the window leaves a stopped group and a growing log (inference). The bounds are 1800 s for a member Job and 1140 s for the load generator Job (`infra/scripts/phase/consumer_repeat.py` lines 144 and 146).
- **The verifier would call that repeat incomplete.** A committed offset below the end gives `consumer_commit_frontier_short` (`ConsumerJudgement.cs` line 116). ADR-022 also covers only the items it names (line 17). So H02 needs an amendment.
- **A steady lag with a live group** makes an exact comparison possible even if event times are cut to the minute. K04's `idle_pauses` (`scenarios/K04/scenario.yaml` line 43) stop a subject's processing and commits while the group stays up. During such a pause after the load has ended, neither the end nor the committed offset moves (inference).
- **The client's end offset is only as new as its last fetch** (inference from S2), so a paused partition under load would show too small a lag. The pause must come after the load.
- **A stopped group is still logged during later repeats,** when another group commits on the same partition (S1, line 244). That gives extra samples for criterion 3 at no cost.

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it would need to change a contract of section 3, a requirement or the scope, or when a required check rejects the new workflow for a reason that needs another file. It dispatches nothing.

## 13. Size estimate

Estimate, 2026-12-28, by comparison with commit `78ad3de` (the C05 extract, 688 added lines with its expected outcome file); not measured: 8 files, 560 to 760 changed lines.

## Reading list

```reading-list
base 746687b4e9afeb48d300496a02858a66859d5152
change .github/workflows/h02-lag-log.yml
change infra/scripts/phase/h02_lag_log.py
change infra/scripts/tests/test_h02_lag_log.py
change docs/operations/h02-lag-log.md
change docs/adr/review-map.md
section docs/adr/review-map.md line 198
section .github/workflows/c05-throttle-extract.yml lines 1-67
section .github/workflows/dotnet-verification.yml lines 443-443
section .github/workflows/c09-commit-smoke.yml lines 38-38
section infra/scripts/phase/c05_throttle_extract.py symbol extract
section infra/scripts/phase/c18_attribution_extract.py symbol fetch_artifact
section infra/scripts/phase/phase.py symbol unwrap
section infra/scripts/phase/phase.py lines 469-473
section infra/scripts/phase/phase.py line 516
section infra/scripts/phase/consumer_repeat.py lines 144-146
section infra/scripts/tests/test_c05_throttle_extract.py symbol ExtractTest
section infra/scripts/tests/test_c09_commit_smoke_workflow.py lines 1-79
section infra/scripts/lifecycle/dispatch-state.py lines 19-19
section infra/persistent/observability.tf lines 1-21
section infra/persistent/outputs.tf lines 21-24
section infra/persistent/variables.tf lines 72-79
section docs/operations/a01-workflow.md line 19
section docs/operations/terraform.md heading Output contract
section docs/operations/c09-commit-smoke.md heading Log format query
section docs/operations/c05-throttle-extract.md lines 1-46
section docs/adr/ADR-022.md line 17
section docs/adr/ADR-022.md line 37
change docs/adr/ADR-020.md
change docs/adr/ADR-007.md
change docs/blueprint.md
section docs/adr/ADR-020.md line 29
section docs/adr/ADR-007.md lines 1-18
section docs/blueprint.md line 179
section docs/adr/review-map.md heading Records
section scripts/azure-cli-session/az lines 20-30
section infra/scripts/lifecycle/check-offline.sh lines 1-150
section scripts/azure-trigger-gate.py lines 1-40
section infra/ephemeral/observability.tf lines 1-12
section infra/scripts/phase/phase.py lines 536-549
section docs/blueprint.md line 719
section docs/blueprint.md line 782
section src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs lines 116-116
section src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs lines 187-187
section scenarios/K04/scenario.yaml lines 43-43
section scripts/check-docs.mjs lines 1-20
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory.md heading Act or ask
section AGENTS.md heading Hard safety rules
section .github/workflows/scenario.yml lines 1-20
section infra/scripts/lifecycle/command.py lines 1-20
section scripts/decision-log.py lines 1-20
```
