# Issue 714: `cohort-pins` contract-grade plan

Revision 2. Base commit: `ce69b9afc70f21ccf00cf8d6e6001364d5866d40` (`main`).

This plan adds one test that fails when a typed cohort's pinned source SHA-256 differs from its target file, and one rule that runs the mutation test folder at the new source before a first-measurement stop and before a sizing dispatch. It changes no mutation input, so it needs no runtime qualification or mutation acceptance run.

## 1. Goal and authority

- Issue body ([#714](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/714)), "What happened" and "Alternative for Hari to weigh before planning".
- [Decision 7421259390](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/714#issuecomment-7421259390), confirmed by Hari's thumbs-up (`scripts/decision-log.py --issue 714`, exit 0, 2026-12-04): one test and one rule; proposals 1 to 3 of the issue body dropped; risk accepted by name that `inventory_sha256` or mutant-ID drift is not caught before dispatch.
- Comment 7421224906 was withdrawn by its author and is not a decision. Control action 7421241977 records that.

One pull request, `cohort-pins`: one test and the rule that runs it.

## 2. Scope

Files allowed to change:

1. `tests/Parchwell.Verifier.Tests/Mutation/test_c5_cohort_source_pins.py` (new).
2. `docs/agents/factory.md`: one new subsection, text E1.
3. `.agents/skills/implement-plan/SKILL.md`: one sentence, text E2.
4. `.agents/skills/control-session/SKILL.md`: one new section, text E3.

`.claude/skills/implement-plan` and `.claude/skills/control-session` are symlinks to `.agents/skills/` (`ls -la .claude/skills/` on the base commit), so they change with no edit.

Paths that must not change: everything else, in particular `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py`, `c5_runtime.py`, `c5-runtime-qualification.json`, every other test file, `src/`, `.github/`, `docs/operations/`, `results/`, `scenarios/`, `infra/`, `AGENTS.md`, `CLAUDE.md`, and `items/` files of other issues. Approved plans of other issues (for example #651's) are not amended; E2 and E3 bind their sessions through the skills.

Not a mutation input: `input_maps` in `c5_runtime.py` (lines 568 to 591 on the base commit) selects named runner files and, inside projects, only `.cs`, `.csproj`, `.props`, `.targets` and `.resx` files. A new `.py` test file is none of these, so `c5_runtime.py check` stays not relevant for this pull request.

## 3. External contracts

**C1. Test file name.** `test_c5_cohort_source_pins.py`, so `python3 -m unittest discover -s tests/Parchwell.Verifier.Tests/Mutation -p 'test_c5_*.py'` (`.github/workflows/dotnet-verification.yml` line 149) runs it in the required `.NET verification` check.

**C2. What the test asserts.** For every cohort owner in `COHORTS` (`c5_workflow.py` lines 289 to 310), the target is `SHARDS[shard]` for each shard of that owner, read from `src/Parchwell.Verifier/<target>` under the repository root. The pin is `cohort_definition(owner)["source_sha256"]` (line 1406). This covers the five typed `CohortDefinition` literals and the default definition that the three `b10-final-projection-codec` owners share. The test fails when, for any owner: its shards name more than one target; the target file is missing; or the SHA-256 of the target's bytes differs from the pin. The failure message names each failing owner, its target, the pinned value and the actual value or `missing`.

**C3. Published rule text.** Pinned literally. "Insert after" and "insert before" mean with a blank line on each side.

E1. `docs/agents/factory.md`: insert after the paragraph that starts `Retention follows docs/blueprint.md ADR-020.` (line 213), before `## Escalation`:

```markdown
### Cohort source pins

A typed cohort in `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py` pins its target's SHA-256 in `source_sha256`, and `test_c5_cohort_source_pins.py` fails when a pin differs from its target file. Before an implementer stops at a mutation source commit S for a first measurement (AGENTS.md "Before opening a pull request" rule 11), and before a control session dispatches a mutation sizing run at S, the session runs `python3 -m unittest discover -s tests/Parchwell.Verifier.Tests/Mutation -p 'test_c5_*.py'` on a clean checkout of S with full history (`git fetch --unshallow` first in a shallow clone). A failure stops the step. The implementer fixes the source within its plan's scope and runs the folder once more; when that run fails too, or the fix is outside its scope, it pushes -wip and hands off to the next session under AGENTS.md "Before opening a pull request" rule 11, with the output. The control session does not dispatch. The test does not check `inventory_sha256` or mutant IDs; [decision 7421259390](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/714#issuecomment-7421259390) accepts that risk by name. Basis: that decision and Hari's approval of its plan.
```

E2. `.agents/skills/implement-plan/SKILL.md`, step 2 (line 19): insert before ` Done when every requirement in the plan is met` the sentence (with its leading space):

```markdown
 Before a first-measurement stop at a mutation source commit, apply docs/agents/factory.md "Cohort source pins".
```

E3. `.agents/skills/control-session/SKILL.md`: insert before `## Working method` (line 70):

```markdown
## Sizing dispatch

Before a mutation sizing dispatch, apply docs/agents/factory.md "Cohort source pins".
```

## 4. Requirements

- R1. WHEN every cohort owner's target file hashes to its pin, THEN the test passes. On the base commit all 8 owners match (planning-session script, 2026-12-04).
- R2. WHEN one target's bytes change and its pins do not, THEN the test fails and its message names exactly the owners of that target.
- R3. WHEN an owner's target file is missing, THEN the test fails and names that owner with `missing`; it does not raise an uncaught error.
- R4. WHEN the shards of one owner name two different targets, THEN the test fails and names that owner.
- R5. WHEN the test finds no cohort owner at all, THEN it fails, so it cannot pass vacuously.
- R6. WHEN the pull request is read, THEN E1, E2 and E3 appear byte for byte at the places C3 names, and no other line of an existing file changes.
- R7. WHEN `c5_runtime.py check` compares the base with the head, THEN it prints `{"reasons": [], "status": "not_applicable"}` and exits 0 (`c5_runtime.py` lines 3419 to 3422 and 4083 to 4086), because no mutation input changed.

## 5. Invariants and safety rules

- No mutation input, workflow, expected outcome, verdict or `results/` file changes. No existing test changes.
- The rule is stated once, in E1; E2 and E3 cite it.
- The test reads only the working tree and `c5_workflow.py`; it runs no Stryker, network or git command.
- `docs/agents/` and `.agents/skills/` are Hari-only paths; Hari merges.
- Standing fixture rule (plan-pr "Plan rules" 2): the new test adds a check but rejects no existing fixture. If an existing test's fixture is rejected by it, the implementer does exactly one of: (a) changes the fixture so it passes, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the new check produces. It never removes a case, loosens an assertion or changes the check. The PR implementation notes list each such change with the check that forces it; the cold review and Codex review check each one ([#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2).

## 6. Test map

Tests R2 to R5 run the same check against a temporary root that holds copies of the three target files (`Common/Phase/B10FinalProjectionCodec.cs`, `Common/Results/VerifierResultCodec.cs`, `Judge/ConsumerPhaseEvidence.cs`) under `src/Parchwell.Verifier/`, with the one change named. R4 patches a copy of `SHARDS`, not the module.

| Req | Test | Input | Expected |
|---|---|---|---|
| R1 | `test_every_cohort_pin_matches_its_target` | the repository tree | pass; owners checked equal the set of owners in `COHORTS` (8 on the base commit, not pinned as a number) |
| R2 | `test_changed_target_reports_its_owners` | copy with one byte `\n` appended to `Judge/ConsumerPhaseEvidence.cs` | failing owners exactly `consumer-phase-evidence-p1`, `-p2`, `-p3` |
| R2 boundary | same test, second case | copy unchanged | no failing owner |
| R3 | `test_missing_target_reports_its_owners` | copy without `Common/Results/VerifierResultCodec.cs` | failing owners exactly `verifier-result-codec-p2`, `verifier-result-codec-p4`, each with `missing` |
| R4 | `test_owner_with_two_targets_fails` | `SHARDS` copy with `consumer-phase-evidence-p1-b` mapped to `Common/Results/VerifierResultCodec.cs` | failing owners include `consumer-phase-evidence-p1` |
| R4 boundary | same test, second case | copy that adds a byte-identical `Judge/ConsumerPhaseEvidenceCopy.cs`, and a `SHARDS` copy with `consumer-phase-evidence-p1-b` mapped to it | failing owners exactly `consumer-phase-evidence-p1`, though every hash matches its pin |
| R5 | `test_no_owner_fails` | empty `COHORTS` copy | fails |
| R6 | A2, A3 | head vs base | as section 7 |
| R7 | A4 | head vs base | `c5_runtime.py check` exit 0, printing `{"reasons": [], "status": "not_applicable"}` |

## 7. Acceptance commands

- A1: `python3 -m unittest discover -s tests/Parchwell.Verifier.Tests/Mutation -p 'test_c5_*.py' -v` on a full-history checkout. Evidence: every test passes, the six new ones listed by name. The required `.NET verification` check runs the same command (line 149).
- A2: a script reads E1, E2 and E3 from this plan file at its approved commit and checks each occurs once in its file. Evidence: one `ok` line per text.
- A3: `git diff --name-only origin/main...HEAD` prints exactly the 4 paths of section 2, and `git diff --numstat origin/main...HEAD -- docs/agents/factory.md .agents/skills/control-session/SKILL.md .agents/skills/implement-plan/SKILL.md` prints deletions 0, 0 and 1; the 1 is line 19 of the implement-plan skill, which E2 extends. Evidence: both outputs.
- A4: `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base <base> --head <head> --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, as the required check runs it. Evidence: that output in the check's log.
- A5: `npm run check:docs`, and `LC_ALL=C grep -n -P '[^\x00-\x7F]'` over the 4 files. Evidence: exit 0 and empty output.
- A6: the verification gates of docs/agents/pull-requests.md "Verification gates".

## 8. Deployment assumptions

- D1. The rule assumes the test folder passes on an unchanged source in a session checkout. Evidence, from this planning session's container, idle, 2026-12-04, on the base commit: in a shallow clone the folder reported `Ran 520 tests`, `FAILED (failures=29, errors=58)` in 222.5 s, all in `test_c5_runtime` and `test_c5_workflow`, most with `invalid_input`; after `git fetch --unshallow`, the same command reported `Ran 546 tests` and `OK` in 768.8 s, with no other heavy process running. The run started on the base commit plus this plan file, which changes no code. The required check's job checks out with `fetch-depth: 0` (`dotnet-verification.yml` line 132). E1 therefore requires full history.

## 9. Plan rules

1. External behaviour: none relied on. Repository facts are cited by file and line on the base commit.
2. Existing tests: the standing fixture rule is in section 5.
3. Live assumptions: D1 states how its evidence was taken.
4. Size estimate (estimate, 2026-12-04, from comparable files such as `test_c5_result_codec_cohort.py`): 4 files; about 80 to 120 lines in the new test, about 9 added lines across the three rule files.
5. Base commit: `ce69b9afc70f21ccf00cf8d6e6001364d5866d40`.

## 10. Plan-check questions

- (a) Effort scaling with a number unknown at planning time: none in this pull request. The rule's run is one fixed command per stop or dispatch. E1 caps the implementer at one more run after a fix; exhaustion action: push -wip and hand off to the next session. One run took 768.8 s in D1.
- (b) Stricter than the parent: no parent plan. Against the decision's wording "every typed cohort (`CohortDefinition`)", C2 also checks the default definition the three `b10-final-projection-codec` owners share, because `cohort_definition` returns it as a `CohortDefinition` (line 1417) and `resolve_cohort` checks it the same way (line 1435). R3 to R5 add failure paths the decision does not name, so the test cannot pass on a missing file or an empty table.
- (c) Tests depending on code or data neither on `main` nor in the pull request: none. D1 is listed above.

## 11. Sources

- `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py` on the base commit: `COHORTS` lines 289 to 310; `SHARDS` line 318; `CohortDefinition` line 1170; typed literals lines 1178, 1205, 1250, 1310, 1367; `cohort_definition` lines 1406 to 1419; `resolve_cohort` line 1435 (`cohort source mismatch`).
- `tests/Parchwell.Verifier.Tests/Mutation/test_c5_result_codec_cohort.py` lines 13 to 30: the existing pin assertion for one owner, and the `ROOT` and import pattern.
- `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` lines 568 to 591 (`input_maps`).
- `.github/workflows/dotnet-verification.yml` lines 132 and 149.

## 12. Open questions for Hari

1. Placement. The decision places the rule "where the M3 stop and the pre-dispatch check of a sizing run are defined". Those are defined only in each item's own plan (for example #651's plan, 3D.7 M3 and M5), not in a shared file. This plan states the rule once in docs/agents/factory.md (E1) and cites it from the implementing and control skills (E2, E3), and does not amend #651's approved plan. Approving this plan accepts that placement.

## 13. Changes in revision 2

From plan check 7422096803: E1 caps the rerun at one, with its exhaustion action, and 10(a) matches (blocking finding 1, design-changing: it changes a cap in published rule text). The three `apply in implementation` P2s are applied here: R4 gains a byte-identical-target case; R7 and A4 name the real `check` output; A3 adds a `--numstat` check for R6.

## 14. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract (section 3), a requirement or the scope.
