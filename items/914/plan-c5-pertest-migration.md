# Plan: migrate C5 verifier mutation to Stryker 5.2.0, perTest coverage, and one workflow

Issue: [#914](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914). Plan name: `c5-pertest-migration`. This is the contract-grade plan for migrating the C5 verifier mutation gate across two ordered pull requests (`c5-pertest-sizing-prep` and `c5-pertest-single-workflow`) under docs/agents/factory.md "Item lifecycle" step 3.

Revision 3. Base: `main` at e94af625b5da777dccc6d65bb57d5e2333c73d1f. Line numbers below are on that commit.

Changes since Revision 2 (applying Hari's decisions `Q1a`, `Q2a`, `Q3b`, `Q4b` after `plan-check` [comment 7747744396](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914#issuecomment-7747744396) and [handoff 7747805260](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914#issuecomment-7747805260)):

- Align Section 4 heavy-static `TARGETS` / `PRIMARY_CUTS` / `-crossing` parity with `c5_workflow.py:627-649` (`len(PRIMARY_CUTS[key]) == count - 1`, giving `71` `suite: fast` shards + `1` `suite: full` probe = `72` measurement jobs in PR 1).
- Apply **Q1a** (`VerifierResultCodec.BuildOptionalRootFields()` made `internal` in `VerifierResultCodec.cs:1082` with a direct `[Fact]` test in `VerifierResultCodecTests.cs`, updated cohort pins, and required `source_sha` branch checkout in `verifier-c5-coverage-trial.yml`), **Q2a** (`budget_seconds` raised from `2,700` to `3,600`), **Q3b** (retire `c5_resize.py` and `test_c5_resize.py`), and **Q4b** (include 1 bounded `suite: full` probe job `phase-full-probe` in PR 1).
- Fix invalid `--project Parchwell.Verifier.Tests` and `--project Parchwell.ArchitectureTests` CLI arguments (`scripts/verify-dotnet.sh:91-106`), update PR 2 file estimate to `26 files changed or deleted`, resolve Section 12 open questions, and add missing `## Reading list` sections.

## 1. Goal and authority

Running the C5 verifier mutation gate with `coverage-analysis: off` on Stryker.NET `5.0.0` requires 450 physical shard jobs (`178 + 247 + 25`) across three workflows (`verifier-c5-mutation.yml`, `verifier-c5-mutation-companion.yml`, and `verifier-c5-mutation-companion2.yml`), forcing manual byte-offset span cutting when targets grow and queuing ~23 waves across GitHub Free's 20 concurrent Linux runners. This plan moves C5 verifier mutation to Stryker.NET `5.2.0` with `coverage-analysis: perTest` (keeping single-mutant isolated static-region runs on `off`), excludes `ProbeGate/ProbeGateHostTests.cs` from the `ParchwellVerifierMutationOnly` build after handling `TestChildStartInfo()` / `ProbeGateWatchdogChildTests` and the two `BuildOptionalRootFields()` `.cctor` mutants (`6193` and `6203`), and collapses all 35 targets into one workflow (`.github/workflows/verifier-c5-mutation.yml`) while retiring both companion workflows, `verifier-c5-coverage-trial.yml`, and `c5_companion_artifacts.py`.

Authorities, in creation order (docs/agents/factory.md "Item lifecycle" step 3):

1. Issue [#914](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914) Request 2 and Request 1 findings ([comment 7688889622](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914#issuecomment-7688889622), [comment 7692343239](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914#issuecomment-7692343239)).
2. Decision [7713673201](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914#issuecomment-7713673201) and dispatch approval [7725782112](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914#issuecomment-7725782112) authorizing the Stryker `5.2.0` `perTest` trial without `ProbeGate/ProbeGateHostTests.cs`, and its findings ([comment 7727034879](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914#issuecomment-7727034879), hosted run `49478565747`):
   - `Judge/PhaseJudge.cs` (`301` tested): `2,651.7 s` (`44.2 m`), `0` relay-ack timeouts, `0` `Dubious` tests, `0` status disagreements across `318` matched mutants vs `off` (`72.3 m` in run `49230523336`).
   - `VerifyRun/Consumer/Judgement/ConsumerJudgement.cs` (`1,247` tested, previously `57` shards): `2,280.6 s` (`38.0 m`), `0` `Dubious` tests (`10.63x` less runner time than `404.0` runner-minutes in run `49081554681`).
   - `VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs` (`2,024` tested, previously `50` shards): `2,877.5 s` (`48.0 m`), `0` `Dubious` tests (`12.19x` less runner time than `584.7` runner-minutes in run `49081554681`; `19` static mutants all `Killed`).
   - Full 35-target audit across all `450` `c5-mutation-*` artifacts (`11,885` killed mutants) from run `49081554681` + companions (`49081529810`, `49081531565`): `34` targets have `0` kills from `ProbeGateHostTests.cs`; `Common/Results/VerifierResultCodec.cs` has `2` mutants (`6193` at line 1084, `6203` at line 1087 in `BuildOptionalRootFields()`) killed only by four `ProbeGateHostTests` methods calling `RunProductionAsync`.
3. Decision [7747113619](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914#issuecomment-7747113619) (2026-12-15): approving Option 2 (full simplification on issue #914) and deferring Option 3 (changed-targets-only acceptance in `docs/agents/factory-scenarios.md`) until after the new single-workflow gate runs cleanly on `main`.
4. Handoff [7747805260](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914#issuecomment-7747805260) and Hari's interactive approval on 2026-12-16 selecting `Q1a`, `Q2a` (`budget_seconds = 3600`), `Q3b` (retire resize helper scripts), `Q4b` (include 1 bounded `suite: full` probe job in PR 1), and starting PR 1 directly after applying Revision 3 fixes.

Tool attribution: the session authoring this plan runs in Antigravity acting as `haripraghash-bot`. No `ready-for-agent` implementation claim applies (`Q1a`, `Q2a`, `Q3b`, `Q4b`, and PR 1 start approved by Hari).

## 2. Split by scope and size estimates

The migration splits into two ordered pull requests (docs/agents/factory.md "Item lifecycle" step 3 "Split by scope") because PR 2's `c5-runtime-qualification.json` requires fresh `measured` `timing_evidence` from a completed hosted run on `main` (`S_MEAS`) covering every shard of the new single-workflow layout before `c5_runtime.py check` in `.NET verification` can pass:

### PR 1: `c5-pertest-sizing-prep` (full hosted measurement workflow update)

Scope of PR 1:

- Modify **only** `.github/workflows/verifier-c5-coverage-trial.yml` (`workflow_dispatch`-only, outside `c5_runtime.py`'s `input_maps` and `scripts/mutation-gate-inputs.py`'s checked files) so that once merged to `main`, one authorized dispatch measures a branch commit `source_sha` (required 40-char lowercase commit SHA verified on a branch of this repository, matching `.github/workflows/verifier-c5-sizing.yml:47-52`) carrying the proposed PR 2 source/layout changes (`S_MEAS` pre-PR2 branch commit).
- Restores `dotnet-stryker` `5.2.0` via `dotnet tool restore` from `source_sha` and executes `c5_runtime.py local-shard --shard "$SHARD" --output-dir "$OUT_DIR" --timeout 16200 --suite "$SUITE"` (into a nonexistent `$RUNNER_TEMP` directory outside the git worktree, matching `.github/workflows/verifier-c5-sizing.yml:122-125`) across all **72** matrix jobs (**71** `suite: fast` shards defined in Section 4 plus **1** `suite: full` probe job `phase-full-probe` on shard `phase` / `Judge/PhaseJudge.cs`).
- Retains `local-shard-receipt.json`, `projection.json`, `stryker/reports/mutation-report.json` (and `isolated/*/stryker/reports/mutation-report.json` where present), `trial-summary.json`, `launcher.log`, `command.log`, and `timing.json` per job with 90-day artifact retention so PR 2's layout script can bind every shard in `c5-runtime-qualification.json` to `S_MEAS` with verified artifact SHA-256 digests.

Estimated size for PR 1 (estimate as of 2026-12-16, based on replacing 4 matrix entries in `verifier-c5-coverage-trial.yml` with the 72-row matrix and calling `c5_runtime.py local-shard`): 1 file changed (`.github/workflows/verifier-c5-coverage-trial.yml`), ~+220 / -140 lines.

### PR 2: `c5-pertest-single-workflow` (production migration and companion retirement)

Blocked until PR 1 merges, a pre-PR2 branch commit `S_MEAS` containing the target `.config/dotnet-tools.json`, `VerifierResultCodec.cs`, `VerifierResultCodecTests.cs`, `.csproj`, `stryker-c5-config.json`, and `c5_workflow.py` updates is pushed, and the single 72-job measurement dispatch completes on `main`. Scope of PR 2:

- Upgrade `dotnet-stryker` from `"5.0.0"` to `"5.2.0"` in `.config/dotnet-tools.json` (line 6).
- Make `BuildOptionalRootFields()` `internal` in `src/Parchwell.Verifier/Common/Results/VerifierResultCodec.cs:1082` (**Q1a**) and add a direct `[Fact]` unit test in `tests/Parchwell.Verifier.Tests/Results/VerifierResultCodecTests.cs` covering all optional root fields (`22` mutants caught in-process without needing `ProbeGateHostTests` process spawns).
- Move `TestChildStartInfo()` and `ProbeGateWatchdogChildTests` (`tests/Parchwell.Verifier.Tests/ProbeGate/ProbeGateHostTests.cs:453-498`) into `tests/Parchwell.Verifier.Tests/Component/MutationExcluded/ProbeGateHostTests.cs` (inside `public sealed partial class ProbeGateHostTests`) so `Component/MutationExcluded/ProbeGateHostTests.cs` remains self-contained when `ParchwellVerifierMutationFullSuite=true` (`full_suite_build`), with `ProbeGate/ProbeGateHostTests.cs` retaining lines 1-452 (`59` fast-suite tests).
- Append `;ProbeGate/ProbeGateHostTests.cs` to `Remove` inside `<ItemGroup Condition="'$(ParchwellVerifierMutationOnly)' == 'true'">` in `tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj` (line 21).
- Set `"coverage-analysis": "perTest"` in `tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json` (line 54).
- Update `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py`:
  - Set `BASE_CONFIG["stryker-config"]["coverage-analysis"] = "perTest"` (line 335).
  - Pin `isolated_config()` (lines 729-736) so `"coverage-analysis"` is `"off"` for every isolated static-mutant child invocation.
  - Replace `TARGETS` (lines 27-62) and `PRIMARY_CUTS` (lines 63-274) with the measured 71-shard single-workflow table pinned in Section 4 (`len(PRIMARY_CUTS[key]) == count - 1`), updating `RESULT_CODEC_COHORT` / `RESULT_CODEC_P4_COHORT` (`lines 1180-1240`) to match the `VerifierResultCodec.cs:1082` `internal` keyword change under **Q1a**, and splitting any target that exceeded `3,600 s` (`budget_seconds` under **Q2a**) in `S_MEAS`.
  - Simplify `aggregate()` (lines 1716-1945) to read single-run `campaign.json` (`runs = {"coordinator": ...}`) and shard directories from `--input-dir` with no companion download or peer-manifest dependency.
- Update `.github/workflows/verifier-c5-mutation.yml`:
  - Remove `companion_run_id`, `companion_run_attempt`, `companion2_run_id`, and `companion2_run_attempt` from `on.workflow_dispatch.inputs` (lines 6-23), retaining `suite` (`fast` | `full`, default `fast`).
  - Replace `jobs.mutation.strategy.matrix.include` (lines 44-400+) with the complete `<= 256`-job (`71` shards unless `S_MEAS` splits an over-`3600 s` target) single-workflow matrix matching `c5_workflow.SHARDS`.
  - Update `jobs.aggregate` (lines 439-522) to run `c5_campaign.py prepare` for the single coordinator run, remove `Download companion shard evidence` and `c5_companion_artifacts.py`, and retain coordinator artifact download, `Combine raw C5 populations`, and `Retain aggregate evidence`.
- Retire deleted files:
  - `.github/workflows/verifier-c5-mutation-companion.yml`
  - `.github/workflows/verifier-c5-mutation-companion2.yml`
  - `.github/workflows/verifier-c5-coverage-trial.yml`
  - `tests/Parchwell.Verifier.Tests/Mutation/c5_companion_artifacts.py`
  - `tests/Parchwell.Verifier.Tests/Mutation/test_c5_companion_artifacts.py`
  - `tests/Parchwell.Verifier.Tests/Mutation/c5_resize.py` (**Q3b**)
  - `tests/Parchwell.Verifier.Tests/Mutation/test_c5_resize.py` (**Q3b**)
- Update `tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py` and `tests/Parchwell.Verifier.Tests/Mutation/test_c5_campaign.py` for single-run (`coordinator`-only) `prepare` and `terminal` validation.
- Update `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` and `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py`:
  - Add `ProbeGate/ProbeGateHostTests.cs` to `EXCLUDED` and `REMOVE` (lines 388-395).
  - Retire `COMPANION_WORKFLOW`, `COMPANION2_WORKFLOW`, `COMPANION2_LIMIT`, and companion `input_maps` membership; validate single-workflow `workflow_layout` (`<= 256` jobs) matching `c5_workflow.SHARDS`.
  - Update `shape()` to raise `budget_seconds` from `2,700` to `3,600` (**Q2a**) and validate fresh `kind: "measured"` v2 `timing_evidence` linked to `S_MEAS` directly without triggering legacy pre-`5.2.0` `off`-mode `CONSUMER_BRIDGE`, `TIMING_MARGIN_PRIOR`, or `PAIRED_TAIL_PRIOR` historical checks.
- Update `tests/Parchwell.Verifier.Tests/Mutation/test_c5_workflow.py`, `test_c5_result_codec_cohort.py`, and `test_c5_cohort_source_pins.py` (updating cohort identity hashes for the **Q1a** `VerifierResultCodec.cs` edit).
- Commit `tests/Parchwell.Verifier.Tests/Mutation/layout/914_c5_pertest_qualification.py` (`docs/agents/factory-scenarios.md` "Layout scripts") and generate fresh v2 `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` bound to `S_MEAS`.
- Update `docs/operations/verifier-mutation.md` (single-workflow dispatch, `perTest` runtime qualification, Q1a/Q2a/Q3b/Q4b record, remove `c5_resize.py` references) and `docs/agents/factory-merge-autonomy.md` line 42 (remove deleted `c5_companion_artifacts.py` from class A2).

Estimated size for PR 2 (estimate as of 2026-12-16, based on deleting 3 workflows + 4 mutation Python files and collapsing 450 shard entries to 71): `26` files changed or deleted, ~+800 / -5,000 lines.

## 3. Scope and forbidden paths

Allowed paths: see Section 2 PR 1 and PR 2 lists (`tests/Parchwell.Verifier.Tests/Mutation/layout/914_c5_pertest_qualification.py` created in PR 2; under **Q1a**, `src/Parchwell.Verifier/Common/Results/VerifierResultCodec.cs` line `1082` visibility change is the only allowed `src/` edit).

Must NOT change:

- `docs/agents/factory-scenarios.md` (Option 3 deferred).
- Any `scripts/*.py` or `scripts/*.mjs`, `.github/workflows/dotnet-verification.yml`, `.github/workflows/scenario.yml`, `.github/CODEOWNERS`, `AGENTS.md`, or `CLAUDE.md`.
- `tests/Parchwell.Verifier.Tests/Mutation/c5-fast-suite-excluded.json`, `c5_equivalence.py`, `c5_projection.py`, and `c5_sizing_rows.py`.
- `scenarios/` and `results/`.

Protected paths: `/.*/` (workflows), `/docs/agents/` (H2), `.config/dotnet-tools.json`, and `tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj` (G4 `unlisted-line`), `stryker-c5-config.json` (G3 `config_setting_changed`), and `tests/Parchwell.Verifier.Tests/Mutation/*` (G2/G3). Every non-item PR under this plan waits for Hari's head-commit approval and Hari's merge (`AGENTS.md` GOVERNANCE "Merge rule"; `scripts/gate-route.py`).

## 4. External contracts and pinned shard layout

1. **GitHub Actions limits (GitHub Docs):** Matrix limit is **256** jobs per workflow run (`https://docs.github.com/en/actions/using-jobs/using-a-matrix-for-your-jobs`); GitHub Free public repository concurrency limit is **20** concurrent jobs across the account (`https://docs.github.com/en/actions/reference/limits`). With `71` `suite: fast` shards (`72` jobs in PR 1 including the single `suite: full` probe), one workflow stays well under 256 and finishes in ~4 runner waves.
2. **Stryker.NET `5.2.0` (`dotnet-stryker`):** Pinned in `.config/dotnet-tools.json`. Uses `"coverage-analysis": "perTest"` for shard main runs and explicit `"coverage-analysis": "off"` for single-mutant isolated static-region invocations (`isolated_config`).
3. **Pinned 71-shard `suite: fast` layout (`c5_workflow.py:627-649`, 35 targets, preserving all existing `COHORTS`):**
   - **24 targets with `0` isolated static mutants (`count = 1`, `1` whole-file `perTest` job each = `24` jobs):** `phase`, `a01`, `single-action-repeat`, `batching`, `b10-intake`, `b10-judge`, `b10-phase-registrations`, `b10-late-write`, `b10-sweep`, `b10-sweep-judge`, `b10-final-sweep-handler`, `b10-final-repeat-evidence`, `b10-final-classification`, `b10-final-projection`, `b10-final-registrations`, `b10-final-judge`, `duplicate-breakdown`, `duplicate-classifier`, `outcome-classifier`, `abrupt-classification`, `phase-candidate-codec`, `consumer-judgement`, `consumer-repeat-extension`, and `consumer-c14`.
   - **6 targets with `1` to `11` isolated static mutants (`count = 1`, `1` whole-file job each; main pass `perTest`, isolated static invocations `off` = `6` jobs):** `publication` (`11` isolated in run `49081554681`), `workload` (`4`), `idle-observation` (`8`), `b10-repeat` (`5`), `b10-sweep-codec` (`6`), `verify-run-handler` (`3`). Any target whose `S_MEAS` time exceeds `3,600 s` (`budget_seconds` under **Q2a**) splits its top `static_regions` into primary static shard(s) + tail `perTest` shard + `-crossing` before PR 2 freezes its table.
   - **5 heavy-static targets (`> 11` isolated static mutants; `41` physical jobs total, `len(PRIMARY_CUTS[key]) == count - 1`, preserving all existing `COHORTS` and keeping boundary-crossing mutants in `-crossing`):**
     - `b10-restart-manifest` (`VerifyRun/Input/RestartManifestReader.cs`, `static_regions` end at offset `648`, line 13): `TARGETS` `count = 3`, `PRIMARY_CUTS = (516, 648)` -> **4 jobs** (`p1` `[0,516)`, `p2` `[516,648)`, `p3` `[648,8596)` `perTest`, `crossing`).
     - `single-action-configuration` (`VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs`, `static_regions` `[(314,370),(370,595),(11134,11241),(11241,11371)]`, lines 11-122): `TARGETS` `count = 5`, `PRIMARY_CUTS = (596, 11133, 11241, 11371)` -> **6 jobs** (`p1` `[0,596)`, `p2` `[596,11133)` non-static `perTest`, `p3` `[11133,11241)`, `p4` `[11241,11371)`, `p5` `[11371,53760)` non-static `perTest`, `crossing`).
     - `verifier-result-codec` (`Common/Results/VerifierResultCodec.cs`, `static_regions` `[(354,476),(477,807),(808,905),(906,1133),(1134,1376)]`, lines 14-31): `TARGETS` `count = 5`, `PRIMARY_CUTS = (476, 807, 1133, 1376)` -> **8 jobs** (`p1`, `p2-a/b`, `p3`, `p4-a/b`, `p5` `[1376,68817+)` main non-static `perTest`, `crossing`). Under **Q1a**, `RESULT_CODEC_COHORT` / `RESULT_CODEC_P4_COHORT` source pins match `VerifierResultCodec.cs` after changing line `1082` to `internal`.
     - `b10-final-projection-codec` (`Common/Phase/B10FinalProjectionCodec.cs`, `static_regions` end at `2198`, line 32): `TARGETS` `count = 4`, `PRIMARY_CUTS = (1109, 1747, 2198)` -> **8 jobs** (`p1-a/b`, `p2-a/b`, `p3-a/b`, `p4` `[2198,19459)` `perTest`, `crossing`).
     - `consumer-phase-evidence` (`Judge/ConsumerPhaseEvidence.cs`, `static_regions` end at `4498`, line 66): `TARGETS` `count = 9`, `PRIMARY_CUTS = (2081, 2413, 2740, 2961, 3253, 3775, 3986, 5592)` -> **15 jobs** (`p1-a/b/c`, `p2-a/b/c`, `p3-a/b`, `p4..p9`, `crossing`).
   - Total `suite: fast` shards = `24 + 6 + (4 + 6 + 8 + 8 + 15) = 71` jobs (`+ 1` `suite: full` probe `phase-full-probe` in PR 1 = `72` measurement jobs), all `< 256`.
4. **Single-run workflow & `summary.json` / `campaign.json` schema:**
   - `.github/workflows/verifier-c5-mutation.yml` accepts only `inputs.suite` (`fast` | `full`, default `fast`).
   - `campaign.json` keeps `{schema, repository, commit, runs, shards, incomplete_reasons}` with `runs = {"coordinator": ...}`.
   - `summary.json` keeps the full contract read by `docs/agents/factory-scenarios.md` ("Evidence pack"): `commit`, `tree`, `run_id`, `run_attempt`, `suite`, `measurement_complete`, `incomplete_reasons`, `shards`, `targets`, `status_counts`, `numerator`, `denominator`, `score_percent`, `break_passed`, `rebalance_threshold_seconds`, `rebalance_needed`, and `campaign_manifest_sha256`.

## 5. Numbered requirements

1. WHEN `TestChildStartInfo()` and `ProbeGateWatchdogChildTests` move into `tests/Parchwell.Verifier.Tests/Component/MutationExcluded/ProbeGateHostTests.cs` and `ProbeGate/ProbeGateHostTests.cs` is added to `Compile Remove` under `ParchwellVerifierMutationOnly` in `Parchwell.Verifier.Tests.csproj:21` THEN `./scripts/verify-dotnet.sh --project tests/Parchwell.Verifier.Tests` passes all three build/test modes (normal build, `mutation_only_build`/`mutation_only_test`, and `full_suite_build`/`full_suite_test`), and `ProbeGateHostTests` (lines 1-452) no longer compiles in `suite: fast` mutation runs.
2. WHEN PR 1 merges at `S_MEAS` and `.github/workflows/verifier-c5-coverage-trial.yml` executes 1 dispatched run on `main` THEN all 66 (or 69 under Q1b) matrix jobs complete and retain `trial-summary.json`, `mutation-report.json`, `command.log`, and `timing.json`.
3. WHEN `c5_workflow.py` executes a shard under `perTest` THEN `BASE_CONFIG["stryker-config"]["coverage-analysis"]` is `"perTest"` AND `isolated_config()` explicitly sets `"coverage-analysis"` to `"off"` for every single-mutant static isolation child process.
4. WHEN `c5_workflow.py` aggregates shard outputs THEN any timed-out job, Stryker exit outside `(0, 2)`, or incomplete receipt sets `measurement_complete: false` and `break_passed: false` (fail closed).
5. WHEN `.github/workflows/verifier-c5-mutation.yml` runs `aggregate` THEN `c5_campaign.py prepare` validates the single `coordinator` run on `main` at `$GITHUB_SHA` against `workflow_matrix` (`<= 256` jobs, equal to `c5_workflow.SHARDS`), writes `campaign.json`, and requires no companion inputs or companion artifacts.
6. WHEN `c5_runtime.py check` evaluates PR 2 or later commits against `c5-runtime-qualification.json` THEN it checks `EXCLUDED`/`REMOVE` include `ProbeGate/ProbeGateHostTests.cs`, verifies `len(matrix) <= 256` and `matrix == c5_workflow.SHARDS`, validates `timing_evidence` (`kind: "measured"`, `source_commit == S_MEAS`) and `timing_inputs` for every shard, enforces `estimated_seconds <= budget_seconds`, and returns `status: "qualified"` (or `rejected` on any missing evidence, stale input, layout mismatch, or `shard_over_budget`).
7. WHEN PR 2 deletes `.github/workflows/verifier-c5-mutation-companion.yml`, `.github/workflows/verifier-c5-mutation-companion2.yml`, `.github/workflows/verifier-c5-coverage-trial.yml`, `c5_companion_artifacts.py`, and `test_c5_companion_artifacts.py` THEN no remaining workflow or test references them and `infra/scripts/lifecycle/check-offline.sh` passes workflow schema checks.
8. WHEN `914_c5_pertest_qualification.py` builds `c5-runtime-qualification.json` from `S_MEAS` artifacts THEN it uses Python stdlib only, reads git objects at `S_MEAS`, verifies each artifact file SHA-256 against GitHub's artifact digest before use, and deterministically reproduces `c5-runtime-qualification.json` (`docs/agents/factory-scenarios.md` "Layout scripts").

## 6. Invariants and safety rules

- Hard safety rules 8 and 9 (`AGENTS.md`): all C5 mutation workflows remain `workflow_dispatch`-only, guarded by `github.ref == 'refs/heads/main'`, `permissions: contents: read`, and zero Azure credentials (`scripts/azure-trigger-gate.py`).
- Hard safety rule 11: estimates are labelled estimate with basis and date (`2026-12-15`).
- Verdict integrity: `thresholds` (`high: 80, low: 60, break: 60`), 35 targets, and `c5-fast-suite-excluded.json` are preserved unchanged.
- Gate routing: PR 2 intentionally modifies `stryker-c5-config.json` (G3 `config_setting_changed`, plus `budget_raised` under Q2a), `Parchwell.Verifier.Tests.csproj` (G4 `unlisted-line`), and `tests/Parchwell.Verifier.Tests/` tests (G2 `changed-test-body` / `deleted-test-method`), which report `ROUTED-TO-HARI` on `pull_request` and pass `merge_group` only after Hari approves PR 2's head commit (`scripts/gate-route.py`).

## 7. Test map and standing fixture rule

| Requirement | Test / Verification | Inputs & Boundary | Literal Expected Value |
|---|---|---|---|
| Req 1 | `./scripts/verify-dotnet.sh --project tests/Parchwell.Verifier.Tests` | Normal build, `ParchwellVerifierMutationOnly=true`, and `ParchwellVerifierMutationFullSuite=true` | All 3 build/test passes exit `0`; `ProbeGateWatchdogChildTests` compiles in normal and full-suite builds and is excluded from fast-suite mutation build |
| Req 3 | `test_c5_workflow.py` unit test on `BASE_CONFIG` & `isolated_config()` | `BASE_CONFIG` and `isolated_config(target, item)` | `BASE_CONFIG["stryker-config"]["coverage-analysis"] == "perTest"` and `isolated_config(...)["stryker-config"]["coverage-analysis"] == "off"` |
| Req 5 | `test_c5_campaign.py` unit tests on single-run `prepare` / `terminal` | Single `coordinator` run on `main`; boundaries: `66` jobs (pass) vs `65` (`missing or foreign jobs`) vs `>256` (rejected) | `prepare` exits `0` on `66` jobs and emits valid `campaign.json` with `runs` key `{"coordinator"}`; `65` fails with `missing or foreign jobs` |
| Req 6 | `test_c5_runtime.py` unit tests (`check`) | Valid single-workflow v2 qualification at `S_MEAS`; boundaries: `estimated_seconds == budget_seconds` vs `budget_seconds + 1`, stale input hash, missing shard | Exact boundary passes at `budget_seconds`; `budget_seconds + 1` returns `shard_over_budget`; stale hash returns `stale_inputs` |
| Req 8 | `python3 -I tests/Parchwell.Verifier.Tests/Mutation/layout/914_c5_pertest_qualification.py <S_MEAS_DIR>` | Downloaded `S_MEAS` artifacts + `S_MEAS` commit SHA | Printed JSON is byte-identical to committed `c5-runtime-qualification.json` |

Standing fixture rule (plan-pr "Plan rules" rule 2):

- Applies across `test_c5_workflow.py`, `test_c5_campaign.py`, `test_c5_runtime.py`, `test_c5_resize.py`, and `test_c5_cohort_*.py`:
  - **(a)** When an existing test fixture is rejected because the new single-workflow/`perTest`/`5.2.0`/`REMOVE` rules change setup inputs (such as mock workflow YAML, `.csproj` `REMOVE` string, or `stryker-c5-config.json` `coverage-analysis`), update ONLY the fixture so it passes the new checks while keeping every assertion and the boundary the test exercises.
  - **(b)** Where invalid input or rejection is the test's purpose (e.g., matrix capacity boundary or qualification rejection), keep the invalid input and update expected outputs only to what the plan's checks produce.
- Separate from Rule 2 `(a)`/`(b)` above (explicitly part of PR 2's retirement scope, NOT silent fixture loosening): removing tests whose sole subject is a retired feature (`test_c5_companion_artifacts.py` and companion/companion2-specific assertions in `test_c5_campaign.py`, `test_c5_workflow.py`, `test_c5_runtime.py`), and relocating `TestChildStartInfo()` + `ProbeGateWatchdogChildTests` out of `ProbeGate/ProbeGateHostTests.cs` into `Component/MutationExcluded/ProbeGateHostTests.cs`.
- PR 2's implementation notes MUST list every changed or relocated test fixture and retired test with the forcing requirement or check so both the cold review and hosted Codex review verify every change.

## 8. Deployment assumptions

1. Run `49478565747` measured only 3 whole-file `perTest` targets once (`PhaseJudge.cs`, `ConsumerJudgement.cs`, `SingleActionConfigurationJudgement.cs`), all in `suite: fast`; the remaining 32 targets and `suite: full` (`Component/MutationExcluded/ProbeGateHostTests.cs:24`, which spawns a child process during `suite: full` only) have not yet been timed under Stryker `5.2.0` `perTest`.
2. Resolution before PR 2 merges: PR 1 measures all `66` (or `69` under Q1b) jobs on `main` (`S_MEAS`) in `suite: fast`, and any shard exceeding `budget_seconds` is split before PR 2 freezes its table. (For `suite: full`, note whether `Component/MutationExcluded/ProbeGateHostTests.cs:24` affects `suite: full` coverage capture if `suite: full` is tested later.)
3. Post-merge acceptance (`docs/agents/factory-scenarios.md` line 20): after PR 2 merges, `verifier-c5-mutation.yml` runs once on `main` and records `measurement_complete: true` and `break_passed: true`.

## 9. Deferred work

Per `docs/agents/factory.md` ("Deferred work in plans"):

1. **Option 3 (changed-targets-only mutation acceptance in `docs/agents/factory-scenarios.md` line 20):**
   - Evidence: [Decision 7747113619](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914#issuecomment-7747113619) point 2 explicitly defers Option 3.
   - Verdict path & permission: Not on the verdict path of PR 1 or PR 2; deferred by Hari's decision until the single-workflow gate runs cleanly several times on `main`.
   - Successor & completion evidence: Separate governance decision/issue by Hari; completion evidence is a Hari-merged PR updating `docs/agents/factory-scenarios.md`. Gates no PR under issue `#914`.
2. **Hosted `S_MEAS` measurement run of `verifier-c5-coverage-trial.yml` on `main`:**
   - Evidence: Plan Section 2 (PR 1 -> PR 2 sequence) and Section 8 assumption 2.
   - Verdict path & permission: Permitted post-PR 1 execution stage (hard safety rule 8 requires merge to `main` before dispatch).
   - Responsible session & prerequisites: Authoring/control session after Hari merges PR 1 (`S_MEAS`) and approves `1` dispatch on `main`.
   - Workload bound & exhaustion action: `1` dispatch of `66` (or `69` under Q1b) matrix jobs bounded by `timeout-minutes: 300`; on failure or over-budget shard, stop and diagnose/split before PR 2.
   - Completion evidence & blocked gate: All matrix jobs complete with artifacts (`trial-summary.json`, `mutation-report.json`); blocks PR 2 `c5-runtime-qualification.json` creation.
3. **Post-PR 2 main-branch mutation acceptance run (`verifier-c5-mutation.yml`):**
   - Evidence: `docs/agents/factory-scenarios.md` line 20.
   - Verdict path & permission: Required on `main` after PR 2 merges any mutation input; cannot run before merge (`AGENTS.md` hard safety rule 8).
   - Responsible session & prerequisites: Authoring/control session after Hari merges PR 2 and approves `1` dispatch on `main`.
   - Workload bound & exhaustion action: `1` dispatch of `66` (or `69`) jobs; on failure/incomplete summary, open a fix issue or recover per `docs/operations/verifier-mutation.md`.
   - Completion evidence & blocked gate: `summary.json` reporting `measurement_complete: true`, `break_passed: true`, and `commit` including PR 2's merge commit; blocks future scenario `verdict` PR publication (`docs/agents/factory-scenarios.md` line 20).

## 10. Acceptance commands and verification gates

Before opening/pushing PR 1 and PR 2:

1. `./scripts/verify-dotnet.sh --project tests/Parchwell.Verifier.Tests` and `./scripts/verify-dotnet.sh --project tests/Parchwell.ArchitectureTests` (for PR 2 and for Q1a).
2. `python3 scripts/run-mutation-tests.py --start-dir tests/Parchwell.Verifier.Tests/Mutation --pattern 'test_c5_*.py'` (and hosted `.NET verification` Linux verification of the same script).
3. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base origin/main --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`.
4. `npm run check:docs` (0 warnings in changed files).
5. Cold review (`docs/agents/pull-requests.md` rule 8), hosted `.NET verification` CI pass, hosted Codex code + security review, and Hari's head approval + merge (`AGENTS.md` GOVERNANCE "Merge rule").

## 11. Plan-check questions (docs/agents/factory-planning.md step 1)

- **(a) Scaling with runtime-unknown count:** None in PR 1 edits (`1` workflow file); the `S_MEAS` run scales across fixed `66` (or `69` under Q1b) matrix rows (`<= 256`), bounded by `timeout-minutes: 300` and inner `16,200 s` timeout (exhaustion action: split any shard exceeding `budget_seconds` before PR 2). In PR 2, `c5_workflow.py` runs fixed `66` (or `69`) shards (`<= 256`).
- **(b) Stricter than authority:** Only pinning `isolated_config()` to `"coverage-analysis": "off"` beyond decision `7747113619` (required so isolated static mutants skip ~20 m coverage capture each).
- **(c) Unavailable code/behaviour checks:** PR 2's fresh v2 `c5-runtime-qualification.json` depends on `S_MEAS` hosted receipts produced after PR 1 merges (listed in Section 8 and Section 9).
- **(d) Routes depended on (`e94af625b5da777dccc6d65bb57d5e2333c73d1f`):**
  1. `.github/workflows/dotnet-verification.yml:15-34` (`Docs skip gate`): classifies PR 1 as non-docs (`.github/workflows/`) and runs full verification.
  2. `.github/workflows/dotnet-verification.yml:35-129` (`.NET tests` running `scripts/verify-dotnet.sh:476-523`): builds and tests `Parchwell.Verifier.Tests` in normal, `mutation_only_build/test`, and `full_suite_build/test` configurations. Moving `TestChildStartInfo()` + `ProbeGateWatchdogChildTests` into `Component/MutationExcluded/ProbeGateHostTests.cs` keeps `full_suite_build` green when `ProbeGate/ProbeGateHostTests.cs` is removed under `ParchwellVerifierMutationOnly`.
  3. `.github/workflows/dotnet-verification.yml:147-186` (`Build-file gate`, `scripts/build-file-gate.py:8-72`): passes on PR 1 (no `.csproj` change); on PR 2 rejects `Parchwell.Verifier.Tests.csproj` line 21 as `unlisted-line`, routed via `scripts/gate-route.py:30-37` (`ROUTED-TO-HARI`) and passed by Hari's head-commit approval.
  4. `.github/workflows/dotnet-verification.yml:187-233` (`Mutation runtime qualification`):
     - `scripts/mutation-gate-inputs.py:21-58` (G3 via `scripts/gate-route.py`): passes on PR 1 (`.github/workflows/verifier-c5-coverage-trial.yml` untouched by G3); on PR 2 rejects `config_setting_changed` (`stryker-c5-config.json`) and `budget_raised` (under Q2a) as `ROUTED-TO-HARI`, cleared by Hari's head-commit approval.
     - `dotnet-verification.yml:228-233` runs `scripts/run-mutation-tests.py` (`test_c5_*.py`) and `c5_runtime.py check` directly (NO `gate-route.py`). Passes on PR 1 (`not_applicable` against `origin/main` / `qualified` on head); passes on PR 2 because PR 2 updates `c5_runtime.py`, `c5_workflow.py`, `test_c5_*.py`, and `c5-runtime-qualification.json` together from `S_MEAS` receipts. (Under Q1a, `c5_runtime.py:1030,4860` and `test_c5_result_codec_cohort.py:122-126` + `test_c5_cohort_source_pins.py:101` forbid changing `VerifierResultCodec.cs` without updating cohort pins and measuring the modified source first; `.github/workflows/verifier-c5-sizing.yml:58` also requires `c5-sizing-rows.json` which is absent on `main`.)
  5. `.github/workflows/dotnet-verification.yml:262-265` (`Check verifier tests against main`, G2 `scripts/check-verifier-tests.py:1-63`): passes on PR 1 (no verifier test edits); on PR 2 routes fixture/method changes in `test_c5_*.py` and `ProbeGateHostTests.cs` (`ROUTED-TO-HARI`), cleared by Hari's head-commit approval.
  6. `.github/workflows/dotnet-verification.yml:280` (`scripts/check-dotnet-matrix.py`), `:281-293` (`scripts/azure-trigger-gate.py:22-45`), `:294-334` (`scripts/tests/test_*.py` including `test_gate_route.py` `RulePointerTests`), `:331` (`scripts/startup-bytes.py:1-40`), `:413-416` (`infra/scripts/lifecycle/check-offline.sh:36-65`), and `:421-439` (`scripts/codex-review-gate.py:1-40`): `workflow_dispatch`-only workflow passes `azure-trigger-gate.py`; `check-offline.sh` validates YAML uniqueness on modified/remaining workflows; `RulePointerTests` passes because `scripts/` and rule headings do not change; `Codex review gate` clears after hosted Codex code + security reviews pass.
  7. `npm run check:docs` (`scripts/docs-rules.mjs:1-21`, `.github/workflows/docs-advisory.yml`): passes with 0 warnings on modified docs (`items/914/`, `verifier-mutation.md`, `factory-merge-autonomy.md`).
  8. Post-merge `verifier-c5-mutation.yml` acceptance (`docs/agents/factory-scenarios.md` line 20): covered in Section 9 item 3.
- **(e) Inputs of checks the plan defines:** `c5_campaign.py` (`validate_jobs`, `validate_manifest`) reads expected matrix keys/targets from committed `verifier-c5-mutation.yml` and `c5_workflow.SHARDS` (independent configuration). `c5_runtime.py check` reads `shared_inputs` and `targets` directly from git objects at `--head` and compares against `c5-runtime-qualification.json`. `914_c5_pertest_qualification.py` verifies downloaded artifact file SHA-256 digests against GitHub API artifact digests independently. No check derives its expected structure from the data it judges (`none` self-referential checks).

## 12. Open questions for Hari

1. WHEN `TestChildStartInfo()` and `ProbeGateWatchdogChildTests` move into `tests/Parchwell.Verifier.Tests/Component/MutationExcluded/ProbeGateHostTests.cs` and `ProbeGate/ProbeGateHostTests.cs` is added to `Compile Remove` under `ParchwellVerifierMutationOnly` in `Parchwell.Verifier.Tests.csproj:21` THEN `./scripts/verify-dotnet.sh --project Parchwell.Verifier.Tests` passes all three build/test modes (normal build, `mutation_only_build`/`mutation_only_test`, and `full_suite_build`/`full_suite_test`), and `ProbeGateHostTests` (lines 1-452) no longer compiles in `suite: fast` mutation runs.
2. WHEN PR 1 merges and `.github/workflows/verifier-c5-coverage-trial.yml` executes 1 dispatched run on `main` pointing `inputs.source_sha` at the pre-PR2 branch commit (`S_MEAS`) THEN all `72` matrix jobs (`71` `suite: fast` shards + `1` `suite: full` probe `phase-full-probe`) run `c5_runtime.py local-shard --shard "$SHARD" --output-dir "$OUT_DIR" --timeout 16200 --suite "$SUITE"` into a nonexistent `$RUNNER_TEMP` directory, complete with status `completed_unverified`, and retain `local-shard-receipt.json`, `projection.json`, `stryker/reports/mutation-report.json` (or `isolated/*/stryker/reports/mutation-report.json`), `trial-summary.json`, `launcher.log`, `command.log`, and `timing.json`.
3. WHEN `c5_workflow.py` executes a shard under `perTest` THEN `BASE_CONFIG["stryker-config"]["coverage-analysis"]` is `"perTest"` AND `isolated_config()` explicitly sets `"coverage-analysis"` to `"off"` for every single-mutant static isolation child process.
4. WHEN `c5_workflow.py` aggregates shard outputs THEN any timed-out job, Stryker exit outside `(0, 2)`, or incomplete receipt sets `measurement_complete: false` and `break_passed: false` (fail closed).
5. WHEN `.github/workflows/verifier-c5-mutation.yml` runs `aggregate` THEN `c5_campaign.py prepare` validates the single `coordinator` run on `main` at `$GITHUB_SHA` against `workflow_matrix` (`<= 256` jobs, equal to `c5_workflow.SHARDS`), writes `campaign.json`, and requires no companion inputs or companion artifacts.
6. WHEN `c5_runtime.py check` evaluates PR 2 or later commits against `c5-runtime-qualification.json` THEN it checks `EXCLUDED`/`REMOVE` include `ProbeGate/ProbeGateHostTests.cs`, verifies `len(matrix) <= 256` and `matrix == c5_workflow.SHARDS`, validates `timing_evidence` (`kind: "measured"`, `source_commit == S_MEAS`) and `timing_inputs` for every shard, enforces `estimated_seconds <= 3600`, and returns `status: "qualified"` (or `rejected` on any missing evidence, stale input, layout mismatch, or `shard_over_budget`).
7. WHEN PR 2 deletes `.github/workflows/verifier-c5-mutation-companion.yml`, `.github/workflows/verifier-c5-mutation-companion2.yml`, `.github/workflows/verifier-c5-coverage-trial.yml`, `c5_companion_artifacts.py`, `test_c5_companion_artifacts.py`, `c5_resize.py`, and `test_c5_resize.py` THEN no remaining workflow or test references them and `infra/scripts/lifecycle/check-offline.sh` passes workflow schema checks.
8. WHEN `914_c5_pertest_qualification.py` builds `c5-runtime-qualification.json` from `S_MEAS` artifacts THEN it uses Python stdlib only, reads git objects at `S_MEAS`, verifies each artifact file SHA-256 against GitHub's artifact digest before use, and deterministically reproduces `c5-runtime-qualification.json` (`docs/agents/factory-scenarios.md` "Layout scripts").

## 6. Invariants and safety rules

- Hard safety rules 8 and 9 (`AGENTS.md`): all C5 mutation workflows remain `workflow_dispatch`-only, guarded by `github.ref == 'refs/heads/main'`, `permissions: contents: read`, and zero Azure credentials (`scripts/azure-trigger-gate.py`).
- Hard safety rule 11: estimates are labelled estimate with basis and date (`2026-12-16`).
- Verdict integrity: `thresholds` (`high: 80, low: 60, break: 60`), 35 targets, and `c5-fast-suite-excluded.json` are preserved unchanged.
- Gate routing: PR 2 intentionally modifies `stryker-c5-config.json` (G3 `config_setting_changed` and `budget_raised`), `Parchwell.Verifier.Tests.csproj` (G4 `unlisted-line`), `src/Parchwell.Verifier/Common/Results/VerifierResultCodec.cs` (H4 / G4 under **Q1a**), and `tests/Parchwell.Verifier.Tests/` tests (G2 `changed-test-body` / `deleted-test-method`), which report `ROUTED-TO-HARI` on `pull_request` and pass `merge_group` only after Hari approves PR 2's head commit (`scripts/gate-route.py`).

## 7. Test map and standing fixture rule

| Requirement | Test / Verification | Inputs & Boundary | Literal Expected Value |
|---|---|---|---|
| Req 1 | `./scripts/verify-dotnet.sh --project Parchwell.Verifier.Tests` | Normal build, `ParchwellVerifierMutationOnly=true`, and `ParchwellVerifierMutationFullSuite=true` | All 3 build/test passes exit `0`; `ProbeGateWatchdogChildTests` compiles in normal and full-suite builds and is excluded from fast-suite mutation build |
| Req 3 | `test_c5_workflow.py` unit test on `BASE_CONFIG` & `isolated_config()` | `BASE_CONFIG` and `isolated_config(target, item)` | `BASE_CONFIG["stryker-config"]["coverage-analysis"] == "perTest"` and `isolated_config(...)["stryker-config"]["coverage-analysis"] == "off"` |
| Req 5 | `test_c5_campaign.py` unit tests on single-run `prepare` / `terminal` | Single `coordinator` run on `main`; boundaries: `71` jobs (pass) vs `70` (`missing or foreign jobs`) vs `>256` (rejected) | `prepare` exits `0` on `71` jobs and emits valid `campaign.json` with `runs` key `{"coordinator"}`; `70` fails with `missing or foreign jobs` |
| Req 6 | `test_c5_runtime.py` unit tests (`check`) | Valid single-workflow v2 qualification at `S_MEAS`; boundaries: `estimated_seconds == 3600` vs `3601`, stale input hash, missing shard | Exact boundary passes at `3600`; `3601` returns `shard_over_budget`; stale hash returns `stale_inputs` |
| Req 8 | `python3 -I tests/Parchwell.Verifier.Tests/Mutation/layout/914_c5_pertest_qualification.py <S_MEAS_DIR>` | Downloaded `S_MEAS` artifacts + `S_MEAS` commit SHA | Printed JSON is byte-identical to committed `c5-runtime-qualification.json` |

Standing fixture rule (plan-pr "Plan rules" rule 2):

- Applies across `test_c5_workflow.py`, `test_c5_campaign.py`, `test_c5_runtime.py`, and `test_c5_cohort_*.py`:
  - **(a)** When an existing test fixture is rejected because the new single-workflow/`perTest`/`5.2.0`/`REMOVE` rules change setup inputs (such as mock workflow YAML, `.csproj` `REMOVE` string, or `stryker-c5-config.json` `coverage-analysis`), update ONLY the fixture so it passes the new checks while keeping every assertion and the boundary the test exercises.
  - **(b)** Where invalid input or rejection is the test's purpose (e.g., matrix capacity boundary or qualification rejection), keep the invalid input and update expected outputs only to what the plan's checks produce.
- Separate from Rule 2 `(a)`/`(b)` above (explicitly part of PR 2's retirement scope, NOT silent fixture loosening): removing tests whose sole subject is a retired feature (`test_c5_companion_artifacts.py`, `test_c5_resize.py`, and companion/companion2-specific assertions in `test_c5_campaign.py`, `test_c5_workflow.py`, `test_c5_runtime.py`), and relocating `TestChildStartInfo()` + `ProbeGateWatchdogChildTests` out of `ProbeGate/ProbeGateHostTests.cs` into `Component/MutationExcluded/ProbeGateHostTests.cs`.
- PR 2's implementation notes MUST list every changed or relocated test fixture and retired test with the forcing requirement or check so both the cold review and hosted Codex review verify every change.

## 8. Deployment assumptions

1. Run `49478565747` measured only 3 whole-file `perTest` targets once (`PhaseJudge.cs`, `ConsumerJudgement.cs`, `SingleActionConfigurationJudgement.cs`), all in `suite: fast`; the remaining 32 targets and `suite: full` (`Component/MutationExcluded/ProbeGateHostTests.cs:24`, which spawns a child process during `suite: full` only) have not yet been timed under Stryker `5.2.0` `perTest`.
2. Resolution before PR 2 merges: PR 1 adds `source_sha` checkout across all `72` matrix jobs (**71** `suite: fast` shards + **1** `suite: full` probe `phase-full-probe`), measuring the pre-PR2 branch commit `S_MEAS` on hosted runners; any shard exceeding `3,600 s` (`budget_seconds`) is split and re-measured, and `phase-full-probe` verifies whether `Component/MutationExcluded/ProbeGateHostTests.cs:24` breaks `perTest` coverage capture in `suite: full`, before PR 2 freezes its table.
3. Post-merge acceptance (`docs/agents/factory-scenarios.md` line 20): after PR 2 merges, `verifier-c5-mutation.yml` runs once on `main` and records `measurement_complete: true` and `break_passed: true`.

## 9. Deferred work

Per `docs/agents/factory.md` ("Deferred work in plans"):

1. **Option 3 (changed-targets-only mutation acceptance in `docs/agents/factory-scenarios.md` line 20):**
   - Evidence: [Decision 7747113619](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914#issuecomment-7747113619) point 2 explicitly defers Option 3.
   - Verdict path & permission: Not on the verdict path of PR 1 or PR 2; deferred by Hari's decision until the single-workflow gate runs cleanly several times on `main`.
   - Successor & completion evidence: Separate governance decision/issue by Hari; completion evidence is a Hari-merged PR updating `docs/agents/factory-scenarios.md`. Gates no PR under issue `#914`.
2. **Hosted `S_MEAS` measurement run of `verifier-c5-coverage-trial.yml` on `main`:**
   - Evidence: Plan Section 2 (PR 1 -> PR 2 sequence) and Section 8 assumption 2.
   - Verdict path & permission: Permitted post-PR 1 execution stage (hard safety rule 8 requires merge to `main` before dispatch).
   - Responsible session & prerequisites: Authoring/control session after Hari merges PR 1, pushes pre-PR2 branch commit `S_MEAS` with the Q1a/Q2a/Q3b layout changes, and approves `1` dispatch on `main`.
   - Workload bound & exhaustion action: `1` dispatch of `72` matrix jobs (`71` `suite: fast` shards + `1` `suite: full` probe) bounded by `timeout-minutes: 300`; on failure, `phase-full-probe` relay timeout, or shard over `3,600 s`, stop and diagnose/split before PR 2.
   - Completion evidence & blocked gate: All `72` matrix jobs complete via `c5_runtime.py local-shard` with artifacts (`local-shard-receipt.json`, `projection.json`, `mutation-report.json` / `isolated/*/stryker/reports/mutation-report.json`, `trial-summary.json`, `timing.json`, `launcher.log`, `command.log`); blocks PR 2 `c5-runtime-qualification.json` creation.
3. **Post-PR 2 main-branch mutation acceptance run (`verifier-c5-mutation.yml`):**
   - Evidence: `docs/agents/factory-scenarios.md` line 20.
   - Verdict path & permission: Required on `main` after PR 2 merges any mutation input; cannot run before merge (`AGENTS.md` hard safety rule 8).
   - Responsible session & prerequisites: Authoring/control session after Hari merges PR 2 and approves `1` dispatch on `main`.
   - Workload bound & exhaustion action: `1` dispatch of `71` shards (or updated `S_MEAS` split count); on failure/incomplete summary, open a fix issue or recover per `docs/operations/verifier-mutation.md`.
   - Completion evidence & blocked gate: `summary.json` reporting `measurement_complete: true`, `break_passed: true`, and `commit` including PR 2's merge commit; blocks future scenario `verdict` PR publication (`docs/agents/factory-scenarios.md` line 20).

## 10. Acceptance commands and verification gates

Before opening/pushing PR 1 and PR 2:

1. PR 1 workflow verification: `git diff --stat origin/main` shows only `.github/workflows/verifier-c5-coverage-trial.yml`; `python3 scripts/azure-trigger-gate.py`; `bash infra/scripts/lifecycle/check-offline.sh`. For PR 2: `./scripts/verify-dotnet.sh --project Parchwell.Verifier.Tests` and `./scripts/verify-dotnet.sh --project Parchwell.ArchitectureTests`.
2. `python3 scripts/run-mutation-tests.py --start-dir tests/Parchwell.Verifier.Tests/Mutation --pattern 'test_c5_*.py'` (and hosted `.NET verification` Linux verification of the same script).
3. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base origin/main --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`.
4. `npm run check:docs` (0 warnings in changed files).
5. Cold review (`docs/agents/pull-requests.md` rule 8), hosted `.NET verification` CI pass, hosted Codex code + security review, and Hari's head approval + merge (`AGENTS.md` GOVERNANCE "Merge rule").

## 11. Plan-check questions (docs/agents/factory-planning.md step 1)

- **(a) Scaling with runtime-unknown count:** None in PR 1 edits (`1` workflow file); the `S_MEAS` run scales across fixed `72` matrix rows (`<= 256`), bounded by `timeout-minutes: 300` and inner `16,200 s` timeout (exhaustion action: split any shard exceeding `3,600 s` before PR 2). In PR 2, `c5_workflow.py` runs fixed `71` shards (`<= 256`).
- **(b) Stricter than authority:** Only pinning `isolated_config()` to `"coverage-analysis": "off"` beyond decision `7747113619` (required so isolated static mutants skip ~20 m coverage capture each).
- **(c) Unavailable code/behaviour checks:** PR 2's fresh v2 `c5-runtime-qualification.json` depends on `S_MEAS` hosted receipts produced after PR 1 merges and measures the pre-PR2 branch commit (listed in Section 8 and Section 9).
- **(d) Routes depended on (`e94af625b5da777dccc6d65bb57d5e2333c73d1f`):**
  1. `.github/workflows/dotnet-verification.yml:15-34` (`Docs skip gate`): classifies PR 1 as non-docs (`.github/workflows/`) and runs full verification.
  2. `.github/workflows/dotnet-verification.yml:35-129` (`.NET tests` running `scripts/verify-dotnet.sh:476-523`): builds and tests `Parchwell.Verifier.Tests` in normal, `mutation_only_build/test`, and `full_suite_build/test` configurations. Moving `TestChildStartInfo()` + `ProbeGateWatchdogChildTests` into `Component/MutationExcluded/ProbeGateHostTests.cs` keeps `full_suite_build` green when `ProbeGate/ProbeGateHostTests.cs` is removed under `ParchwellVerifierMutationOnly`.
  3. `.github/workflows/dotnet-verification.yml:147-186` (`Build-file gate`, `scripts/build-file-gate.py:8-72`): passes on PR 1 (no `.csproj` change); on PR 2 rejects `Parchwell.Verifier.Tests.csproj` line 21 as `unlisted-line`, routed via `scripts/gate-route.py:30-37` (`ROUTED-TO-HARI`) and passed by Hari's head-commit approval.
  4. `.github/workflows/dotnet-verification.yml:187-233` (`Mutation runtime qualification`):
     - `scripts/mutation-gate-inputs.py:21-58` (G3 via `scripts/gate-route.py`): passes on PR 1 (`.github/workflows/verifier-c5-coverage-trial.yml` untouched by G3); on PR 2 rejects `config_setting_changed` (`stryker-c5-config.json`) and `budget_raised` (`2700 -> 3600` under **Q2a**) as `ROUTED-TO-HARI`, cleared by Hari's head-commit approval.
     - `dotnet-verification.yml:228-233` runs `scripts/run-mutation-tests.py` (`test_c5_*.py`) and `c5_runtime.py check` directly (NO `gate-route.py`). Passes on PR 1 (`not_applicable` against `origin/main` / `qualified` on head); passes on PR 2 because PR 2 updates `VerifierResultCodec.cs`, `c5_runtime.py`, `c5_workflow.py`, `test_c5_*.py`, and `c5-runtime-qualification.json` together from `S_MEAS` branch measurement receipts (including updated `RESULT_CODEC_COHORT`/`RESULT_CODEC_P4_COHORT` source pins under **Q1a**; note `.github/workflows/verifier-c5-sizing.yml:58` also requires `c5-sizing-rows.json` which is absent on `main`, so `S_MEAS` is measured through `verifier-c5-coverage-trial.yml`).
  5. `.github/workflows/dotnet-verification.yml:262-265` (`Check verifier tests against main`, G2 `scripts/check-verifier-tests.py:1-63`): passes on PR 1 (no verifier test edits); on PR 2 routes fixture/method changes in `test_c5_*.py`, deleted `test_c5_companion_artifacts.py` + `test_c5_resize.py`, `VerifierResultCodecTests.cs`, and `ProbeGateHostTests.cs` (`ROUTED-TO-HARI`), cleared by Hari's head-commit approval.
  6. `.github/workflows/dotnet-verification.yml:280` (`scripts/check-dotnet-matrix.py`), `:281-293` (`scripts/azure-trigger-gate.py:22-45`), `:294-334` (`scripts/tests/test_*.py` including `test_gate_route.py` `RulePointerTests` at `306-331`), `:331` (`scripts/startup-bytes.py:1-40`), `:413-416` (`infra/scripts/lifecycle/check-offline.sh:36-65`), and `:421-439` (`scripts/codex-review-gate.py:1-40`): `workflow_dispatch`-only workflow passes `azure-trigger-gate.py`; `check-offline.sh` validates YAML uniqueness on modified/remaining workflows; `RulePointerTests` passes because `scripts/` and rule headings do not change; `Codex review gate` clears after hosted Codex code + security reviews pass.
  7. `npm run check:docs` (`scripts/docs-rules.mjs:1-21`, `.github/workflows/docs-advisory.yml`): passes with 0 warnings on modified docs (`items/914/`, `verifier-mutation.md`, `factory-merge-autonomy.md`).
  8. Post-merge `verifier-c5-mutation.yml` acceptance (`docs/agents/factory-scenarios.md` line 20): covered in Section 9 item 3.
- **(e) Inputs of checks the plan defines:** `c5_campaign.py` (`validate_jobs`, `validate_manifest`) reads expected matrix keys/targets from committed `verifier-c5-mutation.yml` and `c5_workflow.SHARDS` (independent configuration). `c5_runtime.py check` reads `shared_inputs` and `targets` directly from git objects at `--head` and compares against `c5-runtime-qualification.json`. `914_c5_pertest_qualification.py` verifies downloaded artifact file SHA-256 digests against GitHub API artifact digests independently. No check derives its expected structure from the data it judges (`none` self-referential checks).

## 12. Resolved decisions (`Q1–Q4`, approved by Hari on 2026-12-16)

1. **Q1 -> `(a)`:** Make `BuildOptionalRootFields()` `internal` in `src/Parchwell.Verifier/Common/Results/VerifierResultCodec.cs:1082`, add a direct `[Fact]` test in `tests/Parchwell.Verifier.Tests/Results/VerifierResultCodecTests.cs` (`71` `suite: fast` shards), carry required `source_sha` branch measurement support in PR 1's `verifier-c5-coverage-trial.yml`, and update `RESULT_CODEC_COHORT`/`RESULT_CODEC_P4_COHORT` source pins in `c5_workflow.py`, `test_c5_result_codec_cohort.py`, and `test_c5_cohort_source_pins.py`.
2. **Q2 -> `(a)`:** Raise `budget_seconds` in `c5_runtime.py` and `c5-runtime-qualification.json` from `2,700` to `3,600` (`60 m`).
3. **Q3 -> `(b)`:** Retire `tests/Parchwell.Verifier.Tests/Mutation/c5_resize.py` and `tests/Parchwell.Verifier.Tests/Mutation/test_c5_resize.py` in PR 2 alongside `c5_companion_artifacts.py`.
4. **Q4 -> `(b)`:** Add `1` bounded `suite: full` probe job (`phase-full-probe`, running `c5_runtime.py local-shard --shard phase --suite full`) to PR 1's `verifier-c5-coverage-trial.yml` (`72` jobs total) to verify `Component/MutationExcluded/ProbeGateHostTests.cs:24` behavior under `5.2.0` `perTest` during `S_MEAS`.

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" if implementing PR 1 or PR 2 requires changing any external contract in Section 4, any requirement in Section 5, or any forbidden path in Section 3, or if `S_MEAS` reveals any unmeasured target requiring `> 256` total jobs or `> 16,200 s` per job or `phase-full-probe` reveals a `suite: full` relay hang.

## 14. Sources and Reading list

- Issue [#914](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914) comments `7688889622`, `7692343239`, `7713673201`, `7725782112`, `7727034879`, `7747113619`, `7747481124`, `7747744396`, and `7747805260`.
- GitHub Actions official docs: matrix 256-job limit and Free-tier 20 concurrent job limit.

```reading-list
base e94af625b5da777dccc6d65bb57d5e2333c73d1f
change .config/dotnet-tools.json
change .github/workflows/verifier-c5-coverage-trial.yml
change .github/workflows/verifier-c5-mutation-companion.yml
change .github/workflows/verifier-c5-mutation-companion2.yml
change .github/workflows/verifier-c5-mutation.yml
change docs/agents/factory-merge-autonomy.md
change docs/operations/verifier-mutation.md
change src/Parchwell.Verifier/Common/Results/VerifierResultCodec.cs
change tests/Parchwell.Verifier.Tests/Component/MutationExcluded/ProbeGateHostTests.cs
change tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
change tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py
change tests/Parchwell.Verifier.Tests/Mutation/c5_companion_artifacts.py
change tests/Parchwell.Verifier.Tests/Mutation/c5_resize.py
change tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py
change tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py
change tests/Parchwell.Verifier.Tests/Mutation/layout/914_c5_pertest_qualification.py
change tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_campaign.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_cohort_source_pins.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_companion_artifacts.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_resize.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_result_codec_cohort.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_workflow.py
change tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj
change tests/Parchwell.Verifier.Tests/ProbeGate/ProbeGateHostTests.cs
change tests/Parchwell.Verifier.Tests/Results/VerifierResultCodecTests.cs
section .agents/skills/plan-pr/SKILL.md lines 1-44
section .config/dotnet-tools.json lines 1-12
section .github/CODEOWNERS lines 1-19
section .github/workflows/dotnet-verification.yml lines 15-129
section .github/workflows/dotnet-verification.yml lines 130-265
section .github/workflows/dotnet-verification.yml lines 266-345
section .github/workflows/dotnet-verification.yml lines 346-440
section .github/workflows/docs-advisory.yml lines 1-23
section .github/workflows/scenario.yml lines 1-40
section .github/workflows/verifier-c5-coverage-trial.yml lines 1-324
section .github/workflows/verifier-c5-mutation.yml lines 1-45
section .github/workflows/verifier-c5-mutation.yml lines 46-438
section .github/workflows/verifier-c5-mutation.yml lines 439-522
section .github/workflows/verifier-c5-sizing.yml lines 1-146
section AGENTS.md lines 1-144
section CLAUDE.md lines 1-30
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-merge-autonomy.md lines 37-49
section docs/agents/factory-planning.md heading Item lifecycle step 1: Plan and plan check
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/agents/factory-scenarios.md heading Layout scripts
section docs/agents/factory.md lines 70-140
section docs/agents/pull-requests.md heading Rules
section docs/agents/pull-requests.md heading Verification gates
section docs/operations/verifier-mutation.md lines 1-145
section infra/scripts/lifecycle/check-offline.sh lines 1-65
section scripts/azure-trigger-gate.py lines 1-45
section scripts/build-file-gate.py lines 1-100
section scripts/check-dotnet-matrix.py lines 1-25
section scripts/check-verifier-tests.py lines 1-80
section scripts/codex-review-gate.py lines 1-40
section scripts/docs-rules.mjs lines 1-25
section scripts/gate-route.py lines 1-100
section scripts/mutation-gate-inputs.py lines 1-120
section scripts/run-mutation-tests.py lines 1-40
section scripts/startup-bytes.py lines 1-40
section scripts/tests/test_gate_route.py lines 306-331
section scripts/verify-dotnet.sh lines 91-106
section scripts/verify-dotnet.sh lines 476-523
section src/Parchwell.Verifier/Common/Phase/B10FinalProjectionCodec.cs lines 1-40
section src/Parchwell.Verifier/Common/Results/VerifierResultCodec.cs lines 14-35
section src/Parchwell.Verifier/Common/Results/VerifierResultCodec.cs lines 1080-1095
section src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs lines 1-70
section src/Parchwell.Verifier/Judge/PhaseJudge.cs lines 1-60
section src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs lines 1-40
section src/Parchwell.Verifier/VerifyRun/Input/RestartManifestReader.cs lines 1-25
section src/Parchwell.Verifier/VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs lines 1-130
section tests/Parchwell.Verifier.Tests/Component/MutationExcluded/ProbeGateHostTests.cs lines 1-36
section tests/Parchwell.Verifier.Tests/Mutation/c5-fast-suite-excluded.json lines 1-14
section tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py lines 1-120
section tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py lines 150-250
section tests/Parchwell.Verifier.Tests/Mutation/c5_equivalence.py lines 1-40
section tests/Parchwell.Verifier.Tests/Mutation/c5_projection.py lines 1-40
section tests/Parchwell.Verifier.Tests/Mutation/c5_resize.py lines 1-70
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 328-395
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 1012-1065
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 2125-2145
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 4763-4820
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 4855-4865
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 5030-5090
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 5559-5707
section tests/Parchwell.Verifier.Tests/Mutation/c5_sizing_rows.py lines 1-40
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py lines 27-65
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py lines 66-274
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py lines 275-338
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py lines 627-649
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py lines 674-737
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py lines 1180-1240
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py lines 1716-1945
section tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json lines 1-56
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_cohort_source_pins.py lines 1-130
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_result_codec_cohort.py lines 112-177
section tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj lines 1-26
section tests/Parchwell.Verifier.Tests/ProbeGate/ProbeGateHostTests.cs lines 16-82
section tests/Parchwell.Verifier.Tests/ProbeGate/ProbeGateHostTests.cs lines 437-499
section tests/Parchwell.Verifier.Tests/Results/VerifierResultCodecTests.cs lines 895-933
```
