Revision: 2

Changes since revision 1 (`ad35f5be9670fa550980a11faccfc4feed2dc65d`), for its [plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8166056347):
- Finding 1: the backlog at the stop was overstated, because the load starts sooner after the start line than the plan assumed. The load is now 44 messages per second for 30 s, and the window 900 s (1a, 1c, 3A.1, M1, M2, D5, Q2). The result shows the backlog in a new field, `not_processed_by_subject` (3A.4, 3C.3, V5).
- Finding 2: the time over the limit is given for each member (1c, Q1).
- Finding 3: the two replacement texts of the check are applied (6 V7, 9a (e)).
- Finding 5: D2 names the fail-fast rule, and D5 has the new margins.
- Non-blocking findings: a note under "Reading list" for the estimates script, one link, and three comments that would become false (2.1, 2.3, 2.4).

Finding 1 changes policy values and a contract, so this revision gets a new check.

# Plan: C09 scenario run (c09-run)

This plan builds the published C09 result: what a consumer sees when it commits after every message, faster than the documented 2 commit calls per second on a partition, and what happens to its last commit when it is stopped. Four pull requests add the scenario definition with its expected outcome, the workflow, the verifier's judgement and the rehearsal. After them come one rehearsal and one dispatch of `scenario.yml` with five repeats of each configuration. No pull request dispatches anything or publishes a result.

**Read this first.**
- The smoke points to a `contradicted` verdict: 85 and 86 successful commits in 10 s on one partition, no error and no recorded throttle time. The subject commits over the limit for less than 60 s before its stop, the witness for somewhat longer (1c), and Microsoft names no averaging interval. A limit that acts over a longer time would not show. The result must say so, and Q1 asks Hari whether `contradicted` is the right word.
- The run takes about 4 h of environment time, not the 2 to 2.5 h that the issue estimates (Q2). docs/adr/ADR-022.md Amendment 4 "Load" wants the load to drain even if every commit takes 500 ms, and the smoke's 480 s window is too short for that.

Base commit: `main` at `746687b4e9afeb48d300496a02858a66859d5152`. Every repository citation is read at that commit. Plan branch `claude/1066-plan`. "Smoke plan" means `items/1066/plan-c09-commit-smoke.md` at `8b00865f537a46372150dec2c82faceab9d05ea4`. "Records plan" means `items/1066/plan-c09-verifier-records.md` at `f1bc979b701638794f40dd4e907aee8b9e6a6d71`. "ADR" means docs/adr/ADR-022.md, Amendment 4 unless another part is named. "The script" is `items/1066/c09-run-estimates.py` on this branch; it computes every number marked "by script".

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

Where each is met: 1, 5 and 7 are met already ([control action 8163353614](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8163353614) for the rate, [comment 8165621164](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8165621164) for the log format, smoke plan 1c for the search). 2: 3A.1 and 3B.1. 3, 4 and 9: 3A.4 and 3C.3. 6: 3D.3. 8: section 9. 10: Q1 for the expected outcome; the verdict pull request for the verdict.

Goal. After the four pull requests merge, one `Rehearsal C09` passes on a `main` commit, and one dispatch of `scenario.yml` with `scenario` `C09` on that commit gives ten judged repeats, from which a verdict pull request can be planned.

Authority, in creation order (`python3 scripts/decision-log.py --issue 1066 --issue 1061`, 2026-12-28, exit 0):
- The issue body of #1066, split entry 4 of #1061. Its predecessor [#1070](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/1070) has merged. `ready-for-agent` is on #1061.
- [Decision 8147203951](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8147203951), which adopts [8143867528](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8143867528) points 1 and 2 (one dispatch, two configurations, K-56 included) and [8147126914](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8147126914) points 1, 3 and 4.
- [Approval 8152061944](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8152061944) of the smoke plan. Its risk answers were for the smoke only, so this plan asks again.
- [Approval 8165583797](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8165583797) of the records plan.
- The ADR, lines 184 to 232, with Amendment 1 (stop, receipt, invalid run). This plan cites its bullets by name and does not restate them.

Context, not authority: [control action 8165608534](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8165608534). Its points are answered in 1c (load duration, backlog) and Q3 (host name). It covers the items that section 11 of both earlier plans gave to this one.

Prerequisite. The `c09-verifier-records` pull request must merge before the first pull request of this plan. The third one uses its record reader, and the first one also writes `c5-runtime-qualification.json`. Responsible: the control session of #1061. At this plan's base it was not open.

Approval route. Reserved to Hari (docs/agents/factory-control.md "Plan approval", items 2, 4 and 6). It names a run in `parchwell-scenarios`, so its `## Approval` needs his thumbs-up (docs/agents/factory.md "Item lifecycle" step 3). Every pull request touches a protected path, so Hari merges each.

## 1a. Plan template

```
Item: C09 offset commits throttled at 2 per second per partition; commit-per-message; shutdown commits (K-56)
Hypothesis: 3A.4. H1: a consumer that commits faster than 2 times per second on a partition is throttled and is told so. H2: with auto-commit on, Close commits the last processed message. H3: with auto-commit off, the explicit commit of the last processed message is in place at the stop.
Decision rules: 3A.4, written into scenarios/C09/expected.yaml.
Configurations: C0 the baseline, auto-commit every 5000 ms of offsets stored after processing; C1 enable.auto.commit false and one synchronous commit after each message. Every member of a configuration runs the same settings.
Fault injected: none. The workflow deletes the subject's pod 60 s after the start line (the existing stop of C18).
Measures: the verifier's counts, the stop keys that C18 has, and the c09 key (3C.3).
Repeats: 5 per configuration.
Repeat timeline: below.
Harness changes needed: 3A to 3D.
Enforced checks: (1) the loader's C09 entry and window (3A.2); (2) the verifier's stop rules for C09, with the unfinished commit (3C.2); (3) the explicit commit record rule (3C.2); (4) the two incomplete reasons (3C.2); (5) the c09 block shape (3C.4); (6) the rehearsal's count rule (3D.1); (7) the C09 mutation rule (3C.6). Inputs in section 9a (e).
Expected outcome file: scenarios/C09/expected.yaml (content in 3A.4, for Hari's decision)
```

Repeat timeline, the same for C0 and C1. Times are from the subject container's start unless stated. The measured offsets are from `pods.json` of the ten repeats each of runs [51993562432](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/51993562432) (K04, 2026-12-26) and [46239450604](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/46239450604) (C18, 2026-11-29).
- Both members start, 1 to 2 s apart. Readiness is capped at 300 s. Then the start-line Job runs.
- The load starts 22 to 34 s after the subject. It lasts 30 s.
- The stop comes 60 s after the start-line step returns. In the ten repeats of run 46239450604, `pod-stop.json` shows the delete 56.0 to 59.1 s after the load generator container started. The pod's grace is 30 s.
- The witness takes over and drains the rest. At the smoke's speed that ends well before the window does.
- The window ends at 900 s, C07's value. If every commit took 500 ms, the witness would finish about 787 s after its start (by script), 113 s before the window ends.
- Then the witness closes, both Jobs are collected, and verify runs: Job deadline 750 s, completion deadline 30000 ms. The committed offset must reach the end of each partition's window (`ConsumerJudgement.cs`, `consumer_commit_frontier_short`).
- Statistics reports come every 15 s, so the subject has at least two after its first 21 commits.
- Configured worst case of one repeat: 5097 s, C18's, because C09 takes the same steps (by script).

## 1b. What the smoke showed

Read by this session from [run 52369573744](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52369573744) (2026-12-28, `success`, head `746687b4`), artifact `c09-commit-smoke-52369573744-1` (id 18085825667, SHA-256 `f7bd3d5c340a26de5e22480f3761240975e5447161b13bc69954744a2c56c054`, equal to GitHub's digest). Two trials of C1, synthetic load, a diagnostic and not a result.
- Both trials are `above_limit`: at most 85 and 86 successful calls in 10 s on one partition.
- All 2400 commits succeeded. The median call took 5.499 to 6.480 ms, the longest 103.767 ms. One message cycle took 117.272 to 118.559 ms at the median.
- `throttle_time_ms` is `none_recorded` in both trials, and there was no consumer error. The OffsetCommit version is 8 for every member, so the client could have seen a throttle time.
- In both trials one member committed on partition 0 only and the other on 16 only.

## 1c. Why this load and this window

The ADR's "Load" sets two conditions that pull against each other. At the stop the subject must still have a backlog, so the load must be larger than what a fast subject can process. And if every commit took 500 ms, the load must still drain in the window, so it must not be too large.
- **Size.** 1320 messages, 660 for each partition (by script). A full 60 s of consumption is more than any measured time from the load's start to the stop. After it, a C1 subject at the smoke's speed still has at least 148 messages to do. In C0 there is no commit call, so the cycle is shorter and was not measured. Even if a C0 cycle were as short as the smoke's shortest processing alone, 98.507 ms with no append at all, 50 messages would remain (by script).
- **Rate.** The smoke offered 10 per second and partition for 60 s. A C0 subject could keep up with that and have no backlog. So the load offers 44 per second for 30 s. It ends before the stop, and the backlog follows from the size alone.
- **Shown, not assumed.** `not_processed_by_subject` in the result (3C.3) gives, for each loaded partition, how many of the repeat's messages the subject had left.
- **Window.** With 500 ms commits one message takes about 613 ms (by script, from the smoke's own overhead). The smoke's 480 s window would then be 307 s too short. 900 s leaves 113 s.
- **How long the client is over the limit.** The subject: from its first message to its stop, less than 60 s. The witness: at least 77 s, the time that 660 commits take at the smoke's speed (by script). It takes longer once it also works on the subject's partition, and its rate on each is then lower. Neither can be made much longer: each extra message costs 0.6 s of window in the slow case. So this plan limits the published wording to the measured time (3A.4, `text_must_state`) instead of claiming more. The verifier gives that time per member and partition (3C.3, `span_microseconds`).
- **How the load reaches both members.** Through `target_partitions`, as Hari accepted for the smoke (smoke plan 1b, Q1).

## 2. Scope

Four pull requests, each built after the one before it has merged: `c09-run-member`, `c09-run-workflow`, `c09-run-verifier`, `c09-run-rehearsal`. Each merges green on its own. H02 (#1078) is planned at the same time and may change the same lists. Where a pinned list, count or hash has gained another entry, C09's follows it and nothing else changes.

### 2.1 Pull request 1: `c09-run-member`
1. `scenarios/C09/scenario.yaml`, `scenarios/profiles/c09-consumer.yaml` (3A.1) and `scenarios/C09/expected.yaml` (new; 3A.4).
2. `src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs` (3A.2), and in `src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs` only the comment that lists which items have stops.
3. `src/Parchwell.Enrichment/ConsumerProcessing/`: only comments, or what 3A.3 needs if a test of it fails.
4. Tests: `tests/Parchwell.Scenarios.Tests/C09ConsumerProcessingDefinitionTests.cs`, `tests/Parchwell.LoadGen.Tests/Workload/TargetPartitionTests.cs`, `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/C09ExplicitCommitTests.cs` and new `C09StopTests.cs` beside it.
5. `docs/operations/scenario-contract.md`, and one sentence in `docs/operations/c09-commit-smoke.md` that its trials ran with the earlier profile and window.
6. `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, only as `renew` writes it (3A.5).

### 2.2 Pull request 2: `c09-run-workflow`
1. `.github/workflows/scenario.yml` (3B.1) and `infra/scripts/lifecycle/check-offline.sh` (the options list of line 87).
2. `infra/scripts/phase/phase.py`, `consumer_repeat.py`, `archive.py`, `archive_pack.py` (3B.2, 3B.3), and `rehearsal.py`: `Rehearsal.phases` only (3B.4).
3. `charts/parchwell/templates/jobs.yaml`, `charts/parchwell/values.schema.json`, `charts/parchwell/tests/test_consumer_chart.py` (3B.2).
4. Tests under `infra/scripts/phase/tests/` and `infra/scripts/tests/`.
5. `docs/operations/consumer-workflow.md`, `chart-contract.md`, `archive-smoke.md`, `rehearsal.md`.

### 2.3 Pull request 3: `c09-run-verifier`
1. `src/Parchwell.Verifier/Common/Consumer/`: `ConsumerVerificationPlan.cs`, `ScenarioConsumerVerificationPlanSource.cs`, `ConsumerArtifactCodec.cs`, `ConsumerArtifactReader.cs`.
2. `src/Parchwell.Verifier/VerifierHostOptionsValidator.cs`, `src/Parchwell.Verifier/VerifierHostOptions.cs` (only the comments of the two subject-stop options), `src/Parchwell.Verifier/Common/Phase/PhaseWireCodec.cs`.
3. `src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs` and new `C09Judgement.cs`; `src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs`.
4. `src/Parchwell.Verifier/Parchwell.Verifier.csproj`: `Content` lines for `scenarios/C09/scenario.yaml` and `scenarios/profiles/c09-consumer.yaml`, in the form of the C18 line.
5. Tests under `tests/Parchwell.Verifier.Tests/Consumer/`, `Judge/` and `Host/`.
6. `docs/operations/verifier-contract.md`.
7. Mutation files, only as 3C.6 sets: under `tests/Parchwell.Verifier.Tests/Mutation/` `c5_workflow.py`, `test_c5_workflow.py`, `test_c5_cohort_source_pins.py`, `c5_runtime.py`, `test_c5_runtime.py`, `stryker-c5-config.json`, `c5-sizing-rows.json` (added at `C09_S`, removed in the next commit), `c5-runtime-qualification.json` and new `layout/1066_c09_pertest_qualification.py`; `.github/workflows/verifier-c5-mutation.yml` (one matrix row); `infra/scripts/phase/tests/test_workflow.py` (that workflow's pinned hash and its comment); `scripts/run-mutation-tests.py` (`SLOW_FIRST` gains the new checker test classes); `docs/operations/verifier-mutation.md`, `docs/operations/verifier-c5-sizing.md`.

### 2.4 Pull request 4: `c09-run-rehearsal`
1. `infra/scripts/phase/rehearsal.py`, `infra/scripts/phase/tests/test_rehearsal.py` (3D.1), and new `infra/scripts/phase/commit_version.py` with `infra/scripts/phase/tests/test_commit_version.py` (3D.2).
2. The smoke is retired (3D.3, Q7). Deleted: `.github/workflows/c09-commit-smoke.yml`, `infra/scripts/phase/c09_commit_smoke.py`, `infra/scripts/phase/tests/test_c09_commit_smoke.py`, `infra/scripts/tests/test_c09_commit_smoke_workflow.py`. Changed to drop it: `phase.py`, `infra/scripts/phase/tests/test_phase.py`, `infra/scripts/phase/tests/test_storage_readiness_workflow.py`, `infra/scripts/lifecycle/dispatch-state.py`, `infra/scripts/tests/test_dispatch_state.py`, `infra/scripts/lifecycle/check-offline.sh`.
3. New `infra/scripts/tests/test_log_format_variable.py` (3D.3).
4. `docs/operations/c09-commit-smoke.md`, `rehearsal.md` and `terraform.md` (one table row).
5. `infra/ephemeral/variables.tf`: only the last sentence of the description of `eventhubs_legacy_log_format_enabled` (3D.3).

Paths that must not change in any of the four: `results/`, every other `expected.yaml`, `scenario.yaml` and profile, `infra/persistent/`, `infra/ephemeral/` (but for 2.4 item 5), `infra/cluster/`, `infra/scripts/lifecycle/lifecycle.sh`, `.github/workflows/scenario-rehearsal.yml` (it already offers C09), `docs/adr/`, `docs/blueprint.md`, `AGENTS.md`, `CLAUDE.md`, and the other smoke modules.

## 3. External contracts

### 3A. `c09-run-member`

#### 3A.1 Scenario and profile

In `scenarios/C09/scenario.yaml`, `window_ms` becomes `900000`, and each of C0 and C1 under `consumer_processing.configurations` gains, after `debug`, the line `stop: {after_start_line_ms: 60000, shutdown_mode: close}`. Nothing else changes. In `scenarios/profiles/c09-consumer.yaml` the one stage becomes `{id: backlog44, offered_attempts_per_second: 44, duration_seconds: 30}`. Nothing else changes.

#### 3A.2 Loader

A C09 entry holds exactly `commit_mode`, `record_commit_statistics`, `debug` and `stop`, with `stop` in the shape that C18 has. A missing or extra key, or a value of another type, is `consumer_processing_shape`. The literals are 60000 and `close` for both configurations and the window 900000; another value is `consumer_processing_literal`, at `consumer_processing.configurations.<id>.stop.<field>` or `consumer_processing.window_ms`. The definition exposes the stop as it does for C18. The literals are constants of the reader.

#### 3A.3 Worker

The worker already supports both parts: C18's stop, and C09's commit mode. Together they must give this order for a C1 subject that is stopped while it processes a message: processed row, `Commit`, explicit commit row, stop-observed row, `Close`, stop receipt. No `Commit` or `StoreOffset` follows the stop-observed row. In C0 the order is processed row, `StoreOffset`, stop-observed row, `Close` with its callback commit rows, stop receipt. The subject's registration holds `shutdown_mode` `close`; the witness's does not. Commit-statistics rows are written until `Close` returns.

#### 3A.4 `scenarios/C09/expected.yaml` (Q1)

Hari decides this content. The implementer commits it byte for byte, with LF line endings and one final newline.

```yaml
schema_version: 1
id: C09
subject: >-
  Microsoft states that Event Hubs throttles offset commits to 2 calls per
  second per partition. It does not say over what interval, or whether the
  client gets a delay, an error or nothing. C09 asks what a consumer sees when
  it commits after every message and goes over that rate, and what happens to
  its last commit when it is stopped, with auto-commit on (C0) and off (C1).

assessment_rules:
  counted_repeats: complete_valid only
  repeats_per_configuration: 5
  replacements: 0
  evidence: >-
    The verifier consumer block of each repeat: status, counts, the stop keys
    and c09 (docs/operations/verifier-contract.md). The rules for the rate
    state, the throttle time and the last commit are those of
    docs/adr/ADR-022.md Amendment 4.
  rate: >-
    above_limit means that one member had at least 21 successful commit calls
    for one partition that started and ended within one interval of 10 s, so
    more than 2 per second. The 10 s interval is a policy value of this
    project. Microsoft names no interval.
  throttle_time: >-
    recorded means that the client's statistics held a throttle time above 0
    for the group coordinator. none_recorded means that they held none and
    that they cover the calls. unavailable means that they do not cover them.
    The client records no value of 0, so none_recorded is not a measured zero.
  last_commit: >-
    For each partition that the subject held at the stop and on which it had
    processed a message, processed_not_committed is the number of messages it
    had processed at or above its highest successfully committed offset.
  load: >-
    1320 synthetic messages at 44 per second go to partitions 0 and 16, one in
    each member's half. The workflow deletes the subject's pod 60000 ms after
    the start line, with a 30 s termination grace. The load is sized so that
    the subject still has a backlog then; not_processed_by_subject in
    c09.last_commit shows it.
  window_policy: >-
    The 900000 ms member window and the 30000 ms completion deadline are
    policy values, not measurements. The window is long enough for the load to
    drain when every commit call takes 500 ms.

configurations:
  C1:
    H1_commits_over_the_limit_are_throttled:
      question: >-
        When a consumer commits faster than 2 times per second on a partition,
        does Event Hubs throttle it in a way that the client can see?
      holds_when: >-
        All 5 repeats of C1 counted, and in each c09.client.throttle_time.state
        is recorded, or c09.client.failed holds error code 89
        (THROTTLING_QUOTA_EXCEEDED).
      contradicted_when: >-
        All 5 repeats of C1 counted, and in each c09.rate.state is above_limit,
        c09.client.throttle_time.state is none_recorded, and
        c09.client.failed does not hold error code 89.
      otherwise: inconclusive
    H3_last_explicit_commit_is_in_place:
      question: >-
        With auto-commit off, is the last message that the subject processed
        committed when it stops?
      holds_when: >-
        All 5 repeats of C1 counted, and in each processed_not_committed is 0
        for every entry of c09.last_commit.
      contradicted_when: >-
        All 5 repeats of C1 counted, and in at least one
        processed_not_committed is 1 or more for an entry of c09.last_commit.
      otherwise: inconclusive
    what_the_client_saw:
      mode: recorded_only
      value: >-
        Per repeat, c09.rate, c09.client, and for each member the time of its
        last statistics report and, per partition, its calls and the time from
        the first to the last.
    automatic_commit:
      mode: finding
      when: >-
        In at least one counted repeat of C1, callback_rows is 1 or more for a
        member.
      text: >-
        The client committed by itself although enable.auto.commit was false.
        It is reported on its own line and does not change the verdict.
    unfinished_commit_at_the_stop:
      mode: recorded_only
      value: >-
        The number of repeats that are incomplete with reason
        consumer_commit_unresolved_at_stop. It can miss some: when Event Hubs
        applied such a commit and no later commit row matches it, the repeat is
        invalid with consumer_commit_record_disagreement instead.
  C0:
    H2_close_commits_the_last_message:
      question: >-
        With auto-commit on, does Close commit the last message that the
        subject processed?
      holds_when: >-
        All 5 repeats of C0 counted, and in each processed_not_committed is 0
        for every entry of c09.last_commit.
      contradicted_when: >-
        All 5 repeats of C0 counted, and in at least one
        processed_not_committed is 1 or more for an entry of c09.last_commit.
      otherwise: inconclusive
  both:
    backlog_at_the_stop:
      mode: recorded_only
      value: >-
        Per repeat, not_processed_by_subject for every entry of
        c09.last_commit.
    commits_after_the_stop:
      mode: recorded_only
      value: subject_commit_entries_after_stop per repeat.
    committed_never_processed:
      mode: finding
      when: >-
        In at least one counted repeat, counts.committed_never_processed >= 1.
      text: >-
        A message was marked done without being processed. It is reported on
        its own line, with the partitions concerned, and does not change the
        verdict.
    processed_again:
      mode: recorded_only
      value: counts.processed_again per repeat.
    consumer_errors:
      mode: recorded_only
      value: Per repeat and member, the number and the codes of consumer errors.
    shutdown_margin:
      mode: recorded_only
      value: Per repeat, both shutdown margins against the 30 s grace.
    reassignment:
      mode: recorded_only
      value: reassignment.microseconds per repeat.

verdict:
  confirmed_when: H1, H2 and H3 each hold.
  contradicted_when: >-
    All 5 repeats of C0 and of C1 counted, and at least one of H1, H2 and H3
    is contradicted.
  no_verdict_when: >-
    Neither applies, or fewer than 5 repeats of either configuration are
    counted; the run is investigated, not published.
  smoke_run: never published as a result; it gives no verdict.
  separate_lines: >-
    Which hypotheses held is stated beside the verdict. The findings and the
    recorded-only values are published on their own lines and do not change
    the verdict.
  text_must_state:
    - The largest number of successful commits in 10 s on one partition per repeat, and that the 10 s interval is this project's choice, because Microsoft names none.
    - >-
      For how long each member committed on a partition. A limit that acts
      over a longer time, or that allows a longer burst, is not excluded.
    - >-
      When H1 is contradicted: the client committed faster than the documented
      limit, at the measured rate, got no throttling error and recorded no
      throttle time above 0, and this is not a measured zero.
    - >-
      Any failed commit, with its error code and count.
    - >-
      The OffsetCommit version that the run's logs show. With version 3 or
      later, the service returned no throttle time above 0 for the calls that
      the reports cover. With a lower version, the client could not have seen
      one. With no version, whether it could have is not known.
    - >-
      The time of each member's last statistics report, and that the throttle
      time does not cover later calls. A recorded throttle time comes from the
      group coordinator, not necessarily from a commit.
    - The median and the longest commit call. No duration counts as throttling on its own.
    - >-
      For C1, the number of successful commits in the 10 s before the stop,
      and, when it is 20 or less, that the last commit was not made while the
      subject was over the limit.
    - The load reached two partitions only, one per member, and is synthetic.
    - The Event Hubs tier and its processing units.
    - >-
      Not tested: the 1 MB internal log size; asynchronous commits, or a
      commit after every several messages; the shutdown with auto-commit on
      while over the limit; a shutdown without Close; several consumer groups
      on one partition; another Event Hubs tier.

sources:
  - https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-troubleshooting-guide
  - https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/IConsumer.cs
  - https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md
  - https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_request.c
  - https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka.h
```

Why this shape:
- H1 tests Microsoft's sentence as a client can test it. It holds only on a throttle time or an error that says so, because the ADR allows nothing else to point to throttling. A member that is held back without either gives `inconclusive`, and the run comes back to Hari.
- H1 is contradicted only when all five repeats show the measured rate and covered statistics. One failed commit with another code does not block it, but is published. Otherwise one short network fault would cost the whole run.
- H2 and H3 use the subject's own record. The verifier has already checked that record against the group offset it reads from Event Hubs (ADR-022 "Commit agreement").

#### 3A.5 Mutation qualification

This pull request changes shared mutation inputs (`src/Parchwell.Scenarios/`, the scenario and the profile) and no target. After the cold review clears it, the implementer runs A3. WHEN it reports only shared inputs, THEN the implementer runs `c5_runtime.py renew` with the basis `C09 run definition (issue 1066, items/1066/plan-c09-run.md): shared inputs only; no verifier target changes.` and commits what it writes. WHEN it reports a target re-measurement, THEN the implementer stops (section 13).

### 3B. `c09-run-workflow`

#### 3B.1 `.github/workflows/scenario.yml`

The trigger does not change. The `scenario` options gain `- C09` directly after `- K03-heap-limit`, and so does the list in `check-offline.sh`. Each expression that names C18 as a scenario with phases C0 and C1 also names C09: the `PARCHWELL_PHASE` expressions (lines 92 and 558), the artifact names of job `probe` (lines 241, 251 and 268, `c09-C0`) and of job `full-C3` (lines 736, 746 and 763, `c09-C1`), the exclusion of line 315 and the case pattern of line 593. No step is added.

#### 3B.2 Commands and chart

- `phase.py`: `SCENARIOS["C09"]` becomes `{"C0": "C0", "C1": "C1"}`. C09 joins the two lists that give a verify Job the subject's process end and pod UID (lines 829 and 852).
- `consumer_repeat.py`: C09 joins `STOP_SCENARIOS`, with 60 s in `STOP_AFTER_START_LINE_SECONDS`. The stop, the watch, the streamed log and `pod-stop.json` are C18's, with dialect `c18_pod_stop`.
- Chart: C09 joins the scenario list of the verify block that writes `Verifier__ConsumerSubjectProcessEndUtc` and `Verifier__ConsumerSubjectPodUid` (`jobs.yaml` line 197) and the matching schema rule (`values.schema.json` line 1314). No other Job changes.
- Pod logs are uploaded as for every scenario. The `feature` lines in them name the namespace host (Q3).

#### 3B.3 Budget and archive

- `worst_case_seconds("C09")` is 5097. `budget("C09")` is `(9100, 5100)` for both phases (Q4): today's reserve, and that reserve plus four repeats of 1000 s.
- `archive.py` admits C09 with phases C0 and C1, run prefix `c09` and stop dialect `c18_pod_stop`, in `CONSUMER_SCENARIOS`, `STOP_SCENARIOS`, `POD_STOP_DIALECTS` and `manifest_run`. `archive_pack.py` line 40 gains C09.

#### 3B.4 Rehearsal until pull request 4

`Rehearsal.phases("C09")` returns `["C1"]`, so `Rehearsal C09` keeps rehearsing the smoke once. Pull request 4 removes this.

### 3C. `c09-run-verifier`

#### 3C.1 Admission

- C09 with C0 or C1 is admitted wherever C18 is: `IsConsumerScenario`, `IsStopScenario`, the plan source, `PhaseWireCodec` line 350, and the two messages of `VerifierHostOptionsValidator.cs` that list scenarios. Its plan is C18's: the shutdown mode, one subject instance, no window, no kill count.
- A C09 record now admits a `stop_observed` row, a stop receipt, and `shutdown_mode` in the subject's registration, by the rules that C18 has. This replaces the records plan's rule that a C09 record with a stop receipt is invalid. The rows of that plan's 3.1 and 3.2 stay as it sets them.
- The expected settings come from the packaged scenario file, for every member (`EveryMemberSettings`): `enable.auto.commit` `false` in C1, `true` in C0, and `debug` `feature` in both.

#### 3C.2 Validity and incomplete reasons

- `consumer_explicit_commit_record_invalid`: by the ADR's "Invalid run", for either member. The rows looked at are the member's processed, explicit commit and stop-observed rows, in row order. "That message's partition and its offset plus 1" is compared with the row's submitted topic, partition and offset.
- **Unfinished commit.** A C1 subject has one WHEN all of these hold: its last row is a processed row; it has no stop-observed row, kill intent, completion receipt or stop receipt; and the pod UID that the workflow gave to the verify run is the one it registered. THEN its ending is valid, and the repeat is incomplete with `consumer_commit_unresolved_at_stop`. In every other case the present stop rules apply.
- `consumer_commit_rate_not_reached` and `consumer_last_commit_unavailable`: by the ADR's "Commit rate" and "Last commit". The first applies to C1 only.
- One reason is given, by the ADR's "Order of incomplete reasons". The order among the reasons that exist today does not change.

#### 3C.3 Block key `c09`

A C09 block has C18's keys, and `c09` after every other key WHEN its status is `complete_valid`, or WHEN it is a C1 block that is incomplete with `consumer_commit_frontier_short`, `consumer_completion_deadline` or `consumer_commit_rate_not_reached`. The first two follow the ADR's "Slow commits". The third is this plan's addition, so that a run that misses the rate shows by how much. Every other block has no `c09` key.

```
"c09": {
  "rate": null | {"state": "above_limit"|"demand_above_limit"|"not_reached", "max_successful_in_10_s": int},
  "client": null | {
    "failed": [{"error_code": int, "count": int}, ...],
    "duration_microseconds_median": int|null, "duration_microseconds_max": int|null,
    "throttle_time": {"state": "recorded"|"none_recorded"|"unavailable", "max_ms": int|null}},
  "members": {"subject": <member>, "witness": <member>},
  "last_commit": [{"partition": int, "highest_processed_offset": int, "highest_committed_offset": int|null,
                   "processed_not_committed": int, "not_processed_by_subject": int, "last_commit_microseconds": int|null, "successful_in_last_10_s": int|null}, ...]
}
<member> = {"explicit_rows": int, "callback_rows": int, "consumer_error_codes": [int, ...],
            "partitions": [{"partition": int, "calls": int, "successful": int, "max_successful_in_10_s": int, "span_microseconds": int}, ...],
            "statistics": {"rows": int, "last_report_time": int|null, "offset_commit_requests_max": int|null}}
```

- `rate` and `client` are null in C0 and objects in C1.
- `rate.state` follows the ADR's "Commit rate". An interval of 10 s includes both of its ends. The time outside commit calls leaves out every commit call of the member in it, for any partition.
- `rate.max_successful_in_10_s` is the largest of the members' partition values, and 0 without a call.
- `client.failed` counts failed explicit calls of both members, by code, ascending. A call that raised a partition error counts under the first nonzero code of its entries, because its own code is 0.
- The two durations are over every explicit call of both members. A median of an even count is the mean of the two middle values, rounded down.
- `throttle_time` follows the ADR's "What the client saw" and "Commit-statistics rows". `max_ms` is a positive integer when `state` is `recorded`, and null otherwise.
- `span_microseconds` runs from the start of the first call for the partition to the end of the last. `partitions` is ascending and empty in C0. `consumer_error_codes` is distinct, ascending and at most 64 long.
- `last_commit` has one entry for each partition of the ADR's "Last commit", ascending. A committed offset is the largest one in the subject's successful commit entries, those of `Close` included. When there is none it is null, and `processed_not_committed` counts every processed message. `not_processed_by_subject` is the number of offsets in the partition's run window above the subject's highest processed offset. The last two fields are null in C0. `successful_in_last_10_s` counts calls that started and ended in the 10 s that end at the stop-observed time, so the commit of the message in progress, which ends later, is not counted.

#### 3C.4 The judge

`ConsumerPhaseEvidence` requires `c09` exactly where 3C.3 sets it and refuses it elsewhere, and refuses the four new reasons in another scenario's block. It checks the shape above, closed at every level, and that: `rate` and `client` are null together, in C0 only; `max_ms` is positive exactly when `state` is `recorded`; in a `complete_valid` C1 block the state is not `not_reached` and `last_commit` is not empty; `rate.max_successful_in_10_s` equals the largest partition value; `successful` is at most `calls`; the lists are ascending without repeats. The projection writes `c09` last. Every other scenario's block and projection bytes are unchanged. The new names are declared after `K04Names`, so every byte of the file before that line stays as it is.

#### 3C.5 Contract text

In `docs/operations/verifier-contract.md`, the section `## C09 consumer records` of the records plan becomes `## C09 consumer verify`. Its opening text, that a C09 repeat is not judged yet, goes. It gains 3C.1 to 3C.4. C09 is also named wherever the document lists the stop scenarios.

#### 3C.6 Mutation route (Q6)

The route is the one that `items/1024/plan-k03-heap-limit-run.md` 4.8 (at `1b452da2ed7e90b43838e6bd5021173197266f34`) last used, with the new target handled as `items/1023/plan-k04-run.md` 3C.6 (at `5952237b6e7eb8ff89869ee4e27540baab8e709c`) did:
- `TARGETS` gains `"consumer-c09": ("VerifyRun/Consumer/Judgement/C09Judgement.cs", 1)` at its end. The workflow's matrix and the Stryker `mutate` list gain it at their ends. The shard count goes from 79 to 80, and each count in documentation and tests follows. `PRIMARY_CUTS` does not change.
- Every rule of 3C.2 and 3C.3 that judges C09 stays in `C09Judgement.cs`. `ConsumerJudgement.cs` gets only the calls to it.
- A rule C09 (`C09_S`, `C09_RECEIPTS`, `C09_SHARED_PINS`, `C09_LIMIT_SECONDS` 4500, and `C09_TARGET_PATHS`, the K03H targets and `C09Judgement.cs`) has the K03H rule's checks. At a head that descends from `C09_S` it replaces every earlier rule of this form.
- The sizing rows are the 20 shards of `K03H_RECEIPTS` and `consumer-c09`, 21 in all. The typed cohorts of `ConsumerPhaseEvidence.cs` get new pins as in the K04 pull request.
- **Order.** Only one rule of this form can apply to a head. WHEN another verifier pull request, such as one of H02, is at or past its own S and not merged, THEN `c09-run-verifier` waits for it, and its rows become that rule's shards and `consumer-c09`. The control session orders them.
- **An exception to a stop rule.** docs/agents/factory-scenarios.md "Cohort source pins" stops the step when a `test_c5_*.py` test fails at S. At `C09_S` some tests must fail, because the measurement does not exist yet. Sizing run 1 may start WHEN every failing test is in a rule class of this form or in `PerTestSingleWorkflowTests` and reports that stale or missing measurement. Any other failure stops the step.

### 3D. `c09-run-rehearsal`

#### 3D.1 The scenario rehearsal

`Rehearsal C09` runs repeat 1 of C0 and of C1 through `ConsumerRepeats.repeat`, with the emulated stop that C02 uses. A configuration is `counted` WHEN both verifier statuses are `complete_valid`, as for every scenario, and:
- `subject_commit_entries_after_stop` is at least 1 in C0 and 0 in C1;
- in C1, `rate.state` is `above_limit` and `throttle_time.state` is not `unavailable`;
- in C1, the partitions on which the two members committed include 0 and 16, and the subject's list has one entry;
- 3D.2 gives a version for both members.

`rehearse_commit_smoke` and the rule of 3B.4 are removed. In `test_h1_no_smoke_path_remains` the list is compared with `[]` again, and `phases('C09')` is `['C0', 'C1']`. `docs/operations/rehearsal.md` says what this rehearsal cannot show: the commit limit, a throttle time, any Event Hubs answer or version, and commit times over the private endpoints. It is never evidence about C09.

#### 3D.2 The OffsetCommit version

`infra/scripts/phase/commit_version.py` takes over the smoke module's version read unchanged (smoke plan 3B.4). `python3 infra/scripts/phase/commit_version.py <directory>` reads every member Job's `*.log` files under a downloaded `c09-*-pods` artifact. It prints one JSON object: Job name to `{"broker_min", "broker_max", "used"}` or null. It prints no log line and no host name. The verdict session runs it on the run's artifacts.

#### 3D.3 The smoke is retired, the log format switch stays (Q7)

The files of 2.4 item 2 go, and so do the three `-c09-commit-smoke` commands and the entries in the pinned lists. `docs/operations/c09-commit-smoke.md` stays as the record of run 52369573744. It says that the code was removed, and names the last commit that holds it.

The Terraform variable `eventhubs_legacy_log_format_enabled` and its test stay, with default `false`. The smoke plan's section 11 would have removed them. But H02 now goes ahead with that format ([control action 8165644982](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8165644982)), so removing the switch would only be undone. The last sentence of the variable's description, "Only the C09 commit smoke sets it.", becomes "Only a workflow that an approved plan names may set it." `test_log_format_variable.py` keeps criterion 6 checked: no file in `.github/workflows/` names the variable. WHEN an approved H02 plan has added a workflow that sets it, THEN the test names that workflow as the only one.

## 4. Requirements

- M1. WHEN C09 loads THEN it has window 900000, deadline 30000, the stop of 3A.1 in both configurations, and the profile of 3A.1. WHEN an entry differs THEN the load fails as 3A.2 sets.
- M2. WHEN the profile is generated THEN 660 messages go to partition 0 and 660 to 16, and all are due within 30 s.
- M3. WHEN a C09 subject is stopped THEN the order of 3A.3 holds in each configuration.
- M4. `expected.yaml` equals the block of 3A.4.
- W1. WHEN `scenario.yml` is read THEN it differs from the base only as 3B.1 lists.
- W2. WHEN a C09 repeat runs THEN its commands are those of a C18 repeat, and its verify Job carries the two stop values.
- W3. The budget, the archive lists and the rehearsal phases follow 3B.3 and 3B.4.
- V1. Options, plan source, codec, reader and packaging admit C09 as 3C.1 sets.
- V2. WHEN explicit rows break the ADR's order, or a C0 member has one, THEN the repeat is invalid with `consumer_explicit_commit_record_invalid`.
- V3. WHEN a subject has an unfinished commit THEN 3C.2 holds.
- V4. The rate, the published maximum, the throttle time and its coverage follow 3C.3.
- V5. The last commit follows 3C.3.
- V6. WHEN more than one incomplete reason applies THEN the ADR's order decides, and an invalid condition comes first.
- V7. The `c09` key is present and shaped as 3C.3 and 3C.4 set. Every other scenario is unchanged.
- V8. The mutation route follows 3C.6, and A3 reports `qualified`.
- H1. The rehearsal follows 3D.1 and 3D.2.
- H2. No smoke path, command or workflow of C09 remains, no workflow sets the log format variable, and every other rehearsal is unchanged.

## 5. Invariants and safety rules

- No pull request dispatches a workflow, touches Azure or holds a credential (AGENTS.md hard safety rules 2 and 3). `scenario.yml` keeps `workflow_dispatch` as its only trigger, and the two-configuration limit stays.
- No role, network or private endpoint change, and no Terraform change but one description text (3D.3). Every run applies the `Dedicated` log format.
- No baseline Kafka setting changes.
- One ephemeral environment at a time, with the always-run destroy and stop.
- `expected.yaml` is C09's first and is added under this plan's approval (AGENTS.md "Code Review Rules", first bullet's exception).
- The verifier never turns a missing value into 0.
- Standing fixture rule. When an existing test's fixture is rejected by a check this plan adds or tightens, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. A test that pins a list, count, window, profile or file hash this plan changes takes the new value and nothing else. The one removal is the smoke's own tests (3D.3), and the notes list each with the test that covers its rule now. The implementation notes list each change with the check that forces it, and the cold review and Codex review check each ([#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2).

## 6. Test map

`c09-run-member`:
- M1 (`C09ConsumerProcessingDefinitionTests`): the committed files load with the values above. Refused with `consumer_processing_shape`: no `stop`; a `stop` without `shutdown_mode`; an extra key in `stop`. Refused with `consumer_processing_literal`: `after_start_line_ms` 59999, `shutdown_mode` `dispose` in C0 and in C1, `window_ms` 480000.
- M2 (`TargetPartitionTests`): 660 and 660; the first message for partition 0 is due at 454545 microseconds and for 16 at 0; the last of all is due at 29977272.
- M3 (`C09StopTests`, fake consumer, test clock): a C1 subject gets the stop 50 ms into the 100 ms delay of partition 0, offset 41, and the commit takes 700 ms. The calls and rows are processed 41, `Commit`, explicit row with submitted offset 42, stop-observed row with the time of the stop request, `Close`, receipt with mode `close` and outcome `ok`; exactly one `Commit` and no `StoreOffset`. In C0 the same stop gives one `StoreOffset`, no `Commit`, and a callback row that `Close` raises comes after the stop-observed row. A C1 stop between messages gives no further `Commit`. A statistics callback during `Close` gives a row, and one after it gives none.
- M4: A2.

`c09-run-workflow`, with stub commands and a fake clock:
- W1: a structural comparison of the workflow with its base version after 3B.1's changes, and its pinned hash.
- W2: a C09 repeat issues the command sequence of a C18 repeat with the names changed, and deletes the pod 60 s after the start line returned. The constant equals the scenario file's value. The verify render has both stop values; it fails when `pod-stop.json` is missing. The schema refuses a C09 verify without them, and a C09 `consumer-subject` with them.
- W3: `worst_case_seconds("C09") == 5097`; `budget("C09") == budget("C09", "C1") == (9100, 5100)`; C18 stays `(7200, 5100)`; the archive accepts C09 C0 and C1 with prefix `c09`, refuses C2, archives a subject with a stop receipt and with `commit_statistics` rows without a gap, and refuses dialect `c06_pod_stop`; `phases("C09") == ["C1"]`. The Helm render test covers C09's verify mode.

`c09-run-verifier` (`C09JudgementTests` unless named). Calls are for one member and partition 0 unless stated, start at T, and last 10 ms unless stated. "Step" is start to start. The states below are the smoke module's for the same input (by script).
- V1: the options accept C09 with C0 and C1 and refuse C2. The plan source gives both members `enable.auto.commit` `false` in C1 and `true` in C0, `debug` `feature`, and shutdown mode `close`. `C09ArtifactCodecTests`: a record with a stop-observed row and its receipt is valid. The records plan's case "a C09 record with a `stop-receipt.json` is invalid" changes to this, because its rule was temporary (its 3.3).
- V2, invalid, one case each: a processed row followed by another processed row; by an explicit row for offset plus 2; for another partition; two explicit rows after one processed row; an explicit row first in the record; an end 100 ns before its start; a processed row directly before the stop-observed row; the witness's last processed row without a commit row; an explicit row in C0. Valid: an end equal to its start; a `commit_statistics` row or a callback row between a processed row and its commit row.
- V3: a C1 subject whose last row is a processed row, with matching pod UIDs, gives `consumer_commit_unresolved_at_stop`. With another pod UID, or with a kill intent, it is `consumer_stop_invalid`. In C0 the same record is `consumer_stop_invalid`. When the group offset also disagrees with the commit rows, it is invalid with `consumer_commit_record_disagreement`.
- V4, rate:
  - 20 calls at 499.5 ms steps and one from 9990000 to 10000000 microseconds: `above_limit`. The last call 1 microsecond later: `demand_above_limit`.
  - 21 calls at 610 ms steps: `not_reached`. The same with a 500 ms call for partition 16 in each of 5 gaps: `demand_above_limit`. This is the subtraction that the smoke's review found untested.
  - 20 calls at 50 ms steps: `not_reached`. 21 at 50 ms steps with the eighth failed: `demand_above_limit`. 21 split over two members, or over two partitions: `not_reached`. 21 calls of 500 ms at 600 ms steps: `demand_above_limit`.
  - 30 calls at 500 ms steps give a maximum of 20.
- V4, throttle time. The set is 21 calls whose last one ends 2.000000 s after T, where T is a whole second:
  - a report at T + 2 with maximum 0 and count 0: `none_recorded`, `max_ms` null. The last call 1 microsecond later: `unavailable`.
  - 200 calls at 100 ms steps and one report at T + 3: `none_recorded`, because one set is enough.
  - both members with sets and only one covered: `unavailable`. The other member with 3 calls and no report: `none_recorded`.
  - the covering row with nulls: `unavailable`.
  - a report of 120 ms at T - 9 from the member without a set: `recorded`, 120.
- V4, client: failures with codes 16, 25, 16 give `[{16, 2}, {25, 1}]`; a partition exception whose entry has code 25 counts as 25. Durations 5, 6, 7 and 100 ms give median 6500 and maximum 100000 microseconds.
- V5, with the subject holding 0 to 15 at the stop:
  - processed 100 to 104 on partition 0 and commits up to 105 give 104, 105 and 0. Commits up to 103 only give 104, 103 and 2. No successful commit gives 104, null and 5. In C0 a callback entry 105 after the stop-observed row counts, and gives 0.
  - a run window of 100 to 150 (end excluded) and a highest processed offset of 104 give `not_processed_by_subject` 45; a highest of 149 gives 0.
  - a partition that was revoked before the stop has no entry. When it is the only one with a processed message, the reason is `consumer_last_commit_unavailable`.
  - a call that starts exactly 10 s before the stop and one that ends exactly at it count for `successful_in_last_10_s`. One that starts 1 microsecond earlier, and the last commit that ends 700 ms after the stop, do not. `last_commit_microseconds` is that last call's duration.
- V6: rate not reached together with a short frontier gives `consumer_commit_frontier_short`. Rate not reached with no last commit gives `consumer_commit_rate_not_reached`. A subject that processed nothing gives `consumer_stop_before_processing`. An unfinished commit with a short frontier gives `consumer_commit_unresolved_at_stop`.
- V7 (`ConsumerPhaseJudgeTests`): a C1 block of each kind that 3C.3 lists is accepted. Refused, one case each: `c09` missing from a complete block, and from a C1 block with each of the three reasons that 3C.3 lists; present in a C1 block with `consumer_commit_unresolved_at_stop`, in an incomplete C0 block and in a C18 block; an extra key at each level; `rate` null in C1; `client` present in C0; `recorded` with `max_ms` null or 0; `none_recorded` with 5; a complete block with `not_reached` or an empty `last_commit`; `max_successful_in_10_s` that differs from the largest partition value; unordered partitions; each new reason in a C18 block. The projection writes `c09` last. The existing blocks of every other scenario pass unchanged.
- V8: the C09 rule's tests mirror the K03H rule's: a receipt of 4500.0 s passes and 4500.001 s fails; one changed byte in a pinned file fails; a record that names `K03H_S` fails at a head that descends from `C09_S`.

`c09-run-rehearsal`:
- H1: scripted hosts that meet 3D.1 in both configurations are `counted`. `not_counted`, one case each: C0 without a commit after the stop; C1 with one; `demand_above_limit`; `unavailable`; both members on partition 0 only; a missing version. `test_commit_version.py`: the smoke's version cases move here unchanged; a directory with two member Jobs gives both names, and the output does not hold `servicebus`.
- H2: `test_h1_no_smoke_path_remains` as 3D.1 sets; `WORKFLOWS` does not hold `c09-commit-smoke.yml`; `git grep -n 'c09_commit_smoke\|rehearse_commit_smoke'` over `infra`, `charts` and `.github` finds nothing; `test_log_format_variable.py` passes, and fails for a workflow text that sets the variable.

## 7. Deployment assumptions

Live facts, each read for this plan:
- The smoke's figures (1b): fresh connections, under load, run 52369573744, 2026-12-28.
- The offsets of the timeline: container times in `pods.json` of runs 51993562432 and 46239450604, and the delete times in `pod-stop.json` of the second.
- The stop works on our cluster, and `Close` committed the final offsets there: `results/C18/2026-11-29.md`, five repeats, under load.
- The published pod files already hold the namespace name: it is an environment value in `pods.json` of all 50 member, start-line, load generator and verify Jobs of run 51993562432, and one member's log there holds the full host name (artifacts 17933335993 and 17937268686).

Assumptions that no test covers and no read shows, for Hari to accept by name (Q5):
- D1. Partitions 0 and 16 go to different members in all ten repeats. Evidence: both smoke trials, on fresh connections and under load, and the split 0 to 15 and 16 to 31 in `results/C06/2026-12-03.md` lines 86 and 95. If the witness held both, the repeat would be incomplete with `consumer_stop_before_processing`, and the run would give no verdict.
- D2. Commits stay about as fast as in the smoke. If a commit took much longer than 500 ms, the load might not drain; if one outlasted the 30 s grace, the repeat would end with `consumer_commit_unresolved_at_stop`. Either gives no verdict, but it is what C09 looks for, so it would come back to Hari as a finding. In repeat 1 it would also stop repeats 2 to 5 of that configuration (docs/operations/consumer-workflow.md, "Fail-fast"), so the count of unfinished commits covers only the repeats that ran. Evidence: 2400 smoke commits under load, the longest 103.767 ms.
- D3. No commit that Event Hubs applied loses its answer. One such commit can make a repeat invalid (ADR "Consequences"). Evidence: none in the smoke's 2400 commits, under load.
- D4. The client's version lines are inside the first 1 MiB of each member's log, also when the subject's log is streamed. Evidence: all four smoke members showed the version, through the normal log read. If they are missing, the result says that the version is not known. The verdict does not change.
- D5. The load generator delivers 44 messages per second to two partitions, so all messages arrive before the stop. Evidence: the smoke's 20 per second, under load, ended about 64 s after it started. If it were slower, the backlog of at least 148 messages in C1 and 50 in C0 (1c) could be smaller. The result would show that, and the last commit would still be judged.

## 8. Acceptance commands

- A1 (each pull request): `./scripts/verify-dotnet.sh --tier fast` (1, 3); `python3 -m unittest discover -s infra/scripts/phase/tests -p 'test_*.py'` and `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'` (all); `bash charts/parchwell/tests/check.sh` (2); `bash infra/scripts/lifecycle/check-offline.sh` (2, 4); `npm run check:docs` (all). Evidence: exit 0 and the test counts.
- A2 (1): `sha256sum scenarios/C09/expected.yaml` equals the hash of the block of 3A.4, taken by script from this file at the approved commit, with any change that the approval adopts.
- A3 (1, 3): `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, in a clone with full history. Evidence: `qualified`.
- A4 (3): `python3 -B scripts/run-mutation-tests.py --start-dir tests/Parchwell.Verifier.Tests/Mutation --pattern 'test_c5_*.py'` on a clean full-history checkout. Evidence: exit 0 at the final head.
- A5 (4): `PARCHWELL_SCENARIO=C09 python3 infra/scripts/phase/phase.py rehearse` on a host with Docker. Evidence: both configurations `counted`. Without Docker the hosted rehearsal is the evidence, and the notes say so.
- A6: the required checks of each pull request on its final head.

## 9. The runs (Q6)

Each is on `main`, dispatched by the control session of #1061 and recorded in a `## Control action` with its link.

| | Run | When | Cap | Exhaustion action |
|---|---|---|---|---|
| 1 | `verifier-c5-sizing.yml` with `source_sha` `C09_S`. No Azure | After the `c09-run-verifier` implementer hands off at `C09_S` | 2; the second only after a commit fixed the first one's failure | push -wip and hand off to the next session |
| 2 | `verifier-c5-mutation.yml`, `suite: fast`. No Azure | After `c09-run-verifier` merges | 1; failed jobs re-run at most four times, for lost shards only | open a fix issue and hand off to Hari; no run 4 |
| 3 | `scenario-rehearsal.yml`, `scenario` `C09`. No Azure | After all four merge and run 2 passed | 2 | push -wip and hand off to the next session; no code is in progress then, so it is the handoff alone |
| 4 | `scenario.yml`, `scenario` `C09`, every other input at its default. Uses `parchwell-scenarios` | On the commit of a passing run 3, while no other dispatch uses the ephemeral environment | 1 | no second dispatch; hand off to Hari with the evidence |
| 5 | `verifier-c5-mutation.yml`, `suite: full`, then `c5_equivalence.py prove`. No Azure | Before the verdict pull request | 1 | hand off to Hari; no publication |

A passing run of the same workflow and suite that other work makes on a later commit serves as run 2 or 5 when it covers these changes. A full `verifier-c5-mutation.yml` run is needed, not a scoped one, because pull request 3 changes a `.csproj` file and that workflow.

Run 4 takes about 4 h (estimate, 2026-12-28, by script: the job times of C18's run 46239450604 with its 360 s window replaced by 900 s). No cost in money is given, because none was measured.

## 9a. Plan-check answers

- (a) Effort that scales with an unknown number: the mutants of the new target and of the two changed ones, bounded by runs 1, 2 and 5 and the 4500 s receipt limit; the fixture changes, bounded by section 2's files. The newest receipts of the shards measured again are 100.567 to 2442.344 s (`c5-runtime-qualification.json`).
- (b) Stricter or broader than the authority.
  - Stricter: H1 is contradicted only when all five C1 repeats show it.
  - Added: `span_microseconds`, `consumer_error_codes`, `not_processed_by_subject`, and the `c09` key for `consumer_commit_rate_not_reached`. They show more and judge nothing.
  - Longer than the issue's estimate: 4 h against 2 to 2.5 h (Q2). That estimate is in the issue's "Why", which is context.
  - Different from the smoke plan's section 11: the log format variable stays (3D.3, Q7).
  - The ADR allows the state `demand_above_limit` in a counted repeat. This plan counts it too, but H1 is then `inconclusive`.
- (c) Tests that depend on something neither on `main` nor in the pull requests: the record reader of `c09-verifier-records`, which section 1 makes a prerequisite and pull request 3 tests against. The rate and coverage cases were run against the smoke module on `main` (by script).
- (d) Routes, read at the base commit:
  1. `.NET verification` (`.github/workflows/dotnet-verification.yml`): the suites, whose pinned lists section 2 updates. The build-file, verifier-test, wider-test and mutation-input gates send a finding to Hari (`scripts/gate-route.py` lines 1 to 30), and he merges each pull request. The mutation qualification, by 3A.5 and 3C.6. A deleted test of 2.4 is such a finding.
  2. `infra/scripts/lifecycle/check-offline.sh`: line 87 refuses the new option until 2.2 changes it. Lines 58, 166 and 169 name the smoke workflow until 2.4 removes it.
  3. The rehearsal gate: `REHEARSAL_GATED` holds C09 (`phase.py` line 1948), and `scenario.yml` runs `require-rehearsal`.
  4. `scenario-rehearsal.yml` line 24 offers C09, with a 360 min job. Two repeats of 900 s fit.
  5. `rehearsal.py`: routes C09 to the smoke today; changed by 3B.4 and 3D.1.
  6. The scenario run: `SCENARIOS` holds only C1 for C09 (`phase.py` line 43), and the stop lists, chart, archive, verifier and judge do not admit it. Changed by 3B and 3C. The jobs have 360 min. A phase budget of 9100 s is about 152 min.
  7. The window bound: at most 1620000 ms (docs/operations/consumer-workflow.md "Bounds for the scenario data").
  8. `verifier-c5-sizing.yml` and `c5_runtime.py`: reject pull request 3 until the C09 rule exists (3C.6).
  9. Mutation acceptance (docs/agents/factory-scenarios.md "Evidence pack"): runs 2 and 5.
  10. `dispatch-state.py`: lists `scenario.yml`; 2.4 removes the smoke workflow.
  11. `scripts/azure-trigger-gate.py`: accepts, because no trigger changes.
  12. The `parchwell-scenarios` environment: `main` only (docs/adr/ADR-023.md).
- (e) Inputs of each check. (1) Reader constants, with the item chosen by the requested ID. (2) The configuration of the verify run and the pod UID that the workflow read from Kubernetes, not from the record. (3) The verify run's configuration chooses whether explicit rows must exist; the rule then compares rows of the record with each other, which is what it judges. (4) Constants of the ADR (21 calls, 10 s), and the partitions the subject held by its own events. A false partition event cannot make a wrong commit look right, because the group offset read from Event Hubs is compared with the commit rows first. (5) The scenario and configuration of the judged phase, and constants. Two parts are derived from the block. The largest partition value only checks that the block agrees with itself; V7 shows that a wrong value is refused. Whether an incomplete C1 block must hold `c09` follows from its `status` and `reasons`. This cannot let a wrongly formed block count: a `complete_valid` block always needs `c09`, an incomplete block is never counted, and V7 shows that a block whose reason and `c09` key do not match is refused. (6) Constants of the rehearsal. (7) `C09_S`, receipts checked against GitHub's digests, and pinned hashes.
- (f) none. No file listed under `reads` in docs/engineering/startup-budgets.md loses rule text.

## 10. Sources

Read on 2026-12-28 with `curl`:
- S1: Microsoft, [Kafka troubleshooting guide](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-troubleshooting-guide), "Limits": "Offset commits are throttled to 2 calls/second per partition with a maximum internal log size of 1 MB". "Server Busy exception" describes `throttle_time_ms` for produce and fetch responses only.
- S2: librdkafka v2.16.0, [src/rdkafka_request.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_request.c) lines 1713 and 1714 (throttle time from OffsetCommit version 3) and 1818 and 1819 (versions 0 to 9); [src/rdkafka.h](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka.h) line 623 (`RD_KAFKA_RESP_ERR_THROTTLING_QUOTA_EXCEEDED = 89`).
- S3: Confluent.Kafka v2.16.0, [IConsumer.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/IConsumer.cs) lines 670 to 689: `Close` "Commits offsets (if auto commit is enabled)".
- Cited through the ADR, not read again: its facts S2, S50, S52, S72 and S73.
- Run, job and artifact records through `gh api`, as named in 1a, 1b and 7.

## 11. Open questions for Hari

1. **The expected outcome and the verdict word** (3A.4). Recommended: approve as written. If the run repeats the smoke, the verdict is `contradicted`. The sentence says that commits are throttled to 2 calls per second per partition, and the client would commit four times as fast without any sign of it.
   - The strongest objection: Microsoft names no interval, so a limit over a longer time could still exist, and the subject's 60 s and the witness's 77 s or more (1c) would not show it. The text says this, but a reader may see only the word.
   - The alternative is `undocumented` for that outcome, because Microsoft does not say what the client sees. It is safer, but it hides that the stated rate was not enforced on the client during the run.
2. **The load and the window** (1c). Recommended: 44 messages per second for 30 s, and 900 s. The cost is about 4 h of environment time. The alternative is the smoke's 480 s window, at about 2.8 h. It breaks the ADR's rule that the load must drain at 500 ms per commit, so it needs an ADR change. The smoke's commits took about 6 ms, so that slow case is unlikely.
3. **The host name in published pod logs.** Recommended: publish the logs as for every scenario. The `feature` lines name the Event Hubs namespace. Every published scenario run already shows that name (section 7), and the namespace is destroyed after the run. The alternative is to mask it in the logs, which changes the log collection of every scenario.
4. **The C09 budget.** Recommended: a repeat reserve of 5100 s and a phase budget of 9100 s. The default 7200 s would not let the fourth and fifth repeats start. Policy values, not measurements.
5. **Risks D1 to D5** (section 7). Recommended: accept each by name, for this run only. D1 and D3 are the ones that could cost a run without a verdict.
6. **The runs and the mutation route** (section 9, 3C.6). Recommended: approve the five runs with their caps, 21 sizing shards, and the exception to "Cohort source pins" for sizing run 1, as you did for the K03 heap-limit plan. Run 4 is the one Azure run. Any further run needs a new decision.
7. **Retiring the smoke but keeping the log format switch** (3D.3). Recommended: yes. H02 needs the switch. It stays off by default, and a test fails when a workflow turns it on without a plan.

## 12. Deferred work

| Item | On the verdict path? | Responsible step | Why deferral is permitted | Completion evidence | Gate it blocks |
|---|---|---|---|---|---|
| Runs 1 to 5 of section 9 | Yes | The control session of #1061, within the caps | Each is possible only after the merge, or the handoff at `C09_S`, that section 9 names | The run links in control actions | Run 2 blocks run 4; run 5 blocks publication |
| The verdict pull request: the report and JSON in `results/C09/` and the C09 row of `README.md` | Yes | A `plan-pr` session on #1066 after run 4 | It needs run 4's evidence | Hari's merge | Publication, and the close of #1066 |
| A longer time over the limit | No | Hari, if he wants it (Q1) | The ADR's drain rule caps the load (1c) | None | None |

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it would need to change a contract of section 3, a requirement, a literal test value or the scope. It also stops when `c09-verifier-records` has not merged; when A3 reports a target re-measurement on pull request 1; when `worst_case_seconds("C09")` is not 5097; when a sizing receipt is above 4500 s or a new cut is needed; when a rehearsal of A5 does not count for a reason other than a fault in the pull request; and when a fixture change is needed that section 5's rule does not cover.

## 14. Size estimate

Estimates, 2026-12-28, by comparison with the four K04 run pull requests (#1038, #1039, #1044 and #1046); not measured:
- `c09-run-member`: about 12 files, 500 to 700 changed lines.
- `c09-run-workflow`: about 20 files, 400 to 600 changed lines.
- `c09-run-verifier`: about 32 files, 1800 to 2300 changed lines, without the generated qualification records.
- `c09-run-rehearsal`: about 18 files, mostly deletions: 400 added and 1500 removed.

## Reading list

Also read `items/1066/c09-run-estimates.py` at this plan's own commit. The block cannot name it, because the file is not on `main` at the base commit.

```reading-list
base 746687b4e9afeb48d300496a02858a66859d5152
change scenarios/C09/scenario.yaml
change scenarios/C09/expected.yaml
change scenarios/profiles/c09-consumer.yaml
change src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs
change tests/Parchwell.Scenarios.Tests/C09ConsumerProcessingDefinitionTests.cs
change tests/Parchwell.LoadGen.Tests/Workload/TargetPartitionTests.cs
change tests/Parchwell.Enrichment.Tests/ConsumerProcessing/C09ExplicitCommitTests.cs
change tests/Parchwell.Enrichment.Tests/ConsumerProcessing/C09StopTests.cs
change docs/operations/scenario-contract.md
change docs/operations/c09-commit-smoke.md
change tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
change .github/workflows/scenario.yml
change infra/scripts/lifecycle/check-offline.sh
change infra/scripts/phase/phase.py
change infra/scripts/phase/consumer_repeat.py
change infra/scripts/phase/archive.py
change infra/scripts/phase/archive_pack.py
change infra/scripts/phase/rehearsal.py
change charts/parchwell/templates/jobs.yaml
change charts/parchwell/values.schema.json
change charts/parchwell/tests/test_consumer_chart.py
change docs/operations/consumer-workflow.md
change docs/operations/chart-contract.md
change docs/operations/archive-smoke.md
change docs/operations/rehearsal.md
change infra/scripts/phase/tests/test_workflow.py
change infra/scripts/phase/tests/test_consumer_repeat.py
change infra/scripts/phase/tests/test_archive_consumer.py
change infra/scripts/phase/tests/test_archive_config.py
change infra/scripts/phase/tests/test_archive_pack.py
change src/Parchwell.Verifier/Common/Consumer/ConsumerVerificationPlan.cs
change src/Parchwell.Verifier/Common/Consumer/ScenarioConsumerVerificationPlanSource.cs
change src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactCodec.cs
change src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactReader.cs
change src/Parchwell.Verifier/VerifierHostOptionsValidator.cs
change src/Parchwell.Verifier/VerifierHostOptions.cs
change src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs
change infra/ephemeral/variables.tf
change src/Parchwell.Verifier/Common/Phase/PhaseWireCodec.cs
change src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs
change src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/C09Judgement.cs
change src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs
change src/Parchwell.Verifier/Parchwell.Verifier.csproj
change docs/operations/verifier-contract.md
change tests/Parchwell.Verifier.Tests/Consumer/C09ArtifactCodecTests.cs
change tests/Parchwell.Verifier.Tests/Consumer/C09JudgementTests.cs
change tests/Parchwell.Verifier.Tests/Consumer/HostOptionsTests.cs
change tests/Parchwell.Verifier.Tests/Consumer/PhaseWireConsumerTests.cs
change tests/Parchwell.Verifier.Tests/Consumer/ScenarioRebalanceVerificationPlanSourceTests.cs
change tests/Parchwell.Verifier.Tests/Host/ConsumerJudgeOptionsTests.cs
change tests/Parchwell.Verifier.Tests/Judge/ConsumerPhaseJudgeTests.cs
change tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_workflow.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_cohort_source_pins.py
change tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py
change tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json
change tests/Parchwell.Verifier.Tests/Mutation/c5-sizing-rows.json
change tests/Parchwell.Verifier.Tests/Mutation/layout/1066_c09_pertest_qualification.py
change .github/workflows/verifier-c5-mutation.yml
change scripts/run-mutation-tests.py
change docs/operations/verifier-mutation.md
change docs/operations/verifier-c5-sizing.md
change infra/scripts/phase/tests/test_rehearsal.py
change infra/scripts/phase/commit_version.py
change infra/scripts/phase/tests/test_commit_version.py
change .github/workflows/c09-commit-smoke.yml
change infra/scripts/phase/c09_commit_smoke.py
change infra/scripts/phase/tests/test_c09_commit_smoke.py
change infra/scripts/tests/test_c09_commit_smoke_workflow.py
change infra/scripts/tests/test_log_format_variable.py
change infra/scripts/phase/tests/test_phase.py
change infra/scripts/phase/tests/test_storage_readiness_workflow.py
change infra/scripts/lifecycle/dispatch-state.py
change infra/scripts/tests/test_dispatch_state.py
change docs/operations/terraform.md
section docs/adr/ADR-022.md lines 60-110
section docs/adr/ADR-022.md lines 184-232
section docs/adr/ADR-023.md lines 1-16
section docs/blueprint.md lines 650-656
section docs/blueprint.md lines 770-774
section scenarios/C18/scenario.yaml lines 1-39
section scenarios/C18/expected.yaml lines 1-60
section scenarios/K04/expected.yaml lines 130-176
section results/C18/2026-11-29.md lines 1-12
section results/C06/2026-12-03.md lines 80-96
section src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs lines 36-90
section src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs lines 268-290
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingPlan.cs lines 40-100
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs lines 150-290
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs lines 360-400
section src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs lines 20-175
section src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs lines 236-275
section src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/K04Judgement.cs lines 1-60
section src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs lines 28-135
section src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs lines 159-217
section src/Parchwell.Verifier/Common/Phase/PhaseWireCodec.cs lines 349-351
section src/Parchwell.Verifier/VerifierHostOptionsValidator.cs lines 26-32
section infra/scripts/phase/c09_commit_smoke.py symbol rate_fields
section infra/scripts/phase/c09_commit_smoke.py symbol demand_sets
section infra/scripts/phase/c09_commit_smoke.py symbol throttle_time
section infra/scripts/phase/c09_commit_smoke.py symbol offset_commit_version
section infra/scripts/phase/consumer_repeat.py lines 99-150
section infra/scripts/phase/consumer_repeat.py symbol worst_case_seconds
section infra/scripts/phase/consumer_repeat.py symbol budget
section infra/scripts/phase/archive.py lines 310-316
section infra/scripts/phase/archive.py lines 1815-1822
section infra/scripts/phase/archive.py lines 2456-2478
section infra/scripts/phase/rehearsal.py lines 40-82
section infra/scripts/phase/rehearsal.py lines 1010-1015
section infra/scripts/phase/rehearsal.py lines 1189-1289
section .github/workflows/scenario-rehearsal.yml lines 1-30
section .github/workflows/dotnet-verification.yml lines 1-30
section .github/workflows/verifier-c5-sizing.yml lines 1-40
section infra/ephemeral/observability.tf lines 1-10
section src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs lines 168-182
section src/Parchwell.Verifier/VerifierHostOptions.cs lines 40-45
section infra/ephemeral/variables.tf lines 85-94
section tests/terraform/ephemeral/main.tftest.hcl lines 610-625
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 560-680
section tests/Parchwell.Verifier.Tests/Mutation/c5_equivalence.py lines 1-10
section docs/operations/verifier-mutation.md lines 438-480
section docs/operations/consumer-workflow.md heading Bounds for the scenario data
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/agents/factory-scenarios.md heading Cohort source pins
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory.md heading Item lifecycle
section docs/engineering/startup-budgets.md lines 1-20
section scripts/decision-log.py lines 1-40
section scripts/verify-dotnet.sh lines 1-10
section scripts/gate-route.py lines 1-30
section scripts/azure-trigger-gate.py lines 1-30
section charts/parchwell/tests/check.sh lines 1-10
section AGENTS.md heading Hard safety rules
section AGENTS.md heading Code Review Rules
section CLAUDE.md heading Model bindings
section README.md line 1
section infra/scripts/lifecycle/lifecycle.sh lines 1-20
```
