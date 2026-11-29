Revision: 2

Changes since revision 1, applying #650 [decision 7260632673](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7260632673) and [decision 7260728144](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7260728144), each confirmed by Hari's thumbs-up (`scripts/decision-log.py --issue 650`, exit 0, read 2026-11-29), on the [revision 1 plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7259665814):
- The plan is now a set of two pull requests, in order: `c06-leader-debug` (new, section 3A), then `c06-static-smoke` (decision 7260728144 point 2). The set keeps the name `c06-static-smoke`.
- Leader role, level 1 (decision 7260632673 point 5; decision 7260728144 point 1). The C06 declaration gains `debug: cgrp` in both configurations, applied to every member. The smoke parses each member's JoinGroup lines and records the stopped subject's role. The method that keeps each member's line once its pod is deleted is in 3.3, "Why the logs survive the pod deletion" (decision 7260728144 point 3).
- Level 2 tracking (decision 7260632673 point 6): a rule in 3.5 and an entry in section 12.
- B1 (decision 7260632673 point 1): rule 2 of 3.5 gains "`kip345_notices` is 0"; `ClassifyTests` case 14 is added.
- B2 and B3 (points 2 and 3): the policy values and the dispatch are recorded as set by Hari.
- B4 (point 4): the C18 run 46239450604 is cited as the live positive control, and section 3.5 states that the C06 classifier is different code from C18's verifier.
- B5 (point 5): the start order is not used to choose the leader. The Apache Kafka leader rule is not relied on.
- The check's P2-1: the time parsing rule is in 3.4, and `ClassifyTests` case 15 is added. The check's N2: the 3.3 sentence on the witness's end-of-window close is corrected. The check's N4: the run-ID query filter is a section 12 entry.
- Section 11 states `None`. Its four questions and their answers are kept in section 11a.

This revision changes scope, contracts and requirements, so it gets a fresh check (decision 7260728144, last paragraph).

# c06-static-smoke: static group membership smoke for C06, with the leader role

This plan covers two pull requests. The first lets every C06 member log its group role. The second adds one manual workflow that stops a static consumer member, starts a successor with the same `group.instance.id`, and records whether the other member of the group sees a rebalance and which role the stopped member held. Together they answer whether Event Hubs honours `group.instance.id`, the question ADR-022 "Amendment 1" says C06's first smoke settles before the C06 plan is approved, and they measure the stop-to-rejoin time that sizes `session.timeout.ms`. Neither changes a verifier or an expected outcome, and neither publishes a result.

Base commit: `main` at `a346c0b320fe366f48f5d56a88285f063447b312` (the merge of #659), the same as revision 1. Pull request 657 (`c06-static-member`, split entry 1) merged before it, at `874261c787e427ea010f5e30fbb40691284c15e7`.

## 1. Goal and authority

Goal. Produce live evidence, from the enrichment image and chart on `main`, for five facts the C06 design depends on:
- Q1 (D1 of the c06-static-member plan). Whether Event Hubs accepts a JoinGroup that carries `group.instance.id` and honours it: a successor with the same ID that joins within `session.timeout.ms` gets the stopped member's partitions, and the other member sees no rebalance. No Microsoft page read states it; two recommend setting it (S1, S2).
- Q2 (D2). Whether librdkafka sent the ID at all. librdkafka v2.16.0 sends `group.instance.id` only at JoinGroup version 5 or later. Below that it logs one notice, "Broker does not support KIP-345 ... will not take effect", and raises no error (S4). So the smoke must look for that notice; an absent error proves nothing.
- Q3 (D3). Whether a successor subject Job with the same Job name, applied after the first is deleted and confirmed, starts a pod with a new name and UID and writes its own record under a new prefix (`src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingOptions.cs` line 22).
- Q4. The time from the subject's stop to the successor's first assignment, which ADR-022 "Amendment 1" says is not measured (docs/blueprint.md line 840).
- Q5 (decision 7260632673 point 5, level 1). Whether the stopped subject was the group leader or a follower, from each member's own client log.

Authority, in creation order:
- The issue body of #650 (split entry 3 of #597; planning by Claude Code with this skill).
- On parent #597: [decision 7235680921](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7235680921) points 1, 3 and 6 (one stop and one rejoin of Job members; the workflow deletes the subject's pod; whether Event Hubs honours `group.instance.id` is settled in C06's own first smoke, before the C06 plan is approved); [decision 7236013792](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7236013792) points 1 and 2 (two configurations; the #597 split).
- #650 [decision 7255375760](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7255375760) (confirmed): point 2 (`120000` is the provisional subject `session.timeout.ms` "for the smoke, to be resized from the smoke's measurement"), point 3 (instance IDs `c06-subject` and `c06-witness`), point 4 (the five-part C06 split, whose entry 2 this plan covers) and point 6 (the approval route, adopting #499 [7234963031](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/499#issuecomment-7234963031) and #597 [7237175612](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7237175612)).
- #650 [decision 7255394781](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7255394781) (confirmed): D1 to D3 accepted by name for the c06-static-member pull request only; "the smoke settles each".
- #650 [approval 7256817108](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7256817108) of the c06-static-member plan, revision 3, at `c9c821a9d10aa461235c43cb64fe61b0372f48c0`. Its section 12 entry 2 describes the smoke: a manual workflow modelled on `c18-stop-smoke.yml`, run-ID prefix `c06s`, identity C06 C1, the trial sequence, the records to keep, "honoured" judged from the witness's rows under D2, C06 admitted in `infra/scripts/phase/phase.py`, and `collect_job` either kept from overwriting the first instance's evidence or not used.
- #650 [decision 7260632673](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7260632673) (confirmed), on revision 1 at `661f0138aace8b138f3d5cd17c93d3b2055e67dd`: B1 authorized; the policy values accepted as proposed; one dispatch after merge by the control session, cap one; no dynamic control trial, with the C18 run as the live positive control; the leader role at level 1 and the level 2 tracking rule.
- #650 [decision 7260728144](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7260728144) (confirmed): option (A) for `debug: cgrp`, which amends the approved c06-static-member contract, with debug output accepted by name in the scientific C06 runs too; the two pull requests in order; a post-merge mutation campaign for `c06-leader-debug`; each member's leader line must survive the deletion of its pod.
- docs/blueprint.md ADR-014 (lines 478 to 499), ADR-015 (lines 500 to 520), ADR-017, ADR-019, ADR-020, and ADR-022 "Amendment 1: C18, C06 and C04" (lines 804 to 845), in particular "Subject instances", "Static membership", "Consumer errors", "Takeover timing", "Configuration fidelity" and the consequences at lines 837 to 840.
- docs/agents/factory.md "Item lifecycle" step 1: "A plan that changes live infrastructure is not approvable until a live smoke run of that design exists. A smoke-only pull request may precede plan approval for this purpose." It also requires a passing mutation campaign on `main` after a mutation-input change merges ("Evidence pack").

Evidence, not authority: the C18 smoke's result ([control action 7239231113](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/613#issuecomment-7239231113) on #613, run 46142138991). The workflow principal could delete a pod, watch it and stream its logs. The watch delivered the container's `terminated` state in 3 of 3 trials; a 1 s poll saw it in 1 of 3. The worker's stderr failure line reached the log stream in 3 of 3 trials. A single idle member was ready and its trial ended in under one minute, and the whole job took about 23.5 minutes. That run had a fresh connection and was idle (no producer).

What the authorities settle: everything this plan needs, through the decisions above. Nothing is open (section 11).

## 2. Scope

Two pull requests, in this order (decision 7260728144 point 2). Each has its own files, contracts, requirements and tests, and each merges green on its own. Pull request 2 is planned against `main` after pull request 1 merges; its implementer verifies that pull request 1 has merged before starting.

### 2.1 Pull request 1: `c06-leader-debug`

Files allowed to change:
1. `scenarios/C06/scenario.yaml`: the C0 and C1 entries of `consumer_processing.configurations` each gain the line `      debug: cgrp` after `subject_instances: 2`, and nothing else (3A.1).
2. `src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs` (3A.3).
3. `src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs`: `ReadStaticEntry` (lines 178 to 216), its caller and the returned definition (lines 66 and 106 to 112) (3A.2).
4. `src/Parchwell.Enrichment/ConsumerProcessing/ScenarioConsumerProcessingPlanSource.cs` (3A.4).
5. `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingPlan.cs` (3A.4).
6. `docs/operations/scenario-contract.md` "Consumer processing declarations" (lines 147 to 192): line 149, the literal table at lines 165 to 169, and checks 6 and 7 at lines 180 and 181 (3A.5).
7. `tests/Parchwell.Scenarios.Tests/StaticConsumerProcessingDefinitionTests.cs`, `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/ScenarioStaticPlanSourceTests.cs`, `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/ConsumerStaticPlanTests.cs`: new tests and the fixture changes of section 6.1.
8. `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, only by what the `renew` command of 3A.6 writes for `ScenarioContracts.cs` and `ConsumerProcessingDefinitionReader.cs`. Protected (`Parchwell.Verifier*/` in `.github/CODEOWNERS`), so Hari merges this pull request.

Paths that must not change: `.github/`, `docs/operations/workflows/`, `docs/blueprint.md`, `AGENTS.md`, `CLAUDE.md`, `infra/`, `charts/`, `results/`, every `expected.yaml`, every scenario other than `scenarios/C06/scenario.yaml`, `scenarios/profiles/`, `src/Parchwell.Kafka/`, `src/Parchwell.LoadGen/`, `src/Parchwell.Verifier/`, every `Parchwell.Verifier*` path other than item 8, `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs`, `ConsumerRecordCodec.cs`, `ConsumerProcessingHandlers.cs`, `src/Parchwell.Enrichment/Program.cs`, every `.csproj`, `Directory.*.props`.

### 2.2 Pull request 2: `c06-static-smoke`

Files allowed to change:
1. `.github/workflows/c06-static-smoke.yml` (new; protected by `/.*/` in `.github/CODEOWNERS`, so Hari merges this pull request).
2. `docs/operations/workflows/c06-static-smoke.yml.txt` (new; byte-identical copy, AGENTS.md hard safety rule 8).
3. `docs/operations/c06-static-smoke.md` (new; the operations page).
4. `infra/scripts/phase/c06_static_smoke.py` (new; the orchestration).
5. `infra/scripts/phase/phase.py`, three changes and nothing else: `SCENARIOS` (line 22) gains `"C06": {"C0": "C0", "C1": "C1"}` after `"C01"`; `CONSUMER_SCENARIOS` (line 30) becomes `("C01", "C03", "C06", "C10", "C18")`; `main` (lines 1815 to 1821) dispatches the three commands of 3.2.
6. `infra/scripts/phase/tests/test_c06_static_smoke.py` (new).
7. `infra/scripts/tests/test_c06_static_smoke_workflow.py` (new).
8. `infra/scripts/lifecycle/dispatch-state.py`: `"c06-static-smoke.yml"` appended to `WORKFLOWS` (line 19).
9. `infra/scripts/tests/test_dispatch_state.py`: the `WORKFLOWS` assertion at line 190 becomes the seven-tuple of R4; the `evaluate` helper at lines 85 to 88 gains `runs_path("c06-static-smoke.yml"): page("workflow_runs", [])`; each `assertEqual(<n>, len(http.calls))` whose lookup requests `c06-static-smoke.yml` becomes `<n + 1>`, and no other assertion changes. The implementation notes list each changed line with its old and new value.
10. `infra/scripts/lifecycle/check-offline.sh`: `'c06-static-smoke.yml'` appended to the `required` tuple of `check_queue` (line 54); a line `run cmp .github/workflows/c06-static-smoke.yml docs/operations/workflows/c06-static-smoke.yml.txt` after line 171; `.github/workflows/c06-static-smoke.yml` appended to the actionlint list at line 172 and to the `case` pattern at line 175.
11. `infra/scripts/phase/tests/test_storage_readiness_workflow.py`: the expected map at lines 33 to 42 gains `('c06-static-smoke.yml', 'smoke'): None`, and nothing else.
12. `infra/scripts/phase/tests/test_workflow.py`: the assertion at line 140 becomes `self.assertEqual(['A01', 'B04', 'B10', 'C01', 'C03', 'C06', 'C10', 'C18'], sorted(phase.SCENARIOS))`, and nothing else. The `scenario.yml` options assertion at lines 137 to 139 is unchanged.

Paths that must not change: `src/`, `charts/`, `scenarios/`, `tests/`, every `expected.yaml`, `results/`, `docs/blueprint.md`, `AGENTS.md`, `CLAUDE.md`, every other file under `.github/workflows/` and `docs/operations/workflows/` (in particular `scenario.yml`, so no scientific C06 run is admitted), `infra/ephemeral/`, `infra/persistent/`, `infra/cluster/`, `infra/scripts/phase/consumer_repeat.py`, `infra/scripts/phase/c18_stop_smoke.py`, `infra/scripts/phase/pod_watch.py`, `infra/scripts/phase/archive.py`, `infra/scripts/lifecycle/lifecycle.sh`, `infra/scripts/lifecycle/install-tools.sh`.

The module may import and call existing functions of `phase.py`, `consumer_repeat.py` and `pod_watch.py` (for example `storage_access`, `delete_check_job`, `mode_job`, `render`, `download_blob`, `Watch`, `LogStream`, `terminated_state`) without changing them.

Why `phase.py` admits C06. Every `phase.sh` step reads `PARCHWELL_SCENARIO` through `scenario()` (`phase.py` lines 79 to 83), which refuses a scenario outside `SCENARIOS`. The image step builds the enrichment image only for `CONSUMER_SCENARIOS` (line 586), and `values` passes the enrichment image and service account only for them (lines 679 to 693). `scenario.yml` keeps its own closed scenario list (lines 11 to 18), which this pull request does not change, so admitting C06 in `phase.py` starts no scientific C06 run. `archive.py` keeps its own list (line 312), which this smoke does not use.

No C5 mutation input changes in pull request 2: none of its files is in the verifier's project closure. It touches no file under `src/` or `tests/`, and `c5_runtime.py` `input_maps` (lines 509 to 547) adds files only from the verifier's projects and their `Content` items.

## 3A. External contracts of pull request 1

### 3A.1 `scenarios/C06/scenario.yaml`

The `configurations` block of `consumer_processing` becomes exactly:

```yaml
  configurations:
    C0:
      stop: {after_start_line_ms: 60000, shutdown_mode: close}
      subject_instances: 2
      debug: cgrp
    C1:
      stop: {after_start_line_ms: 60000, shutdown_mode: close}
      subject_instances: 2
      debug: cgrp
      static_membership: {subject: c06-subject, witness: c06-witness}
```

Every other line of the file is unchanged.

### 3A.2 The C06 declaration

The closed list of scenario-contract.md "Consumer processing declarations" changes for C06 only:
- Entry shape (check 6): the C0 entry is a mapping with exactly `stop`, `subject_instances` and `debug`; the C1 entry has exactly those and `static_membership`. `stop` and `static_membership` keep their shapes. Any other shape fails with `consumer_processing_shape` at path `consumer_processing.configurations.<id>`, with the message `Expected exactly stop, subject_instances and debug, and in C1 also static_membership with exactly subject and witness.`
- Literals (check 7): `debug` must be the plain scalar `cgrp` in both configurations; otherwise `consumer_processing_literal` at path `consumer_processing.configurations.<id>.debug`, message `The debug contexts must be cgrp.` Every other C06 literal is unchanged.
- Fixed experiment (check 8) is unchanged: the `EnrichmentConsumer` replacements stay `session.timeout.ms: 120000` in both configurations, and `debug` is not a replacement.

For the committed file, the reader yields everything the c06-static-member plan's section 3.2 states, and also `DebugContexts` = {C0: `cgrp`, C1: `cgrp`}.

### 3A.3 Contract types

In `ScenarioContracts.cs`, `ConsumerProcessingDefinition` gains one init property with an empty default, as `StaticMemberships` has: `ImmutableDictionary<string, string> DebugContexts`. Its summary comment adds that `DebugContexts` holds C06's librdkafka debug contexts for each configuration, applied to every member, and is empty for C03, C10, C01 and C18.

### 3A.4 Worker

- `ScenarioConsumerProcessingPlanSource.GetPlan`: for every role, `DebugContexts` is `processing.DebugContexts[configurationId]` when that key exists, and null otherwise. So in C06 the witness and every subject instance get `cgrp` in both configurations; C03, C10, C01 and C18 get null. Every other field is unchanged.
- `ConsumerProcessingPlan` gains `public string? DebugContexts { get; init; }`. In `ApplyAndValidate`, after the `GroupInstanceId` block and before `GroupId` is set: when `DebugContexts` is not null, it must equal `cgrp` exactly, otherwise the method throws `InvalidOperationException("consumer_plan_invalid")` and sets no `debug`; when it equals `cgrp`, the method calls `configuration.Set("debug", "cgrp")`. When it is null, nothing is set, so the baseline's omission of `debug` stands (`src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` lines 171 to 172).
- `debug` stays outside the `ConsumerSettings` key switch (`ConsumerProcessingPlan.cs` lines 40 to 48): a scenario replacement of it still fails with `consumer_setting_not_supported`.
- The registration marker writes the whole `ConsumerConfig` as `effective_settings` (`ConsumerRecordCodec.cs` lines 14 to 31), so a C06 member's marker holds `"debug": "cgrp"`. No codec change.
- No new failure name.

### 3A.5 Documentation

`docs/operations/scenario-contract.md`:
- Line 149: after the sentence on `group.instance.id`, add: `C06 also declares, in both configurations, the librdkafka debug contexts \`cgrp\` for every member, so each member's log shows its group role after each join ([#650 decision 7260728144](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7260728144)). Like \`group.instance.id\`, it is not a replacement, because it applies to the witness too.`
- The literal table gains the row `| \`debug\`, C06, both configurations | \`cgrp\` |` after the `subject_instances` row.
- Checks 6 and 7 at lines 180 and 181: the C06 clauses state the shape and literal of 3A.2.

### 3A.6 Mutation runtime qualification

The required `.NET verification` check runs `c5_runtime.py check` on a pull request (`.github/workflows/dotnet-verification.yml` lines 141 to 154). `ScenarioContracts.cs` and `ConsumerProcessingDefinitionReader.cs` are shared mutation inputs, because `Parchwell.Verifier` references `Parchwell.Scenarios` (the c06-static-member plan's section 3.5, read at `ff68862d`; the qualification file still lists both at lines 102 and 106 on `main` at the base). No other file of 2.1 is a mutation input.

After the last commit that changes either file, the implementer runs, on a clean committed checkout with full history:

```
python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renew --head "$(git rev-parse HEAD)" --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --basis "<BASIS>"
```

and commits the file it writes, and nothing else, in its own commit. `<BASIS>` is exactly:

`Plan c06-static-smoke revision 2, pull request c06-leader-debug (issue 650, decision https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7260728144 point 1): adds the DebugContexts property and a debug field to the C06 branch of the consumer-processing reader. No C5 target source changes. The verifier packages no C06 scenario file and its consumer plan source reads only Stops and KillCounts of the declaration, so no verifier test reaches the C06 branch, and the loader's output for C03, C10, C01 and C18 is unchanged (requirement RA6). This is inference, not a measurement; mutation acceptance on main after the merge remains required.`

The basis rests on these reads on `main` at the base: the verifier's consumer plan source reads `Stops` and `KillCounts` of the declaration (`src/Parchwell.Verifier/Common/Consumer/ScenarioConsumerVerificationPlanSource.cs` lines 34 to 37); no file under `src/Parchwell.Verifier/` or `tests/Parchwell.Verifier.Tests/` other than the qualification file contains `C06` (searched by script). If a later commit changes either file again, or a merge of `main` changes the qualification file or another mutation input, the implementer runs the same command again on the new head, with the same basis. The renewal is not a measurement and is not mutation acceptance (docs/operations/verifier-mutation.md line 89).

### 3A.7 Why this client setting is allowed

- ADR-015 makes every setting the harness depends on explicit and tagged (docs/blueprint.md lines 507 to 512). The baseline marks `debug` as omitted and unspecified, tagged C08 and F04 (`BaselineSettingsCatalog.cs` lines 171 to 172). C06 now names it explicitly, in its own declaration, tagged by this plan and decision 7260728144 to inventory item C06 (docs/blueprint.md line 1227).
- ADR-014 has workers resolve settings from the packaged scenario in-process, and rejects hand-written Helm values (lines 478 to 499). The setting comes from `scenarios/C06/scenario.yaml` through the reader, not from the chart.
- Scenario replacements apply to the subject only (scenario-contract.md line 171), and the witness must log its role too. So `debug` goes through the declaration, as `group.instance.id` does (line 149). The override policy's existing `debug` entry (`src/Parchwell.Kafka/Configuration/KafkaScenarioOverrideSetting.cs` line 148) is not used.
- `debug=cgrp` turns on librdkafka's consumer-group debug logging (S3, CONFIGURATION.md line 24). It changes what the client logs, not what it sends. Its effect on processing speed is not measured, and Hari accepted it by name for the scientific C06 runs (decision 7260728144 point 1).
- Configuration fidelity under ADR-022 "Amendment 1" will need the verifier to expect `debug` `cgrp` for every C06 member, the witness included; section 12 carries that to the verifier plan.

## 3. External contracts of pull request 2

### 3.1 Workflow

File `.github/workflows/c06-static-smoke.yml`. It is `.github/workflows/c18-stop-smoke.yml` on `main` at the base with exactly these changes:
- First line: `# Installed at .github/workflows/c06-static-smoke.yml; committed copy at docs/operations/workflows/c06-static-smoke.yml.txt; the two are byte-identical (AGENTS.md hard safety rule 8).`
- `name: C06 static smoke`.
- The one input is `confirm_static_smoke`: `description: Confirm the C06 static-membership smoke, which applies and destroys the ephemeral environment`, `type: boolean`, `required: true`, `default: false`.
- `smoke` env: `PARCHWELL_SCENARIO: C06`, `PARCHWELL_PHASE: C1`, `PARCHWELL_CONFIGURATION: C1`, `PARCHWELL_RUN_KIND: smoke`, `PARCHWELL_PURPOSE: c06_static_smoke`, and `PARCHWELL_CONFIRM_STATIC_SMOKE: ${{ inputs.confirm_static_smoke && 'true' || 'false' }}` in place of `PARCHWELL_CONFIRM_STOP_SMOKE`. The `guard` step tests `PARCHWELL_CONFIRM_STATIC_SMOKE` = `true`.
- Step `prepare` runs `bash infra/scripts/phase/phase.sh prepare-c06-static-smoke`; step `smoke_run`, named `Run the three static-membership trials`, runs `run-c06-static-smoke`; step `collect`, named `Collect the static smoke evidence`, runs `collect-c06-static-smoke`.
- Step `upload_smoke`, named `Upload the static smoke evidence`, uploads artifact `c06-static-smoke-${{ github.run_id }}-${{ github.run_attempt }}` from `${{ env.PARCHWELL_ARTIFACT_DIRECTORY }}/c06-static-smoke`, with every other line as in the C18 file (lines 165 to 174).
- `stop` env: `PARCHWELL_SCENARIO: C06`, `PARCHWELL_PHASE: C1`.

Everything else is byte-for-byte the C18 file's: the trigger (`workflow_dispatch` only), permissions, concurrency, both jobs' environments and `timeout-minutes: 360`, the step ids and their order, every step's text and `if` conditions, and the `report` lists. There is no `judge`, `archive`, `verify` or load generator step, and no `pull_request`, `pull_request_target` or `merge_group` trigger (AGENTS.md hard safety rule 9).

### 3.2 Commands

`phase.py` `main` gains exactly `prepare-c06-static-smoke`, `run-c06-static-smoke` and `collect-c06-static-smoke`. Each takes no argument and calls the `prepare`, `run` or `collect` function of `Smoke(Phase(), Failure)` in `infra/scripts/phase/c06_static_smoke.py`. Code shape: the existing branch at lines 1815 to 1821 becomes a table that maps each of the six smoke commands to its module file and function, loaded with `importlib.util.spec_from_file_location` as today. The three C18 commands behave as before. No `Phase` method is added.

`prepare` calls `prepare_shared("C06", "C1", "C1", "c06s", purpose="c06_static_smoke", run_kind="smoke")` (`phase.py` lines 461 to 530), so the run ID is `c06s-<GITHUB_RUN_ID>-<GITHUB_RUN_ATTEMPT>`.

### 3.3 Trial

One dispatch runs N = 3 trials in sequence in one ephemeral environment. Before trial 1 the run performs the existing consumer storage write check (`docs/operations/consumer-workflow.md` "Storage write check"), unchanged. If it ends `not_ready`, no trial starts, and every trial is `not_attempted`: with reason `safety_stop` when the check set the safety stop, and `consumer_storage_access_not_ready` otherwise.

Trial n (n = 1, 2, 3) is repeat n of scenario C06, configuration C1, phase C1, rendered by the existing chart. Its Jobs are `<run>-c1-r<n>-consumer-subject` and `<run>-c1-r<n>-consumer-witness` (`phase.py` line 230). Its record prefix is `<run>/C1/r<n>/consumer/` and its group is `<run>-c1-r<n>-consumers` (`ConsumerProcessingOptions.cs` lines 21 and 22). No start line, load generator or verifier runs. The topic has no producer, so the members consume no message.

The bounds are policy values set by Hari (decision 7260632673 point 2), not measurements. Steps, with literal bounds:
1. Render and apply the subject Job, then the witness Job, each with `kubectl apply -f <file> --request-timeout=30s`. `witness_apply_started` is the runner's monotonic time just before the witness apply command starts. The start order does not choose the group leader; the role is observed (decision 7260632673 point 5).
2. Readiness: poll the record prefix every 5 s, for at most 120 s after `witness_apply_started`. Ready when all of these hold: exactly two member prefixes hold `registration.json`, one whose name starts with the subject Job name plus `-` and one with the witness Job name plus `-`; each member's last `partition_event` row has `event` `assigned`; the two partition sets are disjoint; and their union is 0 to 31. For each member, record the `row_sequence` and `partitions` of that last row (its readiness row).
3. Read each Job's pods: `kubectl get pods -n parchwell -l job-name=<job> -o json --request-timeout=30s`. Each Job must have exactly one pod, in phase `Running`. Record the subject pod's name, UID and node.
4. Start the subject's log stream and watch exactly as the C18 smoke does (`c18_stop_smoke.py` lines 284 to 288), with the stream written to a private file.
5. Wait D = 30 s after readiness. Then poll the record prefix once. If either member has a `partition_event` row after its readiness row, the trial is `not_attempted` with reason `rebalanced_before_delete`.
6. Delete: record `issued_at` (runner UTC, milliseconds) and run `kubectl delete pod <pod> -n parchwell --wait=false --request-timeout=30s`. No `--grace-period` is passed, so the chart's 30 s grace applies (`charts/parchwell/values.yaml` line 105).
7. Subject end: wait until one of these happens: the watch delivers an event for the subject pod's UID whose `enrichment-consumer` container has `state.terminated`; the watch delivers an event of type `DELETED`; or 60 s pass after `issued_at`. Then stop the watch and log stream. Parse the stream file under 3.4 and save the result in trial state. Then delete and confirm the subject Job with `ConsumerRepeats.delete_check_job` (`consumer_repeat.py` lines 183 to 201). If that sets the safety stop, the trial is `not_attempted` with reason `subject_end_unconfirmed`. Record `job_confirmed_at` (runner UTC).
8. Job absence: `kubectl get job <subject job> -n parchwell --ignore-not-found -o json --request-timeout=30s` must exit 0 with empty output. Otherwise the trial is `not_attempted` with reason `job_still_present`. This is the confirmation ADR-022 "Amendment 1" "Subject instances" requires before the next instance starts.
9. Successor: render the subject Job again and apply it. Record `successor_applied_at` (runner UTC). A failed render or apply makes the trial `not_attempted`, with reason `successor_render_failed` or `successor_apply_failed`.
10. Observation: poll the record prefix every 5 s. The successor is the member whose prefix starts with the subject Job name plus `-` and is not the first subject's pod name. Record the runner time of three first sightings: the poll that first saw the successor's `registration.json` (`successor_registered_seen_at`); the poll that first saw a successor `partition_event` row with `event` `assigned` (`successor_assigned_seen_at`); and the poll that first saw a witness `partition_event` row after its readiness row (`witness_event_seen_at`). Observation ends at the first of:
    - `quiet`: `successor_assigned_seen_at` is set, at least 60 s have passed since it, and at least 150 s have passed since `issued_at`;
    - `successor_cap`: `successor_assigned_seen_at` is not set, and 180 s have passed since the successor apply;
    - `deadline`: 350 s have passed since `witness_apply_started`.
11. Final read, while the witness and successor pods still exist. Poll the record prefix once more. For each of the three members, download `registration.json`, and for the first subject also `stop-receipt.json` when it exists. Read the logs of the witness and successor pods with `kubectl logs -n parchwell <pod> -c enrichment-consumer --limit-bytes=1048576 --request-timeout=30s` into private files. Parse both under 3.4 and save the results in trial state.
12. Delete and confirm the successor Job and the witness Job with `delete_check_job`. A failure sets the safety stop, and every later trial is `not_attempted` with reason `safety_stop`.

Why the bounds fit. Each member's window is 360 s from its own subscribe (`ConsumerProcessingWorker.cs` lines 73 to 79; `scenarios/C06/scenario.yaml` `window_ms: 360000`). The witness subscribes after its Job is applied, so its window ends later than `witness_apply_started` plus 360 s. The `deadline` of 350 s ends observation before that, with a 10 s margin. If the witness's end-of-window close fell inside the observation anyway, a late `revoked` row would make the trial `undetermined`, never `honoured` or `not_honoured`, because rule 2 of 3.5 needs the row to be seen before `issued_at` plus 110 s. The 150 s after `issued_at` is the subject's `session.timeout.ms` of 120 s plus 30 s. If the broker kept the stopped member and evicted it at its session timeout, the eviction rebalance would fall inside the observation. librdkafka states that with no heartbeat "within the session timeout, the broker will remove the consumer from the group and trigger a rebalance" (S3, CONFIGURATION.md line 131). A readiness cap of 120 s and D of 30 s put the delete at most about 155 s after `witness_apply_started`, so a successful trial needs at most about 305 s, inside the deadline. These are inferences from the cited sources, not measurements.

Why the logs survive the pod deletion (decision 7260728144 point 3). A pod's container log goes when the pod is deleted, and agent sessions cannot read Log Analytics. So each member's log is read while its pod exists, and only the parsed values of 3.4 are kept, in trial state and then in the evidence file:
- The first subject: its `kubectl logs -f` stream starts at step 4, before its delete, and runs until step 7. With a pod name and no selector, `kubectl logs` shows all log lines (`--tail` "Defaults to -1 with no selector, showing all log lines", S8), so the stream holds the lines written before it started, its JoinGroup lines included.
- The witness and the successor: step 11 reads each log before step 12 deletes its Job.

I chose this over a worker log handler that would write the line into the member's own record. That handler would change the client's logging path in `src/Parchwell.Enrichment/` for the scientific C06 runs too, and would need its own tests and a codec change. The smoke already reads every pod before deleting it, and the C18 smoke showed the stream receives the worker's stderr in 3 of 3 trials. The cost: a member whose log read fails has role `unknown`, and that case triggers the level 2 follow-up under section 12.

### 3.4 Evidence file

The artifact holds one file, `c06-static-smoke.json`: strict JSON, UTF-8, keys sorted, written to `<artifacts>/c06-static-smoke/`. It never holds any of these: blob contents beyond the fields named here, tokens, exception messages, consumer-error reason text, log lines, member IDs from a log, or any identifier that AGENTS.md hard safety rule 7 bars. Shape, with literal key names:

```json
{
  "dialect": "c06_static_smoke",
  "schema_version": 1,
  "run_id": "<run>",
  "source_commit": "<40 lowercase hex>",
  "scenario": "C06",
  "configuration": "C1",
  "grace_seconds": 30,
  "subject_session_timeout_ms": 120000,
  "bounds": {"trials": 3, "readiness_cap_seconds": 120, "poll_interval_seconds": 5, "delay_after_ready_seconds": 30,
             "subject_end_cap_seconds": 60, "successor_cap_seconds": 180, "quiet_seconds": 60,
             "minimum_after_delete_seconds": 150, "deadline_after_witness_apply_seconds": 350, "rebalance_threshold_seconds": 110},
  "consumer_storage_access": {"outcome": "ready", "attempts": 1, "elapsed_seconds": 0, "last_failure": null, "probe_delete_failed": false},
  "trials": [
    {
      "trial": 1,
      "outcome": "observed",
      "reason": null,
      "subject_job": "<run>-c1-r1-consumer-subject",
      "witness_job": "<run>-c1-r1-consumer-witness",
      "readiness": {"outcome": "ready", "polls": 4, "elapsed_seconds": 20, "last_condition": "ready"},
      "delete": {"issued_at": "...", "exit_code": 0, "deletion_timestamp": "...", "deletion_grace_period_seconds": 30},
      "subject_end": {"watch_started": true, "terminated": {"exit_code": 0, "signal": null, "reason": "Completed", "started_at": "...", "finished_at": "..."},
                      "terminated_received_at": "...", "deleted_received_at": "...", "job_confirmed_at": "...", "job_absent": true},
      "successor_applied_at": "...",
      "observation": {"polls": 30, "end_reason": "quiet", "ended_at": "...", "successor_registered_seen_at": "...",
                      "successor_assigned_seen_at": "...", "witness_event_seen_at": null},
      "members": {
        "subject": {
          "pod": "<name>", "pod_uid": "<uid>", "node": "<node>", "registered_utc": "...",
          "group_instance_id": "c06-subject", "session_timeout_ms": "120000", "debug": "cgrp",
          "readiness_row": {"row_sequence": 1, "partitions": [0, 1]},
          "partition_events": [{"row_sequence": 1, "event": "assigned", "partitions": [0, 1], "event_utc": "..."}],
          "consumer_errors": [{"row_sequence": 5, "source": "consume", "error_code": -185, "is_fatal": false, "event_utc": "..."}],
          "rows_truncated": false,
          "stop_observed_utc": "...",
          "stop_receipt": {"shutdown_mode": "close", "shutdown_outcome": "ok", "stop_observed_utc": "...", "shutdown_started_utc": "...", "shutdown_ended_utc": "..."},
          "log_read": true, "log_truncated": false, "kip345_notices": 0,
          "joins": [{"generation_id": 1, "leader": true, "member_count": 2}],
          "joins_truncated": false
        },
        "witness": {"...": "the same keys"},
        "successor": {"...": "the same keys"}
      },
      "member_count": 3,
      "new_pod": true,
      "fidelity": true,
      "kip345_notices": 0,
      "witness_rebalanced": false,
      "same_partitions": true,
      "same_node": true,
      "stop_to_successor_assigned_seconds": 21.457,
      "issued_to_successor_assigned_seen_seconds": 26.1,
      "stopped_subject_role": "leader",
      "static_membership": "honoured"
    }
  ]
}
```

The values in the example are illustrative, not expected. Field rules:
- `outcome` is `observed` or `not_attempted`. `reason` is null for `observed`. Otherwise it is one of `run_not_started`, `consumer_storage_access_not_ready`, `safety_stop`, `render_failed`, `apply_failed`, `readiness_not_observed`, `pod_not_running`, `rebalanced_before_delete`, `delete_failed`, `subject_end_unconfirmed`, `job_still_present`, `successor_render_failed` or `successor_apply_failed`.
- Every trial object holds every key of the example, and every member object holds every key of the subject's. A key whose step did not run is null, with two exceptions: `members` always holds the three role keys, each null when that member was never seen; and the lists are `[]`. A `not_attempted` trial keeps what its earlier steps recorded.
- When `collect-c06-static-smoke` finds no saved trial state, it writes three `not_attempted` trials with reason `run_not_started`, and `consumer_storage_access` null. When saved state holds a final record for fewer than three trials, each trial without one is `not_attempted` with reason `run_not_started`.
- Member fields come from the final read of step 11, except the log fields of the first subject, which come from step 7.
  - `pod`, `pod_uid`, `node` and `registered_utc` are the registration's `pod_name`, `pod_uid`, `node_name` and `registered_utc`.
  - `group_instance_id`, `session_timeout_ms` and `debug` are the registration's `effective_settings` values for `group.instance.id`, `session.timeout.ms` and `debug`, as strings, or null when the key is absent (`ConsumerRecordCodec.cs` lines 14 to 31).
  - `readiness_row` is the row recorded at step 2; it is null for the successor.
- `partition_events` and `consumer_errors` hold the member's rows of kind `partition_event` and `consumer_error`, in `row_sequence` order. Each row keeps only the keys shown, and each list holds at most 64 rows; `rows_truncated` is true when either list was cut. `stop_observed_utc` is the `event_utc` of the member's first `stop_observed` row, or null. `stop_receipt` holds those five fields of `stop-receipt.json`, for the first subject only, or null.
- `log_read` is true when the member's log was read. `log_truncated` is true when the read returned 1048576 bytes or more, and null when the log was not read.
- `kip345_notices` is the number of the member's log lines that contain the text `Broker does not support KIP-345`, or null when its log was not read.
- `joins` lists, in log order, each log line that matches `JoinGroup response: GenerationId (-?[0-9]+), Protocol [^,]*, LeaderId [^ ,]*( \(me\))?, my MemberId [^ ,]*, member metadata count (-?[0-9]+): \(no error\)$`. For each match it keeps `generation_id` (group 1, an integer), `leader` (whether group 2 matched) and `member_count` (group 3, an integer). It holds at most 16 entries, and `joins_truncated` is true when the list was cut. Lines with an error are not kept. Member IDs are not kept. The line format is librdkafka's under `debug=cgrp` (S9, `src/rdkafka_cgrp.c` lines 2358 to 2370), written to stderr by librdkafka's default printer (S10, `src/rdkafka.c` lines 379 to 390), because Confluent.Kafka sets no log callback when no handler is given (S5, `Consumer.cs` lines 761 to 764), and the enrichment consumer gives none (`ConsumerProcessingHandlers.cs` lines 19 to 28; `Program.cs` lines 277 to 291).
- `delete.deletion_timestamp` and `delete.deletion_grace_period_seconds` come from the first watch event received after `issued_at` that carries `metadata.deletionTimestamp`, as in the C18 smoke.
- Times are RFC 3339 UTC strings: as Kubernetes or the worker wrote them, or as the runner records them, with milliseconds. The module parses a worker or runner time with a pattern that accepts 0 to 7 fractional digits and a trailing `Z`, keeps at most the first 6 digits as microseconds, and never calls `datetime.fromisoformat` on a worker time. The worker writes seven digits (`ConsumerRecordCodec.cs` line 114), and Python 3.10's `fromisoformat` accepts only 3 or 6 (CPython v3.10.0 `Lib/datetime.py` lines 310 to 312), while the workflow requires only Python 3.10 or later (`c18-stop-smoke.yml` line 65). This applies the check's P2-1.

### 3.5 Labels

Each `observed` trial gets these labels. They are recorded only: they decide no validity and no verdict. The C06 classifier here is new code in `c06_static_smoke.py`. It is not the C18 verifier, and the C18 run's result does not test it; its unit tests do (decision 7260632673 point 4).
- `member_count`: the number of member prefixes that hold `registration.json` in the final read.
- `new_pod`: true when the successor's `pod` and `pod_uid` both differ from the first subject's; null when the successor was not seen.
- `fidelity`: true when all three members match: the subject and successor have `group_instance_id` `c06-subject`, `session_timeout_ms` `120000` and `debug` `cgrp`, and the witness has `group_instance_id` `c06-witness`, `session_timeout_ms` `30000` and `debug` `cgrp`. False when any value differs; null when any of the three registrations was not read.
- `kip345_notices`: the sum of the three members' counts; null when any is null.
- `witness_rebalanced`: true when the final read holds a witness `partition_event` row whose `row_sequence` is greater than its readiness row's; false when it holds none; null when the witness record was not read.
- `same_partitions`: true when the successor's first `assigned` row has the same partition set as the first subject's readiness row; false when it differs; null when the successor wrote no `assigned` row.
- `same_node`: true when the successor's `node` equals the first subject's; null when either is null.
- `stop_to_successor_assigned_seconds`: the successor's first `assigned` row's `event_utc` minus the first subject's `stop_observed_utc`, in seconds to 3 decimals; null when either is missing. These are two pods' clocks, so read it with `same_node`, as "Takeover timing" in ADR-022 "Amendment 1" does.
- `issued_to_successor_assigned_seen_seconds`: `successor_assigned_seen_at` minus `issued_at`, on the runner clock only, to 1 decimal; null when not seen. It has the 5 s poll's granularity.
- `stopped_subject_role`: `leader` when the first subject's last `joins` entry has `leader` true; `follower` when it has `leader` false; `unknown` when the first subject's log was not read, was truncated, or has no `joins` entry.
- `static_membership`, the first rule that matches:
  1. `not_sent` when `kip345_notices` is 1 or more;
  2. `not_honoured` when all of these hold: `fidelity` is true, `member_count` is 3, `kip345_notices` is 0, `witness_rebalanced` is true, and `witness_event_seen_at` is earlier than `issued_at` plus 110 s;
  3. `honoured` when all of these hold: `fidelity` is true, `member_count` is 3, `new_pod` is true, `kip345_notices` is 0, `witness_rebalanced` is false, `same_partitions` is true, and `observation.end_reason` is `quiet`;
  4. `undetermined` otherwise.
- `stopped_subject_role` does not change `static_membership`.

Basis for 110 s in rule 2. The stopped subject's last heartbeat can be at most one `heartbeat.interval.ms` (3000 ms, `BaselineSettingsCatalog.cs` line 151) before `issued_at`. So its session cannot expire before `issued_at` plus about 117 s, and a witness rebalance first seen before 110 s cannot be the eviction of the stopped member at its session timeout. The threshold is a policy value set by Hari (decision 7260632673 point 2). That a rebalance seen earlier means the ID was not honoured is inference: in an idle group with a fixed subscription, the members have no other cause to rebalance, under the librdkafka text "session timeout, change of subscription, or a new group member joining the group, are the only mechanisms that will trigger a group rebalance for static consumer groups" (S6). This holds only if Event Hubs behaves as that text describes, which is what Q1 tests.

The live positive control for the rebalance detector is the C18 run 46239450604. With dynamic membership, the witness took over the stopped subject's partitions under both `Close` and `Dispose` (C18 hypotheses H1 and H2, verdict pull request 660; decision 7260632673 point 4). That run shows the broker side of a rebalance; it does not test this classifier's code.

### 3.6 Exit status

`run-c06-static-smoke` exits 1 when any trial is `not_attempted` or has `static_membership` `undetermined`, and 0 otherwise. `not_honoured`, `not_sent` and any `stopped_subject_role` are findings, not failures. `collect-c06-static-smoke` writes the evidence file from saved state even after a failure of the run command, and exits 1 only when it cannot write it. Every later step still runs under its `if: always()` condition.

### 3.7 Not scientific

The evidence is a diagnostic. No result is written under `results/`, no `expected.yaml` exists for it, and no archive, judge or candidate is produced. The operations page says so in its first paragraph, and states that the smoke's telemetry in the persistent Application Insights carries `scenario_id` C06 with run IDs that start `c06s-`.

## 4. Requirements

### 4A. Pull request 1

RA1. WHEN `scenarios/C06/scenario.yaml` is loaded, THEN loading succeeds, and the declaration equals the c06-static-member plan's section 3.2 result plus `DebugContexts` = {C0: `cgrp`, C1: `cgrp`}.

RA2. WHEN a C06 entry lacks `debug`, or has a field other than those 3A.2 allows, THEN loading fails with `consumer_processing_shape` at that entry's path.

RA3. WHEN a C06 `debug` value is anything but the plain scalar `cgrp`, THEN loading fails with `consumer_processing_literal` at `consumer_processing.configurations.<id>.debug`.

RA4. WHEN the plan source builds a C06 plan for either configuration and either role, THEN `DebugContexts` is `cgrp`, and every other field is as the c06-static-member plan's requirement R8 sets.

RA5. WHEN `ApplyAndValidate` runs with `DebugContexts` `cgrp`, THEN `configuration.Get("debug")` is `cgrp`. WHEN it runs with any other non-null value, THEN it throws `consumer_plan_invalid` and sets no `debug`. WHEN `DebugContexts` is null, THEN `configuration.Get("debug")` is null. WHEN `ConsumerSettings` holds the key `debug`, THEN it throws `consumer_setting_not_supported`.

RA6. WHEN C03, C10, C01 or C18 is loaded, THEN `DebugContexts` is empty, and their plans have `DebugContexts` null.

RA7. WHEN a registration marker is written for a plan with `DebugContexts` `cgrp`, THEN its `effective_settings` holds `"debug": "cgrp"`.

RA8. WHEN `c5_runtime.py check` runs with the pull request's base and head, THEN it exits 0 and prints `"status": "qualified"` with `"reasons": []`.

RA9. WHEN the qualification file at the head is compared with the base, THEN the only differences are the two shared-input hashes and their assessments, each assessment's last `basis` element being the `<BASIS>` of 3A.6.

### 4B. Pull request 2

R1. WHEN the workflow is dispatched with `confirm_static_smoke` false, or on a ref other than `refs/heads/main`, THEN step `guard` fails before any Azure login.

R2. WHEN the workflow file is read, THEN it equals the C18 smoke workflow with exactly the changes of 3.1.

R3. WHEN `.github/workflows/c06-static-smoke.yml` and its committed copy are compared, THEN they are byte-identical; `check-offline.sh` runs that `cmp` and runs actionlint on the workflow with the `queue` ignore.

R4. WHEN `dispatch-state.py` loads, THEN `WORKFLOWS` equals `("scenario.yml", "cluster-smoke.yml", "b10-abrupt-trial.yml", "archive-smoke.yml", "configuration-isolation-smoke.yml", "c18-stop-smoke.yml", "c06-static-smoke.yml")`, so the sweeper treats a running smoke as an active dispatch (AGENTS.md hard safety rule 6).

R5. WHEN `prepare-c06-static-smoke` runs, THEN `phase.json` has `scenario` C06, `phase` C1, `configuration` C1, `purpose` `c06_static_smoke`, `run_kind` `smoke`, and a run ID that starts `c06s-`.

R6. WHEN the storage write check ends `not_ready`, THEN no member Job is applied, all three trials are `not_attempted` with the reason of 3.3, and the run exits 1.

R7. WHEN trial n starts, THEN the subject Job `<run>-c1-r<n>-consumer-subject` and the witness Job `<run>-c1-r<n>-consumer-witness` are rendered from the unchanged chart and applied, in that order.

R8. WHEN readiness is not met within 120 s of `witness_apply_started`, THEN the trial is `not_attempted` with reason `readiness_not_observed`, no delete is issued, and both Jobs are deleted and confirmed.

R9. WHEN readiness is met, THEN the subject's watch and log stream start before the delete, the pre-delete poll runs 30 s after readiness, and the delete is issued after it with `--wait=false` and no `--grace-period`.

R10. WHEN either member has a `partition_event` row after its readiness row at the pre-delete poll, THEN no delete is issued and the trial is `not_attempted` with reason `rebalanced_before_delete`.

R11. WHEN the subject Job's delete and confirmation fail, or the Job object is still present afterwards, THEN no successor is applied and the trial is `not_attempted` with reason `subject_end_unconfirmed` or `job_still_present`.

R12. WHEN the subject Job is confirmed gone, THEN the successor is rendered with the same Job name and applied, and observation ends at the first of `quiet`, `successor_cap` or `deadline`, exactly as 3.3 step 10 sets.

R13. WHEN observation ends, THEN the final read of 3.3 step 11 runs, and the labels of 3.5 are computed exactly as set there.

R14. WHEN any Job delete or confirmation fails, THEN the safety stop is set and every later trial is `not_attempted` with reason `safety_stop`.

R15. WHEN the run ends by any path after `prepare` succeeded, THEN `collect-c06-static-smoke` writes `c06-static-smoke.json` with the shape of 3.4, and `delete_workload` and `destroy` run.

R16. WHEN the evidence file is written, THEN it contains no key outside 3.4, no consumer-error reason text, no log text and no member ID.

R17. WHEN the run command finishes, THEN its exit status follows 3.6.

R18. WHEN the watch fails to start or ends early, or a member's log is not read, THEN the trial continues: step 7 ends at its 60 s cap; `subject_end.watch_started` records whether the watch started; and an unread log gives `log_read` false, `kip345_notices` null and `joins` `[]`.

R19. WHEN a member's log holds JoinGroup response lines, THEN `joins` and `stopped_subject_role` are computed exactly as 3.4 and 3.5 set, before that member's pod is deleted.

## 5. Invariants and safety rules

- Pull request 1 changes C06 only. C03, C10, C01 and C18 behave exactly as on `main`, and their tests keep every assertion.
- No workflow, verifier, load generator, expected outcome or result changes in pull request 1; its qualification file changes only by the renewal of 3A.6. Pull request 2 changes no worker, chart, scenario file or image; the smoke observes the behaviour of `main` after pull request 1.
- No new project, assembly reference or NuGet package. `debug` and `group.instance.id` reach the client only through the plan, never through a scenario replacement or the `Parchwell.Kafka` override policy.
- One ephemeral environment, applied and destroyed by the smoke job; the `stop` job stops AKS (AGENTS.md hard safety rules 2, 5 and 6).
- No Azure credentials in any agent session; the workflow reaches Azure only through its OIDC identity (rule 3).
- No secret, tenant ID or subscription ID in any file (rule 7).
- No .NET code uses the Kubernetes API; the workflow alone creates and deletes Jobs and pods (ADR-020).
- The successor starts only after the first subject's Job is deleted with no pod left and the Job object is gone, so two processes never hold `c06-subject` in one group at once. If they did, the second would fence the first (S6).
- Dispatch only against `main`, only as section 12 sets (rule 8).
- Warnings are errors; nullable reference types stay on (docs/engineering/dotnet.md).

## 6. Test map

### 6.1 Pull request 1

| Requirement | Test | Inputs | Literal expectation |
|---|---|---|---|
| RA1 | `StaticConsumerProcessingDefinitionTests.Given_CommittedC06File_When_Loading_Then_ExposesStopsInstancesAndStaticMembership` (existing, one assertion block added) | the committed file | every existing assertion unchanged; `DebugContexts` count 2, `DebugContexts["C0"]` `cgrp`, `DebugContexts["C1"]` `cgrp` |
| RA2 | `...Given_WrongEntryShape_When_Loading_Then_Shape` (existing theory, two cases added) | (f) the C0 entry without its `debug` line; (g) the C1 entry without its `debug` line | `consumer_processing_shape` at `consumer_processing.configurations.C0` for (f) and `.C1` for (g) |
| RA3 | `...Given_WrongLiteral_When_Loading_Then_Literal` (existing theory, two cases added) | C0 `debug: cgrp,topic`; C1 `debug: "cgrp"` (quoted, not plain) | `consumer_processing_literal` at `consumer_processing.configurations.C0.debug`, then at `.C1.debug` |
| RA4 | `ScenarioStaticPlanSourceTests.Given_C06_When_PlanBuilt_Then_RolesGetTheirInstanceIds` (existing theory over C0, C1 x subject, witness, one assertion added) | as today | every existing assertion unchanged; `DebugContexts` `cgrp` in all four cases |
| RA5 | `ConsumerStaticPlanTests.Given_DebugContexts_When_Applied_Then_SetOrRejected` (new theory) | valid `cgrp`; invalid `all`, `cgrp,topic`, `CGRP`, empty string | valid: `configuration.Get("debug")` `cgrp`; invalid: `consumer_plan_invalid` and `configuration.Get("debug")` null |
| RA5 | `ConsumerStaticPlanTests.Given_NoDebugContexts_When_Applied_Then_NotSet` (new) | the harness default plan | `configuration.Get("debug")` null |
| RA5 | `ConsumerStaticPlanTests.Given_DebugAsSetting_When_Applied_Then_NotSupported` (new) | `ConsumerSettings` {`debug`: `cgrp`} | `consumer_setting_not_supported` |
| RA6 | `StaticConsumerProcessingDefinitionTests.Given_OtherConsumerItems_When_Loading_Then_NoInstancesOrStaticMembership` (existing theory, one assertion added) | C03, C10, C01, C18 | `DebugContexts` empty |
| RA6 | `ScenarioStaticPlanSourceTests.Given_C18_When_PlanBuilt_Then_GroupInstanceIdIsNull` (existing theory, one assertion added) | C18 options | `DebugContexts` null |
| RA7 | `ConsumerStaticPlanTests.Given_StaticPlan_When_Registered_Then_EffectiveSettingsHoldInstanceId` (existing, one assertion added) | as today, with `DebugContexts` `cgrp` on the first plan | `effective_settings["debug"]` `cgrp`; with the second plan, null `DebugContexts`, the key is absent |
| RA8 | acceptance commands 3 and 4 of 8.1; the hosted step "Qualify verifier mutation runtime" | base and head | `"status": "qualified"`, `"reasons": []` |
| RA9 | acceptance command 5 of 8.1 | the qualification file at base and head | exit 0 and the one output line |

Existing tests. When an existing test's fixture is rejected by a new check, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The pull request's implementation notes list each change with the check that forces it, and the cold review and Codex review check each listed change. Known cases, all under (a): in `StaticConsumerProcessingDefinitionTests.cs`, the `C0Entry` and `C1Entry` fixture texts gain the `debug: cgrp` line as the committed file has it. The replacement texts of the shape cases "C1 without static" and "C0 without instances" also gain it, so each still lacks only the field under test. Any assertion of the old shape message is changed to the message of 3A.2 under (b).

### 6.2 Pull request 2

All tests are offline, with stub commands and a fake clock, in the existing discovery (`infra/scripts/tests/test_phase_bridge.py` exposes the phase suite to `python3 -m unittest discover -s infra/scripts/tests`). The synthetic run ID is `smoke1`.

| Requirement | Test | Inputs | Literal expectation |
|---|---|---|---|
| R1 | `test_c06_static_smoke_workflow.GuardTests.test_guard_refuses_without_confirmation_or_main` | the `guard` script with `GITHUB_REF=refs/heads/main`, `PARCHWELL_CONFIRM_STATIC_SMOKE=false`; then `refs/heads/x` with `true`; then main with `true` and synthetic UUID `00000000-0000-0000-0000-000000000001`; then main with `true` and `not-a-uuid` | exit non-zero, non-zero, 0, non-zero |
| R2 | `test_c06_static_smoke_workflow.ShapeTests.test_differs_from_c18_only_as_planned` | both parsed workflows | after replacing, in the C18 document, exactly the values 3.1 lists, the two documents are equal |
| R2 | `test_c06_static_smoke_workflow.ShapeTests.test_trigger_env_and_commands` | parsed workflow | `on` is the one input of 3.1; the `smoke` env values equal 3.1; steps `prepare`, `smoke_run` and `collect` run the three commands of 3.2; the artifact name and path equal 3.1 |
| R3 | `test_c06_static_smoke_workflow.ShapeTests.test_committed_copy_is_identical` | both files | equal bytes |
| R4 | `test_dispatch_state` assertion at line 190, updated | `dispatch.WORKFLOWS` | the seven-tuple of R4 |
| R5 | `test_c06_static_smoke.CommandTests.test_prepare_writes_c06_c1` | `phase.main(["prepare-c06-static-smoke"])` with `GITHUB_RUN_ID=123`, `GITHUB_RUN_ATTEMPT=1` and the stub inputs the C18 test uses | exit 0; `phase.json` has `scenario` `C06`, `phase` `C1`, `configuration` `C1`, `run_id` `c06s-123-1`, `purpose` `c06_static_smoke` and `run_kind` `smoke` |
| 3.2 | `test_c06_static_smoke.CommandTests.test_main_dispatch` | `phase.main(["run-c06-static-smoke"])` with the module's `run` stubbed to return 1; then `phase.main(["run-c06-static-smoke", "x"])`; then the existing C18 dispatch test, unchanged | 1; then 2; then the C18 test passes |
| R6 | `test_c06_static_smoke.StorageTests.test_not_ready_skips_all_trials` | a storage check stub returning `not_ready`; then the same with its Job delete failing | three trials `not_attempted` with reason `consumer_storage_access_not_ready`; then with `safety_stop`; no `kubectl apply` of a member Job; exit 1 |
| R7 | `test_c06_static_smoke.TrialTests.test_jobs_per_trial` | stubs that make every trial `honoured` | apply calls, in order, for trial 1: `smoke1-c1-r1-consumer-subject`, `smoke1-c1-r1-consumer-witness`, then `smoke1-c1-r1-consumer-subject` (the successor); the same for r2 and r3 |
| R8 | `test_c06_static_smoke.TrialTests.test_readiness_timeout` | a listing that never shows two registrations; fake clock | `not_attempted`, reason `readiness_not_observed`; no `kubectl delete pod`; `delete_check_job` called for both Jobs |
| R8 | `test_c06_static_smoke.TrialTests.test_readiness_conditions` | (a) subject 0 to 15, witness 16 to 31; (b) subject 0 to 16, witness 16 to 31; (c) subject 0 to 15, witness 16 to 30; (d) one registration only | (a) ready; (b) `overlap`; (c) `coverage`; (d) `member_count` |
| R9 | `test_c06_static_smoke.TrialTests.test_delete_after_delay_with_streams_started` | ready at t = 20 s | watch and log started before the delete; pre-delete poll at t = 50 s; delete argv `["kubectl", "delete", "pod", <pod>, "-n", "parchwell", "--wait=false", "--request-timeout=30s"]` |
| R10 | `test_c06_static_smoke.TrialTests.test_rebalance_before_delete` | at the pre-delete poll, the witness has a `revoked` row with `row_sequence` one above its readiness row | `not_attempted`, reason `rebalanced_before_delete`; no `kubectl delete pod` |
| R11 | `test_c06_static_smoke.TrialTests.test_subject_end_unconfirmed` | the subject Job's confirm returns one pod | `not_attempted`, reason `subject_end_unconfirmed`; no successor apply; later trials `safety_stop` |
| R11 | `test_c06_static_smoke.TrialTests.test_job_still_present` | the Job-absence read returns a Job object | `not_attempted`, reason `job_still_present`; no successor apply |
| R12 | `test_c06_static_smoke.TrialTests.test_observation_end` (theory) | delete at t = 50 s, witness apply started at t = 0: (a) successor assignment first seen at t = 80 s; (b) at t = 160 s; (c) never, with the successor applied at t = 60 s; (d) at t = 330 s | (a) `quiet`, ended at t = 200 s (150 s after the delete); (b) `quiet`, ended at t = 220 s; (c) `successor_cap`, ended at t = 240 s; (d) `deadline`, ended at t = 350 s |
| R13, 3.5 | `test_c06_static_smoke.ClassifyTests` (one case per row below) | the label inputs below | as listed |
| R14 | `test_c06_static_smoke.TrialTests.test_cleanup_failure_sets_safety_stop` | trial 1's witness Job confirm returns one pod | trial 1 keeps its labels; trials 2 and 3 `not_attempted`, reason `safety_stop` |
| R15 | `test_c06_static_smoke.CollectTests.test_collect_without_run_state` | no saved trial state | three trials `not_attempted`, reason `run_not_started`; `consumer_storage_access` null; keys equal 3.4 |
| R15, R16 | `test_c06_static_smoke.CollectTests.test_collect_after_failure_and_keys` | saved state for trial 1 only; a witness record with a `consumer_error` row whose `reason` is `secret-text`; a successor log with the KIP-345 line below and the JoinGroup line below | file written; the top-level, trial and member keys equal 3.4 exactly; `secret-text`, `STATICMEMBER`, `JOINGROUP` and `rdkafka-mid-1` absent from the file; successor `kip345_notices` 1 and `joins` `[{"generation_id": 4, "leader": false, "member_count": 0}]`; trials 2 and 3 `run_not_started` |
| R16 | `test_c06_static_smoke.CollectTests.test_rows_truncated` | a witness record with 70 `partition_event` rows; a witness log with 20 matching JoinGroup lines | 64 rows kept, `rows_truncated` true; 16 joins kept, `joins_truncated` true |
| R17 | `test_c06_static_smoke.ExitTests` | the label sets below | as listed |
| R18 | `test_c06_static_smoke.TrialTests.test_watch_and_log_not_started` | watch and log stubs exit 1 at start | step 7 ends 60 s after `issued_at`; `subject_end.watch_started` false; subject `log_read` false, `kip345_notices` null and `joins` `[]`; `stopped_subject_role` `unknown`; `static_membership` `undetermined` |
| R19 | `test_c06_static_smoke.LogTests.test_join_lines` (theory) | single lines below | as listed |
| R19 | `test_c06_static_smoke.TrialTests.test_logs_read_before_pod_delete` | stubs that record the call order | the subject's stream is stopped and parsed before `kubectl delete job` of the subject Job; each `kubectl logs` read of the witness and successor comes before `kubectl delete job` of its Job |

Fixture lines for `CollectTests` and `LogTests`:
- KIP-345 line: `%5|1.000|STATICMEMBER|rdkafka#consumer-1| [thrd:x]: Broker does not support KIP-345 (requires Apache Kafka >= v2.3.0): consumer configuration ` followed by `` `group.instance.id` (c06-subject) will not take effect ``.
- JoinGroup line J1: `%7|1.000|JOINGROUP|rdkafka#consumer-1| [thrd:main]: GroupCoordinator/0: JoinGroup response: GenerationId 4, Protocol range, LeaderId rdkafka-mid-2, my MemberId rdkafka-mid-1, member metadata count 0: (no error)`.

`LogTests.test_join_lines` cases: (1) J1 -> one join, `generation_id` 4, `leader` false, `member_count` 0. (2) J1 with `LeaderId rdkafka-mid-1 (me)` and `member metadata count 2` -> `leader` true, `member_count` 2. (3) J1 ending `: Broker: Unknown member` -> no join. (4) J1 with `GenerationId -1` -> `generation_id` -1. (5) J1, then case 2's line -> two joins in that order, and `stopped_subject_role` `leader` when this is the first subject's log.

`ClassifyTests` cases. Unless a case says otherwise: `issued_at` is `2026-12-01T10:00:00.000Z`; the fidelity values are as 3.5 requires; `member_count` is 3; `new_pod` is true; all `kip345_notices` are 0; the witness readiness row sequence is 3, with no later row; the subject readiness partitions are 0 to 15; the successor's first `assigned` row has partitions 0 to 15 at `2026-12-01T10:00:20.500Z`; the subject's `stop_observed_utc` is `2026-12-01T10:00:00.900Z`; `end_reason` is `quiet`; and the first subject's last join has `leader` true.
1. Defaults -> `honoured`; `stop_to_successor_assigned_seconds` 19.600; `stopped_subject_role` `leader`.
2. Successor `kip345_notices` 1 -> `not_sent` (rule 1 wins over every other value).
3. Witness row with sequence 4, `witness_event_seen_at` `2026-12-01T10:01:49.999Z` -> `not_honoured`.
4. As case 3, with `witness_event_seen_at` `2026-12-01T10:01:50.000Z` -> `undetermined` (boundary: not earlier than 110 s).
5. Successor `group_instance_id` null -> `fidelity` false, `undetermined`.
6. Witness `session_timeout_ms` `120000` -> `fidelity` false, `undetermined`.
7. Successor partitions 0 to 14 -> `same_partitions` false, `undetermined`.
8. `end_reason` `deadline` -> `undetermined`.
9. `member_count` 2 (no successor) -> `new_pod` null, `same_partitions` null, `undetermined`.
10. Successor `pod_uid` equal to the subject's -> `new_pod` false, `undetermined`.
11. Witness log not read -> `kip345_notices` null, `undetermined`.
12. Witness record not read -> `witness_rebalanced` null, `undetermined`.
13. Successor node `n2`, subject node `n1` -> `same_node` false; `static_membership` still `honoured`.
14. As case 3, with the witness log not read -> `kip345_notices` null, `undetermined`.
15. Defaults with the worker's seven-digit times: subject `stop_observed_utc` `2026-12-01T10:00:00.9000000Z`, successor first `assigned` row `event_utc` `2026-12-01T10:00:20.5000000Z` -> `stop_to_successor_assigned_seconds` 19.600, `static_membership` `honoured`.
16. Witness `debug` null -> `fidelity` false, `undetermined`.
17. First subject's last join `leader` false -> `stopped_subject_role` `follower`; `static_membership` still `honoured`.
18. First subject `log_truncated` true -> `stopped_subject_role` `unknown`; `static_membership` still `honoured`.

`ExitTests` cases: three `honoured` -> 0; one `not_honoured` -> 0; one `not_sent` -> 0; one `undetermined` -> 1; one `not_attempted` -> 1; three `honoured` with `stopped_subject_role` `unknown` -> 0.

Existing tests. The rule of 6.1 applies. Known cases: the files of section 2.2 items 9, 11 and 12, and the `WORKFLOWS` tuple, each an added value, changed exactly as those items state. A test that today asserts that `phase.py` refuses C06, if one exists, falls under (b).

## 7. Deployment assumptions

Each assumption is settled or recorded by the smoke, or by an offline test; none is accepted as a risk by this plan. Q1 to Q5 of section 1 are the smoke's questions, not assumptions it relies on.

| Assumption | How its evidence was taken | Covered by |
|---|---|---|
| A1. A C06 C1 subject and witness both register and hold disjoint assignments covering partitions 0 to 31 within 120 s, with `group.instance.id` and `debug` set. | C18 run 46239450604 reached two-member readiness with dynamic membership. The C18 smoke had one idle member ready well within its trial time (#613 control action 7239231113). Both on a fresh connection; the smoke idle. Not taken with either setting. | The readiness record and R8; a failure is `readiness_not_observed`. |
| A2. The librdkafka KIP-345 notice and JoinGroup debug lines reach the container log word for word. Sources: librdkafka logs the notice at `LOG_NOTICE` (S4) and the JoinGroup line under `debug=cgrp` (S9); the default `log_level` is 6, which includes notice (S3, CONFIGURATION.md line 45); with no log handler, Confluent.Kafka sets no log callback (S5), so librdkafka's default printer writes the message text to stderr (S10); the enrichment consumer sets no handler; and the worker's own stderr line reached the log stream in the C18 smoke. | Source read; the stderr path observed live in the C18 smoke, fresh connection, idle. | `kip345_notices`, `joins`, `log_read` and `log_truncated` recorded per member; R18 and R19. A null count makes the label `undetermined`; a missing join makes the role `unknown`. |
| A3. A foreground Job delete returns, and the Job object is gone, before step 8 reads it. | Not taken. | Step 8 and R11 show a remaining Job as `job_still_present`. |
| A4. The successor pod starts and joins within 180 s of its apply. | Not taken. | `successor_cap` and `successor_registered_seen_at` are recorded. |
| A5. The witness's window ends no earlier than `witness_apply_started` plus 360 s. | Source read (`ConsumerProcessingWorker.cs` lines 41 to 79: the window starts after registration and subscribe, which follow the pod's start, which follows the apply). Not live. | The `deadline` of 350 s keeps a 10 s margin; the witness's `partition_events` list shows any late row. |
| A6. `debug=cgrp` output for one idle member over 360 s stays under the 1048576-byte log read limit. | Not taken. | `log_truncated` recorded; a truncated first-subject log makes the role `unknown` (ClassifyTests case 18). |

## 8. Acceptance commands

### 8.1 Pull request 1

Run on the branch before the pull request, each with its evidence in the description:
1. `dotnet build -warnaserror` -> 0 warnings, 0 errors.
2. `./scripts/verify-dotnet.sh --project Parchwell.Scenarios.Tests --project Parchwell.Enrichment.Tests` -> all pass, including the tests of 6.1. Recorded as a partial run (docs/agents/pull-requests.md "Verification gates" item 1).
3. `python3 -m unittest discover -s tests/Parchwell.Verifier.Tests/Mutation -p 'test_c5_*.py' -v` -> all pass.
4. With full history (`git fetch --unshallow origin` if the clone is shallow): `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base "$(git merge-base origin/main HEAD)" --head "$(git rev-parse HEAD)" --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` -> exit 0, `"status": "qualified"`, `"reasons": []`. The output, apart from its `assessed_inputs` list, goes in the description.
5. The script of the c06-static-member plan's acceptance command 10 (`items/650/plan-c06-static-member.md` at `c9c821a9d10aa461235c43cb64fe61b0372f48c0`, section 8), run from the repository root, with its one `startswith` argument replaced by `'Plan c06-static-smoke revision 2, pull request c06-leader-debug (issue 650'` -> exit 0 and the one line `qualification diff: 2 shared inputs, assessments of the same 2 paths only`.
6. `git diff --name-only origin/main...HEAD` -> only the files of section 2.1.
7. An ASCII scan of the changed files -> no character outside ASCII.

### 8.2 Pull request 2

Run on the branch before the pull request, each with its evidence in the description:
1. `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'` -> all pass, including the new suites.
2. `bash infra/scripts/lifecycle/check-offline.sh` -> exit 0, with the new `cmp` and actionlint lines in its output.
3. `cmp .github/workflows/c06-static-smoke.yml docs/operations/workflows/c06-static-smoke.yml.txt` -> no output, exit 0.
4. `diff <(sed 's/c18-stop-smoke/X/g; s/c06-static-smoke/X/g' .github/workflows/c18-stop-smoke.yml) <(sed 's/c18-stop-smoke/X/g; s/c06-static-smoke/X/g' .github/workflows/c06-static-smoke.yml)` -> only the lines 3.1 changes. The output goes in the description.
5. `git diff --name-only origin/main...HEAD` -> only the files of section 2.2.
6. An ASCII scan of the changed files -> no character outside ASCII.

## 9. Sources

Tools: Microsoft Learn MCP (search); `curl` of raw files from GitHub at pinned tags and commits; repository files on `main` at the base commit. All read 2026-11-29.
- S1. Microsoft, Apache Kafka client configurations for Azure Event Hubs (https://learn.microsoft.com/azure/event-hubs/apache-kafka-configurations): the librdkafka "Consumer only" table gives `session.timeout.ms` recommended 30000, constraint 6000 to 300000, and `heartbeat.interval.ms` "Don't change this value". "Troubleshooting common issues", "Frequent consumer rebalancing": "Consider setting unique `group.instance.id` per consumer instance to reduce rebalances from transient disconnections".
- S2. Microsoft, Event Hubs features, "Architecture" (https://learn.microsoft.com/azure/event-hubs/event-hubs-features#architecture): "When a new member joins or an existing member leaves, the group rebalances"; "To reduce unnecessary rebalancing from transient disconnections, set a unique `group.instance.id` per consumer instance (static membership)."
- S3. librdkafka v2.16.0 CONFIGURATION.md:
  - line 24: `debug`, "Consumer: consumer,cgrp,topic,fetch";
  - line 45: `log_level` default 6;
  - line 129: `group.instance.id`, static members "are able to leave and rejoin a group within the configured `session.timeout.ms` without prompting a group rebalance"; "Requires broker version >= 2.3.0";
  - line 131: `session.timeout.ms`, "If no hearts are received by the broker for a group member within the session timeout, the broker will remove the consumer from the group and trigger a rebalance".
- S4. librdkafka v2.16.0 `src/rdkafka_request.c`:
  - lines 2062 to 2063: JoinGroup versions 0 to 5;
  - lines 2079 to 2080: the instance ID is written only at version 5 or later;
  - lines 2117 to 2127: the `STATICMEMBER` notice at `LOG_NOTICE`, "Broker does not support KIP-345 (requires Apache Kafka >= v2.3.0): consumer configuration `group.instance.id` (%s) will not take effect".
- S5. Confluent.Kafka v2.16.0 `src/Confluent.Kafka/ConsumerBuilder.cs` lines 220 to 222: "If not specified, a default callback that writes to stderr will be used." `src/Confluent.Kafka/Consumer.cs` lines 761 to 764: the log callback is set only when a handler is given.
- S6. librdkafka v2.16.0 INTRODUCTION.md lines 1676 to 1697, "Static consumer groups". Static members "will not send a leave group request on close - session timeout, change of subscription, or a new group member joining the group, are the only mechanisms that will trigger a group rebalance for static consumer groups". A new consumer with the same `group.instance.id` fences the existing one with a fatal error.
- S7. Repository, on `main` at the base:
  - `.github/workflows/c18-stop-smoke.yml`;
  - `infra/scripts/phase/c18_stop_smoke.py`; `infra/scripts/phase/consumer_repeat.py` lines 183 to 201 and 517 to 603;
  - `infra/scripts/phase/phase.py` lines 22 to 30, 79 to 83, 217 to 230, 461 to 530, 586, 679 to 693 and 1801 to 1834;
  - `infra/scripts/lifecycle/dispatch-state.py` line 19; `infra/scripts/lifecycle/check-offline.sh` lines 54 and 166 to 178;
  - `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs`, `ConsumerProcessingOptions.cs`, `ConsumerProcessingPlan.cs`, `ScenarioConsumerProcessingPlanSource.cs`, `ConsumerRecordCodec.cs` and `ConsumerProcessingHandlers.cs`; `src/Parchwell.Enrichment/Program.cs` lines 277 to 291;
  - `src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs` lines 154 to 171; `src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs` lines 60 to 112 and 176 to 216;
  - `src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` lines 147 to 172; `src/Parchwell.Kafka/Configuration/KafkaScenarioOverrideSetting.cs` line 148;
  - `src/Parchwell.Verifier/Common/Consumer/ScenarioConsumerVerificationPlanSource.cs` lines 30 to 37;
  - `scenarios/C06/scenario.yaml`; `docs/operations/scenario-contract.md` lines 147 to 192; `tests/Parchwell.Scenarios.Tests/StaticConsumerProcessingDefinitionTests.cs`; `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` lines 102 and 106; `.github/CODEOWNERS`.
- S8. kubectl logs reference, kubernetes/website `38552b318453cbf9e282f36262a6f163bb7a8017`, `content/en/docs/reference/kubectl/generated/kubectl_logs/_index.md`: line 153, `--limit-bytes` "Maximum bytes of logs to return. Defaults to no limit."; line 209, `--tail` "Defaults to -1 with no selector, showing all log lines". Which end `--limit-bytes` keeps is not stated, so A6 covers it.
- S9. librdkafka v2.16.0 `src/rdkafka_cgrp.c` lines 2358 to 2370: under the `CGRP` debug context, the line "JoinGroup response: GenerationId %d, Protocol %s, LeaderId %s%s, my MemberId %s, member metadata count %d: %s", where the second `%s` is " (me)" when the leader ID equals the member's own ID, and the last is the error string or "(no error)". The statistics `cgrp` object has no leader field (STATISTICS.md lines 203 to 213).
- S10. librdkafka v2.16.0 `src/rdkafka.c` lines 379 to 390: the default printer writes `%<level>|<seconds>.<milliseconds>|<facility>|<name>| <message>` to stderr.
- docs/blueprint.md S1, S6, S52 and S53, as ADR-022 "Amendment 1" cites them.

## 10. Plan-check answers

(a) Effort that scales with a number unknown at planning time:
- Pull request 1: the renewal of 3A.6 runs once per head that changes a renewed file or merges `main`. The number of such heads is not known now; each run is one command, and the stop rule bounds it.
- After pull request 1 merges: one mutation campaign, capped in section 12.
- Pull request 2: none. The trial count and every bound are fixed in 3.3 and 3.4. The storage check keeps its existing 1800 s cap. The evidence lists are capped at 64 rows per kind and 16 joins per member.

(b) Stricter than the parent. The parent's split entry names the sequence and the records. This plan adds:
- the KIP-345 notice count (Q2), because D2 says no error would show that the ID was not sent;
- the pre-delete rebalance check (R10), so a rebalance before the stop is not read as a finding;
- the Job-absence check (R11);
- the minimum observation of 150 s after the delete, so an eviction at the subject's session timeout falls inside the observation;
- the 110 s threshold, so a late rebalance is not read as non-honour;
- the leader role, from decision 7260632673 point 5;
- the `debug` literal check of 3A.2, which follows the pattern of every other C06 literal.

(c) Tests that depend on code, data or behaviour neither on `main` nor in this set: none offline. Pull request 2 depends on pull request 1, which this set contains. The live behaviours are Q1 to Q5, which the smoke records, and A1 to A6 in section 7. A6 (which end `--limit-bytes` keeps, and the volume of `cgrp` output) is settled by no source read; `log_truncated` records it, and a truncated subject log gives role `unknown`.

## 11. Open questions for Hari

None.

## 11a. Questions answered by Hari

Revision 1's four questions were answered by [decision 7260632673](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7260632673). The setting route was answered by [decision 7260728144](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7260728144). Both were confirmed by Hari's thumbs-up. Answers:
1. Policy values: accepted as proposed (3 trials; readiness cap 120 s at 5 s; D 30 s; subject end cap 60 s; successor cap 180 s; quiet 60 s; at least 150 s after the delete; deadline 350 s after the witness apply; rebalance threshold 110 s; polls every 5 s; `timeout-minutes: 360`).
2. Dispatch: one dispatch after merge, by the control session, cap one, with the exhaustion action of section 12.
3. No dynamic control trial. The C18 run is the live positive control, and the unit tests cover the classifier.
4. Group leader: Microsoft's pages read on 2026-11-29 say nothing about a group leader, and the FAQ says Event Hubs "doesn't use any Apache Kafka code" (decision 7260632673 point 5). So the Apache Kafka 3.6.0 leader rule says nothing about Event Hubs, and the start order is not used to choose the leader. Level 1 is adopted (3.4 `joins`, 3.5 `stopped_subject_role`); level 2 is tracked in section 12.
5. Setting route: option (A), as section 3A sets, in a set of two pull requests.

## 12. Deferred work

Mutation acceptance for pull request 1 (decision 7260728144 point 2; docs/agents/factory.md "Evidence pack"). One campaign on `main` after pull request 1 merges, in the steps of docs/operations/verifier-mutation.md lines 38 to 41: one dispatch of `verifier-c5-mutation-companion.yml`, then one of `verifier-c5-mutation.yml` on the same `main` commit with the companion's run ID and attempt, with the failed-job re-runs those steps allow (at most attempt 5 per run). Neither workflow has a job in `parchwell-scenarios`, so AGENTS.md hard safety rule 8 allows the dispatch on `main`.
- On the verdict path; it cannot run before merge, because the evidence must come from `main`.
- Responsible: the control session that coordinates this issue.
- Completion evidence: the coordinator's `summary.json` reporting `measurement_complete: true` and `break_passed: true` and naming a `main` commit that includes the merge, linked on #650 in a `## Control action` comment with both run links.
- Cap: that one campaign. Exhaustion action: `record the gap and continue`; a failed or incomplete campaign is recorded on #650, a fix issue is opened as "Evidence pack" requires, and a second campaign is Hari's decision.
- Gate it blocks: the C06 evidence pack (#597 split entry 6). It does not block pull request 2 or its dispatch, which change no mutation input.

Smoke dispatch (execution after pull request 2 merges). On the C06 verdict path, because the C06 plan needs its evidence (ADR-022 "Amendment 1" consequences, lines 839 and 840). It cannot run before merge, because only a merged workflow on `main` may be dispatched (AGENTS.md hard safety rule 8). The workflow has a job in environment `parchwell-scenarios`, so the control session of #650 dispatches it within this approved plan's cap (decision 7260632673 point 3), and Hari approves the environment where he keeps a required reviewer.
- Prerequisites: both pull requests merged; no other ephemeral environment exists (rule 5); no dispatch active.
- Cap: one dispatch. Exhaustion action: if the dispatch ends without three `observed` trials, or `run-c06-static-smoke` exits 1, the control session posts the run link and `c06-static-smoke.json` on #650 and hands off to Hari; a second dispatch is Hari's decision.
- Completion evidence: a `## Control action` comment on #650 with the run link, the artifact ID and digest, and each trial's labels, times and `stopped_subject_role`.
- Gate it blocks: the plans of C06 pull requests 3 to 5.

Level 2 tracking (decision 7260632673 point 6). After the dispatch, the control session reads `stopped_subject_role` in each trial. A level 2 follow-up, which chooses the stopped member by role to test a leader restart on purpose, is planned before the C06 `expected.yaml` plan when any of these holds:
- every trial's stopped subject had the same role;
- the `static_membership` label differs between a leader trial and a follower trial;
- any trial's role is `unknown`.

Otherwise the C06 result states the roles observed, and no level 2 runs. The control session records on #650 which case applied. Responsible: the control session. Gate it blocks: the C06 `expected.yaml` plan.

Telemetry filter (check note N4). The smoke's telemetry in the persistent Application Insights carries `scenario_id` C06, so every later C06 query, in the C06 plan, its verifier and its evidence pack, filters on the run ID and excludes run IDs that start `c06s-`. Responsible: the planning session of C06 pull requests 3 to 5. Gate it blocks: the approval of those plans.

C06 pull requests 3 to 5 of the approved split (approval 7256817108, section 12): the scenario's completion, with `session.timeout.ms` sized from this smoke and `scenarios/C06/expected.yaml`; the workflow admission in `scenario.yml`, the successor Job step and a separate evidence destination per subject instance; and the verifier, with mutation acceptance on `main`. The verifier plan must also expect `debug` `cgrp` in every C06 member's effective settings, the witness included. ADR-022 "Amendment 1" "Configuration fidelity" says "The witness's must match the baseline, and its own `group.instance.id` when the configuration names one", so that plan proposes the blueprint wording that covers the declared `debug`, for Hari. Deferral is required, not chosen: ADR-022 "Amendment 1" (line 839) and docs/agents/factory.md "Item lifecycle" step 1 hold the C06 plan behind the smoke. Each is on the verdict path. Responsible: a `plan-pr` session on #650 after the smoke evidence is posted. Gate it blocks: the approval of those plans, and so entries 4 and 6 of the #597 split.

The `collect_job` note of approval 7256817108 section 12 entry 2 is met by not using `collect_job`: this smoke keeps its evidence in its own file. The overwrite problem remains for pull request 4, which carries it.

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract in section 3A or 3, a requirement in section 4, or the scope in section 2. For pull request 1, that includes any need to change `ConsumerProcessingWorker.cs`, `ConsumerRecordCodec.cs`, `Program.cs`, `src/Parchwell.Kafka/`, a workflow or the verifier. It also stops if `renew` refuses or rejects the head, if `check` rejects the renewed head, or if acceptance command 5 of 8.1 fails. For pull request 2, it includes any need to change the worker, the chart, the scenario file, `consumer_repeat.py`, `pod_watch.py` or `scenario.yml` to make the smoke run. For either, it stops if a test cannot express a requirement with the literal values of section 6.

## 14. Size estimate

Estimate, dated 2026-11-29. Not measured; reported, not enforced.
- Pull request 1: about 250 to 400 changed lines in 9 files. Basis: the c06-static-member pull request's reader, contracts and worker changes (plan c06-static-member, section 14), of which this is a small part: the qualification file about 75 (that pull request's renewal changed 44 added and 30 removed lines), reader and contracts about 30, worker about 25, documentation about 10, scenario file 2, tests about 100 to 250.
- Pull request 2: about 2,100 to 2,700 changed lines in 14 files. Basis: the C18 smoke's files on `main` (`c18-stop-smoke.yml` 271 lines, `c18_stop_smoke.py` 466 lines, `test_c18_stop_smoke.py` 598 lines, `test_c18_stop_smoke_workflow.py` 92 lines, `c18-stop-smoke.md` about 50 lines): workflow and copy about 545, module about 700 to 850, tests about 800 to 1,100, operations page about 80, the rest under 40.
