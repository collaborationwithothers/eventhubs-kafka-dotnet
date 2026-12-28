Revision: 2

Changes since revision 1 (`531ada962f29e30549e596c471d1a4dd79b7281c`), for its [plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8166997285):
- Finding 1: the estimate for `while_growing` used another definition than the rule. The estimates script now uses the rule's definitions, and the load is 300 s with 4500 ms for a message. The row minimums, the width of a narrow range and the phase budget follow (1a, 1b, 3A.4, 3B.1, 3B.3, 3C.2, W2).
- Finding 2: `ChartContractTests.cs` and other tests that pin scenario lists are in scope, and pull request 3 runs the .NET suite (2.2, 2.3, A1).
- Finding 3: ADR-019's three item lists gain H02 (2.2, 3B.4, W5).
- Finding 4: Q2 says that one configuration changes the approved item plan, and what else differs from it (1, 9a (b), Q2).
- Finding 5: the new assumption D5, and run 4 also depends on the values that run 1 shows (7, 9).
- Observations: a stopped row with an unknown end offset is not compared (3A.4), and the completion rule is cited by line (1a).

Findings 1, 3 and 5 change a policy value, the scope and a run condition, so this revision gets a new check.

# Plan: H02 scenario run (h02-run)

This plan builds the published H02 result: whether the client's `consumer_lag` agrees with the lag that Azure logs, while a consumer falls behind and catches up, and what each side reports after the consumer group has stopped. Three pull requests add a read-only extract and a comparison script, the scenario with its expected outcome, and the workflow support. After them come one rehearsal and one dispatch of `scenario.yml` with five repeats of one configuration.

**Read this first.**
- **One configuration, not two.** The approved item plan has a second configuration, in which every member stops while the load continues. The Outcome can be answered without it. Microsoft says that a group that stopped is still logged while another group commits on the same partition (S1). So each repeat's stopped group is observed during the repeats after it. This saves the second configuration's environment time and needs no new verifier rule. It changes the item plan, so Q2 asks Hari.
- **The client side is already recorded.** The evidence archive keeps every member's raw statistics, with `consumer_lag` for each partition. No worker or verifier row is added.
- **No new mutation measurement.** This session made the verifier admission change in a scratch copy of `main`. After `renew`, the qualification check reported `qualified` (section 7).

Base commit: `main` at `2c0da88072c0d8563a03bef44d04ea8797624323`. Every repository citation is read at that commit. Plan branch `claude/1078-plan`. "Log plan" means `items/1078/plan-h02-lag-log.md` at `dfba1bf6826103ffb20a33b2f01b15e1003fe24e`, as its approval changes it. "C09 plan" means `items/1066/plan-c09-run.md` at `7dc139238a0c856555ebcc9a533109aaca54da3d`. "The estimates script" is `items/1078/h02-run-estimates.py` on this branch; it computes every number marked "by script". Those numbers are estimates of 2026-12-28 from a simulation, not measurements.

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

Where each is met: 1 in 3A.4. 2 in 3A.4 and 3B.3. 3 in 3A.4 and 3B.3. 4 in 3B.3 `text_must_state`. 5 in 3C.1 and 3C.4. 6 in 3A.2 and the log plan. 7 in section 9. 8 in Q1, and in the verdict pull request.

Goal. After the three pull requests merge, one `Rehearsal H02` passes on a `main` commit, and one dispatch of `scenario.yml` with `scenario` `H02` on that commit gives five judged repeats. Two read-only workflows then publish the client's lag and the logged lag, and one offline script compares them. From that a verdict pull request can be planned.

Authority, in creation order (`python3 scripts/decision-log.py --issue 1078 --issue 1061 --issue 1066`, 2026-12-28, exit 0):
- The issue body of #1078, split entry 5 of #1061, `Predecessor PRs: none`.
- The item plan: [proposal revision 1](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8143762851), "H02", which Hari approved with `ready-for-agent` on #1061 ([request 8147144397](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8147144397)). It names two configurations: "C0: the consumer is slower than the load, so lag grows, then shrinks. C1: the same start, then every member stops while the load continues." This plan departs from it in C1 (Q2).
- [Decision 8165634851](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8165634851), which adopts [8143867528](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8143867528) points 1 and 3 and [8147126914](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8147126914) point 3.
- [Approval 8166251036](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8166251036) of the log plan, with Hari's thumbs-up. Its point 4 lets this plan start before the first log read, and keeps the merged C09 verifier work as a prerequisite. That work merged as #1079.

Context, not authority: [control action 8166235308](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8166235308) on what Hari's query result shows, and [control action 8166525361](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8166525361) on the order of the C09 and H02 pull requests.

Prerequisites, held by the control session of #1061:
- Pull request 1 starts after `h02-lag-log` has merged.
- Pull requests 2 and 3 start after the four pull requests of the C09 plan have merged, because both change the same lists and `c5-runtime-qualification.json`.

Approval route. Reserved to Hari (docs/agents/factory-control.md "Plan approval", items 2, 4, 6 and 9). The plan names runs in `parchwell-scenarios`, so its `## Approval` needs the line `Confirmation: thumbs-up required` and his thumbs-up. Every pull request touches a protected path, so Hari merges each.

## 1a. Plan template

```
Item: H02 client consumer_lag against the Azure lag log
Hypothesis: 3B.3. H1: while a member falls behind and catches up, the logged lag agrees with the client's consumer_lag, less the 1 that the definitions explain. H2: after a group has stopped, the log still reports its lag as new messages arrive, and the client reports nothing.
Decision rules: 3B.3, written into scenarios/H02/expected.yaml.
Configurations: C0, the baseline, for both members.
Fault injected: none. The load is faster than the members process.
Measures: the verifier's counts; the client's statistics per partition (3A.2); the log rows (log plan 3.4a); the comparison (3A.4).
Repeats: 5.
Repeat timeline: below.
Harness changes needed: 3A to 3C.
Enforced checks: (1) the extract's source run and manifest (3A.2); (2) the statistics shape (3A.2); (3) the comparison's inputs (3A.3); (4) the comparison rule (3A.4); (5) the loader's H02 entry, window and settings (3B.2); (6) the rehearsal gate (3C.3). Inputs in section 9a (e).
Expected outcome file: scenarios/H02/expected.yaml (content in 3B.3, for Hari's decision)
```

Repeat timeline. Times are from the subject container's start. The offsets are the C09 plan's (1a there), measured in runs 51993562432 and 46239450604.
- Both members start, 1 to 2 s apart. Readiness is capped at 300 s. Then the start-line Job runs.
- The load starts 22 to 34 s after the subject and lasts 300 s: 140 messages to partition 0 and 160 to partition 16 (by script).
- Each member takes 4.5 s for a message, so its lag grows while the load runs, to at most 96 (by script), and then shrinks.
- The last message is processed at most 762 s after the start (by script). The member window ends at 900 s, C07's value. So each member is caught up for at least 138 s, and at least two evaluations of the log fall in that time.
- Then both members close, both Jobs are collected, and verify runs: Job deadline 750 s, completion deadline 30000 ms. The committed offset must reach the end of each partition's window (`src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs` line 116, `consumer_commit_frontier_short`).
- In the next repeat the same partitions get new messages. The stopped group's lag grows for 300 s and is then constant for at least 489 s (by script), so at least 8 log rows per partition have a known, constant value.
- Configured worst case of one repeat: 5042 s, the value that `worst_case_seconds` gives for a scenario without a stop.

## 1b. How the two sides are compared

**The definitions.** The client: end offset less committed offset (S2). A committed offset is the next one to read, so lag 5 means five messages to do. Azure: "the difference between the last sequence number in the partition and the last offset the consumer group committed" (S1). The last sequence number is one less than the end offset. So the log should show one less than the client (inference). The C09 smoke fits: the largest counts are 589 and 609 where the partitions held 590 and 610 messages. At lag 0 the log showed 0 and no negative value, so the plan expects `max(client lag - 1, 0)`.

**The times.** The client reports every 15 s and the log has one row a minute, so the two never fall on the same moment. Both offsets only rise. So the true lag at a time between two reports lies in a range that the two reports set: from the earlier end less the later commit, to the later end less the earlier commit. A log value inside that range agrees. The range is at most 8 wide for at least 13 compared rows of each repeat, against a largest lag of 96, and wider while the load runs (by script).

**What decides the difference of 1.** A range cannot separate "equal" from "one less". The stopped groups can. Their committed offset is read from Event Hubs by the verifier, and after the load the end offset does not move. The expected count is then one exact number, for several rows in a row.

**A late log value.** Microsoft says that lag is evaluated once a minute. It does not say whether a row's event time is the moment of that evaluation. So a second range starts one minute earlier. A row that fits only the second range is counted apart.

## 2. Scope

Three pull requests, in this order: `h02-run-compare`, `h02-run-workers`, `h02-run-workflow`. Each merges green on its own. Where a pinned list, count or hash has gained a C09 entry, H02's follows it and nothing else changes.

### 2.1 Pull request 1: `h02-run-compare`
1. New `.github/workflows/h02-client-lag.yml` (3A.1).
2. New `infra/scripts/phase/h02_client_lag.py` (3A.2) and `infra/scripts/phase/h02_lag_compare.py` (3A.3, 3A.4).
3. New `infra/scripts/tests/test_h02_client_lag.py` and `infra/scripts/tests/test_h02_lag_compare.py`.
4. `docs/operations/h02-lag-log.md`: a new section on the extract and the comparison.

### 2.2 Pull request 2: `h02-run-workers`
1. New `scenarios/H02/scenario.yaml`, `scenarios/profiles/h02-consumer.yaml` (3B.1) and `scenarios/H02/expected.yaml` (3B.3).
2. `docs/adr/ADR-022.md`: Amendment 5 and one clause in "Decision"; `docs/adr/ADR-019.md`: three item lists; `docs/adr/review-map.md`: `H02` in the scope words of record 022, after `C18` (3B.4).
3. `src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs` (3B.2), and only comments in `src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs`.
4. `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingOptions.cs` and `ScenarioConsumerProcessingPlanSource.cs`; `src/Parchwell.LoadGen/Run/Input/LoadGenHostOptions.cs`.
5. `src/Parchwell.Verifier/Common/Consumer/ConsumerVerificationPlan.cs`, `ScenarioConsumerVerificationPlanSource.cs`, `src/Parchwell.Verifier/Common/Phase/PhaseWireCodec.cs` and `src/Parchwell.Verifier/VerifierHostOptionsValidator.cs` (message text).
6. `Content` lines for the H02 scenario and profile in `src/Parchwell.Enrichment/Parchwell.Enrichment.csproj`, `src/Parchwell.LoadGen/Parchwell.LoadGen.csproj` and `src/Parchwell.Verifier/Parchwell.Verifier.csproj`, in the form of the C03 lines.
7. Tests: new `tests/Parchwell.Scenarios.Tests/H02ConsumerProcessingDefinitionTests.cs`; tests under `tests/Parchwell.LoadGen.Tests/`, `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/` and `tests/Parchwell.Verifier.Tests/` (`Consumer/`, with the pinned message in `HostOptionsTests.cs`, `Judge/`, `Host/`); one case in `tests/Parchwell.ArchitectureTests/DeploymentContracts/EnrichmentScenarioPackagingTests.cs`.
8. `docs/operations/scenario-contract.md` and `docs/operations/verifier-contract.md`: H02 joins the scenario lists.
9. `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, only as `renew` writes it (3B.5).

### 2.3 Pull request 3: `h02-run-workflow`
1. `.github/workflows/scenario.yml` (3C.1), `.github/workflows/scenario-rehearsal.yml` (one option) and `infra/scripts/lifecycle/check-offline.sh` (the options list of line 87).
2. `infra/scripts/phase/phase.py`, `consumer_repeat.py`, `archive.py`, `archive_pack.py`, `rehearsal.py` (3C.2, 3C.3).
3. `charts/parchwell/templates/_consumer.tpl`, `charts/parchwell/values.schema.json`, `charts/parchwell/tests/test_consumer_chart.py`.
4. Tests under `infra/scripts/phase/tests/`; `infra/scripts/tests/test_log_format_variable.py` (3C.4); and `tests/Parchwell.ArchitectureTests/DeploymentContracts/ChartContractTests.cs`, whose exact list of `scenario_id` values gains `H02`.
5. `docs/operations/consumer-workflow.md`, `chart-contract.md`, `archive-smoke.md`, `rehearsal.md` and `terraform.md` (one table row).

Paths that must not change in any of the three: `results/`, every other `expected.yaml`, `scenario.yaml` and profile, `infra/persistent/`, `infra/ephemeral/`, `infra/cluster/`, `docs/blueprint.md`, every other ADR, every version in `docs/adr/review-map.md`, `AGENTS.md`, `CLAUDE.md`, `h02_lag_log.py` and its workflow, every mutation target of `c5_workflow.py`, and that file itself.

## 3. External contracts

### 3A. `h02-run-compare`

#### 3A.1 The extract workflow

`.github/workflows/h02-client-lag.yml`, name `H02 client lag`, equals `.github/workflows/c05-throttle-extract.yml` except for:
- `workflow_dispatch` has one input `source_run_id`: type `string`, required, description `Run ID whose client lag to read, for example h02-<run>-<attempt>`.
- The job's `env` also has `SOURCE_RUN_ID: ${{ inputs.source_run_id }}`. No `run:` text holds an `${{ inputs. }}` expression. The step `Require the main branch before login` also checks `SOURCE_RUN_ID` against the pattern of 3A.2.
- The step with `id: extract` is named `Read the client lag from the evidence archive` and runs `python3 infra/scripts/phase/h02_client_lag.py --source-run-id "$SOURCE_RUN_ID" --out "$RUNNER_TEMP/h02-client-lag"`.
- The upload step is named `Upload the client lag`. Its artifact is `h02-client-lag-${{ inputs.source_run_id }}-${{ github.run_id }}-${{ github.run_attempt }}` with path `${{ runner.temp }}/h02-client-lag`.

#### 3A.2 The extract

The ID must match `^(k04-51993562432-1|h02-[0-9]{1,20}-[1-9][0-9]{0,2})$` in full. The first is K04's finished run. It is a free trial of the extract, before any environment time is spent. Only phase `C0` is read.

1. **Manifest.** The script lists the artifacts of the run with `GH_TOKEN` and takes the one named `<h02 or k04>-C0-archive-<run>-<attempt>`. Exactly one must exist and not be expired. The SHA-256 of the downloaded ZIP must equal the `digest` GitHub gives. It holds `archive-manifest.json`.
2. **Objects.** The destination follows the rule of `account_of` in `c18_attribution_extract.py`. For each repeat 1 to 5 and each role, exactly one object must have `kind` `native_monitoring_raw`, `state` `verified`, `gap_code` null, and a `destination_name` with the segment `<run ID>-c0-r<repeat>-consumer-<role>` and the last segment `raw-000001-0000000001.jsonl`. A member with none, or with another count, is listed under `missing_members` and is not a failure. Fewer than one member in all is.
3. **Read.** Each object is read by `download` of `c18_attribution_extract.py`, which checks size and SHA-256, and parsed by `parse_reports` of `c05_throttle_extract.py`.
4. **Project.** From each report: `time`, and for each partition of topic `document-events` whose `fetch_state` is `active` and whose key is not `-1`: `partition`, `ls_offset`, `hi_offset`, `committed_offset`, `consumer_lag`. A report without that topic has no partitions.

Checks on each report: `type` is `consumer`; `time` is a positive integer that never falls within a member; each of the four values is an integer; `partition` is from 0 to 31; and `consumer_lag` equals `ls_offset - committed_offset` when both are 0 or more and the committed offset is not above the end, and -1 otherwise (S2).

The script writes two files, as strict JSON:
- `h02-client-lag-rows.json`: `schema_version` 1, `kind` `h02_client_lag_rows`, `run_id`, `missing_members`, and `members`, each `{"repeat", "role", "reports": [{"report_ordinal", "time", "partitions": [...]}]}`.
- `extract-receipt.json`: `schema_version` 1, `kind` `h02_client_lag_receipt`, `github_run_id`, `github_run_attempt`, `source_commit`, `source_run_id`, the manifest's artifact ID and SHA-256, and for each object its `destination_name`, `bytes`, `sha256` and reports read.

On the first failure it prints `h02_client_lag_failed reason=<reason>` to standard error, exits 1 and writes nothing. The reasons: `source_run_invalid`; `manifest_unavailable` (no single artifact, or it is expired or cannot be read); `manifest_hash_mismatch`; `manifest_destination_invalid`; `member_statistics_missing` (no member at all); `object_download_failed`; `object_hash_mismatch`; `object_parse_failed`; `statistics_shape_invalid`. No client name, broker name, host name or message content is published.

#### 3A.3 The comparison's inputs

`python3 infra/scripts/phase/h02_lag_compare.py --candidate <candidate.json> --client <h02-client-lag-rows.json> --log <h02-lag-log-rows.json> --out <file>`. It runs offline and uses only the standard library.

It requires: the kinds and `schema_version` of the three files; one and the same `run_id`; in the candidate `scenario_id` `H02`, `phase` `C0`, and repeats 1 to 5. A log row's consumer group must be `<run_id>-c0-r<1 to 5>-consumers`. Its `event_timestamp` must match `M/D/YYYY h:mm:ss[.f to .fffffff] AM|PM +00:00`. Rows of partitions other than 0 and 16 are counted as `other_partition_rows` and not used. Two rows with one group, partition and event time count once when their counts are equal.

On the first failure it prints `h02_lag_compare_failed reason=<reason>`, exits 1 and writes nothing: `input_unreadable`, `input_shape_invalid`, `run_mismatch`, `event_time_invalid`, or `log_rows_conflict` (the same group, partition and time with two different counts).

#### 3A.4 The comparison rule

Only repeats whose candidate entry has the consumer status `complete_valid` are used. `t` is a log row's event time, `E` a report's `ls_offset`, and `C` its `committed_offset`. Policy values: a guard of 1 s on each side, for the whole seconds of `time` and small clock differences, and 60 s for a late log value.

**Bracket.** For a partition and a start time `s`: the *lower* report is the newest with `time + 1 <= s - 1`; the *upper* report is the oldest with `time >= t + 1`. Both must be from the same member, list the partition, and have no report between them that does not list it.

**Live rows** are rows of repeat k's group with a bracket from repeat k's members at `s = t`.
- The range is from `max(E_lower - C_upper - 1, 0)` to `max(E_upper - C_lower - 1, 0)`.
- A row is `not_compared` with reason `no_bracket` when it lacks the bracket at `s = t` or at `s = t - 60`, and `offset_unknown` when an `E` or `C` it needs is negative.
- A row is `caught_up` when `E - C` is below 2 at both reports of the bracket at `s = t`. Its count is recorded and not judged.
- Every other row is *compared*. It is `at_event_time` when its count is in the range for `s = t`; else `within_minute` when it is in the range for `s = t - 60`; else `disagrees`.

**Stopped rows** are rows of repeat k's group with `t` later than `offset_read.ended_utc` of repeat k in the candidate. `B` is the offset that `offset_read` gives for the partition.
- The bracket comes from the members of a later repeat, at `s = t - 60`. Without one, the row is `not_compared` with reason `no_bracket`. When `B` or an `E` of the bracket is negative, it is `not_compared` with reason `offset_unknown`.
- A row is `steady` when `E_lower` equals `E_upper` and `E - B` is 2 or more. Its expected count is `E - B - 1`, and it is `equal` or `different`.
- Every other stopped row is `moving`. It is recorded with its range, from `max(E_lower - B - 1, 0)` to `max(E_upper - B - 1, 0)`, and not judged.

**Output.** One JSON object: `schema_version` 1, `kind` `h02_lag_comparison`, `run_id`, the SHA-256 of each input, `guard_seconds` 1, `late_seconds` 60, `other_partition_rows`, and `repeats`. Each repeat has `repeat`, `counted`, `live`, `stopped`, `last_client_report_time` (the later of the two members') and `first_row_after_stop` and `last_row_after_stop` (event times or null).
- `live`: `compared`, `at_event_time`, `within_minute`, `disagrees`, `narrow` (compared rows whose range at the event time is at most 8 wide, a policy value), `while_growing` (compared rows whose client lag is larger at the upper report than at the lower one), `caught_up_counts` (count to number of rows), `not_compared` (reason to number), and `rows`.
- `stopped`: for each partition `steady`, `equal`, `different`, `difference_counts` (`E - B - count_d` to number of rows), `moving`, `moving_in_range`, `not_compared`, and `rows`.
- Each entry of `rows` has the partition, the event time as given, `count_d`, the class, and the offsets and report times it was judged by.

### 3B. `h02-run-workers`

#### 3B.1 Scenario and profile

`scenarios/H02/scenario.yaml` equals `scenarios/C09/scenario.yaml` except: `id: H02`; `profile: profiles/h02-consumer.yaml`; `configurations` is exactly `C0: {}`; and the last block is:

```yaml
consumer_processing:
  window_ms: 900000
  completion_deadline_ms: 30000
  configurations:
    C0: {}
```

`scenarios/profiles/h02-consumer.yaml` equals `scenarios/profiles/c09-consumer.yaml` except: `id: h02-consumer`; `seed: 1410`; the one stage is `{id: steady1, offered_attempts_per_second: 1, duration_seconds: 300}`; and `processing_delay_ms: 4500`.

#### 3B.2 Loader and admission

- The loader admits H02 as an item that declares `consumer_processing`. Its one entry must be an empty mapping, else `consumer_processing_shape`. The window literal is 900000, else `consumer_processing_literal`. The configurations of H02 must be exactly `C0`, else `consumer_processing_configurations`. It has no overrides.
- The member, the load generator and the verifier admit H02 with C0 only. H02 with C1 is refused wherever C01 with C2 is.
- A member of H02 runs the baseline settings, the 4500 ms delay and the 900000 ms window, with no kill count, slow message, stop, pause, debug context or extra row kind.
- The verifier's plan for H02 has only the completion deadline and the settings of both members. Its result block has exactly the keys of a block without a fault: no `membership`, `reassignment` or scenario key. The judge accepts that block without a change to `ConsumerPhaseEvidence.cs`.

#### 3B.3 `scenarios/H02/expected.yaml` (Q1)

Hari decides this content. The implementer commits it byte for byte, with LF line endings and one final newline.

```yaml
schema_version: 1
id: H02
subject: >-
  Azure Event Hubs writes a ConsumerLag row per partition and consumer group to
  its application metric log once a minute. librdkafka gives consumer_lag per
  partition in its statistics. H02 asks whether the two agree while a consumer
  falls behind and catches up, and what each reports after the group stops.

assessment_rules:
  counted_repeats: complete_valid only
  repeats_per_configuration: 5
  replacements: 0
  evidence: >-
    The output of infra/scripts/phase/h02_lag_compare.py for this run, from
    the phase candidate, the client statistics in the evidence archive and the
    ConsumerLag rows in Log Analytics (docs/operations/h02-lag-log.md).
  definitions: >-
    The client's lag is the end offset less the committed offset. Microsoft
    defines the logged lag as the last sequence number less the last committed
    offset. The last sequence number is one less than the end offset, so the
    log is expected to show the client's lag less 1, and 0 when the group has
    caught up. That the log shows 0 and not -1 there comes from the C09 smoke
    run, not from the documentation.
  time_match: >-
    A log row is compared with the client reports just before and just after
    its event time. Both offsets only rise, so those two reports give the
    smallest and the largest lag that was possible. A guard of 1 s is kept on
    each side. A second range starts 60 s earlier, for a log value that was
    taken before its event time.
  stopped_groups: >-
    The group of each repeat stops when both members' windows end. Its rows are
    read during the later repeats, whose load goes to the same partitions. Its
    committed offset is the one the verifier read from Event Hubs. Repeat 5 has
    no later repeat, so four groups are judged.
  load: >-
    300 synthetic messages at 1 per second, 140 to partition 0 and 160 to
    partition 16, one in each member's half. Each member takes 4500 ms for a
    message, so it falls behind while the load runs.
  window_policy: >-
    The 900000 ms member window, the 30000 ms completion deadline, the 1 s
    guard and the 60 s of the second range are policy values, not measurements.

configurations:
  C0:
    H1_lag_agrees_while_the_group_runs:
      question: >-
        While a member falls behind and catches up, does the logged lag agree
        with the client's consumer_lag, less the 1 that the definitions
        explain?
      holds_when: >-
        All 5 repeats counted, and in each: live.compared >= 10, live.narrow
        >= 6, live.while_growing >= 2 and live.disagrees = 0.
      contradicted_when: >-
        All 5 repeats counted, and in each live.disagrees >= 1.
      otherwise: inconclusive
    H2_log_follows_a_stopped_group:
      question: >-
        After a group has stopped and new messages arrive, does the log report
        the lag that the definition gives for it?
      holds_when: >-
        All 5 repeats counted, and for the groups of repeats 1 to 4, on each of
        partitions 0 and 16: steady >= 4 and different = 0.
      contradicted_when: >-
        All 5 repeats counted, and for each of the groups of repeats 1 to 4
        either different >= 1 on at least one of the two partitions, or no row
        exists after the group stopped.
      otherwise: inconclusive
    timing_of_the_log_value:
      mode: recorded_only
      value: Per repeat, live.at_event_time and live.within_minute.
    caught_up_value:
      mode: recorded_only
      value: Per repeat, live.caught_up_counts.
    client_after_the_stop:
      mode: recorded_only
      value: >-
        Per repeat, last_client_report_time, first_row_after_stop and
        last_row_after_stop. A closed client sends no report.
    difference_for_a_stopped_group:
      mode: recorded_only
      value: Per group and partition, stopped.difference_counts.
    committed_never_processed:
      mode: finding
      when: In at least one counted repeat, counts.committed_never_processed >= 1.
      text: >-
        A message was marked done without being processed. It is reported on its
        own line, with the partitions concerned, and does not change the
        verdict.
    processed_again:
      mode: recorded_only
      value: counts.processed_again per repeat.

verdict:
  confirmed_when: H1 and H2 each hold.
  contradicted_when: All 5 repeats counted, and H1 or H2 is contradicted.
  no_verdict_when: >-
    Neither applies, or fewer than 5 repeats are counted; the run is
    investigated, not published.
  smoke_run: never published as a result; it gives no verdict.
  separate_lines: >-
    Which hypotheses held is stated beside the verdict. The finding and the
    recorded-only values are published on their own lines and do not change the
    verdict.
  text_must_state:
    - Each side's definition of lag, and that the expected difference of 1 follows from them.
    - >-
      The difference that the stopped groups showed, and whether the
      definitions explain it.
    - >-
      How the two times were matched, how wide the ranges were, and how many
      rows agreed only with the range that starts a minute earlier. A range
      cannot show a difference smaller than its own width.
    - >-
      Each group stopped after it had caught up, and its lag grew from the load
      of the next repeat. A group that stops with a backlog was not tested.
    - >-
      After a group stopped, the client reported nothing, and what the log
      reported. The log rows depend on another group that commits on the same
      partition within the last hour, as Microsoft documents. The case without
      one was not tested.
    - >-
      The rows are from the table AzureDiagnostics. The format this project
      normally uses, the table AZMSApplicationMetricLogs, names neither the
      partition nor the consumer group.
    - >-
      A log row names no client. It is joined to the client's statistics by
      consumer group and partition, not by client.id (K-51).
    - The load reached two partitions only, one per member, and is synthetic.
    - The Event Hubs tier and its processing units.
    - >-
      Not tested: a group that crashes; a paused partition; consumers that read
      uncommitted messages; AMQP consumers; another Event Hubs tier.

sources:
  - https://github.com/MicrosoftDocs/azure-docs/blob/1c70df976690543481b719cf55038106e6eb177b/articles/event-hubs/monitor-event-hubs-reference.md
  - https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka.c
  - https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md
```

Why these numbers: the simulation gives at least 19 compared rows, 13 narrow ones and 4 with a growing lag in each repeat, and 8 steady rows for each group and partition (by script, with the definitions of 3A.4). The rules ask for about half: 10, 6, 2 and 4. So one late or missing row does not cost the run.

#### 3B.4 ADR-022, Amendment 5, and ADR-019

In "Decision", the first sentence's list ends `and for repeats of C09 as "Amendment 4: C09" below sets.` It becomes `for repeats of C09 as "Amendment 4: C09" below sets; and for repeats of H02 as "Amendment 5: H02" below sets.`, and the `and` before the C09 part goes. After the last line of Amendment 4, one empty line and this text are added:

> **Amendment 5: H02.** Under [#1061 decisions 8143867528](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8143867528) and [8147126914](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8147126914), adopted on #1078 by [decision 8165634851](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8165634851). For repeats of H02 the decision above applies with the changes below. Amendments 1 to 4 do not apply to it. Every other item is unchanged.
>
> *Context.* H02 compares the lag that the client reports with the lag that Event Hubs logs, while a group runs and after it has stopped. The decision above needs a fault for its subject, and has no place for evidence that is read after the run.
>
> *Decision.*
> - Configuration. H02 has one configuration. Both members run the baseline, and no fault, stop or pause is named. A member falls behind because the load is faster than its processing delay allows.
> - Lag evidence. The verifier judges validity, completion and counts as above, and judges no lag. The lag is compared after the run from two sources: the client statistics in the evidence archive and the ConsumerLag rows in Log Analytics. Neither can make a repeat valid, and a missing row or report is never read as lag 0.
> - Stopped group. The group of a repeat has stopped when the verifier reads its offsets. Its logged lag is read during the later repeats, which use other groups on the same partitions. The offset that the verifier read is its committed offset.
> - Load. The load puts messages on a partition of each member. It is sized so that each member falls behind, and catches up before its window ends.
>
> *Consequences.*
> - The logged lag of a stopped group is seen only while another group commits on the partition. Event Hubs documents that it stops an hour after the last commit by any group; H02 does not test that.
> - The comparison needs the older `AzureDiagnostics` log format, which only H02's own runs set.

ADR-019 names the items whose verifier checks include ADR-022's conditions. In lines 22, 24 and 36, `K04 and C09` becomes `K04, C09 and H02`, as commit `dc053361` did for C09. In docs/adr/review-map.md the versions of 019 and 022 stay as they are, so every review keeps reading both records until someone checks their links. Hari adopted the same treatment for the log plan (T2 of [8166139719](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8166139719)).

#### 3B.5 Mutation qualification

This pull request changes only shared mutation inputs and no target. After the cold review clears it, the implementer runs A3. WHEN it reports only `stale_inputs` or `unaccounted_inputs`, THEN the implementer runs `c5_runtime.py renew` with the basis `H02 run definition (issue 1078, items/1078/plan-h02-run.md): shared inputs only; no verifier target changes.` and commits what it writes. WHEN it reports `missing_measurement` in a clone with full history, THEN the implementer stops (section 12).

### 3C. `h02-run-workflow`

#### 3C.1 `.github/workflows/scenario.yml`

The trigger does not change. The `scenario` options gain `- H02` directly after the C09 option, and so does the list in `check-offline.sh`.
- Job `probe`: H02 joins the scenarios whose `PARCHWELL_PHASE` is `C0`, and the three artifact names gain `h02-C0`. Its `env` gains `TF_VAR_eventhubs_legacy_log_format_enabled: ${{ inputs.scenario == 'H02' && 'true' || 'false' }}`.
- Job `full-C0`: H02 joins the exclusions of its `if`.
- Job `full-C3`: this job also stops the cluster, so it still runs. The step `allowed` gains the case `H02) printf 'workload=false\n' >> "$GITHUB_OUTPUT" ;;`. H02 has no second configuration, so the job does no workload, stops the cluster and reports `passed`. No other line of the job changes.

#### 3C.2 Commands, chart, budget and archive

- `phase.py`: `SCENARIOS["H02"]` is `{"C0": "C0"}`, and H02 joins `CONSUMER_SCENARIOS`. `consumer_repeat.py`: `budget("H02")` is `(9500, 5100)`: today's reserve, and that reserve plus four repeats of 1100 s (Q4). Four repeats need about 3796 s (by script), so about 604 s are left before the fifth must start. No step is added.
- Chart: H02 joins the consumer scenario lists of `_consumer.tpl` and `values.schema.json`.
- `archive.py` admits H02 with phase C0 only and run prefix `h02`, in `CONSUMER_SCENARIOS` and `manifest_run`. The list of `archive_pack.py` line 40 gains H02.

#### 3C.3 Rehearsal

H02 joins `SUPPORTED` in `rehearsal.py`, `REHEARSAL_GATED` in `phase.py` and the options of `scenario-rehearsal.yml`. The rehearsal runs repeat 1 of C0 through `ConsumerRepeats.repeat`. It is `counted` WHEN both verifier statuses are `complete_valid`, as for C01. `docs/operations/rehearsal.md` says that it shows nothing about the log or about Event Hubs' lag.

#### 3C.4 The log format switch

`infra/scripts/tests/test_log_format_variable.py` then requires three things. `scenario.yml` is the only workflow that names the variable. It names it once, in job `probe`. The value is exactly the expression of 3C.1. The row of `docs/operations/terraform.md` names `scenario.yml` for H02.

## 4. Requirements

- X1. WHEN the extract workflow is compared with the C05 extract's THEN only the differences of 3A.1 exist.
- X2. WHEN the source run ID, the manifest, an object or a report breaks 3A.2 THEN the script fails with the reason named there and writes nothing.
- X3. WHEN every input is valid THEN the two files hold exactly the keys of 3A.2, and no host, client or broker name.
- Y1. WHEN an input breaks 3A.3 THEN the comparison fails with the reason named there and writes nothing.
- Y2. WHEN a live row is judged THEN its class follows 3A.4.
- Y3. WHEN a stopped row is judged THEN its class and expected count follow 3A.4.
- W1. WHEN H02 loads THEN it has the values of 3B.1. WHEN the definition differs THEN the load fails as 3B.2 sets.
- W2. WHEN the profile is generated THEN 140 messages go to partition 0 and 160 to partition 16, and the last is due at 299 s.
- W3. WHEN a member, the load generator or the verifier gets H02 with C0 THEN it is admitted with the plan of 3B.2. WHEN it gets H02 with C1 THEN it is refused.
- W4. WHEN an H02 repeat is judged THEN its block has the keys of 3B.2, and every other scenario's block is unchanged.
- W5. `expected.yaml` equals the block of 3B.3, and ADR-019, ADR-022 and the review map differ from their base only by 3B.4.
- Z1. WHEN `scenario.yml` is read THEN it differs from its base only as 3C.1 lists.
- Z2. WHEN H02 is dispatched THEN one job runs the workload, the other only stops the cluster, and only this scenario gets the older log format.
- Z3. The commands, budget, chart, archive lists and rehearsal follow 3C.2 and 3C.3.

## 5. Invariants and safety rules

- Both workflows trigger on `workflow_dispatch` only (AGENTS.md hard safety rules 8 and 9). No agent session holds Azure credentials (rule 3), and no subscription, tenant or workspace ID enters the repository or an artifact (rule 7).
- No pull request dispatches a workflow. No role, network, private endpoint or Terraform change. No baseline Kafka setting changes.
- One ephemeral environment at a time, with the always-run destroy and stop.
- `expected.yaml` is H02's first and is added under this plan's approval (AGENTS.md "Code Review Rules", first bullet's exception).
- A missing row, report or offset is never read as 0. It is counted under `not_compared` or `missing_members`.
- Log rows and client statistics are evidence for H02 only, and only as `expected.yaml` says (ADR-020, as the log plan's 3.8 changes it).
- Standing fixture rule. When an existing test's fixture is rejected by a check this plan adds or tightens, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. A test that pins a list, count or file hash this plan changes takes the new value and nothing else. The implementation notes list each change with the check that forces it, and the cold review and Codex review check each ([#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2).

## 6. Test map

All input is synthetic.

`test_h02_client_lag.py`:
- X1: both workflow files as YAML, with 3A.1 applied to the C05 file, are equal; the guard's pattern is the script's.
- X2, run ID: `k04-51993562432-1` and `h02-1-1` pass; `k04-51993562432-2`, `h02-1-0`, `h02-1-1000`, `c09-1-1`, `h02-1-1` with a line feed, and the empty text give `source_run_invalid` with no request.
- X2, one case each: no artifact, two with the name, an expired one, a failed request: `manifest_unavailable`. A digest that differs: `manifest_hash_mismatch`. Container `other`: `manifest_destination_invalid`. No member object: `member_statistics_missing`. `az` exits 1: `object_download_failed`. One changed byte: `object_hash_mismatch`. A line that is not JSON: `object_parse_failed`.
- X2, `statistics_shape_invalid`, one case each: `type` `producer`; `time` that falls by 1; `ls_offset` `"5"`; partition 32; `ls_offset` 50, `committed_offset` 20 and `consumer_lag` 29; `committed_offset` -1001 with `consumer_lag` 50.
- X3: 50, 20, 30 and 50, -1001, -1 and 20, 21, -1 pass unchanged. Partition `-1` and a partition with `fetch_state` `stopped` are left out. A run with one member's object absent gives nine members and one entry in `missing_members`. A broker name and a client name in the input are in neither file nor in the output streams.

`test_h02_lag_compare.py`. Unless stated: partition 0; repeat 1's subject reports at seconds 0, 15, 30 and so on up to 300 after the time T; `t` is T + 100.5 s, so the bracket at the event time is the reports at 90 and 105, and the one that starts a minute earlier is 30 and 105.
- Y1: one case per reason of 3A.3. `12/28/2026 8:10:08.012 PM +00:00` passes and is 20:10:08.012 UTC. `12/28/2026 12:00:00 AM +00:00` is 00:00:00. `13/28/2026 8:10:08 PM +00:00`, and the same time with `+01:00`, give `event_time_invalid`. The same row twice counts once; with counts 5 and 6 it is `log_rows_conflict`.
- Y2, bracket: at `t` = T + 91.0 s the lower report is 75, because 90 + 1 is above 90.0. At T + 92.0 s it is 90. At `t` = T + 104.0 s the upper report is 105; at T + 104.1 s it is 120.
- Y2, class, with `E` 40 at 30, 50 at 90, 53 at 105 and `C` 10 at 30, 20 at 90, 22 at 105: the range at the event time is 27 to 32, and with the minute earlier 17 to 42. Counts 27 and 32 are `at_event_time`; 26, 33, 17 and 42 are `within_minute`; 16 and 43 are `disagrees`. All count as `while_growing` (30 to 31). `narrow` is 1. With `E` 56 at 105 the range is 27 to 35, 8 wide, and `narrow` is 1; with 57 it is 9 wide, and `narrow` is 0.
- Y2, `caught_up`: `E - C` of 1 at both reports, whatever the count, 0 and -1 included; with 2 at one of them the row is compared. `C` -1001 at the lower report is `offset_unknown`. The subject lists the partition at 90 and the witness at 105: `no_bracket`.
- Y3, with `B` 100: `E` 180 at both reports expects 79. Count 79 is `equal`; 80 is `different`, with difference 0; 78 is `different`, with difference 2. `E` 178 and 180 is `moving` with range 77 to 79. `E` 101 at both is `moving`. `E` -1001 at one report, or `B` -1001, is `offset_unknown`. A row at exactly `offset_read.ended_utc` is not a stopped row. A row of repeat 5's group after its end has `no_bracket`. A repeat that is not `complete_valid` has `counted` false and no judged row.

`h02-run-workers`:
- W1 (`H02ConsumerProcessingDefinitionTests`): the committed files load with the values of 3B.1. `consumer_processing_shape`: an entry with `commit_mode: auto`. `consumer_processing_literal`: `window_ms` 899999. `consumer_processing_configurations`: an added C1 in both places; only C1. `consumer_processing_experiment`: `enable.auto.commit: false` in C0.
- W2 (load generator tests): 140 and 160 messages. The first for partition 16 is due at 0 and the first for partition 0 at 20000000 microseconds. The last for partition 0 is due at 289000000 and the last of all, for partition 16, at 299000000.
- W3: each host's options test accepts H02 with C0 and refuses C1. The member plan has 4500, 900000 and nothing else set, for both roles. The verifier plan has null `WindowMs`, `SlowMessageMode`, `ShutdownMode` and `KillCount`, and equal settings for both members.
- W4 (`ConsumerPhaseJudgeTests` and a consumer judgement test): an H02 block with `counts` and no other scenario key is accepted. With `membership`, `reassignment` or `k04` it is refused. A repeat with two completed members gives that block.
- W5: A2, and `git diff` of the two ADRs and the review map.

`h02-run-workflow`, with stub commands and a fake clock:
- Z1: a structural comparison of the workflow with its base after 3C.1's changes, and its pinned hash.
- Z2: the expression gives `true` for `H02` and `false` for `C01` and `C09`. The case block writes `workload=false` for H02. `report` with `WORKLOAD` `false` and the seven required steps successful exits 0. `test_log_format_variable.py` passes, and fails for a second workflow that names the variable, for `'true'` without a condition, and for a second job that names it.
- Z3: an H02 repeat issues the command sequence of a C03 repeat with the names changed. `worst_case_seconds("H02") == 5042`; `budget("H02") == (9500, 5100)`; C03 stays `(7200, 5100)`. `prepare` refuses H02 with C1. The archive accepts H02 C0 with prefix `h02` and refuses C1. The chart renders both members, the storage check and verify for H02 with C0. `ChartContractTests.cs` passes with `H02` as the last value of the list. The rehearsal's phases are `["C0"]`, and `require-rehearsal` fails for H02 without a passing run.

## 7. Deployment assumptions

Facts read for this plan:
- **Renewal is enough.** On 2026-12-28 this session changed the four verifier files of 2.2 and added a placeholder scenario, in a scratch worktree of the base commit with full history, and committed it. `c5_runtime.py check` gave `stale_inputs` and `unaccounted_inputs`. After `renew` and a commit it gave `qualified`. In a shallow clone it also gives `missing_measurement`, which is why 3B.5 asks for full history. The C09 pull requests will change these files first, so A3 repeats the check.
- **Every member leaves raw statistics in the archive.** The manifest of the newest run with ten members, [run 51993562432](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/51993562432) of 2026-12-26 (artifact 17934068162, `k04-C0-archive-51993562432-1`), lists ten verified `native_monitoring_raw` objects for phase C0. That was under load, on fresh connections.
- **The older log format works** for our namespace and names the group and the partition ([log format answers](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8165621164), run 52369573744, 2026-12-28, under load).
- **The event time** has milliseconds, and `Count_d` was 0 at times and never negative (control action 8166235308, same run).

Assumptions that no test covers and no read shows, for Hari to accept by name (Q3). Runs 0 and 1 test D2, D4 and D5 before the dispatch:
- **D1. Partitions 0 and 16 go to different members in all five repeats.** Evidence: both trials of the C09 smoke, on fresh connections and under load. If one member held both, it would need about 1365 s for 300 messages (by script), more than its window. The repeat would be incomplete with `consumer_commit_frontier_short`, and the run would give no verdict.
- **D2. The log keeps reporting a stopped group during the later repeats.** Evidence: Microsoft's text (S1), and the smoke's counts 589 and 609, which fit trial 1's stopped group while trial 2 ran (inference, because the values are not tied to a group). The 48 rows over 16 evaluations also fit trial 1's group being logged all the time and trial 2's for the second half (inference). Run 0 of section 9 shows it before the dispatch.
- **D3. The clocks of the AKS nodes and of the Event Hubs log differ by less than 1 s.** No read shows it. A larger difference would make a few rows with a narrow range fall outside it; the range that starts a minute earlier would still hold most of them. The result would show that as `within_minute`.
- **D4. The scenario identity can read the workspace, the runner reaches the query host, and the saved outputs hold the workspace ID.** These are D1 to D3 of the log plan. Hari accepted them for the read of the smoke only. Run 0 shows all three before the dispatch.
- **D5. Event Hubs gives the client a usable end offset.** The client's lag needs `ls_offset`, which comes from each fetch response. No record of this repository shows its value on Event Hubs: the raw statistics are private, and the C05 extract published no offsets (read: docs/operations/c05-throttle-extract.md "What it publishes"). If it were never set, `consumer_lag` would be -1 in every report, and run 4 would give no verdict. Run 1 shows it before the dispatch (section 9).

## 8. Acceptance commands

- A1 (each pull request): `python3 infra/scripts/lifecycle/command.py 600 -- python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'` and `npm run check:docs` (all); `./scripts/verify-dotnet.sh --tier fast` (2, 3); `python3 -m unittest discover -s infra/scripts/phase/tests -p 'test_*.py'`, `bash charts/parchwell/tests/check.sh` and `bash infra/scripts/lifecycle/check-offline.sh` (3; the last one also 1). Evidence: exit 0 and the test counts.
- A2 (2): `sha256sum scenarios/H02/expected.yaml` equals the hash of the block of 3B.3, taken by script from this file at the approved commit, with any change that the approval adopts.
- A3 (2): `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, in a clone with full history. Evidence: `qualified`.
- A4 (3): `PARCHWELL_SCENARIO=H02 python3 infra/scripts/phase/phase.py rehearse` on a host with Docker. Evidence: C0 `counted`. Without Docker the hosted rehearsal is the evidence, and the notes say so.
- A5: the required checks of each pull request on its final head.

## 9. The runs (Q4)

Each is on `main`, dispatched by the control session of #1061 and recorded in a `## Control action` with its link.

| | Run | When | Cap | Exhaustion action |
|---|---|---|---|---|
| 0 | `h02-lag-log.yml` on `c09s-52369573744-1`. Approved already | Under the log plan's 3.6 | The log plan's | The log plan's |
| 1 | `h02-client-lag.yml`, `source_run_id` `k04-51993562432-1`. Reads the archive, creates nothing | After pull request 1 merges | 2; the second only after a failure before the step `extract`, after `object_download_failed`, or after a merged fix | record the gap and continue; run 4 then waits for Hari |
| 2 | `verifier-c5-mutation.yml`, `suite: full`. No Azure | After pull request 2 merges, before the verdict pull request | 1; failed jobs re-run at most four times, for lost shards only | hand off to Hari; no publication |
| 3 | `scenario-rehearsal.yml`, `scenario` `H02`. No Azure | After all three merge | 2 | push -wip and hand off to the next session; no code is in progress then, so it is the handoff alone |
| 4 | `scenario.yml`, `scenario` `H02`, every other input at its default | On the commit of a passing run 3; after a successful run 0 whose answers show rows for trial 1's group during trial 2, and a successful run 1 that shows usable offsets, as below; while no other dispatch uses the ephemeral environment | 1 | no second dispatch; hand off to Hari with the evidence |
| 5 | `h02-lag-log.yml` on run 4's run ID. Reads the log, creates nothing | At least 2 h after run 4 ends, and within 30 days | 2; the second under the rules of the log plan's 3.6 for a run after a failure | record the gap and continue; the verdict waits for Hari |
| 6 | `h02-client-lag.yml` on run 4's run ID | After run 4, within 90 days | 2, as run 1 | record the gap and continue; the verdict waits for Hari |

Run 1 shows usable offsets WHEN, in each of the five repeats, some partition has an `ls_offset` that is 0 or more and rises from one report to a later one of the same member, and a later report of that partition has a `consumer_lag` of 0 or more. The control session checks that by script on the artifact and records it. WHEN run 1 succeeds without that, THEN run 4 waits for Hari.

Run 2 is needed because pull request 2 changes a `.csproj` file (docs/agents/factory-scenarios.md "Evidence pack"). A passing full run that other work makes on a later commit, such as run 5 of the C09 plan, serves instead when it covers this change.

Criterion 7 asks for a rehearsal before every Azure run. Hari has confirmed that this means runs that create an environment ([approval 8166251036](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8166251036), point 2). He gave that for the reads of the log plan. Runs 1, 5 and 6 are reads of the same kind, and Q4 asks him to confirm it for them.

Run 4 takes about 112 min for its workload job (estimate, by script, from the job times of run 51993562432 with the longer window). The second job only stops the cluster. No cost in money is given, because none was measured.

## 9a. Plan-check answers

- (a) Effort that scales with an unknown number: the log rows of one read, capped at 50000 by the log plan; the reports of ten members, about 60 for each at 15 s; the mutants of run 2, bounded by its cap; the fixture changes, bounded by section 2's files.
- (b) Stricter or broader than the authority.
  - Narrower than the approved item plan: one configuration instead of its two. The Outcome asks for no second one. Q2 asks Hari to change the item plan.
  - Stricter: H1 and H2 each need all five repeats, and a minimum number of rows.
  - Added: the K04 run as a trial of the extract. It publishes offsets of synthetic data only.
  - The extract workflow is new. Decision 8143867528 point 3 names only the log workflow. Without it the client's values could not leave the private archive.
- (c) Tests that depend on something neither on `main` nor in the pull requests:
  - The log rows' file: the log plan's 3.4a, whose pull request merges first.
  - The raw report's fields: the code that prints them (S2). Run 1 shows them on real data.
  - The C09 pull requests, for the lists they change and for `test_log_format_variable.py`: a prerequisite of pull requests 2 and 3.
- (d) Routes, read at the base commit:
  1. `.NET verification` (`.github/workflows/dotnet-verification.yml`): line 443 runs every `test_*.py` in `infra/scripts/tests`, so pull request 1 needs no list entry. The mutation qualification, by 3B.5. Its architecture tests refuse H02 in the chart's list until 2.3 changes `ChartContractTests.cs` (lines 18 to 50). Its gates send a finding to Hari, who merges each pull request.
  2. `infra/scripts/lifecycle/check-offline.sh`: line 87 refuses the new option until 2.3 changes it. A new workflow outside `expected_triggers` is accepted when its scenario environment job has only `workflow_dispatch` (lines 97 to 108).
  3. `scripts/azure-trigger-gate.py`: accepts, because no trigger changes and the new workflow has only `workflow_dispatch`.
  4. The loader (`ConsumerProcessingDefinitionReader.cs`), the hosts' admission lists and the phase codec (`PhaseWireCodec.cs` line 350): refuse H02 until 2.2. `ConsumerPlanValidation.IsValid` accepts a plan with neither window nor mode.
  5. The judge (`ConsumerPhaseEvidence.cs`, `Read`): for a scenario that no `Carries` rule names, a complete block needs only `counts`. H02 fits without a change.
  6. The rehearsal gate and `scenario-rehearsal.yml`: 3C.3.
  7. The scenario run: `SCENARIOS`, the chart lists and the archive lists do not admit H02. Changed by 3C.2. The window is below the 1620000 ms bound (docs/operations/consumer-workflow.md "Bounds for the scenario data").
  8. `scenario.yml` job `full-C3`: its step `allowed` exits 2 for an unknown scenario. Changed by 3C.1. With `workload=false`, `report` needs only the seven steps that the job always runs (`phase.py`, `report`).
  9. The log workflow: its pattern and its path check admit `h02-` run IDs of `scenario.yml` (log plan 3.2), and its group rule admits `-c0-r1-consumers` (3.4a).
  10. `scripts/azure-cli-session/az`: the extract uses only `az storage blob download`, as the C05 extract does, within its 60 s for one call.
  11. Mutation acceptance (docs/agents/factory-scenarios.md "Evidence pack"): run 2.
  12. `test_log_format_variable.py` of the C09 plan (3D.3 there) allows a workflow that an approved H02 plan adds. Changed by 3C.4.
  13. The `parchwell-scenarios` environment: `main` only (docs/adr/ADR-023.md).
- (e) Inputs of each check. (1) The dispatch input, a constant pattern, and GitHub's own digest. The object names follow from the run ID. (2) Constants, and the client's formula, which compares three values of a report with each other. That is what it judges: a report that contradicts its own formula is refused, and the test map shows it. (3) Constants, and the run ID that all three files must share. (4) The expected count comes from the client's reports and the verifier's offset read, never from the log row it judges. The log row gives only its time, group and partition, which select the reports. A wrong time could select the wrong reports; the range would then not fit, except by chance. (5) Constants of the reader, chosen by the requested item. (6) The commit and the scenario of the dispatch, against GitHub's run records.
- (f) none. No file listed under `reads` in docs/engineering/startup-budgets.md loses rule text.

## 10. Sources

Read on 2026-12-28 with `curl`:
- S1: Microsoft, [monitor-event-hubs-reference.md](https://github.com/MicrosoftDocs/azure-docs/blob/1c70df976690543481b719cf55038106e6eb177b/articles/event-hubs/monitor-event-hubs-reference.md), "ConsumerLag", "Kafka consumers": the definition; "Lag is evaluated once a minute per partition"; "If at least one consumer group committed an offset on that partition within the last hour, lag is emitted for every group holding a committed offset on that partition"; and "Its committed position is frozen while the partition keeps receiving events, so its reported lag grows steadily".
- S2: librdkafka v2.16.0, [src/rdkafka.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka.c), `rd_kafka_stats_emit_toppar`: the end offset is `ls_offset` with `read_committed`; `consumer_lag` is that less the committed offset, and -1 when the end is unknown, the committed offset is negative or it is above the end; and the names of the fields. The end offset is set from the fetch response (`src/rdkafka_fetcher.c` line 635). [STATISTICS.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md) line 189.
- The baseline sets `read_committed`, `auto.commit.interval.ms` 5000, `max.poll.interval.ms` 300000 and `statistics.interval.ms` 15000 (`src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` lines 187, 181, 153 and 143). A 4.5 s message is far below the poll limit.
- Run, job and artifact records through `gh api`, as named in sections 1a and 7.

## 11. Open questions for Hari

1. **The expected outcome** (3B.3). Recommended: approve as written. If the log follows Microsoft's definition, the verdict is `confirmed`: the two agree, and the log shows one less. The strongest objection: "agree" then includes a constant difference of 1. The text must say so, but a reader may see only the word.
2. **One configuration** (1b, 3B.1). This changes the item plan that you approved with `ready-for-agent`, which has two. Recommended: yes. The stopped groups of repeats 1 to 4 answer the part after the stop. Two things differ from the approved second configuration:
   - There, the group stops during the load and leaves a backlog. Here, it stops after it has caught up, and its lag grows only from the next repeat's load.
   - Here, another group always commits on the same partition. A stopped group without one is not tested.

   The alternative is to keep the second configuration. It about doubles the environment time (estimate, 2026-12-28, from a second job of the same kind), and needs a new rule for a repeat whose messages are never read, with new mutation measurements.
3. **Risks D1 to D5** (section 7). Recommended: accept each by name, for the runs of section 9. Runs 0 and 1 test D2, D4 and D5 before the dispatch. D1 could cost a run without a verdict.
4. **The runs and the budget** (section 9, 3C.2). Recommended: approve runs 1 to 6 with their caps, a phase budget of 9500 s with a repeat reserve of 5100 s, and that the reads 1, 5 and 6 need no rehearsal. Run 4 is the only one that creates an environment.
5. **ADR-022, Amendment 5, and H02 in ADR-019's three lists** (3B.4). Recommended: adopt the texts as written.

## 11a. Deferred work

| Item | On the verdict path? | Responsible step | Why deferral is permitted | Completion evidence | Gate it blocks |
|---|---|---|---|---|---|
| Runs 1 to 6 of section 9 | Yes | The control session of #1061, within the caps | Each is possible only after the merge or run that section 9 names | The run links in control actions | Runs 0, 1 and 3 block run 4; run 2 blocks publication; runs 4 to 6 block the verdict |
| The comparison of run 4 | Yes | The verdict session, with `h02_lag_compare.py` on the artifacts of runs 4, 5 and 6 | It needs their artifacts | The output file and the three input hashes | The verdict pull request |
| The verdict pull request: the report and JSON in `results/H02/` and the H02 row of `README.md` | Yes | A `plan-pr` session on #1078 after run 6 | It needs the comparison | Hari's merge | Publication, and the close of #1078 |
| A group that stops while no other group commits on the partition for an hour | No | Hari, if he wants it (Q2) | The Outcome does not ask for it | None | None |

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it would need to change a contract of section 3, a requirement, a literal test value or the scope. It also stops when a prerequisite of section 1 has not merged; when A3 reports `missing_measurement` with full history, or a target re-measurement; when `worst_case_seconds("H02")` is not 5042; when the rehearsal of A4 does not count for a reason other than a fault in the pull request; and when a fixture change is needed that section 5's rule does not cover.

## 13. Size estimate

Estimates, 2026-12-28, by comparison with commit `78ad3de` (the C05 extract) and the C09 plan's own estimates; not measured:
- `h02-run-compare`: 6 files, 1000 to 1400 changed lines.
- `h02-run-workers`: about 26 files, 600 to 900 changed lines, without the generated qualification records.
- `h02-run-workflow`: about 24 files, 250 to 450 changed lines.

## Reading list

Also read `items/1078/h02-run-estimates.py` at this plan's own commit. The block cannot name it, because the file is not on `main` at the base commit. The files that `h02-lag-log` and the C09 plan create are not on `main` yet either.

```reading-list
base 2c0da88072c0d8563a03bef44d04ea8797624323
change .github/workflows/h02-client-lag.yml
change infra/scripts/phase/h02_client_lag.py
change infra/scripts/phase/h02_lag_compare.py
change infra/scripts/tests/test_h02_client_lag.py
change infra/scripts/tests/test_h02_lag_compare.py
change docs/operations/h02-lag-log.md
change scenarios/H02/scenario.yaml
change scenarios/H02/expected.yaml
change scenarios/profiles/h02-consumer.yaml
change docs/adr/ADR-022.md
change docs/adr/ADR-019.md
change docs/adr/review-map.md
change src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs
change src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs
change src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingOptions.cs
change src/Parchwell.Enrichment/ConsumerProcessing/ScenarioConsumerProcessingPlanSource.cs
change src/Parchwell.LoadGen/Run/Input/LoadGenHostOptions.cs
change src/Parchwell.Verifier/Common/Consumer/ConsumerVerificationPlan.cs
change src/Parchwell.Verifier/Common/Consumer/ScenarioConsumerVerificationPlanSource.cs
change src/Parchwell.Verifier/Common/Phase/PhaseWireCodec.cs
change src/Parchwell.Verifier/VerifierHostOptionsValidator.cs
change src/Parchwell.Enrichment/Parchwell.Enrichment.csproj
change src/Parchwell.LoadGen/Parchwell.LoadGen.csproj
change src/Parchwell.Verifier/Parchwell.Verifier.csproj
change tests/Parchwell.Scenarios.Tests/H02ConsumerProcessingDefinitionTests.cs
change tests/Parchwell.Verifier.Tests/Judge/ConsumerPhaseJudgeTests.cs
change tests/Parchwell.Verifier.Tests/Consumer/HostOptionsTests.cs
change tests/Parchwell.LoadGen.Tests/Host/C03AdmissionTests.cs
change tests/Parchwell.LoadGen.Tests/Workload/TargetPartitionTests.cs
change tests/Parchwell.ArchitectureTests/DeploymentContracts/EnrichmentScenarioPackagingTests.cs
change tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
change docs/operations/scenario-contract.md
change docs/operations/verifier-contract.md
change .github/workflows/scenario.yml
change .github/workflows/scenario-rehearsal.yml
change infra/scripts/lifecycle/check-offline.sh
change infra/scripts/phase/phase.py
change infra/scripts/phase/consumer_repeat.py
change infra/scripts/phase/archive.py
change infra/scripts/phase/archive_pack.py
change infra/scripts/phase/rehearsal.py
change charts/parchwell/templates/_consumer.tpl
change charts/parchwell/values.schema.json
change charts/parchwell/tests/test_consumer_chart.py
change tests/Parchwell.ArchitectureTests/DeploymentContracts/ChartContractTests.cs
change infra/scripts/phase/tests/test_phase.py
change infra/scripts/phase/tests/test_workflow.py
change infra/scripts/phase/tests/test_rehearsal.py
change infra/scripts/phase/tests/test_c06_static_smoke.py
change infra/scripts/phase/tests/test_k02_cpu_smoke.py
change infra/scripts/phase/tests/test_k03_memory_smoke.py
change infra/scripts/phase/tests/test_consumer_repeat.py
change infra/scripts/phase/tests/test_archive_config.py
change infra/scripts/phase/tests/test_archive_consumer.py
change infra/scripts/tests/test_log_format_variable.py
change docs/operations/consumer-workflow.md
change docs/operations/chart-contract.md
change docs/operations/archive-smoke.md
change docs/operations/rehearsal.md
change docs/operations/terraform.md
section docs/adr/ADR-022.md lines 16-28
section docs/adr/ADR-022.md lines 184-232
section docs/adr/ADR-019.md lines 22-36
section docs/adr/review-map.md lines 39-42
section docs/operations/c05-throttle-extract.md heading What it publishes
section docs/adr/ADR-020.md lines 29-33
section docs/adr/ADR-023.md lines 1-16
section docs/adr/review-map.md lines 1-16
section docs/blueprint.md line 719
section docs/blueprint.md line 782
section scenarios/C09/scenario.yaml lines 1-45
section scenarios/profiles/c09-consumer.yaml lines 1-22
section src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs lines 44-100
section src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs lines 225-250
section src/Parchwell.Enrichment/ConsumerProcessing/ScenarioConsumerProcessingPlanSource.cs lines 28-90
section src/Parchwell.LoadGen/Run/Input/LoadGenHostOptions.cs lines 58-70
section src/Parchwell.LoadGen/Run/Workload/PartitionTarget.cs lines 1-24
section src/Parchwell.Verifier/Common/Consumer/ConsumerVerificationPlan.cs lines 24-124
section src/Parchwell.Verifier/Common/Consumer/ScenarioConsumerVerificationPlanSource.cs lines 25-90
section src/Parchwell.Verifier/Common/Phase/PhaseWireCodec.cs lines 349-351
section src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs lines 88-217
section src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs lines 20-175
section src/Parchwell.Verifier/VerifierHostOptionsValidator.cs lines 59-59
section src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs lines 143-187
section infra/scripts/phase/c05_throttle_extract.py symbol parse_reports
section infra/scripts/phase/c18_attribution_extract.py symbol fetch_artifact
section infra/scripts/phase/c18_attribution_extract.py symbol account_of
section infra/scripts/phase/c18_attribution_extract.py symbol download
section infra/scripts/phase/archive.py lines 312-312
section infra/scripts/phase/archive.py lines 2456-2480
section infra/scripts/phase/archive_pack.py line 40
section infra/scripts/phase/phase.py lines 26-45
section infra/scripts/phase/phase.py lines 1948-1948
section infra/scripts/phase/consumer_repeat.py symbol worst_case_seconds
section infra/scripts/phase/consumer_repeat.py symbol budget
section infra/scripts/phase/rehearsal.py lines 44-44
section infra/scripts/phase/rehearsal.py lines 1012-1015
section infra/scripts/phase/tests/test_workflow.py line 940
section infra/scripts/tests/test_c05_throttle_extract.py lines 1-30
section infra/scripts/tests/test_c09_commit_smoke_workflow.py lines 66-79
section infra/scripts/lifecycle/command.py lines 1-20
section infra/ephemeral/observability.tf lines 1-12
section .github/workflows/c05-throttle-extract.yml lines 1-67
section .github/workflows/dotnet-verification.yml lines 443-443
section .github/workflows/scenario.yml lines 62-94
section .github/workflows/scenario.yml lines 313-316
section .github/workflows/scenario.yml lines 539-600
section .github/workflows/scenario.yml lines 798-830
section .github/workflows/verifier-c5-mutation.yml lines 1-20
section charts/parchwell/tests/check.sh lines 1-10
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py lines 27-70
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 560-600
section docs/operations/consumer-workflow.md heading Bounds for the scenario data
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/agents/factory-control.md heading Plan approval
section docs/engineering/startup-budgets.md lines 1-20
section scripts/azure-cli-session/az lines 20-30
section scripts/azure-trigger-gate.py lines 1-30
section scripts/decision-log.py lines 1-40
section scripts/verify-dotnet.sh lines 1-10
section AGENTS.md heading Hard safety rules
section AGENTS.md heading Code Review Rules
section CLAUDE.md heading Model bindings
section README.md line 1
```
