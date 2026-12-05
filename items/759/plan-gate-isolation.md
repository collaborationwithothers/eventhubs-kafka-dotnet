# gate-isolation contract-grade plan (issue #759)

Revision 2. Base commit: `3efa72828735203c906dce0c1ae77d32c490b74c` (`main` when this plan was written).

This plan makes each merge-autonomy gate step run before any step that runs pull-request code in its job, and runs every Python call of a gate step, and each gate's unit-test step, with `python3 -I`. A test pins the order and the flags. One pull request does it; it touches only Hari-only paths, so it goes to Hari.

## 1. Goal and authority

Goal: in `.github/workflows/dotnet-verification.yml`, no step that runs repository Python or .NET code runs before a G2, G3 or G4 gate step of the same job, and no Python call in a gate step can import a module from the working directory, the script directory, a `PYTHON*` variable or the user site directory.

Authority, in creation order:

1. The issue body of #759 (author `haripraghash-bot`, `updated_at` read 2026-12-05), "Direction (Hari's decision on this issue)" points 1 to 6.
2. [Decision 7443950440](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/759#issuecomment-7443950440): Hari's "yes" to plan this issue with the direction in its body.
3. `ready-for-agent` applied by `haripraghash` (issue events, read 2026-12-05). No comment names another tool, so Claude Code implements (AGENTS.md "Implementer and reviewer").

Context, not adopted as authority on this issue: [#730 decision 7443688312](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/730#issuecomment-7443688312), which gave the G4 text that commit `6f39d103e76bef3bccfec8036613f2954271656d` implements. The issue body's point 3 names that commit as the starting point.

There is no parent item plan. The issue body is the item plan.

Reading of direction point 1. A gate step itself runs repository Python (`scripts/gate-route.py` and the gate script). This plan reads point 1 as: in each job, every gate step comes directly after the checkout and toolchain setup steps, and gate steps are consecutive, so every non-gate step that runs repository code comes after every gate step. This reading changes no requirement of the issue.

## 2. Scope

One pull request, short name `gate-isolation`, branch `claude/759-gate-isolation`.

Files allowed to change:

- `.github/workflows/dotnet-verification.yml`
- `infra/scripts/phase/tests/test_workflow.py`
- `scripts/tests/test_mutation_gate_inputs.py`
- `scripts/tests/test_gate_route.py`

Paths that must not change: everything else, in particular `scripts/gate-route.py`, `scripts/build-file-gate.py`, `scripts/mutation-gate-inputs.py`, `scripts/tests/test_build_file_gate.py`, every other workflow, `docs/`, AGENTS.md and CLAUDE.md.

Out of scope, unchanged: the steps `Test the aggregate checker`, `Test the decision log`, `Test the Codex review gate` and `Qualify verifier mutation runtime`. They test or run scripts that are not G2, G3 or G4, so the issue's point 2 does not cover them. The `Codex review gate` job (G1) is not a G2 to G4 gate and is unchanged. The usage lines in the docstrings of the three gate scripts stay as they are; they remain valid commands.

Size estimate (estimate, by hand-count of the planned edits, 2026-12-05): 4 files, about 150 changed lines, of which about 130 are the new test in `scripts/tests/test_gate_route.py`.

## 3. External contracts

### 3.1 Workflow text

The workflow on the pull request head is byte-identical to `main` at the base commit with exactly these replacements, each old text occurring exactly once:

| # | Job | Old text | New text |
|---|---|---|---|
| W1 | `build-file-gate` | the two lines `      - name: Test the build-file gate` and `        run: python3 -m unittest discover -s scripts/tests -p test_build_file_gate.py -v`, directly after the `Set up pinned .NET SDK` step | removed from that place |
| W2 | `build-file-gate` | `              python3 scripts/gate-route.py --gate G4 -- python3 scripts/build-file-gate.py check --base "$base" --head "$PARCHWELL_HEAD_SHA"` | `              python3 -I scripts/gate-route.py --gate G4 -- python3 -I scripts/build-file-gate.py check --base "$base" --head "$PARCHWELL_HEAD_SHA"` |
| W3 | `build-file-gate` | (nothing) after the line `          esac` that ends step `Check build files against the allowlist` | the two lines `      - name: Test the build-file gate` and `        run: python3 -I -m unittest discover -s scripts/tests -p test_build_file_gate.py -v`, as the last step of the job |
| W4 | `dotnet-verification` | `            python3 scripts/gate-route.py --gate G3 -- python3 scripts/mutation-gate-inputs.py check --merge-group --head HEAD` | `            python3 -I scripts/gate-route.py --gate G3 -- python3 -I scripts/mutation-gate-inputs.py check --merge-group --head HEAD` |
| W5 | `dotnet-verification` | `            python3 scripts/gate-route.py --gate G3 -- python3 scripts/mutation-gate-inputs.py check --base refs/remotes/origin/main --head HEAD` | `            python3 -I scripts/gate-route.py --gate G3 -- python3 -I scripts/mutation-gate-inputs.py check --base refs/remotes/origin/main --head HEAD` |
| W6 | `dotnet-verification` | `        run: python3 -m unittest discover -s scripts/tests -p test_mutation_gate_inputs.py -v` | `        run: python3 -I -m unittest discover -s scripts/tests -p test_mutation_gate_inputs.py -v` |
| W7 | `dotnet-verification` | `        run: python3 -m unittest discover -s scripts/tests -p test_gate_route.py -v` | `        run: python3 -I -m unittest discover -s scripts/tests -p test_gate_route.py -v` |

W1 to W3 are the workflow part of commit `6f39d103e76bef3bccfec8036613f2954271656d` on `claude/730-build-file-gate-wip`; the implementer may cherry-pick it. Its parent's `.github/workflows/dotnet-verification.yml` has SHA-256 `429159ccd5875ebfcc05f5a4992c0a21b0ae197c8411e4823edb9caa1a1fb67b`, the same as `main` at the base commit (`sha256sum`, run 2026-12-05).

The file after W1 to W7 has SHA-256 `1e42693d2ab0d693d09e4aefedbd41305a53f7142b5e78adb11052ac3c0d1baf`. This was computed by script on 2026-12-05: the workflow at `6f39d10` with W4 to W7 applied by exact string replacement, then `sha256sum`.

In the job `dotnet-verification`, the G3 step already comes directly after `Check out repository` on `main` (`.github/workflows/dotnet-verification.yml:169-185` at the base commit). Only its Python calls change.

Triggers, permissions, job names, step names, `if:` conditions, `env:` blocks and every other step are unchanged.

### 3.2 If PR #750 (issue #728, G2) merges first

Direction point 4. At the base commit, `main` has no G2 step. PR #750 at head `b271cf41ffc47a0224d1dd20a2a4b26fe36834a7` adds, directly after the G3 step:

```
      - name: Check verifier tests against main
        env:
          GH_TOKEN: ${{ github.token }}
        run: python3 scripts/gate-route.py --gate G2 -- python3 -I scripts/check-verifier-tests.py
      - name: Test the verifier test gate
        run: python3 -I -m unittest discover -s scripts/tests -p test_check_verifier_tests.py -v
```

Its gate-route call lacks `-I`. If that pull request has merged when this one is built, the implementer rebases onto `main` and also applies:

| # | Old text | New text |
|---|---|---|
| W8 | `        run: python3 scripts/gate-route.py --gate G2 -- python3 -I scripts/check-verifier-tests.py` | `        run: python3 -I scripts/gate-route.py --gate G2 -- python3 -I scripts/check-verifier-tests.py` |

and changes nothing else about G2 when its step order and its other `-I` uses already meet requirements R1 to R3. If the merged G2 text differs from the block above, the implementer applies R1 to R3 to it and records each change in the PR implementation notes. The pinned hash in 3.1 then no longer applies; requirement R7 recomputes it from the actual file.

If this pull request merges first, PR #750 fails the test of R6 after its rebase until its own G2 step uses `-I` on the gate-route call. That pull request's session fixes its own step; this pull request does not touch #750.

## 4. Requirements

A gate step is a workflow step whose `run` text contains `scripts/gate-route.py`. The gate unit-test files are `test_build_file_gate.py`, `test_mutation_gate_inputs.py`, `test_gate_route.py` and, when present in the workflow, `test_check_verifier_tests.py`.

- R1. WHEN a job of `.github/workflows/dotnet-verification.yml` contains a gate step, THEN every step before its first gate step is a `uses:` step of `actions/checkout@` or `actions/setup-dotnet@` with no `run:` key.
- R2. WHEN a job contains more than one gate step, THEN no non-gate step lies between its first and last gate step.
- R3. WHEN a step is a gate step, THEN every occurrence of `python3` in its text is followed by ` -I `.
- R4. WHEN the workflow is read, THEN job `dotnet-verification` has a gate step containing `--gate G3 ` and job `build-file-gate` has a gate step containing `--gate G4 `.
- R5. WHEN a line of the workflow contains `-p <file>` for a gate unit-test file, THEN the line is exactly `        run: python3 -I -m unittest discover -s scripts/tests -p <file> -v`; and each of `test_build_file_gate.py`, `test_mutation_gate_inputs.py` and `test_gate_route.py` occurs on exactly one such line.
- R6. WHEN `scripts/tests/test_gate_route.py` runs, THEN a test checks R1 to R5 against the real workflow and fails on any violation, and a second test shows the check rejecting each mutant of section 6.
- R7. WHEN `infra/scripts/phase/tests/test_workflow.py` runs, THEN `B10AbruptWorkflowTests.BASE_WORKFLOWS['.github/workflows/dotnet-verification.yml']` equals the SHA-256 of the workflow on the pull request head (`1e42693d2ab0d693d09e4aefedbd41305a53f7142b5e78adb11052ac3c0d1baf` when 3.2 does not apply), and in the comment above `BASE_WORKFLOWS` the line that ends `and the build-file gate of issue #730.` ends `and the build-file gate of issue #730, and the gate order and isolated mode of issue #759.` instead; the comment's last line, `# Actions checks out one commit; preservation must not require Git history.`, is unchanged
- R8. WHEN `scripts/tests/test_mutation_gate_inputs.py` `WorkflowStepTests` runs, THEN its `STEP` literal holds the W4 and W5 lines, and its last assertion expects the W6 line.
- R9. WHEN `scripts/tests/test_gate_route.py` `WorkflowContractTests.test_workflow_contract` runs, THEN the step after `Test the mutation gate input check` equals `      - name: Test the gate routing\n        run: python3 -I -m unittest discover -s scripts/tests -p test_gate_route.py -v\n`.

Failure path: a violation of R1 to R5 makes the `Test the gate routing` step, and so the required `.NET verification` check, fail.

## 5. Invariants and safety rules

- No workflow trigger changes (AGENTS.md hard safety rule 8). `dotnet-verification.yml` has no committed copy under `docs/operations/workflows/` (listing of that folder at the base commit), so no copy changes.
- The new test uses only the Python standard library. It runs in the step `Test the gate routing`, before `Install pinned offline tools` puts PyYAML on `PATH`, and under `-I`, which ignores the user site directory.
- No assertion is removed or loosened. R8 and R9 replace literals with the stricter `-I` forms.
- Standing fixture rule (plan-pr rule 2). When an existing test's fixture is rejected by a new check of this plan, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it. The cold review and Codex review check each listed change. Known instances: R8 and R9.

## 6. Test map

All in `scripts/tests/test_gate_route.py`, class `WorkflowContractTests`. A helper in that file, named by the implementer, takes the workflow text and returns a list of violations. It counts one violation per step that breaks R1, one per step that breaks R2, one per gate step that breaks R3, one per missing gate of R4, one per line that breaks R5 and one per gate unit-test file of R5 found on no line.

| Test | Covers | Input | Expected |
|---|---|---|---|
| `test_gates_run_first_and_isolated` | R1 to R5 | the real `.github/workflows/dotnet-verification.yml` | `[]` |
| `test_gate_rules_reject_mutants`, one subtest per mutant | R6 | the real workflow with one edit, each old text asserted to occur exactly once first | as below |

| Mutant | Edit | Violations |
|---|---|---|
| M1 | `python3 -I scripts/gate-route.py --gate G4` to `python3 scripts/gate-route.py --gate G4` | exactly 1 (R3) |
| M2 | `-- python3 -I scripts/mutation-gate-inputs.py check --merge-group` to `-- python3 scripts/mutation-gate-inputs.py check --merge-group` | exactly 1 (R3) |
| M3 | the two lines of step `Test the build-file gate` moved to directly before `      - name: Check build files against the allowlist` | exactly 1 (R1) |
| M4 | `python3 -I -m unittest discover -s scripts/tests -p test_gate_route.py -v` to `python3 -m unittest discover -s scripts/tests -p test_gate_route.py -v` | exactly 1 (R5) |
| M5 | `      - name: Restore\n        run: dotnet restore\n` inserted directly before `      - name: Check build files against the allowlist` | exactly 1 (R1) |
| M6 | step `Check build files against the allowlist` deleted, from its `- name:` line up to the line before `      - name: Test the build-file gate` | exactly 1 (R4) |
| M7 | the 3.2 block, with its gate-route call as in PR #750 (`python3 scripts/gate-route.py --gate G2`), inserted directly before `      - name: Test the aggregate checker` | exactly 1 (R3) |
| M8 | M7 with W8 applied to the inserted block | `[]` |

If 3.2 applies, M7 and M8 are built from the merged workflow by removing the G2 block and inserting the two variants; their expected values stay 1 and `[]`.

Existing tests changed: R7, R8 and R9, as section 4 states.

## 7. Plan-check questions

(a) Effort that scales with a number unknown at planning time: none. The mutant list is fixed at 8, and every command runs once.

(b) Stricter than the item plan: R4 (each existing gate must stay present) and the mutant test of R6 go beyond the issue's point 5, which asks only that a test pin the order and the `-I` flags. R4 keeps the order test from passing vacuously when a gate step is deleted. The mutants show the test rejecting each kind of change it exists to catch.

(c) Dependence on code that is neither on `main` nor in this pull request: only the G2 step of PR #750, handled by section 3.2 and mutants M7 and M8, whose inputs are literal text in this plan.

(d) Routes: section 8.

## 8. Routes

Read at base commit `3efa72828735203c906dce0c1ae77d32c490b74c`.

- Required check `.NET verification` (docs/agents/factory-implementation.md "Ruleset", row "Required status checks", line 51). Its job `dotnet-verification` needs `dotnet-tests`, `worker-images` and `build-file-gate` (`.github/workflows/dotnet-verification.yml:158-161`).
  - G4 on this pull request: `scripts/build-file-gate.py` judges only build files; this pull request changes none. Run locally under `-I` on 2026-12-05 with Python 3.12: `GITHUB_EVENT_NAME=push python3.12 -I scripts/gate-route.py --gate G4 -- python3.12 -I scripts/build-file-gate.py check --base 6d71684 --head 3efa728...` printed `build-file-gate: no build files changed` and `gate-route: G4 PASS`, exit 0.
  - G3 on this pull request: it changes no mutation input. `python3.12 -I scripts/mutation-gate-inputs.py check --base 6d71684 --head 3efa728...` printed `mutation-gate-inputs: pass`, exit 0, on 2026-12-05.
  - Gate unit tests under `-I`: on the base commit, `python3.12 -I -m unittest discover -s scripts/tests -p <file>` ran 27 tests OK (`test_gate_route.py`), 43 OK (`test_mutation_gate_inputs.py`) and 39 OK (`test_build_file_gate.py`) on 2026-12-05. The new and changed tests are this plan's own changes.
  - `scripts/gate-route.py` starts the gate command as given, with no shell (`scripts/gate-route.py:246`, `subprocess.run(command)`), so the inner `-I` reaches the gate process.
- Required check `Lifecycle verification`. It runs `infra/scripts/tests` (`.github/workflows/dotnet-verification.yml:271`), which reaches `infra/scripts/phase/tests/test_workflow.py` through `infra/scripts/tests/test_phase_bridge.py`; R7 updates its pin. It runs `infra/scripts/lifecycle/check-offline.sh` (`.github/workflows/dotnet-verification.yml:277`), whose `check_workflows` checks triggers (`check-offline.sh:89`, unchanged) and which runs `actionlint` on this workflow (`check-offline.sh:174-182`). actionlint was not available in the planning session, so the plan relies on that CI step for it. The change adds no new syntax: only arguments in existing `run:` lines and a moved step.
- Merge-queue path: the `--merge-group` branch of the G3 step (W4) runs only on `merge_group` events. Its offline evidence is the R3 test and the local run of the `--base` form above; the first live run is in the merge queue of this pull request.

## 9. External behaviour

Tool: Context7, library `/python/cpython`, version 3.12 (source `v3.12.16`), read 2026-12-05. `docs.python.org` was not reachable from the session.

- `-I`: "Run Python in isolated mode. This also implies -E, -P and -s options. In isolated mode sys.path contains neither the script's directory nor the user's site-packages directory. All PYTHON* environment variables are ignored, too." (`Doc/using/cmdline.rst`, option `-I`).
- `-m`: "As with the -c option, the current directory will be added to the start of sys.path. -I option can be used to run the script in isolated mode where sys.path contains neither the current directory nor the user's site-packages directory." (`Doc/using/cmdline.rst`, option `-m`). This is the cause of the Codex finding the issue cites.
- `unittest discover` inserts the top-level directory, here `scripts/tests`, into `sys.path`: `sys.path.insert(0, top_level_dir)` in `TestLoader.discover`, read from the installed Python 3.12 source (`unittest/loader.py`) with `inspect.getsource` on 2026-12-05. So the gate test modules still import under `-I`; the runs in section 8 confirm it.
- Runner Python is 3.12: the workflow asserts `sys.version_info[:2] == (3, 12)` for `python3` on `ubuntu-24.04` (`.github/workflows/dotnet-verification.yml:245`). `-I` exists since 3.4 (same source).

## 10. Deployment assumptions

None. The change runs only on GitHub-hosted runners in the existing workflow; no Azure resource, image or chart is involved.

## 11. Acceptance commands

| Command | Evidence |
|---|---|
| `python3 -I -m unittest discover -s scripts/tests -p test_gate_route.py -v` | all tests pass, including both new tests and all 8 mutant subtests |
| `python3 -I -m unittest discover -s scripts/tests -p test_mutation_gate_inputs.py -v` | all tests pass |
| `python3 -I -m unittest discover -s scripts/tests -p test_build_file_gate.py -v` | all tests pass |
| `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'` with PyYAML available | `test_workflow` tests pass, including `test_mirror_and_all_preexisting_workflows_unchanged` |
| `sha256sum .github/workflows/dotnet-verification.yml` | `1e42693d2ab0d693d09e4aefedbd41305a53f7142b5e78adb11052ac3c0d1baf`, or under 3.2 the value pinned by R7 |
| `git diff --stat origin/main...HEAD` | only the four files of section 2 |
| hosted `.NET verification` and `Lifecycle verification` on the final head | both pass; the run log of `Build-file gate` shows the gate step before `Test the build-file gate` |

## 12. Sources

- Issue #759 body and [decision 7443950440](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/759#issuecomment-7443950440).
- [#730 decision 7443688312](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/730#issuecomment-7443688312), context only.
- Commit `6f39d103e76bef3bccfec8036613f2954271656d`; PR #750 at `b271cf41ffc47a0224d1dd20a2a4b26fe36834a7`.
- Python 3.12 documentation at `v3.12.16` through Context7, as section 9 cites.
- Files on `main` at the base commit, cited by line above.

## 13. Open questions for Hari

Q1. The build-file gate's result can still be overridden after this plan. Raised by [plan check 7444096152](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/759#issuecomment-7444096152), finding 1, and confirmed by the planning session against the sources below.

Evidence. The required status checks are `.NET verification` and `Lifecycle verification` (docs/agents/factory-implementation.md "Ruleset", line 51); the `Build-file gate` job is not one. Its result reaches `.NET verification` only through step `Check every test project passed`, which runs `python3 scripts/check-dotnet-matrix.py` with `BUILD_FILE_GATE_RESULT` (`.github/workflows/dotnet-verification.yml:220-226`); the script records a finding when a job result is not `success` (`scripts/check-dotnet-matrix.py:181-183`). That step is the last of job `dotnet-verification`. Before it, the job runs `python3 -m unittest` without `-I` (`Test the aggregate checker`, `Test the decision log`, lines 186-189), `infra/scripts/lifecycle/install-tools.sh` (line 196, not a protected path) and `Qualify verifier mutation runtime` (lines 200-213, code under `/tests/Parchwell.Verifier.Tests/Mutation/`, class A2). Any of them can rewrite `scripts/check-dotnet-matrix.py` on disk before it runs; a repository-root `unittest.py` is on no protected path. G3, and G2 once PR #750 merges, are not affected, because their own steps fail the job. As the issue body says, the exposure is live only once A1 to A3 are admitted for agent merge.

Options:

- (a) Recommended. Widen this pull request: in job `dotnet-verification`, move steps `Download verification reports` and `Check every test project passed` to directly after the gate steps, and run the check as `python3 -I scripts/check-dotnet-matrix.py ...`, with its `if: always()` and `env:` unchanged. The test of R6 then also treats that step as one that must precede every non-gate `run:` step of the job. Effect: one more file stays unchanged (`scripts/check-dotnet-matrix.py`), the workflow hash in 3.1 changes, and steps after a failed aggregate check are skipped, so a failing pull request shows fewer later diagnostics. This needs a new plan check.
- (b) Make `Build-file gate` a required status check in the `main-protection` ruleset. Only Hari can do that; this plan is unchanged. The job's own gate step then decides, and that step already runs first under this plan.
- (c) Keep this scope, and add a `Deferred work` entry: admission of class A1 (docs/agents/factory-implementation.md "Merge autonomy") is blocked until (a) or (b) is done.

## 14. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope, including when the G2 text merged under 3.2 needs a change that R1 to R3 do not decide.
