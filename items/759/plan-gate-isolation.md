# gate-isolation contract-grade plan (issue #759)

Revision 3. Base commit: `3efa72828735203c906dce0c1ae77d32c490b74c` (`main` when this revision was written). Dependency: PR #750 (issue #728) merges first, at head `df389b38ff191dd10405328d29a6174fa1aacc55` when this revision was written.

This plan makes each merge-autonomy gate step run before any step that runs pull-request code in its job, and runs every Python call of a gate step, each gate's unit-test step, and the aggregate check that carries the build-file gate's result, with `python3 -I`. A test pins the order and the flags. One pull request does it, after PR #750 merges; it touches only Hari-only paths, so it goes to Hari.

## 1. Goal and authority

Goal: in `.github/workflows/dotnet-verification.yml`, no step that runs repository Python or .NET code runs before a G2, G3 or G4 gate step of the same job, or before the step that judges the `Build-file gate` job's result; and no Python call in those steps can import a module from the working directory, the script directory, a `PYTHON*` variable or the user site directory.

Authority, in creation order:

1. The issue body of #759, "Direction (Hari's decision on this issue)" points 1 to 6.
2. [Decision 7443950440](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/759#issuecomment-7443950440): plan this issue with the direction in its body.
3. `ready-for-agent` applied by `haripraghash` (issue events, read 2026-12-05). No comment names another tool, so Claude Code implements (AGENTS.md "Implementer and reviewer").
4. [Decision 7444147318](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/759#issuecomment-7444147318): Q1 of revision 2 answered with option (a); PR #750 merges first and this pull request then adds `-I` to its G2 line; one fresh plan check, then Hari's approval.

Context, not adopted as authority on this issue: [#730 decision 7443688312](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/730#issuecomment-7443688312), which gave the G4 text that commit `6f39d103e76bef3bccfec8036613f2954271656d` implements. The issue body's point 3 names that commit as the starting point.

There is no parent item plan. The issue body is the item plan.

Reading of direction point 1. A gate step itself runs repository Python (`scripts/gate-route.py` and the gate script). This plan reads point 1 as: in each job, every gate step comes directly after the checkout and toolchain setup steps, and gate steps are consecutive, so every non-gate step that runs repository code comes after every gate step. Decision 7444147318 point 1 places the two aggregate steps directly after the gate steps.

## 2. Scope

One pull request, short name `gate-isolation`, branch `claude/759-gate-isolation`, built on `main` after PR #750 has merged.

Files allowed to change:

- `.github/workflows/dotnet-verification.yml`
- `infra/scripts/phase/tests/test_workflow.py`
- `scripts/tests/test_mutation_gate_inputs.py`
- `scripts/tests/test_gate_route.py`
- `scripts/tests/test_check_verifier_tests.py` (added by PR #750)

Paths that must not change: everything else, in particular `scripts/gate-route.py`, `scripts/build-file-gate.py`, `scripts/mutation-gate-inputs.py`, `scripts/check-verifier-tests.py`, `scripts/check-dotnet-matrix.py`, `scripts/tests/test_build_file_gate.py`, `scripts/tests/test_check_dotnet_matrix.py`, every other workflow, `docs/`, AGENTS.md and CLAUDE.md.

Out of scope, unchanged: the steps `Test the aggregate checker`, `Test the decision log`, `Test the Codex review gate` and `Qualify verifier mutation runtime`. They now run after every gate step and after the aggregate check, so they cannot change what those steps judge. The `Codex review gate` job (G1) is unchanged. The usage lines in the docstrings of the gate scripts stay as they are.

Size estimate (estimate, by hand-count of the planned edits, 2026-12-05): 5 files, about 180 changed lines, of which about 140 are the new tests in `scripts/tests/test_gate_route.py`.

## 3. External contracts

### 3.1 Workflow text

Starting file: `.github/workflows/dotnet-verification.yml` on `main` after PR #750 merges. At PR #750 head `df389b38ff191dd10405328d29a6174fa1aacc55` that file has SHA-256 `8de0604e3bbd2e9c01da5e2e148e4efb1b58eb3ff078b71e9d60375333cdb37a` (`sha256sum`, 2026-12-05).

The pull request head's file is the starting file with exactly these edits, each old text occurring exactly once:

| # | Job | Old text | New text |
|---|---|---|---|
| W1 | `build-file-gate` | the two lines `      - name: Test the build-file gate` and `        run: python3 -m unittest discover -s scripts/tests -p test_build_file_gate.py -v`, directly after the `Set up pinned .NET SDK` step | removed from that place |
| W2 | `build-file-gate` | `              python3 scripts/gate-route.py --gate G4 -- python3 scripts/build-file-gate.py check --base "$base" --head "$PARCHWELL_HEAD_SHA"` | `              python3 -I scripts/gate-route.py --gate G4 -- python3 -I scripts/build-file-gate.py check --base "$base" --head "$PARCHWELL_HEAD_SHA"` |
| W3 | `build-file-gate` | (nothing) after the line `          esac` that ends step `Check build files against the allowlist` | the two lines `      - name: Test the build-file gate` and `        run: python3 -I -m unittest discover -s scripts/tests -p test_build_file_gate.py -v`, as the last step of the job |
| W4 | `dotnet-verification` | `            python3 scripts/gate-route.py --gate G3 -- python3 scripts/mutation-gate-inputs.py check --merge-group --head HEAD` | `            python3 -I scripts/gate-route.py --gate G3 -- python3 -I scripts/mutation-gate-inputs.py check --merge-group --head HEAD` |
| W5 | `dotnet-verification` | `            python3 scripts/gate-route.py --gate G3 -- python3 scripts/mutation-gate-inputs.py check --base refs/remotes/origin/main --head HEAD` | `            python3 -I scripts/gate-route.py --gate G3 -- python3 -I scripts/mutation-gate-inputs.py check --base refs/remotes/origin/main --head HEAD` |
| W6 | `dotnet-verification` | `        run: python3 -m unittest discover -s scripts/tests -p test_mutation_gate_inputs.py -v` | `        run: python3 -I -m unittest discover -s scripts/tests -p test_mutation_gate_inputs.py -v` |
| W7 | `dotnet-verification` | `        run: python3 -m unittest discover -s scripts/tests -p test_gate_route.py -v` | `        run: python3 -I -m unittest discover -s scripts/tests -p test_gate_route.py -v` |
| W8 | `dotnet-verification` | `        run: python3 scripts/gate-route.py --gate G2 -- python3 -I scripts/check-verifier-tests.py` | `        run: python3 -I scripts/gate-route.py --gate G2 -- python3 -I scripts/check-verifier-tests.py` |
| W9 | `dotnet-verification` | the 13 lines of steps `Download verification reports` and `Check every test project passed`, at the end of the job | removed from that place |
| W10 | `dotnet-verification` | (nothing) directly before the line `      - name: Test the verifier test gate` | the 13 lines of W9, unchanged except that the `run:` line of `Check every test project passed` becomes `        run: python3 -I scripts/check-dotnet-matrix.py "$RUNNER_TEMP/dotnet-verification-reports" scripts/dotnet-test-shards.tsv "dotnet-tests=$DOTNET_TESTS_RESULT" "worker-images=$WORKER_IMAGES_RESULT" "build-file-gate=$BUILD_FILE_GATE_RESULT"` |

The 13 lines of W9, as on `main` at the base commit (`.github/workflows/dotnet-verification.yml:214-226`):

```
      - name: Download verification reports
        uses: actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093 # v4.3.0
        with:
          pattern: dotnet-verification-*
          path: ${{ runner.temp }}/dotnet-verification-reports
          merge-multiple: false
      - name: Check every test project passed
        if: always()
        env:
          DOTNET_TESTS_RESULT: ${{ needs.dotnet-tests.result }}
          WORKER_IMAGES_RESULT: ${{ needs.worker-images.result }}
          BUILD_FILE_GATE_RESULT: ${{ needs.build-file-gate.result }}
        run: python3 scripts/check-dotnet-matrix.py "$RUNNER_TEMP/dotnet-verification-reports" scripts/dotnet-test-shards.tsv "dotnet-tests=$DOTNET_TESTS_RESULT" "worker-images=$WORKER_IMAGES_RESULT" "build-file-gate=$BUILD_FILE_GATE_RESULT"
```

The resulting order of job `dotnet-verification` is: `Check out repository`, `Reject weakened mutation gate inputs` (G3), `Check verifier tests against main` (G2), `Download verification reports`, `Check every test project passed`, `Test the verifier test gate`, then the remaining steps in their current order.

W1 to W3 are the workflow part of commit `6f39d103e76bef3bccfec8036613f2954271656d` on `claude/730-build-file-gate-wip`; the implementer may cherry-pick it.

When the starting file has SHA-256 `8de0604e...b37a`, the file after W1 to W10 has SHA-256 `b465f8efebac3c9491fc2d0882c362d7a009376af3354f275b46b5188052b17c`. Computed by script on 2026-12-05: the workflow at `df389b38` with W1 to W10 applied by exact string replacement, then `sha256sum`.

Triggers, permissions, job names, step names, `if:` conditions, `env:` blocks, `with:` blocks and every other step are unchanged.

### 3.2 If the merged starting file differs

If `main`'s workflow after PR #750 merges has a SHA-256 other than `8de0604e...b37a`, the implementer applies W1 to W10 where each old text occurs exactly once, records the starting hash and the new hash in the PR implementation notes, and uses the new hash in R8. If an old text of W1 to W10 does not occur exactly once, the implementer stops under section 14.

## 4. Requirements

A gate step is a workflow step whose `run` text contains `scripts/gate-route.py`. The gate unit-test files are `test_build_file_gate.py`, `test_mutation_gate_inputs.py`, `test_gate_route.py` and `test_check_verifier_tests.py`.

- R1. WHEN a job of `.github/workflows/dotnet-verification.yml` contains a gate step, THEN every step before its first gate step is a `uses:` step of `actions/checkout@` or `actions/setup-dotnet@` with no `run:` key.
- R2. WHEN a job contains more than one gate step, THEN no non-gate step lies between its first and last gate step.
- R3. WHEN a step is a gate step, THEN every occurrence of `python3` in its text is followed by ` -I `.
- R4. WHEN the workflow is read, THEN job `dotnet-verification` has a gate step containing `--gate G3 ` and one containing `--gate G2 `, and job `build-file-gate` has a gate step containing `--gate G4 `.
- R5. WHEN a line of the workflow contains `-p <file>` for a gate unit-test file, THEN the line is exactly `        run: python3 -I -m unittest discover -s scripts/tests -p <file> -v`; and each gate unit-test file occurs on exactly one such line.
- R6. WHEN job `dotnet-verification` is read, THEN the two steps directly after its last gate step are `Download verification reports` and then `Check every test project passed`, and the `run:` line of `Check every test project passed` is exactly the W10 line.
- R7. WHEN `scripts/tests/test_gate_route.py` runs, THEN a test checks R1 to R6 against the real workflow and fails on any violation, and a second test shows the check rejecting each mutant of section 6.
- R8. WHEN `infra/scripts/phase/tests/test_workflow.py` runs, THEN `B10AbruptWorkflowTests.BASE_WORKFLOWS['.github/workflows/dotnet-verification.yml']` equals the SHA-256 of the workflow on the pull request head (`b465f8efebac3c9491fc2d0882c362d7a009376af3354f275b46b5188052b17c` unless 3.2 applies); and in the comment above `BASE_WORKFLOWS`, the line that ends `and the verifier test gate of issue #728.` ends `and the verifier test gate of issue #728, and the gate order and isolated mode of issue #759.` instead. The comment's last line, `# Actions checks out one commit; preservation must not require Git history.`, is unchanged.
- R9. WHEN `scripts/tests/test_mutation_gate_inputs.py` `WorkflowStepTests` runs, THEN its `STEP` literal holds the W4 and W5 lines, and its last assertion expects the W6 line.
- R10. WHEN `scripts/tests/test_gate_route.py` `WorkflowContractTests.test_workflow_contract` runs, THEN the step after `Test the mutation gate input check` equals `      - name: Test the gate routing\n        run: python3 -I -m unittest discover -s scripts/tests -p test_gate_route.py -v\n`.
- R11. WHEN `scripts/tests/test_check_verifier_tests.py` runs, THEN its `WORKFLOW_BLOCK` literal holds the W8 new line, and `test_t50_workflow_wiring` has the text of section 6.1 in place of the four lines it names.

Failure path: a violation of R1 to R6 makes the `Test the gate routing` step, and so the required `.NET verification` check, fail.

## 5. Invariants and safety rules

- No workflow trigger changes (AGENTS.md hard safety rule 8). `dotnet-verification.yml` has no committed copy under `docs/operations/workflows/` (listing of that folder at the base commit), so no copy changes.
- The new tests use only the Python standard library. They run in the step `Test the gate routing`, before `Install pinned offline tools` puts PyYAML on `PATH`, and under `-I`, which ignores the user site directory.
- `scripts/check-dotnet-matrix.py` imports only `json`, `os`, `re`, `sys` and `xml.etree.ElementTree` (`scripts/check-dotnet-matrix.py:13-17`), and reads its inputs by path from the working directory, so `-I` does not change what it reads. `python3.12 -I scripts/check-dotnet-matrix.py` with no arguments printed its usage line and exited 2 on 2026-12-05, which shows it starts under `-I`.
- Moving `Check every test project passed` keeps its `if: always()`, so it still runs, and fails, when an earlier step fails. A step after it with no `if:` is skipped when it fails; on a failing pull request the job then shows fewer later step results. Decision 7444147318 accepted option (a) with that cost stated in [handoff 7444114495](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/759#issuecomment-7444114495).
- No assertion is removed or loosened. R9, R10 and R11 replace literals with the stricter `-I` forms. R11 replaces the contiguity of the G2 step and its test step, which decision 7444147318 point 1 removes, with order assertions that also place the aggregate check between them.
- Standing fixture rule (plan-pr rule 2). When an existing test's fixture is rejected by a new check of this plan, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it. The cold review and Codex review check each listed change. Known instances: R9, R10 and R11.

## 6. Test map

All new tests are in `scripts/tests/test_gate_route.py`, class `WorkflowContractTests`. A helper in that file, named by the implementer, takes the workflow text and returns a list of violations. It counts one violation per step that breaks R1, one per step that breaks R2, one per gate step that breaks R3, one per missing gate of R4, one per line that breaks R5, one per gate unit-test file of R5 found on no line, one when the two steps after the last gate step of job `dotnet-verification` are not the two R6 names in that order, and one when the R6 `run:` line differs.

| Test | Covers | Input | Expected |
|---|---|---|---|
| `test_gates_run_first_and_isolated` | R1 to R6 | the real `.github/workflows/dotnet-verification.yml` | `[]` |
| `test_gate_rules_reject_mutants`, one subtest per mutant | R7 | the real workflow with one edit, each old text asserted to occur exactly once first | as below |

| Mutant | Edit | Violations |
|---|---|---|
| M1 | `python3 -I scripts/gate-route.py --gate G4` to `python3 scripts/gate-route.py --gate G4` | exactly 1 (R3) |
| M2 | `-- python3 -I scripts/mutation-gate-inputs.py check --merge-group` to `-- python3 scripts/mutation-gate-inputs.py check --merge-group` | exactly 1 (R3) |
| M3 | the two lines of step `Test the build-file gate` moved to directly before `      - name: Check build files against the allowlist` | exactly 1 (R1) |
| M4 | `python3 -I -m unittest discover -s scripts/tests -p test_gate_route.py -v` to `python3 -m unittest discover -s scripts/tests -p test_gate_route.py -v` | exactly 1 (R5) |
| M5 | `      - name: Restore\n        run: dotnet restore\n` inserted directly before `      - name: Check build files against the allowlist` | exactly 1 (R1) |
| M6 | step `Check build files against the allowlist` deleted, from its `- name:` line up to the line before `      - name: Test the build-file gate` | exactly 1 (R4) |
| M7 | `python3 -I scripts/gate-route.py --gate G2` to `python3 scripts/gate-route.py --gate G2` | exactly 1 (R3) |
| M8 | the 13 lines of steps `Download verification reports` and `Check every test project passed` moved to the end of job `dotnet-verification`, directly before `  lifecycle-verification:` | exactly 1 (R6) |
| M9 | `run: python3 -I scripts/check-dotnet-matrix.py` to `run: python3 scripts/check-dotnet-matrix.py` | exactly 1 (R6) |
| M10 | step `Check verifier tests against main` deleted (its four lines) | exactly 1 (R4) |

### 6.1 Text for R11

In `scripts/tests/test_check_verifier_tests.py`, `WORKFLOW_BLOCK`'s line `"        run: python3 scripts/gate-route.py --gate G2 -- python3 -I scripts/check-verifier-tests.py\n"` becomes `"        run: python3 -I scripts/gate-route.py --gate G2 -- python3 -I scripts/check-verifier-tests.py\n"`.

In `test_t50_workflow_wiring`, these four lines:

```
        self.assertEqual(job.count(WORKFLOW_BLOCK + TEST_STEP), 1)
        gate = job.index(WORKFLOW_BLOCK + TEST_STEP)
        self.assertLess(mutation, gate)
        self.assertLess(gate, job.index("      - name: Test the aggregate checker\n"))
```

become:

```
        self.assertEqual(job.count(WORKFLOW_BLOCK), 1)
        self.assertEqual(job.count(TEST_STEP), 1)
        gate = job.index(WORKFLOW_BLOCK)
        check = job.index("      - name: Check every test project passed\n")
        self.assertLess(mutation, gate)
        self.assertLess(gate, check)
        self.assertLess(check, job.index(TEST_STEP))
        self.assertLess(job.index(TEST_STEP), job.index("      - name: Test the aggregate checker\n"))
```

A script on 2026-12-05 ran these assertions, with the new `WORKFLOW_BLOCK`, against the workflow built in 3.1; all held.

Existing tests changed: R8 to R11, as section 4 states.

## 7. Plan-check questions

(a) Effort that scales with a number unknown at planning time: none. The mutant list is fixed at 10, and every command runs once.

(b) Stricter than the item plan: R4 (each existing gate must stay present) and the mutant test of R7 go beyond the issue's point 5, which asks only that a test pin the order and the `-I` flags. R4 keeps the order test from passing vacuously when a gate step is deleted. The mutants show the test rejecting each kind of change it exists to catch. R6 follows decision 7444147318 point 1.

(c) Dependence on code that is neither on `main` nor in this pull request: PR #750's workflow block and `scripts/tests/test_check_verifier_tests.py`, read at its head `df389b38ff191dd10405328d29a6174fa1aacc55`. Decision 7444147318 point 2 makes its merge a precondition; section 3.2 and the stop rule cover a merged text that differs.

(d) Routes: section 8.

## 8. Routes

Read at base commit `3efa72828735203c906dce0c1ae77d32c490b74c`, and at PR #750 head `df389b38` for its files.

- Required check `.NET verification` (docs/agents/factory-implementation.md "Ruleset", row "Required status checks", line 51). Its job `dotnet-verification` needs `dotnet-tests`, `worker-images` and `build-file-gate` (`.github/workflows/dotnet-verification.yml:158-161`).
  - G4 on this pull request: `scripts/build-file-gate.py` judges only build files; this pull request changes none. Run locally under `-I` on 2026-12-05 with Python 3.12: `GITHUB_EVENT_NAME=push python3.12 -I scripts/gate-route.py --gate G4 -- python3.12 -I scripts/build-file-gate.py check --base 6d71684 --head 3efa728...` printed `build-file-gate: no build files changed` and `gate-route: G4 PASS`, exit 0.
  - G3 on this pull request: it changes no mutation input. `python3.12 -I scripts/mutation-gate-inputs.py check --base 6d71684 --head 3efa728...` printed `mutation-gate-inputs: pass`, exit 0, on 2026-12-05.
  - G2 on this pull request: `scripts/check-verifier-tests.py` judges files under `tests/Parchwell.Verifier*/` (docs/agents/factory-implementation.md "Merge autonomy", row G2); this pull request changes none. Its gate command already runs with `-I` at PR #750's head.
  - Aggregate check: `scripts/check-dotnet-matrix.py` is unchanged and starts under `-I` (section 5).
  - Gate unit tests under `-I`: on the base commit, `python3.12 -I -m unittest discover -s scripts/tests -p <file>` ran 27 tests OK (`test_gate_route.py`), 43 OK (`test_mutation_gate_inputs.py`) and 39 OK (`test_build_file_gate.py`) on 2026-12-05. `test_check_verifier_tests.py` already runs under `-I` in PR #750's workflow.
  - `scripts/gate-route.py` starts the gate command as given, with no shell (`scripts/gate-route.py:246`, `subprocess.run(command)`), so the inner `-I` reaches the gate process.
- Required check `Lifecycle verification`. It runs `infra/scripts/tests` (`.github/workflows/dotnet-verification.yml:271`), which reaches `infra/scripts/phase/tests/test_workflow.py` through `infra/scripts/tests/test_phase_bridge.py`; R8 updates its pin. It runs `infra/scripts/lifecycle/check-offline.sh` (`.github/workflows/dotnet-verification.yml:277`), whose `check_workflows` checks triggers (`check-offline.sh:89`, unchanged) and which runs `actionlint` on this workflow (`check-offline.sh:174-182`). actionlint was not available in the planning session, so the plan relies on that CI step for it. The change adds no new syntax: only arguments in existing `run:` lines and moved steps.
- Merge-queue path: the `--merge-group` branch of the G3 step (W4) runs only on `merge_group` events. Its offline evidence is the R3 test and the local run of the `--base` form above; the first live run is in the merge queue of this pull request.

## 9. External behaviour

Tool: Context7, library `/python/cpython`, version 3.12 (source `v3.12.16`), read 2026-12-05. `docs.python.org` was not reachable from the session.

- `-I`: "Run Python in isolated mode. This also implies -E, -P and -s options. In isolated mode sys.path contains neither the script's directory nor the user's site-packages directory. All PYTHON* environment variables are ignored, too." (`Doc/using/cmdline.rst`, option `-I`).
- `-m`: "As with the -c option, the current directory will be added to the start of sys.path. -I option can be used to run the script in isolated mode where sys.path contains neither the current directory nor the user's site-packages directory." (`Doc/using/cmdline.rst`, option `-m`). This is the cause of the Codex finding the issue cites.
- `unittest discover` inserts the top-level directory, here `scripts/tests`, into `sys.path`: `sys.path.insert(0, top_level_dir)` in `TestLoader.discover`, read from the installed Python 3.12 source (`unittest/loader.py`) with `inspect.getsource` on 2026-12-05. So the gate test modules still import under `-I`; the runs in section 8 confirm it.
- Runner Python: the workflow asserts `sys.version_info[:2] == (3, 12)` for `python3` on `ubuntu-24.04` in job `lifecycle-verification` (`.github/workflows/dotnet-verification.yml:245`). That the jobs this plan changes, on the same image, get the same `python3` is inferred. `-I` exists since 3.4 (same source), so any `python3` 3.4 or later accepts it.

## 10. Deployment assumptions

None. The change runs only on GitHub-hosted runners in the existing workflow; no Azure resource, image or chart is involved.

## 11. Acceptance commands

| Command | Evidence |
|---|---|
| `python3 -I -m unittest discover -s scripts/tests -p test_gate_route.py -v` | all tests pass, including both new tests and all 10 mutant subtests |
| `python3 -I -m unittest discover -s scripts/tests -p test_mutation_gate_inputs.py -v` | all tests pass |
| `python3 -I -m unittest discover -s scripts/tests -p test_build_file_gate.py -v` | all tests pass |
| `python3 -I -m unittest discover -s scripts/tests -p test_check_verifier_tests.py -v` | all tests pass, including `test_t50_workflow_wiring` |
| `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'` with PyYAML available | `test_workflow` tests pass, including `test_mirror_and_all_preexisting_workflows_unchanged` |
| `sha256sum .github/workflows/dotnet-verification.yml` | `b465f8efebac3c9491fc2d0882c362d7a009376af3354f275b46b5188052b17c`, or under 3.2 the value pinned by R8 |
| `git diff --stat origin/main...HEAD` | only the five files of section 2 |
| hosted `.NET verification` and `Lifecycle verification` on the final head | both pass; the run log of `Build-file gate` shows the gate step before `Test the build-file gate`, and the log of `.NET verification` shows `Check every test project passed` directly after `Download verification reports` and the gate steps |

## 12. Sources

- Issue #759 body, [decision 7443950440](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/759#issuecomment-7443950440) and [decision 7444147318](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/759#issuecomment-7444147318).
- [Plan check 7444096152](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/759#issuecomment-7444096152) on revision 1, finding 1 and its `apply in implementation` P2 (applied in R8).
- [#730 decision 7443688312](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/730#issuecomment-7443688312), context only.
- Commit `6f39d103e76bef3bccfec8036613f2954271656d`; PR #750 at `df389b38ff191dd10405328d29a6174fa1aacc55`.
- Python 3.12 documentation at `v3.12.16` through Context7, as section 9 cites.
- Files on `main` at the base commit, cited by line above.

## 13. Open questions for Hari

None. Q1 of revision 2 is answered by decision 7444147318.

## 14. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope; when PR #750 has not merged; or when an old text of W1 to W10 or of section 6.1 does not occur exactly once in the merged files.
