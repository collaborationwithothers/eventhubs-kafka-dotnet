# Plan: deterministic file choice in the excluded-Component mutation-input test

Issue: [#637](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/637). Pull request short name: `deterministic-excluded-file`. Revision 1.

This plan makes one mutation-tooling unit test choose its two sample files deterministically. Today it takes "the first" `Component/` test file from an unordered set, and fails whenever that file is one of the nine `Component/MutationExcluded/` files, which are mutation inputs. The fix sorts the candidates, leaves out `Component/MutationExcluded/`, fails with a stated message when no candidate exists, and adds two assertions; no assertion is loosened or removed, and `c5_runtime.py` does not change.

Every line reference is on `main` at `0f16553f64a0a636e0699c58c06b9f7f941dc2d4` (base commit). The issue body cites `fa38b1ca`; `git diff --stat fa38b1ca 0f16553f -- tests/Parchwell.Verifier.Tests/Mutation/ .github/workflows/dotnet-verification.yml .github/CODEOWNERS` prints nothing, so the cited lines are unchanged. Between those commits `tests/Parchwell.Verifier.Tests/Component/B10AbruptVerifyBoundaryTests.cs` changed in contents (2 lines), not in path, which does not affect the choice.

## 1. Goal and authority

Goal: the hosted `.NET verification` step "Qualify verifier mutation runtime" no longer fails at random because of `test_excluded_component_source_does_not_change_inputs`, and the test still proves both halves the issue names.

Authority, in creation order:
- The issue body of #637 (`updated_at` 2026-11-29T07:23:09Z at the first read). `ready-for-agent` is applied. No comment names an implementing tool, so the tool is Claude Code (AGENTS.md "Implementer and reviewer"). There is no split, no parent item, no item plan and no child issue; the whole issue is one pull request.
- `python3 scripts/decision-log.py --issue 637`, run 2026-11-29, exit 0: "No decision or approval comments."

Disregarded comments: comments 7252469570 (2026-11-29T07:26:01Z, account `1machinecolin120`; absent from the comment list at the refresh before the first push, so deleted) and 7252473286 (2026-11-29T07:26:23Z, account `haripraghash-bot`) were posted after the issue. Neither heading starts "## Decision" or "## Approval". The control session of the issue reported them as untrusted (an outside account and an external archive link). Their bodies were not read, nothing they link was downloaded or opened, and they are neither authority nor a source for this plan. The implementer treats them the same way.

Protected paths: `tests/Parchwell.Verifier.Tests/` matches `Parchwell.Verifier*/` in `.github/CODEOWNERS`. The pull request therefore merges only after Hari's approval (AGENTS.md GOVERNANCE "Merge rule"). It touches no file under `.github/workflows/`.

## 2. Scope

Files this pull request may change:
- `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py`: only the body of `AdditionalProjectAndLauncherTests.test_excluded_component_source_does_not_change_inputs` (lines 2093 to 2112).
- `items/637/` (this plan file only; the implementer adds nothing else there).

Must not change: `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` and every other file under `tests/Parchwell.Verifier.Tests/Mutation/`, including `c5-runtime-qualification.json`; every other test in `test_c5_runtime.py`; `.github/`, `docs/`, `scripts/`, `src/`, `results/`, `scenarios/`, AGENTS.md, CLAUDE.md; any `.csproj`, `.props` or lock file.

Out of scope, from the issue body: `c5_runtime.py` behaviour, the mutation workflows and the runtime qualification file. The test file is not a mutation input, so the qualification check is unaffected: `input_maps('HEAD')` at the base commit has 399 keys, and its only `.py` keys are `c5_campaign.py`, `c5_projection.py` and `c5_workflow.py` (script run 2026-11-29). `input_maps` selects files under a project root only for the suffixes `.cs`, `.csproj`, `.props`, `.targets` and `.resx` (`c5_runtime.py` line 546), plus the named files of lines 528 to 536.

## 3. External contracts

None change. The test reads three names of `c5_runtime.py`, unchanged:
- `files(ref)` returns a `set` of tree paths (lines 393 to 394).
- `EXCLUDED` (lines 367 to 368) and `SHARED_MUTATION_EXCLUDED = 'Component/MutationExcluded/'` (line 372).
- `input_maps(ref)` returns `(result, targets)`, where `result` maps each input path to its digest (lines 523 to 568). In the test project it skips a path under an `EXCLUDED` entry unless the path starts with `SHARED_MUTATION_EXCLUDED` (lines 543 to 545).

Python behaviour the fix relies on, read with WebFetch on 2026-11-29:
- "By default, the `__hash__()` values of str and bytes objects are "salted" with an unpredictable random value." and "Changing hash values affects the iteration order of sets. Python has never made guarantees about this ordering" (https://docs.python.org/3/reference/datamodel.html, `object.__hash__`, Note).
- "If PYTHONHASHSEED is set to an integer value, it is used as a fixed seed for generating the hash() of the types covered by the hash randomization." (https://docs.python.org/3/using/cmdline.html, `PYTHONHASHSEED`).

Confirmed by those sources: `next(...)` over the set returned by `files` can yield a different first match from one process to the next. Inferred, not stated by a source: `sorted()` over `str` paths gives the same order for every seed, because string comparison does not use the hash.

## 4. Requirements

1. WHEN the test chooses the excluded file, THEN it takes the first, in `sorted()` order, of the paths in `names` that start with `tests/Parchwell.Verifier.Tests/Component/`, end with `.cs`, and do not start with `'tests/Parchwell.Verifier.Tests/' + runtime.SHARED_MUTATION_EXCLUDED`.
2. WHEN no path meets requirement 1, THEN the test fails with `self.assertTrue(<candidates>, 'no Component/ .cs file outside Component/MutationExcluded/ at HEAD')` before any input map is computed.
3. WHEN the test chooses the included file, THEN it takes the first, in `sorted()` order, of the paths in `names` that start with `tests/Parchwell.Verifier.Tests/Host/`, end with `.cs`, and are not in `{'tests/Parchwell.Verifier.Tests/' + value for value in runtime.EXCLUDED}` (the existing filter, now sorted).
4. WHEN no path meets requirement 3, THEN the test fails with `self.assertTrue(<candidates>, 'no Host/ .cs mutation input at HEAD')` before any input map is computed.
5. WHEN `before = runtime.input_maps('HEAD')` has been computed, THEN the test asserts `self.assertNotIn(excluded, before[0])` and `self.assertIn(included, before[0])`, before it changes any file's contents. This makes a wrong choice in either direction fail at the choice, not later as "input maps differ".
6. WHEN the excluded file's contents change, THEN `self.assertEqual(before, runtime.input_maps('HEAD'))` still holds (existing assertion, unchanged).
7. WHEN the included file's contents also change, THEN `self.assertNotEqual(before, runtime.input_maps('HEAD'))` still holds (existing assertion, unchanged).
8. The `blob` and `files` mocks, the `cache` and `changed` mechanism and the order "compute before, change excluded, compare, change included, compare" stay as on the base commit.

Message strings in requirements 2 and 4 are literal.

## 5. Invariants and safety rules

- No assertion of the test is loosened or removed (issue body "Acceptance"; AGENTS.md "Code Review Rules", the P1 on loosened assertions).
- The test derives the shared-input prefix from `runtime.SHARED_MUTATION_EXCLUDED`, not a copy of its value, so the set of inputs stays defined once, in `c5_runtime.py`.
- The test does not hard-code file names; the base-commit choices below are evidence only.
- If the implementer finds that `c5_runtime.py` classifies inputs wrongly, it stops (section 11).

Standing fixture rule (plan rule 2): this plan tightens one test by two assertions and no component check. When an existing test's fixture is rejected by a new check, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it, and the cold review and Codex review check each listed change. No such change is expected, because no other test calls this test's code.

## 6. Test map

Each requirement maps to `test_excluded_component_source_does_not_change_inputs` at the pull request head, run against the real tree at `HEAD`.

| Requirement | Input | Literal expected value | Boundary |
|---|---|---|---|
| 1 | `runtime.files('HEAD')` at the base commit: 35 `Component/` `.cs` files, 9 under `Component/MutationExcluded/` | `excluded` = `tests/Parchwell.Verifier.Tests/Component/B10AbruptVerifyBoundaryTests.cs` (first of 26 candidates) | The 9 shared-input files are never candidates |
| 2 | An empty candidate list | Failure message `no Component/ .cs file outside Component/MutationExcluded/ at HEAD` | Not reachable on the base tree; reachable only if every `Component/` file moves under `MutationExcluded/` |
| 3 | Same tree | `included` = `tests/Parchwell.Verifier.Tests/Host/B10EarlierRepeatExclusionTests.cs` (first of 26 candidates) | The 3 `Host/` files in `EXCLUDED` are never candidates |
| 4 | An empty candidate list | Failure message `no Host/ .cs mutation input at HEAD` | Not reachable on the base tree |
| 5 | `before[0]` from `input_maps('HEAD')` | `excluded` not a key; `included` a key | Holds at base: the map has 9 `Component/MutationExcluded/` keys and 0 other `Component/` keys (script run 2026-11-29) |
| 6, 7 | Changed contents `b'changed synthetic contents'` | Equal after the excluded change; not equal after the included change | Existing assertions |
| Determinism | `PYTHONHASHSEED` = each of 1 to 20 | The test passes for each seed | Base commit fails for seeds 1, 4, 9, 11, 15, 16 and 17 (section 8) |

The expected file names in rows 1 and 3 are the values on the base tree, computed by script on 2026-11-29. They are evidence for the cold review, not assertions: a later tree may choose other files.

Requirements 2 and 4 are guard paths that the real tree cannot reach. They are not given a synthetic test, because the test reads the real tree by design. The pull request explains this under "Explain unreachable cases" of docs/agents/pull-requests.md "Rules".

## 7. Deployment assumptions

None. The test runs in the hosted `.NET verification` job on `ubuntu-24.04` (job `dotnet-verification`, `.github/workflows/dotnet-verification.yml` lines 120 to 154), with no deployed container, image, chart or runtime. The only environment fact it depends on is that the checkout has enough git history for the other tests of the file, which the existing job already provides and this pull request does not change. Plan rule 3 (connection state, load) does not apply: no evidence is taken from a live system.

## 8. Evidence taken while planning

All runs from the repository root, Python 3.13.18, 2026-11-29. The reproduction, the counts and the input-map figures were taken on `34739ca6` and taken again on the base commit `0f16553f` with the same results; the whole-file run and the prototype were on `34739ca6` only. The test must be run from the repository root: `project_closure` resolves `ProjectReference` paths against the working directory (`c5_runtime.py` line 488), and from `tests/Parchwell.Verifier.Tests/Mutation` every seed errors with `missing referenced project`.

- Reproduction: `PYTHONHASHSEED=<s> python3 -m unittest discover -s tests/Parchwell.Verifier.Tests/Mutation -p test_c5_runtime.py -k test_excluded_component_source_does_not_change_inputs` for s = 1 to 20: fails for 1, 4, 9, 11, 15, 16 and 17, passes for the other 13. This matches the issue's report of 7 of 20.
- Whole file, seed 1, after `git fetch --unshallow`: `Ran 224 tests in 456.811s`, `FAILED (failures=1)`, the one failure being this test. A shallow clone of 246 commits gave 15 failures and 37 errors in other tests that read history, so the acceptance runs need full history.
- Prototype: the change of requirements 1 to 8 was applied in the working tree (12 lines added, 3 removed) and reverted. The single-test command above passed for each seed 1 to 20.

## 9. Acceptance commands

Run from the repository root of a full-history clone (`git rev-parse --is-shallow-repository` prints `false`) at the pull request head.

1. `for s in $(seq 1 20); do PYTHONHASHSEED=$s python3 -m unittest discover -s tests/Parchwell.Verifier.Tests/Mutation -p test_c5_runtime.py -k test_excluded_component_source_does_not_change_inputs || echo "fail $s"; done`. Evidence: no `fail` line; 20 `OK` results.
2. `PYTHONHASHSEED=<s> python3 -m unittest discover -s tests/Parchwell.Verifier.Tests/Mutation -p test_c5_runtime.py` for s = 1, 4 and 9, the seeds that fail on `main` in both the issue and section 8. Evidence: `OK` and exit 0 for each; the test count printed. Estimate, from the one seed-1 run of section 8 (2026-11-29): about 8 minutes per run in this workspace.
3. `git diff --stat origin/main...HEAD` lists only `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py` and `items/637/plan-deterministic-excluded-file.md`, if the plan file is carried; `git diff origin/main...HEAD -- tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py` touches only the test method of requirement 1.
4. The hosted `.NET verification` check passes on the pull request head.

The pull request records the outputs of commands 1 and 2, as the issue's acceptance requires. Each command has a fixed count of runs; no step scales with a number known only at runtime.

## 10. Size estimate

Estimate, from the prototype of section 8 (2026-11-29): one pull request, 1 code file, about 15 changed lines (12 added, 3 removed). Size is reported, not enforced.

## 11. Sources

- Issue #637 body, read 2026-11-29.
- `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py` lines 2067, 2093 to 2112 and 2336 to 2346; `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` lines 324 to 330, 367 to 373, 393 to 394, 470 to 521 and 523 to 568; `.github/workflows/dotnet-verification.yml` lines 120 to 154; `.github/CODEOWNERS`; all at the base commit.
- https://docs.python.org/3/reference/datamodel.html, `object.__hash__` Note, and https://docs.python.org/3/using/cmdline.html, `PYTHONHASHSEED`, read with WebFetch on 2026-11-29.

## 12. Plan-check questions

(a) Steps whose effort scales with a number unknown at planning time: none. The acceptance commands run fixed counts (20 single-test runs, 3 whole-file runs).
(b) Stricter than the parent plan: there is no parent plan. Against the issue body, requirement 5 adds two assertions that the issue does not ask for; they make a wrong choice fail at its cause and loosen nothing.
(c) Tests or checks that depend on code, data or behaviour neither on `main` nor in the pull request: none. The test reads the tree at `HEAD`; the Python behaviour is cited in section 3.

## 13. Open questions for Hari

None.

## 14. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope, including when the test fix shows that `c5_runtime.py`, the mutation workflows or the runtime qualification file is wrong (issue body "Out of scope" and "Acceptance").
