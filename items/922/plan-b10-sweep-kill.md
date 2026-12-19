Revision: 1

# b10-sweep-kill: a fast test for the lost B10 sweep mutant, and the runbook's second closure route

This plan covers one pull request, `b10-sweep-kill`. It adds one fast-suite test to `B10SweepHandlerTests` that kills the B10 sweep mutant that the K02 full-suite check found lost, and it amends the runbook so that a lost identity can be closed by such a test as well as by returning its excluded killers. The excluded capacity test and the exclusion list do not change, and the K02 publication still waits for `prove` to report `equivalent` on a later complete full-suite campaign.

## 1. Goal and authority

Goal. Close the one lost identity of [control action 7854544764](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7854544764) before the K02 publication, by the route Hari chose, and make the runbook state that route.

Authority, in creation order (docs/agents/factory.md "Item lifecycle" step 3):
- The issue body of #922 (split entry 2 of #911; parent item #911, which has `ready-for-agent` applied by `haripraghash` at 2026-12-13T21:26:06Z, read from the issue events on 2026-12-19).
- [Decision 7851359774](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7851359774): the full-suite check before the K02 publication runs on `main` commit `05cca2dd74dcaf2553fcff49819e0a5553e1059e`.
- [Control action 7854544764](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7854544764) (evidence, not authority): run 50373527183, `suite: full`, complete; `prove` reports `not_equivalent` with one lost identity, `src/Parchwell.Verifier/VerifyRun/B10SweepHandler.cs` line 75, columns 24 to 36, Linq `Any()` to `All()`, replacement `original.All`, mutant id 19979, not static, killed only by the excluded method `Parchwell.Verifier.Tests.Host.B10SweepHandlerTests.Given_MaximumAdmittedPhaseVolumeInFinalTail_When_Swept_Then_DeploymentLimitsFitAndActualSubLimitsFail`.
- [Decision 7861944568](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7861944568): plan the return of the excluded test under this issue. Its scope is replaced by the next decision.
- [Decision 7862099542](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7862099542): the scope of this plan. Point 1: add a fast test to the fast-suite `B10SweepHandlerTests`, not under `Component/MutationExcluded/`, that kills that identity, and name the case it covers. Point 2: the excluded capacity test stays under `Component/MutationExcluded/` and in `c5-fast-suite-excluded.json`, unchanged. Point 3: amend docs/operations/verifier-mutation.md "Full-suite check before publication" step 3 so that a lost identity is closed either by returning its excluded killers or by a fast-suite test that kills it, and either way `prove` on a later complete full-suite campaign must report `equivalent`. Follow-up runs: after the merge, a fast acceptance run and a full-suite campaign on the `main` commit of the K02 publication; the K02 verdict pull request waits for `prove` to report `equivalent` on that campaign.

No `## Decision` or `## Approval` on #922 or #911 after 7862099542 changes this scope (catch-up and refresh on 2026-12-19, section 12).

Approval route. Reserved items of docs/agents/factory-control.md "Plan approval", as this plan reads them:
- Item 2 does not hold. The files of section 2 are `tests/Parchwell.Verifier.Tests/Host/B10SweepHandlerTests.cs` (class A3, `/tests/Parchwell.Verifier*/`), `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` (class A2, `/tests/Parchwell.Verifier.Tests/Mutation/`) and `docs/operations/verifier-mutation.md` (not protected: the "Required reviewers" row of docs/agents/factory-implementation.md "Ruleset" lists `/docs/` with `!/docs/operations/`). None matches rows H1 to H4 of docs/agents/factory-merge-autonomy.md "Merge autonomy".
- Item 8 may hold. The amendment of section 3B adds a second way to meet the publication gate of step 3. It keeps the gate's test, `prove` reporting `equivalent`, but it changes what closes a lost identity. Decision 7862099542 calls this "a documented gate rule". This plan therefore treats itself as reserved to Hari, and its handoff asks Hari to approve it. The control session may judge item 8 otherwise; that is its call under that section.
- Items 1, 3 to 7 and 9 do not hold: `ready-for-agent` is applied on the parent (above); no pull request is labelled `verdict`; the plan names runs of `verifier-c5-mutation.yml` only, which reaches no Azure resource and uses no environment (decision 7851359774, "It uses no Azure resource and no environment"); it is no model evaluation; this is revision 1; no decision reserves the plans of #922 to Hari; no file under `/scenarios/` changes.

The pull request touches `Parchwell.Verifier*/`, a "Required reviewers" pattern, so Hari's approving review is required before it can merge (docs/agents/merge-procedure.md "Merge rule").

## 1a. Plan template

```
Item: K02, the mutation-gate step before its publication (no scenario change)
Hypothesis: not applicable; no scenario hypothesis changes
Decision rules: not applicable
Configurations: none
Fault injected: none
Measures: none for the scenario; the mutation evidence is section 6 and the deferred work of section 13
Repeats: not applicable
Repeat timeline: not applicable (no configuration, kill sequence, load duration or member window changes)
Harness changes needed: none
Enforced checks: none added or changed in code; section 3B changes the text of the publication rule in docs/operations/verifier-mutation.md, which the control session applies
Expected outcome file: none changes
```

## 2. Scope

One pull request, `b10-sweep-kill`, on a branch `claude/922-b10-sweep-kill` (CLAUDE.md "Identity").

Files allowed to change:
1. `tests/Parchwell.Verifier.Tests/Host/B10SweepHandlerTests.cs`: one new test method, section 3A. Nothing else in the file changes: no existing test method, data row, assertion, helper or member of `PhaseFixture`.
2. `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`: only what `c5_runtime.py renew` writes, with the basis of section 3C.
3. `docs/operations/verifier-mutation.md`: step 3 of "Full-suite check before publication" (line 841 at the base commit), replaced by the text of section 3B, and nothing else.

Paths that must not change: everything under `src/`; `tests/Parchwell.Verifier.Tests/Component/` (the excluded capacity test stays as it is, decision 7862099542 point 2); `tests/Parchwell.Verifier.Tests/Mutation/c5-fast-suite-excluded.json` (point 2); every other file under `tests/Parchwell.Verifier.Tests/Mutation/`, including `test_c5_equivalence.py`, `c5_equivalence.py`, `c5_runtime.py`, `c5_workflow.py` and `stryker-c5-config.json`; `tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj`; `.github/workflows/`; `scripts/`; `results/`; `scenarios/`; `docs/agents/`; `AGENTS.md`; `CLAUDE.md`.

Size estimate (AGENTS.md hard safety rule 11; estimate made on 2026-12-19 from the local prototype of section 6): 3 files, about 40 changed lines (17 added in the test file, about 20 in the qualification file, 1 replaced line in the runbook).

## 3. External contracts

### 3A. The new test

- Class and file: `Parchwell.Verifier.Tests.Host.B10SweepHandlerTests`, in `tests/Parchwell.Verifier.Tests/Host/B10SweepHandlerTests.cs`. That file is in the fast suite: the mutation-only build removes `Component/**/*.cs`, `Support/ComponentEvidenceBuilder.cs`, `Host/VerifyRunHandlerTests.cs`, `Host/VerifierHostTests.cs`, `Host/B10AbruptRejectionTests.cs` and `ProbeGate/ProbeGateHostTests.cs` (`LEGACY_REMOVE` and `REMOVE`, `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` lines 395 and 396), and not this file.
- Method name: `Given_EmptyOriginalWindow_When_Swept_Then_RepeatClassifiesFromLateWindow`. A `[Fact]`, not under `Component/`.
- The case it covers (decision 7862099542 point 1): repeat 3 of an otherwise default C0 phase has an empty original window. Its result's `end_line` equals its `start_line`, so the window `[start_line, end_line)` holds no record, and the repeat's own record (offset 2) lies in its late window `[end_line, sweep high)`.
- Inputs: `PhaseFixture.Create()` with its defaults (phase `C0`, one record per repeat, 15 records read by the default sweep); then, through the existing helpers and nothing new, `fixture.Change(PhasePaths.Result(fixture.Options.RunId!,"C0",3), r => r["end_line"] = r["start_line"]!.DeepClone())` and `fixture.BindResult(3)`; then `fixture.Run(TestContext.Current.CancellationToken)`.
- Expected values, all literal:
  - `Run` returns `0`.
  - `fixture.Finalization().ScanComplete` is `true`.
  - Every one of the 5 repeats, repeat 3 included: `ClassificationFinal` `true`; `Status` `VerifierResultStatus.CompleteValid`; `Reasons` empty; `Counts` `new OutcomeCounts(1,0,0,0,0,0)`.
  - `fixture.RecordsRead` `15`.
  - `fixture.Assignments` `8` (the default phase assigns 9, `Given_FiveEligibleRepeats_When_Swept_Then_ImmutableResultsReceiveFinalCountsAfterCleanup` line 44 at the base commit; with the empty window the prototype observed 8, section 6; why `WindowConsumer.Drain` makes no assignment for an empty window was not read, so the value rests on the prototype).
- Why it kills the identity. At `B10SweepHandler.cs` line 75 the handler marks a repeat `Invalid` with reason `b10_original_owner_invalid` when `original.Any(...)` finds a record with a missing, malformed or foreign instance. `Any` of an empty sequence is `false`, so the unmutated handler goes on to classify repeat 3. The mutant `original.All(...)` is `true` for an empty sequence, so the mutant marks repeat 3 `Invalid`, with `Counts` null, and `Run` returns `1`. Shown by the local prototype of section 6: the unmutated build gives the expected values above, and the same test against a build with line 75 changed to `original.All(` fails, with repeat 3 `Invalid`, reasons `[b10_original_owner_invalid]`, and exit `1`. That is also why the excluded capacity test killed it: with `fullPhaseVolume: true` every repeat's original window is empty (`int count=fullPhaseVolume?0:...`, `B10SweepHandlerTests.cs` line 363 at the base commit).
- Why a mixed window was not chosen. A window with one valid and one foreign record makes `Any` true and `All` false. The mutant then reaches `B10LateWriteChecks.Classify`, which returns `Invalid("b10_original_owner_invalid")` for the same foreign record (`src/Parchwell.Verifier/VerifyRun/Judgement/B10LateWriteChecks.cs` line 56). For an eligible repeat the status, reason, `Final` and null `Counts` are then the same as the original's, so that case would not kill the mutant (inference from the source; not run).

### 3B. Runbook step 3

In docs/operations/verifier-mutation.md "Full-suite check before publication", step 3 (line 841 at the base commit) reads:

> 3. When `prove` reports `not_equivalent`, every excluded method in a lost entry's `killed_by` returns to the mutation suite, before the publication. A pull request moves it out of `Component/MutationExcluded/` and removes it from the list, and that pull request merges before the publication's acceptance run, so the publication's acceptance campaign runs with the returned methods. It is a protected change, so Hari merges it.

It becomes exactly this one line:

> 3. When `prove` reports `not_equivalent`, each lost identity is closed before the publication, in one of two ways. Either every excluded method in its `killed_by` returns to the mutation suite: a pull request moves the method out of `Component/MutationExcluded/` and removes it from the list. Or a pull request adds a test that the fast suite runs, outside `Component/MutationExcluded/`, and that kills the identity. That pull request merges before the publication's acceptance run, so the publication's acceptance campaign runs with it. Either way, the publication needs `prove` to report `equivalent` on a later complete full-suite campaign under steps 1 and 2, with the list as it then stands. The pull request is a protected change, so Hari merges it.

Steps 1, 2 and 4 to 7 and the rest of the section do not change. This text is the rule's one statement; no other file restates step 3 (`git grep` of "Full-suite check before publication" and of "returns to the mutation suite" over `docs`, `.claude`, `.agents`, `AGENTS.md`, `CLAUDE.md`, `scripts` and `tests` at the base commit finds only this section).

### 3C. Runtime qualification

`tests/Parchwell.Verifier.Tests/Host/B10SweepHandlerTests.cs` is a shared mutation input with a recorded hash (`c5-runtime-qualification.json` line 301 at the base commit), so the new test makes `c5_runtime.py check` report `rejected` with `stale_inputs` and `unaccounted_inputs` until the qualification is renewed (shown by the prototype, section 6). No target source changes, so `renew` applies (docs/operations/verifier-mutation.md "Runtime qualification diagnostics", the two `renew` paragraphs). After the cold review clears the change, the implementer runs, on the committed head:

```
python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renew --head HEAD_SHA --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --basis "Issue 922 (items/922/plan-b10-sweep-kill.md, decision 7862099542): one fast test, Host.B10SweepHandlerTests.Given_EmptyOriginalWindow_When_Swept_Then_RepeatClassifiesFromLateWindow, added to a shared test file; no target source changes. Measured locally on 2026-12-19 at 0.085 s and 0.084 s per run (Release, mutation-only build, two runs), against 0.081 s to 0.097 s for the existing B10 sweep cases; its added shard time is not measured. The next fast run on main measures it."
```

and commits only what it writes. The basis is that text exactly.

## 4. Requirements

- R1. WHEN the pull request is built, THEN `B10SweepHandlerTests` has the method of 3A with exactly its inputs and its literal expected values, and the mutation-only Verifier test build lists the method (it is outside every `REMOVE` pattern).
- R2. WHEN the test runs against the base commit's `B10SweepHandler.cs`, THEN it passes. WHEN it runs against a copy whose line 75 has `original.All(` in place of `original.Any(`, THEN it fails, and no other test of `B10SweepHandlerTests` changes outcome (prototype result, section 6).
- R3. WHEN the pull request is built, THEN `Component/MutationExcluded/B10SweepHandlerTests.cs` and `c5-fast-suite-excluded.json` are byte-identical to the base commit (`git diff --quiet origin/main...HEAD -- <both paths>` exits 0).
- R4. WHEN `renew` runs as 3C sets, THEN it reports `"renewed": ["tests/Parchwell.Verifier.Tests/Host/B10SweepHandlerTests.cs"]` and nothing else, and `check --base <merge base> --head HEAD` then reports `qualified`. WHEN `renew` reports any other path, or `check` reports anything but `qualified`, THEN the implementer stops (section 14).
- R5. WHEN the pull request is built, THEN step 3 of docs/operations/verifier-mutation.md "Full-suite check before publication" is exactly the line of 3B, and every other line of that file is byte-identical to the base commit.
- R6. WHEN the required `.NET verification` check runs on the pull request, THEN it passes; its G2 and G3 steps report `PASS` (gate route lines `G2 REPORT PASS` and `G3 REPORT PASS`), because the change deletes no test, case or assertion and touches none of the three G3 data files except the qualification file, whose `budget_seconds` does not change.
- R7. The pull request changes only the three files of section 2.

## 5. Invariants and safety rules

- No expected outcome, verdict, `results/` file, scenario or workflow changes (AGENTS.md GOVERNANCE "Verdict integrity"; hard safety rule 8).
- No test is deleted, skipped or loosened, and no fixture helper changes (docs/agents/factory-merge-autonomy.md G2). The plan adds no check and tightens none, so the standing fixture rule of the `plan-pr` skill's plan rule 2 has nothing to act on: no existing fixture can be rejected by this change.
- The exclusion list keeps its 12 methods (decision 7862099542 point 2), so G3's `excluded_entry_removed` rule is not engaged.
- No Azure resource, environment or secret is used by any step of this plan.
- The publication gate keeps its test: `prove` reporting `equivalent` on a complete full-suite campaign (3B; decision 7862099542 point 3).

## 6. Test map and prototype evidence

Prototype (planning session, 2026-12-19, local container, idle, `dotnet` SDK 10.0.402 of `global.json`): the test of 3A added to `B10SweepHandlerTests.cs` at the base commit, Release build with `-p:ParchwellVerifierMutationOnly=true -p:RestoreLockedMode=true`, run with `dotnet tests/Parchwell.Verifier.Tests/bin/Release/net10.0/Parchwell.Verifier.Tests.dll -class Parchwell.Verifier.Tests.Host.B10SweepHandlerTests -xml <file>`. Results:
- Unmutated, two runs: 67 of 67 passed; the new test took 0.085 s and 0.084 s.
- With line 75 changed to `original.All(` (local copy only, reverted): exit 1; exactly one failure, the new test; before the assertions were written, a diagnostic print of the same case showed exit `1`, `ScanComplete` true, repeat 3 `ClassificationFinal` false, `Status` `Invalid`, `Counts` null, reasons `[b10_original_owner_invalid]`, and repeats 1, 2, 4 and 5 unchanged.
- Gates on the prototype commit, against base `0914badad1386ef56d43eb99c65509a254f75e55`: `scripts/check-verifier-tests.py` `0 findings` (exit 0); `scripts/mutation-gate-inputs.py check` `pass` (exit 0); `c5_runtime.py check` `rejected` with `stale_inputs` and `unaccounted_inputs` before `renew`; `renew` (with a placeholder basis) reported `renewed` exactly `tests/Parchwell.Verifier.Tests/Host/B10SweepHandlerTests.cs`; `check` then reported `qualified` with no reasons.
- `python3 scripts/run-mutation-tests.py --start-dir tests/Parchwell.Verifier.Tests/Mutation --pattern 'test_c5_*.py'` on the renewed prototype commit (`5ab1403f8e491d0bce39e9e485b9134e9f128b74`, a local commit on the base, not pushed; full-history checkout): `PASS 694 tests in 91 classes`, exit 0.

Test map:
- T1 (R1, R2). The method of 3A, run in the hosted `.NET verification` check, whose `.NET tests` and "Mutation-only Verifier tests" stages run it (docs/agents/pull-requests.md "Verification gates" step 3; `scripts/verify-dotnet.sh` `mutation_only_test`). Boundary: an original window of zero records, the one case where `Any` and `All` differ on every predicate.
- T2 (R2, mutant). Acceptance command A2: the mutant applied by hand in a scratch worktree, the class run, exactly the new test failing.
- T3 (R3). A3's `git diff --quiet`.
- T4 (R4). A1's `renew` output and `check` output.
- T5 (R5). A5: `grep -c -F` of the 3B line in the file gives `1`, and `git diff origin/main...HEAD -- docs/operations/verifier-mutation.md` shows exactly one removed line (the old step 3) and one added line (the new one).
- T6 (R6). The G2 and G3 lines in the `.NET verification` log of the final head.
- T7 (R7). `git diff --name-only origin/main...HEAD` lists exactly the three files.
- Unchanged and still passing: `test_c5_equivalence.CommittedListTests.test_excluded_list_is_committed_form` (the list does not change).

## 7. Deployment assumptions

- D1. In a full-suite campaign, Stryker records in a Killed row's `killedBy` every covering test that fails, not only the first, so the new fast test will appear in identity 19979's `killedBy` next to the excluded capacity test, and `prove` will no longer count it as lost. Evidence (read, section 12): the `b10-sweep` shard report of run 50373527183 (artifact `c5-mutation-50373527183-1-b10-sweep`, `stryker/reports/mutation-report.json`) has 251 Killed rows, of which 197 list 5 or more killing tests and 172 list both an excluded and a fast-suite killer; identity 19979 lists 2 killing test ids, both of the excluded capacity method, and 59 covering tests. How taken: a recorded hosted campaign, complete, under its normal concurrent shard load. The source of Stryker does not settle this here and was not read; decision 7862099542 states the same inference ("This is an inference from the reports; it has not been run") and chose this route on it. The full-suite campaign of section 13 DW2 tests it: if identity 19979 is still lost, step 3 applies again.
- D2. The added shard time is small. Evidence: local runs of 0.085 s and 0.084 s for the test (section 6), and the existing B10 sweep cases of the same fixture took 0.081 s to 0.097 s in the same runs. How taken: a fresh process per run, idle container, not hosted. Not measured in a hosted shard; DW1 measures it. Inference, not measured: even if the test ran once for each of the 378 tested mutant rows of the `b10-sweep` shard in run 50373527183, that is about 32 s at 0.085 s each (computed by script on 2026-12-19), against the shard's 2460 s in fast run 50183669448.

## 8. Acceptance commands

- A1. On the committed head after `renew`: `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`. Evidence: `"status": "qualified"`, and the `renew` output of R4.
- A2. Mutant kill, in a scratch worktree outside the repository at the pull request head: change `if(original.Any(` to `if(original.All(` on line 75 of `src/Parchwell.Verifier/VerifyRun/B10SweepHandler.cs`, build the Verifier test project in Release with `-p:ParchwellVerifierMutationOnly=true -p:RestoreLockedMode=true`, run `dotnet <test dll> -class Parchwell.Verifier.Tests.Host.B10SweepHandlerTests`. Evidence: exactly one failing test, the new one. Then discard the worktree; the `src/` change is never committed. Record the command and outcome in the pull request (docs/agents/pull-requests.md rule 8, second paragraph).
- A3. `git diff --quiet origin/main...HEAD -- tests/Parchwell.Verifier.Tests/Component/MutationExcluded/B10SweepHandlerTests.cs tests/Parchwell.Verifier.Tests/Mutation/c5-fast-suite-excluded.json`. Evidence: exit 0.
- A4. `python3 scripts/run-mutation-tests.py --start-dir tests/Parchwell.Verifier.Tests/Mutation --pattern 'test_c5_*.py'` on a clean full-history checkout of the head. Evidence: every test passes. The hosted "Qualify verifier mutation runtime" step runs the same command (`.github/workflows/dotnet-verification.yml` line 228 at the base commit), so the hosted run is the gate and the local run is the focused check.
- A5. `grep -c -F` with the full 3B line on `docs/operations/verifier-mutation.md`. Evidence: `1`. And the diff of T5.
- A6. Focused tests (docs/agents/pull-requests.md "Verification gates" step 1): `./scripts/verify-dotnet.sh --project Parchwell.Verifier.Tests`, a partial run. Evidence: pass.
- A7. `npm run check:docs` (docs/agents/pull-requests.md rule 8). Evidence: no new warning in the changed files, or each explained.
- A8. Hosted `.NET verification` on the final head. Evidence: success, with `G2 REPORT PASS` and `G3 REPORT PASS`.

## 9. Sources

No Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour is relied on (plan rule 1 has nothing to verify). Stryker's recording of killing tests is D1, shown only by recorded reports. Repository sources, all at the base commit `0914badad1386ef56d43eb99c65509a254f75e55`:
- `src/Parchwell.Verifier/VerifyRun/B10SweepHandler.cs` lines 66 to 94 (the sweep loop and the line 75 check) and 96 to 107 (`Drain`).
- `src/Parchwell.Verifier/VerifyRun/Judgement/B10LateWriteChecks.cs` lines 32 to 78 (`Classify` and `Invalid`).
- `tests/Parchwell.Verifier.Tests/Host/B10SweepHandlerTests.cs` lines 23 to 57 (the five-repeat test, `Assignments` 9 at line 44), 335 to 442 (`PhaseFixture.Create`, `count` at line 363) and 444 to 455 (`Run`, `Finalization`, `Change`, `BindResult`).
- `tests/Parchwell.Verifier.Tests/Component/MutationExcluded/B10SweepHandlerTests.cs` (the excluded capacity test, unchanged).
- `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` lines 386 to 396 (`NON_RENEWABLE`, `LEGACY_REMOVE`, `REMOVE`); `c5-runtime-qualification.json` line 301; `c5_equivalence.py` lines 29 to 45 (`read_excluded`); `test_c5_equivalence.py` lines 385 to 391.
- `scripts/check-verifier-tests.py` (G2) and `scripts/mutation-gate-inputs.py` (G3, rules R8 and R9); `scripts/gate-route.py` docstring (report mode on `pull_request`).
- `.github/workflows/dotnet-verification.yml` lines 205 to 233 (G3 step and the qualification step).
- docs/operations/verifier-mutation.md "Runtime qualification diagnostics" (the `renew` paragraphs), "Issue 602 fast-suite equivalence check" (what `prove` shows), "Full-suite check before publication".
- docs/agents/factory-scenarios.md "Evidence pack", line 20 (mutation acceptance tiers).
- Workflow records read through the GitHub REST API on 2026-12-19: section 12.

## 10. Plan-check answers

(a) Effort that scales with a number unknown at planning time. A2 is one local build and one class run. `renew` is one command. The post-merge runs are capped in section 13: one fast run and one full-suite campaign. Nothing else scales.

(b) Stricter than the parent. Decision 7862099542 asks for a test that kills the identity. This plan also pins the case's literal expected values and requires A2's hand-applied mutant check before the pull request opens, so the kill is shown before merge and not only by the full-suite campaign after it. It reads no other source than the decision allows.

(c) Dependencies neither on `main` nor in the pull request: D1 (Stryker's `killedBy` recording, shown by recorded reports) and D2 (hosted shard time, estimated). Both are checked by the post-merge runs of section 13.

(d) Routes, at `0914badad1386ef56d43eb99c65509a254f75e55`:
- `.NET verification` (`.github/workflows/dotnet-verification.yml`). Its G2 step runs `scripts/check-verifier-tests.py` through `scripts/gate-route.py`: the prototype reports `0 findings` for an added test method (section 6). Its G3 step (lines 207 to 212) runs `scripts/mutation-gate-inputs.py`: the prototype reports `pass`; rule R8 compares only `budget_seconds` of the qualification file, which `renew` does not change. Its qualification step (lines 219 to 233) runs `test_c5_*.py` (A4) and `c5_runtime.py check --base`: the prototype reports `qualified` after `renew` (3C). Its `.NET tests`, mutation-only and full-suite stages build and run the test (`scripts/verify-dotnet.sh` `mutation_only_build`, `mutation_only_test`, `full_suite_build`, `full_suite_test`); the prototype built and passed it in the mutation-only configuration. The `Codex review gate` is a judgement, not a route.
- Merge: the "Required reviewers" rule holds the merge until Hari approves the head (docs/agents/factory-implementation.md "Ruleset"; docs/agents/merge-procedure.md "Merge rule").
- Mutation acceptance on `main` (docs/agents/factory-scenarios.md line 20): the pull request changes a shared `.cs` test source, which line 20 lets a scoped run accept, and the qualification file. A full `verifier-c5-mutation.yml` fast run covers it in either case, and the K02 publication needs that full fast run anyway (decision 7862099542, follow-up runs). DW1.
- The full-suite check (docs/operations/verifier-mutation.md "Full-suite check before publication" steps 1 and 2, as amended by 3B): `c5_equivalence.py prove` with the unchanged 12-method list must report `equivalent`. Its failure names that could stop it are unchanged by this plan: `unmatched_excluded` needs each of the 12 keys to match a test name in some report, and all 12 still run in a full-suite campaign because none moves. DW2, with D1.
- Later step: the K02 verdict pull request, which waits for DW2 (decision 7862099542). Not a route this pull request must pass.

(e) Inputs of each check the plan defines. The plan adds or changes no validator, predicate, shape check or gate in code or configuration. The amended step 3 (3B) is rule text that the control session applies. Its inputs: the lost identities and their `killed_by` come from `prove`'s output on the campaign's own reports; the excluded list is the committed file; what closes an identity is judged by a later `prove` on a later campaign, not by the pull request that claims to close it. So no input of the closure is taken from the data it judges: a pull request whose test does not kill the identity still fails the later `prove`.

## 11. Open questions for Hari

None.

## 12. Live facts and reads

Each read below was made on 2026-12-19 through the GitHub REST API (`gh api`) or git, by the planning session.
- Run 50373527183 (`repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/50373527183`): `C5 verifier mutation`, `workflow_dispatch`, head `05cca2dd74dcaf2553fcff49819e0a5553e1059e`, `completed`, `success`, created 2026-12-18T19:38:46Z. Artifact `c5-mutation-50373527183-1-b10-sweep` (id 17269588098, 3814564 bytes) downloaded and its `stryker/reports/mutation-report.json` read by script for D1. Jobs (`.../runs/50373527183/jobs?per_page=100&page=1` and `page=2`): the `b10-sweep` shard job took 6957 s.
- Run 50183669448: `C5 verifier mutation`, head `d1aca798fbe7aa2736add94d1696f3095f9e6694`, `completed`, `success`, created 2026-12-17T23:30:35Z, the K02 fast acceptance run. Jobs, both pages: the `b10-sweep` shard job took 2460 s; the slowest shard took 4255 s.
- Run 50451676229: `C5 verifier mutation`, head `0914bada`, `in_progress` at the time of the read (created 2026-12-19T05:58:24Z). Not dispatched by this session; not used by this plan.
- Issue #911 events, page 1: `labeled` `ready-for-agent` by `haripraghash` at 2026-12-13T21:26:06Z, no `unlabeled` event.
- Authority: `python3 scripts/issue-context.py catchup --issue 922 --role planning` (exit 0, complete) and `python3 scripts/decision-log.py --issue 922 --issue 911` (exit 0); decision 7862099542 read directly after the control session's message of 2026-12-19, before this revision was written.

## 13. Deferred work

Each item is execution permitted only after the merge, at the stage named. None is optional preparation that could be done before merge: the runs must test `main` with the merged test (AGENTS.md hard safety rule 8 allows dispatch only on `main`).

- DW1. Fast acceptance run. Responsible: the control session of #922. Stage: after `b10-sweep-kill` merges. Action: one `verifier-c5-mutation.yml` dispatch on `main` with `suite: fast` (docs/operations/verifier-mutation.md "Full-suite check before publication" step 5). Cap: 1 run. On the verdict path: yes; it is the K02 publication's acceptance campaign and this pull request's mutation acceptance (docs/agents/factory-scenarios.md line 20). Completion evidence: `summary.json` with `measurement_complete` true and `break_passed` true, naming a `main` commit whose history includes the merge; the `b10-sweep` shard's job time, recorded for D2. Exhaustion action: a failed or incomplete run blocks the publication; the control session records it on #922, opens a fix issue as line 20 requires, and hands off to Hari, who decides whether another dispatch runs. Gate it blocks: DW2 and the K02 verdict pull request.
- DW2. Full-suite check. Responsible: the control session of #922. Stage: after DW1 completes and passes, while no other campaign of the workflow runs. Action: one `verifier-c5-mutation.yml` dispatch with `suite: full` on DW1's commit, then the completeness check and `prove` with the committed 12-method list (steps 1 and 2). Cap: 1 run. If `main` has moved past DW1's commit when the control session is ready to dispatch, it does not dispatch; it reports to Hari on #922, as it did before decision 7851359774. Completion evidence: the five completeness values and `prove` output with `status` `equivalent`, recorded on #922 (step 2); for D1, identity 19979's Killed rows list the new test in `killed_by`. Exhaustion action: `not_equivalent` brings step 3 (as amended) back, with a report to Hari; an incomplete check follows step 4. Gate it blocks: the K02 verdict pull request (decision 7862099542).

## 14. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope of this plan. In particular it stops when: the test of 3A does not give exactly its literal expected values on the unmutated head; A2 shows the test passing with the mutant, or another test of the class changing outcome; `renew` reports any path besides `tests/Parchwell.Verifier.Tests/Host/B10SweepHandlerTests.cs`, or `check` reports anything but `qualified` (R4); or the change needs any file outside section 2, a fixture helper change, or any change to the excluded test or the exclusion list.

## Reading list

```reading-list
base 0914badad1386ef56d43eb99c65509a254f75e55
change tests/Parchwell.Verifier.Tests/Host/B10SweepHandlerTests.cs
change tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
change docs/operations/verifier-mutation.md
section docs/operations/verifier-mutation.md heading Full-suite check before publication
section docs/operations/verifier-mutation.md heading Issue 602 fast-suite equivalence check
section docs/operations/verifier-mutation.md heading Runtime qualification diagnostics
section src/Parchwell.Verifier/VerifyRun/B10SweepHandler.cs lines 63-107
section src/Parchwell.Verifier/VerifyRun/Judgement/B10LateWriteChecks.cs lines 32-78
section tests/Parchwell.Verifier.Tests/Host/B10SweepHandlerTests.cs lines 23-57
section tests/Parchwell.Verifier.Tests/Host/B10SweepHandlerTests.cs lines 335-470
section tests/Parchwell.Verifier.Tests/Component/MutationExcluded/B10SweepHandlerTests.cs lines 1-82
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 386-396
section tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json lines 299-303
section tests/Parchwell.Verifier.Tests/Mutation/c5_equivalence.py lines 29-45
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_equivalence.py lines 385-391
section tests/Parchwell.Verifier.Tests/Mutation/c5-fast-suite-excluded.json lines 1-14
section .github/workflows/dotnet-verification.yml lines 205-233
section scripts/mutation-gate-inputs.py lines 1-75
section scripts/gate-route.py lines 1-45
section scripts/check-verifier-tests.py lines 1-22
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-merge-autonomy.md heading Merge autonomy
section docs/agents/factory-implementation.md heading Ruleset
section docs/agents/merge-procedure.md heading Merge rule
section docs/agents/pull-requests.md heading Verification gates
section docs/agents/factory.md heading Item lifecycle
section scripts/verify-dotnet.sh lines 470-519
section global.json lines 1-10
```
