Revision: 3

Changes since revision 2 (`46b5a963a6a343edae1b8f030cbb9991f35a806a`), applying Hari's [decision 7463503844](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/806#issuecomment-7463503844) on the [decision request 7463442530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/806#issuecomment-7463442530):
- Point 1: H3 compares C1 with C0; it is contradicted only by a rebalance or consumer error before the stop in C1 with none of that kind before the stop in C0 (3B.1, section 1a). H1, H2 and the verdict rule are unchanged; 3B.1 is now the decided content, no longer a proposal.
- Point 3: 3D.7 K3 and K4 replaced with the literal texts of the request (revision 2 check finding 6).
- Point 6: the revision 2 check's P2-1 (3D.6 M4), P2-2 (6.4 V10) and P2-3 (3E.2) written in as given.
- Points 2, 4 and 5: section 11 states `None`; the answers are in section 11a; D1 is accepted by name (section 7); the dispatches are in section 11a and section 12.

This revision applies Hari's answers. It changes a verdict rule and a contract, so it gets one fresh check (docs/agents/factory.md "Item lifecycle" step 1; `plan-pr` skill step 5).

# c02-run: C02 scenario, workflow, verifier and rehearsal

This plan covers C02 ("`heartbeat.interval.ms` changed from default") as one ordered set of five pull requests: `c02-member` (the setting, the every-member settings, the scenario definition and the worker, chart and loader admission), `c02-scenario` (the expected outcome and the load generator admission), `c02-workflow` (the scientific workflow runs C02 with C18's pod-delete stop, and C02 enters the rehearsal gate), `c02-verifier` (the verifier admits C02, checks every member's settings, and emits the takeover, steady-run and rejoin evidence), and `c02-rehearsal` (the local rehearsal runner emulates the pod delete, and the rehearsal workflow takes C02). Together they let one rehearsal and then one dispatch of `scenario.yml` produce a judged C02 run; no pull request dispatches anything or publishes a result.

The expected outcome, every hypothesis, decision rule, threshold and verdict rule, the workflow changes, the mutation route and every dispatch are Hari's; he decided them in decision 7463503844 (section 11a). This plan decides none of them.

Base commit: `main` at `f1b7237e17a79a6ac32c27c0920c864ae483857d`. Every repository citation below is read at that commit unless another ref is named. The readers of this plan read the same files at `caa131bf70e2bf400f3acd396fa7e08e03a607d1`; `git diff --stat caa131bf70e2bf400f3acd396fa7e08e03a607d1 f1b7237e17a79a6ac32c27c0920c864ae483857d` lists only `docs/operations/factory-braintrust.md` and six files under `tests/Parchwell.Producer.Tests/Abrupt/` (pull requests #804 and #805), none of which this plan cites or changes.

## 1. Goal and authority

Goal. After the five pull requests merge, a rehearsal of C02 passes on the merged `main` commit, and a dispatch of `.github/workflows/scenario.yml` with scenario `C02` runs five repeats of C0 (every member at the baseline `heartbeat.interval.ms` 3000) and five of C1 (every member, witness included, at `heartbeat.interval.ms` 10000). In each repeat the workflow deletes the subject's pod 60 s after the start line and the subject leaves with `Close`. The verifier judges both members, times the witness's takeover of the subject's partitions, counts each member's partition events and consumer errors before the stop, and records what the witness's commit callbacks returned between the stop and the takeover. The judge and archive carry the result to an evidence pack that `scenarios/C02/expected.yaml` assesses. Today none of this runs:
- No `scenarios/C02/` exists. The loader treats C02 as an item without `consumer_processing` (`src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs` lines 29 to 35).
- The override policy admits `heartbeat.interval.ms` only as an omission, for C08 only (`src/Parchwell.Kafka/Configuration/KafkaScenarioOverrideSetting.cs` line 144, the omission constructor at lines 57 to 62), and the worker accepts only `session.timeout.ms`, `max.poll.interval.ms` and `enable.auto.offset.store` (`src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingPlan.cs` lines 44 to 50).
- The worker gives the witness no configuration setting: `ConsumerSettings = subject ? ... : new Dictionary<string, string>(StringComparer.Ordinal)` (`ScenarioConsumerProcessingPlanSource.cs` lines 54 to 56), and the verifier expects the witness at the baseline (`src/Parchwell.Verifier/Common/Consumer/ScenarioConsumerVerificationPlanSource.cs` lines 32 to 35).
- The worker, load generator, chart, workflow, archive, verifier and rehearsal runner admit C01, C03, C04, C06, C10 and C18 only (section 2 cites each list).
- The rehearsal runner cannot emulate a pod delete: `kubectl delete pod` matches no dispatch form and returns 97 (`infra/scripts/phase/rehearsal.py` lines 167 to 192), and the C18 watch and log stream start `kubectl` outside `Phase.run` (`infra/scripts/phase/consumer_repeat.py` lines 508 to 512; `docs/operations/rehearsal.md` line 39).

Authority, in creation order (catch-up of #806 and its parent #794 on 2026-12-06 with `scripts/decision-log.py --issue 806 --issue 794`, exit 0):
- The issue body of #806: split entry 2 of #794 ("C02: setting, every-member settings, pod-delete rehearsal support and gate entry, verifier, admission, scenario and expected outcome"); predecessor #802 merged; the question; read [control session note 7461519262](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461519262) and resolve it with sources (section 3E); carry the `Repeat timeline:` field; add C02 to the rehearsal runner, `REHEARSAL_GATED` and the rehearsal workflow's input before its first dispatch; the expected outcome, hypotheses, decision rules, verdict, every dispatch and every protected-path merge are Hari's; open points go under "Open questions for Hari"; planning by Claude Code with this skill.
- [Decision 7462806754](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/806#issuecomment-7462806754) on #806 links and adopts, as written on #794: [7460439937](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7460439937) (the standing decision [#499 7234963031](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/499#issuecomment-7234963031), all four points: label as plan approval, literal in-scope fixes, what still goes to Hari, implementing tool); [7461393530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461393530) (the seven answers: point 3, C02's changed value `heartbeat.interval.ms` 10000 with `session.timeout.ms` 30000; point 6, rehearsal entry before the first dispatch; point 7, the narrowing); [7461431864](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461431864) (the #794 label covers every child); [7461519041](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461519041) (C02 stays in the batch).
- [#794 decision 7461409221](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461409221) (split entry 1 starts) is not adopted on #806; it is context only.
- [decision 7463503844](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/806#issuecomment-7463503844) on #806: Hari's answers to Q1 to Q5 of revision 2 and the adoption of the revision 2 check's design fix and three plan-text fixes (section 11a).
- docs/adr/ADR-022.md: the decision (lines 16 to 75), Amendment 1 (C18's "Stop", "Takeover timing", "Consumer errors", "Rebalance count", "Configuration fidelity" and "Invalid run"), and Amendment 2 (lines 107 to 146): "Group settings" (every member of C02 runs the configuration's settings), "Members" (Amendment 1's "Takeover timing" applies to C02), "Configuration fidelity" (every member must match the configuration), "Invalid run", and the consequence that the plan states how its timeline and decision rules account for rejoins started by other group responses. docs/blueprint.md section 12, the C02 row (line 635) and the C02 note (line 654).

Evidence, not authority: [proposal revision 1](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7460519809) (C02 rows) and the control session note 7461519262; `results/C18/2026-11-29.md` line 1 (with `Close` at the baseline, takeover 0.230 to 2.986 s after the stop); `results/C04/2026-12-06.json` `truncated_witness_logs` (section 3A.1).

Label. `haripraghash` applied `ready-for-agent` to #806 at 2026-12-06T19:00:53Z (issue events, read 2026-12-06), after the decisions above; no comment accompanies it.

Approval route. Under docs/agents/factory.md "Control session" "Plan approval", this plan is reserved to Hari: its files include protected paths (`/scenarios/`, `.github/workflows/`, the verifier), it changes files under `/scenarios/` (reserved item 9), and it names runs of `scenario.yml`, which reaches Azure (reserved item 4). Point 1 of the standing decision makes a revision approved only when its newest fresh check states `Blocking findings: none` and section 11 states `None`; the control session records that approval. A run of `scenario.yml` still needs its own decision with Hari's thumbs-up (section 11a, Q5).

## 1a. Plan template

```
Item: C02 heartbeat.interval.ms changed from default
Hypothesis: as decided (3B.1; decision 7463503844 point 1): H1 takeover within the interval plus 5000 ms (C0 and C1); H2 detection before 4000 ms in every C0 repeat and after it in at least one C1 repeat; H3 no rebalance or consumer error before the stop in C1 that does not also occur before the stop in C0.
Decision rules: 3B.1 as decided, written into scenarios/C02/expected.yaml.
Configurations: C0 every member at the baseline heartbeat.interval.ms 3000; C1 every member at heartbeat.interval.ms 10000; session.timeout.ms 30000 (baseline) in both.
Fault injected: the workflow deletes the subject's pod 60 s after the start line; the subject leaves with Close (ADR-022 Amendment 1 "Stop").
Measures: reassignment, steady_run, witness_rejoin (detection time and kind, commit error codes), counts, shutdown_margin, consumer_errors, partition_events (3D.3; docs/operations/verifier-contract.md).
Repeats: 5 per configuration.
Repeat timeline: below.
Harness changes needed: the setting and every-member settings (3A), the workflow admission (3C), the verifier keys (3D), the rehearsal pod delete (3E.2).
Enforced checks: none new; the loader, worker and verifier checks of 3A.3, 3A.4, 3D.2 and 3D.3 extend existing checks to C02 and are listed in section 4.
Expected outcome file: scenarios/C02/expected.yaml (approved with this plan; decision 7463503844 point 1)
```

Repeat timeline (C0 and C1 are the same; only the members' heartbeat differs). Times run from the subject's apply; bounds are configured caps, not measurements.
- S1, S2: render (bound 120 s) and apply (bound 60 s) the subject, then the witness, with no wait (`consumer_repeat.py` lines 88 to 89). Each member's 360000 ms window starts at its own `Subscribe` (`scenarios/C02/scenario.yaml` 3A.1; ADR-022 "Stop and observation boundary").
- S3: readiness polls the member records every 5 s, capped at 300 s from the witness apply (lines 42 to 43), until both members hold disjoint assignments covering partitions 0 to 31. The start snapshot is taken here; `steady_run` counts from it (3D.3).
- S3a: read the subject's one running pod (bound 30 s, line 95), start the pod watch and log stream (lines 540 to 562).
- S4: the start line (Job deadline 150 s, line 92). `start_line_returned_at` is the runner time when S4 returns (lines 564 to 567).
- S4a: at `start_line_returned_at` + 60 s (line 81), delete the subject's pod (`--wait=false`, bound 60 s, line 97), on its own thread while S5 runs. The subject's stop and the witness's takeover fall here: C18 C0 took 0.230 to 2.986 s (`results/C18/2026-11-29.md` line 1); C1's bound under H1 is 15 s. The steady run is S3 to the stop, about 60 s plus S4's length: about 6 heartbeats per member at 10000 ms (estimate from the configured times, 2026-12-06). A member is removed for missed heartbeats only after `session.timeout.ms` 30000 without one (S6 line 131), three intervals at 10000.
- S5: the load generator (Job deadline 1140 s, line 93) offers 4 attempts per second for 150 s (`scenarios/profiles/c01-consumer.yaml`), so the stop falls inside the load and the witness consumes the subject's partitions under load after the takeover.
- S6: wait for the subject Job (remaining of 1800 s from its apply, line 91, plus the 90 s margin, line 57), collect (210 s, line 58); note `s6_ended_at`; S7 the same for the witness, whose window ends about 360 s after its `Subscribe`, after the load has ended; it closes, commits and writes its completion receipt.
- Stop evidence: the watch and log stream stop (25 s, line 96) and `pod-stop.json` is written; the end is confirmed only when a `terminated` event of the pod's uid arrived after the delete and no later than `s6_ended_at` (lines 587 to 602).
- S8: verify (Job deadline 750 s, line 94), with the completion deadline of 30000 ms (3A.1). Against the verifier's rules: every partition's committed frontier must reach its end offset E[p] (ADR-022 "Completion"); the witness's close after the load commits it, as in C18. The stop row, the takeover row and every `steady_run` and `witness_rejoin` row lie inside both members' windows only when the time from the witness's `Subscribe` to the return of the start line, plus 60 s, falls inside its 360 s window, and the 150 s load ends early enough for the witness to consume its last messages inside that window. The configured caps of S3, S3a and S4 (300 s, 30 s and 150 s, `consumer_repeat.py` lines 42, 95 and 92) allow longer. That the repeats fit is an inference from C18, which ran this timeline with five repeats in each configuration (`results/C18/2026-11-29.md` line 3), not a bound.
- Configured worst case of one repeat: `worst_case_seconds('C02')` 5097 s, as C18's (`test_consumer_repeat.py` line 1240), within the 5100 s reserve and the 7200 s phase budget (lines 40 to 41).

## 2. Scope

An ordered set of five pull requests under docs/agents/factory.md "Item lifecycle" step 3 "Split by scope". Each merges green on its own. Merge order: `c02-member`, `c02-scenario`, `c02-workflow`, `c02-verifier`, `c02-rehearsal`. `c02-rehearsal` is last because its rehearsal runs the verifier, which judges C02 only after `c02-verifier`. Each touches a protected path, so Hari merges each.

### 2.1 Pull request 1: `c02-member`

Files allowed to change:
1. `scenarios/C02/scenario.yaml` (new; section 3A.1, byte for byte).
2. `src/Parchwell.Kafka/Configuration/KafkaScenarioOverrideSetting.cs` line 144 (section 3A.2).
3. `src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs` and `src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs` (section 3A.3).
4. `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingPlan.cs` lines 44 to 50, `ConsumerProcessingOptions.cs` line 27, `ScenarioConsumerProcessingPlanSource.cs` lines 10 to 13 (doc), 26, 49 and 54 to 56 (section 3A.4).
5. `src/Parchwell.Enrichment/Parchwell.Enrichment.csproj`: one `Content` line for `scenarios/C02/scenario.yaml`, in the form of the C18 line.
6. `charts/parchwell/templates/_consumer.tpl` lines 2, 13 and 138; `charts/parchwell/templates/jobs.yaml` line 193; `charts/parchwell/values.schema.json` the `scenario_id` enums (lines 30 to 35 and 1193 to 1198), the consumer `if` (line 1234) and the stop-verify `if` (line 1229); `charts/parchwell/tests/test_consumer_chart.py` (section 3A.5).
7. Tests: `tests/Parchwell.Kafka.Tests/Configuration/ScenarioOverrideMetadataTests.cs` lines 36 and 66; `tests/Parchwell.Scenarios.Tests/` (one new file, `C02ConsumerProcessingDefinitionTests.cs`; and `ConsumerProcessingDefinitionTests.cs` lines 89 to 92, 168 to 188 and 225, `KillConsumerProcessingDefinitionTests.cs` lines 160 to 186 and `StaticConsumerProcessingDefinitionTests.cs` lines 105 to 108 under the fixture rule of section 5); `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/` (`ConsumerProcessingWorkerTests.cs` lines 63 to 67, one new file `ScenarioEveryMemberPlanSourceTests.cs`, and one new case in `ConsumerErrorRowTests.cs`); `tests/Parchwell.ArchitectureTests/DeploymentContracts/EnrichmentScenarioPackagingTests.cs` lines 17 to 22 and `ChartContractTests.cs` lines 36 to 41.
8. `docs/operations/scenario-contract.md` lines 91, 149, 151, 155, 157, 164 to 165, 179, 183, 186, 188, 189 and 192 to 199; `docs/operations/chart-contract.md` lines 11, 155, 163 and 169 (section 3A.6).
9. `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, only by what `renew` writes under section 3A.7.

### 2.2 Pull request 2: `c02-scenario`

Files allowed to change:
1. `scenarios/C02/expected.yaml` (new, protected; section 3B.1 byte for byte).
2. `src/Parchwell.LoadGen/Run/Input/LoadGenHostOptions.cs` lines 61 to 67: `or "C02"` joins the admission and the summary comment names C02.
3. `src/Parchwell.LoadGen/Parchwell.LoadGen.csproj` lines 28 to 36: one `Content` line for `scenarios/C02/scenario.yaml`, in the form of the C18 line.
4. `tests/Parchwell.LoadGen.Tests/Host/C03AdmissionTests.cs` lines 45 to 50, 64 to 69 and 95 to 100: the C02 cases of section 6.2.
5. `docs/operations/consumer-workflow.md` line 1: "C02 has its scenario and load generator input; its workflow admission, verifier and rehearsal come with pull requests 3 to 5 of the C02 split." appended as one sentence.
6. `c5-runtime-qualification.json`, only by what `renew` writes under section 3A.7.

### 2.3 Pull request 3: `c02-workflow`

Files allowed to change:
1. `.github/workflows/scenario.yml` and its byte copy `docs/operations/workflows/scenario.yml.txt` (protected; hard safety rule 8), only at the places of section 3C.1 (decision 7463503844 point 2).
2. `infra/scripts/lifecycle/check-offline.sh` line 82 (`'C02'` joins the pinned options list at the place section 3C.1 gives it in the workflow).
3. `infra/scripts/phase/phase.py` lines 26 to 34 (`SCENARIOS`), 36 (`CONSUMER_SCENARIOS`), 713 and 726 (the stop-verify pair), and 1809 to 1810 (`REHEARSAL_GATED` and its comment).
4. `infra/scripts/phase/consumer_repeat.py` line 61 (`STOP_SCENARIOS`), and the docstring at line 1 and the `__main__` print list at lines 1300 to 1302 if they name the stop scenarios.
5. `infra/scripts/phase/archive.py` lines 312, 315, 1734, 2327 and 2336; `infra/scripts/phase/archive_pack.py` line 40 (section 3C.4).
6. Tests: `infra/scripts/phase/tests/test_workflow.py` (lines 121, 138, 140, 164, 169, 171, 357, 365, 378, 391, 395, 397, 416, 671 and the SHA-256 pin of `scenario.yml` at line 874), `test_phase.py` (lines 1592, 1616, 1634, 1685 to 1689 and 2511 to 2516), `test_c06_static_smoke.py` line 411, `test_consumer_repeat.py` (lines 459, 1240, 1244, 1704, 1712, and a C02 subclass of `C18StopTests`, lines 629 to 916), `test_archive_consumer.py` (lines 129, 801 and 1064 to 1081), `test_archive_config.py` lines 347 to 349, `test_archive_pack.py` line 127.
7. `docs/operations/consumer-workflow.md` (lines 1, 28, 31, 37, 44, 55, 56 and 95) and `docs/operations/archive-smoke.md` (one C02 paragraph after line 109, in its form); `docs/operations/rehearsal.md` line 126 only: "C02 is gated from pull request 3 of the C02 split; until pull request 5 merges, its rehearsal cannot pass, so no C02 dispatch can start." appended as one sentence.

### 2.4 Pull request 4: `c02-verifier`

Files allowed to change:
1. `src/Parchwell.Verifier/Common/Consumer/ConsumerVerificationPlan.cs` lines 5, 57 and 63; `ScenarioConsumerVerificationPlanSource.cs` lines 11, 22 and 32 to 41; `ConsumerArtifactCodec.cs` doc comments at lines 14 to 15 and 26.
2. `src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs`: the two keys of section 3D.3 in `StopBlock` (lines 222 to 234) and their helpers.
3. `src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs` lines 38 to 64 (`CarriesStop` and one new predicate and key array), 100 to 112 (`expected`) and one new validator beside `ValidStopKeys` (lines 187 to 207); `src/Parchwell.Verifier/Common/Phase/PhaseWireCodec.cs` line 350; `src/Parchwell.Verifier/VerifierHostOptionsValidator.cs` lines 30 and 50 (messages); `src/Parchwell.Verifier/VerifierHostOptions.cs` lines 41 and 43 (doc comments).
4. `src/Parchwell.Verifier/Parchwell.Verifier.csproj` lines 31 to 33: one `Content` line for `scenarios/C02/scenario.yaml`.
5. Tests under `tests/Parchwell.Verifier.Tests/`: new file `Consumer/ConsumerHeartbeatJudgementTests.cs`; C02 cases in `Consumer/PhaseWireConsumerTests.cs` (lines 17, 31 and 103, the last two under the fixture rule), `Consumer/HostOptionsTests.cs`, `Consumer/ScenarioRebalanceVerificationPlanSourceTests.cs`, `Judge/ConsumerPhaseJudgeTests.cs` and `Host/ConsumerJudgeOptionsTests.cs` line 19.
6. `docs/operations/verifier-contract.md` lines 97, 128 and 136 (section 3D.5).
7. Mutation files, only as section 3D.6 sets: `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py`, `test_c5_runtime.py`, `c5-runtime-qualification.json`; `scripts/run-mutation-tests.py` lines 18 to 27 (`SLOW_FIRST`, ordering only); `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py` only in the three typed cohorts of `ConsumerPhaseEvidence.cs` (M3); `tests/Parchwell.Verifier.Tests/Mutation/c5-sizing-rows.json` only in commit S and removed again in the commit after it (M4); `docs/operations/verifier-mutation.md` (one section after line 373, "C02 measurement of two consumer targets") and `docs/operations/verifier-c5-sizing.md` (the "Current campaign" paragraph names the C02 campaign; the issue 651 paragraph moves under "Earlier consumer-verifier sizing runs").

### 2.5 Pull request 5: `c02-rehearsal`

Files allowed to change:
1. `infra/scripts/phase/rehearsal.py`: lines 3 and 29 (`SUPPORTED`), `HostProcess` (lines 101 to 123), `dispatch` (lines 167 to 192), `apply` (lines 219 to 264), `logs` (line 345) and `Rehearsal.repeat` (lines 679 to 684) (section 3E.2).
2. `.github/workflows/scenario-rehearsal.yml` and its byte copy `docs/operations/workflows/scenario-rehearsal.yml.txt` (protected): the option `- C02` in the `scenario` input (lines 12 to 16), and nothing else. Decided by [#794 decision 7461393530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461393530) point 6.
3. `infra/scripts/phase/tests/test_rehearsal.py` (lines 506 and 584, and the new tests of section 6.5) and `test_workflow.py` line 1027 (the rehearsal options); `BASE_WORKFLOWS` holds no pin of `scenario-rehearsal.yml` (`test_workflow.py` lines 870 to 877), so none changes.
4. `tests/Parchwell.Enrichment.Tests/Rehearsal/` one new test file `EnrichmentRehearsalHostStopTests.cs` (R5-T6).
5. `docs/operations/rehearsal.md` lines 39, 50, 58, 60 to 70, 92, 105, 115, 126 and "Limits" (section 3E.3).

Paths that must not change in any of the five: `infra/persistent/`, `infra/ephemeral/`, `infra/cluster/`, `results/`, every `expected.yaml` other than `scenarios/C02/expected.yaml`, every `scenario.yaml` other than `scenarios/C02/scenario.yaml`, `scenarios/profiles/`, `src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs`, `FrozenInventory.cs` and `KafkaSettingKeys.cs` (they already hold the C02 row and key: `BaselineSettingsCatalog.cs` lines 151 to 152, `FrozenInventory.cs` line 21, `KafkaSettingKeys.cs` line 238), `tests/Parchwell.Kafka.Tests/Configuration/ApprovedConfigurationContract.cs` and `tests/Parchwell.Scenarios.Tests/ApprovedScenarioConfigurationContract.cs` (each already pins `heartbeat.interval.ms` 3000 for C02, lines 76 and 74), `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs` and `ConsumerRecordCodec.cs` (the stop path and the registration marker already carry what C02 needs: section 3A.4), `docs/blueprint.md`, `docs/adr/`, every workflow under `.github/workflows/` other than `scenario.yml` (in `c02-workflow`) and `scenario-rehearsal.yml` (in `c02-rehearsal`), the mutation coordinator and companion workflows, `AGENTS.md` and `CLAUDE.md`. `src/Parchwell.Enrichment/`, `src/Parchwell.Scenarios/`, `src/Parchwell.Kafka/` and `charts/` change only in `c02-member`; `src/Parchwell.LoadGen/` only in `c02-scenario`; `src/Parchwell.Verifier*/` only in `c02-verifier`; `infra/scripts/phase/rehearsal.py` only in `c02-rehearsal`.

## 3. External contracts

### 3A. `c02-member`

#### 3A.1 Exact content of `scenarios/C02/scenario.yaml`

```yaml
schema_version: 1
id: C02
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
      heartbeat.interval.ms: 10000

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
      stop: {after_start_line_ms: 60000, shutdown_mode: close}
    C1:
      stop: {after_start_line_ms: 60000, shutdown_mode: close}
```

Why these values:
- C1 names only `heartbeat.interval.ms`. `session.timeout.ms` 30000, the value [#794 decision 7461393530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461393530) point 3 pairs with it, is already the baseline (`results/C18/2026-11-29.md` quotes the stop point: "Both members run the baseline, including session.timeout.ms 30000, heartbeat.interval.ms 3000"), and the resolver rejects an override equal to the baseline: `"no_op_override", "An override must change the baseline value."` (`src/Parchwell.Scenarios/Resolution/ScenarioResolver.cs` lines 110 to 111).
- The profile, window, deadline and stop time are C18's (`scenarios/C18/scenario.yaml`), so C02 C0 repeats C18 C0's stop with the same load, and its takeover can be read against C18's published values. `STOP_AFTER_START_LINE_SECONDS = 60` (`consumer_repeat.py` line 81) already serves every stop scenario.
- No `debug` contexts. The librdkafka `cgrp` log would name the reason of each rejoin, but the C04 run, which declared `debug: cgrp`, truncated the witness log at 1048576 bytes in 9 of its 10 repeats: `results/C04/2026-12-06.json`, `"truncated_witness_logs": {"C0": [1, 2, 4, 5], "C1": [1, 2, 3, 4, 5]}`, `"truncated_log_bytes": 1048576` (read 2026-12-06 from the file at the base commit). `kubectl logs --limit-bytes` keeps the start of the log, so the rejoin at about 60 s could be cut. Section 3E sets the evidence the verifier reads instead.

#### 3A.2 Override policy

`KafkaScenarioOverrideSetting.cs` line 144 becomes the integer-with-omission entry, in the form of line 143 (`session.timeout.ms`):
`new(KafkaSettingKeys.HeartbeatIntervalMs, 1, 3_600_000, [KafkaClientRole.EnrichmentConsumer], ["C02", "C08"], ["C08"], [NativeConfiguration, NativeSource]),`
The range 1 to 3600000 is librdkafka's (S6 line 132). C08 keeps its omission. The entry count is unchanged (`ScenarioOverrideMetadataTests.cs` line 18, 23 entries).

#### 3A.3 Loader

`ConsumerProcessingDefinitionReader.cs`:
- C02 is a stop item, as C18 is (lines 29 to 35).
- `ReadStopEntry` (lines 178 to 194) takes the item. For C18 the expected shutdown mode stays `close` for C0 and `dispose` for C1. For C02 it is `close` for C0 and for C1. Every other check of the entry is unchanged, including the literal 60000 and the error codes `consumer_processing_shape` and `consumer_processing_literal`.
- `ExpectedOverrides` (lines 154 to 162) gains `("C02", "C1") => ["EnrichmentConsumer:heartbeat.interval.ms=10000"]`; C02 C0 falls to `_ => []`.
- The window is 360000 and the deadline 30000 for C02, as for C18 (lines 59 to 62).
- The definition carries one new boolean, true for C02 only and false for every other item, that states the configuration's `EnrichmentConsumer` settings apply to every member (ADR-022 Amendment 2 "Group settings"). Its name and placement on `ConsumerProcessingDefinition` (`ScenarioContracts.cs` lines 163 to 171) are the implementer's. The worker (3A.4) and the verifier plan source (3D.2) read it; neither keeps its own list of such items. Its doc comment cites ADR-022 Amendment 2 "Group settings".
- `ScenarioContracts.cs` doc comments at lines 154 to 161 and 179 name C02.

#### 3A.4 Worker

- `ConsumerProcessingPlan.cs` lines 44 to 50: the accepted-key switch gains `heartbeat.interval.ms`, an integer from 1 to 3600000 inclusive, parsed as the other integer keys are. Any other key stays `consumer_setting_not_supported`. No new cross-check between `heartbeat.interval.ms` and `session.timeout.ms` is added (the existing `max.poll.interval.ms` check, line 54, is unchanged).
- `ConsumerProcessingOptions.cs` line 27 and `ScenarioConsumerProcessingPlanSource.cs` line 26: `or "C02"` joins the admission.
- `ScenarioConsumerProcessingPlanSource.cs` line 49: `RecordsConsumerErrors` is true for C02, as for C18 (ADR-022 Amendment 1 "Consumer errors").
- `ScenarioConsumerProcessingPlanSource.cs` lines 54 to 56: when the definition's every-member flag (3A.3) is true, the witness's `ConsumerSettings` are built exactly as the subject's are (the resolved `EnrichmentConsumer` settings whose `Override` is not null). Otherwise the witness keeps the empty dictionary. The stop (line 38), group instance ID (lines 50 to 52) and debug contexts (line 53) are unchanged. The doc comment at lines 10 to 13 states the C02 exception.
- The registration marker needs no change: it records the `ConsumerConfig` after the plan is applied (`ConsumerRecordCodec.cs` lines 17 to 18 and 30; `ConsumerProcessingWorker.cs` lines 46 to 47 and 55), so the C1 witness's marker records `heartbeat.interval.ms` 10000 once its plan carries it.

#### 3A.5 Chart

`_consumer.tpl` line 2 lists `C02` in `consumerScenarios`, in sorted position (`C01 C02 C03 C04 C06 C10 C18`), and the fail messages at lines 13 and 138 name C02. `jobs.yaml` line 193 becomes `(has $.Values.scenario_id (list "C18" "C06" "C02"))`, so the C02 verify Job takes `consumer_subject_process_end_utc` and `consumer_subject_pod_uid`. `values.schema.json`: `C02` joins the two `scenario_id` enums in sorted position, the consumer `if` (line 1234) and the stop-verify `if` (line 1229, `["C18", "C06", "C02"]`). The chart passes no Kafka setting to a member (`_consumer.tpl` lines 113 to 120; `docs/operations/chart-contract.md` line 159), so no settings plumbing changes.

#### 3A.6 Documentation

`docs/operations/scenario-contract.md`: C02 joins each list at lines 149, 151, 155, 157, 183, 186, 188 and 189; lines 164 to 165 gain the rows `| stop.after_start_line_ms, C02, both configurations | 60000 |` and `| stop.shutdown_mode, C02 | close for C0 and C1 |` in the table's form; line 91 states that `heartbeat.interval.ms` is an integer override from 1 to 3600000 for C02 and an omission for C08; line 179 gains, after its first two sentences: "In C02 every member, the witness included, runs the configuration's `EnrichmentConsumer` replacements (ADR-022 Amendment 2, \"Group settings\")."; the table at lines 192 to 199 gains `| C02 | none | EnrichmentConsumer heartbeat.interval.ms: 10000 |` after the C01 row. `docs/operations/chart-contract.md` lines 11, 155, 163 and 169 name C02 where they name C18.

#### 3A.7 Mutation runtime qualification

`c02-member` and `c02-scenario` change shared inputs of the consumer mutation targets (the loader, the packaged scenario files and consumer tests; `c5_runtime.py` lines 554 to 561 add each `scenarios/...` Content line) and no target. After the cold review clears the pull request, the implementer runs A3 at the head. WHEN it reports only shared inputs, THEN it runs `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renew --head HEAD_SHA --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --basis "C02 admission (issue 806, items/806/plan-c02-run.md): shared inputs only; no consumer target changes."` and commits what it writes, and A3 then reports `qualified`. WHEN A3 reports a target re-measurement, THEN the implementer stops (section 13).

### 3B. `c02-scenario`

#### 3B.1 Exact content of `scenarios/C02/expected.yaml`

This is the content Hari decided in [decision 7463503844](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/806#issuecomment-7463503844) point 1: H1, H2 and the verdict rule as revision 2 proposed, and H3 comparing C1 with C0. It reads only the existing `counts` and `reassignment` and the two keys of section 3D.3. The implementer commits it byte for byte.

```yaml
schema_version: 1
id: C02
subject: >-
  Microsoft recommends heartbeat.interval.ms 3000 for Event Hubs, "keep
  default", with the note "Don't change this value", and gives no reason.
  Apache Kafka's client documentation says heartbeats facilitate
  rebalancing when consumers join or leave the group, and that the interval
  can be adjusted lower to control the expected time for normal
  rebalances. librdkafka v2.16.0 starts a member's rejoin from a heartbeat
  response that reports a rebalance in progress, and not from an offset
  commit response that reports the same.

assessment_rules:
  counted_repeats: complete_valid only; H1 and H2 also require reassignment.microseconds not null
  repeats_per_configuration: 5
  replacements: 0
  evidence: >-
    The verifier consumer block of each repeat: status, counts, reassignment,
    steady_run and witness_rejoin (docs/operations/verifier-contract.md).
    Reassignment runs from the subject's stop_observed row to the first
    assigned row of the witness that holds the subject's partitions; it is
    null when the members ran on different nodes. steady_run counts each
    member's partition_event and consumer_error rows after the start
    snapshot and before the subject's stop_observed row.
    witness_rejoin.detection_microseconds runs from the stop_observed row to
    the witness's first revoked or lost row after it, and
    witness_rejoin.detection_event says which; a heartbeat response that
    reports a rebalance in progress gives revoked, and a response that
    reports error 22 or 25 gives lost. witness_rejoin lists the error codes
    of the witness's commit callbacks from the stop to that row and from it
    to the takeover.
  stop_point: >-
    The workflow deletes the subject's pod 60000 ms after the start line,
    with the chart's 30 s termination grace. The subject treats
    ApplicationStopping as the stop request, finishes the message in
    progress, appends a stop_observed row, calls Close and Dispose, and
    writes a stop receipt (ADR-022 Amendment 1). Every member runs
    heartbeat.interval.ms 3000 in C0 and 10000 in C1, with
    session.timeout.ms 30000, enable.auto.commit true and
    auto.commit.interval.ms 5000 (ADR-022 Amendment 2).
  window_policy: >-
    The takeover bound is heartbeat.interval.ms plus 5000 ms for the
    rebalance after the witness learns of it; the 5000 ms is a policy value,
    not a measurement. The detection threshold of H2 is 4000 ms: the 3000 ms
    baseline interval plus 1000 ms for the revoked callback to reach the
    witness's record; the 1000 ms is a policy value, not a measurement.

configurations:
  C0:
    H1_takeover_within_interval_bound:
      question: >-
        With Close at heartbeat.interval.ms 3000, does the witness hold the
        subject's partitions within the interval plus the rebalance
        allowance?
      holds_when: >-
        All 5 repeats complete_valid, and in each reassignment.microseconds is
        not null and < 8000000.
      contradicted_when: >-
        All 5 repeats counted, and in at least one reassignment.microseconds is
        >= 8000000.
      otherwise: inconclusive
  C1:
    H1_takeover_within_interval_bound:
      question: >-
        With Close at heartbeat.interval.ms 10000, does the witness hold the
        subject's partitions within the interval plus the rebalance
        allowance?
      holds_when: >-
        All 5 repeats complete_valid, and in each reassignment.microseconds is
        not null and < 15000000.
      contradicted_when: >-
        All 5 repeats counted, and in at least one reassignment.microseconds is
        >= 15000000.
      otherwise: inconclusive
    H2_detection_follows_interval:
      question: >-
        Does the witness learn of the subject's leave later at
        heartbeat.interval.ms 10000 than a 3000 ms interval allows, while at
        3000 it learns of it within that bound?
      holds_when: >-
        All 5 repeats of C0 and of C1 counted; in each C0 repeat
        witness_rejoin.detection_microseconds is not null and < 4000000; and in
        at least one C1 repeat it is not null and >= 4000000.
      contradicted_when: >-
        All 5 repeats of C1 counted, and in each C1 repeat
        witness_rejoin.detection_microseconds is not null and < 4000000.
      otherwise: inconclusive
    H3_steady_run_quiet:
      question: >-
        At heartbeat.interval.ms 10000, does the group run without a
        rebalance or a consumer error before the stop that does not also
        happen at the default 3000?
      kinds: >-
        A repeat shows a rebalance when steady_run assigned + revoked + lost
        of either member is >= 1, and a consumer error when steady_run
        consumer_errors of either member is >= 1.
      holds_when: >-
        All 5 repeats of C1 complete_valid, and in each every steady_run count
        of both members is 0.
      contradicted_when: >-
        All 5 repeats of C0 counted, and for at least one kind, at least one
        counted C1 repeat shows that kind and no counted C0 repeat shows it.
      otherwise: inconclusive
  both:
    commit_rejoin_signal:
      mode: finding
      when: >-
        In at least one counted repeat, witness_rejoin.detection_event is lost,
        or witness_rejoin.commit_error_codes_to_detection or
        commit_error_codes_after_detection contains 22 or 25.
      text: >-
        In that repeat the witness's rejoin may have started from a response
        that reported ILLEGAL_GENERATION (22) or UNKNOWN_MEMBER_ID (25), which
        librdkafka v2.16.0 handles by marking the assignment lost and
        rejoining, from a heartbeat or an offset commit response, rather than
        from a heartbeat that reported a rebalance in progress. The commit
        codes in each window show whether a commit carried such a code; a code
        after the detection row can also come from the witness's own commits
        during the rejoin. It is reported on its own line with the repeats
        concerned, and H2 is read with it.
    commit_rebalance_in_progress:
      mode: recorded_only
      value: >-
        Per repeat, whether either commit_error_codes list of witness_rejoin
        contains 27 (REBALANCE_IN_PROGRESS), which librdkafka v2.16.0 does not
        act on in a commit response.
    steady_run_c0:
      mode: recorded_only
      value: steady_run per member per repeat in C0, the baseline H3 compares with
    reassignment:
      mode: recorded_only
      value: reassignment.microseconds per repeat
    detection:
      mode: recorded_only
      value: witness_rejoin.detection_microseconds and detection_event per repeat
    committed_never_processed:
      mode: finding
      when: >-
        In at least one counted repeat, counts.committed_never_processed >= 1.
      text: >-
        A message was marked done without being processed. With
        auto.offset.reset latest, a subject partition that had no committed
        offset when the subject stopped is reset to latest when the witness
        takes it over, as in C18's result (inference from the baseline). It is
        reported on its own line, with the partitions concerned, and does not
        change the verdict.

verdict:
  confirmed_when: >-
    H1 holds in C1, and H2 holds or H3 is contradicted: changing the value
    had an observed cost, a later takeover or a rebalance or error in a
    steady run.
  contradicted_when: >-
    H1 holds in C1, H2 is contradicted and H3 holds: changing the value had
    no observed cost in this setup.
  no_verdict_when: neither of the above; the run is investigated, not published.
  smoke_run: never published as a result; it gives no verdict.
  separate_lines: >-
    H1 in C0, the reassignment and detection values, steady_run in C0, the
    commit_rejoin_signal finding, the commit_rebalance_in_progress values and
    the committed_never_processed finding are published on their own lines
    and do not change the verdict, except as H2's reading notes.
  text_must_state:
    - The stop point and window policy in assessment_rules.
    - The workload is synthetic and its load lasts 150 s, the same as C18's.
    - Every other heartbeat value, and a heartbeat against a session.timeout.ms
      near its 6000 floor, are not tested (docs/blueprint.md section 12, C02
      note).
    - Microsoft gives no reason for "Don't change this value", so the verdict
      judges an observed cost of one change, not Microsoft's reason.
    - Takeover after a Close stop is the only leave tested; a member that ends
      without Close, which C18 C1 measured, is not repeated here.

sources:
  - https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations
  - https://github.com/apache/kafka/blob/57babd98dbd6c80b55d98790ec29f25ff88bc09e/clients/src/main/java/org/apache/kafka/clients/CommonClientConfigs.java
  - https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md
  - https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_cgrp.c
  - https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka.h
```

The H2 threshold has a modelled chance of a false `contradicted`. Inference, not a measurement: if the witness learns of the leave at its next heartbeat, and the stop falls at a uniformly random point of the interval, the chance that all five C1 repeats detect before 4000 ms is 0.4 to the fifth power, 0.01024, and so the chance that H2's C1 part holds is 0.98976 (computed by script, 2026-12-06). Under the same model every C0 detection falls below 3000 ms plus the callback delay. So H2 tests the heartbeat model more than it discriminates between outcomes: it is contradicted only if detection at 10000 is as fast as at 3000, for example because something other than the heartbeat starts the rejoin. The model ignores the join and callback delays. Hari adopted H2 with this stated (decision 7463503844 point 1).

#### 3B.2 Load generator admission

`LoadGenHostOptions.cs` line 67 admits `"C02"` for phases C0 and C1 with configuration equal to phase, as it does C18. The load is C18's profile, `profiles/c01-consumer.yaml` (4 attempts per second for 150 s).

### 3C. `c02-workflow`

#### 3C.1 Workflow (decision 7463503844 point 2)

At each place `.github/workflows/scenario.yml` names C18 for the consumer route, C02 is added with the same value, and the artifact names use `c02`:
- lines 11 to 24: the option `- C02` after `- C04` (the last consumer option), so `test_workflow.py` line 671's `options[:10]` keeps its slice;
- line 85: the probe `PARCHWELL_PHASE` condition gains `|| inputs.scenario == 'C02'`;
- lines 233, 243 and 260: the probe upload names gain `inputs.scenario == 'C02' && 'c02-C0' ||` before the C18 term;
- line 301: the `full-C0` skip gains `&& inputs.scenario != 'C02'`;
- line 544: the `full-C3` `PARCHWELL_PHASE` condition gains `|| inputs.scenario == 'C02'`;
- line 578: the case list gains `C02` (`B04|B10|C03|C10|C01|C18|C06|C04|C02)`);
- lines 721, 731 and 748: the full-C3 upload names gain `inputs.scenario == 'C02' && 'c02-C1' ||`.

No trigger, permission, environment, `timeout-minutes` or other job change. The `require-rehearsal` step (lines 106 to 111) is unchanged. The committed copy stays byte-equal. `check-offline.sh` line 82 lists `'C02'` at the same place. The scientific run ID is `c02-<run_id>-<run_attempt>`.

#### 3C.2 Phase and repeat

`phase.py`: `SCENARIOS` gains `"C02": {"C0": "C0", "C1": "C1"}`; `CONSUMER_SCENARIOS` gains `"C02"` in sorted position; lines 713 and 726 take `("C18", "C06", "C02")`; `REHEARSAL_GATED` becomes `("C01", "C03", "C10", "C04", "C02")` and the comment at line 1809 cites this plan. `consumer_repeat.py` line 61: `STOP_SCENARIOS = ("C18", "C06", "C02")`. C02 then takes C18's repeat unchanged: S3a, S4a, S6's stop note and `stop_end` (lines 540 to 602), `SUCCESSOR_SCENARIOS`, `INSTANCE_SCENARIOS` and `PAUSE_SCENARIOS` unchanged, and `budget()` gives C02 the default 7200 s phase and 5100 s reserve (lines 40 to 41, 200 to 216). `stop_write` (line 655) writes dialect `c18_pod_stop` for C02, because C02 has no `c06` state.

Gate in this pull request. With C02 in `REHEARSAL_GATED` from `c02-workflow`, a C02 dispatch fails at `require-rehearsal` until a passing C02 rehearsal of the dispatched commit exists, which needs `c02-rehearsal` (phase.py lines 1814 to 1856). So no ungated C02 dispatch is possible between the merges.

#### 3C.3 Records

A C02 repeat appends the six records of a C18 repeat: `consumer-subject`, `consumer-witness`, `consumer-readiness`, `start-line`, `loadgen`, `verify` (`docs/operations/consumer-workflow.md` "Order of one repeat").

#### 3C.4 Archive

`archive.py` admits C02 as it admits C18: `CONSUMER_SCENARIOS` (line 312), `STOP_SCENARIOS` (line 315), `POD_STOP_DIALECTS` gains `'C02': 'c18_pod_stop'` (line 1734), the phases map `'C02': ('C0', 'C1')` (line 2327) and the run prefix `'C02': 'c02'` (line 2336); `archive_pack.py` line 40 the same list. The successor, instance, pause and self-kill lists (lines 316 to 327 and 1343 to 1347) are unchanged.

### 3D. `c02-verifier`

#### 3D.1 Admission

`ConsumerVerificationPlan.IsConsumerScenario` (line 57) and `IsStopScenario` (line 63) admit C02; `ScenarioConsumerVerificationPlanSource.cs` line 22 and `PhaseWireCodec.cs` line 350 admit C02; `ConsumerPhaseEvidence.CarriesStop` (line 53) is true for C02. The validator messages read "Consumer verify requires C01, C02, C03, C04, C06, C10 or C18." (line 50) and name C02 where line 30 names C18 or C06. `IsValid` (lines 27 to 54) is unchanged: it already admits one subject instance with `ShutdownMode` `close` and no kill count.

#### 3D.2 Settings fidelity

`ScenarioConsumerVerificationPlanSource.cs` lines 32 to 35: when the scenario definition's every-member flag (3A.3) is true, the witness's expected settings are the same resolved `EnrichmentConsumer` settings as the subject's; otherwise the witness keeps the baseline from `factory.CreateEnrichmentConsumer().Configuration`. Lines 40 to 41 (debug and group instance ID) then apply as today. `ConsumerJudgement.CheckSettings` (lines 143 to 151) is unchanged, so a C02 member whose `effective_settings` differ from its expected map, in either direction, is `consumer_configuration_mismatch`, as today (ADR-022 Amendment 2 "Configuration fidelity"). The class comment at line 11 states the C02 exception.

#### 3D.3 Block keys

A complete C02 block carries, after the stop keys of C18 (`reassignment`, `shutdown_margin`, `consumer_errors`, `partition_events`, `subject_commit_entries_after_stop`), two keys, in this order, `steady_run` then `witness_rejoin`. They are projected after the C04 keys (`RebalanceNames`, `ConsumerPhaseEvidence.cs` line 47) in a new key array of two names. No other scenario's block carries them. Let `stop` be the subject's single `stop_observed` row and `snapshot[m]` the member's `SecondReadLastRowSequence` in the start snapshot (`ConsumerArtifacts.cs` line 24).

`steady_run` is an object with exactly the keys `subject` and `witness`. Each is an object with exactly the keys `assigned`, `revoked`, `lost` and `consumer_errors`, each a nonnegative integer:
- `assigned`, `revoked`, `lost`: the number of the member's `partition_event` rows with that `event`, `row_sequence` greater than `snapshot[m]`, and `event_utc` earlier than `stop`'s `event_utc`.
- `consumer_errors`: the number of the member's `consumer_error` rows with `row_sequence` greater than `snapshot[m]` and `event_utc` earlier than `stop`'s `event_utc`.

`witness_rejoin` is an object with exactly the keys `detection_microseconds`, `detection_event`, `commit_rows_to_detection`, `commit_error_codes_to_detection`, `commit_rows_after_detection`, `commit_error_codes_after_detection` and `unavailable_reason`:
- WHEN the subject's and the witness's registration `node_name` differ, THEN every key but `unavailable_reason` is null and `unavailable_reason` is `"different_nodes"`.
- WHEN they are equal and `reassignment.microseconds` is null, THEN every key but `unavailable_reason` is null and `unavailable_reason` is `"no_reassignment"`.
- Otherwise `unavailable_reason` is null. Let `A` be the witness `assigned` row that `reassignment` selects (`ConsumerJudgement.cs` lines 336 to 343), and `D` the witness's `partition_event` row with `event` `revoked` or `lost` whose `event_utc` is the earliest at or after `stop`'s `event_utc` and at or before `A`'s, ties broken by the lower `row_sequence`; `D` may not exist.
  - `detection_event` is `D`'s `event` (`"revoked"` or `"lost"`), or null when `D` does not exist. `detection_microseconds` is the floor in microseconds (`FloorMicroseconds`, line 328) of `D`'s `event_utc` minus `stop`'s, or null when `D` does not exist.
  - Let the end of the first window be `D`'s `event_utc`, or `A`'s when `D` does not exist. `commit_rows_to_detection` is the number of the witness's `commit` rows with `event_utc` at or after `stop`'s and at or before that end. `commit_rows_after_detection` is the number with `event_utc` after that end and at or before `A`'s; 0 when `D` does not exist.
  - Each `commit_error_codes_...` key is the ascending list of the distinct nonzero values among the `error_code` and every `offsets[].error_code` of the rows its window counts; empty when none.

Why two kinds and two windows. A heartbeat response with `REBALANCE_IN_PROGRESS` starts an eager rejoin with the assignment not lost (S9 lines 3900 to 3906 and 5527 to 5535), so the worker writes a `revoked` row. An offset commit response with 25 or 22 calls `rd_kafka_cgrp_revoke_all_rejoin_maybe` with the assignment lost (S9 lines 4496 to 4497 and 4511 to 4512), which marks it lost before the revoke op (S9 lines 5643 to 5655), and Confluent.Kafka then calls the lost handler, not the revoked one (S12 lines 289 to 293), so the worker writes a `lost` row (`ConsumerProcessingWorker.cs` line 60). A heartbeat response with 25 or 22 does the same (S9 lines 3909 to 3921). The commit callback of the response that started the rejoin may reach the record before or after `D`, because the rebalance op is enqueued before the commit result is propagated (S9 lines 4496 to 4513 and 4573 to 4580; inference about their order in the application's queue), so the codes after `D` are kept, not dropped; codes after `D` can also come from the witness's own commits during the rejoin.

J3 validation (`ConsumerPhaseEvidence.cs`): a complete C02 block that lacks either key, carries another key, or has a value outside these shapes fails J3, as a missing stop key does today. `steady_run` holds exactly its two members, each with exactly its four nonnegative integers. In `witness_rejoin`, `unavailable_reason` is null, `"different_nodes"` or `"no_reassignment"`; when it is not null every other key is null; when it is null, both `commit_rows_...` keys are nonnegative integers, both `commit_error_codes_...` keys are arrays of distinct nonzero integers in ascending order, `detection_event` is null, `"revoked"` or `"lost"`, and `detection_microseconds` is null exactly when `detection_event` is null, and otherwise a nonnegative integer. An incomplete or invalid C02 block carries neither key.

Source placement in `ConsumerPhaseEvidence.cs`: every byte before the declaration of `RebalanceNames` (line 47) stays as at the base; the new key array and predicate go after it. The three typed mutation cohorts of that file pin mutant identities by line and column and bootstrap byte spans before it (`c5_workflow.py` lines 1250 to 1405), and 3D.7 K3 admits only their hash values changing.

#### 3D.4 Validity

No new invalid-run condition. ADR-022 Amendment 2 "Invalid run" applies to C02 through the existing checks: one witness and one subject instance; with a stop time, the subject wrote no kill-intent, completion or fenced receipt and has a `stop_observed` row; the witness ended with its completion receipt; the subject's registration records shutdown mode `close`; settings fidelity (3D.2).

#### 3D.5 Contract text

`docs/operations/verifier-contract.md`: line 97 names C02 among the consumer pairs; line 128 names C02 wherever it names "C18 or C06" for `reassignment`, the four stop keys, the two `consumer-verify` options and J3; one new sentence after the stop keys defines `steady_run` and `witness_rejoin` as section 3D.3 does, citing this plan; line 136 adds the two keys to the projection order after the C04 keys.

#### 3D.6 Mutation runtime qualification

`ConsumerJudgement.cs` and `ConsumerPhaseEvidence.cs` are mutation targets, and `c02-verifier` changes both (3D.1, 3D.3). A target change cannot be renewed: `renew` raises `ValueError('target sources changed')` (`c5_runtime.py` lines 3754 to 3755). A change to `ConsumerPhaseEvidence.cs` also changes the `source_sha256` that the runner's three typed cohorts pin (`c04_cohort_masked`, `c5_runtime.py` lines 3150 to 3166), so the runner changes too. The route below is Hari's decision on Q3 ([decision 7463503844](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/806#issuecomment-7463503844) point 3), modelled on the C04 route (`items/651/plan-c04-run.md` at `6221844dd0c7c8931bac5688d7076554b80ca3e4`, 3D.7 and 3D.8) and on [#651 decision 7425773824](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7425773824), which admitted the C04 runner transition. It changes no cut and no companion row.
- M1. After the cold review clears `c02-verifier`, the implementer runs A3 at the head and records which targets it reports relevant.
- M2. The implementer adds the C02 receipt rule of 3D.7 to `c5_runtime.py`, with the tests of section 6.4 V20 to V27 in `test_c5_runtime.py`, before M3, so that S's review covers the rule with its constants unset.
- M3. Runner cohorts. In `c5_workflow.py`, only the `source_sha256` and `inventory_sha256` values of the three `ConsumerPhaseEvidence` typed cohorts change, to the SHA-256 of `ConsumerPhaseEvidence.cs` at S and the inventory digest of the three cohorts at S. `TARGETS`, `PRIMARY_CUTS` and every other byte of the runner stay as at `C04_S` (`c5_runtime.py` line 2970).
- M4. Stop and source S. The implementer commits the two target sources in the form it submits for review, with M2 and M3, and with `tests/Parchwell.Verifier.Tests/Mutation/c5-sizing-rows.json` listing one row per physical shard of the two targets that `c5_workflow.py` `SHARDS` generates at that commit, each with its shard name, target path and the target's SHA-256 at that commit (docs/operations/verifier-c5-sizing.md "How a campaign is defined"). S is the full SHA of that commit. The implementer runs `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_sizing_rows.py` on S as the sizing workflow does, and one case in `test_c5_runtime.py` that patches `C02_S`, `C02_RUNNER_EXECUTION_SHA256` and `C02_COHORT_INVENTORY_SHA256` with `mock.patch.object`, as line 5993 patches `C04_S`, to the SHA of the commit under test, the SHA-256 of `execution_runner()` of the runner at that commit and the inventory digest of the three cohorts at that commit, and asserts that the C02 runner transition returns True for the runner and `ConsumerPhaseEvidence.cs` at `C04_S` and at that commit, and records its output in the handoff; WHEN K3 rejects it, THEN no sizing runs and the handoff goes to Hari. It then pushes `claude/806-c02-verifier`, and stops at that first measurement (AGENTS.md "Before opening a pull request" rule 11). Before stopping it records in its handoff: the `check` output; S; the shard names and their count N; and each target's SHA-256 at S. WHEN `c5_workflow.py` raises while generating those shards at S, or N differs from the shard count of the two targets at `C04_S` (50), THEN no sizing runs and the handoff goes to Hari for a re-cut or companion-row decision. Exhaustion action: `push -wip and hand off to the next session`. A later change to either target source after S needs new measurement and is a stop (section 13). The commit after S deletes `c5-sizing-rows.json`; no pull request adds it to `main`.
- M5. Sizing dispatch. The control session reads `verifier-c5-sizing.yml` on `main`, reads `c5-sizing-rows.json` at S, checks N and the rows against M4's handoff and that no sizing run for S exists, records S and N in a `## Control action` comment, and dispatches `verifier-c5-sizing.yml` once on `main` with `source_sha` S. Cap: one dispatch. Ceiling: N jobs with the workflow's 50 minute job limit, so at most N times 50 matrix job-minutes; a ceiling, not an elapsed-time estimate. Every artifact is downloaded before it expires (one day). The workflow has no environment and no Azure access.
- M6. Re-cut and capacity. WHEN a shard's job times out, has no receipt, or its receipt fails a condition `check` enforces for a measured timing entry, THEN no second sizing dispatch runs and no cut moves; the control session hands off to Hari with the run link and the failing shards. Exhaustion action: hand off to Hari under AGENTS.md GOVERNANCE "Handoffs".
- M7. Records. In `c02-verifier`, the N receipts replace the measured content of the two targets' records in `c5-runtime-qualification.json`: `source_sha256` the target's SHA-256 at S; one `hosted_complete` evidence row per shard with `source_commit` S, the run's artifact locator and the artifact ZIP's SHA-256; and one `kind: measured` timing entry per shard with `source_commit` S, whose values meet `consumer_timing_within_limits` (0 < observed seconds <= min(2650, estimated seconds), estimated seconds <= 2150, observed workers 1 or 2). The implementer then fills the 3D.7 constants (K1) from those records.
- M8. WHEN `check` still rejects the M7 records after K1's constants are filled, for a reason the records' own content does not explain, THEN the implementer stops and hands off to the next session with the output (exhaustion action `push -wip and hand off to the next session`); a change to 3D.7 is a contract change and a stop under section 13.
- M9. Shared inputs. After M7, the implementer runs `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renew --head HEAD_SHA --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --basis "C02 verifier (issue 806, items/806/plan-c02-run.md): admits C02 and adds its steady_run and witness_rejoin keys. The two changed consumer targets are measured again at S."` and commits what it writes.
- M10. `check --base <merge base with main> --head HEAD` reports `qualified`. WHEN it reports anything else, THEN the implementer stops (section 13).
- M11. Acceptance after merge. After `c02-verifier` merges, the control session runs the acceptance campaign once on the merged `main` commit, as docs/operations/verifier-mutation.md lines 38 to 39 set: one dispatch of `verifier-c5-mutation-companion.yml` with `suite` `full`, then one dispatch of `verifier-c5-mutation.yml` with that companion run's ID and attempt and `suite` `full`. Cap: one dispatch of each. WHEN the campaign does not pass, THEN no second dispatch runs and the control session hands off to Hari.

#### 3D.7 C02 receipt rule in `c5_runtime.py`

On the base, the consumer bridge links the two targets through the C04 rule for a head that descends from `C04_S` (`c04_descends`, `c04_measurement_layout`, `c04_receipts`, `historical_c04_runner`; lines 2624 to 2700, 2737 to 2746, 3169 to 3200 and 3428 to 3431). The C02 rule adds a parallel path for a head that descends from the C02 source S. Code text, names of private helpers and their placement are the implementer's.
- K1. Constants. `C02_S`, the full SHA of S; `C02_RECEIPTS`, one receipt digest per shard of the two targets at S, in the form `consumer_timing_linked` checks; `C02_PROVIDER_INVENTORY_SHA256`, the digest of the canonical `{shard name: evidence entry}` inventory of the N shards and `consumer-repeat-extension`, in the form `C04_PROVIDER_INVENTORY_SHA256` uses; `C02_RUNNER_EXECUTION_SHA256`, `execution_runner()` of the runner at S; `C02_COHORT_INVENTORY_SHA256`, the inventory digest of the three typed cohorts at S. Until M7 all five are `None`, and the C02 rule never applies.
- K2. Selection. WHEN `C02_S` is set, `C02_S` descends from `C04_S`, and the head descends from `C02_S` (or is it), THEN the consumer bridge uses the C02 layout, receipts and inventory for the two targets; `consumer-repeat-extension` keeps its S4 context, maps and receipt. A head that descends from `C04_S` but not from `C02_S` keeps the C04 rule unchanged; any other head keeps today's rule.
- K3. Runner transition. The C02 rule admits exactly one runner transition, from the runner at `C04_S` to the runner at `C02_S`. With `TARGETS` and `PRIMARY_CUTS` masked as `c04_runner_transition` masks them, the two runners are byte-equal after the six cohort hash values are masked (`c04_cohort_masked`); the `C04_S` runner's six cohort values are the SHA-256 of `ConsumerPhaseEvidence.cs` at `C04_S` and `C04_COHORT_INVENTORY_SHA256` (`c5_runtime.py` line 3029); at `C02_S` each `source_sha256` equals the SHA-256 of `ConsumerPhaseEvidence.cs` at `C02_S` and each `inventory_sha256` equals `C02_COHORT_INVENTORY_SHA256`; `TARGETS` and `PRIMARY_CUTS` are unchanged from `C04_S`; and the runner's execution hashes equal `C04_RUNNER_EXECUTION_SHA256` and `C02_RUNNER_EXECUTION_SHA256`. Any other difference admits no transition.
- K4. C02 layout. The rule returns a layout only when all of these hold; otherwise `check` reports `missing_measurement`: every non-renewable input (`NON_RENEWABLE`, line 373) other than the runner is byte-equal at `C04_S`, at `C02_S` and at the head; the runner is byte-equal at `C02_S` and the head and K3 holds; the head's target sources and matrices equal those at `C02_S`; the coordinator and companion workflows, the campaign validator and the runtime launcher are byte-equal at `C04_S`, `C02_S` and the head; every physical shard outside the two targets has the same name and descriptor at `C04_S`, at `C02_S` and at the head; the shards of the two targets have the same names at `C04_S` and at `C02_S`, and each of their descriptors at `C02_S` equals its descriptor generated at the head (as `c04_measurement_layout` compares them, `c5_runtime.py` lines 2687 to 2699). No cut change and no companion row change is admitted.
- K5. Inventory. Under the C02 rule, the receipt set is `consumer-repeat-extension`'s S4 receipt plus `C02_RECEIPTS`, and the inventory digest is `C02_PROVIDER_INVENTORY_SHA256`. Every other inventory check of `consumer_receipt_inventory` applies unchanged.
- K6. Timing link. Under the C02 rule, a shard in `C02_RECEIPTS` links through the maps at `C02_S`, with context and timing `source_commit` `C02_S` and its own receipt; `consumer_timing_within_limits` applies unchanged.
- K7. Other C04 branches. At each other place that branches on `c04_descends(head)` or `c06_descends(head)`, a head under the C02 rule takes the C04 branch, except that a pin of `C04_S`'s target sources, receipts or runner is replaced by the C02 pin. The renewal basis under the C02 runner also cites this plan.
- K8. No weakening. Every existing test in `test_c5_runtime.py` keeps its inputs and expected values; with the C02 constants `None`, `check` and `renew` give today's result for every head.

### 3E. The rejoin question, and `c02-rehearsal`

#### 3E.1 Which responses start the witness's rejoin (control session note 7461519262)

Read with Context7 unavailable for source files; the source files were read as text at tag v2.16.0 (S9, S10), 2026-12-06. Confirmed by the source:
- A heartbeat response with `REBALANCE_IN_PROGRESS` calls `rd_kafka_cgrp_group_is_rebalancing` (S9 lines 3900 to 3906), which, under an eager protocol, calls `rd_kafka_cgrp_revoke_all_rejoin_maybe(..., "rebalance in progress")` (S9 lines 5527 to 5535). The baseline `partition.assignment.strategy` is `range,roundrobin` (S6 line 130), which this plan reads as eager (inference: S6 says only that cooperative and non-cooperative strategies must not be mixed; C18's witness revoked its partitions on the takeover, `results/C18/2026-11-29.md`).
- An offset commit response is handled by `rd_kafka_cgrp_op_handle_OffsetCommit` (S9 lines 4441 to 4588). It starts a rejoin for `UNKNOWN_MEMBER_ID` (lines 4488 to 4501, classic protocol) and for `ILLEGAL_GENERATION` when not already rebalancing (lines 4503 to 4513). `REBALANCE_IN_PROGRESS` reaches `default: break;` (lines 4548 to 4549) and starts nothing. The result, success or permanent error, is then propagated to the application's commit callback (lines 4573 to 4580), so the worker's commit row records it (`ConsumerRecordCodec.cs` lines 97 to 106: overall and per-entry error codes).
- The error codes are `RD_KAFKA_RESP_ERR_ILLEGAL_GENERATION = 22`, `RD_KAFKA_RESP_ERR_UNKNOWN_MEMBER_ID = 25` and `RD_KAFKA_RESP_ERR_REBALANCE_IN_PROGRESS = 27` (S10 lines 481, 487 and 491).
- In the classic protocol the heartbeat is sent from the `STEADY` join state when `heartbeat.interval.ms` has elapsed since the last (S9 lines 6808 to 6816).

- A rejoin started by 22 or 25, from a heartbeat (S9 lines 3909 to 3921) or a commit response, passes `assignment_lost` true, and `rd_kafka_cgrp_revoke_all_rejoin` marks the assignment lost before it schedules the revoke op (S9 lines 5643 to 5655); Confluent.Kafka v2.16.0 then calls the lost handler, not the revoked one (S12 lines 289 to 293). The worker writes a `lost` row from the lost handler and a `revoked` row from the revoked handler (`ConsumerProcessingWorker.cs` lines 59 to 60).

How the plan accounts for it. The commit cadence (`auto.commit.interval.ms` 5000, shorter than C1's 10000) can start the witness's rejoin earlier only if Event Hubs answers a commit with 22 or 25 during the rebalance; what Event Hubs returns is not documented in any source read and is the run's to observe. `witness_rejoin` (3D.3) records the detection row's kind, `revoked` for the rebalance-in-progress path and `lost` for the 22 or 25 path, its time from the stop, and the commit codes before and after it; the `commit_rejoin_signal` finding (3B.1) reports a `lost` detection or a 22 or 25, and H2 is read with it. Not covered: a rejoin started by a response that reaches no callback the worker records; the source read shows none for the witness in the steady state, but this plan did not read every code path of S9 (inference).

#### 3E.2 Rehearsal runner

`rehearsal.py`:
- `SUPPORTED` (line 29) becomes `("C01", "C03", "C10", "C04", "C02")`, and the docstring at line 3 names C02.
- `apply` (lines 219 to 264) also records the rendered Job's `spec.template.spec.terminationGracePeriodSeconds` on the `HostProcess` (the chart renders it at `_consumer.tpl` line 47; the value 30 is the `const` at `charts/parchwell/values.schema.json` line 467).
- `dispatch` (lines 167 to 192) gains one form, matched by equality: `["kubectl", "delete", "pod", <pod>, "-n", "parchwell", "--wait=false", "--request-timeout=30s"]` (`consumer_repeat.py` lines 578 to 579). It finds the running host whose pod name equals `<pod>` (as `exec_pause` does, line 356), records the deletion time and the grace, sends `SIGTERM` to that process, starts a timer that sends `SIGKILL` to its process group when the grace expires and the process has not ended, keeps the Job in `self.processes`, and returns 0 at once. WHEN no running host has that pod name, THEN it returns 1. Any other `kubectl delete pod` argv still returns 97.
- An emulated watch replaces `repeats.start_watch` and an emulated log stream replaces `repeats.start_log` in `Rehearsal.repeat`, right after `phase.consumer_repeats()` (line 681). The emulated watch has the attributes `Watch` has and the repeat reads (`events`, `started`, `malformed`, `stop()`; `pod_watch.py` and `consumer_repeat.py` lines 599 to 624). Its events are appended under the emulator's lock: one `MODIFIED` event carrying `metadata.deletionTimestamp` and `metadata.deletionGracePeriodSeconds` when the delete form runs, and one `MODIFIED` event whose pod object is the one `pods()` builds for the ended process (lines 327 to 337), with `state.terminated.finishedAt` equal to the host's `finished_at`, appended inside `HostProcess.finish()` when `finished_at` is set (lines 118 to 123), so that `wait_job` (lines 297 to 302) cannot return before it. The emulated log stream creates its path, copies the host's stdout and stderr into it, and has `started` and `stop()`.
- `logs` (line 345) returns stdout and stderr, as `kubectl logs` does.

#### 3E.3 Rehearsal documentation

`docs/operations/rehearsal.md`: C02 joins the lists at lines 50, 58, 92, 105, 115 and 126; line 39 says the C02 watch and log stream are emulated, and C18 and C06 stay outside; the table at lines 60 to 70 gains rows for the pod delete (SIGTERM, then SIGKILL after the rendered grace), the emulated watch and the emulated log stream; "Limits" gains: "A C02 rehearsal sends SIGTERM to a local test-host process, not to a container's main process, and its broker is Apache Kafka, so its takeover timings are not evidence about Event Hubs."

## 4. Requirements

### 4A. `c02-member`

- R1-1. WHEN a scenario of C02 declares C1 `EnrichmentConsumer: heartbeat.interval.ms: 10000`, THEN the resolver accepts it; WHEN it declares a value outside 1 to 3600000, THEN `setting_out_of_range`; WHEN C02 declares `heartbeat.interval.ms: omit`, THEN the resolver rejects it; C08's omission still resolves.
- R1-2. WHEN `scenarios/C02/scenario.yaml` is loaded, THEN the definition has stops for C0 and C1, both `close` after 60000 ms, window 360000, deadline 30000, the every-member flag true, and the overrides of 3A.3. WHEN a C02 stop declares `dispose`, THEN `consumer_processing_literal`. C18's C1 still requires `dispose`.
- R1-3. WHEN any other consumer item is loaded, THEN its every-member flag is false.
- R1-4. WHEN the worker builds the plan for C02 C1, THEN subject and witness both carry `ConsumerSettings` `{"heartbeat.interval.ms": "10000"}`; for C02 C0 both carry an empty map; only the subject carries the stop; both record consumer errors.
- R1-5. WHEN the worker builds the plan for C04 C1, C01 C1 or C06, THEN the witness's `ConsumerSettings` stay empty.
- R1-6. WHEN the plan applies `heartbeat.interval.ms` outside 1 to 3600000 or not an integer, THEN it throws `consumer_plan_invalid`, as for the other integer keys (`ConsumerProcessingPlan.cs` line 51), not `consumer_setting_not_supported`.
- R1-7. WHEN the chart renders C02 C0 and C1 members and verify, THEN they render as C18's with the scenario ID replaced, and the verify Job takes the two stop values.
- R1-8. WHEN the Enrichment image is built, THEN it contains `scenarios/C02/scenario.yaml`.

### 4B. `c02-scenario`

- R2-1. `scenarios/C02/expected.yaml` equals the content of 3B.1, byte for byte.
- R2-2. WHEN the load generator starts with scenario C02 and phase C0 or C1 equal to the configuration, THEN it admits it; any other C02 pair is rejected as for C18.

### 4C. `c02-workflow`

- R3-1. WHEN `scenario.yml` is dispatched with C02, THEN `probe` runs phase C0, `full-C0` is skipped and `full-C3` runs phase C1, with artifact names `c02-C0-*` and `c02-C1-*`.
- R3-2. WHEN a C02 phase runs, THEN each repeat takes C18's steps S1 to S8, including the pod delete 60 s after the start line and the stop evidence, with the default budget.
- R3-3. WHEN `require-rehearsal` runs for C02 and no successful `scenario-rehearsal.yml` run titled `Rehearsal C02` exists for the dispatched commit on `main`, THEN the probe job fails at that step.
- R3-4. WHEN the archive builds a C02 run, THEN it reads the subject's `pod-stop.json` as dialect `c18_pod_stop` and prefixes the run `c02`.

### 4D. `c02-verifier`

- R4-1. WHEN `consumer-verify` runs for C02, THEN it admits the pair and requires the two stop options, as for C18.
- R4-2. WHEN a C02 C1 member's `effective_settings` lacks `heartbeat.interval.ms` 10000, or the witness carries the baseline 3000, THEN `consumer_configuration_mismatch`.
- R4-3. WHEN a C04 C1 witness carries the baseline session timeout, THEN it is valid, as today.
- R4-4. WHEN a C02 block is `complete_valid`, THEN it carries the C18 stop keys and `steady_run` and `witness_rejoin` as 3D.3 defines; J3 accepts it; WHEN either key is missing or malformed, THEN J3 rejects it.
- R4-5. WHEN a C18 or C06 block carries `steady_run` or `witness_rejoin`, THEN J3 rejects it.
- R4-6. Mutation: 3D.6 M1 to M10 and 3D.7 K1 to K8.

### 4E. `c02-rehearsal`

- R5-1. WHEN the rehearsal runs C02, THEN each configuration's repeat deletes the local subject by SIGTERM, the subject writes its stop receipt, the emulated watch confirms the end, and the verifier judges the repeat; the configuration counts when the verifier's root and consumer status are both `complete_valid` (rehearsal.py lines 694 to 710).
- R5-2. WHEN the delete form names no running host, THEN it returns 1 and the repeat's end stays unconfirmed (`consumer_stop_unconfirmed`).
- R5-3. WHEN the local subject has not ended at the grace, THEN its process group is killed and the watch records the termination.
- R5-4. `scenario-rehearsal.yml` offers C02 and nothing else in it changes.

## 5. Invariants and safety rules

- Hard safety rules 1 to 3, 5 to 9 and 12: no pull request applies Terraform, holds Azure credentials or dispatches a workflow. Workflow changes are only those of 2.3 item 1 and 2.5 item 2; no trigger changes. `scenario.yml` keeps `workflow_dispatch` only and its environment.
- Verdict integrity: no `results/` file and no other scenario's expected outcome changes. `scenarios/C02/expected.yaml` is added once, with the content Hari decides (Code Review Rules, first rule's exception).
- The witness of every scenario other than C02 keeps the baseline settings (R1-5, R4-3).
- C18's loader rule, worker plan, chart output, workflow repeat, archive and verifier block are unchanged except for the lists that add C02.
- Standing fixture rule. When an existing test's fixture is rejected by a new check, or names C02 as a non-consumer item, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises, for example replacing C02 with C05 as the non-consumer example in `ConsumerProcessingDefinitionTests.cs` lines 168 to 188 and 225, `KillConsumerProcessingDefinitionTests.cs` lines 160 to 186, `PhaseWireConsumerTests.cs` lines 31 and 103, `test_consumer_chart.py` lines 276 and 300 and `test_phase.py` line 1592 (C05 is not a consumer item in this plan; the implementer confirms it is in `FrozenInventory.cs` and not admitted anywhere, or picks another such ID and records it); (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it. The cold review and Codex review check each listed change. Basis: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2.

## 6. Test map

### 6.1 `c02-member`

- T1-1 (R1-1), `ScenarioOverrideMetadataTests`: line 36 asserts `heartbeat.interval.ms` is `Integer`, 1, 3600000, inventory `["C02", "C08"]`, omission `["C08"]`; line 66's exclusion gains `heartbeat.interval.ms`. A resolver case: C02 C1 10000 resolves; 0 and 3600001 give `setting_out_of_range`; 3000 gives `no_op_override`; C02 `omit` gives `setting_out_of_range` at `configurations.C1.EnrichmentConsumer.heartbeat.interval.ms` (`DefinitionReader.cs` lines 150 to 153; `ScenarioResolver.cs` lines 64 to 73 and 114).
- T1-2 (R1-2), `C02ConsumerProcessingDefinitionTests`: loading the committed file gives the stops `(60000, "close")` for C0 and C1, window 360000, deadline 30000, overrides `[]` and `["EnrichmentConsumer:heartbeat.interval.ms=10000"]`, flag true; a C1 stop with `dispose` gives `consumer_processing_literal` at `consumer_processing.configurations.C1.stop.shutdown_mode`; a C02 file without `consumer_processing` gives `consumer_processing_required`.
- T1-3 (R1-3): for C01, C03, C04, C06, C10 and C18 the flag is false.
- T1-4 (R1-4, R1-5), `ScenarioEveryMemberPlanSourceTests`: C02 C1 subject and witness `ConsumerSettings` equal `{"heartbeat.interval.ms": "10000"}`; C02 C0 both empty; the witness's `ShutdownMode` null and the subject's `close`; `RecordsConsumerErrors` true for both; C04 C1 and C06 C0 witness empty.
- T1-5 (R1-6), `ConsumerProcessingWorkerTests` lines 63 to 67 gain C02; a plan case: `heartbeat.interval.ms` `"10000"` is applied; `"0"`, `"3600001"` and `"x"` each throw `consumer_plan_invalid`.
- T1-6 (R1-7), `test_consumer_chart.py`: `PAIRS` gains `('C02','C0'),('C02','C1')`; line 390 becomes 44 members and 24 verifiers (computed by script by the implementer from the pairs); a C02 member equals the C18 member of the same configuration with `C18`, `c18` replaced by `C02`, `c02`; the C02 verify Job requires the two stop values.
- T1-7 (R1-8), `EnrichmentScenarioPackagingTests` `[InlineData("C02")]`; `ChartContractTests` lines 36 to 41 the new enum order.
- T1-8, `ConsumerErrorRowTests`: a C02 member writes a consumer-error row for a non-fatal consume error.

### 6.2 `c02-scenario`

- T2-1 (R2-1): A2.
- T2-2 (R2-2), `C03AdmissionTests`: `("C02","C0","C0")` and `("C02","C1","C1")` admitted; `("C02","C0","C1")` and `("C02","C3","C3")` rejected.

### 6.3 `c02-workflow`

- T3-1 (R3-1), `test_workflow.py`: the exact options, phase expressions, skip `if`, case line and artifact names with C02; the new SHA-256 pin; `check-offline.sh` passes.
- T3-2 (R3-2), `test_consumer_repeat.py`: a C02 subclass of `C18StopTests` passes with every C18 expectation; `worst_case_seconds('C02') == 5097` and `budget('C02') == (7200, 5100)`.
- T3-3 (R3-3), `test_phase.py`: `require_rehearsal` for C02 passes with a matching run titled `Rehearsal C02`, fails with none, fails with a run titled `Rehearsal C18`, and reports unavailable when the API read fails, as the C04 cases do.
- T3-4 (R3-4), `test_archive_consumer.py`: a C02 stop phase archives as C18's does with prefix `c02`; `POD_STOP_DIALECTS['C02'] == 'c18_pod_stop'`.

### 6.4 `c02-verifier`

- V1 (R4-1), `PhaseWireConsumerTests`, `HostOptionsTests`: C02 admitted; C02 without the stop options rejected as C18; the new messages.
- V2 (R4-2): C02 C1 witness with 3000 gives `consumer_configuration_mismatch`; with 10000, valid; subject with 3000, mismatch; C02 C0 witness with 3000, valid.
- V3 (R4-3), `ScenarioRebalanceVerificationPlanSourceTests`: the C04 C1 witness keeps session timeout 30000; a new case: the C02 C1 witness expects `heartbeat.interval.ms` 10000.
- V4 to V12 (R4-4), `ConsumerHeartbeatJudgementTests`, synthetic records with times on one node, stop at T:
  - V4: no partition event or error after the snapshot and before T: `steady_run` all 0.
  - V5: one witness `revoked` and one `assigned` at T - 1 tick after the snapshot: witness `revoked` 1, `assigned` 1; at exactly T: 0 (the bound is strict).
  - V6: a partition event at row sequence equal to `snapshot[m]`: not counted; at `snapshot[m]` + 1: counted.
  - V7: a consumer_error at T - 1 tick: `consumer_errors` 1; at T: 0.
  - V8: witness `revoked` at T + 2.5 s and `assigned` holding the subject's partitions at T + 3 s: `detection_microseconds` 2500000, `detection_event` `revoked`, `reassignment.microseconds` 3000000.
  - V9: witness `revoked` at T - 1 tick only: `detection_microseconds` and `detection_event` null, `unavailable_reason` null, and every commit row up to `A` counts in the first window.
  - V28: witness `lost` at T + 2 s and `revoked` at T + 2 s with a higher row sequence: `detection_event` `lost`, `detection_microseconds` 2000000; with `lost` at T + 2 s and `revoked` at T + 1 s: `revoked`, 1000000; a `lost` row at A + 1 tick is not counted.
  - V10: `D` a `lost` row at T + 1 s; the witness `assigned` row `A`, holding every partition the subject held, at T + 3 s; witness commits at T - 1 tick (error 27), T (error 0, entry error 22), T + 1 s (error 25), T + 2 s (error 27) and A + 1 tick (error 22): `commit_rows_to_detection` 2, `commit_error_codes_to_detection` [22, 25], `commit_rows_after_detection` 1, `commit_error_codes_after_detection` [27].
  - V11: members on different nodes: the three values null, reason `different_nodes`; no qualifying assigned row: reason `no_reassignment`.
  - V12: a commit row with a negative error code at T + 1 s: it appears first in the ascending list.
- V13 to V16 (R4-4, R4-5), `ConsumerPhaseJudgeTests`: a complete C02 block with both keys passes J3; without `witness_rejoin`, fails; with `commit_error_codes_to_detection` `[25, 22]`, fails; with `detection_event` `lost` and `detection_microseconds` null, fails; with reason `different_nodes` and `commit_rows_to_detection` 0, fails; a C18 block with `steady_run` fails; an incomplete C02 block with either key fails.
- V17: the projection order of the judge's output places `steady_run` and `witness_rejoin` after the C04 keys.
- V18: C18 and C06 blocks project as before (existing tests unchanged).
- V19: `Host/ConsumerJudgeOptionsTests` admits C02 as C18.
- V20 to V27 (3D.7), `test_c5_runtime.py`, synthetic sources and receipts built by the existing harness, as the C04 rule's tests are:
  - V20: with the C02 constants `None`, every existing case gives its existing result (K8).
  - V21: a head descending from `C02_S` with byte-equal inputs and the receipts selects the C02 layout (K2, K4).
  - V22: a head descending from `C04_S` but not `C02_S` keeps the C04 rule.
  - V23: a runner differing from the `C04_S` runner only in the six cohort values, set as K3 requires: admitted; differing in one `PRIMARY_CUTS` entry: rejected; a cohort `source_sha256` that is not the target's hash at `C02_S`: rejected.
  - V24: a companion workflow differing at `C02_S`: `missing_measurement`.
  - V25: a missing receipt for one shard: rejected.
  - V26: a target source changed after `C02_S`: `missing_measurement`.
  - V27: the timing link of a shard under the C02 rule uses `source_commit` `C02_S`.

### 6.5 `c02-rehearsal`

- R5-T1 (R5-1), `test_rehearsal.py`: an emulator case with a fake host process: the delete form sends SIGTERM to the matching pid, returns 0, keeps the Job; after the process ends, the watch holds the deletion event and then the terminated event before `wait_job` returns; `stop_end`'s `confirmed` is true.
- R5-T2 (R5-2): the delete form with an unknown pod returns 1; a different argv (`--grace-period=0` added) returns 97.
- R5-T3 (R5-3): a fake process that ignores SIGTERM is killed at the recorded grace (a short grace in the test), and the terminated event follows.
- R5-T4: a host whose stdout is `consumer_storage_check result=ok\n` and whose stderr is `x\n` makes `logs` return exit 0 and the bytes `consumer_storage_check result=ok\nx\n`, and `storage_result(0, <that log>)` returns `("ok", "")` (`consumer_repeat.py` lines 352 and 361 to 364); the emulated log stream holds the host's stdout and stderr; `failure_reason` reads a `consumer_processing_failed reason=` line written to stderr.
- R5-T5: line 584's loop renders `verify` for each C02 configuration with a `pod-stop.json` written by the emulated stop.
- R5-T6, `EnrichmentRehearsalHostStopTests`: a running `EnrichmentRehearsalHost` in the subject role of a stop plan, sent SIGTERM, writes its `stop_observed` row and its stop receipt and exits 0. This settles offline that the local host turns SIGTERM into `ApplicationStopping` under the test runner (ADR-022 Amendment 1 cites S55 for `ConsoleLifetime` in the pod).
- R5-T7 (R5-4), `test_workflow.py` line 1027: options `['C01', 'C03', 'C10', 'C04', 'C02']`; `cmp` of the workflow and its copy.

## 7. Deployment assumptions

Each assumption below is not covered by an offline test.
- D1. Event Hubs accepts a classic-protocol member with `heartbeat.interval.ms` 10000 and `session.timeout.ms` 30000, and both C1 members reach the start assignment within the readiness cap of 300 s (`consumer_repeat.py` line 42). Evidence: none for 10000 on Event Hubs. C04 C1 ran the subject at `session.timeout.ms` 6000 with heartbeat 3000 and the witness at the baseline (`results/C04/2026-12-06.md`), on fresh connections under no load at readiness; no run in `results/` changed the heartbeat. Microsoft states no constraint for the value (S1). If it fails, readiness fails and the repeats are not counted; the run is investigated. Hari accepted D1 by name, with no smoke run, in [decision 7463503844](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/806#issuecomment-7463503844) point 4.
- D2. What Event Hubs returns to the witness's commits during the rebalance is not known; the plan records it (3E.1) and assumes nothing about it. Not an assumption a test can cover; listed for completeness, and needs no acceptance because no rule depends on a value.

## 8. Acceptance commands

- A1 (each pull request that changes .NET code or documentation): `./scripts/verify-dotnet.sh --tier fast`, cited as a partial run (docs/agents/pull-requests.md "Verification gates" step 1), and `npm run check:docs`.
- A2 (`c02-scenario`): a script extracts the YAML block under "3B.1" of `items/806/plan-c02-run.md` at the approved commit without the fence lines to a file outside the repository; `cmp scenarios/C02/expected.yaml <that file>` prints nothing. The same for `scenarios/C02/scenario.yaml` against 3A.1 in `c02-member`.
- A3 (each): `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base BASE_SHA --head HEAD_SHA --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, its output recorded in the PR implementation notes; `qualified` before the pull request is opened for review.
- A4 (`c02-workflow`, `c02-rehearsal`): `python3 -m pytest infra/scripts/phase/tests infra/scripts/tests -q`; `bash infra/scripts/lifecycle/check-offline.sh`; `cmp .github/workflows/scenario.yml docs/operations/workflows/scenario.yml.txt`; `cmp .github/workflows/scenario-rehearsal.yml docs/operations/workflows/scenario-rehearsal.yml.txt`.
- A5 (`c02-member`): `python3 -m pytest charts/parchwell/tests -q`.
- A6 (each): the hosted `.NET verification` check green on the final head.
- A7 (`c02-rehearsal`): a local `python3 infra/scripts/phase/phase.py rehearse` for C02 on the pull request head, where Docker is available, exits 0 with both configurations counted; its summary is recorded in the PR implementation notes. Where Docker is not available to the session, the implementer records that, and the rehearsal dispatch of section 11a Q5 is the first such run.
- A8 (each): `git diff --name-only <merge base>` lists only the files the pull request's section of section 2 allows; an ASCII scan of the changed text finds nothing outside ASCII.

## 9. Sources

Documentation tools used: Microsoft Learn MCP server (`microsoft_docs_fetch`) for S1; the raw files at librdkafka tag v2.16.0, read as text with `curl` from `raw.githubusercontent.com`, for S6, S9 and S10, and the raw files at their pinned refs for S11 and S12 (Context7 was not used: it serves current documentation, not the pinned tag). Each read 2026-12-06.
- S1. Microsoft Learn, [Apache Kafka client configurations for Azure Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations), librdkafka "Consumer only" table: `heartbeat.interval.ms` default 3000, recommended "3000 (keep default)", note "Don't change this value"; `session.timeout.ms` recommended 30000, constraint 6000 to 300000.
- S6. librdkafka v2.16.0 [CONFIGURATION.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md) (SHA-256 of the file read: `b68b3e195018f0b77f32ddf9f2dde9c71642631e963571e5e382255a5d326f89`): line 130 `partition.assignment.strategy` default `range,roundrobin`; line 131 `session.timeout.ms`; line 132 `heartbeat.interval.ms`, range 1 to 3600000, default 3000, "Group session keepalive heartbeat interval"; line 138 `enable.auto.commit` default true; line 139 `auto.commit.interval.ms` default 5000.
- S9. librdkafka v2.16.0 [src/rdkafka_cgrp.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_cgrp.c) (SHA-256 `4929187b82e7c4baa5e5965bc41e9549d971c0879092959f38d2263b9d7881e1`): lines 3900 to 3906 (heartbeat `REBALANCE_IN_PROGRESS`), 4441 to 4588 (offset commit response handling: 4488 to 4513 rejoin on unknown member and illegal generation, 4546 default, 4573 to 4580 propagation to the application), 5527 to 5535 (`rd_kafka_cgrp_group_is_rebalancing`, eager revoke and rejoin), 6808 to 6816 (classic heartbeat timer).
- S10. librdkafka v2.16.0 [src/rdkafka.h](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka.h) (SHA-256 `09f5d9bf81240b985d1adb83d1cb4e84faa7d0591de01478b2a47e776550cd1a`): lines 481, 487 and 491, error codes 22, 25 and 27.
- S11 (blueprint S58). Apache Kafka [`CommonClientConfigs.java`](https://github.com/apache/kafka/blob/57babd98dbd6c80b55d98790ec29f25ff88bc09e/clients/src/main/java/org/apache/kafka/clients/CommonClientConfigs.java) at `57babd98dbd6c80b55d98790ec29f25ff88bc09e` (SHA-256 `ada76ba99eb16e04e9a7d978b4c73d1ced7facdd4516cdbddbcc261ed55ce44e`), lines 217 to 224, read as text 2026-12-06: heartbeats are used "to facilitate rebalancing when new consumers join or leave the group"; the value "typically should be set no higher than 1/3" of `session.timeout.ms`; "It can be adjusted even lower to control the expected time for normal rebalances." It describes the Java client and an Apache Kafka broker.
- S12. Confluent.Kafka v2.16.0 [src/Confluent.Kafka/Consumer.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/Consumer.cs) (SHA-256 `0b1b21af9f763a7fc5c81e81fed15a36eadb1c05cd0185a86fb45c6bad6cb3ad`), lines 289 to 293, read as text 2026-12-06: `kafkaHandle.AssignmentLost ? (partitionsLostHandler != null ? partitionsLostHandler(...) : partitionsRevokedHandler(...)) : partitionsRevokedHandler(...)`.
- Repository: docs/adr/ADR-022.md with its amendments, docs/blueprint.md section 12; the code and docs cited in sections 1 to 3 at the base commit; `results/C18/2026-11-29.md`, `results/C04/2026-12-06.json` and `results/C04/2026-12-06.md` as named.

Confirmed and inferred. Confirmed by a cited source: S1's values and note; S6's defaults and range; S9's handling of heartbeat and commit responses, the lost marking and the propagation of commit results; S10's codes; S11's text; S12's handler choice. Inferred, and labelled so where used: that the baseline strategies are eager (3E.1); the order of the commit callback and the lost callback in the application's queue (3D.3); the detection model and its 0.01024 chance (3B.1); that no unrecorded response starts the steady witness's rejoin (3E.1); that the C02 runner transition needs only the cohort values (3D.6 M3; the sizing at S settles whether the cuts still fit).

## 10. Plan-check answers

- (a) Steps whose effort scales with a number unknown at planning time: the mutation sizing of 3D.6, whose shard count N is known only at S (M4). Caps (decided, section 11a Q3): one sizing dispatch with a ceiling of N times 50 job-minutes (M5); no re-cut, re-measurement or companion change without Hari's decision (M4, M6, exhaustion action: hand off to Hari); the implementer stops at the first measurement (M4, `push -wip and hand off to the next session`). The acceptance campaign is capped at one dispatch of each workflow (M11). The rehearsal dispatch and the scientific dispatch are capped at one each (section 11a Q5). Cold-review rounds follow docs/agents/pull-requests.md rule 8's budget. No other step is runtime-sized: repeats are fixed at 5 and members at 2.
- (b) Stricter than the parent: no approved parent plan exists beyond the split entry and the #794 decisions. Against ADR-022 Amendment 2, 3D.3 adds two recorded keys and no check; 3E.2's delete form returns 1 for an unknown pod, which no source sets; and C02 declares no `debug` contexts (3A.1), a choice about evidence, not a check.
- (c) Tests depending on code, data or behaviour neither on `main` nor in the pull request: V23 to V27 test the C02 rule on synthetic sources and receipts built by the existing harness; the M7 records depend on the sizing run between S and the pull request, produced by M4 and M5; R5-T6 depends on the test runner's signal handling, which it settles offline; D1 is a deployment assumption with no offline test, accepted by Hari by name (section 7).
- (d) Routes the plan depends on, each read at the base commit:
  - The required `.NET verification` check, including the C5 runtime qualification step that runs `c5_runtime.py check`: `c02-member` and `c02-scenario` qualify by `renew` (3A.7); `c02-workflow` and `c02-rehearsal` change no input of `input_maps`, so A3 reports `qualified` without a renewal; `c02-verifier` qualifies through the C02 rule it adds (3D.6, 3D.7; `c5_runtime.py` lines 3754 to 3755 show why `renew` alone cannot).
  - `scenario.yml`'s `validate-scenario` (phase.py lines 85 to 89 and 391 to 401: membership in `SCENARIOS`), changed by 3C.2.
  - `require-rehearsal` (phase.py lines 1814 to 1856; `scenario.yml` lines 106 to 111): passes only for a successful `scenario-rehearsal.yml` run titled `Rehearsal C02` on the dispatched `main` commit; the title is `run-name: Rehearsal ${{ inputs.scenario }}` (`scenario-rehearsal.yml` line 3), and 3E.2 and 2.5 item 2 make that run possible.
  - The rehearsal's judge (rehearsal.py lines 694 to 710): requires the verifier's `complete_valid`, which `c02-verifier` provides for C02.
  - `verifier-c5-sizing.yml` and `c5_sizing_rows.py` on `main` (docs/operations/verifier-c5-sizing.md "How a campaign is defined"): accept a rows file at S whose shards are in `SHARDS` with their targets; M4 writes it.
  - The mutation acceptance campaign on `main` (docs/operations/verifier-mutation.md lines 38 to 39): M11.
  - The judge and archive of the scenario workflow (archive.py lines 312 to 315, 1734, 2327, 2336): changed by 3C.4.
  - The chart's render of the C02 Jobs (`_consumer.tpl` line 2, `values.schema.json`): changed by 3A.5.
  - The build-file gate (`dotnet-verification.yml` lines 168 to 184; `scripts/build-file-gate.py`): the `Content` lines in `c02-member`, `c02-scenario` and `c02-verifier` are not allowlisted, and `scripts/gate-route.py` passes them in the merge queue only with Hari's approving review of the head. Every pull request of this plan is Hari-merged, so the route accepts at that review.
  - The verifier-test gate (`dotnet-verification.yml` lines 262 to 265; `scripts/check-verifier-tests.py`): the fixture-rule edits in `PhaseWireConsumerTests.cs` lines 31 and 103 replace test cases, which it reports; routed to Hari's approving review of the head as above.
  - The mutation-gate inputs check (`scripts/mutation-gate-inputs.py`): the plan changes no Stryker configuration, excluded list or budget; it accepts.

## 11. Open questions for Hari

None.

## 11a. Questions answered by Hari

From [decision 7463503844](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/806#issuecomment-7463503844), Hari's answer "yes to all, with the fairer rule" to the [decision request 7463442530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/806#issuecomment-7463442530) on revision 2:
- Q1, expected outcome: H1 and H2 as proposed; H3 compares C1 with C0, contradicted only by a rebalance or consumer error before the stop in C1 with none of that kind before the stop in C0; the verdict rule as proposed; the 5000 ms and 1000 ms allowances are policy values (3B.1).
- Q2: the `scenario.yml` changes of 3C.1 are approved.
- Q3: the mutation route of 3D.6 M1 to M11 and 3D.7 K1 to K8 is approved, with one sizing dispatch of `verifier-c5-sizing.yml` and one dispatch each of the companion and mutation workflows after merge, and K3 and K4 as the request's literal texts (3D.7).
- Q4: D1 is accepted by name; no smoke run (section 7).
- Q5: after all five pull requests merge and mutation acceptance passes, one `scenario-rehearsal.yml` dispatch with C02, then one `scenario.yml` dispatch with C02, both on `main` by the control session. Before the `scenario.yml` dispatch the control session records it in a separate comment carrying the line `Confirmation: thumbs-up required`, and dispatches only after Hari's thumbs-up on it (AGENTS.md hard safety rule 8; docs/agents/factory.md "Item lifecycle" step 3). A second dispatch of either needs a new decision.
- The revision 2 check's P2-1, P2-2 and P2-3 are adopted as given (3D.6 M4, 6.4 V10, 3E.2).

## 12. Deferred work

- Verdict pull request (split entry 5 of #794). Not on this plan's path. Responsible: a later session on its child issue, after the C02 run. Prerequisites: the dispatches of section 11a, Q5. Gate it blocks: publication of a C02 result.
- Mutation sizing, records and acceptance for `c02-verifier`. On the verdict path. Not deferred preparation: the route, caps and exhaustion actions are in 3D.6, and only execution waits for its stage. Responsible: the `c02-verifier` implementing session (M1 to M4, M7 to M10), the control session (M5, M11), Hari (M4 and M6 decisions). Completion evidence: a passing acceptance campaign on `main` that includes the `c02-verifier` merge. Gate it blocks: the dispatches of section 11a, Q5.
- The C02 rehearsal dispatch. On the verdict path; execution after all merges, under section 11a, Q5. Completion evidence: a successful `Rehearsal C02` run on the dispatched commit. Gate it blocks: the `scenario.yml` dispatch (R3-3).
- Every other heartbeat value and a heartbeat near the 6000 session floor: not tested, by #794 decision 7461393530 point 7; the expected outcome states it. No session.

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope of this plan, the 3D.7 rule included; at 3D.6 M4 (first measurement, or N not 50, or `SHARDS` raising), M6, M8 and M10; when a mutation target source changes after S; when A3 reports a target re-measurement for `c02-member`, `c02-scenario`, `c02-workflow` or `c02-rehearsal`; when `worst_case_seconds("C02")` differs from 5097; when a fixture change falls outside the standing fixture rule; or when R5-T6 shows the local host does not turn SIGTERM into its stop path.

## 14. Size estimate

Estimates, 2026-12-06, by analogy with the C04 pull requests of the same kind (`items/651/plan-c04-run.md` section 14) and the file lists of section 2, not measured; size is reported, not enforced.
- `c02-member`: about 20 files, about 450 changed lines.
- `c02-scenario`: about 6 files, about 200 changed lines.
- `c02-workflow`: about 16 files, about 350 changed lines.
- `c02-verifier`: about 16 files, about 700 changed lines, plus the M7 records, whose size scales with N, and the 3D.7 rule: about 150 to 300 lines in `c5_runtime.py` and 300 to 400 lines in `test_c5_runtime.py`, by analogy with the C04 rule.
- `c02-rehearsal`: about 7 files, about 400 changed lines.
