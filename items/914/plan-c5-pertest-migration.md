# Plan: migrate C5 verifier mutation to Stryker 5.2.0, perTest coverage, and one workflow

Issue: [#914](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914). Plan name: `c5-pertest-migration`. This is the contract-grade plan for migrating the C5 verifier mutation gate across two ordered pull requests (`c5-pertest-sizing-prep` and `c5-pertest-single-workflow`) under docs/agents/factory.md "Item lifecycle" step 3.

Revision 2. Base: `main` at e94af625b5da777dccc6d65bb57d5e2333c73d1f. Line numbers below are on that commit.

Changes since Revision 1 (applying `plan-check` [comment 7747481124](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914#issuecomment-7747481124)):

- Resolve the `full_suite_build` breakage on `ProbeGateHostTests`: move `TestChildStartInfo()` and `ProbeGateWatchdogChildTests` (`tests/Parchwell.Verifier.Tests/ProbeGate/ProbeGateHostTests.cs:453-498`) into `tests/Parchwell.Verifier.Tests/Component/MutationExcluded/ProbeGateHostTests.cs` before removing `ProbeGate/ProbeGateHostTests.cs` under `ParchwellVerifierMutationOnly` in PR 2, and test `full_suite_build` + `suite: full` explicitly.
- Add `## Deferred work` covering Option 3 (`docs/agents/factory-scenarios.md`), the post-PR 1 `S_MEAS` measurement dispatch, and the post-PR 2 main-branch acceptance run (`verifier-c5-mutation.yml`).
- Separate PR 1 cleanly: PR 1 edits only `.github/workflows/verifier-c5-coverage-trial.yml` (`0` mutation inputs or `.cs` files modified), while Q1a/Q1b/Q1c route implications (including cohort `source_sha256` pins in `test_c5_result_codec_cohort.py` and `test_c5_cohort_source_pins.py`, and `.github/workflows/verifier-c5-sizing.yml:58` / `c5-sizing-rows.json` absence on `main`) are stated accurately.
- Pin exact `PRIMARY_CUTS`, `COHORTS`, and byte offsets for all 5 heavy-static targets (`66` jobs total, or `69` under Q1b, keeping all existing cohort definitions and `NATIVE_INVENTORIES` intact).
- Complete Question `(d)` with all routes in `.github/workflows/dotnet-verification.yml`, `scripts/verify-dotnet.sh`, `scripts/azure-trigger-gate.py`, `infra/scripts/lifecycle/check-offline.sh`, `scripts/codex-review-gate.py`, `scripts/startup-bytes.py`, `npm run check:docs` (`scripts/docs-rules.mjs`), and post-merge `verifier-c5-mutation.yml` acceptance, plus `plan-check` non-blocking reading-list and citation fixes.
- Clarify Section 7 standing fixture rule to cover `test_c5_resize.py` and `test_c5_cohort_*.py`, enforce strict Rule 2 `(a)`/`(b)` bounds separately from retired-feature test removal, and require listing every fixture change with its forcing check in PR 2 implementation notes.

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

Tool attribution: the session authoring this plan runs in Antigravity acting as `haripraghash-bot`. No `ready-for-agent` implementation claim applies until Hari answers Section 12 and approves the checked plan (`docs/agents/factory-control.md` "Plan approval").

## 2. Split by scope and size estimates

The migration splits into two ordered pull requests (docs/agents/factory.md "Item lifecycle" step 3 "Split by scope") because PR 2's `c5-runtime-qualification.json` requires fresh `measured` `timing_evidence` from a completed hosted run on `main` (`S_MEAS`) covering every shard of the new single-workflow layout before `c5_runtime.py check` in `.NET verification` can pass:

### PR 1: `c5-pertest-sizing-prep` (full hosted measurement workflow update)

Scope of PR 1:

- Modify **only** `.github/workflows/verifier-c5-coverage-trial.yml` (`workflow_dispatch`-only, outside `c5_runtime.py`'s `input_maps` and `scripts/mutation-gate-inputs.py`'s checked files) so that once merged to `main` (`S_MEAS`), one authorized dispatch measures every job of the proposed single-workflow layout defined in Section 4 (`66` jobs under Q1c/Q1a-deferred, or `69` jobs under Q1b when `BuildOptionalRootFields()` lines `1082-1091` are isolated across 3 primary spans) under Stryker.NET `5.2.0` (`perTest` main pass, explicit `"coverage-analysis": "off"` for isolated static-mutant sub-invocations, and `ProbeGate/ProbeGateHostTests.cs` partial-split/excluded only inside the ephemeral runner checkout, retaining `TestChildStartInfo()` + `ProbeGateWatchdogChildTests` compilation compatibility).
- Retain `mutation-report.json`, `trial-summary.json`, `command.log`, and `timing.json` per job with 90-day artifact retention so PR 2's layout script can bind every shard in `c5-runtime-qualification.json` to `S_MEAS` with verified artifact SHA-256 digests.
- Note on Q1a (`VerifierResultCodec.cs` edit): Under Q1b (recommended in Section 12) or Q1c, `VerifierResultCodec.cs` stays untouched (`0` cohort `source_sha256` changes), so PR 1 touches only `.github/workflows/verifier-c5-coverage-trial.yml`. If Hari selects Q1a instead, `verifier-c5-coverage-trial.yml` in PR 1 additionally accepts an optional `source_sha` branch input (verified on a branch of this repository, matching `.github/workflows/verifier-c5-sizing.yml:47-52`) so a pre-PR2 branch commit modifying `VerifierResultCodec.cs:1082`, `VerifierResultCodecTests.cs`, and cohort pins (`c5_workflow.py`, `test_c5_result_codec_cohort.py`, `test_c5_cohort_source_pins.py`) can be measured before PR 2 runs `c5_runtime.py check`.

Estimated size for PR 1 (estimate as of 2026-12-15, based on current `verifier-c5-coverage-trial.yml` of 302 lines): 1 file changed (`verifier-c5-coverage-trial.yml`), ~+140 / -30 lines.

### PR 2: `c5-pertest-single-workflow` (production migration and companion retirement)

Blocked until PR 1 merges at `S_MEAS` and the single measurement dispatch completes on `main`. Scope of PR 2:

- Upgrade `dotnet-stryker` from `"5.0.0"` to `"5.2.0"` in `.config/dotnet-tools.json` (line 6).
- Move `TestChildStartInfo()` and `ProbeGateWatchdogChildTests` (`tests/Parchwell.Verifier.Tests/ProbeGate/ProbeGateHostTests.cs:453-498`) into `tests/Parchwell.Verifier.Tests/Component/MutationExcluded/ProbeGateHostTests.cs` (inside `public sealed partial class ProbeGateHostTests`) so `Component/MutationExcluded/ProbeGateHostTests.cs` remains self-contained when `ParchwellVerifierMutationFullSuite=true` (`full_suite_build`), with `ProbeGate/ProbeGateHostTests.cs` retaining lines 1-452 (`59` fast-suite tests).
- Append `;ProbeGate/ProbeGateHostTests.cs` to `Remove` inside `<ItemGroup Condition="'$(ParchwellVerifierMutationOnly)' == 'true'">` in `tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj` (line 21).
- Set `"coverage-analysis": "perTest"` in `tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json` (line 54).
- Update `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py`:
  - Set `BASE_CONFIG["stryker-config"]["coverage-analysis"] = "perTest"` (line 335).
  - Pin `isolated_config()` (lines 729-736) so `"coverage-analysis"` is `"off"` for every isolated static-mutant child invocation.
  - Replace `TARGETS` (lines 27-62) and `PRIMARY_CUTS` (lines 63-274) with the measured single-workflow table pinned in Section 4 (keeping all existing `COHORTS` definitions intact under Q1b/Q1c, or updated per Q1a), splitting any target that exceeded `budget_seconds` in `S_MEAS` under Q2. Under Q1b, extend `static_regions()` / `PRIMARY_CUTS` to isolate `BuildOptionalRootFields()` (`[67310, 67997)`).
  - Simplify `aggregate()` (lines 1716-1800+) to read single-run `campaign.json` (`runs = {"coordinator": ...}`) and shard directories from `--input-dir` with no companion download or peer-manifest dependency.
- Update `.github/workflows/verifier-c5-mutation.yml`:
  - Remove `companion_run_id`, `companion_run_attempt`, `companion2_run_id`, and `companion2_run_attempt` from `on.workflow_dispatch.inputs` (lines 6-23), retaining `suite` (`fast` | `full`, default `fast`).
  - Replace `jobs.mutation.strategy.matrix.include` (lines 44-400+) with the complete `<= 256`-job single-workflow matrix matching `c5_workflow.SHARDS`.
  - Update `jobs.aggregate` (lines 439-522) to run `c5_campaign.py prepare` for the single coordinator run, remove `Download companion shard evidence` and `c5_companion_artifacts.py`, and retain coordinator artifact download, `Combine raw C5 populations`, and `Retain aggregate evidence`.
- Retire deleted files:
  - `.github/workflows/verifier-c5-mutation-companion.yml`
  - `.github/workflows/verifier-c5-mutation-companion2.yml`
  - `.github/workflows/verifier-c5-coverage-trial.yml`
  - `tests/Parchwell.Verifier.Tests/Mutation/c5_companion_artifacts.py`
  - `tests/Parchwell.Verifier.Tests/Mutation/test_c5_companion_artifacts.py`
- Update `tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py` and `tests/Parchwell.Verifier.Tests/Mutation/test_c5_campaign.py` for single-run (`coordinator`-only) `prepare` and `terminal` validation.
- Update `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` and `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py`:
  - Add `ProbeGate/ProbeGateHostTests.cs` to `EXCLUDED` and `REMOVE` (lines 388-395).
  - Retire `COMPANION_WORKFLOW`, `COMPANION2_WORKFLOW`, `COMPANION2_LIMIT`, and companion `input_maps` membership; validate single-workflow `workflow_layout` (`<= 256` jobs) matching `workflow.SHARDS`.
  - Update `shape()` (`budget_seconds` per Q2) and validate fresh `kind: "measured"` v2 `timing_evidence` linked to `S_MEAS` directly without triggering legacy pre-`5.2.0` `off`-mode `CONSUMER_BRIDGE`, `TIMING_MARGIN_PRIOR`, or `PAIRED_TAIL_PRIOR` historical checks.
- Update `tests/Parchwell.Verifier.Tests/Mutation/test_c5_workflow.py` and (per Q3) `tests/Parchwell.Verifier.Tests/Mutation/c5_resize.py` + `tests/Parchwell.Verifier.Tests/Mutation/test_c5_resize.py` (update `WORKFLOWS` tuple in `c5_resize.py:48-50` to `.github/workflows/verifier-c5-mutation.yml` under Q3a, or remove under Q3b), plus `test_c5_result_codec_cohort.py` and `test_c5_cohort_source_pins.py` only if Q1a changes `VerifierResultCodec.cs`.
- Commit `tests/Parchwell.Verifier.Tests/Mutation/layout/914_c5_pertest_qualification.py` (`docs/agents/factory-scenarios.md` "Layout scripts") and generate fresh v2 `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` bound to `S_MEAS`.
- Update `docs/operations/verifier-mutation.md` (single-workflow dispatch, `perTest` runtime qualification, Q1/Q2 record) and `docs/agents/factory-merge-autonomy.md` line 42 (remove deleted `c5_companion_artifacts.py` from class A2).

Estimated size for PR 2 (estimate as of 2026-12-15, based on deleting 3 workflows + 2 companion scripts and collapsing 450 shard entries to ~66): ~18 files changed or deleted, ~+750 / -4,800 lines.

## 3. Scope and forbidden paths

Allowed paths: see Section 2 PR 1 and PR 2 lists (`tests/Parchwell.Verifier.Tests/Mutation/layout/914_c5_pertest_qualification.py` created in PR 2; under Q1b/Q1c, `src/Parchwell.Verifier/` is NOT modified).

Must NOT change:

- `docs/agents/factory-scenarios.md` (Option 3 deferred).
- Any `scripts/*.py` or `scripts/*.mjs`, `.github/workflows/dotnet-verification.yml`, `.github/workflows/scenario.yml`, `.github/CODEOWNERS`, `AGENTS.md`, or `CLAUDE.md`.
- `tests/Parchwell.Verifier.Tests/Mutation/c5-fast-suite-excluded.json`, `c5_equivalence.py`, `c5_projection.py`, and `c5_sizing_rows.py`.
- `scenarios/` and `results/`.

Protected paths: `/.*/` (workflows), `/docs/agents/` (H2), `.config/dotnet-tools.json`, and `tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj` (G4 `unlisted-line`), `stryker-c5-config.json` (G3 `config_setting_changed`), and `tests/Parchwell.Verifier.Tests/Mutation/*` (G2/G3). Every non-item PR under this plan waits for Hari's head-commit approval and Hari's merge (`AGENTS.md` GOVERNANCE "Merge rule"; `scripts/gate-route.py`).

## 4. External contracts and pinned shard layout

1. **GitHub Actions limits (GitHub Docs):** Matrix limit is **256** jobs per workflow run (`https://docs.github.com/en/actions/using-jobs/using-a-matrix-for-your-jobs`); GitHub Free public repository concurrency limit is **20** concurrent jobs across the account (`https://docs.github.com/en/actions/reference/limits`). With `66` jobs (or `69` under Q1b), one `verifier-c5-mutation.yml` workflow stays well under 256 and finishes in ~4 runner waves.
2. **Stryker.NET `5.2.0` (`dotnet-stryker`):** Pinned in `.config/dotnet-tools.json`. Uses `"coverage-analysis": "perTest"` for shard main runs and explicit `"coverage-analysis": "off"` for single-mutant isolated static-region invocations (`isolated_config`).
3. **Pinned 66-job layout on `e94af625` (`69` jobs under Q1b; 35 targets, preserving all existing `COHORTS`):**
   - **24 targets with `0` isolated static mutants (`count = 1`, `1` whole-file `perTest` job each = `24` jobs):** `phase`, `a01`, `single-action-repeat`, `batching`, `b10-intake`, `b10-judge`, `b10-phase-registrations`, `b10-late-write`, `b10-sweep`, `b10-sweep-judge`, `b10-final-sweep-handler`, `b10-final-repeat-evidence`, `b10-final-classification`, `b10-final-projection`, `b10-final-registrations`, `b10-final-judge`, `duplicate-breakdown`, `duplicate-classifier`, `outcome-classifier`, `abrupt-classification`, `phase-candidate-codec`, `consumer-judgement`, `consumer-repeat-extension`, and `consumer-c14`.
   - **6 targets with `1` to `11` isolated static mutants (`count = 1`, `1` whole-file job each; main pass `perTest`, isolated static invocations `off` = `6` jobs):** `publication` (`11` isolated in run `49081554681`), `workload` (`4`), `idle-observation` (`8`), `b10-repeat` (`5`), `b10-sweep-codec` (`6`), `verify-run-handler` (`3`). Any target whose `S_MEAS` time exceeds `budget_seconds` splits its top `static_regions` into 1 primary static shard + 1 `-crossing` `perTest` shard before PR 2 freezes its table.
   - **5 heavy-static targets (`> 11` isolated static mutants; `36` physical jobs total, preserving all existing `COHORTS` and byte cuts around `static_regions`):**
     - `b10-restart-manifest` (`VerifyRun/Input/RestartManifestReader.cs`, `static_regions` end at offset `648`, line 13): `TARGETS` `count = 2`, `PRIMARY_CUTS = (516, 648)` -> **3 jobs** (`p1` `[0,516)`, `p2` `[516,648)`, `crossing` `[648,8596)`).
     - `single-action-configuration` (`VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs`, `static_regions` `[(314,370),(370,595),(11134,11241),(11241,11371)]`, lines 11-122): `TARGETS` `count = 4`, `PRIMARY_CUTS = (596, 11133, 11241, 11371)` -> **5 jobs** (`p1` `[0,596)`, `p2` `[596,11133)` non-static `perTest`, `p3` `[11133,11241)`, `p4` `[11241,11371)`, `crossing` `[11371,53760)` non-static `perTest`).
     - `verifier-result-codec` (`Common/Results/VerifierResultCodec.cs`, `static_regions` `[(354,476),(477,807),(808,905),(906,1133),(1134,1376)]`, lines 14-31): under Q1a/Q1c, `TARGETS` `count = 4`, `PRIMARY_CUTS = (476, 807, 1133, 1376)` -> **7 jobs** (`p1`, existing cohorts `p2-a`/`p2-b`, `p3`, existing cohorts `p4-a`/`p4-b`, `crossing` `[1376,68817)`). Under Q1b (isolating `BuildOptionalRootFields()` lines 1082-1091, UTF-16 `[67310, 67997)`), `TARGETS` `count = 8`, `PRIMARY_CUTS = (476, 807, 1133, 1376, 67310, 67550, 67780, 67997)` -> **10 jobs** (`p1`, `p2-a/b`, `p3`, `p4-a/b`, `p5` `[1376,67310)` main non-static `perTest`, `p6` `[67310,67550)`, `p7` `[67550,67780)`, `p8` `[67780,67997)` isolated static shards, `crossing` `[67997,68817)`), preserving every `RESULT_CODEC_COHORT` and `RESULT_CODEC_P4_COHORT` identity hash unchanged.
     - `b10-final-projection-codec` (`Common/Phase/B10FinalProjectionCodec.cs`, `static_regions` end at `2198`, line 32): `TARGETS` `count = 3`, `PRIMARY_CUTS = (1109, 1747, 2198)` -> **7 jobs** (existing cohorts `p1-a/b`, `p2-a/b`, `p3-a/b`, `crossing` `[2198,19459)`).
     - `consumer-phase-evidence` (`Judge/ConsumerPhaseEvidence.cs`, `static_regions` end at `4498`, line 66): `TARGETS` `count = 8`, `PRIMARY_CUTS = (2081, 2413, 2740, 2961, 3253, 3775, 3986, 5592)` -> **14 jobs** (existing cohorts `p1-a/b/c`, `p2-a/b/c`, `p3-a/b`, plus `p4..p8`, `crossing` `[5592,39209)`).
   - Total = `24 + 6 + (3 + 5 + 7 + 7 + 14) = 66` jobs (`69` under Q1b), all `< 256`.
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

1. **Q1 (`BuildOptionalRootFields()` `.cctor` mutants `6193` and `6203` in `VerifierResultCodec.cs:1084,1087`):** Because `OptionalRootFields` (`VerifierResultCodec.cs:21`) caches `BuildOptionalRootFields()` once per process and `c5_workflow.py:674` does not isolate helper methods, adding a `Write`/`Read` test alone does not kill `6193` or `6203` in-process; only `ProbeGateHostTests.RunProductionAsync` spawning a fresh process caught them (`49081554681`). Choose one:
   - **(b) (Recommended -- cleanest route)** Keep `VerifierResultCodec.cs` untouched (`0` `src/` H4 edits and `0` cohort `source_sha256` re-pinning in `test_c5_result_codec_cohort.py` / `test_c5_cohort_source_pins.py`) and isolate `BuildOptionalRootFields()` (`[67310, 67997)`) in `c5_workflow.py` (`3` isolated shards, `69` total matrix jobs). Kills `6193`, `6203`, and exposes the other 20 optional-root-field mutants to fresh-process `VerifierResultCodecTests`.
   - **(a)** Make `BuildOptionalRootFields()` `internal` in `VerifierResultCodec.cs:1082` and add a direct `[Fact]` test in `VerifierResultCodecTests.cs` (kills all 22 mutants in-process without isolation). Note: changes `VerifierResultCodec.cs` `source_sha256`, so PR 1 must also carry `source_sha` branch-measurement support in `verifier-c5-coverage-trial.yml` and re-pin `RESULT_CODEC_COHORT` + `RESULT_CODEC_P4_COHORT` before `.NET verification` passes.
   - **(c)** Keep `VerifierResultCodec.cs` and `static_regions` untouched and accept losing those 2 `-0.013` pp `.cctor` kills when `ProbeGateHostTests.cs` is excluded.
2. **Q2 (`budget_seconds` in `c5-runtime-qualification.json`):** `VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs` took `2,877.5 s` (`48.0 m`) as one whole-file `perTest` job in run `49478565747`, above the current `2,700 s` (`45 m`) `budget_seconds` cap (`c5_runtime.py:2130`). Choose one:
   - **(a) (Recommended)** Raise `budget_seconds` from `2,700` to `3,600` (`60 m`) so `SingleActionConfigurationJudgement.cs` (`[596, 11133)` + `[11371, 53760)`) and other whole targets do not need non-static mid-body splits.
   - **(b)** Keep `budget_seconds` at `2,700` and split any non-static target exceeding `2,700 s` in `S_MEAS` into 2 halves (`p1` and `crossing`).
3. **Q3 (`c5_resize.py`, `test_c5_resize.py`, and `verifier-c5-sizing.yml`):** Once targets run unsharded (except top static declarations), manual span-resizing scripts are rarely needed. Choose one:
   - **(a) (Recommended)** Update `c5_resize.py` (`WORKFLOWS` constant at lines `48-50` -> `.github/workflows/verifier-c5-mutation.yml` only) and `test_c5_resize.py` so they remain valid on single-workflow `main`, and keep `verifier-c5-sizing.yml`.
   - **(b)** Retire `c5_resize.py` and `test_c5_resize.py` in PR 2 alongside `c5_companion_artifacts.py`.

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" if implementing PR 1 or PR 2 requires changing any external contract in Section 4, any requirement in Section 5, or any forbidden path in Section 3, or if `S_MEAS` reveals any unmeasured target requiring `> 256` total jobs or `> 16,200 s` per job.

## 14. Sources and Reading list

- Issue [#914](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914) comments `7688889622`, `7692343239`, `7713673201`, `7725782112`, `7727034879`, `7747113619`, and `7747481124`.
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
section .config/dotnet-tools.json lines 1-12
section .github/CODEOWNERS lines 1-19
section .github/workflows/dotnet-verification.yml lines 15-129
section .github/workflows/dotnet-verification.yml lines 130-265
section .github/workflows/dotnet-verification.yml lines 266-345
section .github/workflows/dotnet-verification.yml lines 346-440
section .github/workflows/docs-advisory.yml lines 1-23
section .github/workflows/scenario.yml lines 1-40
section .github/workflows/verifier-c5-coverage-trial.yml lines 1-302
section .github/workflows/verifier-c5-mutation.yml lines 1-45
section .github/workflows/verifier-c5-mutation.yml lines 439-522
section .github/workflows/verifier-c5-sizing.yml lines 1-120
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
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 5030-5090
section tests/Parchwell.Verifier.Tests/Mutation/c5_sizing_rows.py lines 1-40
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py lines 27-65
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py lines 275-338
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py lines 674-737
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py lines 1716-1760
section tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json lines 1-56
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_cohort_source_pins.py lines 1-130
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_result_codec_cohort.py lines 112-177
section tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj lines 1-26
section tests/Parchwell.Verifier.Tests/ProbeGate/ProbeGateHostTests.cs lines 16-82
section tests/Parchwell.Verifier.Tests/ProbeGate/ProbeGateHostTests.cs lines 437-499
section tests/Parchwell.Verifier.Tests/Results/VerifierResultCodecTests.cs lines 895-933
```
