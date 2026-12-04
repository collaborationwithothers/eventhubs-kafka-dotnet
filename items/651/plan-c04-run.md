Revision: 4

Changes since revision 3 (`43b1fe208ec3441ad0e84591d25f7ec40a4085d0`), applying Hari's [decision 7406982569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406982569) (thumbs-up reported by `scripts/decision-log.py --issue 651`, exit 0) on the [revision 3 check 7406833029](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406833029):
- Point 2 (check finding 1): `c5_runtime.py` and `test_c5_runtime.py` join 2.4 item 7; new section 3D.8 states the C04 receipt rule (K1 to K7); 3D.7 M3, M7 and M8, requirements V15 to V21, their tests in 6.4, section 13 and section 14 follow.
- Point 3 (check finding 2): 2.4 gains item 8, the blueprint "Configuration fidelity" sentence, with the decision's wording; "Paths that must not change" carves out that sentence only.
- Point 4 (check finding 3): `PhaseCandidateCodec.cs` leaves 2.4 item 3 and joins "Paths that must not change", with the check's literal text.
- Point 5 (check finding 4): M11's companion dispatch carries `suite` `full`; M11's two dispatches are now decided, and section 5 and 3D.7 cite the decision.
- Point 6: section 11a records that Q8's "all four pull requests" reads as all five.
- The check's P2-1 and P2-2 (`apply in implementation` for revision 3) are written into W9, 3C.2 and W6.

This revision changes scope, a contract and the test set, so it is design-changing under docs/agents/factory.md "Item lifecycle" step 1. Point 1 of the decision allows this revision and one fresh check beyond the `plan-pr` check cap; a blocking finding in that check returns to Hari.

# c04-run: C04 scenario, workflow and verifier

This plan covers C04 (constant rebalancing, and a crash-looping consumer) as one ordered set of five pull requests: `c04-member` (the scenario definition and the worker, chart and loader admission), `c04-scenario` (the expected outcome and the load generator admission), `c04-workflow` (the scientific workflow runs C04, including sequential self-killing subject Jobs), `c04-sizing` (pins the mutation sizing workflow to the `c04-verifier` source) and `c04-verifier` (the verifier judges C04's members and emits its rebalance evidence). Together they let one dispatch of `scenario.yml` produce a judged C04 run; no pull request dispatches anything or publishes a result. Every policy value, the expected outcome, the time budget, the mutation route and the dispatch are Hari's decisions on #651 (section 11a).

Base commit: `main` at `5962de2e648a33c482f1aec5a660c8530612184b`. Every repository citation below is read at that commit unless another ref is named.

## 1. Goal and authority

Goal. After the five pull requests merge, a dispatch of `.github/workflows/scenario.yml` with scenario `C04` runs five repeats of C0 (a crash loop: S sequential subject instances, each killing itself at its own Nth message) and five of C1 (a subject at `session.timeout.ms` 6000). The verifier judges the witness and every subject instance, counts each member's partition events, and records every consumer error, and the judge and archive carry the result to an evidence pack that `scenarios/C04/expected.yaml` assesses. Today none of this runs:
- No `scenarios/C04/` exists. The loader rejects a C04 `consumer_processing` declaration (`src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs` lines 24 to 39, `consumer_processing_unexpected`).
- The worker admits C03, C10, C01, C18 and C06 only (`src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingOptions.cs` line 27; `ScenarioConsumerProcessingPlanSource.cs` line 26), and records consumer errors for C18 and C06 only (`ScenarioConsumerProcessingPlanSource.cs` line 49).
- The load generator admits C03, C10, C01, C18 and C06 only (`src/Parchwell.LoadGen/Run/Input/LoadGenHostOptions.cs` line 67).
- The workflow has no C04 input (`.github/workflows/scenario.yml` lines 11 to 23), and the consumer repeat script starts at most one successor subject Job, for C06 only, after a pod delete (`infra/scripts/phase/consumer_repeat.py` lines 60 to 62 and 110 to 117).
- The verifier admits C01, C03, C06, C10 and C18 only (`src/Parchwell.Verifier/Common/Consumer/ConsumerVerificationPlan.cs` line 48), accepts at most two subject instances and only with a stop (line 31), and reads `consumer_error` rows only for a stop scenario (`src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactCodec.cs` line 68).

Authority, in creation order:
- The issue body of #651: split entry 4 of #597 ("C04: several subject instances, error rows, rebalance count, scenario and expected outcome"); predecessor entry 3 (C06) merged; two configurations only; the 20 minute environment wait timer before every job; the expected outcome, every verdict rule, the workflow change, every policy value or timeout, and every dispatch not named by an approved plan are Hari's; planning by Claude Code with this skill.
- [Decision 7406390957](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406390957) on #651: Hari's answers to Q2 to Q6 and Q8 to Q10 of revision 2 (section 11a). It links and adopts [#650 decision 7338367948](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7338367948) point 5 only: "For C04, reuse the parser and synthetic test harness, not the C06-specific receipt rules."
- [Decision 7406395627](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406395627) on #651 (`Confirmation: thumbs-up required`; Hari's thumbs-up at 2026-12-04T08:47:49Z, after its last edit): point 1 links and adopts [#597 decision 7235176688](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7235176688) (the standing rule of [#499 7234963031](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/499#issuecomment-7234963031), all four points) and [#597 decision 7237175612](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7237175612) (the label on #597 covers every child); point 2 accepts D1 to D3 by name.
- [Decision 7406982569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406982569) on #651 (`Confirmation: thumbs-up required`; thumbs-up reported): one more revision and check beyond the cap; check findings 1 to 4 of revision 3 adopted, with the blueprint `debug` sentence widened to every scenario that declares `debug` contexts; the two M11 dispatches approved; Q8's "all four" read as all five pull requests.
- Other comments on #651 are control actions, this plan's pointer comment, its check and its handoff; none is a decision.
- On parent #597 (context; only the decisions adopted above bind this plan): [decision 7235680921](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7235680921) point 4 (C04 restart mechanism: sequential subject Jobs started by the workflow; no ADR-017 change; Kubernetes restart back-off stated as not tested) and the C04 line of "What the narrowing leaves untested"; [decision 7236013792](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7236013792) point 1 (two configurations) and point 2 (the split); [decision 7254869823](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7254869823) point 1 (entry 7, the C04 verdict, follows the C04 run) and point 2 (C04 planning after entry 3 merged).
- docs/blueprint.md ADR-022 (lines 743 to 803) and its "Amendment 1: C18, C06 and C04" (lines 804 to 845), ADR-017 (lines 544 to 564), ADR-019 (lines 592 to 630), ADR-020 (lines 631 to 669, with line 647 on the C04 self-kill), and section 12, C04 rows (lines 1225 and 1333).

Predecessors. Entry 3's child #650 is closed (2026-12-04T08:06:42Z), and its pull requests #657, #663, #665, #668, #672, #673, #674, #677, #678 and #679 are merged (GitHub search API, read 2026-12-04). The C06 verdict #681 is merged.

Evidence, not authority:
- [Proposal revision 2](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7235228182), "New capability per item", C04. It states C1 as "only `session.timeout.ms=6000` on both members". ADR-022 sets the witness to the baseline ("Group"; Amendment 1 "Configuration fidelity"), and the code holds replacements to the subject (`ScenarioConsumerProcessingPlanSource.cs` lines 54 to 56; `ScenarioConsumerVerificationPlanSource.cs` lines 33 to 34; `docs/operations/scenario-contract.md` line 172). This plan follows the blueprint: the subject runs 6000 and the witness the baseline 30000, as Hari decided (Q4, decision 7406390957); no ADR-022 amendment.
- Earlier results, read at the base commit: `results/C06/2026-12-03.json`, `results/C10/2026-11-22.json`, `results/C01/` and `results/C18/` (section 7, sizing inputs).

## 2. Scope

An ordered set of five pull requests under docs/agents/factory.md "Item lifecycle" step 3 "Split by scope". Each merges green on its own. Merge order: `c04-member`, `c04-scenario`, `c04-workflow`, `c04-sizing`, `c04-verifier`. `c04-verifier` is opened first of the last two, because `c04-sizing` pins a commit of its branch (3D.7 M3 and M4). Each touches a protected path, so Hari merges each.

### 2.1 Pull request 1: `c04-member`

Files allowed to change:
1. `scenarios/C04/scenario.yaml` (new; section 3A.1, byte for byte).
2. `src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs`: C04 admission, entry shapes, literals and replacements of section 3A.2.
3. `src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs`: the doc comment at lines 155 to 162 names C04; no type change.
4. `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingOptions.cs` line 27 and `ScenarioConsumerProcessingPlanSource.cs` lines 10 to 13 (doc), 26 and 49 (section 3A.3).
5. `src/Parchwell.Enrichment/Parchwell.Enrichment.csproj`: one `Content` line for `scenarios/C04/scenario.yaml`, in the form of line 16 (protected).
6. `charts/parchwell/templates/_consumer.tpl` lines 2, 13 and 138; `charts/parchwell/values.schema.json` scenario enums at lines 30 to 34, 1188 to 1196 and 1232 (not line 1227, the stop-only verify values); `charts/parchwell/tests/test_consumer_chart.py` `PAIRS` (line 14).
7. Tests: `tests/Parchwell.Scenarios.Tests/` (one new file, `C04ConsumerProcessingDefinitionTests.cs`); `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/ConsumerProcessingWorkerTests.cs` lines 22 and 63 to 66; `ScenarioKillPlanSourceTests.cs` lines 63 to 65; `ConsumerErrorRowTests.cs` (one new case); `tests/Parchwell.ArchitectureTests/DeploymentContracts/EnrichmentScenarioPackagingTests.cs` lines 16 to 21 (`[InlineData("C04")]` after `[InlineData("C06")]`); `tests/Parchwell.ArchitectureTests/DeploymentContracts/ChartContractTests.cs` lines 18 to 37.
8. `docs/operations/scenario-contract.md` lines 149 to 191 (section 3A.4) and `docs/operations/chart-contract.md` lines 11, 155 and 169.
9. `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, only by what `renew` writes under section 3A.5.

### 2.2 Pull request 2: `c04-scenario`

Files allowed to change:
1. `scenarios/C04/expected.yaml` (new, protected; section 3B.1 byte for byte, as Hari decided Q5).
2. `src/Parchwell.LoadGen/Run/Input/LoadGenHostOptions.cs` line 67 gains `or "C04"`; the summary comment at line 61 names C04.
3. `src/Parchwell.LoadGen/Parchwell.LoadGen.csproj`: one `Content` line for `scenarios/C04/scenario.yaml`, in the form of the C06 line (protected).
4. `tests/Parchwell.LoadGen.Tests/Host/C03AdmissionTests.cs` lines 38 to 53, 55 to 70 and 83 to 98: the C04 cases of section 6.2.
5. `docs/operations/consumer-workflow.md` line 1: "C04 has its scenario and load generator input; its workflow admission and verifier come with pull requests 3 and 4 of the C04 split."
6. `c5-runtime-qualification.json`, only by what `renew` writes under section 3A.5.

### 2.3 Pull request 3: `c04-workflow`

Files allowed to change:
1. `.github/workflows/scenario.yml` and its byte copy `docs/operations/workflows/scenario.yml.txt` (protected; hard safety rule 8), only at the places of section 3C.1.
2. `infra/scripts/lifecycle/check-offline.sh` line 82 (`'C04'` joins the pinned options list).
3. `infra/scripts/phase/consumer_repeat.py` (sections 3C.2 to 3C.5).
4. `infra/scripts/phase/phase.py` lines 22 to 31 (`SCENARIOS`, `CONSUMER_SCENARIOS`), and the record modes and collect destinations of 3C.3 and 3C.4.
5. `infra/scripts/lifecycle/lifecycle.sh` `collect_job` (lines 287 to 345): the destinations of 3C.4.
6. `infra/scripts/phase/archive.py` and `infra/scripts/phase/archive_pack.py` (3C.6).
7. Tests: `infra/scripts/phase/tests/test_consumer_repeat.py`, `test_phase.py`, `test_workflow.py` (including the SHA-256 pin at line 857), `test_archive_config.py`, `test_archive_consumer.py`, `test_archive_pack.py`; `infra/scripts/tests/test_lifecycle.py`; `tests/Parchwell.ArchitectureTests` `WorkflowBudgetContractTests.cs` only if its occurrence counts change (they should not; 3C.1).
8. `docs/operations/consumer-workflow.md` (owns the C04 repeat order and budget) and `docs/operations/archive-smoke.md` (cites it).

### 2.4 Pull request 4: `c04-verifier`

Files allowed to change:
1. `src/Parchwell.Verifier/Common/Consumer/ConsumerVerificationPlan.cs`, `ScenarioConsumerVerificationPlanSource.cs`, `ConsumerArtifactCodec.cs`, `ConsumerArtifactReader.cs`.
2. `src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs`.
3. `src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs` (the projected key list `ProjectedNames`, line 38, carries the three keys), `src/Parchwell.Verifier/Common/Phase/PhaseWireCodec.cs` line 350, `src/Parchwell.Verifier/VerifierHostOptionsValidator.cs` line 50 (message) and the admission it reads.
4. `src/Parchwell.Verifier/Parchwell.Verifier.csproj`: one `Content` line for `scenarios/C04/scenario.yaml`, in the form of line 31.
5. Tests under `tests/Parchwell.Verifier.Tests/Consumer/` (new file `ConsumerInstanceJudgementTests.cs`; the cases of section 6.4 in `HostOptionsTests.cs` lines 259 to 264, `PhaseWireConsumerTests.cs` line 17, `ConsumerStopRecordTests.cs` line 88 and the plan-source tests) and `tests/Parchwell.Verifier.Tests/Judge/ConsumerPhaseJudgeTests.cs`.
6. `docs/operations/verifier-contract.md` lines 97, 128 and 136 (section 3D).
7. Mutation files, only as sections 3D.7 and 3D.8 set: `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` and `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py` (the C04 receipt rule of 3D.8, decision 7406982569 point 2), and `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` (M7 records and M9 `renew`). `c5_workflow.py`, the coordinator and companion workflows and every cut stay unchanged; a re-cut (M6) is Hari's later decision and a stop under section 13.
8. `docs/blueprint.md`, ADR-022 Amendment 1, the "Configuration fidelity" bullet (line 826 on the base), one sentence only (decision 7406982569 point 3): "In C06 every member's effective settings must also hold the `debug` contexts its scenario declares (#650 decision 7260728144 point 1)." becomes "In every scenario, every member's effective settings must also hold the `debug` contexts its scenario declares (#650 decision 7260728144 point 1; #651 decision 7406982569)." No other scenario's definition gains `debug`.

### 2.5 Pull request 5: `c04-sizing`

Files allowed to change:
1. `.github/workflows/verifier-c5-sizing.yml` and its byte copy `docs/operations/workflows/verifier-c5-sizing.yml.txt` (protected; hard safety rule 8): the `source_sha` default (line 10 on the base), the pinned source check (line 176), and the matrix rows (lines 24 to 149), as 3D.7 M4 sets. Nothing else: the trigger, the main-only guard (line 17), permissions, `timeout-minutes: 50` (line 19) and the steps stay.
2. `docs/operations/verifier-c5-sizing.md`: the first paragraph names the C04 re-measurement, its shard count and the source S; the issue 650 paragraphs move under "Earlier consumer-verifier sizing runs".

It changes no mutation input and no other file.

Paths that must not change in any of the five: `infra/persistent/`, `infra/ephemeral/`, `infra/cluster/`, `results/`, every `expected.yaml` other than `scenarios/C04/expected.yaml`, every `scenario.yaml` other than `scenarios/C04/scenario.yaml`, `scenarios/profiles/`, `src/Parchwell.Kafka/`, `src/Parchwell.Verifier/Judge/PhaseCandidateCodec.cs` (a mutation target, `c5_workflow.py` line 57; the C04 projection is in `ConsumerPhaseEvidence.cs`), `docs/blueprint.md` (except the sentence of 2.4 item 8, in `c04-verifier`), every workflow under `.github/workflows/` other than `scenario.yml` (in `c04-workflow`) and `verifier-c5-sizing.yml` (in `c04-sizing`), `AGENTS.md`, `CLAUDE.md`, and the worker's processing loop and kill path (`ConsumerProcessingWorker.cs` is unchanged: the kill counter is already per process, line 27, compared at line 257). `src/Parchwell.Enrichment/` and `src/Parchwell.Scenarios/` change only in `c04-member`; `src/Parchwell.Verifier*/` only in `c04-verifier`.

## 3. External contracts

### 3A. `c04-member`

#### 3A.1 Exact content of `scenarios/C04/scenario.yaml`

The values `20` (kill count) and `3` (subject instances) are Hari's decisions on Q2 and Q3, and `debug: cgrp` on both configurations his decision on Q5 (e) (decision 7406390957).

```yaml
schema_version: 1
id: C04
baseline: Parchwell.Kafka
roles:
  - LoadGenProducer
  - EnrichmentConsumer
  - VerifierConsumer
profile: profiles/c01-consumer.yaml

configurations:
  C0: {}
  C1:
    EnrichmentConsumer:
      session.timeout.ms: 6000

fault:
  live: {kind: none}
  component: {kind: none}

repeats: 5

gate: {kind: none}

measures:
  - {id: ledger.delivery_error_code, role: LoadGenProducer}
  - {id: client.fatal_error, role: LoadGenProducer}
  - {id: verifier.ok, role: VerifierConsumer}
  - {id: verifier.loss, role: VerifierConsumer}
  - {id: verifier.phantom, role: VerifierConsumer}
  - {id: verifier.reported_failure, role: VerifierConsumer}
  - {id: verifier.duplicate, role: VerifierConsumer}
  - {id: verifier.reorder, role: VerifierConsumer}

consumer_processing:
  window_ms: 360000
  completion_deadline_ms: 30000
  configurations:
    C0:
      kill_count: 20
      subject_instances: 3
      debug: cgrp
    C1:
      subject_instances: 1
      debug: cgrp
```

`session.timeout.ms` 6000 is the lower end of Microsoft's stated constraint, 6000 to 300000 (S1). Its override is admitted without an inventory change: `session.timeout.ms` is an integer override (`src/Parchwell.Kafka/Configuration/KafkaScenarioOverrideSetting.cs` line 143, range 1 to 3,600,000), and the inventory list is enforced only for string, omission and activation overrides (`src/Parchwell.Scenarios/Resolution/ScenarioResolver.cs` lines 210 to 211). The baseline row already names C04 (`src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` line 149, `"30000"`, tags `C01`, `C04`). The worker accepts 6000: `max.poll.interval.ms` (300000) is at least the session timeout (`ConsumerProcessingPlan.cs` lines 46 and 54).

#### 3A.2 Loader

- Admission: C04 may, and must, declare `consumer_processing` (adds C04 to check 1 of `scenario-contract.md`).
- Entry shapes: the C0 entry is a mapping with exactly `kill_count`, `subject_instances` and `debug`; the C1 entry is a mapping with exactly `subject_instances` and `debug` (`consumer_processing_shape`, path `consumer_processing.configurations.<id>`).
- Literals: C0 `kill_count` the plain scalar `20` and `subject_instances` the plain scalar `3`; C1 `subject_instances` the plain scalar `1`; `debug` the plain scalar `cgrp` in both (`consumer_processing_literal`, paths `consumer_processing.configurations.<id>.kill_count`, `.subject_instances` and `.debug`). `window_ms` `360000` and `completion_deadline_ms` `30000`, as for every consumer item.
- Declaration content: `KillCounts` holds `C0` -> 20 only; `SubjectInstances` holds `C0` -> 3 and `C1` -> 1; `DebugContexts` holds `C0` -> `cgrp` and `C1` -> `cgrp`. `Stops` and `StaticMemberships` hold no C04 entry.
- `debug` reaches every member without a new path: the worker plan source reads `DebugContexts` for any scenario (`ScenarioConsumerProcessingPlanSource.cs` line 53), the worker sets it after checking it is `cgrp` (`ConsumerProcessingPlan.cs` lines 62 to 66), and the verifier plan source adds it to the subject and witness settings it expects (`ScenarioConsumerVerificationPlanSource.cs` lines 37 to 39). `cgrp` is a librdkafka consumer debug context (S6 line 24).
- Replacements (check 8): C0 none; C1 `EnrichmentConsumer` `session.timeout.ms: 6000`, as `["EnrichmentConsumer:session.timeout.ms=6000"]` in `ExpectedOverrides` (line 145 form).
- No new diagnostic code.

#### 3A.3 Worker

- `ConsumerProcessingOptions` and `ScenarioConsumerProcessingPlanSource` admit `C04` with configuration `C0` or `C1`.
- `RecordsConsumerErrors` is true for C04 in both configurations and for both roles, so every member writes a `consumer_error` row for every `ConsumeException` and every error-handler call (ADR-022 Amendment 1 "Consumer errors"; worker lines 62 to 64 and 235 to 240).
- C0: the subject's `KillCount` is 20 (line 46 already gives it to the subject only); every subject instance runs the same plan, and its own `ordinal` local (worker line 27) starts at 0, so each instance kills itself when `Consume` returns its own 20th message. The witness has no kill count.
- C1: no kill, no stop, no slow message; the subject's settings carry `session.timeout.ms` 6000; the witness's carry none (line 56).
- Both configurations: every member's `DebugContexts` is `cgrp`, so its librdkafka log carries consumer group debug lines (3A.2).
- The registration marker is unchanged: it carries no shutdown mode for C04 (`StopConfigured` false, `ShutdownMode` null).

#### 3A.4 Documentation

`docs/operations/scenario-contract.md` "Consumer processing declarations" is the owner of the C04 declaration text. Changes:
- line 149: the item list reads "C03, C10, C01, C18, C06 and C04"; one sentence is added after the C06 sentences: "In C04 the C0 subject kills itself when `Consume` returns its Nth message, as in C10 and C01, and the declaration also gives the number of subject instances, which the workflow starts one after another; in C1 the declaration gives one subject instance and no kill, and the subject runs a replaced `session.timeout.ms` ([ADR-022 Amendment 1](../blueprint.md), \"Subject instances\" and \"Crash in sequence\")."
- line 151: "For C04 the C0 entry is a mapping with exactly `kill_count`, `subject_instances` and `debug`, and the C1 entry a mapping with exactly `subject_instances` and `debug`."
- the literal table gains rows `kill_count`, C04, C0 | `20`; `subject_instances`, C04, C0 | `3`; `subject_instances`, C04, C1 | `1`; `debug`, C04, C0 and C1 | `cgrp`; and the `window_ms` and `completion_deadline_ms` rows name C04.
- line 172 gains: "C04 replaces `session.timeout.ms` with `6000` in C1, the lower end of Microsoft's stated range; this is a policy value, not a measurement."
- checks 1, 6 and 7 and the check 8 table gain the C04 cases of 3A.2.

`docs/operations/chart-contract.md` lines 11, 155 and 169 name C04 with the other consumer items.

#### 3A.5 Mutation runtime qualification

`src/Parchwell.Scenarios/**` and `scenarios/*/scenario.yaml` are shared mutation inputs (`tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` `shared_inputs`). `c04-member` changes no target source. Acceptance command A3 runs `check`. If it reports the change relevant, the implementer runs `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renew --head HEAD_SHA --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --basis "C04 member admission (issue 651): adds the C04 scenario definition and loader admission; no verifier target source changes."` and commits what it writes (docs/operations/verifier-mutation.md line 87). `c04-scenario` does the same with the basis "C04 expected outcome and load generator admission (issue 651); no verifier target source changes." If `check` reports a target re-measurement for either, the implementer stops (section 13).

### 3B. `c04-scenario`

#### 3B.1 Exact content of `scenarios/C04/expected.yaml`

This is the content Hari decided under Q5 (decision 7406390957), with the bound of Q5 (a) and the records line of Q5 (b). It reads only keys of section 3D and the existing `counts`. The implementer commits it byte for byte.

```yaml
schema_version: 1
id: C04
subject: >-
  Microsoft's troubleshooting guide for Kafka on Event Hubs says consumers
  that get no records and constantly rebalance raise no exception or error,
  and that a session.timeout.ms below the recommended 30000 could cause
  time-outs, then rebalances, then more time-outs. Microsoft gives
  session.timeout.ms a constraint of 6000 to 300000. The research catalogue
  folds a crash-looping consumer into this item: each restart of a crashing
  member is expected to cause a rebalance.

assessment_rules:
  counted_repeats: complete_valid only
  repeats_per_configuration: 5
  replacements: 0
  evidence: >-
    The verifier consumer block of each repeat: status, counts,
    member_consumer_errors, rebalance_events and, in C0, restart_rebalance
    (docs/operations/verifier-contract.md). rebalance_events counts each
    member's partition_event rows by kind after its first assigned row and
    before the earliest registration time of any member plus the 360000 ms
    window, so no member's final close is counted. restart_rebalance holds,
    for each subject instance after the first, the time from its registration to its first
    assigned row that holds at least one partition, and the witness's
    partition_event rows by kind from that registration to that assigned row,
    both inclusive.
  crash_point: >-
    In C0 each of three subject instances kills itself with SIGKILL when
    Consume returns its own 20th message, after appending a kill_intent row.
    The workflow confirms that each instance's pod has failed and its
    container has terminated before it starts the next instance as a new
    Job with the same name (ADR-022 Amendment 1). Kubernetes restart back-off
    is not exercised.
  low_timeout: >-
    In C1 one subject instance runs session.timeout.ms 6000 and
    heartbeat.interval.ms 3000; the witness runs the baseline,
    session.timeout.ms 30000. Neither is killed or stopped.

configurations:
  C0:
    H1_restart_rebalances:
      question: >-
        Does each restart of the crashing subject cause a rebalance that the
        witness observes?
      holds_when: >-
        All 5 repeats counted, and in each, every restart_rebalance entry has
        registered_to_assigned_microseconds not null and witness_assigned +
        witness_revoked + witness_lost >= 1.
      contradicted_when: >-
        In at least one counted repeat, a restart_rebalance entry has
        registered_to_assigned_microseconds not null and witness_assigned,
        witness_revoked and witness_lost each 0.
      otherwise: inconclusive
  C1:
    H2_low_timeout_rebalances:
      mode: recorded_only
      value: >-
        Per repeat, rebalance_events of the subject and the witness. The
        repeat shows a rebalance loop when the witness's revoked + lost >= 2.
    H3_no_error_during_loop:
      question: >-
        In a repeat that shows a rebalance loop, does every member record no
        consumer error?
      holds_when: >-
        At least one counted repeat shows a rebalance loop, and in every such
        repeat member_consumer_errors is 0 for every member.
      contradicted_when: >-
        In at least one counted repeat that shows a rebalance loop,
        member_consumer_errors is at least 1 for some member.
      otherwise: not_tested
    records_during_c1:
      mode: recorded_only
      value: >-
        Per repeat, counts.processed_once and counts.processed_again. Whether
        records were delivered is not part of the loop test.
  both:
    committed_never_processed:
      mode: finding
      when: >-
        In at least one counted repeat, counts.committed_never_processed >= 1.
      text: >-
        A message was marked done without being processed. With
        auto.offset.reset latest, a partition that had no committed offset
        when its owner ended is reset to latest when another member takes it,
        so messages that arrived in between are skipped, as in C01's, C18's
        and C06's results (inference from the baseline). It is reported on
        its own line, with the partitions concerned, and does not change the
        verdict.
    processed_again:
      mode: recorded_only
      value: counts.processed_again per repeat
    consumer_errors:
      mode: recorded_only
      value: member_consumer_errors per member, per repeat

verdict:
  confirmed_when: H3 holds.
  contradicted_when: H3 is contradicted.
  untestable_when: >-
    H3 is not_tested, because no counted C1 repeat showed a rebalance loop at
    session.timeout.ms 6000 on this namespace; the guidance says a low
    session timeout could cause the loop, and this run did not produce it.
  no_verdict_when: >-
    fewer than 5 C1 repeats are counted; the run is investigated, not
    published.
  smoke_run: never published as a result; it gives no verdict.
  separate_lines: >-
    H1 with its restart_rebalance values, H2's rebalance counts, the C1
    record counts, the committed_never_processed finding, processed_again and
    the consumer-error counts are published on their own lines and do not
    change the verdict.
  text_must_state:
    - The crash point and low-timeout settings in assessment_rules.
    - The workload is synthetic and its load lasts 150 s, the same as C01's.
    - Kubernetes restart back-off is not tested; the restarts are new Jobs
      started by the workflow (docs/blueprint.md section 12, C04 row).
    - For a librdkafka consumer only the session.timeout.ms half of the
      guide's advice applies, because request.timeout.ms is a producer
      property in librdkafka (inference from CONFIGURATION.md).
    - The witness runs the baseline session.timeout.ms 30000, not 6000.
    - A confirmed verdict covers the constant-rebalance half of the
      guidance, not the "don't get any records" half; the verdict is judged
      on rebalances alone, and the C1 record counts are reported separately.

sources:
  - https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-troubleshooting-guide
  - https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations
  - https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md
  - https://github.com/confluentinc/librdkafka/blob/v2.16.0/INTRODUCTION.md
```

Why H1 is judged at the witness. Under ADR-022 a C0 subject instance that never reaches its 20th message ends without its kill-intent row, which invalidates the repeat (Amendment 1 "Invalid run", third bullet). So in every counted repeat each instance was assigned partitions, and an instance's own assignment cannot contradict H1. The witness's rows can: with the baseline `partition.assignment.strategy` `range,roundrobin` (`BaselineSettingsCatalog.cs` line 147), which this plan reads as non-cooperative (eager) strategies (inference: S6 line 130 says only that "Cooperative and non-cooperative (eager)strategies must not be mixed"; the C06 C0 repeat 2 timeline in `results/C06/2026-12-03.json` shows the witness revoking all 32 partitions on a rebalance), the plan expects a rebalance to revoke and reassign the witness's partitions too; that expectation is inference, and the H1 rule records what the witness's rows show.

#### 3B.2 Load generator admission

`IsAcceptedPair` accepts `C04` with phase `C0` or `C1` and the configuration of the same name, as for C06. Its callers are unchanged. C04's `LoadGenProducer` resolves to the baseline with no override, because `scenarios/C04/scenario.yaml` replaces only an `EnrichmentConsumer` setting.

### 3C. `c04-workflow`

#### 3C.1 Workflow

At each place `.github/workflows/scenario.yml` names C06 for the consumer route, C04 is added with the same value, and the artifact names use `c04`:
- lines 11 to 23: the option `- C04` after `- C06`;
- line 83: the probe `PARCHWELL_PHASE` condition gains `|| inputs.scenario == 'C04'`;
- lines 225, 235 and 252: the probe upload names gain `inputs.scenario == 'C04' && 'c04-C0' ||` before the C06 term;
- line 293: the `full-C0` skip gains `&& inputs.scenario != 'C04'`;
- line 536: the `full-C3` `PARCHWELL_PHASE` condition gains `|| inputs.scenario == 'C04'`;
- line 570: the case list becomes `B04|B10|C03|C10|C01|C18|C06|C04)`;
- lines 713, 723 and 740: the full-C3 upload names gain `inputs.scenario == 'C04' && 'c04-C1' ||`.

No trigger, permission, environment, `timeout-minutes` or other job change. The committed copy stays byte-equal. The scientific run ID is `c04-<run_id>-<run_attempt>`.

#### 3C.2 Order of one C04 repeat

C1 runs the generic consumer repeat unchanged (one subject instance, one witness; `docs/operations/consumer-workflow.md` "Order of one repeat"). C0 runs S1 to S3 and the start line unchanged, then, on a thread beside S5 (load generator), for each subject instance k from 1 to S (S = 3):
- I1. Wait. `lifecycle.sh wait-job <subject job> <remaining part of instance k's Job deadline, anchored to its apply, at least 1 s>`, recorded on instance k's record (`complete`, `failed` or `unknown`). `unknown` takes the existing `delete_confirm` path; no later instance is applied, each later instance's record and verify are `not_attempted` with reason `consumer_wait_exhausted`.
- I2. Confirm the end. Poll `kubectl get pods -l job-name=<subject job> -o json` every `END_POLL_SECONDS` (1 s) for at most `END_CONFIRM_SECONDS` (60 s) from I1's return. The end is confirmed when the list holds exactly one pod, its `status.phase` is `Failed` or `Succeeded`, and its container `enrichment-consumer` has a `state.terminated`. Kubernetes defines both phases as "All containers in the Pod have terminated" (S7). The script writes `instance-end.json` (3C.4) whether or not the end is confirmed.
- I3. Collect instance k's Job into its destination (3C.4).
- I4. When k is less than S: delete the Job and confirm it gone with the existing `delete_confirm`, then render and apply instance k+1 (mode `consumer-subject`, the same repeat and values, so the same Job name), recording its `applied_at`.

If I2 does not confirm the end, I4 does not run; the Job is deleted and confirmed as at the end of a C18 repeat; each later instance's record is `not_attempted` with reason `consumer_instance_end_unconfirmed`, and verify is `not_attempted` with the same reason. If I4's delete is not confirmed, each later instance's record and verify are `not_attempted` with reason `consumer_delete_unconfirmed`, and the main thread sets the safety stop after the join, as for C06 (`consumer_repeat.py` lines 636 to 640 and 649). If I4's render or apply fails, that instance's record carries `render_failed` or `apply_failed` and verify is `not_attempted` with reason `consumer_apply_failed`. `consumer_wait_exhausted` takes precedence over every reason here. A safety stop set before I4 means no later instance is applied and each later record is `not_attempted` with reason `safety_stop`. After the thread joins and S5 returns, the witness wait (S7) and verify (S8) run unchanged; the last instance's Job is deleted and confirmed at the end of the repeat, as the subject's is today.

This makes the workflow the enforcer of Amendment 1's invalid-run bullet "the workflow did not confirm that the previous subject instance's process had terminated before it started the next one": no later instance starts and no verify runs without that confirmation, as C06 does for its successor (`consumer_repeat.py` lines 564 to 623).

#### 3C.3 Records

A C04 C0 repeat appends exactly 5 + S records, in this order: `consumer-subject` (instance 1), `consumer-witness`, `consumer-readiness`, `start-line`, `loadgen`, `consumer-instance-2`, ..., `consumer-instance-S`, `verify`. With S = 3 that is eight records. A C04 C1 repeat keeps six records, as C01, C03, C10 and C18 do. `consumer-instance-<k>` is the state record of instance k; its rendered Job is the `consumer-subject` Job of that repeat.

#### 3C.4 Evidence destinations

`collect_job` takes the destination name `<subject job>` for instance 1 (unchanged) and `<subject job>.i<k>` for instance k from 2 to S. It accepts exactly these names and the existing `<subject job>.successor`; any other destination is rejected. Each destination holds that instance's `pods.json`, logs, `collection-status.json` and `instance-end.json`.

`instance-end.json` is a closed JSON object with exactly these keys: `dialect` (`"c04_instance_end"`), `instance` (integer k), `job` (string), `pod` (string or null), `pod_uid` (string or null), `phase` (string or null), `terminated` (null, or an object with exactly `exit_code` (integer or null), `signal` (integer or null), `reason` (string or null), `started_at` and `finished_at` (ISO 8601 UTC strings or null)), `end_confirmed` (boolean) and `end_confirmed_at` (ISO 8601 UTC string, or null when `end_confirmed` is false). The workflow does not require exit code 137; whether the instance ended at its kill-intent row is the verifier's judgement from its record.

#### 3C.5 Budget

For C04 C0 only (Hari's decision on Q6, decision 7406390957): the repeat reserve is `worst_case_seconds("C04")` rounded up to the next 100 s, and the phase budget is that reserve plus 2800 s, as C06's method (`consumer_repeat.py` lines 125 to 128). The additions to the generic worst case are, for each instance k from 1 to S-1, I1 anchored to instance k's apply, I2's 60 s, I3's `COLLECT_SECONDS` and I4's `delete_confirm`, render and apply bounds; and for instance S, I1 to I3. A planning-time sum of those bounds with S = 3, computed by script at the base commit from the constants of `consumer_repeat.py` lines 79 to 88, is 9151 s, including the last instance's delete and confirm at the end of the repeat (estimate of a configured bound, not a measurement; 2026-12-04; revision 1 gave 9001 s without that delete), which would give a reserve of 9200 s and a phase budget of 12000 s. The implementer's function is authoritative, and `consumer-workflow.md` records its sum and the script. C04 C1, C01, C03, C10 and C18 keep 7200 s and 5100 s; C06 keeps its values. Every job's `timeout-minutes: 360` is unchanged.

#### 3C.6 Archive

`archive.py` admits C04 as it admits C06: `CONSUMER_SCENARIOS` (line 312 and the tuples at lines 312 to 316), the phases map (`'C04': ('C0', 'C1')`) and the run prefix map (`'C04': 'c04'`, lines 2262 and 2271); `archive_pack.py` the same. `configured_self_kill` (lines 1327 to 1345) accepts C04 C0 for the `consumer-subject` record and every `consumer-instance-<k>` record. For C04 C0 the archive admits exactly one `consumer-instance-<k>` record per k from 2 to S per repeat, read from `<subject job>.i<k>/`, and archives each instance's registration, record and kill-intent ending as a member. A duplicate `(repeat, mode)` key stays `InvalidArchiveConfig` (line 2036 and lines 751 to 768).

### 3D. `c04-verifier`

#### 3D.1 Admission

C04 joins `IsConsumerScenario` (`ConsumerVerificationPlan.cs` line 48), the plan source (`ScenarioConsumerVerificationPlanSource.cs` line 21), `PhaseWireCodec` line 350, and the judge's consumer predicates. It does not join `IsStopScenario` or `CarriesStop`; `ConsumerSubjectProcessEndUtc` and `ConsumerSubjectPodUid` stay C18 and C06 only. The message at `VerifierHostOptionsValidator.cs` line 50 reads "Consumer verify requires C01, C03, C04, C06, C10 or C18."

#### 3D.2 Plan

- C04 C0: `KillCount` 20, `SubjectInstances` 3, `DebugContexts` `cgrp`, no shutdown mode, no slow-message mode, no `WindowMs`, no `MemberWindowMs`. The plan carries the scenario's `window_ms` (360000) for the bound of `rebalance_events` (3D.5).
- C04 C1: no kill, no stop, no slow message, `SubjectInstances` 1, `DebugContexts` `cgrp`, and the same window value.
- Plan validity accepts `SubjectInstances` from 1 to 3 with a kill count and no shutdown mode for C04 only; every existing rule for C01, C03, C06, C10 and C18 keeps its result.
- Subject settings: the resolved C04 configuration (C1 includes `session.timeout.ms` 6000), plus `debug` `cgrp`. Witness settings: the baseline, as for every consumer item (`ScenarioConsumerVerificationPlanSource.cs` lines 33 to 34), plus `debug` `cgrp` (lines 37 to 39).

#### 3D.3 Validity

For C04 the closed check of ADR-022 and Amendment 1 applies, with these specifics:
- Registrations: exactly 1 + S, one `witness` and S `subject`, else `consumer_registration_invalid`.
- Instance order: instance 1 is the subject named in the consumer start snapshot; instances 2 to S are the other subjects in ascending `registered_utc`. Two of them with equal `registered_utc`, or no subject in the start snapshot, gives `consumer_start_assignment_invalid`. The start check reads instance 1 and the witness only.
- Endings: in C0 every subject instance's last row is its only `kill_intent` row, it has no completion receipt, and it has exactly 19 `processed` rows; otherwise `consumer_stop_invalid` (the existing reason, `ConsumerJudgement.cs` line 62). In C1 the subject has no `kill_intent` row and has its completion receipt. The witness has its completion receipt in both.
- Records: a C04 record may hold `consumer_error` rows; it may not hold `stop_observed` rows, a `shutdown_mode`, or a stop receipt (`consumer_record_invalid`).
- No new reason name. The closed `reasons` list of `verifier-contract.md` line 128 is unchanged.

#### 3D.4 Classes and commit evidence

Unchanged: the classes, the join, the commit agreement over every registered member (Amendment 1 "Members"), completion and the offset read.

#### 3D.5 Block keys

For a C04 block with `status` `complete_valid`:
- `member_consumer_errors`: an object with exactly the keys `witness` and `subject_1` to `subject_S`, each the member's count of `consumer_error` rows (an Int64 of at least 0).
- `rebalance_events`: an object with the same keys, each with exactly `assigned`, `revoked` and `lost`: the member's `partition_event` rows of that kind whose row sequence is above that of its first `assigned` row and whose event time is before boundary B. B is the earliest `registered_utc` of all members of the repeat plus the plan's window, the same boundary as `Membership` (`ConsumerJudgement.cs` line 162), for every member (Q5 (a), decision 7406390957). A member with no `assigned` row has 0, 0, 0.
- `restart_rebalance` (C0 only, S - 1 entries, in instance order 2 to S): an array of objects with exactly `instance` (integer k), `registered_to_assigned_microseconds` (Int64 of at least 0, floored, from instance k's `registered_utc` to its first `assigned` row whose partition list is not empty; null when there is none), `witness_assigned`, `witness_revoked` and `witness_lost` (the witness's `partition_event` rows of that kind with event time at or after instance k's `registered_utc` and at or before the time of that `assigned` row; with no such row, at or before instance k's last row).
- No `reassignment` key for C04: it is defined for one subject (`ConsumerJudgement.cs` line 296). No stop keys and no C06 keys.

The verifier writes the C04 keys after `subject_commit_coverage`'s position, in the order `member_consumer_errors`, `rebalance_events`, `restart_rebalance`. J3 checks names, not order. A C04 block lacking a key this section requires, or another scenario's block with one of these keys, fails J3. The candidate projection carries the three keys per repeat, after `subject_commit_coverage`, as the block stated them; the J10 phase totals are unchanged.

#### 3D.6 Contract text

`docs/operations/verifier-contract.md` owns the rule text. Line 97 names C04 among the consumer pairs. Line 128 gains: in the key list, "`member_consumer_errors` and `rebalance_events` (after them) only when `status` is `complete_valid` and the scenario is C04, and `restart_rebalance` only when, in addition, `kill_count` is not null", and `reassignment`'s condition becomes "either `kill_count` is not null and the scenario is not C04, or the scenario is C18 or C06"; then one paragraph stating 3D.3 and 3D.5 in the form of the C06 paragraph. Line 136's projection list gains the three keys. J10's list of consumer phases names C04.

#### 3D.7 Mutation runtime qualification

`ConsumerJudgement.cs` and `ConsumerPhaseEvidence.cs` are mutation targets (`tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py` lines 27 to 61; 22 and 15 primary cuts at lines 271 to 272 per the C06 re-cut), and the other verifier files of 2.4 are shared inputs. A change to them requires runtime qualification in the required `.NET verification` check before merge and a passing mutation acceptance run on `main` after merge (docs/agents/factory.md "Evidence pack"; docs/operations/verifier-mutation.md lines 8 to 10, 38 to 39 and 357). `c04-verifier` changes both targets (2.4 items 2 and 3), so the campaign is certain; only its shard count is unknown until the sizing run. M2 applies only to pull requests that change shared inputs alone (3A.5). The route below is Hari's decision on Q9 (decision 7406390957), modelled on the C06 route (`items/650/plan-c06-run.md` at `70704a606ea45b6ed2634a040b6cf3a18ec3310e`, 3C.7 M3 to M10). It changes no cut before the sizing run: a re-cut is Hari's decision (M6).
- M1. After the cold review clears `c04-verifier`, the implementer runs acceptance command A3 at the head and records which targets it reports relevant.
- M2. If no target is relevant and only shared inputs changed, `renew` as in 3A.5 with the basis "C04 verifier admission (issue 651)", then M10.
- M3. Stop and source S. When a target is relevant, which 2.4 makes certain, the implementer commits the two target sources in the form it submits for review, with the 3D.8 rule and its tests (constants unset, M8), pushes `claude/651-c04-verifier`, and stops at that first measurement (AGENTS.md "Before opening a pull request" rule 11). S is the full SHA of that commit. Before stopping it records, in its handoff: the `check` output; S; the shard names of the two targets that `c5_workflow.py` `SHARDS` generates at S, and their count N; and each target's SHA-256 at S. WHEN `c5_workflow.py` raises while generating those shards at S (for example `static field declaration crosses a span boundary`), THEN no N exists, and the handoff goes to Hari for a re-cut decision (M6). Exhaustion action: `push -wip and hand off to the next session`. A later change to either target source after S needs new measurement and is a stop (section 13).
- M4. `c04-sizing` (2.5) pins S: the `source_sha` default (line 10) and the pinned source check (line 176) name S, and the matrix lists exactly the N shards of M3, each with its `shard` name, its `target` path in the form of the existing rows, and the target's SHA-256 at S. The implementer opens it from a branch `claude/651-c04-sizing`; Hari merges it (protected).
- M5. Sizing dispatch. After Hari merges `c04-sizing`, the control session reads the workflow on `main` again, checks the pin and the N rows against M3, checks that no run for S exists, and dispatches `verifier-c5-sizing.yml` once on `main` with `source_sha` S. Cap: one dispatch. Ceiling: N jobs with `timeout-minutes: 50` each (line 19), so at most N times 50 matrix job-minutes; a ceiling, not an elapsed-time estimate. Every artifact is downloaded before it expires. The workflow has no environment and no Azure access (its only trigger is `workflow_dispatch`; no `environment:` key on `main`).
- M6. Re-cut and capacity. WHEN a shard's job times out, has no receipt, or its receipt fails a condition `check` on `main` enforces for a measured timing entry, THEN no second sizing dispatch runs and no cut moves; the control session hands off to Hari with the run link and the failing shards. A re-cut, a re-measurement and any job-capacity raise are Hari's decisions. Exhaustion action: hand off to Hari under AGENTS.md GOVERNANCE "Handoffs".
- M7. Records. In `c04-verifier`, the N receipts replace the measured content of the two targets' records in `c5-runtime-qualification.json`: `source_sha256` the target's SHA-256 at S; one `hosted_complete` evidence row per shard with `source_commit` S, the run's artifact locator and the artifact ZIP's SHA-256; and one `kind: measured` timing entry per shard with `source_commit` S, whose values meet `consumer_timing_within_limits` (`c5_runtime.py` lines 2685 to 2686 on the base: 0 < observed seconds <= min(2650, estimated seconds), estimated seconds <= 2150, observed workers 1 or 2). The implementer then fills the 3D.8 constants (K1) from those records.
- M8. Checker rule (decision 7406982569 point 2). The implementer adds the C04 receipt rule of 3D.8 to `c5_runtime.py`, with the tests of V15 to V21 in `test_c5_runtime.py`, before M3, so that S's review covers the rule with its constants unset. It reuses the receipt parser and the synthetic test harness already on `main` (#650 decision 7338367948 point 5, adopted by decision 7406390957), and does not reuse or extend the C06-specific receipt pins. WHEN `check` still rejects the M7 records after K1's constants are filled, for a reason the records' own content does not explain, THEN the implementer stops and hands off to the next session with the output (exhaustion action `push -wip and hand off to the next session`); a change to 3D.8 is a contract change and a stop under section 13.
- M9. Shared inputs. After M7, the implementer runs `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renew --head HEAD_SHA --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --basis "C04 verifier (issue 651, items/651/plan-c04-run.md): admits C04 with three subject instances and adds its block keys. The two changed consumer targets are measured again at S by the c04-sizing run."` and commits what it writes.
- M10. `check --base <merge base with main> --head HEAD` reports `qualified`. WHEN it reports anything else, THEN the implementer stops (section 13).
- M11. Acceptance after merge. After `c04-verifier` merges, the control session runs the acceptance campaign once on the merged `main` commit, as docs/operations/verifier-mutation.md lines 38 to 39 set: one dispatch of `verifier-c5-mutation-companion.yml` with `suite` `full`, then one dispatch of `verifier-c5-mutation.yml` with that companion run's ID and attempt and `suite` `full`, the suite the sizing run measures (docs/operations/verifier-c5-sizing.md line 3). Neither workflow has an `environment:` key or a trigger other than `workflow_dispatch` on `main`. Cap: one dispatch of each. WHEN the campaign does not pass, THEN no second dispatch runs and the control session hands off to Hari. Authority: decision 7406982569 point 5 approves these two dispatches, each with `suite` `full`, after the route reaches M10; any re-run or second attempt needs a new decision.

#### 3D.8 C04 receipt rule in `c5_runtime.py` (decision 7406982569 point 2)

On the base, `check` links the two consumer targets only through the C06 pins: `validate` (lines 3141 to 3148) uses `c06_measurement_layout(head)` for a head that descends from `C06_S`, which returns `None` unless the head equals `C06_S` in its non-renewable inputs, target sources and matrices (lines 2574 to 2578); `consumer_receipt_inventory` requires the receipt set `C06_RECEIPTS` and the digest `C06_PROVIDER_INVENTORY_SHA256` (lines 2641 to 2683, 2812, 2856); `consumer_timing_linked` requires `source_commit` `C06_S` and the pinned per-shard receipt (lines 2689 to 2710). The C04 rule adds a parallel path for a head that descends from the C04 source S. Code text, names of private helpers and their placement are the implementer's.
- K1. Constants. `C04_S`, the full SHA of S (3D.7 M3); `C04_RECEIPTS`, one receipt digest per shard of the two targets at S, each computed in the form `consumer_timing_linked` checks (`digest(canonical({'target', 'item', 'timing', 'evidence'}))`, lines 2709 to 2710); `C04_PROVIDER_INVENTORY_SHA256`, the digest of the canonical `{shard name: evidence entry}` inventory of the N shards and `consumer-repeat-extension`, in the form of line 2664. Until M7 the three are `None`, and the C04 rule never applies.
- K2. Selection. WHEN `C04_S` is set, `C04_S` descends from `C06_S`, and the head descends from `C04_S` (or is it), THEN the consumer bridge uses the C04 layout, receipts and inventory for the two targets; `consumer-repeat-extension` keeps its S4 context, maps and receipt. A head that descends from `C06_S` but not from `C04_S` keeps the C06 rule unchanged; any other head keeps today's rule.
- K3. C04 layout. The rule returns a layout only when all of these hold; otherwise `check` reports `missing_measurement`: every non-renewable input (`NON_RENEWABLE`, line 373), the runner included, is byte-equal at `C06_S`, at `C04_S` and at the head; the head's target sources and matrices equal those at `C04_S`; the coordinator and companion workflows, the campaign validator and the runtime launcher are byte-equal at `C06_S`, `C04_S` and the head; and every physical shard's name and descriptor at `C04_S` equals its counterpart at `C06_S`. No runner transition and no cut change is admitted.
- K4. Inventory. Under the C04 rule, the receipt set is `consumer-repeat-extension`'s S4 receipt plus `C04_RECEIPTS`, and the inventory digest is `C04_PROVIDER_INVENTORY_SHA256`. Every other inventory check of `consumer_receipt_inventory` applies unchanged.
- K5. Timing link. Under the C04 rule, a shard in `C04_RECEIPTS` links through the maps at `C04_S`, with context and timing `source_commit` `C04_S` and its own receipt; `consumer_timing_within_limits` applies unchanged.
- K6. Other C06 branches. At each other place that branches on `c06_descends(head)` (lines 3023, 3047, 3051, 3397 and 3508 to 3510 on the base), a head under the C04 rule takes the C06 branch, except that a pin of `C06_S`'s target sources or receipts is replaced by the C04 pin. The runner is unchanged from `C06_S` (K3), so the historical C06 runner stays the runner of record.
- K7. No weakening. Every existing test in `test_c5_runtime.py` keeps its inputs and expected values; with the C04 constants `None`, `check` and `renew` give today's result for every head.

## 4. Requirements

### 4A. `c04-member`

- A1. WHEN `scenarios/C04/scenario.yaml` holds the content of 3A.1, THEN the loader returns a definition with `KillCounts` = {C0: 20}, `SubjectInstances` = {C0: 3, C1: 1}, `DebugContexts` = {C0: `cgrp`, C1: `cgrp`}, no stops or static memberships, and no diagnostic.
- A2. WHEN the C0 entry lacks `subject_instances`, or lacks `debug`, or holds an extra field, or the C1 entry holds `kill_count`, or lacks `debug`, THEN the loader reports `consumer_processing_shape` at `consumer_processing.configurations.<id>`.
- A3. WHEN C0 `kill_count` is `21`, or `subject_instances` is `2`, or C1 `subject_instances` is `2`, or `debug` is `consumer` in either configuration, THEN the loader reports `consumer_processing_literal` at the field's path.
- A4. WHEN C1 replaces nothing, or C0 replaces `session.timeout.ms`, THEN the loader reports `consumer_processing_experiment`.
- A5. WHEN the worker plan source builds the C04 C0 subject plan, THEN `KillCount` is 20, `RecordsConsumerErrors` is true and `DebugContexts` is `cgrp`; for the witness, `KillCount` is null, `RecordsConsumerErrors` is true and `DebugContexts` is `cgrp`.
- A6. WHEN it builds the C04 C1 plans, THEN the subject's `ConsumerSettings` hold exactly `session.timeout.ms` = `6000`, the witness's are empty, neither has a kill count or stop, both record consumer errors, and both have `DebugContexts` `cgrp`.
- A7. WHEN `ConsumerProcessingOptions` names scenario `C04`, THEN it is valid; `C19` stays invalid.
- A8. WHEN the chart renders a consumer member for `C04` with phase `C0` or `C1`, THEN it renders as for C06's members, with no stop verify values; the schema admits `C04` in the three scenario enums and not in the stop-only list.
- A9. WHEN `scenarios/C04/scenario.yaml` is published with the Enrichment project, THEN the packaged file is byte-equal to the source.

### 4B. `c04-scenario`

- B1. WHEN `scenarios/C04/expected.yaml` is committed, THEN it is byte-equal to the YAML block of 3B.1 in this plan file at the approved commit.
- B2. WHEN the load generator receives scenario `C04` with phase `C0` and configuration `C0`, or `C1` and `C1`, THEN `IsAcceptedPair` is true; WHEN phase `C0` with configuration `C1`, or phase `C2`, THEN false.
- B3. WHEN the load generator resolves C04's producer settings, THEN they equal the baseline.

### 4C. `c04-workflow`

- W1. WHEN `scenario.yml` is read, THEN C04 appears at exactly the places of 3C.1 and the committed copy is byte-equal.
- W2. WHEN a C04 C0 repeat runs and every instance ends and is confirmed, THEN the script applies instance k+1 only after instance k's `instance-end.json` has `end_confirmed` true and its Job's delete is confirmed, and appends the eight records of 3C.3 in order.
- W3. WHEN instance k's end is not confirmed within 60 s of I1's return, THEN no later instance is applied, each later instance's record is `not_attempted` with `consumer_instance_end_unconfirmed`, verify is `not_attempted` with the same reason, and the Job is deleted and confirmed.
- W4. WHEN the pod list holds two pods, or the pod's phase is `Running`, or the container has no `terminated` state, THEN the end is not confirmed.
- W5. WHEN I1 returns `unknown`, THEN `consumer_wait_exhausted` applies to every later instance and to verify, overriding any other reason.
- W6. WHEN I4's delete is not confirmed, THEN each later instance's record and verify are `not_attempted` with `consumer_delete_unconfirmed` and the safety stop is set after the join; WHEN its apply fails, THEN that record carries `apply_failed` and verify `consumer_apply_failed`.
- W7. WHEN a C04 C1 repeat runs, THEN it follows the generic consumer path with six records and the generic budget.
- W8. WHEN `collect_job` is given `<job>.i2` or `<job>.i3`, THEN it writes there; WHEN given `<job>.i1`, `<job>.x` or `../<job>`, THEN it rejects the destination.
- W9. WHEN `worst_case_seconds("C04")` is computed, THEN `budget("C04")` in C0 returns (reserve + 2800, reserve) with reserve that sum rounded up to the next 100 s; `budget` for every other scenario and for C04 C1 is unchanged.
- W10. WHEN the archive reads a C04 C0 repeat with one `consumer-instance-2` and one `consumer-instance-3` record, THEN it archives four members, each subject instance as a configured self-kill; WHEN a second `consumer-instance-2` record appears, THEN `InvalidArchiveConfig`.

### 4D. `c04-verifier`

- V1. WHEN the verifier receives a C04 C0 repeat with one witness and three subject instances, each subject ending at its only `kill_intent` row with 19 `processed` rows and no completion receipt, and the witness with its completion receipt, and the rest of ADR-022's checks pass, THEN `status` is `complete_valid`.
- V2. WHEN a C04 C0 repeat has two subject registrations, or four, THEN `consumer_registration_invalid`.
- V3. WHEN one C04 C0 subject instance ends with a completion receipt, or with 18 `processed` rows before its `kill_intent`, or with a row after its `kill_intent`, THEN `consumer_stop_invalid`.
- V4. WHEN instances 2 and 3 have equal `registered_utc`, or no subject is in the start snapshot, THEN `consumer_start_assignment_invalid`.
- V5. WHEN a C04 record holds a `consumer_error` row, THEN it is read and counted; WHEN it holds a `stop_observed` row or a `shutdown_mode`, THEN `consumer_record_invalid`.
- V6. WHEN a C04 C1 repeat has one subject with its completion receipt and no `kill_intent`, THEN it is judged as one subject and one witness; a `kill_intent` row in it gives `consumer_stop_invalid`.
- V7. WHEN a C04 block is `complete_valid`, THEN it holds `member_consumer_errors` and `rebalance_events` with exactly the member keys of 3D.5, and `restart_rebalance` in C0 only, with the values of 3D.5; it holds no `reassignment`.
- V8. WHEN a `partition_event` row's time equals the earliest member `registered_utc` of the repeat plus the window, THEN `rebalance_events` does not count it, for every member; one 1 tick earlier is counted. A member that registered later is bounded at that same time, not at its own registration plus the window. The member's first `assigned` row is not counted.
- V9. WHEN a witness `partition_event` row's time equals instance k's `registered_utc`, or equals the time of instance k's first non-empty `assigned` row, THEN `restart_rebalance` counts it; one 1 tick outside either end is not counted. An `assigned` row with an empty partition list is not instance k's first assignment.
- V10. WHEN instance k has no non-empty `assigned` row, THEN its `registered_to_assigned_microseconds` is null and the witness count runs to instance k's last row.
- V11. WHEN the judge reads a C04 block without `rebalance_events`, or a C06 block with `restart_rebalance`, or a C04 C1 block with `restart_rebalance`, THEN J3 fails for that slot.
- V12. WHEN `consumer-verify` is given `ConsumerSubjectProcessEndUtc` for C04, THEN it is rejected, as for C01.
- V13. Every existing consumer test for C01, C03, C06, C10 and C18 keeps its expected values.
- V14. WHEN `c04-verifier` is ready to merge, THEN `c5-runtime-qualification.json` holds the M7 records for the two targets at S and `check --base <merge base> --head HEAD` reports `qualified` (3D.7 M10).
- V15. WHEN the synthetic harness builds a C04 source S that descends from a synthetic C06 source, with the two targets changed and every other input equal, and a receipt set of the two targets' shards all at S with matching constants, THEN `check` reports no `missing_measurement` for the consumer targets (K2 to K5).
- V16. WHEN the same set holds one receipt whose timing `source_commit` is the C06 source, THEN `missing_measurement`.
- V17. WHEN `consumer-repeat-extension`'s evidence differs from its S4 receipt under the C04 rule, THEN `missing_measurement`; WHEN it is unchanged, THEN it is linked through S4.
- V18. WHEN a head descends from the C06 source but not from S and changes a target, THEN `missing_measurement`, as on the base; the C06 rule's existing tests keep their results.
- V19. WHEN the runner, or any other non-renewable input, at S differs from the C06 source, or a shard descriptor at S differs, THEN `missing_measurement` (K3).
- V20. WHEN the inventory digest differs from `C04_PROVIDER_INVENTORY_SHA256`, or a receipt's observed seconds is 2651, THEN `missing_measurement`.
- V21. WHEN the C04 constants are `None`, THEN every existing `test_c5_runtime.py` case keeps its inputs and expected values (K7).

### 4E. `c04-sizing`

- Z1. WHEN `verifier-c5-sizing.yml` is read, THEN the `source_sha` default and the pinned source check both equal S, the matrix lists exactly the N shards of 3D.7 M3, each with the target's SHA-256 at S, and the committed copy is byte-equal.
- Z2. WHEN the workflow diff is read, THEN `on:`, `permissions:`, every `if:`, `timeout-minutes` and every step other than the source pin are unchanged.

## 5. Invariants and safety rules

- No workflow trigger changes; `scenario.yml` keeps `workflow_dispatch` only, and the committed copy stays byte-equal (hard safety rules 8 and 9).
- No agent session holds Azure credentials or applies infrastructure (hard safety rules 1 to 3). No pull request dispatches a workflow. The control session dispatches only what Hari decided, each once, on `main`: the sizing run (3D.7 M5), the acceptance campaign (3D.7 M11, decision 7406982569 point 5) and the C04 `scenario.yml` run after all five pull requests merge and M11 passes (Q8, decision 7406390957). A second dispatch of any of them is Hari's decision.
- No production .NET code starts a process or uses the Kubernetes API (ADR-020 line 647). Only the subject's existing self-kill sends a signal, once per subject instance, under ADR-022 Amendment 1 "Crash in sequence".
- Jobs stay `backoffLimit: 0`, `restartPolicy: Never` (ADR-017; `charts/parchwell/templates/_consumer.tpl` lines 32 to 45). No `restartPolicy: OnFailure`.
- No `expected.yaml` other than C04's, no `results/` file, and no verdict changes (GOVERNANCE "Verdict integrity").
- No new project, assembly reference or NuGet package.
- The verifier's checks stay the closed list of ADR-019 and ADR-022 with Amendment 1; 3D.3 adds no reason name.

Standing fixture rule (plan rule 2). When an existing test's fixture is rejected by a check this plan adds or tightens, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it. The cold review and Codex review check each listed change. Known cases: `ConsumerProcessingWorkerTests.cs` line 22 and `HostOptionsTests.cs` lines 259 to 264 use `C04` as an inadmissible scenario; each changes its identifier to `C19` under (a), keeping the assertion, except that the `HostOptionsTests` asserted message becomes the V12 text, "Consumer verify requires C01, C03, C04, C06, C10 or C18.", which this plan's admission produces.

## 6. Test map

### 6.1 `c04-member`

| Requirement | Test | Inputs | Expected |
|---|---|---|---|
| A1 | `C04ConsumerProcessingDefinitionTests.LoadsTheDeclaration` | the repository's `scenarios/C04/scenario.yaml` | no diagnostic; `KillCounts` `{C0: 20}`; `SubjectInstances` `{C0: 3, C1: 1}`; `DebugContexts` `{C0: cgrp, C1: cgrp}`; `Stops`, `StaticMemberships` empty |
| A2 | `...RejectsEntryShape` (theory) | C0 without `subject_instances`; C0 without `debug`; C0 with `stop: {after_start_line_ms: 60000, shutdown_mode: close}` added; C1 with `kill_count: 20` added; C1 without `debug` | `consumer_processing_shape` at `consumer_processing.configurations.C0`, `.C0`, `.C0`, `.C1`, `.C1` |
| A3 | `...RejectsLiterals` (theory) | C0 `kill_count: 21`; C0 `subject_instances: 2`; C1 `subject_instances: 2`; C0 `kill_count: "20"` (quoted); C0 `debug: consumer`; C1 `debug: consumer` | `consumer_processing_literal` at `.C0.kill_count`, `.C0.subject_instances`, `.C1.subject_instances`, `.C0.kill_count`, `.C0.debug`, `.C1.debug` |
| A4 | `...RejectsReplacements` (theory) | C1 `{}`; C0 with `EnrichmentConsumer: {session.timeout.ms: 6000}` | `consumer_processing_experiment` |
| A5 | `ScenarioKillPlanSourceTests` new rows | C04, C0, subject; C04, C0, witness | `KillCount` 20 / null; `RecordsConsumerErrors` true / true; `DebugContexts` `cgrp` / `cgrp` |
| A6 | `ScenarioKillPlanSourceTests` new rows | C04, C1, subject; C04, C1, witness | subject settings `{"session.timeout.ms": "6000"}`; witness `{}`; `KillCount` null; `StopConfigured` false; `RecordsConsumerErrors` true; `DebugContexts` `cgrp` |
| A6 | `ConsumerErrorRowTests` new case | C04 C1 subject plan, one `ConsumeException` with a non-fatal code | one `consumer_error` row; member continues |
| A7 | `ConsumerProcessingWorkerTests` lines 22, 63 to 66 | `ScenarioId` `C04`; `C19` | valid; invalid |
| A8 | `test_consumer_chart.py` `PAIRS` gains `("C04", "C0")`, `("C04", "C1")`; `ChartContractTests` enum | render | renders; no `Verifier__ConsumerSubject*` values; enum lists `C04` |
| A9 | `EnrichmentScenarioPackagingTests` | published output | `scenarios/C04/scenario.yaml` present and byte-equal |

### 6.2 `c04-scenario`

| Requirement | Test | Inputs | Expected |
|---|---|---|---|
| B1 | acceptance A2 (`cmp`) | committed file; the 3B.1 block at the approved commit | byte-equal |
| B2 | `C03AdmissionTests` theory 1 and 2 | (`C04`,`C0`,`C0`), (`C04`,`C1`,`C1`); (`C04`,`C0`,`C1`), (`C04`,`C2`,`C2`) | true, true; false, false |
| B3 | `C03AdmissionTests` theory 3 | C04 C0 and C1 producer resolution | equals baseline settings |

### 6.3 `c04-workflow`

| Requirement | Test | Inputs | Expected |
|---|---|---|---|
| W1 | `test_workflow.py` options, lists, case, ternaries, hash | `scenario.yml` | C04 at the 3C.1 places; new SHA-256 pin; copy byte-equal |
| W2 | `test_consumer_repeat.py::test_c04_instances_in_order` | fake kubectl: each wait `failed`, each pod `Failed` with `terminated.exitCode` 137 | apply order subject, witness, instance 2 after instance 1's confirm and delete, instance 3 after instance 2's; records `consumer-subject`, `consumer-witness`, `consumer-readiness`, `start-line`, `loadgen`, `consumer-instance-2`, `consumer-instance-3`, `verify` |
| W3 | `...test_c04_end_unconfirmed` | instance 1's pod stays `Running` for 61 polls | no instance 2 or 3 apply; both records and verify `not_attempted` / `consumer_instance_end_unconfirmed`; Job deleted |
| W3 | `...test_c04_end_confirmed_at_cap` | pod reaches `Failed` with `terminated` on poll 60 | confirmed; instance 2 applied |
| W4 | `...test_c04_end_shapes` (parametrized) | two pods; phase `Running` with `terminated`; phase `Failed` without `terminated`; phase `Succeeded` with `terminated` | unconfirmed, unconfirmed, unconfirmed, confirmed |
| W5 | `...test_c04_wait_unknown` | instance 2's wait returns 124 | instance 3 and verify `consumer_wait_exhausted` |
| W6 | `...test_c04_delete_unconfirmed`, `...test_c04_apply_failed` | delete leaves a pod; apply exits 1 | later records and verify `not_attempted` / `consumer_delete_unconfirmed`, `safety_stop` true in the phase state; `apply_failed` and `consumer_apply_failed` |
| W7 | `...test_c04_c1_generic` | C04 C1 | six records; budget (7200, 5100) |
| W8 | `test_lifecycle.py` | destinations `j.i2`, `j.i3`, `j.i1`, `j.x`, `../j` | written, written, rejected, rejected, rejected |
| W9 | `test_consumer_repeat.py::test_worst_case` | `worst_case_seconds` for C01, C18, C06, C04 | C01 5042, C18 5097, C06 6541 unchanged; C04 9151; `budget("C04")` in C0 = (12000, 9200); in C1 = (7200, 5100). A function that gives another sum departs from 3C.5 and is a stop under section 13 |
| W10 | `test_archive_consumer.py` | one repeat with instances 2 and 3; a duplicate instance 2 | four members, three self-kills; `InvalidArchiveConfig` |
| 3C.4 | `test_consumer_repeat.py::test_instance_end_json` | confirmed and unconfirmed ends | exactly the keys of 3C.4; `end_confirmed_at` null when unconfirmed |

### 6.4 `c04-verifier`

Fixture times are UTC; R is a registration time, W = 360000 ms.

| Requirement | Test | Inputs | Expected |
|---|---|---|---|
| V1 | `ConsumerInstanceJudgementTests.ThreeInstancesValid` | witness with receipt; instances 1 to 3, each 19 `processed` then `kill_intent`; valid start, commits and offset read | `complete_valid`, empty `reasons` |
| V2 | `...RegistrationCount` (theory) | 2 subjects; 4 subjects | `consumer_registration_invalid` |
| V3 | `...EndingInvalid` (theory) | instance 2 with receipt; instance 3 with 18 `processed`; instance 1 with a `processed` row after `kill_intent` | `consumer_stop_invalid` |
| V4 | `...OrderInvalid` (theory) | instances 2 and 3 with equal `registered_utc`; start snapshot with only the witness | `consumer_start_assignment_invalid` |
| V5 | `ConsumerStopRecordTests` line 88 and a C04 case | C04 record with one `consumer_error` row; with a `stop_observed` row; registration with `shutdown_mode` | read, count 1; `consumer_record_invalid`; `consumer_record_invalid` |
| V6 | `...C1OneSubject`, `...C1KillIntentInvalid` | C1 subject with receipt; C1 subject with `kill_intent` | `complete_valid`; `consumer_stop_invalid` |
| V7 | `...BlockKeys` | V1 fixture with witness 2 `consumer_error` rows and instance 2 one | `member_consumer_errors` `{witness: 2, subject_1: 0, subject_2: 1, subject_3: 0}`; `restart_rebalance` has 2 entries, `instance` 2 and 3; no `reassignment` key |
| V8 | `...RebalanceWindowBoundary` | witness registered at R, the earliest; witness rows: first `assigned` at R+1 s (not counted), `revoked` at R+W-1 tick, `revoked` at R+W | witness `rebalance_events` `{assigned: 0, revoked: 1, lost: 0}` |
| V8 | `...RebalanceWindowEarliestRegistration` | witness registered at R, subject (C1) registered at R+10 s; subject rows: first `assigned` at R+11 s, `revoked` at R+W-1 tick, `revoked` at R+W, `assigned` at R+W+5 s | subject `rebalance_events` `{assigned: 0, revoked: 1, lost: 0}` (the bound is R+W, not R+10 s+W) |
| V9 | `...RestartWindowBoundary` | instance 2 registered at T; witness `revoked` at T-1 tick, `revoked` at T, `assigned` at A; instance 2 `assigned` [] at T+1 s and `assigned` [3,4] at A = T+5 s; witness `assigned` at A+1 tick | entry 2: `registered_to_assigned_microseconds` 5000000, `witness_revoked` 1, `witness_assigned` 1, `witness_lost` 0 |
| V10 | `...RestartNoAssignment` | instance 3 with no non-empty `assigned` row (repeat otherwise invalid is acceptable: the function is tested directly on its input) | `registered_to_assigned_microseconds` null; witness rows to instance 3's last row counted |
| V11 | `ConsumerPhaseJudgeTests` new cases | C04 block without `rebalance_events`; C06 block with `restart_rebalance`; C04 C1 block with `restart_rebalance` | J3 fails each slot |
| V11 | `ConsumerPhaseJudgeTests` projection | valid C04 C0 block | projection holds the three keys after `subject_commit_coverage`, values as the block |
| V12 | `HostOptionsTests` | consumer-verify C04 with `ConsumerSubjectProcessEndUtc` | rejected with the existing stop-options message |
| V12 | `HostOptionsTests` lines 259 to 264 | consumer-verify `C19` | "Consumer verify requires C01, C03, C04, C06, C10 or C18." |
| V13 | the existing suites | unchanged fixtures | unchanged expected values |
| V14 | acceptance A3 at the final head | the pull request | `qualified` |
| V15 | `test_c5_runtime.py::test_c04_all_receipts_at_s` | synthetic C06 source and S built by the existing harness; N synthetic receipts at S; constants from them | no `missing_measurement` |
| V16 | `...test_c04_one_receipt_at_c06_source` | V15 set, one timing `source_commit` set to the C06 source | `missing_measurement` |
| V17 | `...test_c04_extension_keeps_s4` | V15 set; then the extension's evidence digest changed | linked through S4; then `missing_measurement` |
| V18 | `...test_c04_c06_head_unchanged` | head descending from the C06 source only, one target changed | `missing_measurement` |
| V19 | `...test_c04_layout_rejects` (parametrized) | runner bytes changed at S; `stryker-c5-config.json` changed at S; one descriptor changed at S | `missing_measurement` each |
| V20 | `...test_c04_inventory_and_limits` | inventory digest off by one character; one observed seconds 2651 | `missing_measurement` each |
| V21 | the existing `test_c5_runtime.py` suite | constants `None` | every expected value unchanged |

### 6.5 `c04-sizing`

| Requirement | Test | Inputs | Expected |
|---|---|---|---|
| Z1 | acceptance Z-A1 and Z-A2 | the workflow and its copy; M3's handoff | byte-equal; N rows, names and SHA-256 values equal to M3's, both pins equal S |
| Z2 | acceptance Z-A3 | `git diff` of the workflow | only the pin lines and matrix rows change |

## 7. Deployment assumptions

Each assumption below is not covered by an offline test. Hari accepted D1, D2 and D3 by name in [decision 7406395627](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406395627) point 2 (confirmed by his thumbs-up), with no smoke run required.
- D1. A self-killed subject's pod reaches phase `Failed` with a `terminated` container state that `kubectl get pods -o json` returns within 60 s of the Job's `Failed` condition. Evidence: none taken on a fresh or open connection; C10 and C01 runs recorded exit code 137 for the subject (`results/C10/2026-11-22.json`, `consumer_exit_codes`), from `pods.json` collected after the Job ended, so the state was readable then, idle (after the repeat's load), on a fresh `kubectl` call.
- D2. A later subject instance joins the group, takes partitions and reaches its 20th message before the load ends. Estimate, 2026-12-04, from these sources, not a measurement of C04: the profile produces 4 messages per second for 150 s over 32 partitions (`scenarios/profiles/c01-consumer.yaml` line 20); after a kill, the witness held the subject's partitions 31.8 to 44.7 s later in C10 and C01 C0 (`results/C10/2026-11-22.json` and `results/C01/` `reassignment.microseconds`); in C06 a successor Job was assigned 9.3 s after the first instance's pod ended (`results/C06/2026-12-03.json`, C0 repeat 2 timeline). Those suggest an instance cycle near 40 to 60 s and three instances inside 150 s of load. If a later instance never reaches 20 messages, it ends without its kill-intent row and the repeat is invalid, not a C04 finding. Evidence was taken under load on members' fresh connections in each case.
- D3. With 20 messages per instance, at least one automatic commit happens before each kill, so most partitions an instance held have a committed offset when the next owner takes them. Inference: `auto.commit.interval.ms` is 5000 (S6 line 139) and an instance processing at 200 ms per message (profile line 22) needs about 4 s of processing for 20 messages, plus the wait for messages to arrive; not measured. If it fails, `committed_never_processed` rises, as C01's kill-count-1 run showed (366 and 659 over five repeats, `results/C01/`), and the finding line records it; the verdict is unchanged. Evidence: none taken for C04; the C01 counts cited were taken under load on members' fresh connections.

## 8. Acceptance commands

- A1 (each pull request that changes .NET code or documentation): `./scripts/verify-dotnet.sh --tier sandbox`, recorded as a partial run with its two exclusions (docs/agents/pull-requests.md "Verification gates", step 3), on the source the cold review cleared; and `npm run check:docs`.
- A2 (`c04-scenario`): a script extracts the YAML block under "3B.1 Exact content of `scenarios/C04/expected.yaml`" from `items/651/plan-c04-run.md` at the approved commit, without the fence lines, to a file outside the repository; `cmp scenarios/C04/expected.yaml <that file>` prints nothing.
- A3 (each): `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base BASE_SHA --head HEAD_SHA --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` (BASE_SHA is the merge base of the pull request with `main`; HEAD_SHA its head), its output recorded in the PR implementation notes.
- A4 (`c04-workflow`): `python3 -m pytest infra/scripts/phase/tests infra/scripts/tests -q`; `bash infra/scripts/lifecycle/check-offline.sh`; `cmp .github/workflows/scenario.yml docs/operations/workflows/scenario.yml.txt`.
- A5 (`c04-member`, `c04-verifier`): `python3 -m pytest charts/parchwell/tests -q`.
- A6 (each): the hosted `.NET verification` check green on the final head.
- Z-A1 (`c04-sizing`): `cmp .github/workflows/verifier-c5-sizing.yml docs/operations/workflows/verifier-c5-sizing.yml.txt` prints nothing.
- Z-A2 (`c04-sizing`): a script reads the matrix and prints N rows, each shard name and target SHA-256 equal to M3's handoff, and prints the `source_sha` default and the line 176 check, both equal to S.
- Z-A3 (`c04-sizing`): `git diff --name-only <merge base>` lists only the files of 2.5; `git diff` of the workflow shows no change to `on:`, `permissions:`, `if:`, `timeout-minutes` or any step other than the pin; an ASCII scan finds nothing.

## 9. Sources

Documentation tools used: Microsoft Learn MCP server (`microsoft_docs_fetch`) for S1 and S2; Context7 (`query-docs`, library `/confluentinc/librdkafka`, which served current documentation and not v2.16.0), then the raw files at tag v2.16.0, for S6 and S8; the raw Kubernetes page at the blueprint's pinned commit for S7. Each read 2026-12-04.
- S1. Microsoft Learn, [Apache Kafka client configurations for Azure Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations), librdkafka "Consumer only" table: `session.timeout.ms` default 45000, recommended 30000, constraint of 6000 to 300000 (the page writes the range with a dash), "Increase if you see frequent rebalancing"; `heartbeat.interval.ms` 3000, "Don't change this value".
- S2. Microsoft Learn, [Apache Kafka troubleshooting guide for Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-troubleshooting-guide), "No records received": "consumers don't get any records and constantly rebalance. There's no exception or error when it happens"; "Make sure that your `request.timeout.ms` is at least the recommended value of 60000 and your `session.timeout.ms` is at least the recommended value of 30000. Having these settings too low could cause consumer time-outs, which then cause rebalances (which then cause more time-outs, which cause more rebalancing, and so on)".
- S6. librdkafka v2.16.0 [CONFIGURATION.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md): line 24 `debug`, "A comma-separated list of debug contexts to enable", contexts including `cgrp`, "Consumer: consumer,cgrp,topic,fetch" (raw file at the tag, read 2026-12-04 in revision 3); line 130 `partition.assignment.strategy` default `range,roundrobin` and "Cooperative and non-cooperative (eager)strategies must not be mixed"; line 131 `session.timeout.ms` default 45000, "If no hearts are received by the broker for a group member within the session timeout, the broker will remove the consumer from the group and trigger a rebalance"; line 132 `heartbeat.interval.ms` default 3000; line 139 `auto.commit.interval.ms` default 5000; line 191 `request.timeout.ms` is "P" (producer); line 206 `auto.offset.reset` default `largest`.
- S7. Kubernetes documentation, [Pod Lifecycle](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/), kubernetes/website at commit 38552b318453cbf9e282f36262a6f163bb7a8017 (the commit of blueprint S54), `content/en/docs/concepts/workloads/pods/pod-lifecycle.md` lines 116 to 117: `Succeeded`, "All containers in the Pod have terminated in success"; `Failed`, "All containers in the Pod have terminated, and at least one container has terminated in failure."
- S8. librdkafka v2.16.0 [INTRODUCTION.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/INTRODUCTION.md) lines 1646 to 1655, "Auto offset reset": "If there is no committed offset available, or the consumer is unable to fetch the committed offsets, the policy of `auto.offset.reset` will kick in"; `latest`, "start consuming the next message to be produced to the partition".
- Repository: docs/blueprint.md ADR-017, ADR-019, ADR-020, ADR-022 with Amendment 1, section 12 (lines as in section 1); the code and docs cited in sections 1 to 3 at the base commit; `results/` files named in section 7.

Confirmed and inferred. Confirmed by a cited source: S1's range and recommendations; S2's statements; S6's defaults, the `cgrp` debug context and the session-timeout removal; S7's phase definitions; S8's reset rule. Inferred, and labelled so where used: that the baseline strategies revoke the witness's partitions on every rebalance (3B.1); that only the `session.timeout.ms` half of S2 applies to a librdkafka consumer (3B.1); the instance cycle and commit timing of D2 and D3.

## 10. Plan-check answers

- (a) Steps whose effort scales with a number unknown at planning time: the mutation sizing of 3D.7, whose shard count N is known only at S (M3). Its caps are Hari's decision on Q9: one sizing dispatch with a ceiling of N times 50 job-minutes (M5); no re-cut, re-measurement or capacity raise without his decision (M6, exhaustion action: hand off to Hari); the `c04-verifier` implementer stops at the first measurement (M3, `push -wip and hand off to the next session`). The acceptance campaign is capped at one dispatch of each workflow (M11). Cold-review rounds follow docs/agents/pull-requests.md rule 8's budget. No other step is runtime-sized: S is fixed at 3 and repeats at 5.
- (b) Stricter than the parent: no approved parent plan exists for C04 beyond the split entry. Against ADR-022 Amendment 1, 3D.3 adds no check; it fixes the instance order rule (start snapshot, then `registered_utc`), which Amendment 1 leaves open, and maps its failure to the existing `consumer_start_assignment_invalid`. 3C.2's end confirmation requires pod phase `Failed` or `Succeeded` with a `terminated` container state, which Amendment 1 leaves to the workflow (Hari's Q10). 3D.5's bound at the earliest registration is Hari's Q5 (a).
- (c) Tests depending on code, data or behaviour neither on `main` nor in the pull request: `c04-sizing`'s Z-A2 and `c04-verifier`'s V14 depend on S, N and the sizing run's receipts, produced between the pull requests by M3 and M5, and on the 3D.8 rule accepting them; V15 to V21 test that rule on synthetic sources and receipts built by the existing harness, so they depend on nothing outside `main` and the pull request; `c04-workflow` and `c04-verifier` tests otherwise use fakes and synthetic records only; D1 to D3 are deployment assumptions with no offline test, accepted by Hari (section 7).

## 11. Open questions for Hari

None.

## 11a. Questions answered by Hari

From [decision 7406390957](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406390957) and [decision 7406395627](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406395627), each the revision 2 recommendation:
- Q1, approval route: the #597 standing rule and label decision are adopted on #651 (section 1). A revision whose newest fresh check states `Blocking findings: none`, with this section 11 `None`, is approved; the control session records it.
- Q2, kill count: `20` per subject instance (3A.1).
- Q3, subject instances in C0: `3` (3A.1).
- Q4, witness session timeout in C1: subject `6000`, witness baseline `30000`; no ADR-022 amendment.
- Q5, expected outcome: (a) every member's `rebalance_events` bounded at the earliest registration plus the window (3D.5); (b) "no records" is not part of the loop test, C1 records are their own line, and the text states the scope of a `confirmed` (3B.1); (c) loop threshold revoked + lost >= `2`; (d) H1 a separate line, H2 recorded, H3 decides, `untestable` when no loop at 6000; (e) every member logs `debug: cgrp` (3A.1, 3A.2).
- Q6, C0 budget: reserve `worst_case_seconds("C04")` rounded up to 100 s, phase budget reserve + 2800 s; `timeout-minutes: 360` unchanged; 60 s end-confirmation cap and 1 s poll (3C.2, 3C.5).
- Q7, D1 to D3 accepted by name; no smoke run (section 7).
- Q8, dispatch: one `scenario.yml` dispatch with scenario `C04` on `main` by the control session, after all pull requests merge and the mutation acceptance of 3D.7 passes; a second is Hari's decision.
- Q9, mutation route: 3D.7 M3 to M11 and pull request `c04-sizing` (2.5); #650 decision 7338367948 point 5 adopted (M8).
- Revision 3 handoff, [decision 7406982569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406982569): one more revision and check beyond the cap (point 1); the C04 receipt rule in the checker (point 2, 3D.8); the blueprint `debug` sentence for every scenario that declares `debug` contexts (point 3, 2.4 item 8); `PhaseCandidateCodec.cs` out of scope (point 4); the two M11 dispatches with `suite` `full` (point 5); Q8's "all four pull requests" read as all five (point 6).
- Q10, end confirmation: pod phase `Failed` or `Succeeded` with a `terminated` container state within 60 s; no exit-code requirement (3C.2 I2).

## 12. Deferred work

- Verdict pull request (split entry 7). Not on this plan's path. Responsible: a later session on a child for entry 7, after the C04 run, under [#597 decision 7254869823](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7254869823) point 1. Prerequisites: the C04 dispatch (Q8) and mutation acceptance (M11). Gate it blocks: publication of a C04 result.
- Mutation sizing, records and acceptance for `c04-verifier`. On the verdict path. Not deferred preparation: the route, caps and exhaustion actions are in 3D.7, and only execution waits for its stage. The sizing dispatch (M5) waits for S, which exists only once `c04-verifier`'s targets are in reviewed form (M3), and for `c04-sizing` to merge; the acceptance campaign (M11) waits for `c04-verifier` to merge. Responsible: the `c04-verifier` implementing session (M1 to M3, M7 to M10, including the 3D.8 rule), the `c04-sizing` implementing session (M4), the control session (M5, M11), Hari (M6 decisions). Workload bounds and exhaustion actions: as in 3D.7. Completion evidence: a passing acceptance campaign on `main` that includes the `c04-verifier` merge. Gate it blocks: the C04 `scenario.yml` dispatch (Q8) and the C04 evidence pack.
- Kubernetes restart back-off (first half of K-09). Not tested, by #597 decision 7235680921 point 4; the expected outcome states it. No session.

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope of this plan, the 3D.8 rule included; at 3D.7 M3 (first measurement), M6 (re-cut or capacity), M8 (`check` rejects the filled records for a reason they do not explain) and M10 (`check` not `qualified`); when a mutation target source changes after S; when `check` reports a target re-measurement for `c04-member` or `c04-scenario` (3A.5); when `worst_case_seconds("C04")` differs from 9151 (W9); or when a fixture change falls outside the standing fixture rule.

## 14. Size estimate

Estimates, 2026-12-04, by analogy with the C06 pull requests of the same kind (#657, #672, #673, #674), not measured; size is reported, not enforced.
- `c04-member`: about 14 files, about 520 changed lines.
- `c04-scenario`: about 6 files, about 230 changed lines.
- `c04-workflow`: about 15 files, about 900 changed lines.
- `c04-sizing`: 3 files; changed lines about 3 times N plus 10 in the workflow and its copy each, and about 10 in the sizing document (N is known at M3).
- `c04-verifier`: about 18 files, about 900 changed lines, plus the M7 records, whose size scales with N, plus the 3D.8 rule: about 150 to 300 lines in `c5_runtime.py` and 300 to 400 lines in `test_c5_runtime.py`. Basis for the last: the C06 prototype's checker change, +308/-36 in `c5_runtime.py` and +394 in `test_c5_runtime.py` (`items/650/plan-c06-run.md` at `70704a60`, section 14), less the runner transition C04 does not need.
