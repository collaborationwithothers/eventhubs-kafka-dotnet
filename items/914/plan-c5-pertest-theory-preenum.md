# Contract-grade plan: Disable theory pre-enumeration in mutation-only verifier tests (`c5-pertest-theory-preenum`)

This plan disables xUnit.net theory pre-enumeration inside the mutation-only verifier test build by adding `tests/Parchwell.Verifier.Tests/xunit.runner.json` (`preEnumerateTheories: false`) gated on `ParchwellVerifierMutationOnly == 'true'`, keeping Stryker's default concurrency of `2`. Based on hosted sizing runs `50338204007` and `50338209297`, this reduces per-test coverage capture by `5.66x` to `9.48x` and cuts the slowest shard (`phase-candidate-codec-p2`) from `4,029.0 s` to `2,311.6 s` with `0` disagreements across `1,013` matched mutant identities. Raising concurrency to `4` is excluded because it introduced `33` spurious `Survived -> Timeout` regressions and slowed `phase-candidate-codec-p2` by `9.2 m`.

- **Issue:** `#914`
- **Pull request name:** `c5-pertest-theory-preenum`
- **Revision:** `r2`
- **Base commit (`main`):** `05cca2dd74dcaf2553fcff49819e0a5553e1059e`
- **Estimated size (estimate, 2026-12-18):** `8` files changed/created, approximately `130` to `180` lines changed (excluding mechanical hash entries inside `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`).

## Goal and authority

Goal: Reduce the fixed `perTest` coverage-capture bottleneck in the single-workflow verifier mutation suite (`verifier-c5-mutation.yml`) by disabling xUnit.net theory pre-enumeration only when `ParchwellVerifierMutationOnly == 'true'`, while preserving mutant-testing accuracy, fail-closed qualification and scoped-run guards, and normal `dotnet test` discovery behavior outside mutation builds.

Authorities in creation order:

1. Issue `#914` [comment 7713673201](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914#issuecomment-7713673201) (Hari's `A -> C -> B` Option B investigation direction).
2. Issue `#914` [comment 7814364461](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914#issuecomment-7814364461) (Option A post-merge acceptance on `main`, run `50021287113`, `76/76` jobs passed in `72.7 m`, slowest shard `phase-candidate-codec-p2` at `4,270.9 s`).
3. Issue `#914` [comment 7846568852](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914#issuecomment-7846568852) (Hari's approval to run two 3-shard hosted sizing diagnostics `S1` and `S2` on `main` via `.github/workflows/verifier-c5-sizing.yml`).
4. Issue `#914` [comment 7847902854](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914#issuecomment-7847902854) (Hosted sizing findings: `S1` [run 50338204007](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/50338204007) validated `preEnumerateTheories: false` at `concurrency: 2` with `0 / 1,013` disagreements and `0` relay-ack/`Dubious` warnings; `S2` [run 50338209297](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/50338209297) rejected `concurrency: 4` due to `33` spurious `Survived -> Timeout` regressions and slower `phase-candidate-codec-p2`).

## Scope

Files allowed to be created or changed (1 pull request):

1. `tests/Parchwell.Verifier.Tests/xunit.runner.json` (new).
2. `tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj` (edit).
3. `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` (edit).
4. `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py` (edit).
5. `tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py` (edit).
6. `tests/Parchwell.Verifier.Tests/Mutation/test_c5_scoped.py` (edit).
7. `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` (renew via `c5_runtime.py renew`).
8. `docs/operations/verifier-mutation.md` (edit).

Paths that must NOT change:

- `src/` (no production code or verifier logic changes).
- `.github/workflows/` (no workflow changes; `verifier-c5-mutation.yml` already runs at Stryker's default concurrency of `2` on 4-vCPU `ubuntu-24.04` runners).
- `.config/dotnet-tools.json` (Stryker.NET stays pinned at `5.2.0`).
- `tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json` (no config key or threshold changes; `coverage-analysis` stays `perTest`, no `concurrency` key added).
- `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py` (no runner logic, target table, or cut changes).
- `tests/Parchwell.Verifier.Tests/Mutation/c5-fast-suite-excluded.json` (no exclusion list changes).
- `results/` and `scenarios/` (no verdict or scenario changes).

Note on merge routing: Because `tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj` changes with a non-allowlisted `<None>` line, Gate G4 (`scripts/build-file-gate.py`) flags `unlisted-line`. Because `tests/Parchwell.Verifier.Tests/xunit.runner.json` is not an allowed path under Gate G2 (`scripts/check-verifier-tests.py:1284-1289`, regression test `scripts/tests/test_check_verifier_tests.py:330-332`), Gate G2 flags `unchecked-file` on that file. Under `scripts/gate-route.py:17-37` and `docs/agents/factory-merge-autonomy.md` ("Merge autonomy"), on `pull_request` both gates report `ROUTED-TO-HARI` (exit `0`), and on `merge_group` both pass only after Hari approves the exact PR head commit. Therefore Hari approves and merges this pull request. This plan does not widen Gate G2 or Gate G4.

## External contracts

1. `tests/Parchwell.Verifier.Tests/xunit.runner.json` (exact UTF-8 JSON content):
   ```json
   {
     "$schema": "https://xunit.net/schema/current/xunit.runner.schema.json",
     "preEnumerateTheories": false
   }
   ```
   Verified behavior: xUnit.net v3 `4.0.2` (`xunit.v3.mtp-v2`, `Directory.Packages.props:7`) reads `xunit.runner.json` from the test assembly output directory. Setting `preEnumerateTheories` to `false` causes discovery to emit one test case per `[Theory]` method instead of one per data row (`9,204` -> `2,175` discovered tests in hosted runs `50338204007` and `50338209297`), while still executing all theory data rows during test execution (verified locally at `05cca2dd74dcaf2553fcff49819e0a5553e1059e` in macOS ARM64 Release fast-mode `dotnet test -- --report-xunit-xml`: `9,334` passed, `0` failed, `0` skipped both with and without `xunit.runner.json`).
2. `tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj`: inside the existing `<ItemGroup Condition="'$(ParchwellVerifierMutationOnly)' == 'true'">` element, add exact line:
   ```xml
    <None Include="xunit.runner.json" CopyToOutputDirectory="PreserveNewest" />
   ```
   Default non-mutation builds and IDE test discovery are unaffected.
3. `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py`: `project_closure(ref, names)` admits that exact `<None>` element on `TEST_PROJECT`, adds `'tests/Parchwell.Verifier.Tests/xunit.runner.json'` to `extra` (so `input_maps` tracks it inside `shared_inputs`), raises `ValueError('missing content')` if the file is absent from `names`, and raises `ValueError('unsupported content inclusion')` for any variant that alters the tag, `Include`, `CopyToOutputDirectory`, extra attributes, or parent `Condition`.
4. `tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py`: defines constant `XUNIT_RUNNER_CONFIG_PATH = 'tests/Parchwell.Verifier.Tests/xunit.runner.json'`, includes `(XUNIT_RUNNER_CONFIG_PATH, 'xunit.runner.json changed; full run required')` in `EXACT_GUARD_PATHS`, and checks tree membership before reading blobs in `verify_scoped_guards` so a guarded file absent at either `baseline_commit` or `commit` fails closed with its exact `reason` message instead of raising `subprocess.CalledProcessError`.
5. `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`: renewed via `c5_runtime.py renew` on the committed implementation head (keeping `budget_seconds` at `4500`, updating `shared_inputs` with `tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj` and `tests/Parchwell.Verifier.Tests/xunit.runner.json`, and recording their assessments citing runs `50338204007`, `50338209297`, and comment `7847902854`).

## Requirements

- **R1 (Mutation-only config file):** WHEN `tests/Parchwell.Verifier.Tests/xunit.runner.json` is committed, THEN it is strict JSON matching the exact external contract (`"$schema"` and `"preEnumerateTheories": false`).
- **R2 (Mutation-only MSBuild gating):** WHEN `Parchwell.Verifier.Tests.csproj` is built with `-p:ParchwellVerifierMutationOnly=true`, THEN `xunit.runner.json` is copied to the output directory. WHEN built without `ParchwellVerifierMutationOnly=true`, THEN `xunit.runner.json` is not included in the output directory.
- **R3 (Runtime closure acceptance and tracking):** WHEN `c5_runtime.project_closure(ref, names)` inspects `Parchwell.Verifier.Tests.csproj` containing `<None Include="xunit.runner.json" CopyToOutputDirectory="PreserveNewest" />` inside `<ItemGroup Condition="'$(ParchwellVerifierMutationOnly)' == 'true'">` AND `'tests/Parchwell.Verifier.Tests/xunit.runner.json'` is in `names`, THEN it succeeds and includes `'tests/Parchwell.Verifier.Tests/xunit.runner.json'` in the returned `extra` set (and therefore in `input_maps(ref)` `shared_inputs`).
- **R4 (Runtime closure rejection):** WHEN that element is present with `'tests/Parchwell.Verifier.Tests/xunit.runner.json'` absent from `names`, THEN `project_closure` raises `ValueError('missing content')`. WHEN any of the following differs -- tag is `'Content'` instead of `'None'`, `CopyToOutputDirectory` is not `'PreserveNewest'`, an extra attribute such as `Link` is added, or the parent `ItemGroup` `Condition` is not `"'$(ParchwellVerifierMutationOnly)' == 'true'"` -- THEN `project_closure` raises `ValueError('unsupported content inclusion')`.
- **R5 (Scoped acceptance fail-closed guard):** WHEN `c5_scoped.verify_scoped_guards` runs between `baseline_commit` and `commit` and `tests/Parchwell.Verifier.Tests/xunit.runner.json` differs in content OR exists at only one of the two commits, THEN it fails closed with message `'xunit.runner.json changed; full run required'`. WHEN `tests/Parchwell.Verifier.Tests/xunit.runner.json` is identical at both commits (or absent at both), THEN that guard passes.
- **R6 (Qualification renewal):** WHEN `c5_runtime.py renew --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --basis "<basis>"` runs on the PR commit containing `R1` to `R5` and `R7`, THEN it exits `0`, writes the updated `shared_inputs` (including `tests/Parchwell.Verifier.Tests/xunit.runner.json` and the updated `tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj`), preserves `budget_seconds: 4500`, and `c5_runtime.py check --base origin/main --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` exits `0` with `qualified`.
- **R7 (Documentation):** WHEN `docs/operations/verifier-mutation.md` is updated, THEN "Runtime qualification diagnostics" documents `tests/Parchwell.Verifier.Tests/xunit.runner.json` (`preEnumerateTheories: false` under `ParchwellVerifierMutationOnly`), cites hosted sizing runs `50338204007` and `50338209297` (recording why default concurrency `2` is retained and `4` was rejected), and "Target-scoped acceptance workflow" notes `xunit.runner.json` in the fail-closed guard list.

## Invariants and safety rules

- Hard safety rules of `AGENTS.md`: no workflow changes, no Azure credentials, no non-`main` workflow dispatch, no secrets.
- Verdict integrity: no edits to `scenarios/`, `results/`, `stryker-c5-config.json`, or thresholds.
- Existing-test rule (`plan-pr` rule 2): when an existing test's fixture is rejected by a new or tightened check in `c5_runtime.py` (`project_closure`) or `c5_scoped.py` (`verify_scoped_guards`), the implementer does exactly one of:
  - `(a)` changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises;
  - `(b)` where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce.
  This rule never permits removing a case, loosening an assertion, or changing a check. The PR implementation notes list each such change with the check that forces it, and cold review and Codex review check each listed change. Note: `test_c5_scoped.py:265-271` reads `EXACT_GUARD_PATHS` dynamically, so it automatically copies `xunit.runner.json` once R1 creates it.
- New Python tests in `test_c5_runtime.py` and `test_c5_scoped.py` must satisfy Gate G2 (`scripts/check-verifier-tests.py`): no `def __init__` on test classes, no module-level assignments outside imports/helpers allowed by existing files, no class docstrings, and no `if __name__ == '__main__':` blocks.
- Writing standards: ASCII punctuation only; no em or en dashes.
- Post-merge obligation (outside the PR merge): tracked in `## Deferred work` below.

## Deferred work

- **Post-merge full `verifier-c5-mutation.yml` acceptance run on `main`:**
  - **Evidence:** Complete `c5-summary-RUN_ID-ATTEMPT` artifact and `c5_campaign.py terminal` report on `main` after this PR merges.
  - **On verdict path / why deferral is permitted:** Not on a scenario verdict change in this PR, and `verifier-c5-mutation.yml` can only be dispatched against `main` (`AGENTS.md` hard safety rule 8), so it cannot execute before this PR merges.
  - **Responsible session or successor action:** The implementing session (or its handoff successor) dispatches `.github/workflows/verifier-c5-mutation.yml` (`ref=main`, `suite=fast`) after Hari merges this PR (requiring Hari's `## Approval` / `## Decision` or an approved plan authorization for the dispatch under `AGENTS.md` hard safety rule 8), downloads `c5-summary-RUN_ID-ATTEMPT`, runs `c5_campaign.py terminal`, and records the run link and result on issue `#914`.
  - **Execution stage and prerequisites:** Post-merge on `main`, after this PR merges and no conflicting mutation run is active.
  - **Workload bound and exhaustion action:** `76` shards, `4,500 s` per shard (`c5-runtime-qualification.json:2`, `docs/operations/verifier-mutation.md:37-42`), at most `4` reruns of failed jobs (`attempt 5` maximum, `docs/operations/verifier-mutation.md:42`). Exhaustion action: if incomplete or failing after `attempt 5`, open a fix issue and record the gap on `#914` (`docs/agents/factory-scenarios.md:20`).
  - **Completion evidence:** `summary.json` naming a `main` commit whose history includes the merge commit of this PR, reporting `measurement_complete: true` and `break_passed: true`.
  - **Gate blocked:** Evidence-pack publication for later scenario runs and target-scoped acceptance baseline eligibility under `verifier-c5-mutation-scoped.yml` (`docs/agents/factory-scenarios.md:20`).

## Enforced checks

1. `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` `project_closure`:
   - Admits `<None Include="xunit.runner.json" CopyToOutputDirectory="PreserveNewest" />` only when `project == TEST_PROJECT`, `element.tag == 'None'`, `element.get('Include') == 'xunit.runner.json'`, `set(element.attrib) == {'Include', 'CopyToOutputDirectory'}`, `element.get('CopyToOutputDirectory') == 'PreserveNewest'`, and `parents[element].attrib == {'Condition': "'$(ParchwellVerifierMutationOnly)' == 'true'"}`; otherwise raises `ValueError('unsupported content inclusion')`.
   - Requires `'tests/Parchwell.Verifier.Tests/xunit.runner.json' in names`; otherwise raises `ValueError('missing content')`.
   - Adds `'tests/Parchwell.Verifier.Tests/xunit.runner.json'` to `extra` (tracked in `shared_inputs`).
2. `tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py` `verify_scoped_guards`:
   - Adds `(XUNIT_RUNNER_CONFIG_PATH, 'xunit.runner.json changed; full run required')` to `EXACT_GUARD_PATHS`.
   - Checks path presence in `base_tree` and `head_tree` before calling `_git_blob`, rejecting missing-on-one-side or modified-content with `reason`.

## Test map

- **R1 & R2:** Verified in acceptance commands by parsing `tests/Parchwell.Verifier.Tests/xunit.runner.json`, building `Parchwell.Verifier.Tests.csproj` in both default mode (confirming `xunit.runner.json` is absent from output) and `-p:ParchwellVerifierMutationOnly=true` mode (confirming `xunit.runner.json` is present in output), and running `dotnet test` with `--report-xunit-xml` in both modes (confirming `0` failed, `0` skipped, and identical executed test-case count between default and mutation-only `preEnumerateTheories: false` runs on the same commit; full hosted `.NET verification` runs on Linux).
- **R3 & R4 (`tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py`):**
  - `test_xunit_runner_config_is_accepted_and_tracked_as_shared_input`: verifies `project_closure('HEAD', names)` returns `'tests/Parchwell.Verifier.Tests/xunit.runner.json'` in `extra` and `input_maps('HEAD')[0]` contains `'tests/Parchwell.Verifier.Tests/xunit.runner.json'`.
  - `test_xunit_runner_config_invalid_variants_are_rejected`: subtests for:
    - missing file from `names` -> `ValueError('missing content')`
    - `<Content Include="xunit.runner.json" ...>` -> `ValueError('unsupported content inclusion')`
    - wrong `Include="other.runner.json"` -> `ValueError('unsupported content inclusion')`
    - `CopyToOutputDirectory="Always"` -> `ValueError('unsupported content inclusion')`
    - extra attribute `Link="xunit.runner.json"` -> `ValueError('unsupported content inclusion')`
    - parent `Condition` changed to `"'$(ParchwellVerifierMutationOnly)' == 'false'"` (or unconditioned `<ItemGroup>`) -> `ValueError('unsupported content inclusion')`
- **R5 (`tests/Parchwell.Verifier.Tests/Mutation/test_c5_scoped.py`):**
  - Existing `test_fail_closed_guards_reject_unqualified_drifts_and_allow_declarative_table_addition` automatically copies `XUNIT_RUNNER_CONFIG_PATH` via `EXACT_GUARD_PATHS` (line 267); add guard mutation tuple `('xunit runner config', c5_scoped.XUNIT_RUNNER_CONFIG_PATH, b'{}\n', 'xunit.runner.json changed')`.
  - Add `test_missing_guarded_file_at_baseline_fails_closed_with_reason`: removes `tests/Parchwell.Verifier.Tests/xunit.runner.json` at `base_sha`, commits it at `head_sha`, and asserts `verify_scoped_guards` rejects with `'xunit.runner.json changed; full run required'` (not `CalledProcessError`).
- **R6:** Verified by `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base origin/main --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` exiting `0`.
- **R7:** Verified by `npm run check:docs` with no new warnings in `docs/operations/verifier-mutation.md`.

## Deployment assumptions

None. Live behavior of `xunit.runner.json` (`preEnumerateTheories: false`) with `xunit.v3.mtp-v2` `4.0.2` and Stryker.NET `5.2.0` on hosted 4-vCPU `ubuntu-24.04` runners was directly measured before planning:

- Hosted run `50338204007` (`S1`, `concurrency: 2`, `2026-12-18`): `a01` `386.0 s` (`188.6 s` cov, `0/73` diffs), `phase` `1,636.7 s` (`211.7 s` cov, `0/301` diffs), `phase-candidate-codec-p2` `2,311.6 s` (`169.4 s` cov, `0/639` diffs); `0` relay-ack or `Dubious` warnings across all `3` jobs.
- Hosted run `50338209297` (`S2`, `concurrency: 4`, `2026-12-18`): `11` spurious `Survived -> Timeout` regressions in `phase`, `22` in `phase-candidate-codec-p2`, and `phase-candidate-codec-p2` regressed to `2,864.3 s`; therefore `concurrency` stays at default `2`.

## Plan-check questions

- **(a) Steps whose effort scales with a runtime count:** None in this pull request. All unit tests, documentation checks, qualification checks, and builds are bounded. The subsequent post-merge full acceptance run on `main` (`verifier-c5-mutation.yml`) is bounded at `76` shards with `4,500 s` per shard.
- **(b) Where stricter than parent:** `c5_runtime.py` `project_closure` admits only the exact `<None Include="xunit.runner.json" CopyToOutputDirectory="PreserveNewest" />` element under `ParchwellVerifierMutationOnly == 'true'` rather than a general content rule; `c5_scoped.py` adds `xunit.runner.json` to `EXACT_GUARD_PATHS` and checks tree presence before blob comparison so future changes fail closed instead of silently affecting untouched targets.
- **(c) External dependencies:** xUnit.net v3 `4.0.2` (`xunit.v3.mtp-v2`) reading `xunit.runner.json` with `preEnumerateTheories: false`, documented at https://xunit.net/docs/configuration-files#preEnumerateTheories (verified via `search_web` in the planning session) and confirmed on hosted `ubuntu-24.04` runners in runs `50338204007` and `50338209297`.
- **(d) Routes on `main` (`05cca2dd74dcaf2553fcff49819e0a5553e1059e`):**
  - `.github/workflows/dotnet-verification.yml:88` (`./scripts/verify-dotnet.sh`): default test stages omit `ParchwellVerifierMutationOnly=true` so `xunit.runner.json` is not copied there. However, `scripts/verify-dotnet.sh:476-523, 624-636` also runs `mutation_only_build` / `mutation_only_test` (`-p:ParchwellVerifierMutationOnly=true`) and `full_suite_build` / `full_suite_test` (`-p:ParchwellVerifierMutationOnly=true -p:ParchwellVerifierMutationFullSuite=true`) when `Parchwell.Verifier.Tests` is selected (with no shard or `rest`), and those stages copy and exercise `xunit.runner.json`.
  - `.github/workflows/dotnet-verification.yml:179` (`scripts/build-file-gate.py`, Gate G4): lines 39-42 and 62-63 show the `<None>` line in `Parchwell.Verifier.Tests.csproj` is not an allowlisted reference, so Gate G4 flags `unlisted-line` and routes via `scripts/gate-route.py:17-37` (`ROUTED-TO-HARI` on `pull_request`; fails on `merge_group` until Hari approves the exact PR head commit).
  - `.github/workflows/dotnet-verification.yml:212` and `:258-260` (`scripts/mutation-gate-inputs.py`, Gate G3): lines 16-48 show G3 compares `stryker-c5-config.json`, `c5-runtime-qualification.json` (`budget_seconds`), `c5-fast-suite-excluded.json`, and `<Compile Remove=...>`; none of those change, so G3 passes.
  - `.github/workflows/dotnet-verification.yml:228-233` (`run-mutation-tests.py` and `c5_runtime.py check`): `c5_runtime.py` `project_closure` (lines 743-753) is updated by R3/R4 and `c5-runtime-qualification.json` is renewed by R6 so both steps pass.
  - `.github/workflows/dotnet-verification.yml:265` (`scripts/check-verifier-tests.py`, Gate G2): `scripts/check-verifier-tests.py:1284-1289` (and regression test `scripts/tests/test_check_verifier_tests.py:330-332`) flags `tests/Parchwell.Verifier.Tests/xunit.runner.json` as `unchecked-file`. Standalone `check-verifier-tests.py` exits `1` with that single finding (and `0` findings on the Python test edits). Via `scripts/gate-route.py:17-37`, `pull_request` reports `ROUTED-TO-HARI` (exit `0`) and `merge_group` passes once Hari approves the exact PR head commit.
  - `.github/workflows/verifier-c5-mutation.yml` and `.github/workflows/verifier-c5-mutation-scoped.yml`: `c5_scoped.py` (lines 38-49 and 352-360) is updated by R5 to guard `xunit.runner.json`; after merge, the full `verifier-c5-mutation.yml` run in `## Deferred work` is required before scoped runs use the new baseline (`docs/agents/factory-scenarios.md:20`). Note: `docs/agents/factory-scenarios.md:20` lists `any .csproj` and does not name `xunit.runner.json`, which is acceptable here because `Parchwell.Verifier.Tests.csproj` changes in this PR and `c5_scoped.py` enforces the guard directly.
- **(e) Check input sources:**
  - `c5_runtime.py` `project_closure`: checks XML tag, attributes, and parent `Condition` against hardcoded constants (`'None'`, `'xunit.runner.json'`, `'CopyToOutputDirectory'`, `'PreserveNewest'`, `"'$(ParchwellVerifierMutationOnly)' == 'true'"`), and verifies path presence against the git tree listing `names`.
  - `c5_scoped.py` `verify_scoped_guards`: checks path presence and blob equality against the constant path `XUNIT_RUNNER_CONFIG_PATH` across the independently supplied `baseline_commit` and `commit`.
  - Neither check reads expected values or rules from the judged data.

## Acceptance commands

1. `python3 scripts/run-mutation-tests.py --start-dir tests/Parchwell.Verifier.Tests/Mutation --pattern 'test_c5_*.py'` -> exit `0` (all tests pass, including new `test_c5_runtime.py` and `test_c5_scoped.py` cases). Note: on macOS, `LocalShardTests` / `LocalSampleTests` fail on `platform.platform()` mocks; CI runs on Linux.
2. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renew --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --basis "<basis citing runs 50338204007, 50338209297 and comment 7847902854>"` -> exit `0`.
3. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base origin/main --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` -> exit `0`, JSON status `qualified`.
4. `python3 -I scripts/mutation-gate-inputs.py check --base origin/main --head HEAD` -> exit `0`.
5. `python3 -I scripts/check-verifier-tests.py` -> exit `1` with exactly one finding: `unchecked-file` on `tests/Parchwell.Verifier.Tests/xunit.runner.json` (and zero findings on any `.py` or `.csproj` change); via `scripts/gate-route.py` on `pull_request` exits `0` with `ROUTED-TO-HARI`, and on `merge_group` exits `0` after Hari approves the exact PR head commit.
6. Build check: default build leaves `xunit.runner.json` absent from `bin/Release/net10.0/`; `-p:ParchwellVerifierMutationOnly=true` copies it to `bin/Release/net10.0/` and `dotnet test --project tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj -c Release -f net10.0 -p:ParchwellVerifierMutationOnly=true -- --report-xunit-xml --report-xunit-xml-filename results.xml` reports `0` failed, `0` skipped, and identical executed test-case count to a default-build run on the same commit (verified locally at `05cca2dd74dcaf2553fcff49819e0a5553e1059e`: `9,334` passed in both modes).
7. `npm run check:docs` -> exit `0` with no warnings introduced in `docs/operations/verifier-mutation.md`.
8. Hosted `.NET verification` check passes on final PR head (note Gate G2 `unchecked-file` on `xunit.runner.json` and Gate G4 `unlisted-line` on `Parchwell.Verifier.Tests.csproj` both route to Hari's approval of the exact head commit).

## Sources

- Repository files read at `05cca2dd74dcaf2553fcff49819e0a5553e1059e`:
  - `tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj` (lines 1-26)
  - `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` (lines 335-440, 703-805, 2290-2345, 5440-5480)
  - `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py` (lines 2135-2175, 2375-2415)
  - `tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py` (lines 1-100, 345-380)
  - `tests/Parchwell.Verifier.Tests/Mutation/test_c5_scoped.py` (lines 255-295, 365-400)
  - `docs/operations/verifier-mutation.md` (lines 1-160)
  - `.github/workflows/dotnet-verification.yml` (lines 83-93, 175-238, 260-270)
  - `scripts/mutation-gate-inputs.py` (lines 1-100)
  - `scripts/build-file-gate.py` (lines 1-80)
  - `scripts/check-verifier-tests.py` (lines 1-35)
- Official xUnit.net configuration docs: https://xunit.net/docs/configuration-files#preEnumerateTheories (verified via `search_web` on `2026-12-18`).
- Hosted sizing evidence: runs `50338204007` and `50338209297` on `ubuntu-24.04` (recorded in issue `#914` [comment 7847902854](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914#issuecomment-7847902854)).

## Reading list

```reading-list
base 05cca2dd74dcaf2553fcff49819e0a5553e1059e
change tests/Parchwell.Verifier.Tests/xunit.runner.json
change tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj
change tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py
change tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_scoped.py
change tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
change docs/operations/verifier-mutation.md
section tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj lines 20-26
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 385-396
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 703-805
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 2290-2345
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 5440-5480
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py lines 2135-2157
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py lines 2375-2415
section tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py lines 24-50
section tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py lines 352-380
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_scoped.py lines 265-278
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_scoped.py lines 365-400
section tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json lines 1-5
section docs/operations/verifier-mutation.md heading Runtime qualification diagnostics
section docs/operations/verifier-mutation.md heading Target-scoped acceptance workflow
section Directory.Packages.props lines 1-12
section .github/workflows/dotnet-verification.yml lines 84-93
section .github/workflows/dotnet-verification.yml lines 175-238
section .github/workflows/dotnet-verification.yml lines 255-270
section scripts/verify-dotnet.sh lines 476-523
section scripts/verify-dotnet.sh lines 624-636
section scripts/gate-route.py lines 15-40
section scripts/mutation-gate-inputs.py lines 16-48
section scripts/build-file-gate.py lines 39-66
section scripts/check-verifier-tests.py lines 1-22
section scripts/check-verifier-tests.py lines 1280-1295
section scripts/tests/test_check_verifier_tests.py lines 330-335
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/agents/factory-merge-autonomy.md heading Merge autonomy
section .config/dotnet-tools.json lines 1-12
section .github/workflows/verifier-c5-mutation-scoped.yml lines 1-20
section .github/workflows/verifier-c5-mutation.yml lines 1-20
section .github/workflows/verifier-c5-sizing.yml lines 1-20
section AGENTS.md heading Hard safety rules
section scripts/run-mutation-tests.py lines 1-20
section tests/Parchwell.Verifier.Tests/Mutation/c5-fast-suite-excluded.json lines 1-14
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py lines 135-148
section tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json lines 1-56
```

## Open questions for Hari

None.

## Stop rule

The implementer stops and hands off under `AGENTS.md` GOVERNANCE "Handoffs" if it needs to change any external contract, requirement, or scope listed above (including if any `.github/workflows/` file, `stryker-c5-config.json`, or `c5_workflow.py` edit appears necessary).
