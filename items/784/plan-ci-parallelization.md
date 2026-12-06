# CI parallelization contract-grade plan (r1)

## Goal and authority

Cut the wall-clock runtime of `.github/workflows/dotnet-verification.yml` without dropping any test, coverage check, or merge-autonomy gate by:
1. Moving `Parchwell.Verifier.Tests.Component.B10FinalSweepHandlerTests` into its own test shard (`b10-final-sweep`) in `scripts/dotnet-test-shards.tsv` and `.github/workflows/dotnet-verification.yml`.
2. Moving `Qualify verifier mutation runtime` out of the downstream `dotnet-verification` aggregate job into a parallel job (`mutation-qualification`) with Gate G3 (`Reject weakened mutation gate inputs`) ordered first before executing any file outside `scripts/`.
3. Parallelizing `tests/Parchwell.Verifier.Tests/Mutation/test_c5_*.py` (78 discovered classes, 598 tests on `main`) across isolated worker clones using a new runner `scripts/run-mutation-tests.py` while keeping `c5_runtime.py check` gated on the tests passing.

Authorities:
- Issue `#784` body (`https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/784`), opened 2026-12-06 from an interactive control session with Hari.
- Issue `#784` decision comment (`https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/784#issuecomment-7455675983`) assigning Antigravity as the implementing tool and keeping the control session to delegate planning, checking, and implementation.
- Base `main` commit (`plan-pr` rule 5): `3e91b3b7e5d3b97c902f7c45accc42a7b16334f7`.

Split and scope structure (`docs/agents/factory.md` "Item lifecycle" step 3 "Split by scope"):
- One coherent pull request (`ci-parallelization`). Splitting `.github/workflows/dotnet-verification.yml` from `scripts/dotnet-test-shards.tsv`, `scripts/run-mutation-tests.py`, or the workflow-contract and shard tests (`scripts/test-verify-dotnet.sh`, `scripts/tests/test_gate_route.py`, `infra/scripts/phase/tests/test_workflow.py`, `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py`) would break `.NET verification` or `Lifecycle verification` on the intermediate commit.

Size estimate (`plan-pr` rule 4; `AGENTS.md` hard safety rule 11):
- Estimate: 9 changed files (7 modified, 2 new), approximately 470-550 changed lines (basis: line counts of `scripts/gate-route.py`, `scripts/check-dotnet-matrix.py`, and existing test files on `main` at `3e91b3b7e5d3b97c902f7c45accc42a7b16334f7`, estimated 2026-12-06).

---

## Scope

### Files allowed to change

- `.github/workflows/dotnet-verification.yml`
- `scripts/dotnet-test-shards.tsv`
- `scripts/run-mutation-tests.py` (new)
- `scripts/tests/test_run_mutation_tests.py` (new)
- `scripts/test-verify-dotnet.sh`
- `scripts/tests/test_gate_route.py`
- `infra/scripts/phase/tests/test_workflow.py`
- `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py` (`RequiredCheckIntegrationTests` only)
- `docs/engineering/dotnet-verification.md`

### Paths that must not change

- `.github/workflows/dotnet-verification.yml` `on:` triggers (`pull_request`, `push` on `main`, `merge_group`, `workflow_dispatch`) and jobs `worker-images`, `build-file-gate`, `lifecycle-verification`, `codex-review-gate`, `terraform-verification`, and all 9 existing matrix rows of `dotnet-tests`
- Any other file under `.github/workflows/`
- `src/**`
- `tests/Parchwell.Verifier.Tests/Component/**`, `tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj`, `tests/Parchwell.Verifier.Tests/Mutation/c5_*.py`, `tests/Parchwell.Verifier.Tests/Mutation/c5-*.json`, `tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json`, and all `test_c5_*.py` files other than `RequiredCheckIntegrationTests` in `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py`
- `scripts/check-dotnet-matrix.py`, `scripts/verify-dotnet.sh`, `scripts/gate-route.py`, `scripts/mutation-gate-inputs.py`, `scripts/check-verifier-tests.py`, `scripts/build-file-gate.py`, `scripts/codex-review-gate.py`
- `results/`, `scenarios/`, `expected.yaml`, `infra/persistent/`, `infra/ephemeral/`, `AGENTS.md`, `CLAUDE.md`, `docs/blueprint.md`, `docs/agents/`

---

## External contracts

### 1. `scripts/dotnet-test-shards.tsv`

Append one tab-separated line after line 17:

```text
Parchwell.Verifier.Tests	b10-final-sweep	Parchwell.Verifier.Tests.Component.B10FinalSweepHandlerTests
```

Update the header comment lines 6-7 so it accurately notes the nine `B10 abrupt verifier` collection classes plus `B10FinalSweepHandlerTests` in its own shard. Keep lines 8-17 unchanged.

### 2. `.github/workflows/dotnet-verification.yml`

1. **`dotnet-tests` matrix**: append one entry under `jobs.dotnet-tests.strategy.matrix.include` (after lines 46-48):

```yaml
          - project: Parchwell.Verifier.Tests
            shard: b10-final-sweep
            unit: Parchwell.Verifier.Tests--b10-final-sweep
```

2. **New job `mutation-qualification`** (placed immediately after `build-file-gate` and before `dotnet-verification`):

```yaml
  mutation-qualification:
    name: Mutation runtime qualification
    runs-on: ubuntu-24.04
    timeout-minutes: 15
    permissions:
      contents: read
      issues: read
      pull-requests: read
    steps:
      - name: Check out repository
        uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          ref: ${{ github.event.pull_request.head.sha || github.sha }}
          persist-credentials: false
          fetch-depth: 0
      - name: Reject weakened mutation gate inputs
        if: ${{ !cancelled() }}
        env:
          PARCHWELL_EVENT: ${{ github.event_name }}
          GH_TOKEN: ${{ github.token }}
        run: |
          if [ "$PARCHWELL_EVENT" = merge_group ]; then
            python3 -I scripts/gate-route.py --gate G3 -- python3 -I scripts/mutation-gate-inputs.py check --merge-group --head HEAD
          else
            python3 -I scripts/gate-route.py --gate G3 -- python3 -I scripts/mutation-gate-inputs.py check --base refs/remotes/origin/main --head HEAD
          fi
      - name: Install pinned offline tools
        run: |
          bash infra/scripts/lifecycle/install-tools.sh "$RUNNER_TEMP/parchwell-qualification-tools" ci
          printf '%s\n' "$RUNNER_TEMP/parchwell-qualification-tools/venv/bin" >> "$GITHUB_PATH"
      - name: Qualify verifier mutation runtime
        env:
          PARCHWELL_EVENT: ${{ github.event_name }}
          PARCHWELL_BASE_SHA: ${{ github.event.pull_request.base.sha }}
          PARCHWELL_HEAD_SHA: ${{ github.event.pull_request.head.sha || github.sha }}
        shell: bash
        run: |
          set -euo pipefail
          python3 scripts/run-mutation-tests.py --start-dir tests/Parchwell.Verifier.Tests/Mutation --pattern 'test_c5_*.py'
          args=(check --head "$PARCHWELL_HEAD_SHA" --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json)
          if [ "$PARCHWELL_EVENT" = pull_request ]; then
            args+=(--base "$PARCHWELL_BASE_SHA")
          fi
          python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py "${args[@]}"
```

3. **`dotnet-verification` aggregate job**:
   - Keep `name: .NET verification`, `if: always()`, `runs-on: ubuntu-24.04`, `timeout-minutes: 20`, and `permissions: { contents: read, issues: read, pull-requests: read }`.
   - Set `needs: [dotnet-tests, worker-images, build-file-gate, mutation-qualification]`.
   - Keep steps 1-4 (`Check out repository`, `Reject weakened mutation gate inputs`, `Check verifier tests against main`, `Download verification reports`) unchanged.
   - Update step 5 (`Check every test project passed`):

```yaml
      - name: Check every test project passed
        if: always()
        env:
          DOTNET_TESTS_RESULT: ${{ needs.dotnet-tests.result }}
          WORKER_IMAGES_RESULT: ${{ needs.worker-images.result }}
          BUILD_FILE_GATE_RESULT: ${{ needs.build-file-gate.result }}
          MUTATION_QUALIFICATION_RESULT: ${{ needs.mutation-qualification.result }}
        run: python3 -I scripts/check-dotnet-matrix.py "$RUNNER_TEMP/dotnet-verification-reports" scripts/dotnet-test-shards.tsv "dotnet-tests=$DOTNET_TESTS_RESULT" "worker-images=$WORKER_IMAGES_RESULT" "build-file-gate=$BUILD_FILE_GATE_RESULT" "mutation-qualification=$MUTATION_QUALIFICATION_RESULT"
```

   - Keep steps 6-12 (`Test the verifier test gate`, `Test the aggregate checker`, `Test the decision log`, `Test the mutation gate input check`, `Test the gate routing`, `Install pinned offline tools`, `Test the Codex review gate`) in exact order.
   - Add step `Test the mutation test runner` immediately after `Test the Codex review gate`:

```yaml
      - name: Test the mutation test runner
        run: python3 -I -m unittest discover -s scripts/tests -p test_run_mutation_tests.py -v
```

   - Remove the `Qualify verifier mutation runtime` step from `dotnet-verification`.

### 3. `scripts/run-mutation-tests.py`

CLI interface (Python standard library only):

```text
python3 scripts/run-mutation-tests.py [--start-dir DIR] [--pattern GLOB] [--workers N] [--in-place]
```

- Defaults: `--start-dir tests/Parchwell.Verifier.Tests/Mutation`, `--pattern test_c5_*.py`, `--workers` defaults to `os.cpu_count() or 1` (clamped to `min(workers, len(classes))` after discovery).
- Exit codes:
  - `0`: discovery found >= 1 test with 0 load errors; every discovered test class exited `0`, ran the exact discovered method count for that class, and reported `0` skipped tests.
  - `1`: discovery found `0` tests or any `_FailedTest` load/syntax error, or any worker subprocess exited non-zero, reported a ran-test count differing from its discovered count, or reported any skipped test.
  - `2`: usage/argument error (unknown option, non-integer or `<= 0` `--workers`, missing or non-directory `--start-dir`, or missing `git` when not `--in-place`).
- Output format:
  - Header: `run-mutation-tests: discovered <total_tests> tests in <total_classes> classes; running with <workers> workers`
  - Per completed class: `[<done>/<total_classes>] PASS <module>.<Class> (<ran>/<expected> tests, <elapsed_s:.2f>s)` or `[<done>/<total_classes>] FAIL <module>.<Class> (<reason>, <elapsed_s:.2f>s)`
  - Failure detail: prints failing class stdout and stderr (if any) before returning `1`.
  - Summary: `run-mutation-tests: PASS <total_tests> tests in <total_classes> classes (<wall_s:.2f>s)` or `run-mutation-tests: FAIL <failed_count> of <total_classes> classes failed (<wall_s:.2f>s)`.

---

## Requirements

- **R1 (`B10FinalSweepHandlerTests` shard).** WHEN `scripts/dotnet-test-shards.tsv` is parsed by `scripts/verify-dotnet.sh` and `scripts/check-dotnet-matrix.py`, THEN `Parchwell.Verifier.Tests` has shard `b10-final-sweep` containing `Parchwell.Verifier.Tests.Component.B10FinalSweepHandlerTests`, `.github/workflows/dotnet-verification.yml` runs `Parchwell.Verifier.Tests--b10-final-sweep` in `dotnet-tests`, and `Parchwell.Verifier.Tests--rest` excludes `B10FinalSweepHandlerTests` while still running `mutation_only_build`, `mutation_only_test`, `full_suite_build`, and `full_suite_test` (`scripts/verify-dotnet.sh` lines 625-636).
- **R2 (Parallel `mutation-qualification` job and aggregation).** WHEN `.github/workflows/dotnet-verification.yml` triggers, THEN `mutation-qualification` runs in parallel with `dotnet-tests`, `worker-images`, and `build-file-gate`, and `dotnet-verification` (`needs: [dotnet-tests, worker-images, build-file-gate, mutation-qualification]`, `if: always()`) passes `"mutation-qualification=$MUTATION_QUALIFICATION_RESULT"` to `scripts/check-dotnet-matrix.py`, failing `.NET verification` whenever `mutation-qualification` does not finish with `success`.
- **R3 (Gate G3 ordering).** WHEN `mutation-qualification` runs, THEN its first step after `actions/checkout` (`fetch-depth: 0`) is `Reject weakened mutation gate inputs` running `python3 -I scripts/gate-route.py --gate G3 -- python3 -I scripts/mutation-gate-inputs.py check ...` before any step that executes files outside `scripts/`; AND `dotnet-verification` preserves its existing `Reject weakened mutation gate inputs` (G3) and `Check verifier tests against main` (G2) ordering unchanged.
- **R4 (Fail-closed `unittest` discovery).** WHEN `scripts/run-mutation-tests.py` starts, THEN it discovers test classes under `--start-dir` matching `--pattern` using `unittest.defaultTestLoader.discover`, capturing inherited `TestCase` subclasses; IF discovery yields `0` tests or any `unittest.loader._FailedTest` instance, THEN it prints the failure to stderr and exits `1` without launching workers.
- **R5 (CLI validation).** WHEN `scripts/run-mutation-tests.py` receives an unknown flag, a `--start-dir` that is not an existing directory, or a `--workers` value that is not a positive integer, THEN it prints an error message to stderr and exits `2`.
- **R6 (Isolated parallel worker clones and scheduling).** WHEN `scripts/run-mutation-tests.py` runs in default mode (without `--in-place`), THEN it resolves `git rev-parse --path-format=absolute --git-common-dir` and `HEAD` (and `refs/remotes/origin/main` if present), creates `W` temporary shared git clones (`git clone --shared --no-checkout`, detached checkout at `HEAD`, updating `refs/remotes/origin/main` when present, and syncing any modified, deleted, or untracked working-tree paths from `git status --porcelain -z`), schedules classes slow-first (`ConsumerTargetBridgeTests`, `SyntheticC06SourceTests`, `C04RunnerTransitionTests`, `RenewalV2Tests`, `QualificationTests`, `SyntheticC04SourceTests`, `RunnerTests`, `AggregationTests`, then descending by test count and class name) across `W` worker threads, runs each class in its assigned worker clone via `python3 -m unittest <module>.<Class> -v` with `PYTHONPATH` prepending `<clone>/<start-dir>`, and cleans up all temporary clones on exit. With `--in-place`, workers execute against the repository root directly without cloning.
- **R7 (Per-class completeness and skip rejection).** WHEN each class subprocess finishes, THEN `scripts/run-mutation-tests.py` requires `returncode == 0`, parses `Ran (\d+) tests? in ` from stderr requiring `ran == expected_count[class]`, and rejects any `OK (skipped=...)` or `skipped=` in the unittest summary line; ANY non-zero exit code, missing summary line, count mismatch, or skipped test causes `scripts/run-mutation-tests.py` to report the failure and exit `1`.
- **R8 (Qualification stop on test failure).** WHEN `scripts/run-mutation-tests.py` exits non-zero in `Qualify verifier mutation runtime`, THEN `set -euo pipefail` fails the step before `c5_runtime.py check` runs; WHEN it exits `0`, THEN `c5_runtime.py check` runs with `--head "$PARCHWELL_HEAD_SHA"` (adding `--base "$PARCHWELL_BASE_SHA"` only when `PARCHWELL_EVENT == pull_request`).
- **R9 (Contract tests and documentation alignment).** WHEN `.github/workflows/dotnet-verification.yml` and `scripts/dotnet-test-shards.tsv` change, THEN:
  - `scripts/test-verify-dotnet.sh` updates line 207 (`-eq 10`), line 235 (`Shards: b10-verify-a b10-verify-b b10-final-sweep rest`), and lines 381 and 425 (including `--project Parchwell.Verifier.Tests --shard b10-final-sweep` in the mutation-only and full-suite skip checks);
  - `scripts/tests/test_gate_route.py` updates `AGGREGATE_RUN` to include `"mutation-qualification=$MUTATION_QUALIFICATION_RESULT"` and updates `mutants()` so `M2` uniquely targets `dotnet-verification`'s G3 step while adding an equivalent mutant (`M11`) for `mutation-qualification`'s G3 step (`violations()` check for `-I` in both jobs);
  - `infra/scripts/phase/tests/test_workflow.py` updates `BASE_WORKFLOWS['.github/workflows/dotnet-verification.yml']` to the final workflow SHA-256 and appends `, and the CI parallelization of issue #784` to the comment above `BASE_WORKFLOWS`;
  - `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py` (`RequiredCheckIntegrationTests` lines 77-135) updates `invoke_step` and `assert_c5_discovery` to read `workflow['jobs']['mutation-qualification']`, verify `mutation-qualification` is in `workflow['jobs']['dotnet-verification']['needs']` and `workflow['jobs']['dotnet-verification']['name'] == '.NET verification'`, fail discovery in the stub on `*run-mutation-tests.py`, and assert `--start-dir tests/Parchwell.Verifier.Tests/Mutation` and `--pattern` matching the four `test_c5_*.py` modules while retaining every existing test method and failure/flag assertion;
  - `docs/engineering/dotnet-verification.md` updates "Hosted CI and completion" to document the `Mutation runtime qualification` job, Gate G3 before running `scripts/run-mutation-tests.py` and `c5_runtime.py check`, `dotnet-verification` aggregating `mutation-qualification`, and `Test the mutation test runner`.
- **R10 (Runner unit test wiring in CI).** WHEN `dotnet-verification` runs its script tests, THEN step `Test the mutation test runner` executes `python3 -I -m unittest discover -s scripts/tests -p test_run_mutation_tests.py -v` after `Test the Codex review gate`.

---

## Invariants and safety rules

- Required status check names in `main-protection` (`.NET verification`, `Lifecycle verification`, `Codex review gate`) and workflow triggers (`pull_request`, `push` on `main`, `merge_group`, `workflow_dispatch`) stay unchanged (`AGENTS.md` hard safety rule 8).
- No job in `.github/workflows/dotnet-verification.yml` requests Azure credentials (`id-token: write` or `azure/login@`) or uses `parchwell-scenarios` (`AGENTS.md` hard safety rules 3, 8, 9).
- All 598 tests across all 78 discovered `test_c5_*.py` classes and all `.NET` tests in `Parchwell.Verifier.Tests` run without dropping, skipping, or weakening assertions.
- Gate G2 routing (`docs/agents/factory-implementation.md` "Gate routing"): because `RequiredCheckIntegrationTests` in `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py` updates its target job and command to match the workflow refactor while preserving every test method and assertion, `scripts/check-verifier-tests.py` (G2) will report `changed-test-dependency` / `changed-test-body` on those 3 tests. On `pull_request`, `scripts/gate-route.py --gate G2` prints `G2 REPORT ROUTED-TO-HARI` and exits `0`; on `merge_group`, Hari's approval of the pull request head (already required because this pull request modifies Hari-only class H2 paths `.github/workflows/dotnet-verification.yml` and `scripts/*`) satisfies both `main-protection` and `gate-route.py --gate G2`.
- None of the files changed are C5 mutation qualification inputs (`c5_runtime.py` lines 568-613), so `c5_runtime.py check` reports `not_applicable` on the pull request and `qualified` on `main`.

---

## Test map

| Req | Test / check | Inputs & boundaries | Literal expected outcome |
|---|---|---|---|
| R1 | `bash scripts/test-verify-dotnet.sh` | Repo `scripts/dotnet-test-shards.tsv` with 10 Verifier rows (`b10-verify-a`, `b10-verify-b`, `b10-final-sweep`) | Exit `0`; `shard_rest` sees 10 `Parchwell.Verifier.Tests.Component` classes; `shard_unknown` prints `Shards: b10-verify-a b10-verify-b b10-final-sweep rest`; `b10-final-sweep` runs no mutation-only or full-suite build/test |
| R1 | `python3 -I -m unittest discover -s scripts/tests -p test_check_dotnet_matrix.py -v` | Matrix checker tests | Exit `0`, all cases pass |
| R2, R3 | `python3 -I -m unittest discover -s scripts/tests -p test_gate_route.py -v` | Real `.github/workflows/dotnet-verification.yml` | Exit `0`; `violations()` returns `[]`; `test_workflow_contract` and all 11 mutants (`M1`-`M11`) pass with 1 violation each |
| R3 | `python3 -I -m unittest discover -s scripts/tests -p test_mutation_gate_inputs.py -v` | Real `.github/workflows/dotnet-verification.yml` | Exit `0`; `WorkflowStepTests.test_t17_step_text_and_placement` passes |
| R3 | `python3 -I -m unittest discover -s scripts/tests -p test_check_verifier_tests.py -v` | Real `.github/workflows/dotnet-verification.yml` | Exit `0`; `test_t50_workflow_wiring` passes |
| R2 | `python3 -m unittest discover -s scripts/tests -p test_codex_review_gate.py -v` | Real `.github/workflows/dotnet-verification.yml` | Exit `0`; `test_workflow_job_contract` passes |
| R4 | `test_run_mutation_tests.py::test_discovers_inherited_classes_and_sorts_slow_first` | Temp dir with base `TestCase` and subclass inheriting `test_*` | Exit `0`; both classes discovered and executed; `OK` |
| R4 | `test_run_mutation_tests.py::test_empty_discovery_exits_one` | Empty temp dir (0 matching test files) | Exit `1`; error mentions 0 tests |
| R4 | `test_run_mutation_tests.py::test_import_error_exits_one` | Temp dir with `test_c5_bad.py` containing syntax/import error (`_FailedTest`) | Exit `1`; workers not launched |
| R5 | `test_run_mutation_tests.py::test_invalid_cli_arguments_exit_two` | `--workers 0`, `--workers -1`, `--workers abc`, nonexistent `--start-dir`, `--unknown-flag` (subtests) | Each subtest exits `2` |
| R6 | `test_run_mutation_tests.py::test_parallel_shared_clones_isolate_git_worktree_and_origin_main` | Temp git repo with `refs/remotes/origin/main` and 2 `test_c5_*.py` classes that concurrently run `git worktree add`, write objects, and resolve `origin/main` with `--workers 2` | Exit `0`; both classes pass; source `.git/worktrees` untouched; temp clones deleted |
| R6 | `test_run_mutation_tests.py::test_dirty_working_tree_synced_to_shared_clones` | Temp git repo with uncommitted modified tracked file, deleted tracked file, and untracked file, run with `--workers 2` | Exit `0`; workers observe modified/untracked files and absence of deleted file |
| R7 | `test_run_mutation_tests.py::test_failing_test_exits_one` | Synthetic test class with `assertEqual(1, 2)` | Exit `1`; prints failing class diagnostic |
| R7 | `test_run_mutation_tests.py::test_skipped_test_rejected_exits_one` | Synthetic test class with `@unittest.skip("skip")` | Exit `1`; rejects skipped test |
| R7 | `test_run_mutation_tests.py::test_count_mismatch_rejected_exits_one` | Synthetic run where subprocess reports `Ran 1 test` when `2` expected | Exit `1`; reports count mismatch |
| R8 | `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py::RequiredCheckIntegrationTests` | Real `.github/workflows/dotnet-verification.yml` with stub `python3` for `pull_request`, `push`, `workflow_dispatch`, `fail_discovery=True`, `fail_check=True` | All 3 test methods pass; discovery failure stops before `c5_runtime.py check` |
| R9 | `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py' -v` | Updated `BASE_WORKFLOWS` SHA-256 in `infra/scripts/phase/tests/test_workflow.py` | Exit `0` |
| R10 | `test_run_mutation_tests.py::test_workflow_runs_runner_unit_tests` | Real `.github/workflows/dotnet-verification.yml` | Asserts `Test the mutation test runner` step runs `python3 -I -m unittest discover -s scripts/tests -p test_run_mutation_tests.py -v` in `dotnet-verification` |

---

## Deployment assumptions

None. (Standard GitHub-hosted `ubuntu-24.04` runners provide `git`, Python 3.12 via `install-tools.sh`, and multi-core `os.cpu_count()`; `scripts/run-mutation-tests.py` functions with `--workers 1` as well as `>= 2`.)

---

## Acceptance commands

1. `bash scripts/test-verify-dotnet.sh` -> exit `0`.
2. `python3 -I -m unittest discover -s scripts/tests -p test_gate_route.py -v` -> exit `0`.
3. `python3 -I -m unittest discover -s scripts/tests -p test_mutation_gate_inputs.py -v` -> exit `0`.
4. `python3 -I -m unittest discover -s scripts/tests -p test_check_verifier_tests.py -v` -> exit `0`.
5. `python3 -I -m unittest discover -s scripts/tests -p test_check_dotnet_matrix.py -v` -> exit `0`.
6. `python3 -I -m unittest discover -s scripts/tests -p test_run_mutation_tests.py -v` -> exit `0`.
7. `python3 -m unittest discover -s scripts/tests -p test_codex_review_gate.py -v` -> exit `0`.
8. `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py' -v` -> exit `0`.
9. `python3 scripts/run-mutation-tests.py --start-dir tests/Parchwell.Verifier.Tests/Mutation --pattern 'test_c5_*.py'` -> exit `0`, reports all 598 tests in 78 classes passed with 0 skipped.
10. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --base origin/main` -> exit `0`, `{"status": "not_applicable", "reasons": []}`.
11. `python3 -I scripts/check-verifier-tests.py --base origin/main --head HEAD` -> diagnostic check confirming only the 3 expected `RequiredCheckIntegrationTests` entries in `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py` appear.
12. `npm run check:docs` (after staging `docs/engineering/dotnet-verification.md`) -> exit `0`, 0 warnings on changed files.
13. Hosted pre-merge gates on the pull request head: `.NET verification`, `Lifecycle verification`, and `Codex review gate` pass (with Hari's PR-head approval clearing both `main-protection` and G2 routing on `merge_group`).

---

## Plan-check questions (`docs/agents/factory.md` "Item lifecycle" step 1)

- **(a) Effort scaling with runtime unknowns:** None. `scripts/run-mutation-tests.py` executes the finite committed set of `test_c5_*.py` classes (78 classes, 598 tests on `main` at `3e91b3b7e5d3b97c902f7c45accc42a7b16334f7`) across a fixed worker pool (`os.cpu_count()`), and `dotnet-tests` runs the finite shards in `scripts/dotnet-test-shards.tsv`.
- **(b) Stricter than parent plan:** Not applicable (no parent plan). `scripts/run-mutation-tests.py` additionally rejects any skipped test and any per-class ran-count mismatch against discovery so parallel execution cannot drop tests silently.
- **(c) Dependencies outside `main` and the pull request:** None. All checks run against files on `main` or introduced by this pull request.
- **(d) Routes depended on (read on `main` at `3e91b3b7e5d3b97c902f7c45accc42a7b16334f7`):**
  1. `.NET verification` / `scripts/check-dotnet-matrix.py` (`.github/workflows/dotnet-verification.yml` lines 158-202; `scripts/check-dotnet-matrix.py` lines 179-359): accepts arbitrary `<job>=<result>` arguments (lines 36-48, 181-183) and reads `scripts/dotnet-test-shards.tsv` directly (lines 92-128, 208-329) to validate the new `b10-final-sweep` shard and `mutation-qualification=success`.
  2. `scripts/verify-dotnet.sh` (lines 110-202, 624-636): reads `scripts/dotnet-test-shards.tsv` directly and routes `--shard b10-final-sweep` via `--filter-class` while keeping mutation-only and full-suite builds/tests on `--shard rest`.
  3. Gate G3 (`scripts/mutation-gate-inputs.py` lines 76-80, 404-418; `scripts/gate-route.py` lines 228-291): inspects `stryker-c5-config.json`, `c5-runtime-qualification.json`, `c5-fast-suite-excluded.json`, and `Parchwell.Verifier.Tests.csproj` (none modified by this PR), so G3 passes; `scripts/tests/test_mutation_gate_inputs.py` (`WorkflowStepTests`, lines 547-593) inspects `jobs.dotnet-verification` in `.github/workflows/dotnet-verification.yml`, which keeps `Reject weakened mutation gate inputs` and `Test the mutation gate input check` intact.
  4. Gate G2 (`scripts/check-verifier-tests.py` lines 114-149, 1092-1187; `scripts/gate-route.py` lines 228-291): checks `tests/Parchwell.Verifier*/`; updating `RequiredCheckIntegrationTests` in `test_c5_runtime.py` triggers G2 `ROUTED-TO-HARI` on `pull_request` (exit `0`) and passes on `merge_group` once Hari approves the PR head (required anyway for H2 paths); `scripts/tests/test_check_verifier_tests.py` (`test_t50_workflow_wiring`, lines 625-641) checks step order inside `jobs.dotnet-verification`, which stays intact.
  5. Gate G4 (`build-file-gate` in `.github/workflows/dotnet-verification.yml` lines 120-157): checks `*.csproj`, `*.sln*`, `packages.lock.json` (none modified), so G4 passes.
  6. `scripts/tests/test_gate_route.py` (`WorkflowContractTests`, lines 253-405): updated by R9 (`AGGREGATE_RUN` and `M2`/`M11`) so `violations()` and `mutants()` pass on the new workflow.
  7. `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` (`input_maps`, lines 568-613): does not include `.github/workflows/dotnet-verification.yml`, `scripts/*`, `infra/scripts/*`, `docs/engineering/*`, or Python test files `test_c5_*.py` (line 591), so `c5_runtime.py check` returns `not_applicable` on `pull_request` and `qualified` on `main`.
  8. `Lifecycle verification` (`infra/scripts/lifecycle/check-offline.sh` lines 72-127; `infra/scripts/tests/test_tools_offline.py` lines 72-85, 154-197; `infra/scripts/tests/test_phase_bridge.py` lines 1-5; `infra/scripts/phase/tests/test_workflow.py` lines 865-877, 1004-1007): triggers and Azure-identity rules remain satisfied, and `BASE_WORKFLOWS['.github/workflows/dotnet-verification.yml']` is updated by R9.
  9. `Codex review gate` (`.github/workflows/dotnet-verification.yml` lines 287-305; `scripts/tests/test_codex_review_gate.py` lines 1210-1235): `on` triggers and `codex-review-gate` job remain untouched.
  10. `scripts/test-verify-dotnet.sh` (lines 194-208, 235, 381-429): updated by R9 to expect 10 `Parchwell.Verifier.Tests.Component` classes and `b10-final-sweep`.
  11. `docs-advisory.yml` / `npm run check:docs` (`docs/engineering/documentation-checks.md` lines 1-30): documentation scan on `docs/engineering/dotnet-verification.md` and `items/784/plan-ci-parallelization.md`.

---

## Sources

- `.github/workflows/dotnet-verification.yml` (lines 1-371) on `main` at `3e91b3b7e5d3b97c902f7c45accc42a7b16334f7`
- `scripts/dotnet-test-shards.tsv` (lines 1-17)
- `scripts/verify-dotnet.sh` (lines 110-202, 624-636)
- `scripts/check-dotnet-matrix.py` (lines 179-359)
- `scripts/gate-route.py` (lines 228-291)
- `scripts/mutation-gate-inputs.py` (lines 76-80, 404-418)
- `scripts/check-verifier-tests.py` (lines 114-149, 1092-1187)
- `scripts/test-verify-dotnet.sh` (lines 194-270, 375-445)
- `scripts/tests/test_gate_route.py` (lines 253-405)
- `scripts/tests/test_mutation_gate_inputs.py` (lines 547-593)
- `scripts/tests/test_check_verifier_tests.py` (lines 625-641)
- `scripts/tests/test_codex_review_gate.py` (lines 1210-1235)
- `infra/scripts/phase/tests/test_workflow.py` (lines 865-877, 1004-1007)
- `infra/scripts/lifecycle/check-offline.sh` (lines 72-127)
- `infra/scripts/tests/test_tools_offline.py` (lines 72-85, 154-197)
- `tests/Parchwell.Verifier.Tests/Component/B10FinalSweepHandlerTests.cs` (lines 8-12)
- `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py` (lines 77-135, 3250-3299, 5004-5045, 5572-5618, 6171-6205)
- `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` (lines 568-613, 2853-2882)
- `docs/engineering/dotnet-verification.md` (lines 67, 173-189)
- `docs/agents/factory-implementation.md` (lines 71-78)
- GitHub Actions run `47633193681` job timings (`gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47633193681/jobs?per_page=100`, read 2026-12-06)

---

## Stop rule

The implementer stops and hands off under `AGENTS.md` GOVERNANCE "Handoffs" whenever implementation needs to change a contract, a requirement, or the scope above.

---

## Open questions for Hari

None.
