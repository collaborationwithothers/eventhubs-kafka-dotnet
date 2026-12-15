# Plan: migrate C5 verifier mutation to Stryker 5.2.0, perTest coverage, and one workflow

Issue: [#914](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914). Plan name: `c5-pertest-migration`. This is the contract-grade plan for migrating the C5 verifier mutation gate across two ordered pull requests (`c5-pertest-sizing-prep` and `c5-pertest-single-workflow`) under docs/agents/factory.md "Item lifecycle" step 3.

Revision 1. Base: `main` at e94af625b5da777dccc6d65bb57d5e2333c73d1f. Line numbers below are on that commit.

## 1. Goal and authority

Running the C5 verifier mutation gate with `coverage-analysis: off` on Stryker.NET `5.0.0` requires 450 physical shard jobs (`178 + 247 + 25`) across three workflows (`verifier-c5-mutation.yml`, `verifier-c5-mutation-companion.yml`, and `verifier-c5-mutation-companion2.yml`), forcing manual byte-offset span cutting when targets grow and queuing ~23 waves across GitHub Free's 20 concurrent Linux runners. This plan moves C5 verifier mutation to Stryker.NET `5.2.0` with `coverage-analysis: perTest` (keeping single-mutant isolated static-region runs on `off`), excludes `ProbeGate/ProbeGateHostTests.cs` from the `ParchwellVerifierMutationOnly` build after handling the two `BuildOptionalRootFields()` `.cctor` mutants (`6193` and `6203`), and collapses all 35 targets into one workflow (`.github/workflows/verifier-c5-mutation.yml`) while retiring both companion workflows, `verifier-c5-coverage-trial.yml`, and `c5_companion_artifacts.py`.

Authorities, in creation order (docs/agents/factory.md "Item lifecycle" step 3):

1. Issue [#914](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914) Request 1 and Request 2 findings ([comment 7688889622](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914#issuecomment-7688889622), [comment 7692343239](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914#issuecomment-7692343239)).
2. Decision [7713673201](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914#issuecomment-7713673201) and dispatch approval [7725782112](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914#issuecomment-7725782112) authorizing the Stryker `5.2.0` `perTest` trial without `ProbeGate/ProbeGateHostTests.cs`, and its findings ([comment 7727034879](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914#issuecomment-7727034879), hosted run `49478565747`):
   - `Judge/PhaseJudge.cs` (`301` tested): `2,651.7 s` (`44.2 m`), `0` relay-ack timeouts, `0` `Dubious` tests, `0` status disagreements across `318` matched mutants vs `off` (`72.3 m` in run `49230523336`).
   - `VerifyRun/Consumer/Judgement/ConsumerJudgement.cs` (`1,247` tested, previously `57` shards): `2,280.6 s` (`38.0 m`), `0` `Dubious` tests (`10.63x` less runner time than `404.0` runner-minutes in run `49081554681`).
   - `VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs` (`2,024` tested, previously `50` shards): `2,877.5 s` (`48.0 m`), `0` `Dubious` tests (`12.19x` less runner time than `584.7` runner-minutes in run `49081554681`; `19` static mutants all `Killed`).
   - Full 35-target audit across all `450` `c5-mutation-*` artifacts (`11,885` killed mutants) from run `49081554681` + companions (`49081529810`, `49081531565`): `34` targets have `0` kills from `ProbeGateHostTests.cs`; `Common/Results/VerifierResultCodec.cs` has `2` mutants (`6193` at line 1084, `6203` at line 1087 in `BuildOptionalRootFields()`) killed only by four `ProbeGateHostTests` methods calling `RunProductionAsync`.
3. Decision [7747113619](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914#issuecomment-7747113619) (2026-12-15): approving Option 2 (full simplification on issue #914) and deferring Option 3 (changed-targets-only acceptance in `docs/agents/factory-scenarios.md`) until after the new single-workflow gate runs cleanly on `main`.

Tool attribution: the session authorizing and authoring this plan runs in Antigravity acting as `haripraghash-bot`. No `ready-for-agent` claim is implied until Hari approves this plan and answers Section 12.

## 2. Split by scope and size estimates

The migration splits into two ordered pull requests (docs/agents/factory.md "Item lifecycle" step 3 "Split by scope") because `c5-runtime-qualification.json` in PR 2 requires fresh `measured` `timing_evidence` from a completed hosted run on `main` covering every shard of the new single-workflow layout before `c5_runtime.py check` on `.NET verification` can pass:

### PR 1: `c5-pertest-sizing-prep` (preparation and full hosted measurement)

Scope of PR 1:

- Resolve Open Question Q1 (Section 12). Note `.github/workflows/dotnet-verification.yml:229` runs `c5_runtime.py check` directly (without `gate-route.py`) and rejects any `target_sources` hash change unless backed by `timing_evidence` bound to a commit holding that changed source (`c5_runtime.py:1030,4860`):
  - Under Q1b (`c5_workflow.py` `static_regions` isolates `BuildOptionalRootFields()`) or Q1c (no codec change), `VerifierResultCodec.cs` stays untouched on `main`; PR 1 modifies only `.github/workflows/verifier-c5-coverage-trial.yml` (to measure all 62 or 65 jobs on `main`) and needs zero qualification edit before merge.
  - Under Q1a (`BuildOptionalRootFields()` made `internal` in `src/Parchwell.Verifier/Common/Results/VerifierResultCodec.cs:1082` + unit test added in `tests/Parchwell.Verifier.Tests/Results/VerifierResultCodecTests.cs`), the PR branch commit is first measured via `verifier-c5-sizing.yml` (or `Q1a` lands in a dedicated pre-PR2 commit) so `c5-runtime-qualification.json` binds `VerifierResultCodec.cs` before `.NET verification` passes.
- Update `.github/workflows/verifier-c5-coverage-trial.yml` (`workflow_dispatch`-only, untouched by `c5_runtime.py` and `scripts/mutation-gate-inputs.py`) to run one `62`-job (or `65`-job under Q1b) hosted measurement across all 35 targets (`24` 0-static whole files + `6` light-static whole files + `32` shards across the `5` heavy-static targets defined in Section 4, plus `BuildOptionalRootFields()` shards if Q1b) on Stryker.NET `5.2.0`, using `perTest` for non-static work, `off` for isolated static-mutant sub-invocations, and excluding `ProbeGate/ProbeGateHostTests.cs` in the ephemeral checkout only. Upload `mutation-report.json`, `trial-summary.json`, `command.log`, and `timing.json` per job with 90-day retention (`artifacts` digest + SHA-256) so PR 2 can bind every shard to real hosted evidence from commit `S_MEAS`.

After Hari merges PR 1 to `main` (producing commit `S_MEAS`) and approves `1` dispatch of `.github/workflows/verifier-c5-coverage-trial.yml` on `main`, that run measures all 62 jobs on `S_MEAS` and yields exact wall-clock timings, `observed_workers`, `main_mutants`, `isolated_seconds`, and `artifact_sha256` per job.

Estimated size for PR 1 (estimate as of 2026-12-15, based on current `verifier-c5-coverage-trial.yml` of 324 lines and `VerifierResultCodecTests.cs` of 1,527 lines): ~3-4 files changed, ~+120 / -25 lines.

### PR 2: `c5-pertest-single-workflow` (production migration and companion retirement)

Blocked until PR 1 merges at `S_MEAS` and the single measurement dispatch completes. Scope of PR 2:

- Upgrade `dotnet-stryker` from `"5.0.0"` to `"5.2.0"` in `.config/dotnet-tools.json` (line 6).
- Append `;ProbeGate/ProbeGateHostTests.cs` to the `Remove` attribute inside `<ItemGroup Condition="'$(ParchwellVerifierMutationOnly)' == 'true'">` in `tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj` (line 21).
- Set `"coverage-analysis": "perTest"` in `tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json` (line 54).
- Update `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py`:
  - Set `BASE_CONFIG["stryker-config"]["coverage-analysis"] = "perTest"`.
  - Pin `isolated_config()` (lines 729-736) so `"coverage-analysis"` is `"off"` for every isolated static-mutant child invocation.
  - Replace `TARGETS`, `PRIMARY_CUTS`, and `COHORTS` with the `62`-job single-workflow layout verified by `S_MEAS` (splitting only if any single job in `S_MEAS` exceeded the approved `budget_seconds` under Q2).
  - Simplify `aggregate()` (lines 1716-1800+) to validate a single-run `campaign.json` (`runs = {"coordinator": ...}`) and read all shard directories from `--input-dir` without companion artifacts.
- Update `.github/workflows/verifier-c5-mutation.yml`:
  - Remove dispatch inputs `companion_run_id`, `companion_run_attempt`, `companion2_run_id`, and `companion2_run_attempt` (lines 6-23), retaining only `suite` (`fast` | `full`).
  - Replace `jobs.mutation.strategy.matrix.include` with the complete `<= 256`-job matrix matching `c5_workflow.SHARDS`.
  - Update `jobs.aggregate` (lines 439-522) to run single-run `c5_campaign.py prepare --repository ... --commit ... --coordinator-run-id ... --coordinator-attempt ... --output ...`, remove `Download companion shard evidence` and `c5_companion_artifacts.py` references, and retain `Download coordinator shard evidence`, `Combine raw C5 populations`, and `Retain aggregate evidence`.
- Retire deleted files:
  - `.github/workflows/verifier-c5-mutation-companion.yml`
  - `.github/workflows/verifier-c5-mutation-companion2.yml`
  - `.github/workflows/verifier-c5-coverage-trial.yml`
  - `tests/Parchwell.Verifier.Tests/Mutation/c5_companion_artifacts.py`
  - `tests/Parchwell.Verifier.Tests/Mutation/test_c5_companion_artifacts.py`
- Update `tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py` (single `coordinator` run role, no companion polling or download checks) and `tests/Parchwell.Verifier.Tests/Mutation/test_c5_campaign.py`.
- Update `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` and `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py`:
  - Update `EXCLUDED` and `REMOVE` (lines 388-395) to include `ProbeGate/ProbeGateHostTests.cs`.
  - Retire `COMPANION_WORKFLOW`, `COMPANION2_WORKFLOW`, `COMPANION2_LIMIT`, and companion `input_maps` requirements; validate single-workflow matrix (`<= 256` jobs) matching `workflow.SHARDS`.
  - Update `shape()` (`budget_seconds` per Q2) and add clean v2 fresh-measurement validation path so a qualification whose `timing_evidence` is 100% `kind: "measured"` at `S_MEAS` with no legacy `off`-mode `source_commit` bridges is validated cleanly without invoking historical `CONSUMER_BRIDGE`/`TIMING_MARGIN_PRIOR`/`PAIRED_TAIL_PRIOR` comparisons.
- Update `tests/Parchwell.Verifier.Tests/Mutation/test_c5_workflow.py` to match the single-run, `perTest`/`off`-isolated layout.
- Update `tests/Parchwell.Verifier.Tests/Mutation/c5_resize.py` and `tests/Parchwell.Verifier.Tests/Mutation/test_c5_resize.py` (or retire per Q3).
- Commit `tests/Parchwell.Verifier.Tests/Mutation/layout/914_c5_pertest_qualification.py` (per `docs/agents/factory-scenarios.md` "Layout scripts", stdlib-only, reading `S_MEAS` artifacts from an external directory and checking every SHA-256) and regenerate `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` with fresh v2 `measured` evidence from `S_MEAS`.
- Update `docs/operations/verifier-mutation.md` (single-workflow dispatch and `perTest` runtime qualification rules) and `docs/agents/factory-merge-autonomy.md` line 42 (remove deleted `c5_companion_artifacts.py` from the listed file names).

Estimated size for PR 2 (estimate as of 2026-12-15, based on deleting 3 workflows + 2 companion scripts and collapsing 450 shard entries): ~16 files changed or deleted, ~+700 / -4,800 lines (mostly deleting 272 companion matrix rows, historical qualification entries, and companion-only test cases).

## 3. Scope and forbidden paths

Allowed paths across PR 1 and PR 2:

- PR 1: `.github/workflows/verifier-c5-coverage-trial.yml`, `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, and (under Q1a) `src/Parchwell.Verifier/Common/Results/VerifierResultCodec.cs` + `tests/Parchwell.Verifier.Tests/Results/VerifierResultCodecTests.cs` (or under Q1b, `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py`).
- PR 2: `.config/dotnet-tools.json`, `tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj`, `tests/Parchwell.Verifier.Tests/Mutation/*` (except `c5-fast-suite-excluded.json`, `c5_equivalence.py`, `c5_projection.py`, and `c5_sizing_rows.py`, which stay unchanged unless Q3 touches `c5_sizing_rows.py`), `.github/workflows/verifier-c5-mutation.yml`, deleted workflows `.github/workflows/verifier-c5-mutation-companion.yml`, `.github/workflows/verifier-c5-mutation-companion2.yml`, `.github/workflows/verifier-c5-coverage-trial.yml`, `docs/operations/verifier-mutation.md`, and `docs/agents/factory-merge-autonomy.md` line 42.

Must NOT change in either PR:

- `docs/agents/factory-scenarios.md` (Option 3 changed-targets-only is deferred; rule 8 wording unchanged).
- Any `scripts/*.py`, `scripts/*.mjs`, `.github/workflows/dotnet-verification.yml`, `.github/workflows/scenario.yml`, `.github/CODEOWNERS`, `AGENTS.md`, or `CLAUDE.md`.
- `tests/Parchwell.Verifier.Tests/Mutation/c5-fast-suite-excluded.json` (`suite: fast` vs `full` exclusions unchanged).
- `scenarios/` and `results/`.
- `src/Parchwell.Verifier/` except line 1082 of `Common/Results/VerifierResultCodec.cs` if Q1a is approved.

Protected paths: every file in PR 1 and PR 2 except `tests/Parchwell.Verifier.Tests/Results/` (A3) and `tests/Parchwell.Verifier.Tests/Mutation/` (A2) is Hari-only (`/.*/` H2, `/src/Parchwell.Verifier*/` H4, `/docs/agents/` H2). Both PR 1 and PR 2 also trigger G3 (`MUTATION_GATE_INPUTS` `config_setting_changed` in PR 2) and G4 (`unlisted-line` on `Parchwell.Verifier.Tests.csproj` in PR 2) via `scripts/gate-route.py`, so both PRs wait for Hari's approval of their head commits and Hari's merge (`AGENTS.md` GOVERNANCE "Merge rule").

## 4. External contracts and layout

1. **GitHub Actions limits (verified via GitHub Docs):** A workflow job matrix generates at most **256** jobs per workflow run (`https://docs.github.com/en/actions/using-jobs/using-a-matrix-for-your-jobs`). GitHub Free plan public repositories allow **20** total concurrent jobs across the account (`https://docs.github.com/en/actions/reference/limits`). With `62` mutation jobs (`<= 256`), one `verifier-c5-mutation.yml` workflow has `194` jobs of headroom and executes in ~4 runner waves (~90-140 minutes estimated, to be measured on `S_MEAS`).
2. **Stryker.NET `5.2.0` (`dotnet-stryker`):** Installed into `$RUNNER_TEMP/c5-stryker-tool` in PR 1 and pinned at `"5.2.0"` in `.config/dotnet-tools.json` in PR 2. Accepts `--config-file`, `--output`, `--log-to-file`, `--verbosity`, `"coverage-analysis": "perTest"`, and `"coverage-analysis": "off"` (verified in hosted runs `49230523336` and `49478565747`).
3. **Target & shard breakdown (`62` jobs total vs `450` on `main`, computed by script on `e94af625`):**
   - **24 targets with `0` isolated static mutants (24 jobs, 1 whole-file job each, `perTest`):** `phase`, `a01`, `single-action-repeat`, `batching`, `b10-intake`, `b10-judge`, `b10-phase-registrations`, `b10-late-write`, `b10-sweep`, `b10-sweep-judge`, `b10-final-sweep-handler`, `b10-final-repeat-evidence`, `b10-final-classification`, `b10-final-projection`, `b10-final-registrations`, `b10-final-judge`, `duplicate-breakdown`, `duplicate-classifier`, `outcome-classifier`, `abrupt-classification`, `phase-candidate-codec`, `consumer-judgement`, `consumer-repeat-extension`, and `consumer-c14`.
   - **6 targets with `1` to `11` isolated static mutants (6 jobs, 1 whole-file job each; main pass `perTest`, isolated static invocations `off`):** `publication` (11 static), `workload` (4), `idle-observation` (8), `b10-repeat` (5), `b10-sweep-codec` (6), `verify-run-handler` (3). Any target whose measured `S_MEAS` duration approaches or exceeds `budget_seconds` (under Q2) splits its static regions into 1 dedicated static-region span + 1 `-crossing` `perTest` job before PR 2 freezes its table.
   - **5 heavy-static targets (`> 11` isolated static mutants; 32 jobs total: `1` whole-body `-crossing` `perTest` shard per target + narrow primary/cohort shards wrapping only `static_regions` at lines 1-60):**
     - `b10-restart-manifest`: `3` jobs (`2` static shards + `1` crossing `perTest`).
     - `single-action-configuration`: `4` jobs (`3` static shards wrapping `static_regions` `[314,595)` and `[11134,11371)` + `1` crossing `perTest`).
     - `verifier-result-codec`: `7` jobs (`6` static shards/cohorts wrapping `static_regions` + `1` crossing `perTest`).
     - `b10-final-projection-codec`: `7` jobs (`6` static cohorts + `1` crossing `perTest`).
     - `consumer-phase-evidence`: `11` jobs (`10` static cohorts/shards + `1` crossing `perTest`).
   - Total jobs = `24 + 6 + 32 = 62` physical jobs (down from `450` = `178 + 247 + 25` on `e94af625`), fitting in `verifier-c5-mutation.yml` alone.
4. **Single-run workflow & `summary.json` / `campaign.json` schema:**
   - `.github/workflows/verifier-c5-mutation.yml` exposes only `inputs.suite` (`fast` | `full`, default `fast`).
   - `campaign.json` keeps keys `{schema, repository, commit, runs, shards, incomplete_reasons}`, with `runs` containing only `"coordinator"`.
   - `summary.json` keeps top-level contract consumed by `docs/agents/factory-scenarios.md` ("Evidence pack"): `commit`, `tree`, `run_id`, `run_attempt`, `suite`, `measurement_complete`, `incomplete_reasons`, `shards`, `targets`, `status_counts`, `numerator`, `denominator`, `score_percent`, `break_passed`, `rebalance_threshold_seconds`, `rebalance_needed`, and `campaign_manifest_sha256`.

## 5. Numbered requirements

1. WHEN `ProbeGateHostTests` kills (`6193`, `6203`) are handled per Hari's Q1 decision THEN excluding `ProbeGate/ProbeGateHostTests.cs` from `ParchwellVerifierMutationOnly` causes 0 score regression on `Common/Results/VerifierResultCodec.cs` under Q1a/Q1b (and explicit `-2` / `-0.013` pp baseline under Q1c).
2. WHEN PR 1 merges at `S_MEAS` and `.github/workflows/verifier-c5-coverage-trial.yml` runs once on `main` THEN all 62 candidate jobs complete and upload `trial-summary.json`, `mutation-report.json`, `command.log`, and `timing.json` for PR 2's qualification script.
3. WHEN `c5_workflow.py` executes any shard in `coverage-analysis: perTest` mode THEN `BASE_CONFIG["stryker-config"]["coverage-analysis"]` equals `"perTest"` AND `isolated_config()` explicitly sets `"coverage-analysis": "off"` for every single-mutant isolated static-region invocation.
4. WHEN `c5_workflow.py` validates shard logs/reports after `perTest` execution THEN if a shard hits Stryker timeout or exits outside `(0, 2)` or leaves `measurement_complete` false, `aggregate()` reports `measurement_complete: false` and `break_passed: false` (never silently dropping mutants).
5. WHEN `.github/workflows/verifier-c5-mutation.yml` runs `aggregate` THEN `c5_campaign.py prepare` validates the single `coordinator` run on `main` at the checked-out commit against `workflow_matrix` (`<= 256` jobs, equal to `c5_workflow.SHARDS`), writes `campaign.json`, and requires no `companion_run_id` or `companion2_run_id`.
6. WHEN `c5_runtime.py check` validates a commit after PR 2 (`perTest` + single workflow) against `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` THEN it verifies `EXCLUDED`/`REMOVE` include `ProbeGate/ProbeGateHostTests.cs`, checks `len(matrix) <= 256` and `matrix == c5_workflow.SHARDS`, verifies every shard's `selection_sha256`, `timing_inputs_sha256`, and `kind: "measured"` `timing_evidence` linked to `S_MEAS`, enforces `estimated_seconds <= budget_seconds`, and returns `status: "qualified"` (or `rejected` with specific reason codes on any mismatch, stale hash, missing evidence, or over-budget shard).
7. WHEN a workflow or test tries to reference retired companion workflows (`verifier-c5-mutation-companion.yml`, `verifier-c5-mutation-companion2.yml`), `verifier-c5-coverage-trial.yml`, or `c5_companion_artifacts.py` after PR 2 THEN no repository file under `.github/workflows/` or `tests/Parchwell.Verifier.Tests/Mutation/` invokes them, and `c5_runtime.py` validates single-workflow layouts cleanly.
8. WHEN `914_c5_pertest_qualification.py` builds `c5-runtime-qualification.json` from `S_MEAS` artifacts THEN it uses Python stdlib only, reads `S_MEAS` repository inputs via git objects, verifies every downloaded file's SHA-256 against GitHub artifact digests before use, and reproduces `c5-runtime-qualification.json` deterministically (`docs/agents/factory-scenarios.md` "Layout scripts").

## 6. Invariants and safety rules

- Hard safety rules 8 and 9 (`AGENTS.md`): all mutation workflows keep `workflow_dispatch`-only triggers and `if: github.ref == 'refs/heads/main'`, `permissions: contents: read`, and zero Azure credentials. Never dispatch against any ref except `main`; never dispatch without Hari's explicit dispatch decision naming workflow, inputs, and run count.
- Hard safety rule 11: estimates are explicitly labelled estimate with basis and date (`2026-12-15`).
- Verdict integrity: `thresholds` (`high: 80, low: 60, break: 60`), target list (`35` targets), and `c5-fast-suite-excluded.json` remain untouched (`no target removed`, `no threshold lowered`).
- Gate routing clarity: PR 2 intentionally modifies `stryker-c5-config.json` (`coverage-analysis`) and `Parchwell.Verifier.Tests.csproj` (`Compile Remove`), which causes `mutation-gate-inputs.py` (G3 `config_setting_changed`, and `budget_raised` under Q2a) and `build-file-gate.py` (G4 `unlisted-line`) to emit `ROUTED-TO-HARI` on pull_request and require Hari's review approval on the head commit before merge_group passes (`scripts/gate-route.py`).

## 7. Test map and standing fixture rule

| Requirement | Test / Verification | Inputs & Boundary | Literal Expected Value |
|---|---|---|---|
| Req 1 (Q1a) | `VerifierResultCodecTests.Given_OptionalRootFields_When_Built_Then_AllTwentySixAreIncluded` | Call `VerifierResultCodec.BuildOptionalRootFields()` | `Assert.Equal(26, fields.Count)` and contains `"probe_observation"` and all 25 sibling names |
| Req 3 | `test_c5_workflow.py` unit test on `BASE_CONFIG` & `isolated_config()` | Target file with static region | `BASE_CONFIG["stryker-config"]["coverage-analysis"] == "perTest"` and `isolated_config(...)["stryker-config"]["coverage-analysis"] == "off"` |
| Req 5 | `test_c5_campaign.py` unit tests on single-run `prepare` / `terminal` | Single `coordinator` run on `main`; invalid commit or wrong job count boundary (`61` vs `62` jobs, `>256` rejected) | `prepare` returns 0 and emits valid `campaign.json`; wrong job set fails with `missing or foreign jobs` |
| Req 6 | `test_c5_runtime.py` qualification tests (`check --head HEAD`) | Single-workflow `62`-job layout at `S_MEAS` vs stale input hash, missing shard, `estimated_seconds == budget_seconds` vs `budget_seconds + 1` | Exact boundary pass at `estimated_seconds <= budget_seconds`; `shard_over_budget` at `budget_seconds + 1`; `stale_inputs` on modified shared input |
| Req 8 | Run `tests/Parchwell.Verifier.Tests/Mutation/layout/914_c5_pertest_qualification.py` against verified `S_MEAS` artifacts | External artifact dir + `S_MEAS` SHA | Byte-identical `c5-runtime-qualification.json` to committed file |

Standing fixture rule (plan-pr "Plan rules" rule 2): when an existing test fixture in `test_c5_workflow.py`, `test_c5_campaign.py`, or `test_c5_runtime.py` fails because it asserts the deleted 2-companion/3-workflow/450-shard/"off"-config layout, update the fixture/expected value to match the single-workflow/`perTest`/`5.2.0` contract cleanly without deleting unrelated test cases or loosening assertions on mutation integrity, and record each changed test fixture in PR 2's implementation notes. (Under G2 `scripts/check-verifier-tests.py`, deleting test methods or modifying existing C# test bodies triggers `ROUTED-TO-HARI`, which clears when Hari approves PR 2's head commit for merge.)

## 8. Deployment assumptions

1. Run `49478565747` measured only 3 whole-file `perTest` targets once (`PhaseJudge.cs`, `ConsumerJudgement.cs`, `SingleActionConfigurationJudgement.cs`). The remaining 32 targets have not yet been timed under Stryker `5.2.0` `perTest` with `ProbeGateHostTests.cs` excluded.
2. Resolution before PR 2 merges: PR 1 runs all `62` proposed jobs once on `main` (`S_MEAS`) via `verifier-c5-coverage-trial.yml` so PR 2 qualifies 100% of shards from actual hosted runtime measurements. Any target in `S_MEAS` that exceeds `budget_seconds` splits before PR 2 finalizes its layout.
3. Post-merge acceptance (`docs/agents/factory-scenarios.md` line 20): after PR 2 merges, `verifier-c5-mutation.yml` must complete one passing full run on `main` (`measurement_complete: true` and `break_passed: true`) before any scenario verdict PR depending on it publishes.

## 9. Acceptance commands and verification gates

For PR 1 and PR 2 (before opening/pushing each PR):

1. `.NET tests`: `./scripts/verify-dotnet.sh --project tests/Parchwell.Verifier.Tests` and `./scripts/verify-dotnet.sh --project tests/Parchwell.ArchitectureTests` (required when modifying `VerifierResultCodec.cs` or `.csproj`, per `docs/agents/pull-requests.md` "Verification gates" step 1).
2. Python mutation suite: `python3 scripts/run-mutation-tests.py --start-dir tests/Parchwell.Verifier.Tests/Mutation --pattern 'test_c5_*.py'` (note: verify on Linux in hosted `.NET verification` if macOS `platform.platform()` mock collides in `LocalSampleTests`).
3. Runtime qualification gate: `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base origin/main --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` returns `"status": "qualified"` (PR 1 `c5_runtime.py renew` / PR 2 fresh v2 layout).
4. Docs check: `npm run check:docs` produces 0 warnings in changed files.
5. Cold review (`docs/agents/pull-requests.md` rule 8), hosted `.NET verification` CI pass (`scripts/mutation-gate-inputs.py` / `scripts/build-file-gate.py` / `scripts/check-verifier-tests.py` + `Codex review gate`), and Hari's head-commit approval + merge.

## 10. Sources and Reading list

- Issue [#914](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/914) comments `7688889622`, `7692343239`, `7713673201`, `7725782112`, `7727034879`, and `7747113619`.
- GitHub Actions official docs: matrix 256-job limit and Free-tier 20 concurrent job limit.
- Repository sources on `e94af625b5da777dccc6d65bb57d5e2333c73d1f` listed in `reading-list` below.

## Reading list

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
change tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
change tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py
change tests/Parchwell.Verifier.Tests/Mutation/c5_companion_artifacts.py
change tests/Parchwell.Verifier.Tests/Mutation/c5_resize.py
change tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py
change tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py
change tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_campaign.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_companion_artifacts.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_resize.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_workflow.py
change tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj
change tests/Parchwell.Verifier.Tests/Results/VerifierResultCodecTests.cs
section .github/CODEOWNERS lines 1-19
section .github/workflows/dotnet-verification.yml lines 130-260
section .github/workflows/scenario.yml lines 1-40
section .github/workflows/verifier-c5-sizing.yml lines 1-120
section AGENTS.md lines 1-144
section CLAUDE.md lines 1-30
section docs/agents/factory-planning.md heading Item lifecycle step 1: Plan and plan check
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/agents/factory.md lines 1-140
section docs/agents/pull-requests.md heading Verification gates
section scripts/build-file-gate.py lines 1-100
section scripts/check-verifier-tests.py lines 1-80
section scripts/gate-route.py lines 1-100
section scripts/mutation-gate-inputs.py lines 1-120
section scripts/run-mutation-tests.py lines 1-40
section src/Parchwell.Verifier/Judge/PhaseJudge.cs lines 1-60
section src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs lines 1-40
section src/Parchwell.Verifier/VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs lines 1-40
section tests/Parchwell.Verifier.Tests/Mutation/c5-fast-suite-excluded.json lines 1-14
section tests/Parchwell.Verifier.Tests/Mutation/c5_equivalence.py lines 1-40
section tests/Parchwell.Verifier.Tests/Mutation/c5_projection.py lines 1-40
section tests/Parchwell.Verifier.Tests/Mutation/c5_sizing_rows.py lines 1-40
section tests/Parchwell.Verifier.Tests/ProbeGate/ProbeGateHostTests.cs lines 16-82
section tests/Parchwell.Verifier.Tests/ProbeGate/ProbeGateHostTests.cs lines 437-451
```

## 11. Plan-check questions (docs/agents/factory-planning.md step 1)

- **(a) Scaling with runtime-unknown count:** None in PR 1 edits; the `S_MEAS` dispatch runs a fixed matrix of `62` jobs (`<= 256`), bounded by `timeout-minutes: 300` and inner `16,200 s` subprocess timeout per job (exhaustion action: record any job > `budget_seconds` and split its span before PR 2). In PR 2, `c5_workflow.py` runs fixed whole-file targets plus static-region cohorts (`62` jobs total, `<= 256` hard cap).
- **(b) Stricter than authority:** No stricter constraints added beyond decision `7747113619` except explicitly pinning `isolated_config()` to `"coverage-analysis": "off"` (required so single-mutant static isolations do not pay 20-minute `perTest` coverage capture per mutant).
- **(c) Tests/checks depending on unavailable code/behaviour:** Only PR 2's fresh v2 `c5-runtime-qualification.json` depends on `S_MEAS` hosted receipts, which PR 1 produces on `main` before PR 2 is written (listed under Section 8).
- **(d) Routes depended on (`e94af625b5da777dccc6d65bb57d5e2333c73d1f`):**
  1. `.github/workflows/dotnet-verification.yml:187-233` (`Mutation runtime qualification`): runs `scripts/gate-route.py --gate G3 -- scripts/mutation-gate-inputs.py check` and `c5_runtime.py check`.
     - `scripts/mutation-gate-inputs.py:25-38` checks `stryker-c5-config.json` (rejects `config_setting_changed` when `coverage-analysis` changes from `"off"` to `"perTest"`) and `c5-runtime-qualification.json` (rejects `budget_raised` if `budget_seconds` rises above `2700`). `scripts/gate-route.py:30-37` routes those G3 failures (`ROUTED-TO-HARI`) and passes once Hari approves PR 2's head commit (`review.state == "APPROVED"`).
     - `c5_runtime.py:5030-5090` rejects changing `VerifierResultCodec.cs` under Q1a unless renewed/measured, and rejects `COMPANION_WORKFLOW` removal or `REMOVE` changes until PR 2 updates `c5_runtime.py` in the same PR (`c5_runtime.py:5037` executes the PR head's `c5_workflow.py` and `c5_runtime.py`).
  2. `.github/workflows/dotnet-verification.yml:147-186` (`Build-file gate`): runs `scripts/gate-route.py --gate G4 -- scripts/build-file-gate.py check` (`scripts/build-file-gate.py:9-12,62-63`). Rejects adding `ProbeGate/ProbeGateHostTests.cs` to `Parchwell.Verifier.Tests.csproj` as `unlisted-line`, routed to Hari (`ROUTED-TO-HARI`) and cleared by Hari's head-commit approval on PR 2.
  3. `.github/workflows/dotnet-verification.yml:203-260` & `scripts/check-verifier-tests.py:42-63` (G2): PR 1 adds a new `[Fact]` method only (passes G2); PR 2 modifies `test_c5_*.py` test fixtures per the standing fixture rule, routed to Hari (`ROUTED-TO-HARI`) and cleared by Hari's head-commit approval on PR 2.
- **(e) Inputs of checks the plan defines:** `c5_campaign.py` (`validate_jobs`, `validate_manifest`) reads expected matrix keys/paths from the committed `verifier-c5-mutation.yml` and `c5_workflow.SHARDS` (fixed configuration independent of run artifacts). `c5_runtime.py check` reads `shared_inputs` and `targets` directly from git objects at `--head` and compares against `c5-runtime-qualification.json` (independent git sources, not read from artifacts). `914_c5_pertest_qualification.py` verifies downloaded artifact bytes against GitHub artifact SHA-256 digests independently before building qualification entries. No check derives its expected shape from the data it validates (`none` self-referential checks).

## 12. Open questions for Hari

1. **Q1 (`BuildOptionalRootFields()` `.cctor` mutants `6193` and `6203` in `VerifierResultCodec.cs:1084,1087`):** Because `OptionalRootFields` (`VerifierResultCodec.cs:21`) caches `BuildOptionalRootFields()` once per process and `c5_workflow.py:674` does not isolate helper methods, adding another `Write`/`Read` test alone does not kill `6193` or `6203` in-process; only `ProbeGateHostTests` spawning a fresh process caught them (`49081554681`). Choose one:
   - **(a)** Make `BuildOptionalRootFields()` `internal` in `VerifierResultCodec.cs` (1-word change) and add a unit test calling `VerifierResultCodec.BuildOptionalRootFields()` directly in `VerifierResultCodecTests.cs` (kills all 22 `BuildOptionalRootFields()` mutants in-process without isolation). Because `.github/workflows/dotnet-verification.yml:229` fails on an unmeasured `target_sources` hash change, PR 1 either requires a branch timing run on `verifier-c5-sizing.yml` before merge or applies this change at `S_MEAS` in its own pre-PR2 commit.
   - **(b) (Simplest gate route)** Keep `VerifierResultCodec.cs` untouched and extend `c5_workflow.py` `static_regions` to isolate `BuildOptionalRootFields()` (~22 isolated mutants across 3 extra jobs in the `verifier-c5-mutation.yml` matrix, total 65 jobs). Zero `src/` change and clean pass through `c5_runtime.py check` in PR 1 and PR 2.
   - **(c)** Keep `VerifierResultCodec.cs` untouched and accept losing those 2 `-0.013` pp `.cctor` kills when `ProbeGateHostTests.cs` is excluded.
2. **Q2 (`budget_seconds` in `c5-runtime-qualification.json`):** `VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs` took `2,877.5 s` (`48.0 m`) as one whole-file `perTest` job in run `49478565747`, slightly above the current `2,700 s` (`45 m`) `budget_seconds` cap (`c5_runtime.py:2130`). Choose one:
   - **(a) (Recommended)** Raise `budget_seconds` from `2,700` to `3,600` (`60 m`) so `SingleActionConfigurationJudgement.cs` and every other target stays an unsharded whole-file job. (Campaign total budget `4,200 s` in `c5_campaign.py` is separate and depends on concurrent runner waves.)
   - **(b)** Keep `budget_seconds` at `2,700` and split any non-static target exceeding `2,700 s` in `S_MEAS` (starting with `SingleActionConfigurationJudgement.cs`) into 2 halves (`p1` and `crossing`).
3. **Q3 (`c5_resize.py` and `verifier-c5-sizing.yml`):** Once targets run as whole files (or static-only regions), span-cutting proposal scripts (`c5_resize.py` / `test_c5_resize.py`) and `verifier-c5-sizing.yml` are rarely needed. Choose one:
   - **(a) (Recommended)** Update `c5_resize.py` `WORKFLOWS` constant (`verifier-c5-mutation.yml` only) and `test_c5_resize.py` so they stay valid on single-workflow `main`, and keep `verifier-c5-sizing.yml`.
   - **(b)** Retire `c5_resize.py` and `test_c5_resize.py` in PR 2 alongside `c5_companion_artifacts.py`.

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" if implementing PR 1 or PR 2 requires changing any external contract in Section 4, any requirement in Section 5, or any forbidden path in Section 3, or if `S_MEAS` reveals an unmeasured target requiring more than 256 total jobs or >16,200 s per job.
