# Contract-grade plan: blueprint-retype (issue #906)

Revision 2. Base commit: `79aed4d658b73d31d92a9b83e343524646270c6c` (`main` on 2026-12-13).

This plan changes three inventory rows in docs/blueprint.md section 12 from tested to another type, as Hari decided on 2026-12-13: C17 (poison message and dead-letter queue) to traced, C13 (1,000 consumer groups per namespace) and K05 (scaling events) to out of scope. It adds the change note at line 4, corrects the K05 note that says K05's row is unchanged, and moves C17 out of the list of items that test failure mode FM-05. It is one pull request to a Hari-only path; Hari merges it.

## Goal and authority

- Issue #906 body (author `haripraghash-bot`, `MEMBER`, updated 2026-12-13T16:05:29Z): the three retypes, each with Hari's reason; the change note at line 4 in the form used for C11 and H01; a `git grep` search, command recorded, for other text that states or implies that C13, C17 or K05 is tested, with a disposition for each hit; `results/`, expected outcomes and verdicts out of scope.
- [#906 decision 7675587769](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/906#issuecomment-7675587769) (2026-12-13T16:05:18Z) links and adopts:
  - [#905 decision 7675566288](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7675566288), all four points: C17 to `D` with the reason of [#905 decision 7675509689](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7675509689) ("C17 is common sense and mist be designed", also "C17 adds no value"); C13 to `X` with the reason of [#905 decision 7675451877](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7675451877) ("C13 makes no sense as it adds no value"); K05 retyped from `T`; one pull request to docs/blueprint.md that Hari merges.
  - [#905 decision 7675581648](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7675581648), both points: K05 to `X`, with the reason from [#794 revision 1](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7460519809) ("K05: recommend out of this batch"): its tested half repeats rebalances that C04 and C06 already observed, and its other half needs a Deployment and an autoscaler, which ADR-017 rejects for test workloads.
- [#906 control action 7675590698](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/906#issuecomment-7675590698): continuation, not authority. It records that docs/agents/factory-control.md "Plan approval" reserves this plan's approval to Hari.
- [#906 control action 7675600131](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/906#issuecomment-7675600131): records Hari's "keep the separate issue"; it changes nothing in this plan.
- No thumbs-up is needed: no decision above records a run that AGENTS.md hard safety rule 8 gates, and this plan names none.
- Goal: the pull request below reaches `main` through Hari's merge, so that the published inventory no longer lists C13, C17 or K05 as tested.

## Scope

Pull request `blueprint-retype`, one pull request.

Files allowed to change: `docs/blueprint.md` only (lines 4, 315, 646, 650, 729 and 736 at the base commit). If Hari's approval answers open question 1 yes, also `README.md` lines 42 and 83, as requirement R6 states.

Paths that must not change: everything else, including `results/`, `scenarios/`, every `expected.yaml`, `docs/research/`, `docs/adr/`, `src/`, `tests/`, `scripts/`, `.github/`, AGENTS.md and CLAUDE.md.

## External contracts

The published text below is contract wording. The implementer copies it byte for byte. Each `old` line is the line on `main` at the base commit; each `new` line replaces it.

C1. Line 4, change note. Within line 4, replace exactly

```
C11 to D ([PR #218](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/218)), and H01 to D with K09's reason corrected ([#224](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/224)).
```

with

```
C11 to D ([PR #218](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/218)), H01 to D with K09's reason corrected ([#224](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/224)), and C17 to D, C13 to X and K05 to X ([#906](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/906)).
```

The rest of line 4 is unchanged.

C2. C13 row (line 646). Old:

```
| C13 | 1,000 Kafka consumer groups per namespace | S3 | T | S |
```

New:

```
| C13 | 1,000 Kafka consumer groups per namespace | S3 | X: adds no value ([#905 decision 7675451877](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7675451877)) | - |
```

C3. C17 row (line 650). Old:

```
| C17 | Poison message and DLQ (FM-05) | design | T | M |
```

New:

```
| C17 | Poison message and DLQ (FM-05) | design | D: common sense that the design must include; a test adds no value ([#905 decision 7675509689](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7675509689)) | M |
```

C4. K05 row (line 729). Old:

```
| K05 | Scaling events: replicas above the partition count, CPU-based HPA flapping, rebalance per scale event | K-20, K-21 | T | M |
```

New:

```
| K05 | Scaling events: replicas above the partition count, CPU-based HPA flapping, rebalance per scale event | K-20, K-21 | X: a rebalance per scale event repeats the rebalances that C04 and C06 observed, and scaling needs a scalable workload resource such as a Deployment with an autoscaler, while ADR-017 runs the workers as Jobs ([#905 decision 7675581648](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7675581648)) | - |
```

C5. K05 note (line 736). Old:

```
**K05 note** ([#794 decision 7461393530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461393530), point 2). K05 is not part of the batch of C02, C07 and C14. Its form is decided after that batch. Its row above is unchanged.
```

New:

```
**K05 note** ([#794 decision 7461393530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461393530), point 2). K05 is not part of the batch of C02, C07 and C14. Its form was decided after that batch: out of scope, with the reason in its row above ([#905 decision 7675581648](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7675581648)).
```

C7. FM-05 inventory line (line 315). Section 5 states "Each entry links to the inventory items that test it." (line 275). Old:

```
- Inventory: C17.
```

New:

```
- Inventory: none. C17 traces this failure mode from design.
```

This is the form #224 used when H01 became `D`: H01 left FM-01's `Inventory:` list and gained a separate "traces this failure mode" sentence (line 283).

C6. README rows, only if open question 1 is answered yes. Line 42, old `| C13 | Consumer group quota | Unpublished. | - | [Inventory](docs/blueprint.md#frozen-inventory) |`, new `| C13 | Consumer group quota | Unpublished (out of scope). | - | [Inventory](docs/blueprint.md#frozen-inventory) |`. Line 83, old `| K05 | Scaling and group rebalances | Unpublished. | - | [Inventory](docs/blueprint.md#inventory-amendment-1-approved-by-hari-2026-10-12) |`, new `| K05 | Scaling and group rebalances | Unpublished (out of scope). | - | [Inventory](docs/blueprint.md#inventory-amendment-1-approved-by-hari-2026-10-12) |`. This is the form of the out-of-scope rows G05 and H04 to H06 (README.md lines 70 and 74 to 76).

Choices this plan makes, under docs/agents/factory.md "Act or ask":
- The Size of the two `X` rows becomes `-`. Every existing `X` row has Size `-` (H04, H05, H06, docs/blueprint.md lines 709 to 711). The `D` row keeps Size `M`, as C11 and H01 kept theirs on becoming `D` (lines 644, 706).
- The totals lines (715 and 766) do not change. Line 778 states "The earlier totals describe their original inventory and amendment". After this change line 715 reads "Out of scope: 4" under a frozen table with five `X` rows, and line 766 reads "Out of scope: 4" with six `X` rows in the two tables; both remain statements about the original inventory and amendment 1 under line 778. The C11 and H01 retypes are no precedent here, because a change from `T` to `D` moves neither count.
- The C17 reason in C3 keeps Hari's words "common sense" and "must be designed" (his "mist" read as "must") and "adds no value", joined into one sentence.
- FM-05 (C7) takes the H01 form of line 283 rather than the form of FM-12, which lists the `D` item G04 under `Inventory:` (lines 371 and 697). G04 was `D` from the start; H01 is the one earlier retype from `T` to `D`, and line 275 says the list names items that test the mode.
- The K05 reason in C4 says "a scalable workload resource such as a Deployment" rather than the decision's "a Deployment". The Kubernetes Horizontal Pod Autoscaling page (S56 in docs/research/kubernetes-kafka-clients.md line 156) states that a HorizontalPodAutoscaler "automatically updates a workload resource (such as a Deployment or StatefulSet)", as quoted by the plan check of revision 1 ([7675755213](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/906#issuecomment-7675755213), finding 5), which read the page; the catalogue rows K-20 and K-21 (lines 45 and 46, `confirmed*`) record that CPU-based HPA can add pods. ADR-017 rejects Deployments for the workers and runs them as Jobs (docs/adr/ADR-017.md lines 1, 8 and 13). The narrower wording is true where "needs a Deployment" would be slightly too strong; the reason Hari accepted is otherwise kept.

## Requirements

- R1. WHEN the pull request merges, THEN docs/blueprint.md line 4 contains the C1 new text and no longer contains the C1 old text.
- R2. WHEN the pull request merges, THEN the C13, C17 and K05 rows are exactly the C2, C3 and C4 new lines, and no line of docs/blueprint.md equals any C2, C3 or C4 old line.
- R3a. WHEN the pull request merges, THEN docs/blueprint.md line 315 is exactly the C7 new line, and no line equals `- Inventory: C17.`.
- R3. WHEN the pull request merges, THEN the K05 note is exactly the C5 new line, and the string "Its row above is unchanged." no longer appears in docs/blueprint.md.
- R4. WHEN the diff is computed against the base, THEN it changes exactly six lines of docs/blueprint.md (4, 315, 646, 650, 729, 736), plus the two README.md lines of R6 when R6 applies, and no other file.
- R5. WHEN `npm run check:docs` runs on the head, THEN it reports no warning in the changed lines. In particular `ADR-017` in C4 resolves to the ADR index heading at docs/blueprint.md line 243, and all punctuation is ASCII.
- R6. WHEN Hari's approval answers open question 1 yes, THEN README.md lines 42 and 83 are exactly the C6 new lines. WHEN it answers no or does not answer, THEN README.md does not change.
- R7 (failure path). WHEN the implementer finds that a line named above differs on `main` from its C1 to C5 old text (because `main` moved), THEN it applies the new text only if the difference is outside the replaced text; otherwise it stops under the stop rule.

## Invariants and safety rules

- No change to `results/`, any `expected.yaml`, any verdict or any scenario (AGENTS.md GOVERNANCE "Verdict integrity").
- No change to `src/Parchwell.Kafka/Configuration/FrozenInventory.cs`: C13, C17 and K05 stay in the inventory, as the `X` items H04 to H06 and the `D` items do (lines 18 to 28).
- No new number: the change states no count, size or measurement (AGENTS.md hard safety rule 11).
- docs/blueprint.md and README.md are Hari-only paths; the implementer does not merge or enable auto-merge (AGENTS.md GOVERNANCE "Merge rule").
- No workflow dispatch; no Azure access.

## Test map

There is no code change, so the tests are acceptance checks run by script on the head.

| Requirement | Check | Input | Expected |
|---|---|---|---|
| R1 | `grep -cF` of the C1 new text in docs/blueprint.md; same for the C1 old text | head | 1; 0 |
| R2 | `grep -cxF` of each of the C2, C3, C4 new lines; same for each old line | head | 1 each; 0 each |
| R3a | `grep -cxF` of the C7 new line; `grep -cxF -- '- Inventory: C17.'` | head | 1; 0 |
| R3 | `grep -cxF` of the C5 new line; `grep -cF 'Its row above is unchanged.'` | head | 1; 0 |
| R4 | `git diff --numstat <base>...HEAD` | diff | one row `6	6	docs/blueprint.md`; with R6 also `2	2	README.md`; no other row |
| R5 | `npm run check:docs` | head | no warning whose location is one of the changed lines |
| R6 | `grep -cxF` of each C6 new line and old line in README.md | head | with R6: 1 each new, 0 each old; without R6: 0 each new, 1 each old |

## Search for other text that claims the items are tested

Command, run at the base commit on 2026-12-13:

```
git grep -n -w -E 'C13|C17|K05|FM-05|K-20|K-21' origin/main -- . ':!results/'
git grep -n -i -E 'poison|dead.letter|\bDLQ\b|consumer groups per namespace|1,000 (Kafka )?consumer groups|\bHPA\b|scaling event|scale event|autoscal' origin/main -- .
git grep -n -w -E 'C13|C17|K05|FM-05' origin/main -- results/
```

The third command found nothing. Dispositions of every hit of the first two:

| Hit | Says or implies tested? | This pull request |
|---|---|---|
| docs/blueprint.md lines 646, 650, 729 (rows) | Yes: type `T` | Changes them (C2 to C4) |
| docs/blueprint.md line 736 (K05 note: "Its row above is unchanged.") | Becomes false | Changes it (C5) |
| docs/blueprint.md line 18 (record that #794 added the C02 and K05 notes) | No: history of an earlier change | No change |
| docs/blueprint.md lines 309 to 315 (FM-05, "Inventory: C17.") | Yes: section 5 says each entry lists the items that test it (line 275) | Changes line 315 (C7) |
| docs/blueprint.md line 136 (`document-events-dlq` topic) and the DLQ topic in infra, charts, scripts, src and tests | No: infrastructure for the design that C17 now traces | No change |
| docs/blueprint.md line 586 (KEDA deferred) | No | No change |
| README.md lines 42, 46, 83 (`Unpublished.`) | Implies a pending result for C13 and K05; true for C17, whose trace is not yet published | Open question 1 for C13 and K05; C17 no change |
| docs/adr/ADR-013.md line 23 (verifier uses one `group.id`, "(C13)") | No: a design constraint citing the namespace quota | No change |
| docs/research/kubernetes-kafka-clients.md lines 45, 46 (K-20, K-21 disposition "new K05") | No: the research disposition that created K05 | No change |
| src/Parchwell.Kafka/Configuration/FrozenInventory.cs lines 22 to 27 | No: inventory membership, which includes `X` items | No change |
| src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs lines 177, 193; tests/Parchwell.Kafka.Tests/Configuration/ApprovedConfigurationContract.cs lines 86, 95; tests/Parchwell.Scenarios.Tests/ApprovedScenarioConfigurationContract.cs lines 84, 93; scripts/test-kafka-documentation.sh lines 35, 36 | No: the `group.id` settings name the items they serve; the verifier's fixed group still serves the namespace quota | No change |
| tests/Parchwell.Kafka.Tests/PhantomSpike/Experiment/DirectObserver.cs line 29; tests/Parchwell.Verifier.Tests/Support/ComponentEvidenceBuilder.cs line 289 (comment "C13: reuse one diagnostic group.") | No | No change |
| docs/operations/idle-connection-capture-design.md lines 72, 79; docs/operations/terraform.md line 115 ("autoscaling disabled") | No: node pool settings | No change |
| src/Parchwell.Kafka/Configuration/KafkaSettingKeys.cs lines 281 and 282 (`group.id` XML remarks: inventory links to C12, C13 and C14 at pinned commit b8a25359, then "Scenario results are pending; add published result links when available.") | No: the links name the items the setting serves, at a pinned blueprint commit; the pending note covers the three items together, and C12 and C14 stay tested | No change |
| docs/blueprint.md line 138 (S3 limits, "1,000 Kafka consumer groups per namespace") | No: a sourced limit, not a test | No change |
| The DLQ topic in docs/adr/ADR-003.md line 13, docs/adr/ADR-012.md line 28, docs/adr/ADR-022.md line 23, docs/operations/single-action-contract.md lines 94, 121, 221 and 224, docs/operations/terraform.md lines 101 and 117, docs/operations/chart-contract.md line 9, docs/operations/rehearsal.md line 77, docs/operations/verifier-mutation.md line 1252, scenarios/F06/scenario.yaml, results/F06/2026-11-01.md and results/F06/2026-11-01.json | No: the topic, its roles and F06's access checks on it; none names C17 | No change |
| docs/research/kubernetes-kafka-clients.md line 156 (S56, the Kubernetes Horizontal Pod Autoscaling page) | No: a source entry | No change |

## Deployment assumptions

None. The change is prose in two Markdown files; no deployed code reads them.

## Plan-check questions

- (a) Steps whose effort scales with a number unknown at planning time: none. The edits are six fixed lines, or eight with R6.
- (b) Stricter than a parent plan: there is no item plan; the authorities are the issue body and the adopted decisions. The plan is narrower than the decisions' wording in the K05 and C17 reasons, as "Choices" states.
- (c) Tests or checks that depend on code, data or behaviour neither on `main` nor in the pull request: none.
- (d) Routes, at the base commit:
  - `Docs skip gate` classifies the pull request as docs-only: `ROOT_DOCS` holds `README.md` and `is_allowlisted_doc` accepts `docs/*.md` outside `docs/operations/workflows/` (scripts/docs-skip-gate.py lines 17 and 136 to 138).
  - `.NET verification` (required): on `docs_only == 'true'` it skips the test aggregate and tool installs and reports the docs-only skip (.github/workflows/dotnet-verification.yml lines 234 to 345). It still runs the steps with no `docs_only` condition (lines 251 to 315 and 324 to 333): the mutation-input check, which reads only `tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json`, `c5-runtime-qualification.json` and `c5-fast-suite-excluded.json` (scripts/mutation-gate-inputs.py lines 113 to 115); the verifier-test gate, which compares only `tests/Parchwell.Verifier*/` (scripts/check-verifier-tests.py lines 4 to 6); the Azure trigger gate and the script unit tests, which read workflows and scripts; and `scripts/startup-bytes.py check --rev HEAD`, whose manifest in docs/engineering/startup-budgets.md lists neither changed file. None of them reads docs/blueprint.md or README.md.
  - `Lifecycle verification` (required): on docs-only it reports the skip (dotnet-verification.yml lines 346 to 365).
  - `Codex review gate` (required): `scripts/codex-review-gate.py` (dotnet-verification.yml lines 421 to 439). It accepts the change once Codex's review of the head is clean; the review outcome is a judgement, not a route.
  - `npm run check:docs` (rule 8 and R5): the rules in scripts/docs-rules.mjs lines 73 to 113 resolve `ADR-` and `S` identifiers against the blueprint; C4 uses `ADR-017`, declared at docs/blueprint.md line 243, and no `S` identifier.
  - Required check names taken from `GET repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main` on 2026-12-13: `.NET verification`, `Lifecycle verification`, `Codex review gate`.
- (e) Checks the plan defines: none.

## Acceptance commands

Run from the repository root on the pull request head, with `BASE=79aed4d658b73d31d92a9b83e343524646270c6c` (or the merge base if `main` moved under R7):

```
git diff --numstat "$BASE"...HEAD
grep -cxF '| C13 | 1,000 Kafka consumer groups per namespace | S3 | T | S |' docs/blueprint.md
grep -cxF '| C17 | Poison message and DLQ (FM-05) | design | T | M |' docs/blueprint.md
grep -cF 'Its row above is unchanged.' docs/blueprint.md
npm run check:docs
```

Evidence: the numstat rows of R4; 0 for each of the three counts; the R1 to R3 and R6 counts of the test map, each run with its line from C1 to C6; and the check:docs output with no warning on a changed line. Each output goes in the pull request's self-review record.

## Size estimate

Estimate, 2026-12-13, from the contract text above: 1 file and 6 changed lines, or 2 files and 8 changed lines with R6.

## Reading list

```reading-list
base 79aed4d658b73d31d92a9b83e343524646270c6c
change docs/blueprint.md
change README.md
section docs/blueprint.md line 4
section docs/blueprint.md lines 640-652
section docs/blueprint.md lines 704-716
section docs/blueprint.md lines 725-737
section docs/blueprint.md lines 776-778
section docs/blueprint.md lines 307-316
section docs/blueprint.md line 275
section docs/blueprint.md lines 365-372
section docs/blueprint.md line 697
section docs/blueprint.md line 586
section docs/blueprint.md line 138
section docs/research/kubernetes-kafka-clients.md line 156
section src/Parchwell.Kafka/Configuration/KafkaSettingKeys.cs lines 279-283
section scripts/check-verifier-tests.py lines 1-8
section docs/engineering/startup-budgets.md heading Startup read budgets
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory.md heading Act or ask
section docs/blueprint.md line 243
section README.md lines 40-46
section README.md lines 68-84
section docs/adr/ADR-017.md lines 1-14
section docs/adr/ADR-013.md line 23
section docs/research/kubernetes-kafka-clients.md lines 44-47
section src/Parchwell.Kafka/Configuration/FrozenInventory.cs lines 14-30
section scripts/docs-skip-gate.py lines 15-18
section scripts/docs-skip-gate.py lines 136-138
section .github/workflows/dotnet-verification.yml lines 234-439
section scripts/mutation-gate-inputs.py lines 110-116
section scripts/codex-review-gate.py lines 1-30
section src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs lines 175-194
section tests/Parchwell.Kafka.Tests/Configuration/ApprovedConfigurationContract.cs lines 84-96
section tests/Parchwell.Scenarios.Tests/ApprovedScenarioConfigurationContract.cs lines 82-94
section scripts/test-kafka-documentation.sh lines 33-37
section tests/Parchwell.Kafka.Tests/PhantomSpike/Experiment/DirectObserver.cs lines 28-30
section tests/Parchwell.Verifier.Tests/Support/ComponentEvidenceBuilder.cs lines 288-290
section docs/operations/idle-connection-capture-design.md line 72
section docs/operations/idle-connection-capture-design.md line 79
section docs/operations/terraform.md line 115
section docs/blueprint.md lines 134-137
section docs/blueprint.md line 18
section docs/blueprint.md line 283
section scripts/docs-rules.mjs lines 73-113
section results/C04/2026-12-06.md line 11
section results/C06/2026-12-03.md line 11
section AGENTS.md heading Hard safety rules
section CLAUDE.md heading Model bindings
section docs/adr/ADR-003.md line 13
section docs/adr/ADR-012.md line 28
section docs/adr/ADR-022.md line 23
section docs/operations/chart-contract.md line 9
section docs/operations/rehearsal.md line 77
section docs/operations/single-action-contract.md lines 94-94
section docs/operations/single-action-contract.md lines 121-121
section docs/operations/single-action-contract.md lines 221-224
section docs/operations/verifier-mutation.md line 1252
section results/F06/2026-11-01.md lines 30-40
section results/F06/2026-11-01.json lines 300-303
section scenarios/F06/scenario.yaml lines 86-100
section scripts/startup-bytes.py lines 1-20
section tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json lines 1-20
```

## Sources

- Issue #906 body and the decisions under "Goal and authority", read through the GitHub REST API on 2026-12-13.
- docs/adr/ADR-017.md at the base commit: option 1, Deployments, rejected; workers run as Jobs.
- docs/research/kubernetes-kafka-clients.md lines 45 and 46 at the base commit (K-20, K-21, confirmed, citing S56, the Kubernetes Horizontal Pod Autoscaling page). A fetch of that page on 2026-12-13 through a web-fetch subagent returned only a model summary of the relevant part, so it is not cited as a read; the plan relies on the catalogue row.
- results/C04/2026-12-06.md line 11 and results/C06/2026-12-03.md line 11: the rebalances C04 and C06 observed, on which the K05 reason rests.
- Plan rule 1 (external behaviour): C4 keeps Hari's accepted reason that a rebalance per scale event repeats the rebalances that C04 and C06 observed. That rests on catalogue row K-20 (docs/research/kubernetes-kafka-clients.md line 45, citing librdkafka v2.16.0 INTRODUCTION.md as S02: "rebalanced each time a new consumer joins the group or an existing member leaves") and on the two results above. The plan relies on no other Kafka, librdkafka, Confluent.Kafka or Event Hubs behaviour.

## Changes since revision 1

From [plan check 7675755213](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/906#issuecomment-7675755213): finding 2, new contract C7 and requirement R3a (FM-05 line 315), with line counts updated; finding 3, C3 says "common sense"; findings 4 to 7, the replacement text the check gave for the search dispositions, the K05 support, the totals reason and the `.NET verification` route; reading-list additions from its non-blocking findings. Finding 1 (open question 1) stays open for Hari. Contract wording changed, so this revision needs a new check.

## Open questions for Hari

1. README rows for C13 and K05. They read `Unpublished.`, as items still to be tested do; the out-of-scope rows G05 and H04 to H06 read `Unpublished (out of scope).`. The issue scopes the pull request to docs/blueprint.md. Recommendation: answer yes in the approval, so the README matches the blueprint in the same merge (C6, R6). Alternative: no, and the README rows change in a later pull request. Either way README.md is a Hari-only path that Hari merges.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope, including any wording in C1 to C7, or when R7 finds a replaced text changed on `main`.
