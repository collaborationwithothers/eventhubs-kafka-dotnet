Revision: 3

Changes since revision 2, applying #650 [decision 7256084112](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7256084112), confirmed by Hari's thumbs-up (`scripts/decision-log.py --issue 650`, read 2026-11-29), which amends the approved revision 2 after the implementing session's [handoff 7255849583](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7255849583):
- Point 1. Section 2 item 14 allows `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` to change, only by the renewal of the two shared inputs this pull request changes, in the way the C18 pull request renewed them. Section 3.5 pins the command and its basis text. Requirements R15 and R16, acceptance commands 8 to 10 and two stop-rule triggers are added. "Paths that must not change" now excepts item 14.
- Point 2. Section 12 names the post-merge mutation campaign on `main` that docs/agents/factory.md "Evidence pack" (line 184) asks for, with its responsible session, cap, exhaustion action and gate. Section 5 no longer says "Nothing is dispatched" without that exception.
- Point 3. Section 2 item 10 adds the subset assertion at `test_consumer_chart.py` line 372, which the cold review found missing.
- The revision 2 check's P2-1 is applied to acceptance command 2 with that check's literal text. Its P2-2 stays an implementation instruction, as the approval recorded.
- Sections 1, 9, 10 and 14 are updated for the above. The base is unchanged.

This revision changes scope and adds requirements, so it gets a fresh check (decision 7256084112 point 4).

# c06-static-member: C06 declaration and static members in the worker

This plan covers the first pull request of C06 (static group membership). It lets scenario C06 declare its stop, its number of subject instances and, in C1, a `group.instance.id` for the subject and a different one for the witness, and it lets the enrichment worker run C06 members with those values. It changes no workflow, verifier, load generator or expected outcome, dispatches nothing and publishes no result. The C06 smoke that settles whether Event Hubs honours `group.instance.id` needs this pull request, because today's worker rejects the setting; the smoke is planned next, in its own plan (section 12).

Base commit: `main` at `ff68862d3e89bde9b1dad6a5a08597180fbb59f3` (the merge of #648). Revision 1 was written against `5827218da825efe2dc1489f9f3bf4d91f3dcf66d`; every repository citation below holds at both commits.

## 1. Goal and authority

Goal. After this pull request, a C06 member Job rendered by the chart starts, registers and joins its group with exactly the settings the scenario names, and records them in its registration marker. Today three things stop that (read on `main` at the base commit):
- The worker admits only C03, C10, C01 and C18 (`src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingOptions.cs` line 27; `ScenarioConsumerProcessingPlanSource.cs` line 25; `charts/parchwell/templates/_consumer.tpl` line 2).
- The worker accepts only `session.timeout.ms`, `max.poll.interval.ms` and `enable.auto.offset.store`; any other key fails with `consumer_setting_not_supported` (`ConsumerProcessingPlan.cs` lines 40 to 45).
- The scenario format gives configuration overrides per Kafka client role, and the subject and witness share the `EnrichmentConsumer` role; replacements apply to the subject only and the witness runs the baseline (`docs/operations/scenario-contract.md` line 166; `ScenarioConsumerProcessingPlanSource.cs` lines 49 to 51). So the witness's own `group.instance.id`, which ADR-022 "Amendment 1" requires, cannot be expressed today.

Authority, in creation order:
- The issue body of #650 (split entry 3 of #597; planning by Claude Code with this skill).
- On parent #597, the split approved by [decision 7236013792](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7236013792) point 2, and [decision 7235680921](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7235680921) points 1, 2, 3 and 6, as the issue body cites them.
- #650 [decision 7255375760](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7255375760) (confirmed), points 1 to 6: this pull request ahead of the smoke; `120000` provisional; the instance IDs; the C06 split; D4's packaging test; and the approval route, adopting #499 [7234963031](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/499#issuecomment-7234963031) and #597 [7237175612](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7237175612) for this issue.
- #650 [decision 7255394781](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7255394781) (confirmed), which corrects point 5 of 7255375760: D1 to D3 accepted by name for this pull request only.
- #650 [approval 7255570828](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7255570828) of revision 2 at `60d6eded11cd43e433045f576c67b25073a4999d`, with the revision 2 check's P2-1 and P2-2 applied in implementation.
- #650 [decision 7256084112](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7256084112) (confirmed), which amends that approved plan: (1) add the qualification file to the allowed paths, with the renewal or assessment of `ScenarioContracts.cs` and `ConsumerProcessingDefinitionReader.cs` as the C18 pull request did, and an acceptance command that runs `c5_runtime.py check`; (2) name the post-merge `verifier-c5-mutation.yml` run on `main`; (3) add the subset assertion at `test_consumer_chart.py` line 372 to item 10; (4) one fresh check, a clean result approved under decision 7255375760 point 6; the implementing session then resumes from `claude/650-c06-static-member-wip` at `a0e2c450ce64207af227b43331ccfa69b5419534`. This plan reads point 2 as deciding that the run is part of this plan: section 12 names it with a cap of one campaign, dispatched by the control session. Neither mutation workflow has a job that uses the `parchwell-scenarios` environment (`.github/workflows/verifier-c5-mutation.yml` and `verifier-c5-mutation-companion.yml`, read on `main` at the base), so AGENTS.md hard safety rule 8 allows its dispatch on `main` only.
- docs/agents/factory.md "Evidence pack" (lines 184 and 186) and docs/operations/verifier-mutation.md "Runtime qualification diagnostics" (line 10, the mutation inputs; line 89, the version 2 renewal; lines 38 to 41, the campaign steps).
- docs/blueprint.md ADR-022 "Amendment 1: C18, C06 and C04" (lines 804 to 845), in particular "Stop", "Subject instances", "Static membership", "Consumer errors", "Configuration fidelity" and its consequences at lines 837 to 840; section 12 "Folded into existing items", C06 row (line 1334).
- docs/agents/factory.md "Item lifecycle" step 1: "A plan that changes live infrastructure is not approvable until a live smoke run of that design exists. A smoke-only pull request may precede plan approval for this purpose."

What the authorities settle for this pull request: two configurations only (issue body; decision 7236013792 point 1); C0 dynamic and C1 static (ADR-022 "Amendment 1" context, line 806); one stop and one rejoin of Job members (decision 7235680921 point 1; section 12 C06 row); the stop is the workflow deleting the first subject instance's pod (decision 7235680921 point 3); every subject instance uses the subject's value and the witness its own, different value (Amendment 1 "Static membership"). What they left open was answered by Hari (section 11a).

## 2. Scope

One pull request, named `c06-static-member`. It is pull request 1 of the C06 split this plan proposes (section 12).

Files allowed to change:
1. `scenarios/C06/scenario.yaml` (new; content in 3.1).
2. `src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs` (3.2).
3. `src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs` (3.2).
4. `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingOptions.cs` (line 27 only, 3.3).
5. `src/Parchwell.Enrichment/ConsumerProcessing/ScenarioConsumerProcessingPlanSource.cs` (3.3).
6. `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingPlan.cs` (3.3).
7. `src/Parchwell.Enrichment/Parchwell.Enrichment.csproj`: one `Content` line for `scenarios/C06/scenario.yaml`, in the form of line 15, and nothing else. Protected (`*.csproj` in `.github/CODEOWNERS`), so Hari merges this pull request.
8. `charts/parchwell/templates/_consumer.tpl` lines 2, 13 and 138 (3.4).
9. `charts/parchwell/values.schema.json`: the `scenario_id` enums at lines 12 to 34 and 1185 to 1195, and line 1230 (3.4).
10. `charts/parchwell/tests/test_consumer_chart.py`: `PAIRS` at line 14 gains `('C06', 'C0'), ('C06', 'C1')`; the subset assertion at line 372 becomes `assert {'C01', 'C03', 'C06', 'C10', 'C18'} <= set(schema['properties']['scenario_id']['enum'])`; the count assertion at line 377 becomes `assert len(members) == 28 and len(verifiers) == 16`, the counts the extended `PAIRS` produces; and the tests of 6 below.
11. `docs/operations/scenario-contract.md` "Consumer processing declarations" (lines 147 to 186) and `docs/operations/chart-contract.md` lines 11, 155 and 169: each list of consumer scenarios gains C06, and the C06 rows of 3.1 and 3.2 are added. The rule is stated once, in scenario-contract.md; chart-contract.md names the scenario set only.
12. New test files: `tests/Parchwell.Scenarios.Tests/StaticConsumerProcessingDefinitionTests.cs`, `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/ScenarioStaticPlanSourceTests.cs`, `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/ConsumerStaticPlanTests.cs`, `tests/Parchwell.ArchitectureTests/DeploymentContracts/EnrichmentScenarioPackagingTests.cs`.
13. Existing tests changed only as named: `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/ConsumerProcessingWorkerTests.cs` (the theory at lines 62 to 64 gains `[InlineData("C06", null)]`); `tests/Parchwell.ArchitectureTests/DeploymentContracts/ChartContractTests.cs` (the ordered `scenario_id` enum assertion ending at line 39 gains `"C06"` in the position 3.4 sets); and any other test under the fixture rule of section 6.
14. `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, only by what the `renew` command of 3.5 writes for `src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs` and `src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs`. Protected (`Parchwell.Verifier*/` in `.github/CODEOWNERS` line 17).

Paths that must not change: `.github/`, `docs/operations/workflows/`, `docs/blueprint.md`, `AGENTS.md`, `CLAUDE.md`, `infra/`, `results/`, every `expected.yaml`, every scenario other than `scenarios/C06/scenario.yaml`, `scenarios/profiles/`, `src/Parchwell.Kafka/`, `src/Parchwell.LoadGen/`, `src/Parchwell.Verifier/` and every `Parchwell.Verifier*` path other than item 14, `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs`, `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerRecordCodec.cs`, every `.csproj` other than item 7, `Directory.*.props`, `charts/parchwell/templates/jobs.yaml`, `charts/parchwell/templates/serviceaccounts.yaml`.

No `scenarios/C06/expected.yaml` is added. The scenario loader never opens it (`src/Parchwell.Scenarios/Loading/ScenarioLoader.cs` lines 8 to 9).

## 3. External contracts

### 3.1 `scenarios/C06/scenario.yaml`

Exactly this content, with the C18 file's layout (`scenarios/C18/scenario.yaml`):

```yaml
schema_version: 1
id: C06
baseline: Parchwell.Kafka
roles:
  - LoadGenProducer
  - EnrichmentConsumer
  - VerifierConsumer
profile: profiles/c01-consumer.yaml

configurations:
  C0:
    EnrichmentConsumer:
      session.timeout.ms: 120000
  C1:
    EnrichmentConsumer:
      session.timeout.ms: 120000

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
      subject_instances: 2
    C1:
      stop: {after_start_line_ms: 60000, shutdown_mode: close}
      subject_instances: 2
      static_membership: {subject: c06-subject, witness: c06-witness}
```

`120000` is a provisional policy value and the two instance IDs are accepted (section 11a, answers 2 and 3). `120000` is inside Microsoft's constraint of 6000 to 300000 for `session.timeout.ms` (S1) and below the baseline `max.poll.interval.ms` of 300000 (`src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` line 153), so the worker's check at `ConsumerProcessingPlan.cs` line 50 holds. The override applies to the subject only (scenario-contract.md line 166). The witness keeps the baseline `session.timeout.ms` of 30000 (`BaselineSettingsCatalog.cs` line 149). A pull request after the smoke may change `120000` to the value the smoke sizes (ADR-022 "Amendment 1" consequences, line 840); that change is that pull request's, not this one's.

Both configurations name the same stop with `close`, so the configurations differ only in `static_membership`. This follows the amendment's C06 question, "dynamic against static membership" (line 806). Amendment 1 "Stop" sets `close` when no mode is named; this file names it.

The instance IDs carry no run or repeat identity. librdkafka asks for "each consumer instance in the group" to have "a unique `group.instance.id`" (S6). Each repeat has its own `group.id` (`ConsumerProcessingOptions.cs` line 21). That the same literal therefore names a different member in each group is inferred; no source read states it.

### 3.2 The C06 declaration

`ConsumerProcessingDefinitionReader` treats C06 as a consumer-processing item. Its checks, added to the closed list of scenario-contract.md "Consumer processing declarations":
- Admission (check 1): C06 must declare `consumer_processing` (`consumer_processing_required`); C06 joins the list of items that may.
- Entry shape (check 6): for C06, the C0 entry is a mapping with exactly `stop` and `subject_instances`; the C1 entry is a mapping with exactly `stop`, `subject_instances` and `static_membership`. `stop` is a mapping with exactly `after_start_line_ms` and `shutdown_mode`. `static_membership` is a mapping with exactly `subject` and `witness`. Any other shape fails with `consumer_processing_shape` at path `consumer_processing.configurations.<id>`, message `Expected exactly stop and subject_instances, and in C1 also static_membership with exactly subject and witness.`
- Literals (check 7), each failing with `consumer_processing_literal`:
  - `stop.after_start_line_ms`: the plain scalar `60000`, both configurations; path `consumer_processing.configurations.<id>.stop.after_start_line_ms`; message as C18's at reader line 158.
  - `stop.shutdown_mode`: the plain scalar `close`, both configurations; path `...<id>.stop.shutdown_mode`; message `The shutdown mode must be close.`
  - `subject_instances`: the plain scalar `2`, both configurations; path `...<id>.subject_instances`; message `The number of subject instances must be 2.`
  - `static_membership.subject`: the plain scalar `c06-subject`; path `...C1.static_membership.subject`; message `The subject's group.instance.id must be c06-subject.`
  - `static_membership.witness`: the plain scalar `c06-witness`; path `...C1.static_membership.witness`; message `The witness's group.instance.id must be c06-witness.`
- Fixed experiment (check 8): the C06 row of the replacements table is `EnrichmentConsumer` `session.timeout.ms: 120000` in C0 and in C1; in reader terms, `ExpectedOverrides("C06", _)` is `["EnrichmentConsumer:session.timeout.ms=120000"]`. Repeats, faults, gate, roles and measures are as for the other consumer items.

The shape and literal errors are reported for every failing field, as the C18 branch does; a C06 file with a wrong entry yields no declaration for that entry.

Contract types in `ScenarioContracts.cs`:
- New `public sealed record ConsumerStaticMembershipDeclaration(string SubjectInstanceId, string WitnessInstanceId);` with a summary comment naming the C06 rule of Amendment 1 "Static membership".
- `ConsumerProcessingDefinition` gains two init properties with empty defaults, as `Stops` has: `ImmutableDictionary<string, int> SubjectInstances` and `ImmutableDictionary<string, ConsumerStaticMembershipDeclaration> StaticMemberships`. Its summary comment states that `Stops` also holds C06's stops, `SubjectInstances` holds C06's count for each configuration, and `StaticMemberships` holds C06's C1 entry only; all three are empty for C03, C10 and C01, and the last two are empty for C18.

For the committed file of 3.1, the reader yields: `Stops` = {C0: (60000, `close`), C1: (60000, `close`)}; `SubjectInstances` = {C0: 2, C1: 2}; `StaticMemberships` = {C1: (`c06-subject`, `c06-witness`)}; `KillCounts` and `Configurations` empty.

### 3.3 Worker

- `ConsumerProcessingOptions.Validate` admits `ScenarioId` C06 (line 27). Nothing else in that file changes; in particular the Job name stays `<run>-<phase>-r<n>-consumer-<role>` (line 26). A later subject instance is a new Job with the same name, applied after the previous one is deleted; it passes these checks unchanged because they compare only the Job name, the pod-name prefix and the environment (lines 25 to 30 and 38 to 47). Choosing that, rather than a numbered Job name, belongs to the workflow pull request (section 12); this pull request only keeps it possible.
- `ScenarioConsumerProcessingPlanSource.GetPlan` admits C06 (line 25). For C06:
  - the subject gets the configuration's stop and shutdown mode, as for C18 (line 37);
  - `RecordsConsumerErrors` is true for C18 and for C06 (line 48), as Amendment 1 "Consumer errors" applies to every member of these items;
  - `GroupInstanceId` is `SubjectInstanceId` for the subject and `WitnessInstanceId` for the witness when `StaticMemberships` holds the configuration, and null otherwise;
  - `ConsumerSettings` is unchanged in rule: the subject gets the configuration's replacements, the witness none.
  For C03, C10, C01 and C18, `GroupInstanceId` is null and every other field is as today.
- `ConsumerProcessingPlan` gains `public string? GroupInstanceId { get; init; }`. In `ApplyAndValidate`, after the settings loop and before `GroupId` is set: when `GroupInstanceId` is not null, it must be 1 to 64 characters, each a lowercase ASCII letter, an ASCII digit or `-`; otherwise the method throws `InvalidOperationException("consumer_plan_invalid")`. When valid, it sets `configuration.GroupInstanceId` (Confluent.Kafka `GroupInstanceId`, S5). When null, it sets nothing, so the baseline's omission of `group.instance.id` stands (`BaselineSettingsCatalog.cs` lines 169 to 170). `group.instance.id` stays outside the `ConsumerSettings` key switch: a scenario replacement of it still fails with `consumer_setting_not_supported`.
- Registration marker. `ConsumerRecordCodec.Registration` already writes the whole `ConsumerConfig` as `effective_settings` (`ConsumerRecordCodec.cs` lines 17 to 18), and the worker writes it after `ApplyAndValidate` (`ConsumerProcessingWorker.cs` lines 47 and 55). So a C1 subject's marker holds `"group.instance.id": "c06-subject"` and a C1 witness's `"group.instance.id": "c06-witness"`; a C0 member's marker has no `group.instance.id` key. No codec change.
- No new failure name. The existing `consumer_plan_invalid` covers an invalid instance ID.

### 3.4 Chart

- `_consumer.tpl` line 2 becomes `C01 C03 C06 C10 C18`. The messages at lines 13 and 138 name `C01, C03, C06, C10 or C18`.
- `values.schema.json`: the `scenario_id` enum at lines 12 to 34 gains `"C06"` after `"C03"`; the enum ending at line 1194 gains `"C06"` after `"C03"`; the consumer conditional at line 1230 becomes `["C01", "C03", "C06", "C10", "C18"]`. The C18-only `verify` rule at line 1225 is unchanged, so a C06 render carries no `consumer_subject_*` values.
- `jobs.yaml` and `serviceaccounts.yaml` are unchanged; they read `parchwell.isConsumerScenario`, so C06 renders the same modes, service accounts and member environment as C18. No C06 workflow, load generator or verifier path is admitted by this, because each of those keeps its own closed list (for example `infra/scripts/phase/phase.py` line 30, `src/Parchwell.LoadGen/Run/Input/LoadGenHostOptions.cs` line 67, `src/Parchwell.Verifier/Common/Consumer/ConsumerVerificationPlan.cs` line 38).

### 3.5 Mutation runtime qualification

The required `.NET verification` check runs the step "Qualify verifier mutation runtime" (`.github/workflows/dotnet-verification.yml` lines 141 to 154). On a pull request it runs the `test_c5_*.py` unit tests and `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --head <head> --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --base <base>`.

Why this pull request needs it. `Parchwell.Verifier` references `Parchwell.Scenarios` (`src/Parchwell.Verifier/Parchwell.Verifier.csproj` line 43), so every `.cs` file of `Parchwell.Scenarios` is a shared mutation input (`c5_runtime.py` `input_maps`, lines 523 to 547; verifier-mutation.md line 10). The qualification records `ScenarioContracts.cs` at line 102 and the reader at line 106 with their hashes on `main`. Both files change here (items 2 and 3). No other file of section 2 is a mutation input: `scenarios/C06/scenario.yaml` is not a `Content` item of `Parchwell.Verifier.csproj` (lines 11 to 35), and `input_maps` adds a scenario file only through such an item (`c5_runtime.py` lines 509 to 517); the Enrichment, chart, architecture-test and documentation files are outside the verifier's project closure. No C5 target source changes.

Evidence, taken by the planning session on 2026-11-29 in a scratch worktree of `claude/650-c06-static-member-wip` at `a0e2c450ce64207af227b43331ccfa69b5419534`, with full history (`git fetch --unshallow origin`), against base `ff68862d3e89bde9b1dad6a5a08597180fbb59f3`:
- `check` before renewal printed `{"reasons": ["stale_inputs", "unaccounted_inputs"], "status": "rejected"}`. In a shallow clone the same command printed `{"reasons": ["invalid_input"], "status": "rejected"}`, so the command needs full history.
- `renew --head a0e2c450ce64207af227b43331ccfa69b5419534` with a trial basis printed `{"renewed": ["src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs", "src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs"], "status": "renewed"}` and changed only the qualification file.
- `check` against a local, unpushed commit holding that renewal printed `"reasons": [], "status": "qualified"`.
- A second scratch renewal of the same head with the `<BASIS>` below, then acceptance command 10, printed `qualification diff: 2 shared inputs, assessments of the same 2 paths only`.

These are diagnostics of the backup branch, not of the final head; both scratch commits were discarded.

The renewal. After the last commit that changes `ScenarioContracts.cs` or `ConsumerProcessingDefinitionReader.cs`, the implementer runs, on a clean committed checkout with full history:

```
python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renew --head "$(git rev-parse HEAD)" --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --basis "<BASIS>"
```

and commits the file it writes, and nothing else, in its own commit. `<BASIS>` is exactly:

`Plan c06-static-member revision 3 (issue 650, decision https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7256084112 point 1): adds the SubjectInstances and StaticMemberships properties and a C06 branch to the consumer-processing reader. No C5 target source changes. The verifier packages no C06 scenario file and its consumer plan source reads neither property, so no verifier test reaches the C06 branch, and the loader's output for C03, C10, C01 and C18 is unchanged (plan c06-static-member, R6). This is inference, not a measurement; mutation acceptance on main after the merge remains required.`

The basis rests on these reads on `main` at the base: the verifier's consumer plan source reads `ConsumerProcessing` once and uses `Stops` only (`src/Parchwell.Verifier/Common/Consumer/ScenarioConsumerVerificationPlanSource.cs` lines 34 to 35); the verifier admits consumer scenarios C01, C03, C10 and C18 only (`ConsumerVerificationPlan.cs` line 38); no file under `src/Parchwell.Verifier/` or `tests/Parchwell.Verifier.Tests/` contains `C06` (searched by script). That the change leaves mutation runtime unchanged is inference.

If a later commit changes either file again, or a merge of `main` changes the qualification file or another mutation input, the implementer runs the same command again on the new head, with the same basis, as the C18 pull request did after `main` moved (commit `bd81388c015de7c5b64db0550f1f1b36c9497919`). The renewal is not a measurement and is not mutation acceptance (verifier-mutation.md line 89; factory.md "Evidence pack" line 184).

## 4. Requirements

R1. WHEN `scenarios/C06/scenario.yaml` is loaded, THEN loading succeeds and the declaration equals the last paragraph of 3.2.

R2. WHEN a C06 file omits `consumer_processing`, THEN loading fails with `consumer_processing_required` at path `consumer_processing`.

R3. WHEN a C06 entry has a field other than those 3.2 allows, lacks one, or has `static_membership` in C0, THEN loading fails with `consumer_processing_shape` at that entry's path.

R4. WHEN a C06 literal differs from 3.2, THEN loading fails with `consumer_processing_literal` at that literal's path.

R5. WHEN a C06 configuration's replacements differ from `EnrichmentConsumer` `session.timeout.ms: 120000`, THEN loading fails with `consumer_processing_experiment`.

R6. WHEN C03, C10, C01 or C18 is loaded, THEN `SubjectInstances` and `StaticMemberships` are empty and every other field is as before.

R7. WHEN the worker validates options with `ScenarioId` C06, THEN it accepts them; with C19 it still fails with `consumer_identity_invalid`.

R8. WHEN the plan source builds a C06 plan, THEN for C1 the subject gets `GroupInstanceId` `c06-subject`, the stop (60000, `close`), `RecordsConsumerErrors` true and `ConsumerSettings` {`session.timeout.ms`: `120000`}; the witness gets `GroupInstanceId` `c06-witness`, no stop, `RecordsConsumerErrors` true and no settings. For C0 the same holds with `GroupInstanceId` null for both.

R9. WHEN `ApplyAndValidate` runs with a non-null `GroupInstanceId` that is valid under 3.3, THEN `configuration.GroupInstanceId` equals it; WHEN it is invalid, THEN it throws `consumer_plan_invalid` and sets no `group.instance.id`; WHEN it is null, THEN `configuration.Get("group.instance.id")` is null.

R10. WHEN `ConsumerSettings` holds the key `group.instance.id`, THEN `ApplyAndValidate` throws `consumer_setting_not_supported`.

R11. WHEN a registration marker is written for a plan with `GroupInstanceId` `c06-subject`, THEN its `effective_settings` holds `"group.instance.id": "c06-subject"`; WHEN `GroupInstanceId` is null, THEN `effective_settings` has no `group.instance.id` key.

R12. WHEN the chart renders C06 in modes `consumer-subject`, `consumer-witness` and `consumer-storage-check`, configuration C0 or C1 with matching phase, THEN it renders exactly as for C18 apart from the scenario ID, and no `consumer_subject_*` value is accepted in a C06 `verify` render.

R13. WHEN the Enrichment project is built, THEN `scenarios/C06/scenario.yaml` is in its output, linked as `scenarios/C06/scenario.yaml`.

R14. WHEN `src/Parchwell.Enrichment/Parchwell.Enrichment.csproj` is read, THEN for each of C03, C10, C01, C18 and C06 it holds exactly one `Content` item with `Include` `../../scenarios/<ID>/scenario.yaml`, `Link` `scenarios/<ID>/scenario.yaml`, `CopyToOutputDirectory` `PreserveNewest` and `CopyToPublishDirectory` `PreserveNewest`; and WHEN the project is published, THEN the publish directory holds `scenarios/C06/scenario.yaml`.

R15. WHEN `c5_runtime.py check` runs with `--base` the pull request's base and `--head` its head, THEN it exits 0 and prints `"status": "qualified"` with `"reasons": []`; WHEN it runs before the renewal of 3.5, THEN it rejects with `stale_inputs`.

R16. WHEN the qualification file at the head is compared with the base, THEN the only differences are: in `shared_inputs`, the hashes of `src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs` and `src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs`, each equal to that file's SHA-256 at the head; and, under `timing_inputs`, the `assessments.shared_inputs` entries of those two paths, each with `current_sha256` equal to that hash and a `basis` list whose last element is the `<BASIS>` of 3.5.

## 5. Invariants and safety rules

- C03, C10, C01 and C18 behave exactly as on `main`; their tests keep every assertion.
- No workflow, verifier, load generator, expected outcome or result changes (AGENTS.md "Verdict integrity"; hard safety rule 8). The qualification file changes only by the renewal of 3.5, and no C5 target source changes. Nothing is dispatched before merge; the one post-merge mutation campaign is in section 12.
- No new project, assembly reference or NuGet package. `group.instance.id` reaches the client only through the plan, never through a scenario replacement or the `Parchwell.Kafka` override policy, which this pull request does not change.
- No secret, tenant ID or subscription ID in any file (hard safety rule 7).
- Warnings are errors; nullable reference types stay on (docs/engineering/dotnet.md).

## 6. Test map

| Requirement | Test | Inputs | Literal expectation |
|---|---|---|---|
| R1 | `StaticConsumerProcessingDefinitionTests.Given_CommittedC06File_When_Loading_Then_ExposesStopsInstancesAndStaticMembership` | the committed file and `scenarios/profiles/c01-consumer.yaml`, read as `StopConsumerProcessingDefinitionTests` reads C18 | `WindowMs` 360000; `CompletionDeadlineMs` 30000; `Stops` {C0: (60000, `close`), C1: (60000, `close`)}; `SubjectInstances` {C0: 2, C1: 2}; `StaticMemberships` count 1, C1 = (`c06-subject`, `c06-witness`); `KillCounts` and `Configurations` empty |
| R2 | `...Given_C06WithoutConsumerProcessing_When_Loading_Then_Required` | the file with `consumer_processing` removed | one diagnostic `consumer_processing_required` at `consumer_processing` |
| R3 | `...Given_WrongEntryShape_When_Loading_Then_Shape` (theory) | (a) C0 with `static_membership: {subject: c06-subject, witness: c06-witness}` added; (b) C1 without `static_membership`; (c) C1 `static_membership` with a third field `extra: x`; (d) C0 without `subject_instances`; (e) C0 with `kill_count: 1` added | each: `consumer_processing_shape` at `consumer_processing.configurations.C0` for (a), (d), (e) and `.C1` for (b), (c) |
| R4 | `...Given_WrongLiteral_When_Loading_Then_Literal` (theory) | one change each: C1 `after_start_line_ms: 59999`; C0 `shutdown_mode: dispose`; C1 `subject_instances: 1`; C0 `subject_instances: 3`; C1 `subject: c06-witness`; C1 `witness: c06-subject`; C1 `subject: "c06-subject"` (quoted, not plain) | `consumer_processing_literal` at, in order, `...C1.stop.after_start_line_ms`, `...C0.stop.shutdown_mode`, `...C1.subject_instances`, `...C0.subject_instances`, `...C1.static_membership.subject`, `...C1.static_membership.witness`, `...C1.static_membership.subject` |
| R5 | `...Given_WrongReplacements_When_Loading_Then_Experiment` (theory) | C1 `session.timeout.ms: 119999`; C0 with no replacement; C1 adds `max.poll.interval.ms: 300000` | `consumer_processing_experiment` at `consumer_processing` |
| R6 | `...Given_OtherConsumerItems_When_Loading_Then_NoInstancesOrStaticMembership` (theory C03, C10, C01, C18) | committed files | `SubjectInstances` and `StaticMemberships` empty |
| R7 | `ConsumerProcessingWorkerTests` theory at lines 62 to 64 with `[InlineData("C06", null)]` added | `ValidOptions()` with scenario C06; C19 | no exception; `consumer_identity_invalid` |
| R8 | `ScenarioStaticPlanSourceTests.Given_C06_When_PlanBuilt_Then_RolesGetTheirInstanceIds` (theory over C0, C1 x subject, witness) | options as `ScenarioPlanSourceTests.Options("C06", phase, role)`; source rooted at `AppContext.BaseDirectory` | the four plans of R8, field by field; for C1 subject `ConsumerSettings` exactly {`session.timeout.ms`: `120000`} |
| R8 | `ScenarioStaticPlanSourceTests.Given_C18_When_PlanBuilt_Then_GroupInstanceIdIsNull` (theory C0, C1 x subject, witness) | C18 options | `GroupInstanceId` null |
| R9 | `ConsumerStaticPlanTests.Given_GroupInstanceId_When_Applied_Then_SetOrRejected` (theory) | valid: `a`, `c06-subject`, 64 characters `aaaa...a`; invalid: empty string, 65 characters of `a`, `C06-subject`, `c06_subject`, `c06 subject` | valid: `configuration.GroupInstanceId` equals the input; invalid: `consumer_plan_invalid` and `configuration.Get("group.instance.id")` null |
| R9 | `ConsumerStaticPlanTests.Given_NoGroupInstanceId_When_Applied_Then_NotSet` | harness default plan | `configuration.Get("group.instance.id")` null |
| R10 | `ConsumerStaticPlanTests.Given_GroupInstanceIdAsSetting_When_Applied_Then_NotSupported` | `ConsumerSettings` {`group.instance.id`: `c06-subject`} | `consumer_setting_not_supported` |
| R11 | `ConsumerStaticPlanTests.Given_StaticPlan_When_Registered_Then_EffectiveSettingsHoldInstanceId` | `ConsumerRecordCodec.Registration` after `ApplyAndValidate` with `GroupInstanceId` `c06-subject`, then with null | `effective_settings["group.instance.id"]` is `c06-subject`; then the key is absent |
| R12 | `test_consumer_chart.py` with `PAIRS` extended, plus `c06_static_render` | member, storage-check and verifier cases for (C06, C0) and (C06, C1); a C06 `verify` case with `consumer_subject_pod_uid` set | the C18 member expectations with `ScenarioId` C06; the `verify` case is rejected by the schema |
| R12 | `ChartContractTests` enum assertion | `values.schema.json` | the ordered list with `"C06"` between `"C03"` and `"C10"` |
| R13 | `ScenarioStaticPlanSourceTests.Given_BuildOutput_When_Listed_Then_C06ScenarioIsPresent` | `AppContext.BaseDirectory` | `File.Exists(Path.Combine(AppContext.BaseDirectory, "scenarios/C06/scenario.yaml"))` is true |
| R14 | `EnrichmentScenarioPackagingTests.Given_EnrichmentProject_When_ContentIsRead_Then_EveryConsumerScenarioIsPublished` (theory C03, C10, C01, C18, C06) | `src/Parchwell.Enrichment/Parchwell.Enrichment.csproj` from the repository root, read with `XDocument` as `FoundationTests` reads project files | exactly one `Content` element whose `Include` is `../../scenarios/<ID>/scenario.yaml`, with `Link` `scenarios/<ID>/scenario.yaml`, `CopyToOutputDirectory` `PreserveNewest` and `CopyToPublishDirectory` `PreserveNewest` |
| R14 | acceptance command 7 | the published project | `scenarios/C06/scenario.yaml` exists in the publish directory |
| R15 | acceptance commands 8 and 9; the hosted step "Qualify verifier mutation runtime" | the pull request base and head | unit tests pass; `check` exits 0 with `"status": "qualified"` and `"reasons": []` |
| R16 | acceptance command 10 | the qualification file at base and head | exit 0 and the output `qualification diff: 2 shared inputs, assessments of the same 2 paths only` |

Existing tests. When an existing test's fixture is rejected by a new check, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The pull request's implementation notes list each change with the check that forces it, and the cold review and Codex review check each listed change. Known cases: the theory in `ConsumerProcessingWorkerTests.cs` lines 62 to 64 and the enum assertion in `ChartContractTests.cs` (section 2 item 13), each an added value, not a changed one. A test that today asserts C06 is rejected by the worker, the chart or the reader, if one exists, falls under (b).

## 7. Deployment assumptions

None of D1 to D3 is exercised by this pull request, because nothing dispatches a C06 member until the smoke pull request merges. Hari accepted D1 to D3 by name as risks for this pull request only ([decision 7255394781](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7255394781)); the smoke settles each, and the smoke plan carries them. D4 has an offline test ([decision 7255375760](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7255375760) point 5), and the smoke is its live check.

| Assumption | How its evidence was taken | Covered by |
|---|---|---|
| D1. Event Hubs accepts a JoinGroup that carries `group.instance.id` and honours it on rejoin. No Microsoft page read states it; two recommend setting it (S1 "Troubleshooting common issues"; S2 "Architecture"). | Not taken. | Accepted by name for this pull request (decision 7255394781). The C06 smoke (section 12) settles it before the C06 scenario plan is approved (ADR-022 "Amendment 1" consequences, line 839). |
| D2. If the broker's JoinGroup version is below 5, librdkafka v2.16.0 joins without the instance ID, logs one notice and raises no error, yet still skips LeaveGroup on close (S4, `rdkafka_request.c` lines 2063, 2079 to 2080 and 2117 to 2127; `rdkafka_cgrp.c` line 1290). So no consumer-error row would show that static membership is ignored. | Source read at the pinned tag, not live. | Accepted by name for this pull request (decision 7255394781). The smoke must judge "honoured" from the witness's partition events and timing, not from errors (section 12). |
| D3. A successor subject Job with the same Job name, applied after the first is deleted and confirmed, starts a pod with a new name and UID, so its record lands under a new prefix (`ConsumerProcessingOptions.cs` line 22). | Inference from the worker and chart source; not live. | Accepted by name for this pull request (decision 7255394781). The smoke's readiness record of three member prefixes. |
| D4. The published Enrichment image holds `scenarios/C06/scenario.yaml` at `/app/scenarios/C06/scenario.yaml`. The image is built by SDK container support from the publish output (`Parchwell.Enrichment.csproj` lines 4 to 8, working directory `/app/`), and the C18 line it copies (line 15) carries `CopyToPublishDirectory="PreserveNewest"`. That the image holds exactly the publish output is inference; no container build was read. | Not taken live; C18 used the same pattern and ran (run 46239450604), but that run's image contents were not read. | R14: `EnrichmentScenarioPackagingTests` and acceptance command 7 (offline). Live check: the smoke's member registration. |

## 8. Acceptance commands

Run on the branch before the pull request, each with its evidence in the description:
1. `dotnet build -warnaserror` -> 0 warnings, 0 errors.
2. `./scripts/verify-dotnet.sh --project Parchwell.Scenarios.Tests --project Parchwell.Enrichment.Tests --project Parchwell.ArchitectureTests` -> all pass, including the new tests of section 6. Recorded as a partial run (docs/agents/pull-requests.md "Verification gates" item 1). `dotnet test tests/Parchwell.ArchitectureTests` alone cannot pass, because `PARCHWELL_REPOSITORY_ROOT` is set only by `scripts/verify-dotnet.sh` (revision 2 check, P2-1).
3. `bash charts/parchwell/tests/check.sh` -> exit 0.
4. `bash infra/scripts/lifecycle/check-offline.sh` -> exit 0.
5. `git diff --name-only origin/main...HEAD` -> only the files of section 2.
6. An ASCII scan of the changed files -> no character outside ASCII.
7. `dotnet publish src/Parchwell.Enrichment/Parchwell.Enrichment.csproj -c Release -o <scratch>/enrichment-publish` followed by `test -f <scratch>/enrichment-publish/scenarios/C06/scenario.yaml`, with a scratch directory outside the repository -> exit 0 for both. The implementer records the directory used.
8. `python3 -m unittest discover -s tests/Parchwell.Verifier.Tests/Mutation -p 'test_c5_*.py' -v` -> all pass.
9. With full history (`git fetch --unshallow origin` if the clone is shallow): `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base "$(git merge-base origin/main HEAD)" --head "$(git rev-parse HEAD)" --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` -> exit 0, `"status": "qualified"`, `"reasons": []`. The output, apart from its `assessed_inputs` list, goes in the description.
10. This script, run from the repository root, -> exit 0 and the one line `qualification diff: 2 shared inputs, assessments of the same 2 paths only`:

```
python3 - "$(git merge-base origin/main HEAD)" <<'EOF'
import hashlib, json, subprocess, sys
Q = 'tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json'
P = {'src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs', 'src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs'}
show = lambda ref, path: subprocess.run(['git', 'show', f'{ref}:{path}'], check=True, capture_output=True).stdout
base, head = json.loads(show(sys.argv[1], Q)), json.loads(show('HEAD', Q))
changed = {k for k in base['shared_inputs'].keys() | head['shared_inputs'].keys() if base['shared_inputs'].get(k) != head['shared_inputs'].get(k)}
assert changed == P, changed
for k in P:
    assert head['shared_inputs'][k] == hashlib.sha256(show('HEAD', k)).hexdigest(), k
def strip(q):
    q = json.loads(json.dumps(q))
    q['shared_inputs'] = {k: v for k, v in q['shared_inputs'].items() if k not in P}
    for ctx in q.get('timing_inputs', {}).values():
        shared = ctx.get('assessments', {}).get('shared_inputs', {})
        for k in P:
            shared.pop(k, None)
    return q
assert strip(base) == strip(head), 'other fields differ'
for ctx in head['timing_inputs'].values():
    for k in P:
        entry = ctx.get('assessments', {}).get('shared_inputs', {}).get(k)
        if entry is not None:
            assert entry['current_sha256'] == head['shared_inputs'][k], k
            assert entry['basis'][-1].startswith('Plan c06-static-member revision 3 (issue 650'), k
print('qualification diff: 2 shared inputs, assessments of the same 2 paths only')
EOF
```

## 9. Sources

Tools: Microsoft Learn MCP (search and fetch); raw files from GitHub at pinned tags; repository files on `main` at the base commit. All read 2026-11-29.
- S1. Microsoft, Kafka client configurations for Azure Event Hubs (https://learn.microsoft.com/azure/event-hubs/apache-kafka-configurations): librdkafka "Consumer only" table, `session.timeout.ms` default 45000, recommended 30000, constraint 6000 to 300000; `max.poll.interval.ms` "Must be > `session.timeout.ms`"; "Troubleshooting common issues", "Frequent consumer rebalancing": "Consider setting unique `group.instance.id` per consumer instance to reduce rebalances from transient disconnections".
- S2. Microsoft, Event Hubs features, "Architecture" (https://learn.microsoft.com/azure/event-hubs/event-hubs-features#architecture): "To reduce unnecessary rebalancing from transient disconnections, set a unique `group.instance.id` per consumer instance (static membership)." Read through search results, not a full fetch.
- S3. librdkafka v2.16.0 CONFIGURATION.md line 129 (`group.instance.id`: "Static group members are able to leave and rejoin a group within the configured `session.timeout.ms` without prompting a group rebalance ... Requires broker version >= 2.3.0") and line 131 (`session.timeout.ms` default 45000); INTRODUCTION.md lines 1680 to 1697, "Static consumer groups" (no leave group request on close; a second member with the same ID fences the first with a fatal error).
- S4. librdkafka v2.16.0 source: `src/rdkafka_request.c` lines 2063, 2079 to 2080 and 2117 to 2127 (JoinGroup v0 to v5; the instance ID sent only at v5; the "STATICMEMBER" notice "will not take effect" below v5); `src/rdkafka_cgrp.c` lines 1288 to 1292 (no LeaveGroup on termination for a static member); `src/rdkafka_cgrp.h` lines 492 to 493.
- S5. Confluent.Kafka v2.16.0 `src/Confluent.Kafka/Config_gen.cs` line 1794: `GroupInstanceId` maps to `group.instance.id`. That it sits in `ConsumerConfig`'s inheritance chain is checked by the build (acceptance 1).
- S6. librdkafka v2.16.0 INTRODUCTION.md lines 1685 to 1686: "configure each consumer instance in the group with a unique `group.instance.id`".
- docs/blueprint.md S1, S6, S52 and S53, as ADR-022 "Amendment 1" cites them.
- S7. Repository, on `main` at the base: docs/operations/verifier-mutation.md lines 10, 38 to 41 and 89; docs/agents/factory.md lines 184 and 186; `.github/workflows/dotnet-verification.yml` lines 141 to 154; `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` lines 509 to 547; `c5-runtime-qualification.json` lines 102 and 106; `src/Parchwell.Verifier/Parchwell.Verifier.csproj` lines 11 to 35 and 43; `ScenarioConsumerVerificationPlanSource.cs` lines 34 to 35; `ConsumerVerificationPlan.cs` line 38; `.github/CODEOWNERS` line 17; commit `bd81388c015de7c5b64db0550f1f1b36c9497919` (the C18 renewal after `main` moved). The scratch `check` and `renew` runs of 3.5, 2026-11-29.

## 10. Plan-check answers

(a) Effort that scales with a number unknown at planning time: in this pull request, the renewal of 3.5 runs once per head that changes a renewed file or merges `main`; the number of such heads is not known now, and each run takes one command with no cap needed beyond the stop rule. After merge, the mutation campaign of section 12 is capped at one campaign, with at most four failed-job re-runs per run (verifier-mutation.md line 41), exhaustion action `record the gap and continue`. The files, tests and cases are listed; no other step depends on a runtime count.

(b) Stricter than the parent: the parent's split entry names "`group.instance.id` setting and fidelity". This plan keeps the setting out of the `Parchwell.Kafka` override policy and the scenario replacements, and admits it only through the C06 declaration, because the policy is per client role and cannot give the witness its own value (section 1). It also fixes the instance-ID character set (3.3), which the parent does not name, so an ID cannot carry text the registration marker or Kubernetes labels would reject. In one place the plan is looser than its parent: it puts this pull request before the static-membership smoke, which the issue body names as entry 3's predecessor, and commits a provisional `session.timeout.ms`. Hari decided both, narrowing the gate for this pull request only (#650 decision 7255375760 points 1 and 2).

(c) Tests that depend on code, data or behaviour neither on `main` nor in this pull request: none offline. D1 and D3 are live behaviours settled by the smoke, and D2 is from the pinned librdkafka source; all three are accepted by name for this pull request (decision 7255394781). D4 is covered offline by R14 and live by the smoke. R15 and R16 depend on the qualification file and the mutation inputs on `main` at the pull request's base; if `main` moves, 3.5 says to renew again. The post-merge campaign depends on the mutation workflows on `main` and is not a pull request check.

## 11. Open questions for Hari

None.

## 11a. Questions answered by Hari

All four were answered by #650 [decision 7255375760](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7255375760), confirmed by Hari's thumbs-up: (1) this pull request is approved ahead of the static-membership smoke, as preparation the smoke needs; `expected.yaml`, workflow admission and the verifier stay behind the smoke; this narrows ADR-022 Amendment 1's gate for this one pull request; (2) `120000` is accepted as a provisional policy value for the smoke, to be resized from the smoke's measurement; (3) `c06-subject` and `c06-witness`, reused in every repeat, are accepted; (4) the five-part split of section 12 is approved. Its point 6 adopts the standing decision and the label decision for this issue: a revision whose fresh check states `Blocking findings: none`, with open questions `None`, is approved, and the control session records the `## Approval`; the protected-path merge stays with Hari. The questions and the approval-route note as put in revision 1, for the record:

1. Order against the smoke gate. ADR-022 "Amendment 1" says C06's first smoke settles whether Event Hubs honours `group.instance.id` "before the C06 plan is approved" (line 839), and docs/agents/factory.md "Item lifecycle" step 1 lets "a smoke-only pull request" precede plan approval. A static-membership smoke cannot run on today's image (section 1), so this pull request must merge before the smoke can run. This plan reads it as preparation the smoke needs, not as the C06 plan the gate holds back. The scenario's verdict text, `expected.yaml`, workflow admission and verifier stay behind the smoke. For C18 a similar order was treated as narrowing that gate and confirmed by thumbs-up (#597 decision 7237271679 point 4). Decide whether this pull request may be approved and merged before the smoke. If you read it as narrowing the gate, that decision needs the line `Confirmation: thumbs-up required` (docs/agents/factory.md "Item lifecycle" step 3). The alternative is to fold this pull request into the smoke pull request: the same files and tests, in one larger pull request.
2. `session.timeout.ms` for the C06 subject: `120000` in both configurations (3.1). It is a policy value (issue body), not a measurement. Basis: the successor must rejoin within it; the time from stop to rejoin is not measured (ADR-022 "Amendment 1" consequences, line 840); 120000 leaves room for a pod start and join that I have not measured, inside 6000 to 300000 (S1). The smoke measures the rejoin time, and a later pull request may change the value.
3. Instance IDs `c06-subject` and `c06-witness`, and the reading that the same literal in every repeat is correct because each repeat has its own group (3.1). These are published configuration text.
4. The proposed C06 split in section 12, with this pull request first. The split is scope (#499 decision 7234963031 point 3, adopted on #597 by decision 7235176688).

Approval route. #650 has no `## Decision` that links and adopts the #597 decisions, including the standing decision ([7235176688](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7235176688)) and the label decision ([7237175612](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7237175612)), which says the control session posts one for each open child. The #597 control session's checkpoint [7254902494](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7254902494) says "standing decision applies" to #650. That comment is a control action without the engineering-choice line, so it is not authority under docs/agents/factory.md "Item lifecycle" step 3, and it does not adopt anything on this child. Until an adopting comment exists on #650, this plan is approved only by your `## Approval`. #597 decision [7254869823](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7254869823), which created this issue, carries your thumbs-up (`scripts/decision-log.py`, read 2026-11-29). The predecessor "entry 2 merged" also follows from the approved split (decision 7236013792 point 2); all five entry 2 pull requests have merged (issue body).

## 12. Deferred work

Proposed C06 split, each pull request with its own plan, files, contracts and tests:
1. `c06-static-member` (this plan). Protected only through `Parchwell.Enrichment.csproj`.
2. `c06-static-smoke`: a manual workflow, modelled on `.github/workflows/c18-stop-smoke.yml`, with run-ID prefix `c06s` and identity C06 C1. In each trial it starts the witness and the subject, waits for both to hold disjoint assignments covering partitions 0 to 31, deletes the subject's pod and confirms its process end, deletes and confirms the first subject Job, applies a successor subject Job with the same name, then watches all three records. It records whether the witness wrote any partition event after readiness, the successor's first assignment and its partitions, every consumer-error row, and the times from the delete to the process end and from the stop-observed row to the successor's assignment. Under D2, "honoured" is judged from the witness's rows, not from errors. It must also admit C06 in `infra/scripts/phase/phase.py` line 30 (`CONSUMER_SCENARIOS`), and keep the first subject instance's evidence from being overwritten by `collect_job` when the successor reuses the Job name (`infra/scripts/lifecycle/lifecycle.sh` lines 287 to 298), or not use `collect_job` for it (revision 1 check, note N3). Protected. Its policy values (trials, delays, observation cap) and its dispatch come to Hari with its plan.
3. Scenario C06 completion: `session.timeout.ms` sized from the smoke, `scenarios/C06/expected.yaml` approved with its plan (protected), and the load generator admission (`LoadGenHostOptions.cs` line 67).
4. Workflow: C06 admission in `scenario.yml`, the successor Job step, and a separate evidence destination for each subject instance, because `collect_job` writes to `artifacts/<job>/` and a successor with the same Job name would overwrite the first instance's evidence (`infra/scripts/lifecycle/lifecycle.sh` lines 287 to 298). Protected; committed copy.
5. Verifier: the Amendment 1 invalid-run conditions for S = 2, takeover timing, rebalance counts and fidelity of `group.instance.id`, with mutation acceptance on `main` (protected).

Pull request 2 is on the verdict path and blocked by this pull request: the smoke cannot run without it. Responsible: a `plan-pr` session on #650, which may plan it in parallel with this pull request's implementation (decision 7255375760 point 1). Completion evidence: its plan comment on #650.

Mutation acceptance for this pull request (decision 7256084112 point 2; docs/agents/factory.md "Evidence pack" line 184): one campaign on `main` after this pull request merges, in the steps of docs/operations/verifier-mutation.md lines 38 to 41. That is one dispatch of `verifier-c5-mutation-companion.yml`, then one of `verifier-c5-mutation.yml` on the same `main` commit with the companion's run ID and attempt, with the failed-job re-runs those steps allow (at most attempt 5 per run). It is not dispatched if a passing campaign already exists on a `main` commit whose history includes this merge. On the verdict path; it cannot run before merge, because the evidence must come from `main`. Responsible: the control session that coordinates this issue. Completion evidence: the coordinator's `summary.json` reporting `measurement_complete: true` and `break_passed: true` and naming a `main` commit that includes this merge, linked on #650 in a `## Control action` comment with both run links. Cap: that one campaign; exhaustion action: `record the gap and continue`. A failed or incomplete campaign is recorded on #650, a fix issue is opened as "Evidence pack" requires, and a second campaign is Hari's decision. Gate it blocks: the C06 evidence pack (#597 split entry 6). A later C06 pull request that changes a mutation input, such as the verifier pull request (entry 5 below), needs its own passing campaign that includes it.

Pull requests 3 to 5 are deferred to plans written after the smoke's evidence exists. Deferral is required, not chosen: ADR-022 "Amendment 1" (line 839) and docs/agents/factory.md "Item lifecycle" step 1 hold the C06 plan behind the smoke. Each is on the verdict path. Responsible: a `plan-pr` session on #650 after the smoke artifact is posted. Gate it blocks: the approval of those plans, and so entries 4 and 6 of the #597 split.

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract in section 3, a requirement in section 4 or the scope in section 2. That includes any need to change `ConsumerProcessingWorker.cs`, `ConsumerRecordCodec.cs`, `src/Parchwell.Kafka/`, a workflow or the verifier. It also stops if a test cannot express a requirement with the literal values of section 6, if `renew` refuses or rejects the head, if `check` rejects the renewed head, or if acceptance command 10 fails.

## 14. Size estimate

Estimate, dated 2026-11-29 (revision 2 adds one test file of about 40 lines; revision 3 adds the qualification file, which the scratch renewal of 3.5 changed by 44 added and 30 removed lines, and one line in `test_consumer_chart.py`), by comparison with the C18 declaration and worker changes that the stop path added (`ConsumerProcessingDefinitionReader.cs` lines 146 to 162, `StopConsumerProcessingDefinitionTests.cs`, `ScenarioStopPlanSourceTests.cs`): about 525 to 775 changed lines in 19 files: qualification file about 75, reader and contracts about 90, worker about 40, chart and schema about 15, documentation about 40, scenario file 46, tests about 250 to 450. Not measured; reported, not enforced.
