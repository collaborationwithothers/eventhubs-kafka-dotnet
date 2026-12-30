# Issue 1135: scenario-registry contract-grade plan

This plan defines PR 1 (`scenario-registry`) of a three-PR split for issue #1135. It replaces duplicated hardcoded scenario lists across workflows, Python phase scripts, Helm chart templates, JSON schema, and architecture tests with one declarative registry at `charts/parchwell/scenario-registry.json`, validated offline in CI, plus a registry-driven smoke workflow at `.github/workflows/scenario-smoke.yml`. PR 2 (`workflow-gate`) and PR 3 (`workflow-admission`) are tracked under Deferred work because they depend on unmerged roadmap items #1134, #1133, and #1132 and on the post-merge gate bar of `docs/agents/factory-merge-autonomy.md`.

Base commit on `main`: `902fa3eb5e2eb94b18f55feeb0bb46db940c1989`
Revision: r2

### Changes since r1

- Renamed `resolve` legacy-log-format output key from `tf_var_eventhubs_legacy_log_format_enabled` to `legacy_log_format` so `eventhubs_legacy_log_format` appears once in `.github/workflows/scenario.yml`, preserving `infra/scripts/tests/test_log_format_variable.py`'s `count(VARIABLE) == 1` check (Blocking Finding 1).
- Aligned `resolve-dispatch` `probe-batch-3` behavior across C3, R4, R5, and the Test Map: `resolve-dispatch` delegates to `validate_batch()`, rejecting `probe-batch-3` on `main` while its stage dicts are empty and accepting it when patched with populated stages (Blocking Finding 2).
- Added `run_id_prefix` (`k03p`/`k03h`/null) to C1 `smokes` and C3 `resolve-smoke`, added conditional `stop`-job fallback policy cleanup before `stop-cluster` and moved `delete_policies` before `delete_workload` in `smoke`, and pinned `smoke`/`stop` `env:` blocks plus `smoke_required_steps`, `smoke_workload_steps`, and `stop_required_steps` outputs for `report` in `.github/workflows/scenario-smoke.yml` (Blocking Finding 3).
- Added `infra/scripts/tests/test_tools_offline.py` to PR 1's allowed Scope, required updating `infra/scripts/lifecycle/check-offline.sh` line 169 alongside line 166, appended `"scenario-smoke.yml"` at the end of `dispatch-state.py`'s `WORKFLOWS`, and listed all 9 `len(http.calls)` updates plus line 196 in `infra/scripts/tests/test_dispatch_state.py` (Blocking Finding 4).
- Aligned R2's ordering requirement with C1's key order (Blocking Finding 5).
- Added all 17 cited files to `## Reading list` and updated #1134's live status in `## Deferred work` (Non-blocking plan findings).

## Goal and authority

### Authorities in creation order

1. Issue #1135 body (`https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1135`, updated `2026-12-30T21:22:30Z`, author `haripraghash-bot`, `MEMBER`, trusted).
2. `ready-for-agent` label event `41296506569` (`2026-12-30T21:22:21Z`, actor `haripraghash`).
3. Tool assignment comment `8235067382` (`https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1135#issuecomment-8235067382`, `2026-12-30T21:22:30Z`, author `haripraghash`, body `Tool: Antigravity`).
4. Decision log (`python3 -I scripts/decision-log.py --issue 1135`): no `## Decision` or `## Approval` comments.

### Binding Outcome (quoted verbatim from issue #1135)

> Scenario identifiers, execution phases, rehearsal membership, and infrastructure feature flags are defined in one single source of truth so onboarding or updating a standard scenario, rehearsal, or smoke run requires zero workflow file edits and zero synchronized list edits across tests and schemas. When a scenario genuinely needs a new or modified non-gate manual-dispatch workflow, agents can merge that workflow autonomously once an enforced, independent merge-queue workflow gate deterministically verifies its trigger, pinned actions, pre-Azure dispatch-budget guard, and unconditional teardown structure, while all CI gate workflows and scheduled cleanup workflows remain strictly human-approved.

### Binding Acceptance criteria (quoted verbatim from issue #1135)

> - [ ] Adding or updating a standard scenario's harness, smoke run, or rehearsal reads from one declarative scenario registry validated offline in CI, requiring no edits to workflow definitions or duplicated scenario-identifier lists across chart tests.
> - [ ] Branch protection keeps all CI verification gate workflows, mutation and offline-image gate workflows, merge-enqueue workflows, and scheduled cleanup workflows protected by human-only reviewer teams excluding agent bot accounts, while permitting agent merges on non-gate manual-dispatch workflows that pass the automated workflow gate.
> - [ ] An enforced, independent merge-group workflow gate rejects (and routes to Hari's head-commit approval) any change to a non-gate workflow unless its only trigger is manual dispatch, every external action reference is SHA-pinned to an approved allowlist, and every Azure-reaching job enforces `main`-only ref checking, depends on the pre-login dispatch-budget check, and preserves unconditional ephemeral teardown.
> - [ ] Recorded tests demonstrate the workflow gate rejecting `push`, `schedule`, `pull_request`, `pull_request_target`, and `merge_group` triggers, unpinned actions, missing dispatch-budget dependencies, and removed teardown guards on non-gate workflows.
> - [ ] No pull request can modify any workflow or script that judges its own merge eligibility without Hari's approval.

### Three-PR split for issue #1135

Under `docs/agents/factory.md` "Item lifecycle" step 3 ("Split by scope") and `docs/agents/factory-merge-autonomy.md` "Merge autonomy":

1. **PR 1 (`scenario-registry`, planned in full here):** Delivers acceptance criterion 1 with zero dependency on #1132, #1133, or #1134. Introduces `charts/parchwell/scenario-registry.json`, its offline validator and loader (`infra/scripts/phase/registry.py`), registry-driven dispatch resolution in `.github/workflows/scenario.yml`, `.github/workflows/scenario-rehearsal.yml`, and `.github/workflows/scenario-smoke.yml`, Helm template validation from the registry, and updated offline and architecture tests.
2. **PR 2 (`workflow-gate`, deferred until #1134 merges to `main`):** Delivers acceptance criteria 3 and 4. Adds the independent merge-group workflow gate and its action allowlist under `scripts/`, wired into `.github/workflows/dotnet-verification.yml` via `scripts/gate-route.py`, with recorded rejection tests. Blocked today because #1134's pre-login dispatch-budget check is neither on `main` nor planned yet.
3. **PR 3 (`workflow-admission`, deferred until PR 2, #1132, and #1133 merge to `main`):** Delivers acceptance criteria 2 and 5. Admits non-gate manual-dispatch workflows under `docs/agents/factory-merge-autonomy.md` (which prohibits opening an admission PR until its gate meets all three bars on `main`), updates `.github/CODEOWNERS`, governance docs, and `main-protection` ruleset patterns (preserving human-only reviewer protection over all gate, mutation, offline-image, merge-enqueue, and scheduled cleanup workflows).

Hari's `## Approval` of this plan confirms the three-PR split and approves PR 1 (`scenario-registry`) for implementation.

## Scope

### Files PR 1 is allowed to create or modify

Created files:
- `charts/parchwell/scenario-registry.json`
- `infra/scripts/phase/registry.py`
- `infra/scripts/phase/tests/test_registry.py`
- `.github/workflows/scenario-smoke.yml`

Modified files:
- `.github/workflows/scenario.yml`
- `.github/workflows/scenario-rehearsal.yml`
- `infra/scripts/phase/phase.py`
- `infra/scripts/phase/rehearsal.py`
- `infra/scripts/phase/archive.py`
- `infra/scripts/phase/probe_v2.py`
- `infra/scripts/lifecycle/dispatch-state.py`
- `infra/scripts/lifecycle/check-offline.sh`
- `charts/parchwell/values.schema.json`
- `charts/parchwell/templates/_helpers.tpl`
- `charts/parchwell/templates/_consumer.tpl`
- `charts/parchwell/templates/jobs.yaml`
- `charts/parchwell/templates/serviceaccounts.yaml`
- `charts/parchwell/tests/test_consumer_chart.py`
- `infra/scripts/phase/tests/test_workflow.py`
- `infra/scripts/phase/tests/test_storage_readiness_workflow.py`
- `infra/scripts/tests/test_log_format_variable.py`
- `infra/scripts/tests/test_dispatch_state.py`
- `infra/scripts/tests/test_tools_offline.py`
- `tests/Parchwell.ArchitectureTests/DeploymentContracts/ChartContractTests.cs`
- `tests/Parchwell.ArchitectureTests/DeploymentContracts/EnrichmentScenarioPackagingTests.cs`
- `tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowAuthenticationContractTests.cs`

### Paths that must not change in PR 1

- `scenarios/*/expected.yaml`, `scenarios/*/scenario.yaml`, `results/` (verdict integrity; no scenario definitions or expectations change).
- `src/Parchwell.Verifier*/`, `tests/Parchwell.Verifier*/` (verifier source, tests, and mutation inputs stay untouched).
- `*.csproj`, `*.sln*`, `packages.lock.json`, `Directory.*.props` (no build-file or package changes; G4 stays untouched).
- `AGENTS.md`, `CLAUDE.md`, `docs/agents/`, `docs/adr/`, `docs/blueprint.md`, `docs/engineering/startup-budgets.md`, `.github/CODEOWNERS` (governance and ruleset updates belong to PR 3).
- `.github/workflows/dotnet-verification.yml`, `.github/workflows/sweeper.yml`, `.github/workflows/docs-advisory.yml`, `.github/workflows/verifier-c5-*.yml`, `.github/workflows/b10-offline-image.yml`, `.github/workflows/cleanup-wip-branches.yml`, and all existing historical `*-smoke.yml` / `*-trial.yml` / `*-extract.yml` workflows (unchanged, preserving all historical workflow tests and hard safety rule 8 triggers).
- `infra/persistent/`, `infra/ephemeral/` (no Terraform changes).
- `scripts/` (no CI gate scripts change in PR 1).
- `tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowBudgetContractTests.cs` (`scenario.yml` retains 5 jobs with `timeout-minutes: 360` and 4 `destroy-ephemeral` steps because generic smoke execution lives in `scenario-smoke.yml`).

## External contracts

### C1. Declarative scenario registry (`charts/parchwell/scenario-registry.json`)

The registry is a UTF-8 JSON object without duplicate keys, located at `charts/parchwell/scenario-registry.json` so Helm templates read it via `.Files.Get "scenario-registry.json"` without duplicating files outside the chart root.

Top-level closed key set: `schema_version`, `scenarios`, `batches`, `smokes`.
- `schema_version`: integer `1`.
- `scenarios`: ordered JSON object mapping each `scenario_id` (matching `^[A-Z][0-9]{2}(?:-[a-z0-9]+)*$`) to an entry with closed key set:
  - `dispatch_mode`: `"standard"` or `"batch"`.
  - `chart_kind`: one of `"standard"`, `"consumer"`, `"producer-subject"`, `"single-action"`, `"idle-observation"`, `"probe-v2"`, `"ledger"`.
  - `batch_id`: string naming a key in `batches` when `dispatch_mode == "batch"`, else `null`.
  - `phases`: object mapping phase name (`probe`, `C0`, `C1`, `C3`) to configuration ID (`C0`, `C1`, `C3`). Non-empty for `dispatch_mode == "standard"`; empty `{}` for `dispatch_mode == "batch"`.
  - `consumer`: boolean. Must equal `chart_kind == "consumer"`.
  - `rehearsal`: boolean. `true` only when `dispatch_mode == "standard"`.
  - `workflow`: `null` when `dispatch_mode == "batch"`, or an object with closed key set when `dispatch_mode == "standard"`:
    - `probe_phase`: `"probe"` or `"C0"` (must be a key in `phases`).
    - `run_full_c0`: boolean (`true` requires `"C0"` in `phases`).
    - `full_c3_phase`: `"C1"` or `"C3"`.
    - `final_workload_mode`: one of `"allow-c3"`, `"allow-images"`, `"stop-only"`. When `"allow-c3"` or `"allow-images"`, `full_c3_phase` must be a key in `phases`.
    - `infra_flags`: object with closed key set `{"k03_producer_topic_enabled": bool, "eventhubs_legacy_log_format_enabled": bool}`.
    - `cleanup_flags`: object with closed key set `{"leftover_credentials_on_skip": bool, "leftover_policies": bool, "disable_dns_logging": bool}`.
    - `leftover_policy_run_prefix`: non-empty lowercase string matching `^[a-z0-9-]+$` when `cleanup_flags.leftover_policies` is `true`, else `null`.

Required key ordering in `scenarios` so derived tuples preserve existing test contracts without behavioral drift:
1. Standard non-consumer base items: `A01`, `B04`, `B10`.
2. Consumer and producer-subject standard items in exact order: `C01`, `C02`, `C03`, `C04`, `C06`, `C07`, `C10`, `C14`, `C18`, `K02`, `K03`, `K03-producer`, `K04`, `K03-heap-limit`, `C09`, `H02`.
   - Filtering `consumer == true` yields `("C01", "C02", "C03", "C04", "C06", "C07", "C10", "C14", "C18", "K02", "K03", "K04", "C09", "H02")`, matching `phase.CONSUMER_SCENARIOS` and `archive.CONSUMER_SCENARIOS` verbatim.
   - Filtering `rehearsal == true` yields `("C01", "C02", "C03", "C04", "C07", "C10", "C14", "K02", "K03", "K03-producer", "K04", "K03-heap-limit", "C09", "H02")`, whose last five entries are `("K03-producer", "K04", "K03-heap-limit", "C09", "H02")`, matching `test_phase.py:2845` verbatim.
3. Batch items in exact order: `B01`, `B03`, `B05`, `C08`, `C12`, `F04` (`probe-batch`); `B08`, `E01`, `F06` (`probe-batch-2`); `A02`, `A03`, `A04` (`idle-observation`); `B06`, `B07` (`ledger-batch`); `A05`, `A06`, `D01`, `D03` (`probe-batch-3`).
   - Total scenarios in initial registry: 37 (exact set currently accepted by `charts/parchwell/values.schema.json:13-50`).

Exact per-scenario initial values for all 19 `dispatch_mode == "standard"` entries:
- `A01`: `chart_kind="standard"`, `phases={"probe":"C0","C0":"C0","C3":"C3"}`, `consumer=false`, `rehearsal=false`, `workflow={probe_phase:"probe", run_full_c0:true, full_c3_phase:"C3", final_workload_mode:"allow-c3", infra_flags:{both false}, cleanup_flags:{all false}, leftover_policy_run_prefix:null}`.
- `B04`, `B10`: `chart_kind="standard"`, `phases={"C0":"C0","C1":"C1"}`, `consumer=false`, `rehearsal=false`, `workflow={probe_phase:"C0", run_full_c0:false, full_c3_phase:"C1", final_workload_mode:"allow-images", infra_flags:{both false}, cleanup_flags:{all false}, leftover_policy_run_prefix:null}`.
- `C01`, `C02`, `C03`, `C04`, `C07`, `C10`, `C14`, `K02`, `K03`, `C09`: `chart_kind="consumer"`, `phases={"C0":"C0","C1":"C1"}`, `consumer=true`, `rehearsal=true`, `workflow={probe_phase:"C0", run_full_c0:false, full_c3_phase:"C1", final_workload_mode:"allow-images", infra_flags:{both false}, cleanup_flags:{all false}, leftover_policy_run_prefix:null}`.
- `C06`, `C18`: same as above except `rehearsal=false`.
- `K04`: same as `C01` except `cleanup_flags={leftover_credentials_on_skip:true, leftover_policies:false, disable_dns_logging:true}`.
- `H02`: `chart_kind="consumer"`, `phases={"C0":"C0"}`, `consumer=true`, `rehearsal=true`, `workflow={probe_phase:"C0", run_full_c0:false, full_c3_phase:"C3", final_workload_mode:"stop-only", infra_flags:{k03_producer_topic_enabled:false, eventhubs_legacy_log_format_enabled:true}, cleanup_flags:{all false}, leftover_policy_run_prefix:null}`.
- `K03-producer`: `chart_kind="producer-subject"`, `phases={"C0":"C0","C1":"C1"}`, `consumer=false`, `rehearsal=true`, `workflow={probe_phase:"C0", run_full_c0:false, full_c3_phase:"C1", final_workload_mode:"allow-images", infra_flags:{k03_producer_topic_enabled:true, eventhubs_legacy_log_format_enabled:false}, cleanup_flags:{leftover_credentials_on_skip:true, leftover_policies:true, disable_dns_logging:false}, leftover_policy_run_prefix:"k03-producer"}`.
- `K03-heap-limit`: same as `K03-producer` except `leftover_policy_run_prefix:"k03-heap-limit"`.

Exact `batches` object (5 entries, each with closed key set `items`, `allowed_run_kinds`, `artifact_prefix`, `selection_mode`, `allowed_selections`, `requires_all_items`, `supports_auth_controls`, `use_probe_v2_effective_scope_on_smoke`):
- `probe-batch`: `items=["B01","B03","B05","C08","C12","F04"]`, `allowed_run_kinds=["smoke","batch"]`, `artifact_prefix="probe-batch"`, `selection_mode="ordered_subset"`, `allowed_selections=null`, `requires_all_items=false`, `supports_auth_controls=false`, `use_probe_v2_effective_scope_on_smoke=false`.
- `probe-batch-2`: `items=["B08","E01","F06"]`, `allowed_run_kinds=["smoke","batch"]`, `artifact_prefix="probe-batch"`, `selection_mode="probe_batch_2"`, `allowed_selections=null`, `requires_all_items=false`, `supports_auth_controls=true`, `use_probe_v2_effective_scope_on_smoke=true`.
- `probe-batch-3`: `items=["A05","A06","D01","D03"]`, `allowed_run_kinds=["smoke","batch"]`, `artifact_prefix="probe-batch"`, `selection_mode="explicit_list"`, `allowed_selections=["A05","A06","A05,A06","D01","D03","D01,D03"]`, `requires_all_items=false`, `supports_auth_controls=false`, `use_probe_v2_effective_scope_on_smoke=false`.
- `idle-observation`: `items=["A02","A03","A04"]`, `allowed_run_kinds=["smoke","batch"]`, `artifact_prefix="idle-observation"`, `selection_mode="ordered_subset"`, `allowed_selections=null`, `requires_all_items=false`, `supports_auth_controls=false`, `use_probe_v2_effective_scope_on_smoke=false`.
- `ledger-batch`: `items=["B06","B07"]`, `allowed_run_kinds=["smoke","batch"]`, `artifact_prefix="ledger-batch"`, `selection_mode="all_only"`, `allowed_selections=null`, `requires_all_items=true`, `supports_auth_controls=false`, `use_probe_v2_effective_scope_on_smoke=false`.

Exact `smokes` object (7 entries, each with closed key set `scenario`, `rehearsal_scenario`, `phase`, `configuration`, `purpose`, `module`, `commands`, `run_id_prefix`, `artifact_subpath`, `artifact_prefix`, `infra_flags`):
- `c18-stop-smoke`: `scenario="C03"`, `rehearsal_scenario=null`, `phase="C0"`, `configuration="C0"`, `purpose="c18_stop_smoke"`, `module="c18_stop_smoke.py"`, `commands={"prepare":"prepare-c18-stop-smoke","run":"run-c18-stop-smoke","collect":"collect-c18-stop-smoke","cleanup":null}`, `run_id_prefix=null`, `artifact_subpath="c18-stop-smoke"`, `artifact_prefix="c18-stop-smoke"`, `infra_flags={"k03_producer_topic_enabled":false}`.
- `c06-static-smoke`: `scenario="C06"`, `rehearsal_scenario=null`, `phase="C1"`, `configuration="C1"`, `purpose="c06_static_smoke"`, `module="c06_static_smoke.py"`, `commands={"prepare":"prepare-c06-static-smoke","run":"run-c06-static-smoke","collect":"collect-c06-static-smoke","cleanup":null}`, `run_id_prefix=null`, `artifact_subpath="c06-static-smoke"`, `artifact_prefix="c06-static-smoke"`, `infra_flags={"k03_producer_topic_enabled":false}`.
- `c14-fencing-smoke`: `scenario="C06"`, `rehearsal_scenario="C14"`, `phase="C1"`, `configuration="C1"`, `purpose="c14_fencing_smoke"`, `module="c14_fencing_smoke.py"`, `commands={"prepare":"prepare-c14-fencing-smoke","run":"run-c14-fencing-smoke","collect":"collect-c14-fencing-smoke","cleanup":null}`, `run_id_prefix=null`, `artifact_subpath="c14-fencing-smoke"`, `artifact_prefix="c14-fencing-smoke"`, `infra_flags={"k03_producer_topic_enabled":false}`.
- `k02-cpu-smoke`: `scenario="K02"`, `rehearsal_scenario="K02"`, `phase="C0"`, `configuration="C0"`, `purpose="k02_cpu_smoke"`, `module="k02_cpu_smoke.py"`, `commands={"prepare":"prepare-k02-cpu-smoke","run":"run-k02-cpu-smoke","collect":"collect-k02-cpu-smoke","cleanup":null}`, `run_id_prefix=null`, `artifact_subpath="k02-cpu-smoke"`, `artifact_prefix="k02-cpu-smoke"`, `infra_flags={"k03_producer_topic_enabled":false}`.
- `k03-memory-smoke`: `scenario="K03"`, `rehearsal_scenario="K03"`, `phase="C0"`, `configuration="C0"`, `purpose="k03_memory_smoke"`, `module="k03_memory_smoke.py"`, `commands={"prepare":"prepare-k03-memory-smoke","run":"run-k03-memory-smoke","collect":"collect-k03-memory-smoke","cleanup":null}`, `run_id_prefix=null`, `artifact_subpath="k03-memory-smoke"`, `artifact_prefix="k03-memory-smoke"`, `infra_flags={"k03_producer_topic_enabled":false}`.
- `k03-producer-smoke`: `scenario="K03-producer"`, `rehearsal_scenario="K03-producer"`, `phase="C0"`, `configuration="C0"`, `purpose="k03_producer_smoke"`, `module="k03_producer_smoke.py"`, `commands={"prepare":"prepare-k03-producer-smoke","run":"run-k03-producer-smoke","collect":"collect-k03-producer-smoke","cleanup":"cleanup-k03-producer-smoke"}`, `run_id_prefix="k03p"`, `artifact_subpath="k03-producer-smoke"`, `artifact_prefix="k03-producer-smoke"`, `infra_flags={"k03_producer_topic_enabled":true}`.
- `k03-heap-cluster-trial`: `scenario="K03-heap-limit"`, `rehearsal_scenario="K03-heap-limit"`, `phase="C0"`, `configuration="C0"`, `purpose="k03_heap_cluster_trial"`, `module="k03_heap_cluster_trial.py"`, `commands={"prepare":"prepare-k03-heap-cluster-trial","run":"run-k03-heap-cluster-trial","collect":"collect-k03-heap-cluster-trial","cleanup":"cleanup-k03-heap-cluster-trial"}`, `run_id_prefix="k03h"`, `artifact_subpath="k03-heap-cluster-trial"`, `artifact_prefix="k03-heap-cluster-trial"`, `infra_flags={"k03_producer_topic_enabled":true}`.

### C2. Offline validator and loader (`infra/scripts/phase/registry.py`)

Uses Python standard library only. Exports `REGISTRY_RELATIVE_PATH = "charts/parchwell/scenario-registry.json"`, `RegistryError(ValueError)`, `load_registry(repo_root=None)`, `validate_registry(repo_root=None)`, and derived view helpers (`standard_scenarios`, `consumer_scenarios`, `rehearsal_gated`, `producer_scenarios`, `smoke_commands`, `batch_items_map`, `batch_3_selections`).

#### Enforced checks (numbered list for `validate_registry`)

1. Registry file exists at `<repo_root>/charts/parchwell/scenario-registry.json`, is a regular file, is valid UTF-8, and parses as JSON with no duplicate object keys (enforced via `object_pairs_hook`).
2. Top-level value is a JSON object with exact key set `{"schema_version", "scenarios", "batches", "smokes"}`, and `schema_version` is integer `1` (not boolean).
3. `scenarios`, `batches`, and `smokes` are non-empty JSON objects.
4. Every key in `scenarios` matches `^[A-Z][0-9]{2}(?:-[a-z0-9]+)*$`; every entry has exact key set `{"dispatch_mode", "chart_kind", "batch_id", "phases", "consumer", "rehearsal", "workflow"}`.
5. `dispatch_mode` is `"standard"` or `"batch"`; `chart_kind` is one of `"standard"`, `"consumer"`, `"producer-subject"`, `"single-action"`, `"idle-observation"`, `"probe-v2"`, `"ledger"`; `consumer` and `rehearsal` are booleans; `consumer` equals `(chart_kind == "consumer")`.
6. When `dispatch_mode == "standard"`: `batch_id` is `null`; `chart_kind` is in `{"standard", "consumer", "producer-subject"}`; `phases` is a non-empty object whose keys are in `{"probe", "C0", "C1", "C3"}` and values in `{"C0", "C1", "C3"}`; `workflow` is an object with exact key set `{"probe_phase", "run_full_c0", "full_c3_phase", "final_workload_mode", "infra_flags", "cleanup_flags", "leftover_policy_run_prefix"}`, where `probe_phase in phases`, `run_full_c0` is bool (and if `true`, `"C0" in phases`), `full_c3_phase` is `"C1"` or `"C3"`, `final_workload_mode` is in `{"allow-c3", "allow-images", "stop-only"}` (and when not `"stop-only"`, `full_c3_phase in phases`), `infra_flags` has exact keys `{"k03_producer_topic_enabled", "eventhubs_legacy_log_format_enabled"}` with bool values, `cleanup_flags` has exact keys `{"leftover_credentials_on_skip", "leftover_policies", "disable_dns_logging"}` with bool values, and `leftover_policy_run_prefix` is a non-empty `^[a-z0-9-]+$` string if and only if `cleanup_flags["leftover_policies"]` is `true` (else `null`).
7. When `dispatch_mode == "batch"`: `batch_id` is a string present in `batches`; `chart_kind` is in `{"single-action", "idle-observation", "probe-v2", "ledger"}`; `phases == {}`; `rehearsal is False`; `workflow is None`.
8. Every `batch` key matches `^[a-z][a-z0-9-]*$` and does not collide with any key in `scenarios`; every batch entry has exact keys `{"items", "allowed_run_kinds", "artifact_prefix", "selection_mode", "allowed_selections", "requires_all_items", "supports_auth_controls", "use_probe_v2_effective_scope_on_smoke"}`; `items` is a non-empty list of unique `scenario_id` strings, every one of which exists in `scenarios` with `dispatch_mode == "batch"` and `batch_id == <this batch>`; every `batch` scenario in `scenarios` appears in its `batches[batch_id]["items"]`; `allowed_run_kinds` is a non-empty subset of `["smoke", "batch"]`; `selection_mode` is in `{"ordered_subset", "probe_batch_2", "explicit_list", "all_only"}`; when `selection_mode == "explicit_list"`, `allowed_selections` is a non-empty list of comma-joined subsets of `items`, else `null`.
9. Every `smoke` key matches `^[a-z0-9][a-z0-9-]*$`; every entry has exact keys `{"scenario", "rehearsal_scenario", "phase", "configuration", "purpose", "module", "commands", "run_id_prefix", "artifact_subpath", "artifact_prefix", "infra_flags"}`.
10. For each smoke entry: `scenario` exists in `scenarios` with `dispatch_mode == "standard"`; `rehearsal_scenario` is `null` or a `scenario_id` in `scenarios` with `rehearsal is True`; `phase` is in `scenarios[scenario]["phases"]` and `configuration == scenarios[scenario]["phases"][phase]`; `purpose` matches `^[a-z0-9_]+$`; `module` matches `^[a-z0-9_]+\.py$` (no path separators) and `<repo_root>/infra/scripts/phase/<module>` exists as a regular file; `commands` has exact keys `{"prepare", "run", "collect", "cleanup"}` where `prepare`, `run`, `collect` match `^[a-z0-9-]+$` and `cleanup` is `null` or matches `^[a-z0-9-]+$`; all non-null command names across all smoke entries are globally unique; `run_id_prefix` is a non-empty `^[a-z0-9-]+$` string if and only if `commands["cleanup"]` is non-null (else `null`); `artifact_subpath` and `artifact_prefix` match `^[a-z0-9-]+$` (no path traversal); `infra_flags` has exact key `{"k03_producer_topic_enabled"}` with bool value.
11. Every scenario in `scenarios` with `chart_kind != "probe-v2"` or with an existing `scenarios/<ID>` directory has a regular file `<repo_root>/scenarios/<ID>/scenario.yaml` (note: `probe-batch-3` items `A05`, `A06`, `D01`, `D03` do not yet have `scenarios/<ID>/scenario.yaml` on `main` at `902fa3eb5e2eb94b18f55feeb0bb46db940c1989`, so check 11 requires `scenarios/<ID>/scenario.yaml` for every scenario whose `batch_id != "probe-batch-3"`).
12. `eventhubs_legacy_log_format_enabled` is `true` only for scenario `H02` (preserving the single-scenario log-format guard of `infra/scripts/tests/test_log_format_variable.py`).
13. CLI invocation `python3 -I infra/scripts/phase/registry.py validate [--repo <path>]` prints `scenario-registry: pass (<N> scenarios, <B> batches, <S> smokes)` to stdout and exits 0 on pass, or prints `scenario-registry: error: <reason>` to stderr and exits 1 on any check failure (exit 2 on CLI usage error).
14. Every Python consumer module (`phase.py`, `rehearsal.py`, `archive.py`, `probe_v2.py`) loads its scenario sets via `registry.py` rather than defining separate hardcoded scenario lists.

### C3. Workflow resolution CLI commands in `infra/scripts/phase/phase.py`

1. `python3 -I infra/scripts/phase/phase.py resolve-dispatch --github-output <path>`:
   - Reads environment variables: `PARCHWELL_SCENARIO` (default `"A01"` when unset; empty string is rejected), `PARCHWELL_RUN_KIND` (default `"smoke"`), `PARCHWELL_BATCH_ITEMS` (default `"all"`), `PARCHWELL_CAPTURE_AUTHENTICATION_METADATA` (`"true"`/`"false"`, default `"false"`), `PARCHWELL_TEST_HANDLER_REFRESH_PATH` (`"true"`/`"false"`, default `"false"`), `PARCHWELL_TEST_NATIVE_AUTHENTICATION` (`"true"`/`"false"`, default `"false"`).
   - Validates scenario or batch membership against `charts/parchwell/scenario-registry.json`, delegates batch validation to `validate_batch()` (which rejects `probe-batch-3` on `main` while `probe_v2.BATCHES["probe-batch-3"]` has empty stage dicts pending #1103/#1104), and validates all auth-control flag tuples (identical to existing `scenario.yml` and `phase.py` rules), rejecting any unknown scenario, invalid boolean string, invalid `run_kind`, invalid or unpopulated `items`, or disallowed auth-flag combination with exit code 2 and no write to `--github-output`.
   - Writes exactly these 20 single-line `key=value` pairs to `--github-output` atomically (rejecting any newline in any value) and exits 0:
     - `scenario`
     - `is_batch` (`true`|`false`)
     - `run_probe` (`true`|`false`)
     - `run_full_c0` (`true`|`false`)
     - `run_full_c3` (`true`|`false`)
     - `run_batch` (`true`|`false`)
     - `run_batch_stop` (`true`|`false`)
     - `probe_phase` (`probe`|`C0`|`""`)
     - `full_c3_phase` (`C1`|`C3`|`""`)
     - `probe_artifact_prefix` (e.g. `a01-probe`, `c09-C0`, `h02-C0`, or `""` for batches)
     - `full_c0_artifact_prefix` (`a01-C0` when `run_full_c0=true`, else `""`)
     - `full_c3_artifact_prefix` (e.g. `a01-C3`, `c09-C1`, or `""` when `final_workload_mode=="stop-only"` or for batches)
     - `batch_artifact_prefix` (`probe-batch`, `idle-observation`, `ledger-batch`, or `""` for standard scenarios)
     - `tf_var_k03_producer_topic_enabled` (`true`|`false`)
     - `legacy_log_format` (`true`|`false`; intentionally does not contain the substring `eventhubs_legacy_log_format` so `.github/workflows/scenario.yml` contains `eventhubs_legacy_log_format` exactly once, in `probe.env.TF_VAR_eventhubs_legacy_log_format_enabled`)
     - `cleanup_leftover_credentials` (`true`|`false`)
     - `cleanup_leftover_policies` (`true`|`false`)
     - `cleanup_disable_dns_logging` (`true`|`false`)
     - `leftover_policy_run_prefix` (`k03-producer`, `k03-heap-limit`, or `""`)
     - `use_probe_v2_effective_scope` (`true`|`false`)

2. `python3 -I infra/scripts/phase/phase.py allow-final`:
   - Reads `PARCHWELL_SCENARIO` and looks up `workflow.final_workload_mode` in `charts/parchwell/scenario-registry.json`.
   - For `"allow-c3"`, delegates to `allow_c3()`.
   - For `"allow-images"`, delegates to `allow_images()`.
   - For `"stop-only"`, writes `workload=false\n` to `GITHUB_OUTPUT` and exits 0.
   - For any unknown or batch scenario, raises `Failure("unsupported scenario")` (exit 2).

3. `python3 -I infra/scripts/phase/phase.py resolve-smoke --github-output <path>`:
   - Reads `PARCHWELL_SMOKE_TARGET` and `PARCHWELL_CONFIRM_SMOKE`.
   - Rejects `PARCHWELL_CONFIRM_SMOKE != "true"` or unknown target with exit 2 and no write to `--github-output`.
   - Writes exactly these 18 single-line `key=value` pairs from `smokes[target]` to `--github-output` and exits 0:
     - `target`, `scenario`, `rehearsal_scenario` (empty string when `null`), `phase`, `configuration`, `purpose`, `prepare_cmd`, `run_cmd`, `collect_cmd`, `cleanup_cmd` (empty string when `null`), `has_cleanup` (`true`|`false`), `run_id_prefix` (empty string when `null`), `artifact_subpath`, `artifact_prefix`, `tf_var_k03_producer_topic_enabled` (`true`|`false`), `smoke_required_steps` (`guard checkout rehearsal tools prepare azure_session` when `rehearsal_scenario != null`, else `guard checkout tools prepare azure_session`), `smoke_workload_steps` (`images cluster_init start cluster_plan cluster_apply ephemeral_init ephemeral_plan ephemeral_apply dns credentials namespace smoke_run collect upload_smoke delete_policies delete_workload destroy` when `has_cleanup == true`, else without `delete_policies`), `stop_required_steps` (`guard checkout stop_prepare azure_session tools credentials delete_policies stop` when `has_cleanup == true`, else `guard checkout stop_prepare azure_session stop`).

4. `phase.py` CLI smoke dispatch table: derived dynamically from `registry.smoke_commands()` instead of the hardcoded dict at `infra/scripts/phase/phase.py:2036-2050`.

### C4. Workflow contracts

1. **`.github/workflows/scenario.yml`**:
   - Trigger stays `workflow_dispatch`-only; `inputs.scenario` changes from `type: choice` (24 hardcoded `options`) to `type: string`, `required: true`, `default: A01`, `description: Scenario or batch identifier from charts/parchwell/scenario-registry.json`. All other inputs (`run_kind`, `items`, `capture_authentication_metadata`, `test_handler_refresh_path`, `test_native_authentication`) keep their exact names, types, required flags, and defaults (`items` description updated to reference `charts/parchwell/scenario-registry.json`).
   - Adds job `resolve` placed after `batch-stop:` in the `jobs:` mapping (so `probe` remains the first job in YAML order, keeping `infra/scripts/tests/test_c18_attribution_extract.py:129` and `infra/scripts/tests/test_judge_recount.py:549` passing unchanged).
     - `runs-on: ubuntu-24.04`, `timeout-minutes: 5`, `permissions: { contents: read }`, no `environment`, no `secrets.*`.
     - Step `guard`: `test "$GITHUB_REF" = refs/heads/main`.
     - Step `checkout`: `actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1` (`ref: ${{ github.sha }}`, `persist-credentials: false`).
     - Step `dispatch`: runs `python3 -I infra/scripts/phase/phase.py resolve-dispatch --github-output "$GITHUB_OUTPUT"` with the 6 input env vars.
     - Exposes all 20 `outputs:` from `steps.dispatch.outputs.*`.
   - `probe`: `needs: [resolve]`, `if: needs.resolve.outputs.run_probe == 'true'`; binds `PARCHWELL_SCENARIO`, `PARCHWELL_PHASE`, `TF_VAR_k03_producer_topic_enabled`, `TF_VAR_eventhubs_legacy_log_format_enabled: ${{ needs.resolve.outputs.legacy_log_format }}`, upload names, and `disable_dns_logging` condition from `needs.resolve.outputs.*`. Keeps `guard`, `checkout`, `select`, `rehearsal`, `login`, `azure_session`, `destroy`, `report`, and `timeout-minutes: 360` intact.
   - `full-C0`: `needs: [resolve, probe]`, `if: needs.resolve.outputs.run_full_c0 == 'true' && needs.probe.outputs.full_allowed == 'true'`; binds `PARCHWELL_SCENARIO` and upload names from `needs.resolve.outputs.*`.
   - `full-C3`: `needs: [resolve, probe, full-C0]`, `if: always() && needs.resolve.result == 'success' && needs.resolve.outputs.run_full_c3 == 'true'`; binds `PARCHWELL_SCENARIO`, `PARCHWELL_PHASE`, `TF_VAR_k03_producer_topic_enabled`, `tools` condition, upload names, `leftover_credentials`, `leftover_policies`, and `disable_dns_logging` from `needs.resolve.outputs.*`; `allowed` step runs `bash infra/scripts/phase/phase.sh allow-final`.
   - `batch`: `needs: [resolve]`, `if: needs.resolve.outputs.run_batch == 'true'`; binds `PARCHWELL_SCENARIO`, `S_PROBE_V2_EFFECTIVE_SCOPE` condition, and upload names from `needs.resolve.outputs.*`.
   - `batch-stop`: `needs: [resolve, batch]`, `if: always() && needs.resolve.result == 'success' && needs.resolve.outputs.run_batch_stop == 'true'`; binds `PARCHWELL_SCENARIO` from `needs.resolve.outputs.*`.
   - Zero hardcoded scenario-ID boolean chains remain in `.github/workflows/scenario.yml`.

2. **`.github/workflows/scenario-rehearsal.yml`**:
   - Trigger stays `workflow_dispatch`-only; `inputs.scenario` changes from `type: choice` (14 hardcoded `options`) to `type: string`, `required: true`, `default: C01`, `description: Rehearsal-supported scenario from charts/parchwell/scenario-registry.json (no Azure resource is used)`.
   - All steps, pinned actions, `refs/heads/main` guard, `permissions: { contents: read }`, and artifact upload stay unchanged.

3. **`.github/workflows/scenario-smoke.yml`** (new `workflow_dispatch`-only workflow):
   - `on: workflow_dispatch` with inputs `target` (`type: string`, `required: true`, `description: Registered smoke target from charts/parchwell/scenario-registry.json`) and `confirm_smoke` (`type: boolean`, `required: true`, `default: false`, `description: Confirm the registered scenario smoke, which applies and destroys the ephemeral environment`).
   - Top-level `permissions: { actions: read, contents: read, id-token: write }`; `concurrency: { group: parchwell-ephemeral, queue: max, cancel-in-progress: false }`.
   - Job `resolve` (`runs-on: ubuntu-24.04`, `timeout-minutes: 5`, `permissions: { contents: read }`): `env` sets `PARCHWELL_SMOKE_TARGET: ${{ inputs.target }}` and `PARCHWELL_CONFIRM_SMOKE: ${{ inputs.confirm_smoke && 'true' || 'false' }}`; `guard` checks `GITHUB_REF == refs/heads/main` and `PARCHWELL_CONFIRM_SMOKE == true`; pinned `actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1`; `dispatch` runs `python3 -I infra/scripts/phase/phase.py resolve-smoke --github-output "$GITHUB_OUTPUT"`; exposes all 18 outputs.
   - Job `smoke` (`needs: [resolve]`, `runs-on: ${{ vars.PARCHWELL_RUNNER_LABEL }}`, `environment: parchwell-scenarios`, `timeout-minutes: 360`):
     - `env:` pins `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `ARM_CLIENT_ID`, `ARM_TENANT_ID`, `ARM_SUBSCRIPTION_ID`, `ARM_USE_OIDC: "true"`, `PARCHWELL_CLUSTER_RESOURCE_ID: ${{ vars.PARCHWELL_CLUSTER_RESOURCE_ID }}`, `PARCHWELL_SCENARIO: ${{ needs.resolve.outputs.scenario }}`, `PARCHWELL_PHASE: ${{ needs.resolve.outputs.phase }}`, `PARCHWELL_CONFIGURATION: ${{ needs.resolve.outputs.configuration }}`, `PARCHWELL_RUN_KIND: smoke`, `PARCHWELL_PURPOSE: ${{ needs.resolve.outputs.purpose }}`, `TF_VAR_k03_producer_topic_enabled: ${{ needs.resolve.outputs.tf_var_k03_producer_topic_enabled }}`, `PARCHWELL_CONFIRM_SMOKE: ${{ inputs.confirm_smoke && 'true' || 'false' }}`.
     - Steps in order: `guard` (`refs/heads/main`, `PARCHWELL_CONFIRM_SMOKE == true`, GUID check on `AZURE_*`), pinned `checkout`, conditional `rehearsal` (`if: needs.resolve.outputs.rehearsal_scenario != ''`, env `GITHUB_TOKEN: ${{ github.token }}` and `PARCHWELL_SCENARIO: ${{ needs.resolve.outputs.rehearsal_scenario }}`, runs `python3 infra/scripts/phase/phase.py require-rehearsal`), pinned `setup-terraform` (`1.16.6`), `tools` (`install-tools.sh ... live`), pinned `setup-dotnet`, `prepare` (env `PREPARE_CMD: ${{ needs.resolve.outputs.prepare_cmd }}` plus the 5 private input secrets, runs `bash infra/scripts/phase/phase.sh "$PREPARE_CMD"`), pinned `azure/login`, exact `azure_session` step matching `scenario.yml`, `images` (`publish-images`), `cluster_init`, `start`, `cluster_plan`, `cluster_apply`, `ephemeral_init`, `ephemeral_plan`, `ephemeral_apply`, `dns` (`phase.sh check-dns`, immediately following `ephemeral_apply` with no `if:`), `credentials`, `namespace`, `smoke_run` (env `RUN_CMD`, runs `bash infra/scripts/phase/phase.sh "$RUN_CMD"`), `collect` (`if: always() && steps.prepare.outcome == 'success'`, env `COLLECT_CMD`, runs `bash infra/scripts/phase/phase.sh "$COLLECT_CMD"`), `upload_smoke` (`if: always() && steps.prepare.outcome == 'success'`, pinned `upload-artifact` uploading `${{ env.PARCHWELL_ARTIFACT_DIRECTORY }}/${{ needs.resolve.outputs.artifact_subpath }}` as `${{ needs.resolve.outputs.artifact_prefix }}-${{ github.run_id }}-${{ github.run_attempt }}`), `delete_policies` (`if: always() && needs.resolve.outputs.has_cleanup == 'true' && steps.prepare.outcome == 'success' && steps.azure_session.outcome == 'success' && steps.credentials.outcome == 'success'`, env `CLEANUP_CMD`, runs `bash infra/scripts/phase/phase.sh "$CLEANUP_CMD"`, placed before `delete_workload` matching `k03-producer-smoke.yml:183-192`), `delete_workload` (`if: always() && steps.prepare.outcome == 'success' && steps.azure_session.outcome == 'success' && steps.credentials.outcome == 'success'`), `destroy` (`if: always() && steps.prepare.outcome == 'success' && steps.azure_session.outcome == 'success'`, runs `bash infra/scripts/lifecycle/lifecycle.sh destroy-ephemeral`), `report` (`if: always()`, env `STEP_RESULTS: ${{ toJSON(steps) }}`, `JOB_STATUS: ${{ job.status }}`, `WORKLOAD: 'true'`, `REQUIRED_STEPS: ${{ needs.resolve.outputs.smoke_required_steps }}`, `WORKLOAD_STEPS: ${{ needs.resolve.outputs.smoke_workload_steps }}`).
   - Job `stop` (`needs: [resolve, smoke]`, `if: always() && needs.resolve.result == 'success'`, `runs-on: ${{ vars.PARCHWELL_RUNNER_LABEL }}`, `environment: parchwell-sweeper`, `timeout-minutes: 360`):
     - `env:` pins `AZURE_*`, `ARM_*`, `ARM_USE_OIDC: "true"`, `PARCHWELL_CLUSTER_RESOURCE_ID: ${{ vars.PARCHWELL_CLUSTER_RESOURCE_ID }}`, `PARCHWELL_SCENARIO: ${{ needs.resolve.outputs.scenario }}`, `PARCHWELL_PHASE: ${{ needs.resolve.outputs.phase }}`.
     - Steps in order: `guard`, pinned `checkout`, `stop_prepare` (`prepare-stop`), pinned `azure/login`, exact `azure_session`, conditional fallback policy cleanup before `stop` (exact parity with `k03-producer-smoke.yml:267-290` and `k03-heap-cluster-trial.yml:267-290`): `tools` (`if: needs.resolve.outputs.has_cleanup == 'true'`, `timeout-minutes: 10`), `credentials` (`if: always() && needs.resolve.outputs.has_cleanup == 'true' && steps.azure_session.outcome == 'success' && steps.tools.outcome == 'success'`, `timeout-minutes: 10`), `delete_policies` (`if: always() && needs.resolve.outputs.has_cleanup == 'true' && steps.azure_session.outcome == 'success' && steps.credentials.outcome == 'success'`, `timeout-minutes: 10`, env `PARCHWELL_RUN_ID: ${{ needs.resolve.outputs.run_id_prefix }}-${{ github.run_id }}-${{ github.run_attempt }}`, `CLEANUP_CMD: ${{ needs.resolve.outputs.cleanup_cmd }}`, runs `bash infra/scripts/phase/phase.sh "$CLEANUP_CMD"`), `stop` (`if: always() && steps.stop_prepare.outcome == 'success' && steps.azure_session.outcome == 'success'`, env `STOP_PRIVATE_DIRECTORY: ${{ steps.stop_prepare.outputs.private_directory }}`, runs `PARCHWELL_PRIVATE_DIRECTORY="$STOP_PRIVATE_DIRECTORY" bash infra/scripts/lifecycle/lifecycle.sh stop-cluster`), `report` (`if: always()`, env `STEP_RESULTS: ${{ toJSON(steps) }}`, `JOB_STATUS: ${{ job.status }}`, `WORKLOAD: 'false'`, `REQUIRED_STEPS: ${{ needs.resolve.outputs.stop_required_steps }}`, `WORKLOAD_STEPS: ''`).
   - Every external action SHA matches the exact SHAs already pinned in `.github/workflows/scenario.yml`.

### C5. Chart schema and Helm template contracts

1. **`charts/parchwell/values.schema.json`**:
   - `properties.scenario_id`: `{"type": "string", "pattern": "^[A-Z][0-9]{2}(?:-[a-z0-9]+)*$"}` (replaces the 37-element `enum`).
   - `allOf[9]` else-else-else branch: keeps `configuration_id` (`C0|C1|C3`) and `runtime.phase` (`probe|C0|C1|C3`) constraints and removes the 21-element `scenario_id.enum`.
   - `allOf[18]`: removed from `values.schema.json` and moved identically into `parchwell.validateScenarioRegistry` in `_helpers.tpl` (reading `charts/parchwell/scenario-registry.json`) so adding a consumer scenario requires zero edits to `values.schema.json`.
   - Scenario-specific special-property `allOf` rules (`allOf[0..8]` and `allOf[10..17]`, covering `b10_abrupt_*`, `F06`, `K02`, `K03`, `K04`, `C07`, `C14`, `K03-producer`, `K03-heap-limit`, `STOP_SCENARIOS`, etc.) stay unchanged.

2. **`charts/parchwell/templates/_helpers.tpl` & `_consumer.tpl` & `jobs.yaml` & `serviceaccounts.yaml`**:
   - `parchwell.registry`: parses `.Files.Get "scenario-registry.json"` with `mustFromJson`.
   - `parchwell.consumerScenarios` in `_consumer.tpl`: iterates `(include "parchwell.registry" . | mustFromJson).scenarios` and collects keys where `consumer` is `true`, replacing the hardcoded 14-scenario string.
   - `parchwell.validateScenarioRegistry` in `_helpers.tpl`, invoked at the top of `jobs.yaml` and `serviceaccounts.yaml`:
     - Fails with `"unknown scenario_id in scenario-registry.json"` if `.Values.scenario_id` is not a key in `registry.scenarios`.
     - Enforces the exact `chart_kind` contract:
       - `consumer`: requires `runtime.enrichment_image`, `service_accounts` containing `loadgen`, `verifier`, `enrichment-consumer` and not `probe`, `mode` in `start-line|loadgen|verify|judge|consumer-subject|consumer-witness|consumer-zombie|consumer-overlap|consumer-storage-check`, and `(configuration_id, phase)` in `{(C0,C0), (C1,C1)}`.
       - non-consumer: forbids `consumer-subject|consumer-witness|consumer-zombie|consumer-overlap|consumer-storage-check`, and outside `single-action|single-action-judge|single-action-seed|single-action-v2|single-action-v2-judge` forbids `service_accounts["enrichment-consumer"]`.
       - `single-action`: requires `mode` in `single-action|single-action-judge|single-action-seed`.
       - `idle-observation`: requires `mode` in `idle-observation|idle-observation-judge`.
       - `probe-v2`: requires `mode` in `single-action-v2|single-action-v2-judge`.
       - `standard`, `ledger`, `producer-subject`: forbids `single-action*`, `idle-observation*`, and `consumer-*` modes.

### C6. Sweeper and offline checker integration

1. **`infra/scripts/lifecycle/dispatch-state.py`**:
   - Appends `"scenario-smoke.yml"` at the end of `WORKFLOWS` (growing `WORKFLOWS` from 12 to 13 entries without shifting indices of earlier workflows), so the sweeper treats active `scenario-smoke.yml` dispatches as in-progress and enforces hard safety rule 6's 60-minute post-dispatch AKS stop delay.
2. **`infra/scripts/lifecycle/check-offline.sh`**:
   - Adds `'scenario-smoke.yml'` to `check_queue`'s `required` tuple (line 58), adds `.github/workflows/scenario-smoke.yml` to the `actionlint -ignore` queue list (line 166), AND adds `.github/workflows/scenario-smoke.yml` to the `case "$workflow" in ... continue ;;` skip list (line 169) so line 174 does not re-run `actionlint` without `-ignore` on `scenario-smoke.yml`.
   - Updates `expected_triggers['scenario.yml']` (removing `options` and changing `scenario.type` to `'string'`, updating `items.description`) and adds `expected_triggers['scenario-rehearsal.yml']` and `expected_triggers['scenario-smoke.yml']`.
   - Calls `infra/scripts/phase/registry.py`'s `validate_registry(repository)` inside `main()` before `check_workflows(repository)` so every CI `Lifecycle verification` run validates `charts/parchwell/scenario-registry.json` offline.

### C7. Existing tests and standing fixture rule (plan rule 2)

Standing fixture rule: when an existing test's fixture or assertion is rejected by a new or refactored check in this plan, the implementer does exactly one of:
- (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises;
- (b) where invalid input or exact contract shape is the test's purpose, keeps the boundary and changes the expected values to exactly what this plan's checks produce.

The rule never permits removing a case, loosening an assertion, or changing a check. The PR implementation notes must list each updated test with the requirement that forces it; cold review and Codex review check each listed change.

Expected test updates forced by PR 1:
- `tests/Parchwell.ArchitectureTests/DeploymentContracts/ChartContractTests.cs`: validates `values.schema.json`'s structural `scenario_id` pattern (`^[A-Z][0-9]{2}(?:-[a-z0-9]+)*$`), `additionalProperties: false`, closed `runtime` endpoints, AND validates `charts/parchwell/scenario-registry.json` loads with all required top-level keys and non-empty scenario set.
- `tests/Parchwell.ArchitectureTests/DeploymentContracts/EnrichmentScenarioPackagingTests.cs`: replaces 14 hardcoded `[InlineData]` rows with `[MemberData]` reading `consumer == true` entries from `charts/parchwell/scenario-registry.json` (asserting at least 14 consumer scenarios so an empty registry can never pass silently).
- `tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowAuthenticationContractTests.cs`: updates the two `scenario.yml` tests (`GivenRefreshPathWorkflowFlag_When_Dispatched_Then_DefaultOffTupleGatesEntryAndStop` and `Given_NativeAuthenticationWorkflowFlag_When_Dispatched_Then_DefaultOffTupleGatesEveryJob`) to assert that `scenario.yml` passes both flags into `resolve` (`PARCHWELL_TEST_HANDLER_REFRESH_PATH`, `PARCHWELL_TEST_NATIVE_AUTHENTICATION`), that all 5 execution jobs depend on `resolve` and gate on `needs.resolve.outputs.run_*`, and that `destroy`/`delete_workload` guards remain intact (while unit tests in `test_workflow.py` exercise `resolve-dispatch` across every valid and invalid flag tuple!).
- `charts/parchwell/tests/test_consumer_chart.py`: lines 531-532, 581-582, 762-765 check `charts/parchwell/scenario-registry.json` (`scenarios`) instead of removed `schema['properties']['scenario_id']['enum']`, keeping every `helm template` and `kubeconform` positive and negative assertion intact.
- `infra/scripts/phase/tests/test_workflow.py`: updates `WorkflowTests` (`scenario.yml` input type, `resolve` job outputs, `needs.resolve.outputs.*` wiring, `allow-final`, updated `BASE_WORKFLOWS['.github/workflows/scenario.yml']` SHA, replacing historical pre-registry H02/C09 byte-diff helpers with end-to-end `resolve-dispatch` equivalence tests across all 19 standard scenarios and 5 batches), updates `ScenarioRehearsalWorkflowTests` (`type: string`, no `options`), and adds `ScenarioSmokeWorkflowTests`.
- `infra/scripts/phase/tests/test_storage_readiness_workflow.py`: adds `('scenario-smoke.yml', 'smoke'): None` to `observed`.
- `infra/scripts/tests/test_log_format_variable.py`: updates `VALUE` to `${{ needs.resolve.outputs.legacy_log_format }}` (keeping `VARIABLE = 'eventhubs_legacy_log_format'` and `text.lower().count(VARIABLE) != 1` completely unchanged because `legacy_log_format` does not contain `eventhubs_legacy_log_format`), and adds an assertion running `resolve-dispatch` across standard scenarios to prove only `H02` sets `legacy_log_format=true`.
- `infra/scripts/tests/test_dispatch_state.py`: updates `WORKFLOWS` assertion at line 196 to append `"scenario-smoke.yml"` (13 entries), increments the 9 full-scan `len(http.calls)` assertions by 1 (lines 123: `13->14`, 137: `15->16`, 154: `12->13`, 177: `32->33`, 197: `12->13`, 219: `12->13`, 232: `13->14`, 263: `13->14`, 293: `14->15`, leaving early-exit pagination-cap tests at lines 165, 253, and 315 unchanged), and adds a test proving an active `scenario-smoke.yml` run defers cleanup.
- `infra/scripts/tests/test_tools_offline.py`: adds tests proving `check-offline.sh`'s `check_workflows` and `validate_registry` reject a mutated `scenario-smoke.yml` trigger/concurrency and a mutated `scenario-registry.json`.

## Requirements

- **R1 (Registry file and schema):** WHEN `charts/parchwell/scenario-registry.json` is validated by `infra/scripts/phase/registry.py`, THEN all 14 enforced checks (C2 E1-E14) pass on the committed file, and any violation (missing file, malformed JSON, duplicate key, wrong `schema_version`, unknown/missing key, invalid ID regex, mismatched `consumer`/`chart_kind`, invalid phase mapping, batch item mismatch, missing `scenarios/<ID>/scenario.yaml` outside `probe-batch-3`, duplicate smoke command, missing smoke module, or `eventhubs_legacy_log_format_enabled` true outside `H02`) raises `RegistryError` and exits 1 from the CLI.
- **R2 (Python modules read registry):** WHEN `phase.py`, `rehearsal.py`, `archive.py`, or `probe_v2.py` initializes its scenario sets (`SCENARIOS`, `CONSUMER_SCENARIOS`, `REHEARSAL_GATED`, `SUPPORTED`, `PRODUCER_SCENARIOS`, `SINGLE_ACTION_ITEMS`, `IDLE_ITEMS`, `LEDGER_ITEMS`, `V2_BATCHES`, `BATCH_3_SELECTIONS`, and `phase.py` smoke commands), THEN each collection is loaded from `charts/parchwell/scenario-registry.json` via `registry.py` with identical membership to base commit `902fa3eb5e2eb94b18f55feeb0bb46db940c1989`, and with exact order preserved for `CONSUMER_SCENARIOS`, `PRODUCER_SCENARIOS`, `SINGLE_ACTION_ITEMS`, `IDLE_ITEMS`, `LEDGER_ITEMS`, `V2_BATCHES`, `BATCH_3_SELECTIONS`, and `REHEARSAL_GATED[-5:]`/`SUPPORTED[-5:]` (C1's canonical order places `C01..C18` in ascending order inside `SCENARIOS`/`REHEARSAL_GATED`/`SUPPORTED`, matching every order-sensitive test on `main`).
- **R3 (Standard dispatch resolution):** WHEN `phase.py resolve-dispatch --github-output <path>` runs for any registered standard scenario with default auth flags (`false`), THEN it writes all 20 outputs matching C3 (for `A01`: `run_probe=true`, `run_full_c0=true`, `run_full_c3=true`, `probe_phase=probe`, `full_c3_phase=C3`; for `H02`: `run_probe=true`, `run_full_c0=false`, `run_full_c3=true`, `probe_phase=C0`, `full_c3_phase=C3`, `legacy_log_format=true`; for `K03-producer`/`K03-heap-limit`: `tf_var_k03_producer_topic_enabled=true`, `cleanup_leftover_credentials=true`, `cleanup_leftover_policies=true`; for `K04`: `cleanup_leftover_credentials=true`, `cleanup_disable_dns_logging=true`) and exits 0.
- **R4 (Batch and auth-flag resolution):** WHEN `phase.py resolve-dispatch --github-output <path>` runs for any registered batch whose `validate_batch()` check passes (`probe-batch`, `probe-batch-2`, `idle-observation`, `ledger-batch`, and `probe-batch-3` once its stage dicts are populated) with valid `run_kind`, `items`, and auth flags, THEN it sets `is_batch=true`, `run_batch=true`, `run_batch_stop=true`, `run_probe=false`, `run_full_c0=false`, `run_full_c3=false`, exact `batch_artifact_prefix`, and `use_probe_v2_effective_scope=true` only for `probe-batch-2` with `run_kind=smoke`, and exits 0.
- **R5 (Dispatch rejection fail-closed):** WHEN `phase.py resolve-dispatch` receives an unknown or empty `PARCHWELL_SCENARIO`, invalid `PARCHWELL_RUN_KIND`, invalid `PARCHWELL_BATCH_ITEMS`, a `probe-batch-3` selection whose stage dicts in `probe_v2.BATCHES` are empty (current `main` behavior pending #1103/#1104), non-boolean auth flag, any auth flag `true` outside the exact admitted `probe-batch-2` smoke `authentication-controls` tuples, or both `test_handler_refresh_path=true` and `test_native_authentication=true`, THEN it prints an error to stderr, writes nothing to `--github-output`, and exits 2.
- **R6 (`allow-final` subcommand):** WHEN `phase.py allow-final` runs in `full-C3`, THEN it dispatches `allow-c3` for `A01`, `allow-images` for all two-phase standard scenarios, writes `workload=false` for `H02`, and exits 2 for any unknown or batch scenario.
- **R7 (Smoke resolution and rejection):** WHEN `phase.py resolve-smoke --github-output <path>` runs with a registered `PARCHWELL_SMOKE_TARGET` and `PARCHWELL_CONFIRM_SMOKE=true`, THEN it writes all 18 outputs from `smokes[target]` (including `run_id_prefix`, `smoke_required_steps`, `smoke_workload_steps`, and `stop_required_steps`) and exits 0; WHEN `PARCHWELL_CONFIRM_SMOKE != "true"` or `PARCHWELL_SMOKE_TARGET` is unknown or empty, THEN it writes nothing to `--github-output` and exits 2.
- **R8 (Workflows free of hardcoded scenario lists):** WHEN `.github/workflows/scenario.yml`, `.github/workflows/scenario-rehearsal.yml`, and `.github/workflows/scenario-smoke.yml` are inspected, THEN all three trigger only on `workflow_dispatch`, accept `string` scenario/target inputs with no hardcoded `options:` lists, contain zero scenario-ID boolean chains, pin every external action to the exact SHAs already in `scenario.yml`, enforce `refs/heads/main` before checkout/login, preserve unconditional `destroy-ephemeral` and `stop-cluster` teardown (plus conditional `stop`-job fallback `delete_policies` cleanup before `stop-cluster` in `scenario-smoke.yml`), keep `eventhubs_legacy_log_format` appearing exactly once in `scenario.yml`, and keep `probe` as the first job key in `scenario.yml`.
- **R9 (Helm template registry enforcement):** WHEN `helm template` or `helm lint` renders `charts/parchwell`, THEN `parchwell.validateScenarioRegistry` reads `charts/parchwell/scenario-registry.json` via `mustFromJson`, accepts every registered scenario in its valid chart modes, and fails closed on any unregistered `scenario_id` (e.g. `Z99`), any consumer mode on a non-consumer scenario, or any consumer scenario missing `enrichment_image` or `enrichment-consumer` service account.
- **R10 (Zero-workflow-edit standard scenario onboarding):** WHEN a synthetic standard consumer scenario (with `scenario.yaml` and a new entry added only to `charts/parchwell/scenario-registry.json`) is tested offline, THEN `registry.py validate`, `phase.py resolve-dispatch`, `phase.py allow-final`, `phase.py require-rehearsal`, `rehearsal.py` membership check, and `helm template` all accept the new scenario with zero edits to any `.github/workflows/*.yml`, `values.schema.json`, `_consumer.tpl`, or Python module.
- **R11 (Zero-workflow-edit smoke onboarding):** WHEN a synthetic smoke entry is added only to `charts/parchwell/scenario-registry.json` (pointing to an existing or scratch smoke module), THEN `registry.py validate` and `phase.py resolve-smoke` accept it and emit all 18 workflow outputs with zero edits to `.github/workflows/scenario-smoke.yml` or `phase.py`.
- **R12 (Sweeper active-dispatch coverage):** WHEN `infra/scripts/lifecycle/dispatch-state.py` inspects active dispatches, THEN `"scenario-smoke.yml"` is included in `WORKFLOWS` so the sweeper never destroys an active `scenario-smoke.yml` environment or stops AKS early.
- **R13 (Offline CI gate):** WHEN `infra/scripts/lifecycle/check-offline.sh` runs in `Lifecycle verification`, THEN it validates `charts/parchwell/scenario-registry.json` via `registry.py`, checks concurrency and triggers for `scenario.yml`, `scenario-rehearsal.yml`, and `scenario-smoke.yml`, runs `actionlint` over all workflows, and runs `charts/parchwell/tests/check.sh`.
- **R14 (Architecture tests read registry):** WHEN `Parchwell.ArchitectureTests` runs, THEN `ChartContractTests` validates `values.schema.json` structural rules plus `scenario-registry.json`, `EnrichmentScenarioPackagingTests` dynamically verifies `<Content>` packaging for every `consumer == true` entry in `scenario-registry.json`, and `WorkflowAuthenticationContractTests` verifies `resolve` wiring and cleanup guards in `scenario.yml`.

## Invariants and safety rules

- Hard safety rules 1-3: PR 1 touches no Terraform under `infra/persistent/` or `infra/ephemeral/` and adds no Azure credentials to any non-Azure job (`resolve` runs on `ubuntu-24.04` with `permissions: { contents: read }`, no `environment:`, and no `secrets.*`).
- Hard safety rule 5: `.github/workflows/scenario-smoke.yml` shares `concurrency: { group: parchwell-ephemeral, queue: max, cancel-in-progress: false }` with `scenario.yml` and all existing smoke workflows.
- Hard safety rule 6: `scenario.yml` and `scenario-smoke.yml` preserve `if: always()` `destroy-ephemeral` in every ephemeral-applying job and `if: always() && needs.resolve.result == 'success'` `stop-cluster` at dispatch end; `dispatch-state.py` tracks `scenario-smoke.yml` for the sweeper.
- Hard safety rule 7: No secrets, keys, connection strings, tenant IDs, or subscription IDs are committed.
- Hard safety rules 8-9: `scenario.yml`, `scenario-rehearsal.yml`, and new `scenario-smoke.yml` trigger exclusively on `workflow_dispatch`, enforce `test "$GITHUB_REF" = refs/heads/main`, and touch no protected CI gate triggers; Hari merges PR 1 because `.github/workflows/` is a Hari-only path.
- Verdict integrity: No `expected.yaml`, verdict, or `results/` file changes.

## Test map

| Requirement | Test file and name | Inputs and boundaries | Literal expected values | Wrong implementation rejected |
|---|---|---|---|---|
| R1 | `infra/scripts/phase/tests/test_registry.py::RegistryValidationTests::test_committed_registry_passes` | Committed `charts/parchwell/scenario-registry.json` | Exit 0; stdout `scenario-registry: pass (37 scenarios, 5 batches, 7 smokes)\n` | Missing scenario, wrong schema version, or extra key |
| R1 | `infra/scripts/phase/tests/test_registry.py::RegistryValidationTests::test_each_enforced_check_rejects_invalid_registry` | 14 mutated scratch copies covering E1-E12 (duplicate key, bad `schema_version=2`, extra top key, bad ID `c01`, `consumer != chart_kind`, missing `probe_phase` in `phases`, batch item orphan, duplicate smoke command, missing smoke module, missing `scenario.yaml` for non-batch-3, `eventhubs_legacy_log_format_enabled=true` on `C01`, path traversal in `artifact_subpath`) | Each raises `RegistryError` and CLI exits 1 with `scenario-registry: error:` on stderr | Validator that skips duplicate-key check or skips `H02`-only log-format check |
| R2 | `infra/scripts/phase/tests/test_registry.py::RegistryLoaderParityTests::test_derived_sets_preserve_exact_order_and_membership` | Loaded `phase`, `rehearsal`, `archive`, `probe_v2` modules | `phase.CONSUMER_SCENARIOS == archive.CONSUMER_SCENARIOS == ('C01','C02','C03','C04','C06','C07','C10','C14','C18','K02','K03','K04','C09','H02')`; `phase.REHEARSAL_GATED[-5:] == ('K03-producer','K04','K03-heap-limit','C09','H02')`; `sorted(phase.SCENARIOS)` has 19 entries | Loader that sorts keys alphabetically (breaking `REHEARSAL_GATED[-5:]` and `CONSUMER_SCENARIOS`) |
| R3 | `infra/scripts/phase/tests/test_registry.py::ResolveDispatchTests::test_standard_scenarios_resolve_exact_outputs` | `resolve-dispatch` on `A01`, `B04`, `B10`, `C01`, `C09`, `K04`, `K03-producer`, `K03-heap-limit`, `H02` | Exit 0; exact 20-key dicts (`A01`: `run_full_c0=true, probe_phase=probe, full_c3_phase=C3`; `H02`: `legacy_log_format=true, probe_artifact_prefix=h02-C0, full_c3_artifact_prefix=""`; `K04`: `cleanup_disable_dns_logging=true`; `K03-producer`: `tf_var_k03_producer_topic_enabled=true, leftover_policy_run_prefix=k03-producer`) | Resolver that sets `run_full_c0=true` for `B04` or omits `K04` DNS cleanup flag |
| R4 | `infra/scripts/phase/tests/test_registry.py::ResolveDispatchTests::test_batches_and_auth_controls_resolve_exact_outputs` | `resolve-dispatch` on `probe-batch`, `probe-batch-2`, `idle-observation`, `ledger-batch` (smoke + batch), admitted `probe-batch-2` auth-control tuples (`capture`, `refresh`, `native`), plus `probe-batch-3` with patched non-empty stage dicts in `probe_v2.BATCHES` | Exit 0; `is_batch=true`, `run_batch=true`, `run_batch_stop=true`, `run_probe=false`; `use_probe_v2_effective_scope=true` only for `probe-batch-2` `smoke` | Resolver that leaves `run_probe=true` for a batch or enables `use_probe_v2_effective_scope` on `batch` run_kind |
| R5 | `infra/scripts/phase/tests/test_registry.py::ResolveDispatchTests::test_invalid_inputs_fail_closed_without_writing_output` | Empty scenario, `UNKNOWN`, unpopulated `probe-batch-3` on `main`, invalid `run_kind=invalid`, invalid `items=Z99`, `capture=maybe`, `refresh=true` on `probe-batch`, `refresh=true` + `native=true`, `capture=true` on `A01` | Exit 2; `--github-output` file unchanged (0 bytes); stderr non-empty | Resolver that defaults unknown scenario to `A01`, admits unpopulated `probe-batch-3`, or accepts both `refresh` and `native` simultaneously |
| R6 | `infra/scripts/phase/tests/test_registry.py::AllowFinalTests::test_allow_final_modes` | `allow-final` for `A01` (valid/invalid C0), `C09` (valid/invalid probe), `H02`, `UNKNOWN`, `probe-batch` | `A01` delegates `allow-c3`; `C09` delegates `allow-images`; `H02` writes `workload=false\n` and exits 0; `UNKNOWN` and `probe-batch` exit 2 | `allow-final` that returns `workload=true` for `H02` |
| R7 | `infra/scripts/phase/tests/test_registry.py::ResolveSmokeTests::test_smoke_targets_and_rejections` | All 7 registered targets with `confirm_smoke=true`; plus `confirm_smoke=false`, missing confirm, unknown target | Valid targets exit 0 with exact 18 keys (`c14-fencing-smoke`: `scenario=C06, rehearsal_scenario=C14, has_cleanup=false, run_id_prefix="", smoke_required_steps="guard checkout rehearsal tools prepare azure_session", stop_required_steps="guard checkout stop_prepare azure_session stop"`; `k03-producer-smoke`: `has_cleanup=true, run_id_prefix=k03p, cleanup_cmd=cleanup-k03-producer-smoke, stop_required_steps="guard checkout stop_prepare azure_session tools credentials delete_policies stop"`); invalid inputs exit 2 with 0 bytes written | `resolve-smoke` that ignores `confirm_smoke=false`, omits `run_id_prefix`, or maps `c14-fencing-smoke` to `scenario=C14` instead of `C06` |
| R8 | `infra/scripts/phase/tests/test_workflow.py` (`WorkflowTests`, `ScenarioRehearsalWorkflowTests`, `ScenarioSmokeWorkflowTests`) | Committed `scenario.yml`, `scenario-rehearsal.yml`, `scenario-smoke.yml` | All `workflow_dispatch`-only; `type: string` inputs; `resolve` job has `permissions: {contents: read}` and no Azure markers; `probe` is first job key in `scenario.yml`; `scenario-smoke.yml` runs `delete_policies` before `delete_workload` in `smoke`, includes conditional `tools`/`credentials`/`delete_policies` fallback before `stop` in `stop`, binds `report` to `smoke_required_steps`/`smoke_workload_steps`/`stop_required_steps`, and pins exact SHAs, `refs/heads/main`, `destroy-ephemeral`, `stop-cluster`; zero hardcoded scenario lists | Workflow re-adding `type: choice` options, removing `needs.resolve.result == 'success'` from `stop`/`full-C3`, omitting `stop`-job `delete_policies` fallback, or placing `resolve` ahead of `probe` |
| R9 | `charts/parchwell/tests/test_consumer_chart.py` and `charts/parchwell/tests/test_chart.py` | Valid fixtures across all modes plus negative cases: unregistered `Z99`, consumer mode on `A01`, non-consumer mode on `C01` missing `enrichment_image`, consumer `service_accounts` missing `enrichment-consumer` | All valid fixtures render and pass `kubeconform`; every negative case fails `helm template` non-zero with 0 Jobs rendered | `_helpers.tpl` omitting `parchwell.validateScenarioRegistry` check so `Z99` renders |
| R10 | `infra/scripts/phase/tests/test_registry.py::OnboardingProofTests::test_adding_standard_consumer_scenario_needs_only_registry_entry` | Scratch repo copy adding `scenarios/C99/scenario.yaml` and one entry in `charts/parchwell/scenario-registry.json` with zero workflow/code/schema edits | `validate_registry` passes; `resolve-dispatch` for `C99` exits 0 (`run_probe=true`, `probe_phase=C0`, `full_c3_phase=C1`, `probe_artifact_prefix=c99-C0`); `allow-final` accepts `C99`; `C99` is in `rehearsal_gated()` and `consumer_scenarios()` | Any consumer reading a leftover hardcoded list instead of `scenario-registry.json` |
| R11 | `infra/scripts/phase/tests/test_registry.py::OnboardingProofTests::test_adding_smoke_target_needs_only_registry_entry` | Scratch repo copy adding one `smokes["c99-smoke"]` entry in `charts/parchwell/scenario-registry.json` | `validate_registry` passes; `resolve-smoke` for `c99-smoke` exits 0 with all 18 keys; `smoke_commands()` includes its commands | `phase.py` keeping hardcoded `smoke` dict instead of reading `registry.smoke_commands()` |
| R12 | `infra/scripts/tests/test_dispatch_state.py` | Committed `dispatch-state.py` | `WORKFLOWS` contains `"scenario-smoke.yml"`; active `scenario-smoke.yml` run blocks sweeper idle state | `dispatch-state.py` omitting `scenario-smoke.yml` |
| R13 | `infra/scripts/tests/test_tools_offline.py` and `infra/scripts/lifecycle/check-offline.sh` | Committed tree + mutated `scenario.yml`, `scenario-smoke.yml`, and mutated `scenario-registry.json` | Committed tree passes `check-offline.sh`; mutated registry or mutated workflow trigger fails non-zero | `check-offline.sh` skipping `validate_registry` or omitting `scenario-smoke.yml` from `check_queue` |
| R14 | `tests/Parchwell.ArchitectureTests/DeploymentContracts/` (`ChartContractTests`, `EnrichmentScenarioPackagingTests`, `WorkflowAuthenticationContractTests`) | Committed schema, registry, `Parchwell.Enrichment.csproj`, `scenario.yml` | All tests pass; `EnrichmentScenarioPackagingTests` dynamically generates 14 cases from `scenario-registry.json` | Removing a consumer `<Content>` from `Parchwell.Enrichment.csproj` or removing `PARCHWELL_TEST_NATIVE_AUTHENTICATION` from `scenario.yml` `resolve` env |

## Deployment assumptions

1. **Live `main-protection` ruleset and `repo-owners` team membership (live facts read on 2026-12-30):**
   - `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main` (read 2026-12-30): confirms `main-protection` (ruleset ID `24907776`) enforces 1 approval from Team ID `20044389` across 15 file patterns including `/.*/` (which covers `.github/workflows/`), and requires status checks `.NET verification`, `Lifecycle verification`, and `Codex review gate` with merge queue `max_entries_to_merge: 1`.
   - `gh api orgs/collaborationwithothers/teams/repo-owners/members` (read 2026-12-30): confirms Team `repo-owners` (ID `20044389`) has one member: `haripraghash` (ID `32069184`, `User`), excluding `haripraghash-bot`.
   - Consequence: PR 1 touches `.github/workflows/` (Hari-only path) and `tests/Parchwell.ArchitectureTests/` (G5 routed), so Hari approves PR 1's head commit and merges it.
2. **GitHub Actions `jobs.<job_id>.outputs` and `needs` context evaluation on hosted/self-hosted runners:**
   - Verified against official GitHub Actions documentation ("Defining outputs for jobs" and "Contexts: `needs`", accessed via `search_web` on 2026-12-30) and already used on `main` in `.github/workflows/scenario.yml:78-81` (`needs.probe.outputs.full_allowed`, `loadgen_digest`, `verifier_digest`, `enrichment_digest`).
   - Verified statically offline by pinned `actionlint` in `infra/scripts/lifecycle/check-offline.sh`. Live runtime behavior of the new `resolve` job in `scenario.yml` and `scenario-smoke.yml` is exercised on the first authorized post-merge dispatch on `main` (not an unverified live assumption waiting for Hari's risk acceptance, because `jobs.<job_id>.outputs` is standard documented GitHub Actions behavior already active in `scenario.yml` on `main`).
3. **Helm v4.3.1 `.Files.Get` and `mustFromJson`:**
   - Verified against official Helm template function documentation (`helm.sh`, accessed via `search_web` on 2026-12-30) and exercised directly offline by pinned Helm v4.3.1 in `charts/parchwell/tests/check.sh` during `Lifecycle verification`.

## Deferred work

1. **PR 2 (`workflow-gate`): Independent merge-group workflow gate (Acceptance criteria 3 and 4)**
   - **Evidence:** Issue #1135 `## Why` states this issue follows #1134 ("whose pre-login dispatch-budget check the workflow gate requires"), and on `main` at `902fa3eb5e2eb94b18f55feeb0bb46db940c1989` issue #1134 is open and unmerged on `main` (plan pointer comment `8235391245` posted `2026-12-30T21:35:54Z`; no pre-login dispatch-budget script or job exists on `main`, verified via `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/issues/1134` on 2026-12-30). Issue #1133 (gate ID allocation in `scripts/gate-route.py`) and issue #1132 (merge-enqueue workflow filename) are also open with no merged commits.
   - **Verdict path and why deferral is permitted:** Required to complete issue #1135 AC3 and AC4 (not on any scenario verdict path). Deferral to PR 2 is required under `docs/agents/factory-planning.md` question (c) because the dispatch-budget check contract does not exist on `main` yet and cannot be invented before #1134 lands.
   - **Responsible session / successor action:** A fresh `plan-pr` session on issue #1135 plans PR 2 (`workflow-gate`) against `main` after #1134 merges (and coordinates gate ID with #1133 and protected workflow list with #1132), including confirming with Hari whether read-only archive-extract workflows (`c05-throttle-extract.yml`, `c18-attribution-extract.yml`, `h02-client-lag.yml`, `h02-lag-log.yml`, `judge-recount.yml`, `published-inputs-smoke.yml`) route to Hari when modified or exempt non-ephemeral jobs from teardown checks.
   - **Execution stage and prerequisites:** Planned and implemented after PR 1 (`scenario-registry`) and issue #1134 merge to `main`.
   - **Workload bound and exhaustion action:** Standard single-PR planning and implementation caps under `docs/agents/session-rules.md` rule 11 and `docs/agents/pull-requests.md` rule 8 (exhaustion: push `-wip` and hand off to Hari).
   - **Completion evidence:** Merged PR 2 on `main` with `scripts/workflow-gate.py`, `scripts/workflow-action-allowlist.txt`, `scripts/gate-route.py` wiring, `.github/workflows/dotnet-verification.yml` step, and passing unit tests demonstrating every rejection case in AC3 and AC4.
   - **Gate blocked:** Blocks PR 3 (`workflow-admission`) under `docs/agents/factory-merge-autonomy.md` ("opened only after every gate it needs meets the bar on `main`") and blocks closing issue #1135.

2. **PR 3 (`workflow-admission`): Non-gate manual-dispatch workflow admission and ruleset update (Acceptance criteria 2 and 5)**
   - **Evidence:** `docs/agents/factory-merge-autonomy.md` line 85 mandates that a path-admission PR may be opened only after every gate it needs meets all three bars on `main` and must cite the `main` commit SHA of the gate. Live `main-protection` currently uses all 15 of 15 `repo-owners` patterns (`gh api .../rules/branches/main`, read 2026-12-30), and #1132/#1133 determine the merge-enqueue workflow filename and multi-team human-only reviewer layout.
   - **Verdict path and why deferral is permitted:** Required to complete issue #1135 AC2 and AC5 (not on any scenario verdict path). Deferral is mandated by `docs/agents/factory-merge-autonomy.md` line 85.
   - **Responsible session / successor action:** A fresh `plan-pr` session on issue #1135 plans PR 3 (`workflow-admission`) after PR 2, #1132, and #1133 merge to `main`; Hari merges PR 3 and updates the live `main-protection` ruleset.
   - **Execution stage and prerequisites:** Planned and opened only after PR 2, #1132, and #1133 merge to `main`.
   - **Workload bound and exhaustion action:** Standard single-PR caps (exhaustion: push `-wip` and hand off to Hari).
   - **Completion evidence:** Merged PR 3 updating `AGENTS.md` hard safety rule 8, `docs/agents/factory-merge-autonomy.md`, `docs/agents/factory-implementation.md`, `docs/agents/merge-procedure.md`, `docs/agents/factory.md`, `docs/adr/ADR-018.md`, `docs/operations/factory-overview/receipt.md`, `docs/engineering/startup-budgets.md`, and `.github/CODEOWNERS`, plus a live `gh api .../rules/branches/main` read confirming the updated human-only reviewer patterns.
   - **Gate blocked:** Blocks autonomous agent merges of non-gate manual-dispatch workflows and blocks closing issue #1135.

## Plan-check questions

- **(a) Steps whose effort scales with an unknown runtime count:** None. Every check and test in PR 1 operates over bounded committed files (37 registry scenarios, 5 batches, 7 smokes, 29 workflows, and fixed test matrices). No runtime API pagination loops or retry loops are added.
- **(b) Stricter or broader than authority:** Neither stricter nor broader. PR 1 directly implements AC1 ("Adding or updating a standard scenario's harness, smoke run, or rehearsal reads from one declarative scenario registry validated offline in CI, requiring no edits to workflow definitions or duplicated scenario-identifier lists across chart tests") while deferring AC2-AC5 to PR 2 and PR 3 with explicit upstream prerequisites (#1134, #1133, #1132) and the `factory-merge-autonomy.md` line 85 post-merge gate rule. Existing historical `*-smoke.yml` workflows are left untouched so no existing test or trigger is disturbed; new smoke runs use `.github/workflows/scenario-smoke.yml`.
- **(c) Tests or checks depending on code, data, or behaviour neither on `main` nor in PR 1:** None. Every file, script, chart template, and test in PR 1 is either on `main` at `902fa3eb5e2eb94b18f55feeb0bb46db940c1989` or created/modified in PR 1.
- **(d) Routes the plan depends on (verified on `main` at `902fa3eb5e2eb94b18f55feeb0bb46db940c1989`):**
  1. `Docs skip gate` (`scripts/docs-skip-gate.py:130-133`, `.github/workflows/dotnet-verification.yml:15-42`): PR 1 modifies non-doc files, so `docs_only=false` and full verification runs.
  2. `.NET tests` & `check-dotnet-matrix.py` (`.github/workflows/dotnet-verification.yml:43-152`, `292-299`, `scripts/check-dotnet-matrix.py:173-354`): PR 1 updates `ChartContractTests.cs`, `EnrichmentScenarioPackagingTests.cs`, and `WorkflowAuthenticationContractTests.cs` (R14); leaves `WorkflowBudgetContractTests.cs` (`tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowBudgetContractTests.cs:39-41`) satisfied because `scenario.yml` retains 5 `timeout-minutes: 360` jobs and 4 `destroy-ephemeral` steps.
  3. `Build-file gate` (G4, `.github/workflows/dotnet-verification.yml:169-203`): PR 1 edits no `*.csproj`, `*.sln*`, or `packages.lock.json`, so G4 passes.
  4. `Mutation runtime qualification` (G3, `.github/workflows/dotnet-verification.yml:204-243`) and `Check verifier tests against main` (G2, `.github/workflows/dotnet-verification.yml:278-281`): PR 1 edits no files under `tests/Parchwell.Verifier*/`, so G2 and G3 pass.
  5. `Check other tests against main` (G5, `.github/workflows/dotnet-verification.yml:282-285`, `scripts/gate-route.py:1-60`, `docs/agents/factory-merge-autonomy.md:21-23`): PR 1 edits 3 files under `tests/Parchwell.ArchitectureTests/DeploymentContracts/`, so G5 reports `G5 REPORT ROUTED-TO-HARI` on `pull_request` and passes on `merge_group` once Hari approves PR 1's head commit (which `main-protection` already requires for `.github/workflows/`).
  6. `Check Azure workflow triggers` (`.github/workflows/dotnet-verification.yml:300-313`, `scripts/azure-trigger-gate.py:22-28,315-330`): `scenario.yml`, `scenario-rehearsal.yml`, and `scenario-smoke.yml` trigger exclusively on `workflow_dispatch`, so `azure-trigger-gate.py` accepts them.
  7. `Check startup read budgets` (`.github/workflows/dotnet-verification.yml:349-350`, `docs/engineering/startup-budgets.md`): PR 1 edits no startup-counted file, so `startup-bytes.py` passes.
  8. `Lifecycle verification` - `Verify lifecycle with stub commands` (`.github/workflows/dotnet-verification.yml:413-416`):
     - `infra/scripts/tests/test_c18_attribution_extract.py:128-132` and `infra/scripts/tests/test_judge_recount.py:549`: `probe` stays the first job key in `scenario.yml` (`resolve` placed after `batch-stop`), so both pass untouched.
     - `infra/scripts/tests/test_tools_offline.py:39-75`: `scenario.yml` keeps `inputs.items`, `default: all`, and `check_workflows(ROOT)` updated in PR 1 (R13).
     - `infra/scripts/tests/test_dispatch_state.py:123-293` (`WORKFLOWS` at line 196 and 9 full-scan `len(http.calls)` assertions), `infra/scripts/tests/test_log_format_variable.py:14-35`, `infra/scripts/phase/tests/test_storage_readiness_workflow.py:32-48`, and `infra/scripts/phase/tests/test_workflow.py`: updated in PR 1 (C7, R8, R12).
     - `infra/scripts/phase/tests/test_phase.py:2845`, `test_c06_static_smoke.py:411`, `test_k02_cpu_smoke.py:336`, `test_k03_memory_smoke.py:360`: registry key order preserves exact `CONSUMER_SCENARIOS` and `REHEARSAL_GATED[-5:]` tuples (C1, R2), so all pass untouched.
  9. `Lifecycle verification` - `Verify renewable Azure CLI session` (`.github/workflows/dotnet-verification.yml:417-420`, `scripts/tests/test_azure_cli_session.py:1136-1144`): `scenario.yml` preserves the `Enable renewable serialized Azure CLI session` step verbatim, so it passes untouched.
  10. `Lifecycle verification` - `Verify shell, workflows and rendered Kubernetes schemas` (`.github/workflows/dotnet-verification.yml:421-424`, `infra/scripts/lifecycle/check-offline.sh:56-180`, `charts/parchwell/tests/check.sh:1-21`): PR 1 updates `check-offline.sh` (R13) and `charts/parchwell/tests/test_consumer_chart.py` (C7, R9), so `check-offline.sh`, `actionlint`, `helm lint`/`template`, and `kubeconform` pass.
  11. `Lifecycle verification` - `Verify the load generator accepts the rendered chart environment` (`.github/workflows/dotnet-verification.yml:425-428`): rendered Job manifests for all valid fixtures are unchanged, so it passes.
  12. `main-protection` ruleset (`gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main`, read 2026-12-30): requires Hari's (`repo-owners`) approval for `.github/workflows/`; Hari approves and merges PR 1.
- **(e) Inputs of every check the plan adds or changes:**
  1. `infra/scripts/phase/registry.py::validate_registry` (invoked by `check-offline.sh` and CLI): judges `charts/parchwell/scenario-registry.json` against closed schema constants, regexes, and allowed sets hardcoded in `registry.py` (independent fixed source) and filesystem existence of `scenarios/<ID>/scenario.yaml` and `infra/scripts/phase/<module>` (independent repository files outside the registry). No expected value or schema rule is read from the judged JSON.
  2. `parchwell.validateScenarioRegistry` in `charts/parchwell/templates/_helpers.tpl`: judges rendered `.Values` (`scenario_id`, `configuration_id`, `runtime.mode`, `runtime.phase`, `runtime.service_accounts`, `runtime.enrichment_image`) against `charts/parchwell/scenario-registry.json` (independent chart file outside `.Values`) and fixed `chart_kind` mode/phase rules hardcoded in `_helpers.tpl` (independent fixed source).
  3. `phase.py resolve-dispatch`, `phase.py allow-final`, `phase.py resolve-smoke`: judge dispatch environment variables (`PARCHWELL_SCENARIO`, `PARCHWELL_RUN_KIND`, `PARCHWELL_BATCH_ITEMS`, auth flags, `PARCHWELL_SMOKE_TARGET`, `PARCHWELL_CONFIRM_SMOKE`) against `charts/parchwell/scenario-registry.json` (independent committed file) and fixed validation rules in `phase.py`/`registry.py` (independent fixed code).
  4. `infra/scripts/lifecycle/check-offline.sh` (`check_queue`, `check_workflows`): judges `.github/workflows/*.yml` against fixed `expected_triggers` and `required` concurrency lists hardcoded in `check-offline.sh` (independent fixed source).
- **(f) Rule text moved out of startup files (`docs/engineering/startup-budgets.md`):** `none`. PR 1 edits no file listed under `reads` in `docs/engineering/startup-budgets.md`.

## Acceptance commands

On macOS (ARM Mac, partial local verification under `docs/agents/session-rules.md` rule 13 and `docs/engineering/mac-checks.md`):
1. `python3 -I infra/scripts/phase/registry.py validate`
   - Expected evidence: exits 0; stdout `scenario-registry: pass (37 scenarios, 5 batches, 7 smokes)`.
2. `./scripts/mac-checks.sh --python infra/scripts/phase/tests/test_registry.py --python infra/scripts/phase/tests/test_workflow.py --python infra/scripts/phase/tests/test_storage_readiness_workflow.py --python infra/scripts/phase/tests/test_phase.py --python infra/scripts/tests/test_log_format_variable.py --python infra/scripts/tests/test_dispatch_state.py --python infra/scripts/tests/test_tools_offline.py --python scripts/tests/test_azure_trigger_gate.py --project Parchwell.ArchitectureTests`
   - Expected evidence: exits 0 with zero failed or skipped tests (cited as a partial Mac run).
3. `./scripts/mac-checks.sh --group chart`
   - Expected evidence: exits 0 (`check-offline.sh` including `registry.py validate`, `actionlint`, `charts/parchwell/tests/check.sh`, and `check-loadgen-host.sh` all pass; cited as a partial Mac run).
4. `npm ci && npm run check:docs` (or `npm run check:docs` when `node_modules/` is already installed)
   - Expected evidence: exits 0 with zero warnings in changed files.

On Linux / hosted CI (merge gate):
- Hosted `.NET verification`, `Lifecycle verification`, and `Codex review gate` all pass on the final PR head commit (with Hari's head-commit approval clearing `main-protection` and G5 routing for the 3 updated architecture test files).

## Size estimate

Estimate (basis: file count and diff scope measured on `main` at `902fa3eb5e2eb94b18f55feeb0bb46db940c1989`, 2026-12-30):
- PR 1 (`scenario-registry`): 26 files (4 created, 22 modified), approximately 1,350 lines added and 560 lines removed (net +790 lines, including `scenario-registry.json`, `scenario-smoke.yml`, `registry.py`, and unit tests; `scenario.yml` shrinks by roughly 120 lines).

## Sources

- Repository files read at `902fa3eb5e2eb94b18f55feeb0bb46db940c1989`:
  - `AGENTS.md`, `docs/agents/factory.md`, `docs/agents/factory-planning.md`, `docs/agents/factory-implementation.md`, `docs/agents/factory-control.md`, `docs/agents/factory-merge-autonomy.md`, `docs/agents/merge-procedure.md`, `docs/agents/session-rules.md`, `docs/agents/pull-requests.md`, `docs/agents/antigravity.md`, `docs/agents/plan-check-moved-rules.md`, `docs/engineering/startup-budgets.md`, `docs/engineering/mac-checks.md`, `docs/adr/ADR-018.md`, `docs/adr/ADR-019.md`, `docs/adr/ADR-023.md`, `docs/operations/terraform.md`
  - `.github/CODEOWNERS`, `.github/workflows/dotnet-verification.yml`, `.github/workflows/scenario.yml`, `.github/workflows/scenario-rehearsal.yml`, `.github/workflows/c06-static-smoke.yml`, `.github/workflows/k03-producer-smoke.yml`, `.github/workflows/c05-throttle-extract.yml`
  - `infra/scripts/phase/phase.py`, `infra/scripts/phase/rehearsal.py`, `infra/scripts/phase/archive.py`, `infra/scripts/phase/probe_v2.py`, `infra/scripts/lifecycle/dispatch-state.py`, `infra/scripts/lifecycle/check-offline.sh`
  - `charts/parchwell/values.schema.json`, `charts/parchwell/templates/_helpers.tpl`, `charts/parchwell/templates/_consumer.tpl`, `charts/parchwell/templates/jobs.yaml`, `charts/parchwell/templates/serviceaccounts.yaml`, `charts/parchwell/tests/check.sh`, `charts/parchwell/tests/test_chart.py`, `charts/parchwell/tests/test_consumer_chart.py`
  - `infra/scripts/phase/tests/test_workflow.py`, `infra/scripts/phase/tests/test_phase.py`, `infra/scripts/phase/tests/test_storage_readiness_workflow.py`, `infra/scripts/tests/test_log_format_variable.py`, `infra/scripts/tests/test_dispatch_state.py`, `infra/scripts/tests/test_tools_offline.py`, `infra/scripts/tests/test_c18_attribution_extract.py`, `infra/scripts/tests/test_judge_recount.py`
  - `scripts/azure-trigger-gate.py`, `scripts/gate-route.py`, `scripts/docs-skip-gate.py`, `scripts/check-dotnet-matrix.py`, `scripts/tests/test_azure_cli_session.py`, `scripts/tests/test_azure_trigger_gate.py`
  - `tests/Parchwell.ArchitectureTests/DeploymentContracts/ChartContractTests.cs`, `tests/Parchwell.ArchitectureTests/DeploymentContracts/EnrichmentScenarioPackagingTests.cs`, `tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowAuthenticationContractTests.cs`, `tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowBudgetContractTests.cs`
- Live GitHub reads via `gh api` (2026-12-30):
  - `repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main`
  - `orgs/collaborationwithothers/teams/repo-owners/members`
  - `repos/collaborationwithothers/eventhubs-kafka-dotnet/issues/1135`, `1134`, `1133`, `1132`
- External official documentation verified via `search_web` (2026-12-30):
  - GitHub Docs: `workflow_dispatch` inputs (`string` vs `choice`) and `jobs.<job_id>.outputs` / `needs` context (`docs.github.com`).
  - GitHub Docs: Repository rulesets required reviewers `file_patterns` (`fnmatch` syntax, negation, sequential matching, team limits; `docs.github.com`).
  - Helm Docs: `.Files.Get`, `fromJson`, and `mustFromJson` template functions (`helm.sh`).

## Reading list

```reading-list
base 902fa3eb5e2eb94b18f55feeb0bb46db940c1989
change charts/parchwell/scenario-registry.json
change infra/scripts/phase/registry.py
change infra/scripts/phase/tests/test_registry.py
change .github/workflows/scenario-smoke.yml
change .github/workflows/scenario.yml
change .github/workflows/scenario-rehearsal.yml
change infra/scripts/phase/phase.py
change infra/scripts/phase/rehearsal.py
change infra/scripts/phase/archive.py
change infra/scripts/phase/probe_v2.py
change infra/scripts/lifecycle/dispatch-state.py
change infra/scripts/lifecycle/check-offline.sh
change charts/parchwell/values.schema.json
change charts/parchwell/templates/_helpers.tpl
change charts/parchwell/templates/_consumer.tpl
change charts/parchwell/templates/jobs.yaml
change charts/parchwell/templates/serviceaccounts.yaml
change charts/parchwell/tests/test_consumer_chart.py
change infra/scripts/phase/tests/test_workflow.py
change infra/scripts/phase/tests/test_storage_readiness_workflow.py
change infra/scripts/tests/test_log_format_variable.py
change infra/scripts/tests/test_dispatch_state.py
change infra/scripts/tests/test_tools_offline.py
change tests/Parchwell.ArchitectureTests/DeploymentContracts/ChartContractTests.cs
change tests/Parchwell.ArchitectureTests/DeploymentContracts/EnrichmentScenarioPackagingTests.cs
change tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowAuthenticationContractTests.cs
section .github/workflows/scenario.yml lines 1-130
section .github/workflows/scenario.yml lines 540-640
section .github/workflows/scenario.yml lines 755-840
section .github/workflows/scenario.yml lines 1055-1137
section .github/workflows/scenario-rehearsal.yml lines 1-76
section .github/workflows/c06-static-smoke.yml lines 1-120
section .github/workflows/c18-stop-smoke.yml lines 1-120
section .github/workflows/c14-fencing-smoke.yml lines 1-120
section .github/workflows/k02-cpu-smoke.yml lines 1-120
section .github/workflows/k03-memory-smoke.yml lines 1-120
section .github/workflows/k03-producer-smoke.yml lines 1-120
section .github/workflows/k03-producer-smoke.yml lines 170-307
section .github/workflows/k03-heap-cluster-trial.yml lines 170-307
section .github/workflows/c05-throttle-extract.yml lines 1-67
section .github/workflows/b10-offline-image.yml lines 1-10
section .github/workflows/cleanup-wip-branches.yml lines 1-10
section .github/workflows/docs-advisory.yml lines 1-10
section .github/workflows/sweeper.yml lines 1-15
section .github/workflows/dotnet-verification.yml lines 15-45
section .github/workflows/dotnet-verification.yml lines 270-360
section .github/workflows/dotnet-verification.yml lines 410-440
section .github/CODEOWNERS lines 1-19
section infra/scripts/phase/phase.py lines 25-185
section infra/scripts/phase/phase.py lines 435-510
section infra/scripts/phase/phase.py lines 1970-2080
section infra/scripts/phase/rehearsal.py lines 35-85
section infra/scripts/phase/archive.py lines 310-345
section infra/scripts/phase/probe_v2.py lines 15-30
section infra/scripts/phase/c18_stop_smoke.py lines 1-20
section infra/scripts/phase/c06_static_smoke.py lines 1-20
section infra/scripts/phase/c14_fencing_smoke.py lines 1-20
section infra/scripts/phase/k02_cpu_smoke.py lines 1-20
section infra/scripts/phase/k03_memory_smoke.py lines 1-20
section infra/scripts/phase/k03_producer_smoke.py lines 1-20
section infra/scripts/phase/k03_heap_cluster_trial.py lines 1-20
section infra/scripts/phase/phase.sh lines 1-5
section infra/scripts/lifecycle/lifecycle.sh lines 1-15
section infra/scripts/lifecycle/dispatch-state.py lines 1-30
section infra/scripts/lifecycle/check-offline.sh lines 50-185
section charts/parchwell/values.schema.json lines 1-60
section charts/parchwell/values.schema.json lines 1340-1464
section charts/parchwell/templates/_helpers.tpl lines 1-54
section charts/parchwell/templates/_consumer.tpl lines 1-20
section charts/parchwell/templates/jobs.yaml lines 1-40
section charts/parchwell/templates/serviceaccounts.yaml lines 1-17
section charts/parchwell/tests/check.sh lines 1-21
section charts/parchwell/tests/test_chart.py lines 210-250
section charts/parchwell/tests/test_consumer_chart.py lines 525-590
section charts/parchwell/tests/test_consumer_chart.py lines 755-785
section infra/scripts/phase/tests/test_workflow.py lines 105-245
section infra/scripts/phase/tests/test_workflow.py lines 360-480
section infra/scripts/phase/tests/test_workflow.py lines 1050-1266
section infra/scripts/phase/tests/test_phase.py lines 2810-2860
section infra/scripts/phase/tests/test_c06_static_smoke.py lines 405-415
section infra/scripts/phase/tests/test_k02_cpu_smoke.py lines 330-340
section infra/scripts/phase/tests/test_k03_memory_smoke.py lines 355-365
section infra/scripts/phase/tests/test_storage_readiness_workflow.py lines 1-52
section infra/scripts/tests/test_log_format_variable.py lines 1-74
section infra/scripts/tests/test_dispatch_state.py lines 115-320
section infra/scripts/tests/test_tools_offline.py lines 35-75
section infra/scripts/tests/test_c18_attribution_extract.py lines 125-136
section infra/scripts/tests/test_judge_recount.py lines 545-555
section scripts/azure-trigger-gate.py lines 15-35
section scripts/azure-trigger-gate.py lines 305-338
section scripts/gate-route.py lines 1-65
section scripts/docs-skip-gate.py lines 125-145
section scripts/check-dotnet-matrix.py lines 170-210
section scripts/decision-log.py lines 1-25
section scripts/mac-checks.sh lines 1-30
section scripts/tests/test_azure_cli_session.py lines 1130-1155
section scripts/tests/test_azure_trigger_gate.py lines 85-100
section src/Parchwell.Enrichment/Parchwell.Enrichment.csproj lines 1-41
section tests/Parchwell.ArchitectureTests/DeploymentContracts/ChartContractTests.cs lines 1-69
section tests/Parchwell.ArchitectureTests/DeploymentContracts/EnrichmentScenarioPackagingTests.cs lines 1-39
section tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowAuthenticationContractTests.cs lines 75-110
section tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowBudgetContractTests.cs lines 25-45
section AGENTS.md heading Hard safety rules
section CLAUDE.md lines 1-15
section docs/agents/factory.md heading Item lifecycle
section docs/agents/factory.md heading Outcome responsibility
section docs/agents/factory-planning.md heading Contract-grade plans and plan-check subagents
section docs/agents/factory-implementation.md heading Ruleset
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-merge-autonomy.md heading Merge autonomy
section docs/agents/merge-procedure.md heading Merge rule
section docs/agents/session-rules.md heading Rules
section docs/agents/pull-requests.md heading Rules
section docs/agents/antigravity.md heading Plan check
section docs/agents/plan-check-moved-rules.md heading Question (f)
section docs/engineering/startup-budgets.md lines 1-30
section docs/engineering/mac-checks.md heading Command
section docs/adr/ADR-018.md lines 1-28
section docs/adr/ADR-019.md lines 1-40
section docs/adr/ADR-023.md lines 1-16
section docs/blueprint.md lines 1-20
section docs/operations/factory-overview/receipt.md lines 80-100
section docs/operations/terraform.md lines 25-40
```

## Open questions for Hari

None.

## Stop rule

The implementer stops and hands off under `AGENTS.md` GOVERNANCE "Handoffs" when it needs to change any external contract (C1-C7), any numbered requirement (R1-R14), any enforced check (E1-E14), or the allowed file scope of PR 1.
