# Issue 714: `cohort-pins` contract-grade plan

Revision 1. Base commit: `ce69b9afc70f21ccf00cf8d6e6001364d5866d40` (`main`).

This plan adds three short rules that catch a mutation-target pin left stale by a changed target before a sizing dispatch. One new subsection of docs/agents/factory.md states them once; four skills cite it in one sentence each. It changes no code, test, workflow or mutation input.

## 1. Goal and authority

- Issue body ([#714](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/714)), "Proposed changes, from the 651 control session", items 1 to 3.
- [Decision 7421224906](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/714#issuecomment-7421224906): scope is those three rule changes; the source-binding test alternative is out of scope; questions to Hari are brief.
- No other decision or approval is on the issue (`scripts/decision-log.py --issue 714`, exit 0, read 2026-12-04).

One pull request, `cohort-pins`. It is one coherent piece: one rule set and its citations.

## 2. Scope

Files allowed to change:

1. `docs/agents/factory.md`: one new subsection, section 3 text E1.
2. `.agents/skills/plan-pr/SKILL.md`: new plan rule 6, text E2.
3. `.agents/skills/plan-check/SKILL.md`: one sentence appended to step 2, text E3.
4. `.agents/skills/implement-plan/SKILL.md`: one sentence appended to step 2, text E4.
5. `.agents/skills/control-session/SKILL.md`: one new section, text E5.

`.claude/skills/<name>` are symlinks to `.agents/skills/<name>` (`ls -la .claude/skills/plan-pr` on the base commit shows `-> ../../.agents/skills/plan-pr`), so they change with no edit.

Paths that must not change: everything else, in particular `tests/`, `src/`, `.github/`, `docs/operations/`, `results/`, `scenarios/`, `infra/`, `AGENTS.md`, `CLAUDE.md`, and every `items/` file of another issue. Existing plans of other issues (for example `items/651/plan-c04-run.md`) are not edited; rule E1 item 2 binds their implementers through the `implement-plan` skill.

## 3. External contracts: the published rule text

The texts below are pinned literally. "Insert after" means a blank line, then the text, then a blank line.

**E1.** `docs/agents/factory.md`: insert after the paragraph that starts `Retention follows docs/blueprint.md ADR-020.` (line 213 on the base commit), before `## Escalation`:

```markdown
### Mutation target pins

A mutation target is a file that `SHARDS` in `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py` names. A pin is a committed literal that records a target's SHA-256, such as a typed cohort's `source_sha256`; the `inventory_sha256` beside it pins the target's mutant inventory. The pin search for a target is `git grep -n -F <SHA-256> <commit>`, with the SHA-256 of the target's bytes at the base commit the change starts from. Hits in `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` are qualification records, updated by the procedure in [verifier-mutation.md](../operations/verifier-mutation.md#runtime-qualification-diagnostics). Basis: [#714](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/714) and Hari's approval of its plan.

1. Plan. A plan that changes a target runs the pin search at its base commit and lists every hit, with the `inventory_sha256` beside each typed-cohort hit. It says how each one is updated. The plan check runs the same search itself and compares the hits with the list.
2. Implementation. Before an implementer stops at a mutation source commit that a later sizing dispatch measures, it runs `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py local-shard --shard <owner>-a --output-dir <dir> --timeout 2650` once for each typed-cohort owner in `COHORTS` of `c5_workflow.py` whose target the change alters, one run at a time. A run passes when its `local-shard-receipt.json` lists at least two `isolated` entries and its `isolation_error` is null or does not start with `cohort selection failed:`. The stop's handoff gives each receipt's `isolated` count and `isolation_error`. A run that does not pass is a finding: the implementer fixes the pins within the plan's scope and runs that owner again once, or hands off under AGENTS.md GOVERNANCE "Handoffs" with the receipt.
3. Dispatch. Before a sizing dispatch at source commit S, the control session runs the pin search at S for the SHA-256 that each target S changes had at the merge base of S and `main`. A hit outside the qualification records stops the dispatch.
```

**E2.** `.agents/skills/plan-pr/SKILL.md`: insert after rule 5 (`5. **Base commit.** ...`, line 60, the file's last line):

```markdown
6. **Mutation target pins.** A plan that changes a mutation target meets docs/agents/factory.md "Mutation target pins" item 1.
```

**E3.** `.agents/skills/plan-check/SKILL.md`: in step 2 (line 19), insert before ` Done when each one is read` the sentence:

```markdown
 For each mutation target the plan changes, run the pin search of docs/agents/factory.md "Mutation target pins" yourself, under its item 1; a read-only search is not running code.
```

**E4.** `.agents/skills/implement-plan/SKILL.md`: in step 2 (line 19), insert before ` Done when every requirement in the plan is met` the sentence:

```markdown
 Before a stop at a mutation source commit that a later sizing dispatch measures, apply docs/agents/factory.md "Mutation target pins" item 2.
```

**E5.** `.agents/skills/control-session/SKILL.md`: insert before `## Working method` (line 70):

```markdown
## Sizing dispatch

Before a mutation sizing dispatch, apply docs/agents/factory.md "Mutation target pins" item 3.
```

## 4. Requirements

- R1. WHEN the pull request is read, THEN E1 to E5 appear in their files byte for byte at the places section 3 names, and no other line of any file changes.
- R2. WHEN a plan changes a mutation target, THEN E1 item 1 requires it to list every pin hit; E2 binds the planning session and E3 the plan check.
- R3. WHEN an implementer reaches a stop at a mutation source commit, THEN E1 item 2 and E4 require one `local-shard` run per altered typed-cohort owner, with the pass rule and the failure path of E1 item 2.
- R4. WHEN a control session is about to dispatch a sizing run, THEN E1 item 3 and E5 require the pin search at S; a hit outside the qualification records stops the dispatch.
- R5. WHEN any new text cites a section, THEN that section exists by that name on the pull request head.

## 5. Invariants and safety rules

- No mutation input, test, workflow or verdict changes. The pull request is documentation and skill text only.
- The rule is stated once, in E1; E2 to E5 cite it (docs/agents/factory.md "Item lifecycle" step 3).
- AGENTS.md hard safety rules are unchanged. E1 item 3 adds a stop to a dispatch and allows none.
- `docs/agents/` and `.agents/skills/` are Hari-only paths; Hari merges.

## 6. Test map

| Req | Test | Input | Expected |
|---|---|---|---|
| R1 | A1, A2 | PR head vs base | each of E1 to E5 found once by `grep -F -x` per line; `git diff --name-only` lists exactly the 5 files of section 2 |
| R2, R3, R4 | A1 | PR head | E1 items 1, 2, 3 present; E2, E3, E4, E5 each cite `"Mutation target pins"` |
| R5 | A3 | PR head | `grep -n '^### Mutation target pins$' docs/agents/factory.md` prints one line |
| E1 item 1 worked case | A4 | base commit | the pin search for `Judge/ConsumerPhaseEvidence.cs` (SHA-256 `db8b660494376f174377d8a013b1b7f1dc1f6ce7d3aff928b7db9d2824554dc9`) prints hits in `c5_workflow.py` at lines 1251, 1311 and 1368, in `test_c5_workflow.py` at line 3779, and 10 lines in `c5-runtime-qualification.json` |
| all | A5 | PR head | `npm run check:docs` exit 0; ASCII scan of the 5 files prints nothing |

A4 is the case issue 651 missed: the three typed cohorts and the test literal it would have listed. The counts were taken by `git grep -c -F` on the base commit in the planning session on 2026-12-04.

## 7. Acceptance commands

- A1: for each of E1 to E5, a script reads the text from this plan file and checks it occurs in the target file exactly as given. Evidence: one `ok` line per text.
- A2: `git diff --name-only origin/main...HEAD` prints exactly the 5 paths of section 2. Evidence: the list.
- A3: as the test map states. Evidence: the line.
- A4: `git grep -n -F db8b660494376f174377d8a013b1b7f1dc1f6ce7d3aff928b7db9d2824554dc9 ce69b9afc70f21ccf00cf8d6e6001364d5866d40` prints the hits A4 lists. Evidence: the output, recorded in the pull request.
- A5: `npm run check:docs`; `LC_ALL=C grep -n -P '[^\x00-\x7F]'` over the 5 files. Evidence: exit status and empty output.

## 8. Deployment assumptions

- D1. E1 item 2 assumes an implementing session can run `local-shard`. Evidence: in this planning session's container, idle, 2026-12-04, `dotnet --version` printed `10.0.402`, equal to `global.json`, and `dotnet tool list --local` listed `dotnet-stryker 5.0.0`. No `local-shard` run was made, so whether a cohort bootstrap completes there, and how long it takes, is not measured. No test in this plan covers it. If a run cannot complete, E1 item 2's failure path applies: the implementer hands off with the receipt.

## 9. Plan rules

1. External behaviour: none. The plan relies on no Kafka, librdkafka, Confluent.Kafka or Event Hubs behaviour. Facts about repository code are cited by file and line on the base commit.
2. Existing tests: the plan adds no code check, so no fixture rule applies.
3. Live assumptions: D1 states how its evidence was taken.
4. Size estimate (estimate, 2026-12-04, from the texts in section 3): 5 files, about 18 added lines and 2 changed lines.
5. Base commit: `ce69b9afc70f21ccf00cf8d6e6001364d5866d40`.

## 10. Plan-check questions

- (a) Effort scaling with a number unknown at planning time: the `local-shard` runs of E1 item 2 scale with the typed-cohort owners whose target a future change alters. Cap: one run per owner, 2,650 s each, plus one rerun of a failed owner after a fix; exhaustion action: hand off under AGENTS.md GOVERNANCE "Handoffs" with the receipt. Today 8 owners exist over 3 targets (`COHORTS` in `c5_workflow.py`, lines 289 to 310); `ConsumerPhaseEvidence.cs` has 3. The 2,650 s is the sizing job's inner shard deadline (docs/operations/verifier-c5-sizing.md line 7). This pull request itself has no such step.
- (b) Stricter than the parent: there is no parent plan. Against the issue's proposal 2 ("for each target that has a typed cohort"), E1 item 2 runs one shard per cohort owner, not per target, because each owner has its own pin literals (`c5_workflow.py` lines 1250, 1310 and 1367 for one target). It runs the `-a` shard only, not the `-b` shard of the same owner, which resolves against the same definition (`cohort_definition`, line 1406).
- (c) Tests depending on code or data neither on `main` nor in the pull request: none. A4 reads the base commit. D1 is listed above.

## 11. Sources

- `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py` on the base commit: `COHORTS` lines 289 to 310; `CohortDefinition` line 1170; cohort literals lines 1178, 1205, 1250, 1310, 1367; `cohort_definition` line 1406; `resolve_cohort` lines 1433 to 1438 (`cohort source mismatch`, `cohort native geometry mismatch`); `run_cohort` lines 1461 to 1496, which wraps each cohort failure as `cohort selection failed: <error>` and returns the bootstrap entry first.
- `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` on the base commit: `local_shard` line 3889, which runs `run_cohort` for a cohort shard (lines 3982 to 3985) and writes `local-shard-receipt.json` with `isolated` and `isolation_error` (line 4033).
- docs/operations/verifier-mutation.md lines 16 and 22 (`local-shard` usage and limits); docs/operations/verifier-c5-sizing.md line 7 (2,650 s inner deadline).

## 12. Open questions for Hari

None.

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract (any text of section 3), a requirement or the scope.
