Revision: 2

Changes since revision 1 (`a82909cccabc8f1e4310cae274cdd0346cd3b876`), for its [plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8257959968):
- Finding 1: S4 now says that a late change after C1 is not seen either.
- Finding 2: `docs/operations/loadgen-contract.md` joins pull request 1, with its new text.
- Finding 3: the known causes of the A05 archive flag are stated correctly.
- Finding 4: the new risk S5 names the fixed order of the two identities. Q2 asks for it.
- P2-1 to P2-3 are applied: the control client's settings, the answer for code -1, and three more changed tests.
- The result table of section 7 has one row for each case, and question (d) names gate G6.
- Findings 1, 2 and 4 change a named risk, the scope and a contract, so this revision gets a new check. Findings 5 and 6 are Q1 to Q3.

# Plan: find out whether permission decides the D01 answers (d01-owner-smoke)

The D01 and D03 smoke worked, but it could not show whether permission matters for the Kafka admin calls. This plan repeats the three calls under a second identity that holds Azure Event Hubs Data Owner, in one more Azure smoke. It needs a decision by Hari first, because the rules so far allow that role only if the first smoke had shown that permission matters.

**Read this first.**
- **What the smoke showed.** The service says that it offers all three calls. Under `loadgen`, CreateTopics got no answer because the connection broke, CreatePartitions got "Unknown broker error", and DescribeConfigs worked. Neither failure says "not allowed" or "not supported".
- **Why the batch is not planned here.** The grant changes live infrastructure. A plan that does so is not approvable until a smoke of that design exists, and only a smoke may come first (docs/agents/factory-planning.md step 1). The batch, the expected outcomes and the verdicts follow in the next plan.
- **D03 needs nothing more before the batch.** Azure refused partition 201 with a clear limit message. It stays in the shared batch dispatch.
- **If Hari says no to the grant,** nothing of this plan is built. The next plan then goes straight to the batch with today's three D01 configurations, and D01 says that it could not separate "not supported" from "not allowed".

Base commit: `main` at `572748e5324753118326f11b900e66b76b166700`. Every repository citation is read at that commit. Plan branch: `claude/1104-plan`.

## 1. Goal and authority

The issue's `Outcome`, quoted:

> Two published results say what the three Kafka admin calls do on Event Hubs Premium and whether permission decides the answer, and whether Azure enforces 200 partitions on one processing unit and with what error.

The issue's `Acceptance criteria`, quoted and numbered by this plan:

> 1. For each of the three admin calls the result gives the client's answer and, from Azure's own listing, whether anything changed on the namespace.
> 2. The D01 result separates "not supported" from "not allowed", or says that it could not.
> 3. The D01 result does not claim an exact minimum permission unless a run shows it.
> 4. If CreateTopics works, the conditional check ran within its three limits, and the result says which limit ended it.
> 5. The D03 result shows that the namespace held exactly 200 partitions before the last attempt, and gives Azure's answer to that attempt, whether it refused or accepted.
> 6. D01 and D03 did not change each other's starting state, and the evidence shows that state before each.
> 7. The extra permission is granted only if the smoke showed that it matters, only on the temporary namespace, and only for the runs an approved plan names.
> 8. Terraform remains the way this project creates topics.
> 9. Every Azure run is named, with its cap, in an approved plan or in a decision by Hari.
> 10. Hari has approved each expected outcome before the dispatch, and each verdict after it.

| Criterion | This plan |
|---|---|
| 1, 2, 3 | The mechanism for the second identity, tried in the smoke (R1 to R9) |
| 4, 5, 6, 10 | Not reached. The next plan (section 8) |
| 7 | **Not met as written.** Q1 asks Hari to change its first condition. The other two hold: O1, O2 and section 7 |
| 8 | Section 5 |
| 9 | Section 7 |

Authority, in creation order (`python3 scripts/decision-log.py --issue 1104 --issue 1099`, 2026-12-31, exit 0):
- The issue body of #1104: split entry 3 of #1099, whose item plan Hari approved with `ready-for-agent`.
- [Approval 8234386497](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8234386497) of the [d01-d03-smoke plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/5e04f0f956de6df7d69cb6457d4797332a1ac814/items/1104/plan-d01-d03-smoke.md). Point 6 adopts [8188989593](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8188989593), [8189109726](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8189109726) and [8189140610](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8189140610). Section 7 of that plan sets what follows an `unclear` answer: "The second plan asks Hari, with the evidence. The grant is not assumed".
- Decisions [8245182038](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8245182038), [8245743374](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8245743374) and [8250016394](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8250016394) cover review rounds of merged pull requests. [8250016643](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8250016643) funded two smokes. Both are used.

Predecessors. The three pull requests of #1102 have merged (#1122, #1126, #1130).

Approval route. Reserved to Hari (docs/agents/factory-control.md "Plan approval", items 2, 4, 8 and 9). The approval needs his thumbs-up, because it names an Azure run.

### 1.1 The evidence

Run [52975924166](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52975924166), 2026-12-31, success, at the base commit. Files: `d01-outcome.json` and `d03-outcome.json` of artifact 18337635187, and the `admin.json` files of artifact 18337166285.

| Call | Offered versions | Answer, 5 of 5 | Listing changed |
|---|---|---|---|
| CreateTopics | 0 to 7 | code -195, local: "Failed while waiting for response from broker: Local: Broker transport failure" | no |
| CreatePartitions | 0 to 1 | code -1, broker: "Unknown broker error" | no |
| DescribeConfigs | 0 to 2 | success, 4 entries | no |

`permission_answer` is `unclear` and `security_finding` is false. For D03, Azure accepted 100 and 32 partitions. It refused one more with `Conflict`, code `MessagingGatewayForbidden`, SubCode 40300, "Maximum allowed partitions per processing unit: 200".

An inference, not a fact: a service that offers CreateTopics and then drops the connection may be hiding a permission refusal. Only a second identity can test that.

## 2. Scope

Two pull requests, in this order. Each merges green on its own. After the first, a D01 smoke still runs C0 to C2 only.

### Pull request 1: `d01-owner-client`

- Definition: `scenarios/D01/scenario.yaml`, `src/Parchwell.Scenarios/Loading/ProbeV2DefinitionReader.cs`.
- Client, under `src/Parchwell.LoadGen/SingleActionV2/`: `ProbeV2Stage.cs`, `ProbeV2AdminCalls.cs`, `ProbeV2Worker.cs`, `ProbeV2SessionFactory.cs`.
- Chart: `charts/parchwell/templates/_probe-v2.tpl`, `charts/parchwell/tests/test_probe_v2_chart.py`.
- Reader of the admin record: `infra/scripts/phase/probe_v2.py`, `infra/scripts/phase/tests/test_probe_v2.py`.
- Tests: `tests/Parchwell.Scenarios.Tests/ProbeV2DefinitionTests.cs`, `tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2AdminCallsTests.cs`.
- `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, by `renew` only.
- Contracts, under `docs/operations/`: `scenario-contract.md`, `single-action-contract.md`, `chart-contract.md`, `loadgen-contract.md`.

### Pull request 2: `d01-owner-run`

- Grant: `infra/ephemeral/variables.tf`, `infra/ephemeral/identity.tf`, `tests/terraform/ephemeral/main.tftest.hcl`, `docs/adr/ADR-003.md`.
- Runner, under `infra/scripts/phase/`: `phase.py`, `probe_v2.py`, `namespace_batch.py`, `archive_nonledger.py`.
- Tests, under `infra/scripts/phase/tests/`: `test_phase.py`, `test_probe_v2.py`, `test_namespace_batch.py`, `test_archive_nonledger.py`, `test_archive_inventory_integration.py`.
- Contracts, under `docs/operations/`: `single-action-contract.md`, `probe-v2-smoke-contract.md`, `archive-smoke.md`.

A test or script that only pins a list this plan extends may also change, by adding the new entry and nothing else. The implementation notes name each such file.

### Paths that must not change

`.github/`, `infra/persistent/`, `infra/cluster/`, every other file of `infra/ephemeral/`, `results/`, `src/Parchwell.Verifier/`, `src/Parchwell.Kafka/`, every other ADR, `docs/blueprint.md`, `charts/parchwell/values.schema.json`, `charts/parchwell/scenario-registry.json`, and every `expected.yaml`.

### Size (estimates of 2026-12-31, from the edit sites above and the 1235 changed lines of #1142; not measurements)

| Pull request | Files | Changed lines |
|---|---|---|
| 1 | 16 to 18 | 350 to 600, plus the generated qualification file |
| 2 | 16 to 18 | 400 to 700 |

### The merge hold

Pull request 1 changes a verifier mutation input: `c5_runtime.input_maps` at the base commit lists `ProbeV2DefinitionReader.cs`. Pull request 2 changes none. [Approval 8254085313](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8254085313) point 3 holds such merges from the start of the A05 `fast` mutation run until A05 is published. So pull request 1 merges either before that run starts or after A05 has merged. The control session orders this. Nothing else in this plan waits for A05.

## 3. External contracts

### 3.1 New D01 configurations

`scenarios/D01/scenario.yaml` gains `C3: {}`, `C4: {}` and `C5: {}`, and three rows under `probe_v2.configurations`. Rows C3, C4 and C5 equal rows C0, C1 and C2 in that order, except that `service_account` is `probe`. Nothing else in the file changes.

| Configuration | Identity | Call | Repeat `r` asks for |
|---|---|---|---|
| C3 | `probe` | `create_topics` | `d01-create-r<r>`, 1 partition, replication factor 1 |
| C4 | `probe` | `create_partitions` | `d01-partitions` increased to `1 + r` |
| C5 | `probe` | `describe_configs` | `document-events`, all entries |

The call settings, the window, the five fresh clients and the offer client are those of C0 to C2. The names are reused because the runner restores the namespace after each configuration.

### 3.2 Admin record, version 2

`schema_version` becomes 2 for all six configurations. One key is added after `offer`:

| Key | Value |
|---|---|
| `control` | null for C0 to C2. For C3 to C5: exactly `outcome`, `code` and `origin` |

| `outcome` | Rule | `code` and `origin` |
|---|---|---|
| `delivered` | the delivery report has no error and status `Persisted` | null |
| `refused` | the delivery report has an error that is not local (`IsLocalError` false), code -1 included | that error, `broker` |
| `no_answer` | anything else: a local error, no report within 30 s, or a client that cannot be built | the local error and `local`, or null when there is none |

The control sends one message to partition 0 of `document-events`. Its key and value are both `D01:<configuration>:<run_id>:control`. `probe` cannot send there without the grant: its other Event Hubs role is Data Receiver (`infra/ephemeral/identity.tf` line 3). So a delivery shows that Data Owner is in force for that identity in that pod.

In `docs/operations/loadgen-contract.md` (the paragraph that starts "`--single-action-v2` runs the isolated actor/helper slice"), replace "instead of sending records, and writes one admin record between the two." with "instead of sending measured records, and writes one admin record between the two. C3 to C5 first send one unmeasured control message."

### 3.3 Terraform switch

`probe_namespace_owner_enabled` in `infra/ephemeral/variables.tf`: `bool`, default `false`. When true, `local.workload_roles` gains exactly one entry:

```hcl
probe_namespace_owner = { workload = "probe", role_definition_name = "Azure Event Hubs Data Owner", scope = module.eventhubs.resource_id }
```

The output `probe_v2_role_scope` gets no new key. The grant shows there as the entry `probe_namespace_owner` of `assignments`.

### 3.4 D01 outcome, version 2

`schema_version` of `d01-outcome.json` becomes 2. Every key of version 1 keeps its name. `identity`, `roles` and `permission_answer` keep their meaning and cover `loadgen`, C0 to C2. `d03-outcome.json` stays at version 1. Added keys:

| Place | Key | Value |
|---|---|---|
| top level | `probe_roles` | the sorted role names that `probe_v2_role_scope` lists for `probe` |
| top level | `probe_setup` | the attempt to create `d01-partitions` for C4, in the form of `setup` |
| top level | `permissions` | three entries in call order, each with `call` and `answer` |
| each configuration | `identity` | `loadgen` for C0 to C2, `probe` for C3 to C5 |
| each configuration | `control` | the record's `control`, or null when the Job's records were not accepted |

`configurations` has six entries. `target` of C3 to C5 is that of C0 to C2. `setup` stays the attempt for C1.

`permissions[].answer`, with L the `loadgen` configuration of the call and P the `probe` one, first match wins:

| Answer | Rule |
|---|---|
| `incomplete` | L or P is `not_attempted` or `incomplete` |
| `mixed` | L or P is `mixed` |
| `not_needed` | L is `succeeded` |
| `decides` | P is `succeeded` |
| `unproven` | P's `control` is not `delivered` |
| `no_effect` | L and P have the same answer and the same set of codes over their repeats |
| `changes_error` | anything else |

`security_finding` stays a statement about `loadgen`: a C0 or C1 repeat `succeeded`, or `changed` is true for C0, C1 or C2. A change made by `probe` is not a finding.

New reason: `grant_missing`.

### 3.5 ADR-003

In the paragraph "Test-only exception for D01" of `docs/adr/ADR-003.md`:
- Replace "only in the D01 runs that an approved plan names, and only if the D01 smoke shows that permission matters." with "and only in the D01 runs that an approved plan names. The first condition was that the D01 smoke shows that permission matters. [That smoke](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52975924166) could not show it either way, so Hari allowed the grant to find out ([approval](<link to the approval of this plan>))."
- Replace "No Terraform configuration grants it until the pull requests of D01 add a switch that defaults to false." with "The Terraform switch `probe_namespace_owner_enabled` grants it and defaults to false. The phase script sets it for a D01 smoke only."

The implementer fills in the approval link. Nothing else in that file changes.

## 4. Requirements

### Pull request 1

- **R1. Definition.** WHEN D01 is loaded THEN it has the six rows of 3.1. WHEN a row is missing or differs THEN the loader reports the codes it reports today.
- **R2. Identity.** WHEN a D01 `action` stage of C3 to C5 runs THEN its account is `probe`, and every other setting of its five clients is that of C0 to C2.
- **R3. Control.** WHEN the stage is D01 C3, C4 or C5 `action` THEN the client makes the one control send of 3.2, on a client of its own, before the first repeat. The control client has the settings of a repeat's client, with `client.id` `<pod>-control` and nothing else changed. Like the offer client, it has no capture, no statistics handler and no monitoring lifetime. It waits at most 30 s and then at most 10 s for the client to close. WHEN the control does not deliver THEN the five repeats still run. No control result changes a repeat, the capture or the exit code. The control's log and error text is never printed, because it holds the host name. WHEN the stage is C0, C1 or C2 THEN no control client is built.
- **R4. Record.** WHEN a D01 `action` stage writes its admin line THEN the line is version 2. WHEN `probe_v2.py` transfers it THEN it accepts only version 2, with `control` null for C0 to C2 and in the closed form of 3.2 for C3 to C5. Otherwise it writes the gap `v2_admin_record`, as today.
- **R5. Chart.** WHEN the item is D01 THEN `action` renders under `loadgen` for C0 to C2 and under `probe` for C3 to C5, with today's reader limits (840 s process, 900 s Job). Any other pairing fails as today. The process needs at most 820 s: 40 s for the control, five repeats of 150 s, and 30 s for the offer.

### Pull request 2

- **O1. Switch.** WHEN `probe_namespace_owner_enabled` is false or absent THEN the plan has today's role assignments. WHEN it is true THEN it adds the one entry of 3.3 and changes no other identity, role or scope.
- **O2. Who sets it.** WHEN `scenario` is `probe-batch-3`, `run_kind` is `smoke` and `items` holds `D01` THEN `phase.py` writes `probe_namespace_owner_enabled` true into the run's variables. For every other selection it writes nothing. WHEN the supplied variables hold the key with any value other than false THEN preparation fails before any Azure login, for every selection.
- **O3. Grant check.** WHEN the D01 part starts THEN `assignments` must hold exactly one entry with role `Azure Event Hubs Data Owner`, and that entry must be for `probe`, with its `principal_id` and with the namespace ID as `scope`. Otherwise no Job starts, and D01 and every later part get the reason `grant_missing`.
- **O4. Order.** The run does C0 to C5 in number order. C3 to C5 run last, so that the grant has the time of three configurations to take effect.
- **O5. State.** The labels `d01-c<n>-before` and `d01-c<n>-after` exist for `n` 0 to 5. The `before` totals are 4 and 69 for C1 and C4, and 3 and 68 for the others. WHEN C4 is next THEN the runner creates `d01-partitions` with 1 partition again and records it in `probe_setup`. A refusal gives `target_setup_failed`, as for C1.
- **O6. Changes by `probe`.** WHEN C3 or C4 changes the namespace THEN the `after` record is `mismatched`, `listing_disagrees` compares it with the answers by the rule of C0 or C1, and the runner deletes the test hubs before the next configuration. WHEN C5 changes anything THEN `listing_disagrees` is true.
- **O7. Answers.** `permissions` and `security_finding` follow 3.4.
- **O8. Complete.** D01 is `complete` by today's rule over all six configurations, and only when `reasons` does not hold `unexpected_hub`. This closes the gap that [comment 8250680693](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8250680693) carried over. A `control` that is not `delivered` does not change `complete`.
- **O9. Time.** D01 starts only with 8940 s of the batch time left (worst case, by arithmetic from the limits of section 7). D03 keeps 1140 s. The two fit in the 14400 s of the batch.
- **O10. Archive.** WHEN D01 is selected THEN the archive expects 6 units, and 20 runner files: `d01-outcome.json`, 13 `namespace-state-d01-` records and 6 `admin.json` files.
- **O11. Admission.** `D01`, `D03` and `D01,D03` stay admitted for `smoke` only. The refusal of `batch` does not change.

### Expected values that change

These existing tests pin the state before this plan. Their expected values move to the values above, and no case is removed:
- `Given_D01_When_Loaded_Then_RowsAreExact`: 6 rows.
- The admin line tests of `ProbeV2AdminCallsTests` and `test_probe_v2.py`: version 2 and the key `control`.
- `test_d01_action_renders_with_reader_limits`: C0 to C5. The refused cases become C6, C3 under `loadgen` and C0 under `probe`.
- `test_namespace_batch.py`: 6 jobs, 13 D01 labels, version 2, and 8939 and 8940 in place of 4559 and 4560.
- The case `end not clean` of `test_d01_runs_in_order_and_records_state`: the leftover hub moves from the C2 Job to the C5 Job, and `not_clean` with 4 and 69 stays. Left at C2, the run would stop at `d01-c3-before`.
- `test_d01_and_d03_complete_on_a_run_that_made_no_folder_before` (`test_probe_v2.py`): six Jobs, records, folder modes and `-pods.json` names, with `probe` for C3 to C5, and the Data Owner entry in its role output.
- The two archive tests of section 6: 6 units and 20 files.

### Standing fixture rule (both pull requests)

When an existing test's fixture is rejected by a new check, the implementer does exactly one of:
- (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises;
- (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce.

This never permits removing a case, loosening an assertion or changing a check. The implementation notes list each change with the check that forces it. The cold review and Codex review check each one. Model: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567), point 2. Known case: the fake role output of `test_namespace_batch.py` gets the Data Owner entry of 3.3, which O3 requires.

## 5. Invariants and safety rules

- Data Owner goes to `probe` only, at the temporary namespace only, and ends when the run destroys the namespace. `loadgen`, the verifier and the consumer keep their roles.
- The role is broad: it allows every `Microsoft.EventHub` action. For the length of the run, the `probe` pods could change any event hub of that namespace. They make only the calls of 3.1 and 3.2.
- Public access, local authentication and the private endpoint do not change.
- Terraform stays the way this project creates topics (ADR-002). The hubs of D01 are test objects that exist only during the run.
- No secret is added. No agent session holds Azure credentials.
- No expected outcome, verdict or result is written.

## 6. Test map

| Req. | Test (file) | Inputs | Expected | Must reject |
|---|---|---|---|---|
| R1 | `Given_D01_When_Loaded_Then_RowsAreExact` (`ProbeV2DefinitionTests`) | the file | 6 rows; C3 to C5 with `probe` | a loader that accepts `loadgen` in C3 |
| R1 | `Given_ChangedD01_When_Loading_Then_Rejects`, new cases | `service_account: probe` changed to `loadgen` in all three rows; `  C5: {}` removed | `probe_v2_literal`; `probe_v2_configurations` | a matrix that still ends at C2 |
| R2 | `Given_Configuration_When_CallIsBuilt_Then_RequestIsExact`, new cases | C3, C4 and C5, repeats 1 and 5 | the targets and counts of C0, C1 and C2; account `probe` | a client that maps C3 by its number and fails or uses another name |
| R3 | `Given_OwnerConfiguration_When_WorkerRuns_Then_ControlComesFirst` (`ProbeV2AdminCallsTests`) | C3 with a recording factory; C0 | one control send, before the first admin call, to `document-events` partition 0 with key and value `D01:C3:<run>:control` and the settings of the first repeat with only `client.id` replaced by `<pod>-control`; none for C0 | a control after the repeats, which could hide a grant that came late |
| R3 | `Given_ControlReport_When_Recorded_Then_OutcomeIsExact` (same file) | persisted; broker code 29; code -1; local code -192; status `PossiblyPersisted` without error; no report at 29999 and at 30000 ms of a test clock; a client that cannot be built | `delivered`, nulls; `refused`, 29, `broker`; `refused`, -1, `broker`; `no_answer`, -192, `local`; `no_answer`, nulls; still waiting, then `no_answer`, nulls; `no_answer`, nulls | a rule that calls a timeout a refusal |
| R3 | same test, with a full worker run | each of those outcomes | five repeats, exit code 0, and the host name in no output | a control that stops the measurement |
| R4 | `test_admin_record_is_required_ordered_and_closed` (`test_probe_v2.py`), new cases | C3 with each outcome; C0 with `control` null; C3 with null; C0 with an object; `refused` with null code; `delivered` with a code; an extra key; version 1 | accepted for the first two; `v2_admin_record` for the other six | a transfer that accepts C3 without its control |
| R5 | `test_d01_action_renders_with_reader_limits` (`test_probe_v2_chart.py`) | C0 to C5 with their roles; C6; C3 under `loadgen`; C0 under `probe`; C3 `read` | 900 and 840, no evidence volume; four failures | a chart that accepts either role for each configuration |
| O1 | `probe_namespace_owner_true` and today's `probe_v2_roles_false` (`main.tftest.hcl`) | the switch true; both switches absent | today's 12 entries and the one of 3.3; today's 12 | a grant to `loadgen`, or at one event hub |
| O2 | `test_owner_grant_is_set_for_a_d01_smoke_only` (`test_phase.py`) | `prepare-batch` for smokes of `D01`, `D01,D03`, `D03` and `A05`, for a batch of `A05` and for `probe-batch-2`; then supplied variables with the key true, the text `"false"`, and false | true twice; absent four times; exit 2 with no Azure command twice; admitted | a grant for D03 alone or for a batch; a grant from the stored variables |
| O3 | `test_the_grant_is_checked_before_any_job` (`test_namespace_batch.py`) | no Owner entry; two; one for `loadgen`; one at an event hub scope; one with another principal; the right one | no Job, no Azure change and `grant_missing` for D01 and D03, five times; six Jobs | a check of the role name alone |
| O4, O5 | `test_d01_runs_in_order_and_records_state` (same file) | unchanged namespace; the second `put` of `d01-partitions` refused | Jobs C0 to C5 with accounts `loadgen` x3 and `probe` x3; 13 labels with the totals of O5; C4 and later not attempted, `target_setup_failed`, cause in `probe_setup`, `setup` still `accepted` | one setup that serves both C1 and C4 |
| O6, O7 | `test_probe_changes_are_not_a_security_finding` (same file) | C3 creates its five hubs and answers success; C4 raises to 6 partitions and answers success; C5 adds a hub; C0 creates one hub | `security_finding` false, `listing_disagrees` false, five deletes before `d01-c4-before`; the same for C4 with one delete; `listing_disagrees` true, `security_finding` false; `security_finding` true | a finding over all six configurations |
| O7 | `test_permissions_table` (same file) | (`no_answer` -195, `succeeded`, control `delivered`); the same with `refused`; (`no_answer` -195 twice) with `delivered` and with `refused`; (`other_error` -1, `not_allowed` 29) with `delivered`; (`succeeded`, `other_error`); (`mixed`, `succeeded`); (`incomplete`, `succeeded`); (`no_answer` -195, `no_answer` -185) with `delivered` | `decides` twice; `no_effect`, `unproven`; `changes_error`; `not_needed`; `mixed`; `incomplete`; `changes_error` | a rule that reports `no_effect` when the grant was never shown to work |
| O8 | `test_a_bad_first_end_listing_leaves_d01_incomplete` (same file) | the first `d01-end` listing holds `other`, the next is clean | `complete` false, reason `unexpected_hub`, exit 1 | today's code |
| O8 | the gaps listed in #1157 (same file) | `no_answer` alone as the cause of `unclear`; a bad listing during the `d03-r1-full` wait; C1 success for `r` 1 and 3 only, with 4 partitions; an invalid batch clock; a failed `kubectl apply` | `unclear`; no attempt and `unexpected_hub`; `listing_disagrees` false; `start_cap`; `incomplete` | the behaviour named in each input, broken alone |
| O9 | `test_parts_start_only_with_time_left` (same file) | 8939 and 8940 s for D01; 1139 and 1140 s for D03 | `start_cap`, start; the same | an old limit |
| O10 | `test_batch_3_namespace_records_are_archived`, `test_probe_batch_3_archive_identity_and_refusal` | today's cases, with six D01 Jobs | 20 D01 and 5 D03 files, 6 units; one gap for a missing file | an archive that stops at C2 and reports itself complete |
| O11 | `test_probe_batch_3_admits_network_items` (`test_phase.py`) | unchanged | unchanged | an admitted D01 batch |

The mock cluster has no authorization, so R3 uses fake delivery reports. The refusal code 29 is what F06 recorded for sends without the role (`results/F06/2026-11-01.json` line 182).

## 7. Acceptance commands and the Azure run

Run on Linux from the repository root, with the pinned tools of `infra/scripts/lifecycle/install-tools.sh` on `PATH`. That script needs CPython 3.12 as `python3`.

- **C-1** (both): `python3 -m unittest discover -s infra/scripts/phase/tests -p 'test_*.py'`. Evidence: `OK`.
- **C-2** (both): `PARCHWELL_TOOLS_DIRECTORY=<tools directory> bash infra/scripts/lifecycle/check-offline.sh`. Evidence: exit 0. It includes the chart tests.
- **C-3** (1): `./scripts/verify-dotnet.sh`. Evidence: exit 0.
- **C-4** (1): on the committed head with full git history, `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renew --head <head> --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --basis <text>`, a commit, then `c5_runtime.py check --base <merge base> --head <head> --qualification <the same file>`. Evidence: `status` is not `rejected`.
- **C-5** (2): `terraform fmt -check -recursive infra tests/terraform`, then in `infra/ephemeral` `terraform init -backend=false -input=false -lockfile=readonly`, `terraform validate` and `terraform test -test-directory=tests -no-color`. Evidence: exit 0 each, with `probe_namespace_owner_true` passed. This needs `registry.terraform.io`.
- **C-6** (2): `PARCHWELL_SCENARIO=probe-batch-3 PARCHWELL_RUN_KIND=<kind> PARCHWELL_BATCH_ITEMS=D01 python3 infra/scripts/phase/phase.py validate-batch`. Evidence: exit 0 for `smoke` and exit 2 for `batch`.
- **C-7** (both): `npm run check:docs`, with each warning fixed or explained.

**The Azure run.** After pull request 2 has merged, the control session dispatches the workflow `Scenario` (`.github/workflows/scenario.yml`) on `main` with exactly: `issue_number=1104`, `scenario=probe-batch-3`, `run_kind=smoke`, `items=D01`, and the three boolean inputs false.
- **Cap: 2 runs.** The second is allowed only when the first ended without a `complete` D01 outcome, or with an `unproven` answer, and its cause is a failure outside this code or is fixed by a merged pull request. Exhaustion action: `record the gap and continue`. The next plan then starts from what the runs showed.
- **Budget line.** The approval carries this line on its own, outside a code block, for the dispatch gate:

  `Dispatch extra budget: workflow=scenario.yml scenario=probe-batch-3 run_kind=smoke runs=2`

  The gate adds it to the two used runs, and counts every `probe-batch-3` smoke on `main` since 2026-12-31T09:24:13Z, whatever its issue. None is planned for #1103: [approval 8253059294](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8253059294) point 3 gives A06 a batch run without a smoke. If one runs anyway, the gate refuses the last run of this plan before it reaches Azure, and the control session asks Hari.
- **Time:** 36 to 76 minutes, an estimate of 2026-12-31. The low end is the last smoke's 28.0 minute job, less its 1.5 for D03, plus its 9.3 for three configurations. The high end adds 40 minutes for 30 calls that all time out (30 x 80 s).
- **Evidence:** `d01-outcome.json` `complete`, `control` `delivered` for C3 to C5, no archive gap other than "native capture incomplete" (section 8), and the destroy and stop steps successful.

| Result | What the next plan does |
|---|---|
| `permissions` `decides` for CreateTopics | Six D01 configurations, whatever CreatePartitions gave, and the conditional check under `probe` within its three limits |
| `decides` for CreatePartitions, and `no_effect` or `changes_error` for CreateTopics | Six configurations, no conditional check |
| `no_effect` or `changes_error` for both failing calls | Six configurations, no conditional check. The result says that Data Owner did not make the call work |
| `unproven`, `mixed` or `incomplete` for CreateTopics, or for CreatePartitions when CreateTopics is not `decides`, and the cap rule allows no further run | The control session asks Hari. The result cannot say what permission does for that call |
| `security_finding` true, or `not_needed` for CreateTopics or CreatePartitions | The control session hands off to Hari before any plan |

Repeat timeline: in seconds, from the limits of R3, O5 and the chart (limits, not measurements).

| Part | Timeline |
|---|---|
| C3 to C5, before the first repeat | control 0 to 30, its cleanup 10 |
| One repeat, C0 to C5 | construct and call 0 to 120 (the call itself at most 60), statistics 20, cleanup 10 |
| One configuration | `before` up to 180; Job up to 900; collection up to 120; wait 60; `after` up to 60: 1320 |
| D01 | 6 x 1320, two setups of 60, 12 deletes of 60, `d01-end` up to 180: 8940 |

No verifier completion or counting rule applies, because no measured message is sent.

**Tried on the base commit, 2026-12-31.**
- C-1 in part: `test_probe_v2` (74 tests), `test_phase` (163), `test_workflow` (47), `test_registry` (10), `test_namespace_batch` (24), `test_archive_config` (31), `test_archive_nonledger` (9) and `test_archive_inventory_integration` (27) pass. The first two need `helm`.
- C-2 was traced, not run as a whole.
- C-3 in part: `tests/Parchwell.Scenarios.Tests` builds. The rest was traced.
- C-4 was traced through #1142, which changed the same loader file and `ProbeV2MockCluster.cs`, renewed the qualification file and merged.
- C-5: the planned switch and test were written in a scratch clone. `terraform init` could not reach `registry.terraform.io` from this session, so `validate` and `test` did not run. The pull request's own checks run them.
- C-6: exit 0 for `smoke` and exit 2 for `batch`.

## 8. Deferred work

| Item | On the verdict path | Why it may wait | Who and when | Done when |
|---|---|---|---|---|
| The batch plan: both `expected.yaml` files, the `batch` run kind with five D03 cycles, the dispatch and its cap, both verdicts | Yes | A smoke of the grant must exist first, and the D01 rules depend on what it shows | A `plan-pr` session on #1104, started by the control session after this smoke | Hari's approval of that plan |
| The conditional check: one-partition topics until the first error, 133 topics or 30 minutes | Only if CreateTopics works for `probe` | It runs only in that case (docs/blueprint.md, "D01 note") | The batch plan's sessions | The result names the limit that ended it |
| ADR-019 names the verifier as the only judge of live evidence. D01 and D03 are judged by a script on the runner | Yes | No verdict rests on this smoke | The batch plan, before the first verdict | Hari merges the ADR change |
| The archive reports "native capture incomplete" for every D01 Job, so it cannot report itself complete | Yes, for publication | A smoke is not published. For A05, two of the six gaps came from a statistics counter that went down, two from a Job that built no client, and the cause of the other two is not known ([a05-verdict plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/1f2163ceb99aa759f8c69ee41c21140e06dafb87/items/1103/plan-a05-verdict.md) 1.3). For D01 the cause is not known | The batch plan's session compares the index hashes of the archive manifest, as that plan did, and asks Hari what A05's Q1 asked | A stated cause or an accepted gap |
| A passing C5 mutation run on `main` that covers pull request 1 | Yes, for the first verdict | Accepted only on `main` after the merge (docs/agents/factory-scenarios.md "Evidence pack") | The control session. If pull request 1 merges before the A05 `fast` run starts, that run covers it | `break_passed` true at or after the merge of pull request 1 |

## 9. Deployment assumptions

No offline test covers these. The smoke is the test, on fresh connections and an idle namespace. Q2 asks Hari to accept them by name until then.

- **S1. The workflow's identity may assign Data Owner.** Read: job [164023415571](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52975924166/job/164023415571) of run 52975924166, 2026-12-31, success. It created Event Hubs Data Sender and Receiver assignments. The rights of that identity are set outside this repository, and Azure can limit which roles an identity may assign. No record shows an assignment of Data Owner. If it is refused, the Terraform step fails, no client runs, and one of the two runs is used.
- **S2. The grant is in force when C3 starts.** Microsoft says that a role change can take up to 10 minutes. In the last smoke, D01's three configurations ended 12.2 minutes after the role assignments were created. The control of 3.2 shows it for each Job. A late grant gives `unproven`, not a wrong answer.
- **S3. A delivered control means that the grant also counts for the admin calls.** This is an inference: one role assignment holds all the actions, but no source says that Event Hubs checks both kinds of call against the same data. If it is wrong, `no_effect` could be a late grant. The five repeats of C3 to C5 run over about 10 minutes, which makes that less likely.
- **S4. A change made through Kafka appears in Azure's listing within 60 s.** No record shows it, because no Kafka call has changed anything yet. A later change stops the run at the next `before` record or at `d01-end`, except after C1 and C4, where the runner deletes `d01-partitions` right after the listing. A late change there is not seen. After C1 that would also hide a security finding.
- **S5. The time of a call does not change its answer.** C0 to C2 always run before C3 to C5. If the age of the namespace matters, `decides` could be wrong. The batch plan says how it separates the two.

R1 and R3 of the first plan are now shown by the smoke: `az rest` created and deleted hubs, a refusal had the expected form, and the namespace was clean at each next check. R2 is shown too: the offer was observed in all three Jobs.

## 10. Plan-check questions

(a) **Effort that scales.** The Azure run is capped at 2, with its exhaustion action in section 7. Every list and loop is fixed. The C5 mutation run has a size known only at runtime, and docs/agents/session-rules.md rule 11 governs it.

(b) **Stricter or broader than the authority.**
- Broader: the grant. Point 4 of decision 8188989593 and criterion 7 allow it only if the smoke showed that permission matters. The smoke did not. Q1 asks for that change, and nothing is built without it.
- Narrower: this plan does not reach the issue's whole outcome. Section 1 says which criteria wait and why.
- Added: `control`, because without it "no effect" could mean "the grant had not arrived". Added: O3, so that a missing grant ends the run before it spends time.

(c) **Tests that depend on something not on `main` or in the pull request.** The fake delivery reports follow Confluent.Kafka's types. The refusal code is in the published F06 result. The behaviour of the role itself is S1 to S3.

(d) **Routes,** at the base commit:

| Route | Evidence that it accepts the change |
|---|---|
| Dispatch gate, `scripts/dispatch-budget-gate.py`, contract in `docs/operations/dispatch-budget-gate.md` "Budget declaration syntax" | It accepts the budget line of section 7 in an approval on this issue that carries the thumbs-up line and Hari's reaction |
| Admission, `phase.py` lines 165 to 175 | A smoke of `D01` is admitted today (C-6) |
| Variables, `phase.py` lines 561 to 566 | It passes on every key it does not know. O2 adds the check and the value |
| Frozen selection, `probe_v2.py` symbol `ProbeV2.batch_3_selection` | It reads the configurations from the table that O4 extends |
| Role output, `namespace_batch.py` symbol `NamespaceBatch.bind` | It reads `assignments` without a fixed key list. The closed check in `ProbeV2.scope` does not run for D01, and the output gets no new key |
| Chart schema, `values.schema.json` lines 1200 to 1216 | It allows D01 and requires `probe_namespace_data_roles` false. That is the Sender and Receiver switch, which stays false |
| Chart template, `_probe-v2.tpl` lines 40 to 43 | R5 changes it |
| Verifier's own D01 limit, `src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Options.cs` line 137 | Not reached: D01 has no judge stage |
| Archive, `archive_nonledger.py` lines 14 to 25 and 192 to 215 | O10 changes the tables. `archive.py` line 972 lists judged units only, and D01 has none |
| Candidate upload and report of `scenario.yml` | Unchanged: one outcome file for each selected item |
| Destroy step | It uses the same variables file, and the namespace takes its role assignments with it |
| Mutation qualification in `.NET verification` | C-4 |
| Gate G6, `scripts/plan-scope-gate.py` | Pull request 1 touches a gated path, the qualification file. Every file of section 2 has a `change` entry in section 12, and the approval links this plan comment |
| Test gates in `.NET verification` | Changed expected values and the changed file under `tests/terraform/` may send each pull request to Hari, who merges both in any case: `scenarios/`, `docs/adr/` and `infra/ephemeral/identity.tf` stay with him |

(e) **Where each check's inputs come from.**

| Check | Inputs and sources |
|---|---|
| Definition (R1) | The file is judged. The rows are constants of the reader |
| Admin line (R4) | The line is judged. The configuration that selects the form of `control` comes from the frozen job record, not from the line |
| Supplied variables (O2) | The variables are judged. The selection comes from the validated dispatch inputs |
| Grant (O3) | The applied Terraform output is judged. The role name and account are constants. The namespace ID and the principal come from other keys of the same output, which are read from the namespace and from the persistent layer. A wrong grant cannot change them, and the test of O3 covers a wrong scope and a wrong principal |
| State (O5) | The listing is judged. The totals are constants |
| `permissions` (O7) | The answers and `control` are judged. The table is a constant. `control` comes from another client than the answers |
| Complete (O8) | The reasons and records of the run are judged against constants |
| Archive names (O10) | The artifact directory is judged. The names come from the frozen phase |

(f) **Rules moved out of a startup file.** none

## 11. Sources

Read on 2026-12-31 with `curl` or the GitHub REST API.
- Microsoft, azure-docs at `47d6a8b23699a34e1099a55a192a0595100989f9`: [`built-in-roles/analytics.md`](https://github.com/MicrosoftDocs/azure-docs/blob/47d6a8b23699a34e1099a55a192a0595100989f9/articles/role-based-access-control/built-in-roles/analytics.md) lines 19 to 60 (Data Owner: `Microsoft.EventHub/*` as actions and data actions); [`role-based-access-control/troubleshooting.md`](https://github.com/MicrosoftDocs/azure-docs/blob/47d6a8b23699a34e1099a55a192a0595100989f9/articles/role-based-access-control/troubleshooting.md) line 304 (up to 10 minutes); [`apache-kafka-configurations.md`](https://github.com/MicrosoftDocs/azure-docs/blob/47d6a8b23699a34e1099a55a192a0595100989f9/articles/event-hubs/apache-kafka-configurations.md) line 150 and [`dynamically-add-partitions.md`](https://github.com/MicrosoftDocs/azure-docs/blob/47d6a8b23699a34e1099a55a192a0595100989f9/articles/event-hubs/dynamically-add-partitions.md) line 57 (the conflict that D01 tests).
- librdkafka v2.16.0: [`rdkafka_request.c`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_request.c) lines 5170 to 5222 (CreateTopics uses at most version 4, which the service offers); [`rdkafka_admin.c`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_admin.c) lines 47 and 1085 (the text "Failed while waiting for response from broker").
- [#243](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/243): no official page maps each call to a permission.

## 12. Reading list

```reading-list
base 572748e5324753118326f11b900e66b76b166700
change scenarios/D01/scenario.yaml
change src/Parchwell.Scenarios/Loading/ProbeV2DefinitionReader.cs
change src/Parchwell.LoadGen/SingleActionV2/ProbeV2Stage.cs
change src/Parchwell.LoadGen/SingleActionV2/ProbeV2AdminCalls.cs
change src/Parchwell.LoadGen/SingleActionV2/ProbeV2Worker.cs
change src/Parchwell.LoadGen/SingleActionV2/ProbeV2SessionFactory.cs
change charts/parchwell/templates/_probe-v2.tpl
change charts/parchwell/tests/test_probe_v2_chart.py
change infra/scripts/phase/probe_v2.py
change infra/scripts/phase/phase.py
change infra/scripts/phase/namespace_batch.py
change infra/scripts/phase/archive_nonledger.py
change infra/scripts/phase/tests/test_probe_v2.py
change infra/scripts/phase/tests/test_phase.py
change infra/scripts/phase/tests/test_namespace_batch.py
change infra/scripts/phase/tests/test_archive_nonledger.py
change infra/scripts/phase/tests/test_archive_inventory_integration.py
change infra/ephemeral/variables.tf
change infra/ephemeral/identity.tf
change tests/terraform/ephemeral/main.tftest.hcl
change tests/Parchwell.Scenarios.Tests/ProbeV2DefinitionTests.cs
change tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2AdminCallsTests.cs
change tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
change docs/adr/ADR-003.md
change docs/operations/scenario-contract.md
change docs/operations/single-action-contract.md
change docs/operations/chart-contract.md
change docs/operations/loadgen-contract.md
change docs/operations/probe-v2-smoke-contract.md
change docs/operations/archive-smoke.md
section scenarios/D01/scenario.yaml lines 1-58
section src/Parchwell.Scenarios/Loading/ProbeV2DefinitionReader.cs lines 40-130
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Stage.cs lines 1-45
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2AdminCalls.cs lines 1-50
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Worker.cs lines 20-125
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2SessionFactory.cs lines 80-124
section src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Options.cs lines 134-140
section charts/parchwell/templates/_probe-v2.tpl lines 38-48
section charts/parchwell/templates/_probe-v2.tpl lines 76-82
section charts/parchwell/values.schema.json lines 1200-1216
section charts/parchwell/scenario-registry.json lines 701-712
section charts/parchwell/tests/test_probe_v2_chart.py lines 98-106
section charts/parchwell/tests/test_probe_v2_chart.py symbol test_d01_action_renders_with_reader_limits
section infra/scripts/phase/probe_v2.py lines 12-70
section infra/scripts/phase/probe_v2.py symbol admin_shape
section infra/scripts/phase/probe_v2.py symbol admin_record
section infra/scripts/phase/probe_v2.py symbol ProbeV2.batch_3_selection
section infra/scripts/phase/probe_v2.py symbol ProbeV2.values
section infra/scripts/phase/probe_v2.py symbol ProbeV2.scope
section infra/scripts/phase/phase.py lines 165-176
section infra/scripts/phase/phase.py lines 533-566
section infra/scripts/phase/namespace_batch.py lines 30-65
section infra/scripts/phase/namespace_batch.py symbol listing_disagrees
section infra/scripts/phase/namespace_batch.py symbol permission_answer
section infra/scripts/phase/namespace_batch.py symbol NamespaceBatch.bind
section infra/scripts/phase/namespace_batch.py symbol NamespaceBatch.d01_outcome
section infra/scripts/phase/namespace_batch.py symbol NamespaceBatch.run_d01
section infra/scripts/phase/namespace_batch.py symbol NamespaceBatch.run_configuration
section infra/scripts/phase/namespace_batch.py symbol NamespaceBatch.judge
section infra/scripts/phase/namespace_batch.py symbol NamespaceBatch.finish_d01
section infra/scripts/phase/archive.py lines 968-984
section infra/scripts/phase/archive_nonledger.py lines 14-26
section infra/scripts/phase/archive_nonledger.py lines 192-215
section infra/scripts/phase/tests/test_probe_v2.py symbol admin_record
section infra/scripts/phase/tests/test_phase.py lines 2290-2320
section infra/scripts/phase/tests/test_namespace_batch.py lines 60-235
section infra/scripts/phase/tests/test_archive_nonledger.py lines 97-125
section infra/scripts/phase/tests/test_archive_inventory_integration.py lines 660-710
section infra/ephemeral/variables.tf lines 70-90
section infra/ephemeral/identity.tf lines 1-41
section infra/ephemeral/outputs.tf lines 24-50
section infra/scripts/lifecycle/install-tools.sh lines 1-30
section infra/scripts/lifecycle/check-offline.sh lines 390-425
section tests/terraform/ephemeral/main.tftest.hcl lines 726-790
section tests/fixtures/ProbeV2MockCluster.cs lines 1-60
section tests/Parchwell.Scenarios.Tests/ProbeV2DefinitionTests.cs lines 178-208
section tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2AdminCallsTests.cs lines 369-460
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol input_maps
section results/F06/2026-11-01.json lines 175-190
section docs/adr/ADR-002.md lines 1-17
section docs/adr/ADR-003.md line 17
section docs/adr/ADR-019.md heading ADR-019: The verifier is the only authoritative judge of a live run's captured evidence; its checks come from the item's decision rules; only checked evidence is published
section docs/blueprint.md lines 672-681
section docs/operations/scenario-contract.md heading D01 definition
section docs/operations/single-action-contract.md heading D01 admin calls
section docs/operations/single-action-contract.md heading D01 and D03 runner records
section docs/operations/chart-contract.md line 139
section docs/operations/loadgen-contract.md line 258
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Capture.cs lines 180-192
section infra/scripts/phase/tests/test_probe_v2.py symbol ProbeV2Tests.test_d01_and_d03_complete_on_a_run_that_made_no_folder_before
section docs/agents/factory-merge-autonomy.md heading Merge autonomy
section docs/operations/probe-v2-smoke-contract.md heading Dispatch and lifecycle
section docs/operations/archive-smoke.md line 93
section docs/operations/dispatch-budget-gate.md heading Budget declaration syntax
section docs/operations/dispatch-budget-gate.md heading Rehearsal and counting rules
section docs/operations/probe-v2-runtime-limits.json lines 1-56
section docs/agents/factory-planning.md heading Item lifecycle step 1: Plan and plan check
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/agents/factory.md heading Item lifecycle
section docs/agents/session-rules.md heading Rules
section .github/workflows/scenario.yml lines 860-870
section scripts/dispatch-budget-gate.py lines 36-50
section scripts/plan-scope-gate.py lines 1-40
section scripts/decision-log.py lines 1-30
section AGENTS.md heading Hard safety rules
```

## 13. Open questions for Hari

**Q1. May `probe` hold Data Owner on the temporary namespace for D01 smokes, although the first smoke did not show that permission matters?** Recommended: yes. This changes point 4 of [decision 8188989593](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8188989593) and the first condition of the issue's criterion 7: from "only if the smoke showed that it matters" to "only if the smoke showed that it matters or could not tell". Without it, the published D01 result cannot say whether permission decides the answer, which the issue's outcome asks for. Criterion 2 does allow a result that says so.

**Q2. Do you accept S1 to S5 of section 9 by name until the smoke tests them?** Recommended: yes. S1 can cost a run. S2 leaves the answer open. S3 to S5 could mislead the smoke's answer, but the smoke publishes nothing.

**Q3. Do you approve the smoke of section 7, with a cap of 2 runs and its budget line?** Recommended: yes. It takes 36 to 76 minutes (estimate, 2026-12-31). This part needs your thumbs-up.

## 14. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract of section 3, a requirement of section 4 or the scope of section 2, when `renew` refuses a file, or when a test of `probe-batch-2`, A05 or A06 needs a different expected value. No work starts before Q1 is answered yes.
