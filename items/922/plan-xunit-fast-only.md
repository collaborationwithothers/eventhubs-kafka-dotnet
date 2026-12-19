Revision: 1

# xunit-fast-only: keep `xunit.runner.json` out of the full-suite mutation build

This plan covers one pull request, `xunit-fast-only`. It conditions the `xunit.runner.json` item of the Verifier test project so that only the fast mutation build copies it, and the full-suite build returns to the test platform's default theory discovery. It makes the runtime checker accept that one condition, renews the runtime qualification, and states the change in the runbook; the K02 publication then needs one fast acceptance run and one complete full-suite campaign with `prove` reporting `equivalent`.

## 1. Goal and authority

Goal. Remove the full-suite slowdown that [control action 7870045935](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7870045935) reports, so that a full-suite campaign can complete within the 16200 s shard cap (`tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py` line 667) and the K02 publication's full-suite check under docs/operations/verifier-mutation.md "Full-suite check before publication" can pass.

Authority, in creation order (docs/agents/factory.md "Item lifecycle" step 3):
- The issue body of #922 (split entry 2 of #911; `ready-for-agent` on #911 by `haripraghash` at 2026-12-13T21:26:06Z, as [decision 7747858892](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7747858892) entry 7 records).
- [Approval 7862640420](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7862640420) of the b10-sweep-kill plan: its DW2 is one full-suite campaign on the acceptance commit, then `prove` with the committed 12-method list, which must report `equivalent` before the K02 verdict pull request.
- [Decision 7865991281](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7865991281): DW2 runs on `main` commit `eb0e623cf33d4f8c08300b5214bef29829c83d84`.
- [Decision 7867934256](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7867934256): one re-run of failed jobs of run 50480622004, only for the lost shard.
- [Control action 7870045935](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7870045935) (evidence, not authority): run 50480622004 failed; two shards hit the time cap; the control session did not re-run.
- [Decision 7870457037](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7870457037): the scope of this plan. Point 1: line 22 of `tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj` gains `Condition="'$(ParchwellVerifierMutationFullSuite)' != 'true'"`; the fast mutation build keeps `"preEnumerateTheories": false`; the full-suite build returns to the default. Point 2: any runtime-qualification update the change needs, and what the change requires in docs/operations/verifier-mutation.md. The effect on shard times is an inference, and the plan states how it is tested. Follow-up runs: one full `verifier-c5-mutation.yml` run with `suite: fast` on `main`, then one full-suite campaign and `prove` on that commit. Hari merges.

No `## Decision` or `## Approval` on #922 or #911 after 7870457037 changes this scope (catch-up and refresh, section 12). [Control action 7870459747](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7870459747) started this planning session.

How this plan reads decision point 2. Point 2 names "`c5_runtime.py` `renew` or `check`". The prototype of section 6 shows that `check` rejects the point 1 change with `invalid_input` until `project_closure` in `c5_runtime.py` accepts the new attribute. This plan treats that code change as the runtime-qualification update the change needs. Section 3B pins it; the plan-check and Hari's approval decide whether that reading holds.

Approval route. Reserved items of docs/agents/factory-control.md "Plan approval", as this plan reads them:
- Item 2 does not hold. `tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj` is protected (`*.csproj`, row "Required reviewers" of docs/agents/factory-implementation.md "Ruleset") and matches A1 (`*.csproj`). `c5_runtime.py`, `test_c5_runtime.py` and `c5-runtime-qualification.json` match A2 (`/tests/Parchwell.Verifier.Tests/Mutation/`). `docs/operations/verifier-mutation.md` is not protected (`!/docs/operations/`). None matches rows H1 to H4 of docs/agents/factory-merge-autonomy.md "Merge autonomy".
- Item 8 may hold. Section 3B widens the set of project-file forms that `project_closure` accepts, which is a check that a file on `main` sets. It accepts one more exact form and rejects every other, but this plan does not judge whether that counts as relaxing a check. It treats itself as reserved to Hari.
- Section 11 holds open questions, so condition 2 of that section fails too. The handoff asks Hari to approve.
- Items 1, 3 to 7 and 9 do not hold: `ready-for-agent` is on the parent; no pull request is labelled `verdict`; the plan names runs of `verifier-c5-mutation.yml` only, which uses no Azure resource and no environment ([decision 7851359774](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7851359774)); it is no model evaluation; this is revision 1; no decision reserves the plans of #922 to Hari; no file under `/scenarios/` changes.

The pull request touches `*.csproj`, a "Required reviewers" pattern, so Hari's approving review of the head is required before it can merge (docs/agents/merge-procedure.md "Merge rule").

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
Enforced checks: one changed: `project_closure` in c5_runtime.py accepts the xunit.runner.json item with no Condition or with exactly the 3A condition, and rejects every other item form (3B)
Expected outcome file: none changes
```

## 2. Scope

One pull request, `xunit-fast-only`, on a branch `claude/922-xunit-fast-only` (CLAUDE.md "Identity").

Files allowed to change:
1. `tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj`: line 22 only, as 3A sets.
2. `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py`: one new module constant and the `xunit.runner.json` branch of `project_closure` (lines 747 to 754 at the base commit), as 3B sets. Nothing else.
3. `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py`: in `FullSuiteQualificationTests`, the fixture literals of `test_xunit_runner_config_invalid_variants_are_rejected` as 3C sets, and two new test methods. Nothing else.
4. `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`: only what `c5_runtime.py renew` writes, with the basis of 3D.
5. `docs/operations/verifier-mutation.md`: the paragraph at line 46 at the base commit, replaced by the text of 3E, and nothing else.

Paths that must not change: `tests/Parchwell.Verifier.Tests/xunit.runner.json`; everything under `src/`; every other file under `tests/`, including `c5_scoped.py`, `c5_workflow.py`, `c5_equivalence.py`, `stryker-c5-config.json` and `c5-fast-suite-excluded.json`; `.github/workflows/`; `scripts/`; `results/`; `scenarios/`; `docs/agents/`; `AGENTS.md`; `CLAUDE.md`.

Size estimate (AGENTS.md hard safety rule 11; estimate made on 2026-12-19 from the local prototype of section 6, whose diff was 4 files, 42 insertions and 18 deletions before the runbook line): 5 files, about 65 changed lines.

## 3. External contracts

### 3A. The project-file item

Line 22 of `tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj`, inside the `ItemGroup` whose `Condition` is `'$(ParchwellVerifierMutationOnly)' == 'true'`, becomes exactly (four leading spaces):

```
    <None Include="xunit.runner.json" CopyToOutputDirectory="PreserveNewest" Condition="'$(ParchwellVerifierMutationFullSuite)' != 'true'" />
```

The attribute order is pinned because the tests of 3C match the line's bytes. Every other line of the file is byte-identical to the base commit.

Effect, shown by the prototype (section 6): a Release build with `-p:ParchwellVerifierMutationOnly=true` puts `xunit.runner.json` in the output directory; the same build with `-p:ParchwellVerifierMutationFullSuite=true` added does not, and a full-suite build into an output directory that a fast build had filled removes it. The C5 runner passes the same two names as environment variables (`c5_workflow.py` lines 150 to 158, `SUITES`), which MSBuild reads as properties; the existing full-suite `Compile Include` item (csproj line 24) depends on the same property and the same route.

### 3B. The runtime checker

In `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py`:
- A new module constant `XUNIT_RUNNER_CONDITION = "'$(ParchwellVerifierMutationFullSuite)' != 'true'"`.
- In `project_closure`, the `xunit.runner.json` branch accepts a `None` element of the Verifier test project when all of these hold, and otherwise falls through to the existing `unsupported content inclusion` error, unchanged:
  1. the tag is `None` and `Include` is `xunit.runner.json`;
  2. its attribute names, less `Condition`, are exactly `Include` and `CopyToOutputDirectory`;
  3. it has no `Condition`, or its `Condition` is exactly `XUNIT_RUNNER_CONDITION`;
  4. `CopyToOutputDirectory` is `PreserveNewest`;
  5. its parent's attributes are exactly `{'Condition': "'$(ParchwellVerifierMutationOnly)' == 'true'"}`.

  When it accepts, it adds `tests/Parchwell.Verifier.Tests/xunit.runner.json` to the extra inputs, or raises `missing content` when that path is absent, as today.

Why the form with no `Condition` stays accepted: `input_maps` runs `project_closure` on earlier commits, for example on the pull request base in `check --base` (lines 5320 to 5327 at the base commit) and in the layout scripts under `tests/Parchwell.Verifier.Tests/Mutation/layout/`. Commits `0914bada` to `c35201c2` carry the item without a `Condition`. Rejecting that form would turn those reads into errors. This is an engineering choice of this plan; it is reversible and keeps every other check of the branch.

The prototype's code text (implementer's choice; only the behaviour above is pinned):

```
                      and set(element.attrib) - {'Condition'} == {'Include', 'CopyToOutputDirectory'}
                      and element.get('Condition', XUNIT_RUNNER_CONDITION) == XUNIT_RUNNER_CONDITION
```

### 3C. Tests of the runtime checker

In `FullSuiteQualificationTests` of `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py`. Let `E` be the element text of 3A without the leading spaces and line end.

Fixture changes in `test_xunit_runner_config_invalid_variants_are_rejected`, under the standing fixture rule of section 5, option (a). Each is forced because the test asserts that its `old` bytes occur in the head's project file, and 3A changes those bytes:
- `line` becomes the 3A line with its four leading spaces and `\n`.
- Case `Content tag`: `old` is `E`; `new` is `E` with `<None` replaced by `<Content`.
- Case `extra Link attribute`: `old` is `!= 'true'" />`; `new` is `!= 'true'" Link="xunit.runner.json" />`.
- Cases `wrong parent condition` and `unconditioned ItemGroup`: every occurrence of the old element text, in `old` and in `new`, becomes `E`.
- Cases `wrong Include` and `wrong CopyToOutputDirectory`, the `missing file from names` subtest, the loop and every expected error are unchanged. Every case still expects `ValueError` matching `^unsupported content inclusion$`.

New method `test_xunit_runner_config_other_element_conditions_are_rejected`. For each case it asserts that `old` occurs in the head's project file, then that `closure_with(lambda data: data.replace(old, new, 1))` raises `ValueError` matching `^unsupported content inclusion$`:
- `element condition selects the full suite`: `!= 'true'" />` to `== 'true'" />`.
- `element condition names another property`: `$(ParchwellVerifierMutationFullSuite)' != 'true'` to `$(ParchwellVerifierMutationOnly)' != 'true'`.
- `empty element condition`: ` Condition="'$(ParchwellVerifierMutationFullSuite)' != 'true'"` to ` Condition=""`.

New method `test_xunit_runner_config_without_element_condition_is_accepted`. It asserts that ` Condition="'$(ParchwellVerifierMutationFullSuite)' != 'true'"` occurs in the head's project file; removes it once through `closure_with`; and asserts that the call returns and that its extra inputs contain `tests/Parchwell.Verifier.Tests/xunit.runner.json`.

`test_xunit_runner_config_is_accepted_and_tracked_as_shared_input` is unchanged and must pass on the head.

### 3D. Runtime qualification

The project file is a shared mutation input with a recorded hash, so the change makes `check` report `rejected` with `stale_inputs` and `unaccounted_inputs` once 3B is in place (section 6). No target source changes, so `renew` applies (docs/operations/verifier-mutation.md "Runtime qualification diagnostics", the version 2 `renew` paragraph). After the cold review clears the change, the implementer runs on the committed head:

```
python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renew --head HEAD_SHA --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --basis "Issue 922 (items/922/plan-xunit-fast-only.md, decision 7870457037): the xunit.runner.json item of Parchwell.Verifier.Tests.csproj gains Condition=\"'\$(ParchwellVerifierMutationFullSuite)' != 'true'\". The fast mutation-only build still copies the file and lists the same 2,176 test cases through Microsoft Testing Platform as before the change (local listing, 2026-12-19); only the full-suite build leaves it out. The fast run on main after the merge measures it."
```

and commits only what it writes. The basis is that text exactly; the `$` is escaped for the shell, and the basis written to the file holds `$(ParchwellVerifierMutationFullSuite)`.

### 3E. Runbook paragraph

In docs/operations/verifier-mutation.md, the paragraph at line 46 at the base commit, which starts "To reduce fixed `perTest` coverage-capture overhead", becomes exactly this one line:

> To reduce fixed `perTest` coverage-capture overhead, `tests/Parchwell.Verifier.Tests/xunit.runner.json` sets `preEnumerateTheories: false` and is copied to the test output directory only in the fast mutation build, when `ParchwellVerifierMutationOnly == 'true'` and `ParchwellVerifierMutationFullSuite != 'true'`. Default non-mutation builds, the full-suite build and test discovery do not include that file. Hosted sizing runs recorded in issue 914 [comment 7847902854](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914#issuecomment-7847902854) validated this configuration: run `50338204007` (`S1`, Stryker default concurrency `2`) produced `0` disagreements across `1,013` matched mutant identities, sped up per-test coverage capture by `5.66x` to `9.48x`, reduced `phase-candidate-codec-p2` from `4,029.0 s` to `2,311.6 s`, and emitted `0` relay-ack or `Dubious` warnings. Run `50338209297` (`S2`, concurrency `4`) was rejected after causing `33` spurious `Survived -> Timeout` regressions and slowing `phase-candidate-codec-p2` to `2,864.3 s`, so Stryker's default concurrency of `2` is retained. The full-suite build leaves the file out because, with it, full-suite run `50480622004` hit the 16,200 s shard cap on `consumer-judgement` and `single-action-configuration-p3`, which took 2,300 s and 3,637 s in full-suite run `50373527183` before the file existed ([control action 7870045935](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7870045935); [decision 7870457037](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7870457037)). Without the file, Microsoft Testing Platform discovery, which Stryker's `mtp` test runner uses, lists each theory row as its own test case: 9,335 test cases for the fast mutation-only build against 2,176 with the file (local listing, [plan xunit-fast-only](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/APPROVED_PLAN_COMMIT/items/922/plan-xunit-fast-only.md) section 6). That the slowdown came from the file is an inference; the next complete full-suite campaign measures it.

`APPROVED_PLAN_COMMIT` stands for the full 40-character SHA of the plan commit that Hari's approval names; the implementer writes that SHA in its place. `items/922/` is not on `main`, so a relative link would not resolve. Every other line of the file is byte-identical to the base commit.

## 4. Requirements

- R1. WHEN the pull request is built, THEN line 22 of the project file is exactly the 3A line and every other line is byte-identical to the base commit.
- R2. WHEN the Verifier test project is built in Release with `-p:RestoreLockedMode=true -p:ParchwellVerifierMutationOnly=true`, THEN `xunit.runner.json` is in the output directory. WHEN `-p:ParchwellVerifierMutationFullSuite=true` is added, THEN it is not, including when the output directory held it from a fast build.
- R3. WHEN `project_closure` reads the head, THEN it accepts the 3A item and its extra inputs contain `tests/Parchwell.Verifier.Tests/xunit.runner.json`. WHEN the item has no `Condition`, THEN it accepts likewise. WHEN the item has any other `Condition`, an extra attribute, another tag, another `Include`, another `CopyToOutputDirectory`, or a parent other than the 3B one, THEN it raises `ValueError('unsupported content inclusion')`. WHEN the path is absent from the tree, THEN it raises `ValueError('missing content')`.
- R4. WHEN `renew` runs as 3D sets, THEN it reports `"renewed": ["tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj"]` and nothing else, and `check --base <merge base> --head HEAD` then reports `"status": "qualified"` with no reasons. WHEN `renew` reports any other path, or `check` reports anything but `qualified`, THEN the implementer stops (section 14).
- R5. WHEN `test_c5_*.py` runs through `scripts/run-mutation-tests.py`, THEN every test passes, including the tests of 3C.
- R6. WHEN the pull request is built, THEN the paragraph at line 46 of docs/operations/verifier-mutation.md is exactly the 3E line, with `APPROVED_PLAN_COMMIT` replaced as 3E sets, and every other line is byte-identical to the base commit.
- R7. WHEN the required `.NET verification` check runs on the pull request, THEN it passes. G3 reports `G3 REPORT PASS`. G2 reports one finding, `changed-test-body` on `FullSuiteQualificationTests.test_xunit_runner_config_invalid_variants_are_rejected`, and G4 reports two `unlisted-line` findings for line 22 (the removed and the added line); each routes to Hari (`REPORT ROUTED-TO-HARI`, or `REPORT APPROVED` after his review of the head). WHEN G2 or G4 reports any other finding, THEN the implementer stops (section 14).
- R8. The pull request changes only the five files of section 2.

## 5. Invariants and safety rules

- No expected outcome, verdict, `results/` file, scenario or workflow changes (AGENTS.md GOVERNANCE "Verdict integrity"; hard safety rule 8).
- `xunit.runner.json` keeps its bytes, so the fast mutation build keeps `"preEnumerateTheories": false` (decision 7870457037 point 1).
- The fast-suite exclusion list keeps its 12 methods, and no file under `Component/MutationExcluded/` changes.
- No test is deleted, skipped or loosened. Every case of the changed test still expects the same error.
- Standing fixture rule (plan rule 2). The plan tightens one check (3B rejects every `Condition` but one). When an existing test's fixture is rejected by a check of this plan, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it. The cold review and Codex review check each listed change. The fixture changes this plan foresees are those of 3C, each option (a).
- No Azure resource, environment or secret is used by any step of this plan.

## 6. Test map and prototype evidence

Prototype (planning session, 2026-12-19, local container, idle, `dotnet` SDK 10.0.402 of `global.json`, xunit.v3 4.0.2 of `Directory.Packages.props`). A local branch on base `c35201c293c8612174826a64b8180d02e946ecc4`, not pushed, with commits for 3A, 3B, `renew` with a placeholder basis, and 3C. Results:
- Theory discovery of the fast mutation-only build at the base commit (Release, `--artifacts-path` outside the repository). Through Microsoft Testing Platform (`dotnet test --project <csproj> ... --no-build --list-tests`): 2,176 test cases discovered with `xunit.runner.json` in the output directory, 9,335 with it removed. Through the in-process console runner (`dotnet <dll> -list tests`): 2,178 output lines either way, and 9,337 with `-preEnumerateTheories` or with the file set to `true`. The console runner's help says "enable theory pre-enumeration (disabled by default)", and the xunit 4.0.2 XML doc of `PreEnumerateTheoriesOrDefault` says the default is `false`. So the file changes discovery only through Microsoft Testing Platform. Stryker's config sets `"test-runner": "mtp"` (`stryker-c5-config.json` line 4), so that is the route the campaigns use.
- Build outputs with 3A: fast build, file present (1); full-suite build, file absent (0); full-suite build into the fast build's output directory, file removed (0). Full-suite build listing through Microsoft Testing Platform: 9,358 test cases. Fast build listing after 3A: 2,176, as before.
- `c5_runtime.py check --base c35201c2 --head HEAD` with 3A alone: `rejected`, `invalid_input`. With 3B: `rejected`, `stale_inputs` and `unaccounted_inputs`. `renew`: `renewed` exactly `tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj`; then `check`: `qualified`, no reasons.
- `scripts/run-mutation-tests.py --pattern 'test_c5_*.py'` with 3A, 3B and renew but before 3C: 1 of 91 classes failed, the one test `test_xunit_runner_config_invalid_variants_are_rejected`. With 3C: `--pattern 'test_c5_runtime.py'` passed 403 tests in 52 classes; `FullSuiteQualificationTests` 11 of 11.
- `scripts/check-verifier-tests.py` (G2): 1 finding, `changed-test-body` on that test. `scripts/mutation-gate-inputs.py check --base origin/main --head HEAD` (G3): `pass`. `scripts/build-file-gate.py check` (G4): `unlisted-line` for line 22, findings 2.

Test map:
- T1 (R1). A1's `git diff` of the project file: one removed and one added line, the added line equal to 3A.
- T2 (R2). A2: the two builds and the file check.
- T3 (R3). The two new methods and the changed method of 3C, run in the hosted "Qualify verifier mutation runtime" step (`.github/workflows/dotnet-verification.yml` line 228) and by A4. Boundaries: no `Condition` (accepted), the exact condition (accepted), the inverted operator, another property and an empty value (each rejected).
- T4 (R4). A3's `renew` and `check` output.
- T5 (R5). A4.
- T6 (R6). A5.
- T7 (R7). The G2, G3 and G4 route lines in the `.NET verification` log of the final head.
- T8 (R8). `git diff --name-only origin/main...HEAD` lists exactly the five files.
- Shard-time effect. Not testable before merge without a hosted campaign: DW2 of section 13 measures it, as decision 7870457037 asks. The pre-merge evidence is T2 and the discovery counts above.

## 7. Deployment assumptions

- D1. Stryker's `mtp` test runner, in a hosted shard, discovers theory rows as the local Microsoft Testing Platform listing does: one test case per row without the file, one per theory with it. Evidence: the local listings of section 6 (fresh process per listing, idle container, not hosted); and the hosted records of control action 7870045935, read again for this plan (section 12), where the full-suite shard times rose after #939 added the file. How taken: local, idle; hosted, recorded runs under normal concurrent shard load. Not tested in a hosted shard before merge. DW2 tests it: if the two shards still hit the cap, the slowdown has another cause, and DW2's exhaustion action applies.
- D2. The full-suite slowdown in run 50480622004 came from the file (decision 7870457037 states this as an inference). Evidence: the shard times of section 12. Run 50480622004 differs from run 50373527183 by #939, #940 and #941; #940 adds one fast test to `Host/B10SweepHandlerTests.cs` and #941 changes no verifier or test file (`git diff --name-only 2eaeaf9d eb0e623c`, decision 7865991281). How taken: recorded hosted runs. DW2 tests it.

## 8. Acceptance commands

- A1. `git diff origin/main...HEAD -- tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj`. Evidence: one removed line, one added line equal to 3A.
- A2. Two Release builds of `tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj` with `--artifacts-path <dir outside the repository>`, `-p:RestoreLockedMode=true -p:ParchwellVerifierMutationOnly=true`, the second with `-p:ParchwellVerifierMutationFullSuite=true` into the same artifacts path. After each, `test -f <dir>/bin/Parchwell.Verifier.Tests/release/xunit.runner.json`. Evidence: present after the first, absent after the second. Record the commands and outcome in the pull request (docs/agents/pull-requests.md rule 8, second paragraph).
- A3. On the committed head after `renew`: `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`. Evidence: `"status": "qualified"`, and the `renew` output of R4.
- A4. `python3 scripts/run-mutation-tests.py --start-dir tests/Parchwell.Verifier.Tests/Mutation --pattern 'test_c5_*.py'` on a clean full-history checkout of the head. Evidence: every test passes. The hosted step at `.github/workflows/dotnet-verification.yml` line 228 runs the same command and is the gate; this is the focused check.
- A5. `git diff origin/main...HEAD -- docs/operations/verifier-mutation.md`: one removed line (line 46) and one added line equal to 3E.
- A6. Focused tests (docs/agents/pull-requests.md "Verification gates" step 1): `./scripts/verify-dotnet.sh --project Parchwell.Verifier.Tests`, a partial run. Evidence: pass.
- A7. `npm run check:docs` (docs/agents/pull-requests.md rule 8). Evidence: no new warning in the changed files, or each explained.
- A8. Hosted `.NET verification` on the final head. Evidence: success, with the route lines of R7.

## 9. Sources

No Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour is relied on (plan rule 1 has nothing to verify). The one library behaviour, xunit's theory pre-enumeration default, is taken from the package itself, because xunit.net was not reachable from this session (a fetch of `https://xunit.net/docs/config-xunit-runner-json` on 2026-12-19 failed with `getaddrinfo ENOTFOUND xunit.net`):
- `~/.nuget/packages/xunit.v3.extensibility.core/4.0.2/lib/netstandard2.0/xunit.v3.core.xml`, member `M:Xunit.Sdk.TestFrameworkOptionsReadExtensions.PreEnumerateTheoriesOrDefault`: "If the flag is not present, returns the default value (false)".
- The xunit.v3 4.0.2 in-process runner's `-help`: "-preEnumerateTheories : enable theory pre-enumeration (disabled by default)".
- What Microsoft Testing Platform does without the file is shown only by the local listing of section 6, not by a document. The plan relies on that listing, not on a stated default.

Repository sources, at the base commit `c35201c293c8612174826a64b8180d02e946ecc4`:
- `tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj` lines 20 to 26.
- `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` lines 386 to 396 (`NON_RENEWABLE`, `FULL_SUITE_CONDITION`), 703 to 762 (`project_closure`), 776 to 790 (`input_maps`), 5315 to 5330 (`check` with `--base`).
- `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py` lines 2372 to 2467 (`FullSuiteQualificationTests`, `closure_with`, the two xunit tests).
- `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py` lines 150 to 158 (`OVERRIDES`, `SUITES`) and 666 to 667 (`run_shard`, `timeout` 16200).
- `tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py` lines 32 and 43 to 50 (`EXACT_GUARD_PATHS`: the test project and `xunit.runner.json` each force a full run).
- `tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json` line 4 (`"test-runner": "mtp"`).
- `.github/workflows/dotnet-verification.yml` lines 168 to 182 (G4), 205 to 233 (G3 and the qualification step), 265 (G2).
- `scripts/check-verifier-tests.py`, `scripts/mutation-gate-inputs.py` (R10, `removed_patterns`), `scripts/build-file-gate.py`, `scripts/gate-route.py` docstring.
- docs/operations/verifier-mutation.md line 46, "Runtime qualification diagnostics" (the `renew` paragraphs), "Full-suite check before publication".
- docs/agents/factory-scenarios.md "Evidence pack", line 20 (mutation acceptance tiers).
- Workflow records read through the GitHub REST API on 2026-12-19: section 12.

## 10. Plan-check answers

(a) Effort that scales with a number unknown at planning time. A2 is two builds; A3 one `renew` and one `check`; A4 one test run. The post-merge runs are capped in section 13: one fast run and one full-suite campaign, each with the re-run rule that section 11 Q1 asks Hari to set. Nothing else scales.

(b) Stricter than the parent. Decision 7870457037 asks for the condition and any qualification update. This plan also pins the checker's accepted forms and their tests (3B, 3C), the runbook text (3E) and the build-output check A2 before merge, so the conditional copy is shown before the post-merge runs and not only by them.

(c) Dependencies neither on `main` nor in the pull request: D1 (hosted Microsoft Testing Platform discovery under Stryker) and D2 (the cause of the slowdown). Both are tested by DW2.

(d) Routes, at `c35201c293c8612174826a64b8180d02e946ecc4`:
- `.NET verification` (`.github/workflows/dotnet-verification.yml`). G4 (lines 168 to 182, `scripts/build-file-gate.py`): rejects line 22 as `unlisted-line` (prototype, findings 2); `scripts/gate-route.py` in `pull_request` mode reports `REPORT ROUTED-TO-HARI` and exits 0, and in `merge_group` mode passes only after Hari's approving review of the head. G2 (line 265, `scripts/check-verifier-tests.py`): 1 finding, `changed-test-body`, same routing. G3 (lines 207 to 212, `scripts/mutation-gate-inputs.py`): `pass`; its R10 reads `Compile` `Remove` patterns only, which do not change. The qualification step (lines 219 to 233) runs `test_c5_*.py` (A4) and `c5_runtime.py check --base`: `qualified` after 3B and `renew` (section 6). The `.NET tests`, mutation-only and full-suite stages (`scripts/verify-dotnet.sh` lines 470 to 521) build and run the test project in each configuration; the prototype built both configurations with 0 warnings. The `Codex review gate` is a judgement, not a route.
- Merge: the "Required reviewers" rule holds the merge until Hari approves the head (docs/agents/factory-implementation.md "Ruleset"; docs/agents/merge-procedure.md "Merge rule").
- Mutation acceptance on `main` (docs/agents/factory-scenarios.md line 20): the pull request changes the test project, a guarded path in `c5_scoped.py` `EXACT_GUARD_PATHS` (line 46, "test project changed; full run required"), so only a full `verifier-c5-mutation.yml` fast run accepts it. DW1.
- The full-suite check (docs/operations/verifier-mutation.md "Full-suite check before publication" steps 1 and 2): `c5_equivalence.py prove` with the unchanged 12-method list must report `equivalent` on a complete campaign. Completeness needs every shard to finish inside the 16200 s cap. DW2, with D1 and D2.
- Later step: the K02 verdict pull request, which waits for DW2 (decision 7870457037; approval 7862640420). Not a route this pull request must pass.

(e) Inputs of each check the plan defines. One check changes: the `xunit.runner.json` branch of `project_closure` (3B). It reads the project file's element and its parent, and compares them with constants fixed in `c5_runtime.py`: the tag, the `Include` value, the attribute-name set, `XUNIT_RUNNER_CONDITION`, `PreserveNewest` and the parent condition. It also reads the tree's path list (`names`) for `missing content`. No expected value, rule or shape is taken from the element it judges: the accepted `Condition` is a constant, and the attribute set is compared with a constant set. A wrongly formed element cannot select the rule that accepts it; the three rejection cases of 3C show the condition values next to the accepted one.

## 11. Open questions for Hari

Each question lists options and a recommendation. None is decided here.

- Q1. Re-runs for lost shards in DW1 and DW2. Decision 7870457037 names one run of each and says nothing on re-runs. (A) For each of DW1 and DW2, at most one re-run of failed jobs (`POST actions/runs/<id>/rerun-failed-jobs`), only when every failed shard is an infrastructure loss: the runner logged a shutdown signal, the termination reason is `interrupted`, and no report was written. A shard that ended with `time_cap_exceeded` or a test failure gets no re-run. This is the rule decision 7867934256 applied to run 50480622004. (B) No re-run; any failure goes to Hari. Recommendation: (A). Run 50480622004 lost one shard to a runner shutdown, one loss in 76 shard jobs; (B) would bring that case back to Hari.
- Q2. `main` moving between DW1 and DW2. Runbook step 1 places the full-suite check on the acceptance campaign's commit, and a dispatch can target only `main`. Hari has twice decided to run on a newer `main` (decisions 7851359774 and 7865991281). (A) If `main` has moved past DW1's commit when the control session is ready for DW2, it dispatches DW2 on the current `main` when `git diff --name-only <DW1 commit> <current main>` lists no path under `src/Parchwell.Verifier/`, `tests/Parchwell.Verifier.Tests/`, `tests/fixtures/` or `.github/workflows/`, and none of `.config/dotnet-tools.json`, `global.json`, `Directory.Build.props`, `Directory.Packages.props`; it records that diff on #922. Otherwise it reports to Hari. (B) It always reports to Hari, as before. Recommendation: (A). It is the test Hari applied twice, written down once.

## 12. Live facts and reads

Each read below was made on 2026-12-19 through the GitHub REST API (`gh api`) or git, by the planning session.
- Run 50373527183 (`repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/50373527183` and `.../attempts/1/jobs?per_page=100&page=1`): `C5 verifier mutation`, head `05cca2dd`, `completed`, `success`, created 2026-12-18T19:38:46Z, 77 jobs. Shard job times from `started_at` and `completed_at`, computed by script: `consumer-judgement` 2300 s, `single-action-configuration-p3` 3637 s, `single-action-repeat` 2177 s, `verifier-result-codec-p5` 7864 s, `phase-candidate-codec-p3` 2205 s.
- Run 50480622004 (same routes): head `eb0e623c`, `completed`, `failure`, `run_attempt` 1, created 2026-12-19T11:15:29Z, 77 jobs. `consumer-judgement` `failure` 16225 s; `single-action-configuration-p3` `failure` 16223 s; `single-action-repeat` 9409 s; `verifier-result-codec-p5` 11902 s; `phase-candidate-codec-p3` 5230 s.
- Run 50451676229 (same routes): head `0914bada`, `completed`, `success`, created 2026-12-19T05:58:24Z, 77 jobs, the fast run after #939. `consumer-judgement` 417 s; `single-action-configuration-p3` 942 s; `single-action-repeat` 497 s; `verifier-result-codec-p5` 1549 s; `phase-candidate-codec-p3` 588 s.
- `git show --stat 0914bada` (#939): changes `Parchwell.Verifier.Tests.csproj` (+1), `xunit.runner.json` (+4), `c5_runtime.py`, `c5_scoped.py`, their tests, the qualification file and the runbook. `git log origin/main`: `main` is at `c35201c293c8612174826a64b8180d02e946ecc4`.
- Authority: `python3 scripts/issue-context.py catchup --issue 922 --role planning` (exit 0, complete) and `python3 scripts/decision-log.py --issue 922 --issue 911` (exit 0); decision 7870457037, control actions 7870045935 and 7870459747, and the issue body read in full.

## 13. Deferred work

Each item is execution permitted only after the merge, at the stage named. None is preparation that could be done before merge: the runs must test `main` with the merged change (AGENTS.md hard safety rule 8 allows dispatch only on `main`).

- DW1. Fast acceptance run. Responsible: the control session of #922. Stage: after `xunit-fast-only` merges, while no other campaign of the workflow runs. Action: one `verifier-c5-mutation.yml` dispatch on `main` with `suite: fast`. Cap: 1 run, with the re-run rule Hari sets in Q1. On the verdict path: yes; it is the K02 publication's acceptance campaign and this pull request's mutation acceptance (docs/agents/factory-scenarios.md line 20; decision 7870457037). Completion evidence: `summary.json` with `measurement_complete` true and `break_passed` true, on a `main` commit whose history includes the merge; the five shard times of section 12, recorded for comparison with run 50451676229 (recorded only, not a gate). Exhaustion action: a failed or incomplete run blocks the publication; the control session records it on #922 and hands off to Hari, who decides whether another dispatch runs. Gate it blocks: DW2 and the K02 verdict pull request.
- DW2. Full-suite check. Responsible: the control session of #922. Stage: after DW1 passes, while no other campaign of the workflow runs. Action: one `verifier-c5-mutation.yml` dispatch with `suite: full` on DW1's commit, or as Hari sets in Q2; then the campaign completeness check and `prove` with the committed 12-method list (runbook steps 1 and 2). It also completes the purpose of the b10-sweep-kill plan's DW2: identity 19979's Killed rows should list the new fast B10 sweep test in `killed_by`. Cap: 1 run, with the re-run rule Hari sets in Q1. Completion evidence: the completeness values and `prove` output with `status` `equivalent`, recorded on #922; the job times of `consumer-judgement` and `single-action-configuration-p3`, recorded against 2300 s and 3637 s in run 50373527183 (D1, D2). Exhaustion action: a shard that again ends with `time_cap_exceeded` means D2 is wrong; the control session reports to Hari with the run link and shard times, and dispatches nothing more. `not_equivalent` brings runbook step 3 back, with a report to Hari; any other incomplete check follows runbook step 4. Gate it blocks: the K02 verdict pull request.

## 14. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope of this plan. In particular it stops when: A2 shows the file present in the full-suite build or absent from the fast build; `renew` reports any path besides the project file, or `check` reports anything but `qualified` (R4); an existing test other than the one 3C names fails, or needs a fixture change beyond 3C; G2 or G4 reports a finding other than those R7 names; or the change needs any file outside section 2.

## Reading list

```reading-list
base c35201c293c8612174826a64b8180d02e946ecc4
change tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj
change tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py
change tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
change docs/operations/verifier-mutation.md
section tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj lines 1-27
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 386-396
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol project_closure
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 776-790
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 5315-5330
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py lines 2372-2467
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py lines 150-158
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py lines 666-667
section tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py lines 28-52
section tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json lines 1-6
section tests/Parchwell.Verifier.Tests/xunit.runner.json lines 1-4
section docs/operations/verifier-mutation.md lines 44-48
section docs/operations/verifier-mutation.md heading Runtime qualification diagnostics
section docs/operations/verifier-mutation.md heading Full-suite check before publication
section .github/workflows/dotnet-verification.yml lines 165-182
section .github/workflows/dotnet-verification.yml lines 205-233
section .github/workflows/dotnet-verification.yml lines 260-266
section scripts/gate-route.py lines 1-45
section scripts/check-verifier-tests.py lines 1-22
section scripts/mutation-gate-inputs.py lines 1-75
section scripts/build-file-gate.py lines 1-40
section scripts/verify-dotnet.sh lines 470-521
section scripts/run-mutation-tests.py lines 1-40
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-merge-autonomy.md heading Merge autonomy
section docs/agents/factory-implementation.md heading Ruleset
section docs/agents/merge-procedure.md heading Merge rule
section docs/agents/pull-requests.md heading Verification gates
section docs/agents/factory.md heading Item lifecycle
section global.json lines 1-10
section Directory.Packages.props lines 1-12
```
