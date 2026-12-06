# Plan: remove workflow copies under docs/operations/workflows/

Issue: [#789](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/789). Pull request name: `remove-workflow-copies`. This is the contract-grade plan for the issue's single pull request under `docs/agents/factory.md` "Item lifecycle" step 3.

Revision: R1. Base: `main` at `44f999a6314d0a0b3a3629cec59f13ee903c27ff` (merge of PR #796 `claude/683-azure-trigger-gate`, `2026-12-06T17:52:58Z`). Line numbers below are on that commit unless another commit is named.

## 1. Goal and authority

Nine workflows under `.github/workflows/` currently duplicate their exact bytes in `docs/operations/workflows/*.yml.txt`, and `AGENTS.md` hard safety rule 8 requires every change to those workflows to update both files byte for byte. Because agents push `.github/workflows/` changes directly in pull requests that Hari merges, and `.github/workflows/` remains a Hari-only protected path, the committed copies duplicate maintenance without adding review safety. This pull request deletes `docs/operations/workflows/`, removes the byte-for-byte clause and header comments that describe the copies, updates active operational docs, and updates or repoints every script and test that read the copies so that all checks read `.github/workflows/` directly while keeping non-mirror contract assertions intact.

Authorities, in creation order (`docs/agents/factory.md` "Item lifecycle" step 3):

1. [Issue #789 body](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/789) (opened 2026-12-06; defines the 9 copies to delete, the 6 workflow header comments to remove, the `AGENTS.md` and `CLAUDE.md` edits, the repointed and removed workflow checks, the acceptance criteria, and the landing order after #683).
2. [Decision 7461635910](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/789#issuecomment-7461635910) (created `2026-12-06T17:28:38Z`; records Hari's assignment of Antigravity as implementing tool for #789).
3. Item-level approval: label `ready-for-agent` applied by `haripraghash` at `2026-12-06T17:36:11Z` (event `38403528354`, satisfying `docs/agents/factory.md` "Item lifecycle" step 2).
4. [Decision 7461766973](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/789#issuecomment-7461766973) (created `2026-12-06T17:37:34Z`; records Hari's confirmation that `ready-for-agent` is applied and that #789 must land after PR #796 merges to `main`).
5. [Decision 7461822679](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/789#issuecomment-7461822679) (created `2026-12-06T17:41:27Z`; confirms decision 7461766973 and directs drafting the contract-grade plan now).

Ordering prerequisite: PR #796 (`claude/683-azure-trigger-gate`, head `714c93b8970e668b7e716f706794f8c4ef371696`) merged to `main` at `44f999a6314d0a0b3a3629cec59f13ee903c27ff` on `2026-12-06T17:52:58Z`, so the #683 prerequisite is satisfied on this plan's base commit.

Evidence, not authority: [handoff comment 7461708411](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/789#issuecomment-7461708411) (non-authority continuation before `ready-for-agent`).

Size estimate (`plan-pr` rule 4; `AGENTS.md` hard safety rule 11): under the recommended options in section 11, estimate **36 files changed** (9 files deleted totaling **2,519 deleted lines** measured across `docs/operations/workflows/*.yml.txt` on `main` at `44f999a6314d0a0b3a3629cec59f13ee903c27ff`, and **27 files edited** changing roughly **65 to 105 lines**; about **2,600 changed lines total**; if OQ2 Option 2B is chosen instead, **34 files changed**; if OQ1 Option 1B is chosen instead, **38 files changed**). Basis: scripted line counts of `docs/operations/workflows/*.yml.txt` and line-by-line inspection of all affected files on `2026-12-06`.

## 2. Scope

### Files allowed to change

Deleted (9 files under `docs/operations/workflows/`, 2,519 lines total):

- `docs/operations/workflows/archive-smoke.yml.txt`
- `docs/operations/workflows/b10-abrupt-trial.yml.txt`
- `docs/operations/workflows/c06-static-smoke.yml.txt`
- `docs/operations/workflows/c18-stop-smoke.yml.txt`
- `docs/operations/workflows/cleanup-wip-branches.yml.txt`
- `docs/operations/workflows/scenario-rehearsal.yml.txt`
- `docs/operations/workflows/scenario.yml.txt`
- `docs/operations/workflows/sweeper.yml.txt`
- `docs/operations/workflows/verifier-c5-sizing.yml.txt`

Modified workflows (line 1 header comment only):

- `.github/workflows/b10-abrupt-trial.yml` (line 1)
- `.github/workflows/c06-static-smoke.yml` (line 1)
- `.github/workflows/c18-stop-smoke.yml` (line 1)
- `.github/workflows/scenario-rehearsal.yml` (line 1)
- `.github/workflows/scenario.yml` (line 1)
- `.github/workflows/sweeper.yml` (line 1)

Modified governance and documentation files:

- `AGENTS.md` (line 33, hard safety rule 8)
- `CLAUDE.md` (line 20, Haiku task list)
- `docs/operations/a01-workflow.md` (line 9; line 103 only if OQ1 Option 1B is chosen)
- `docs/operations/rehearsal.md` (lines 105 and 113)
- Unlisted active docs (subject to OQ1 confirmation):
  - `docs/operations/c06-static-smoke.md` (lines 9 and 61)
  - `docs/operations/c18-stop-smoke.md` (lines 9 and 51)
  - `docs/operations/single-action-contract.md` (lines 256 and 260)
  - `docs/engineering/dotnet-verification.md` (line 177; exact wording follows OQ1/OQ2)
- Historical validation receipt files under `docs/operations/` (only if OQ1 Option 1B is chosen; unchanged under recommended Option 1A):
  - `docs/operations/issue-212-receipt.md` (lines 5, 16, 19)
  - `docs/operations/lifecycle.md` (lines 159, 161, 188, 189, 197, 199, 200, 209, 240)

Modified scripts and tests:

- `infra/scripts/lifecycle/check-offline.sh` (lines 121-126 and 167-172)
- `infra/scripts/tests/test_tools_offline.py` (lines 35-37, 62-64, 76-78, 90-93, 115-118)
- `infra/scripts/phase/tests/test_workflow.py` (lines 115-118, 360, 868, 874-875, 1004-1005, 1021-1022)
- `infra/scripts/tests/test_archive_smoke_workflow.py` (lines 20-22)
- `infra/scripts/tests/test_c06_static_smoke_workflow.py` (lines 12, 112-116)
- `infra/scripts/tests/test_c18_stop_smoke_workflow.py` (lines 11, 84-88)
- `infra/scripts/tests/test_cleanup_wip_branches.py` (lines 688-690)
- `scripts/tests/test_azure_cli_session.py` (line 1133)
- `tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowAuthenticationContractTests.cs` (lines 43, 82, 96, 107)
- `tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowBudgetContractTests.cs` (lines 13, 16-17, 42-43)
- Subject to OQ3 confirmation:
  - `tests/Parchwell.Verifier.Tests/Mutation/test_c5_sizing_rows.py` (lines 23, 248, 253-254)
- Subject to OQ2 Option 2A confirmation (unchanged under Option 2B):
  - `scripts/docs-skip-gate.py` (line 138)
  - `scripts/tests/test_docs_skip_gate.py` (lines 109-110)

### Paths that must not change

- Any line of the 6 edited `.github/workflows/*.yml` files other than removing line 1 (no trigger, job, step, permission, environment, concurrency, or pin changes; `AGENTS.md` hard safety rules 8 and 9).
- All other files under `.github/workflows/`, including `archive-smoke.yml`, `cleanup-wip-branches.yml`, `verifier-c5-sizing.yml`, `dotnet-verification.yml`, and `docs-advisory.yml`.
- Everything under `results/`, `scenarios/`, `src/`, `charts/`, `infra/persistent/`, `infra/ephemeral/`, `docs/adr/`, `docs/blueprint.md`, `docs/agents/`, `.agents/`, `.claude/`, `.codex/`, and `items/` (historical `items/` records stay unchanged; `items/789/plan-remove-workflow-copies.md` lives on branch `antigravity/789-plan`, not in the implementation PR).
- All `*.csproj`, `*.sln*`, `Directory.*.props`, and `packages*.lock.json` files.
- All mutation-gate and qualification files: `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py`, `c5_workflow.py`, `c5_campaign.py`, `c5_projection.py`, `c5_equivalence.py`, `c5_companion_artifacts.py`, `c5_sizing_rows.py`, `stryker-c5-config.json`, `c5-runtime-qualification.json`, and `c5-fast-suite-excluded.json`.
- `docs/operations/a01-runner.md` (its line 37 describes the budget test's historical migration at Runner retirement and matches none of the acceptance search patterns).
- Non-workflow occurrences of `byte-identical` or `byte for byte` in `docs/operations/b10-abrupt-contract.md`, `docs/operations/evidence/`, `docs/operations/factory-overview/receipt.md`, `docs/operations/verifier-c5-sizing.md`, `docs/operations/verifier-contract.md`, `docs/operations/verifier-mutation.md`, `scripts/test-verify-dotnet.sh`, and `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerRecordCodec.cs`.

Protected paths (`.github/CODEOWNERS` lines 5-19; `docs/agents/factory-implementation.md` "Ruleset"): the PR touches Hari-only paths (`/.*/` for `.github/workflows/*.yml`, `/*.md` for `AGENTS.md` and `CLAUDE.md`, `/docs/` for `docs/engineering/dotnet-verification.md`, `/scripts/` for `scripts/tests/test_azure_cli_session.py` and `scripts/docs-skip-gate.py`, and `Parchwell.Verifier*/` for `test_c5_sizing_rows.py`). Plan approval is reserved to Hari (`docs/agents/factory.md` "Control session" "Plan approval" item 2 and `docs/agents/antigravity.md` "Plan check"), and Hari merges the PR.

## 3. External contracts

Each planned edit below is pinned literally on `main` at `44f999a6314d0a0b3a3629cec59f13ee903c27ff`.

### 3.1 Delete workflow copies (9 files)

Delete all 9 files under `docs/operations/workflows/` listed in section 2 so that `docs/operations/workflows/` no longer exists in the repository tree.

### 3.2 Remove copy header comments in 6 workflows

In each of `.github/workflows/b10-abrupt-trial.yml`, `.github/workflows/c06-static-smoke.yml`, `.github/workflows/c18-stop-smoke.yml`, `.github/workflows/scenario-rehearsal.yml`, `.github/workflows/scenario.yml`, and `.github/workflows/sweeper.yml`, delete line 1 (exact format `# Installed at .github/workflows/<name>.yml; committed copy at docs/operations/workflows/<name>.yml.txt; the two are byte-identical (AGENTS.md hard safety rule 8).\n`) so line 2 (`name: ...`) becomes line 1.

Resulting exact SHA-256 digests of the two `BASE_WORKFLOWS`-tracked files (computed from `main` at `44f999a6314d0a0b3a3629cec59f13ee903c27ff` minus line 1):

- `.github/workflows/scenario.yml`: `a7f10057324b399f612907ad412edefda60afcdee4e44fb8a037e7afebcfe448`
- `.github/workflows/sweeper.yml`: `0a1b9aab7bfd1a0e9e84cb0f82322ebeedad0912b306bc7ac1e83a4a0e3a6175`

(`archive-smoke.yml`, `cleanup-wip-branches.yml`, and `verifier-c5-sizing.yml` have no `# Installed at ...` header comment and remain byte-identical to `main`.)

### 3.3 Governance rules (`AGENTS.md` and `CLAUDE.md`)

In `AGENTS.md` line 33 (hard safety rule 8), delete the sentence below plus its single trailing space:

```
A change to a workflow that has a committed copy under `docs/operations/workflows/` updates both in the same pull request, byte for byte.
```

In `CLAUDE.md` line 20 ("Model bindings"), delete the task clause below plus its single trailing space:

```
byte-equality checks between workflow files and their committed copies;
```

### 3.4 Active operations docs and `docs/engineering/dotnet-verification.md`

- `docs/operations/a01-workflow.md` line 9: replace:
  ``The installed [scenario workflow](../../.github/workflows/scenario.yml) and its [committed copy](workflows/scenario.yml.txt) are byte-identical. It accepts manual dispatch on `main` only.``
  with:
  ``The [scenario workflow](../../.github/workflows/scenario.yml) accepts manual dispatch on `main` only.``
- `docs/operations/rehearsal.md` line 105: replace:
  `` `.github/workflows/scenario-rehearsal.yml` (committed copy `docs/operations/workflows/scenario-rehearsal.yml.txt`) runs ``
  with:
  `` `.github/workflows/scenario-rehearsal.yml` runs ``
- `docs/operations/rehearsal.md` line 113: replace:
  `` Job `probe` of `.github/workflows/scenario.yml` (committed copy `docs/operations/workflows/scenario.yml.txt`) has ``
  with:
  `` Job `probe` of `.github/workflows/scenario.yml` has ``
- Under OQ1 confirmation for unlisted active docs:
  - `docs/operations/c06-static-smoke.md` line 9: delete ` A committed copy is at [workflows/c06-static-smoke.yml.txt](workflows/c06-static-smoke.yml.txt) and the two files are byte-identical.`.
  - `docs/operations/c06-static-smoke.md` line 61: replace `` `infra/scripts/tests/test_c06_static_smoke_workflow.py` checks the workflow's shape and its committed copy. `infra/scripts/lifecycle/check-offline.sh` compares the copy and runs actionlint on the workflow. `` with `` `infra/scripts/tests/test_c06_static_smoke_workflow.py` checks the workflow's shape. `infra/scripts/lifecycle/check-offline.sh` checks the workflow's structure and runs actionlint on the workflow. ``.
  - `docs/operations/c18-stop-smoke.md` line 9: delete ` A committed copy is at [workflows/c18-stop-smoke.yml.txt](workflows/c18-stop-smoke.yml.txt) and the two files are byte-identical.`.
  - `docs/operations/c18-stop-smoke.md` line 51: replace `` `infra/scripts/tests/test_c18_stop_smoke_workflow.py` checks the workflow's shape and its committed copy. `infra/scripts/lifecycle/check-offline.sh` compares the copy and runs actionlint on the workflow. `` with `` `infra/scripts/tests/test_c18_stop_smoke_workflow.py` checks the workflow's shape. `infra/scripts/lifecycle/check-offline.sh` checks the workflow's structure and runs actionlint on the workflow. ``.
  - `docs/operations/single-action-contract.md` line 256: replace `preserve its directory-only allowlist and the workflow mirror byte equality.` with `preserve its directory-only allowlist.`.
  - `docs/operations/single-action-contract.md` line 260: replace `` - `phase.py` preparation and scenario.yml/mirror: retain `` with `` - `phase.py` preparation and `scenario.yml`: retain ``.
- `docs/engineering/dotnet-verification.md` line 177:
  - Under OQ2 Option 2A (recommended): replace `` `AGENTS.md`, `CLAUDE.md`, `CONTEXT.md`, `README.md`, or under `docs/` with a lowercase `.md` suffix, excluding all of `docs/operations/workflows/`. A change elsewhere, including to code, tests, workflows, infrastructure, scenarios, results, runtime-limit JSON, or a workflow mirror, takes the full path. `` with `` `AGENTS.md`, `CLAUDE.md`, `CONTEXT.md`, `README.md`, or under `docs/` with a lowercase `.md` suffix. A change elsewhere, including to code, tests, workflows, infrastructure, scenarios, results, or runtime-limit JSON, takes the full path. ``.
  - Under OQ2 Option 2B: remove only `, or a workflow mirror` (or keep line 177 as-is if the exclusion remains).

### 3.5 `scripts/docs-skip-gate.py` and `scripts/tests/test_docs_skip_gate.py` (subject to OQ2)

- Option 2A (recommended):
  - `scripts/docs-skip-gate.py` lines 136-138: replace:
    ```python
    def is_allowlisted_doc(path):
        return path in ROOT_DOCS or (path.startswith("docs/") and path.endswith(".md")
                                     and not path.startswith("docs/operations/workflows/"))
    ```
    with:
    ```python
    def is_allowlisted_doc(path):
        return path in ROOT_DOCS or (path.startswith("docs/") and path.endswith(".md"))
    ```
  - `scripts/tests/test_docs_skip_gate.py` lines 109-110 (`test_t3_pr_rejects_non_md_in_docs_and_runtime_limits`): remove `"docs/operations/workflows/scenario.yml.txt",` and `"docs/operations/workflows/extra.md", ` (keeping the remaining 6 paths in `paths` unchanged).
- Option 2B: keep both files unchanged.

### 3.6 Lifecycle offline checker and tests (`check-offline.sh`, `test_tools_offline.py`)

- `infra/scripts/lifecycle/check-offline.sh`:
  - Delete lines 121-126 inside `check_workflows(repository)` (the three mirror `read_bytes()` comparisons for `archive-smoke.yml`, `b10-abrupt-trial.yml`, and `sweeper.yml`). Keep lines 72-120 (YAML parsing, `check_queue`, `expected_triggers`, `parchwell-scenarios` trigger check, `cluster-smoke`/`archive-smoke` upload checks, PR Azure identity checks) unchanged.
  - Delete lines 167-172 (the six `run cmp .github/workflows/... docs/operations/workflows/...` commands). Keep `shellcheck`, `actionlint`, `charts/parchwell/tests/check.sh`, and `charts/smoke` validation unchanged.
- `infra/scripts/tests/test_tools_offline.py`:
  - Remove `mirrors = root / 'docs/operations/workflows'`, `mirrors.mkdir(parents=True)`, and `shutil.copy2(...)` blocks at lines 35-37 (`scenario_workflow_fixture`), 62-64 (`test_wait_timer_test_extra_trigger_fails_check_workflows`), 76-78 (`test_dotnet_verification_without_merge_group_fails_check_workflows`), 90-93 (`synthetic_merge_group_workflow`), and 115-118 (`synthetic_environment_workflow`). Preserve every assertion and test case unchanged.

### 3.7 Phase workflow tests (`infra/scripts/phase/tests/test_workflow.py`)

- `WorkflowTests.test_mirror_and_dispatch_contract` (lines 115-140): rename to `test_dispatch_contract`, delete lines 116 and 118 (`self.assertEqual(self.path.read_bytes(), (REPO / 'docs/operations/workflows/scenario.yml.txt').read_bytes())` and `self.assertFalse((REPO / 'docs/operations/workflows/b04-scenario.yml.txt').exists())`), and keep line 117 (`self.assertFalse((REPO / '.github/workflows/b04-scenario.yml').exists())`) and lines 119-140 intact.
- `WorkflowTests.test_consumer_options_and_triggers` (lines 355-360): delete line 360 (`self.assertEqual(self.path.read_bytes(), (REPO / 'docs/operations/workflows/scenario.yml.txt').read_bytes())`), keeping lines 356-359 intact.
- `B10AbruptWorkflowTests` (`BASE_WORKFLOWS`, lines 866-877):
  - Line 868: append `, and the workflow copy removal of issue #789` before the trailing `.`.
  - Line 874: update `'.github/workflows/scenario.yml':` hash to `'a7f10057324b399f612907ad412edefda60afcdee4e44fb8a037e7afebcfe448'`.
  - Line 875: update `'.github/workflows/sweeper.yml':` hash to `'0a1b9aab7bfd1a0e9e84cb0f82322ebeedad0912b306bc7ac1e83a4a0e3a6175'`.
  - Keep `cluster-smoke.yml`, `docs-advisory.yml`, `dotnet-verification.yml` (`161f6763f8b727ca8c7246d4ebb91222244df56d67deabe934e3915a7f5d086c`), and `verifier-c5-mutation.yml` unchanged.
- `B10AbruptWorkflowTests.test_mirror_and_all_preexisting_workflows_unchanged` (lines 1004-1007): rename to `test_all_preexisting_workflows_unchanged`, delete line 1005 (`self.assertEqual(self.path.read_bytes(), (REPO / 'docs/operations/workflows/b10-abrupt-trial.yml.txt').read_bytes())`), and keep lines 1006-1007 (`BASE_WORKFLOWS` loop) intact.
- `ScenarioRehearsalWorkflowTests.test_mirror_trigger_and_permissions` (lines 1021-1034): rename to `test_trigger_and_permissions`, delete line 1022 (`self.assertEqual(self.path.read_bytes(), (REPO / 'docs/operations/workflows/scenario-rehearsal.yml.txt').read_bytes())`), and keep lines 1023-1034 intact.

### 3.8 Other workflow tests (`infra/scripts/tests/`)

- `infra/scripts/tests/test_archive_smoke_workflow.py` (lines 20-27): rename `test_manual_only_mirror_and_serialization` to `test_manual_only_and_serialization` and delete line 22 (`self.assertEqual(WORKFLOW.read_bytes(), (ROOT / 'docs/operations/workflows/archive-smoke.yml.txt').read_bytes())`). Keep lines 21 and 23-27 intact.
- `infra/scripts/tests/test_c06_static_smoke_workflow.py`: delete `COPY = ROOT / 'docs/operations/workflows/c06-static-smoke.yml.txt'` (line 12) and `test_committed_copy_is_identical` (lines 112-116). Keep `GuardTests` and all other `ShapeTests` methods (including line 74 line-count equality with `C18_WORKFLOW`) intact.
- `infra/scripts/tests/test_c18_stop_smoke_workflow.py`: delete `COPY = ROOT / 'docs/operations/workflows/c18-stop-smoke.yml.txt'` (line 11) and `test_committed_copy_is_identical` (lines 84-88). Keep `GuardTests` and all other `ShapeTests` methods intact.
- `infra/scripts/tests/test_cleanup_wip_branches.py` (lines 688-706): rename `test_workflow_contract_and_mirror` to `test_workflow_contract` and delete line 690 (`self.assertEqual(workflow.read_bytes(), (ROOT / 'docs/operations/workflows/cleanup-wip-branches.yml.txt').read_bytes())`). Keep lines 689 and 691-706 intact.

### 3.9 Repointed tests and C5 sizing workflow test

- `scripts/tests/test_azure_cli_session.py` line 1133: replace `template = (ROOT / 'docs/operations/workflows/scenario.yml.txt').read_text()` with `template = (ROOT / '.github/workflows/scenario.yml').read_text()`. Keep lines 1134-1161 intact.
- `tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowAuthenticationContractTests.cs`:
  - Line 43: `string[] lines = ReadJob("sweeper.yml", "sweep");`
  - Line 82: `string[] lines = File.ReadAllLines(Path.Combine(RepositoryRoot, ".github/workflows", "scenario.yml"));`
  - Line 96: `string[] lines = File.ReadAllLines(Path.Combine(RepositoryRoot, ".github/workflows", "scenario.yml"));`
  - Line 107 (inside `ReadJob`): `string[] lines = File.ReadAllLines(Path.Combine(RepositoryRoot, ".github/workflows", file));`
  Keep every assertion in all three `[Fact]` methods intact.
- `tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowBudgetContractTests.cs`:
  - Lines 13-17: rename `Given_LifecycleSweeper_When_Replaced_Then_MirrorAndBoundedCleanupContractRemain` to `Given_LifecycleSweeper_When_Replaced_Then_BoundedCleanupContractRemains`, delete line 16 (`string copy = ...`) and line 17 (`Assert.Equal(File.ReadAllBytes(installed), File.ReadAllBytes(copy));`), keeping lines 15 and 18-24 intact.
  - Lines 42-43: delete `string mirrorPath = ...` (line 42) and `Assert.Equal(File.ReadAllBytes(workflowPath), File.ReadAllBytes(mirrorPath));` (line 43), keeping lines 30-41 and 44-46 intact.
- `tests/Parchwell.Verifier.Tests/Mutation/test_c5_sizing_rows.py` (subject to OQ3 confirmation):
  - Line 23: delete `WORKFLOW_COPY = REPOSITORY / "docs" / "operations" / "workflows" / "verifier-c5-sizing.yml.txt"`.
  - Line 248 (`WorkflowTextTests.setUpClass`): replace `cls.text = WORKFLOW_COPY.read_text(encoding="utf-8")` with `cls.text = WORKFLOW.read_text(encoding="utf-8")`.
  - Lines 253-254: delete `def test_t16_copy(self):` and `self.assertEqual(WORKFLOW.read_bytes(), WORKFLOW_COPY.read_bytes())`.
  Keep `ValidatorTests` (lines 85-242) and `WorkflowTextTests.test_t17_trigger` through `test_t24_unchanged_tail` (lines 256-313) intact.

## 4. Requirements

1. WHEN the pull request tree is checked THEN `docs/operations/workflows/` and all 9 `.yml.txt` files under it SHALL NOT exist (3.1).
2. WHEN the 6 workflows listed in 3.2 are inspected THEN each SHALL have only line 1 removed, leaving all triggers, jobs, steps, permissions, environments, concurrency settings, and pinned action SHAs unchanged (3.2; `AGENTS.md` hard safety rules 8 and 9).
3. WHEN `AGENTS.md` line 33 and `CLAUDE.md` line 20 are inspected THEN the byte-for-byte committed-copy sentence in `AGENTS.md` and the Haiku byte-equality task clause in `CLAUDE.md` SHALL be absent, with all surrounding governance rules unchanged (3.3).
4. WHEN active documentation (`docs/operations/a01-workflow.md` line 9, `rehearsal.md` lines 105 and 113, and under OQ1 confirmation `c06-static-smoke.md`, `c18-stop-smoke.md`, `single-action-contract.md`, and `docs/engineering/dotnet-verification.md` line 177) is checked by `npm run check:docs` THEN no broken relative link (`missing-file`) warning SHALL be reported for any deleted `.yml.txt` path (3.4).
5. WHEN `scripts/docs-skip-gate.py` is decided under OQ2 THEN either (Option 2A) `is_allowlisted_doc` accepts `ROOT_DOCS` or `docs/*.md` without excluding `docs/operations/workflows/` and `test_t3` drops the two `docs/operations/workflows/*` inputs while keeping its other 6 non-md assertions, OR (Option 2B) both files remain unchanged (3.5).
6. WHEN `infra/scripts/lifecycle/check-offline.sh` runs with pinned tools THEN `check_workflows` and the bash checks SHALL pass without reading `docs/operations/workflows/`, while still enforcing `UniqueLoader`, `check_queue`, `expected_triggers`, `parchwell-scenarios` triggers, smoke uploads, PR Azure identity rules, `shellcheck -x`, `actionlint`, chart tests, and `kubeconform` (3.6).
7. WHEN `infra/scripts/tests/test_tools_offline.py` runs THEN all `ToolsOfflineTests` methods SHALL pass without creating or copying `docs/operations/workflows/*.yml.txt` in temporary fixtures, preserving every existing failure and pass test (3.6).
8. WHEN `infra/scripts/phase/tests/test_workflow.py` runs THEN all tests SHALL pass without reading `docs/operations/workflows/`, `B10AbruptWorkflowTests.BASE_WORKFLOWS` SHALL match the exact new SHA-256 digests of `.github/workflows/scenario.yml` and `.github/workflows/sweeper.yml` (3.2), and all non-mirror trigger, step, guard, pin, and `BASE_WORKFLOWS` assertions SHALL remain enforced (3.7).
9. WHEN `test_archive_smoke_workflow.py`, `test_c06_static_smoke_workflow.py`, `test_c18_stop_smoke_workflow.py`, and `test_cleanup_wip_branches.py` run THEN all tests SHALL pass without reading `docs/operations/workflows/` or asserting the removed `# Installed at ...` header, while keeping `GuardTests`, `ShapeTests` (including line-count parity between `c06-static-smoke.yml` and `c18-stop-smoke.yml`), and contract assertions intact (3.8).
10. WHEN `scripts/tests/test_azure_cli_session.py` runs THEN `test_19_literal_install_failure_blocks_later_workloads` SHALL read `.github/workflows/scenario.yml` and execute all 6 failure subtests with identical assertions (3.9).
11. WHEN `Parchwell.ArchitectureTests` runs THEN `WorkflowAuthenticationContractTests` SHALL read `.github/workflows/sweeper.yml` and `.github/workflows/scenario.yml`, `WorkflowBudgetContractTests` SHALL retain every sweeper and scenario budget/cleanup assertion on `.github/workflows/*.yml`, and zero assertions in those non-mirror contracts SHALL be removed or loosened (3.9).
12. WHEN `mutation-qualification` runs `scripts/run-mutation-tests.py --start-dir tests/Parchwell.Verifier.Tests/Mutation --pattern 'test_c5_*.py'` and `c5_runtime.py check` THEN `test_c5_sizing_rows.WorkflowTextTests` SHALL read `.github/workflows/verifier-c5-sizing.yml`, retain `test_t17_trigger` through `test_t24_unchanged_tail` and all `ValidatorTests`, pass with zero skipped tests, and `c5_runtime.py check` SHALL return `not_applicable` (3.9, subject to OQ3).
13. WHEN `scripts/azure-trigger-gate.py` runs against `.github/workflows/` THEN it SHALL exit 0 across all 17 workflow files (no Azure-reaching workflow carries `pull_request`, `pull_request_target`, or `merge_group`).
14. WHEN deterministic `git grep` searches run on the final head under the OQ1-approved scope THEN `git grep -n "docs/operations/workflows"` and `git grep -n "\.yml\.txt"` SHALL match only `items/` (plus any retained historical receipts under `docs/operations/` under Option 1A, and `docs-skip-gate.py`/`test_docs_skip_gate.py`/`dotnet-verification.md` only if Option 2B is chosen), and `git grep -n -i "byte for byte\|byte-identical\|committed copy"` SHALL match zero workflow-copy / workflow-mirror references outside those retained records.

## 5. Invariants and safety rules

- Hard safety rule 8 (`AGENTS.md` line 33): no existing workflow's triggers, jobs, steps, permissions, or `parchwell-scenarios` / `parchwell-sweeper` environments change; only line 1 header comments are removed from the 6 workflows.
- Hard safety rule 9 (`AGENTS.md` line 35): no workflow reaching Azure carries `pull_request`, `pull_request_target`, or `merge_group`.
- Verdict integrity (`AGENTS.md` lines 39-44): nothing under `results/` or `scenarios/` changes.
- Mutation gate integrity: no file in `input_maps` (`tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` lines 568-613), `scripts/mutation-gate-inputs.py` (G3), `c5-runtime-qualification.json`, `stryker-c5-config.json`, or `c5-fast-suite-excluded.json` changes.
- No non-mirror assertion is loosened, skipped, or deleted; every repointed test keeps all its contract assertions.
- Protected-path / merge rule (`AGENTS.md` GOVERNANCE "Merge rule"; `docs/agents/factory-implementation.md` "Ruleset" & "Gate routing"): Hari approves the plan, approves the PR head (satisfying both Required reviewers and G2 routing), and merges.

## 6. Test map

All requirements map to automated offline checks or scripted verification on the PR head (`docs/agents/pull-requests.md` rule 4; no .NET verifier production logic changes).

| Requirement | Check / Test | Input | Literal expected value / boundary |
|---|---|---|---|
| 1, 14 | `git ls-files docs/operations/workflows` | PR head tree | empty stdout, exit 0 |
| 2 | `python3 -I scripts/azure-trigger-gate.py` | `.github/workflows/` (17 files) | `azure-trigger-gate: pass: 17 workflow files checked`, exit 0 |
| 2, 3 | Scripted `git diff -U0 origin/main...HEAD` check on 6 workflows, `AGENTS.md`, `CLAUDE.md` | diff on those 8 files | only line 1 deleted in each of the 6 workflows; only the two named clauses deleted in `AGENTS.md:33` and `CLAUDE.md:20` |
| 4 | `npm run test:docs` and `npm run check:docs` | tracked `.md` files | `test:docs` exits 0; `check:docs` exits 0 with zero new `missing-file` or `docs:punctuation` warnings in changed files |
| 5 | `python3 -I -m unittest discover -s scripts/tests -p test_docs_skip_gate.py -v` | `test_t1`..`test_t14` (with `test_t3` 6 paths under Option 2A, or 8 paths under Option 2B) | all tests pass, exit 0; `test_t14` confirms `.github/workflows/dotnet-verification.yml` pre-`jobs:` header unchanged |
| 6 | `bash infra/scripts/lifecycle/check-offline.sh` (with pinned tools) | repository tree | exit 0; zero `cmp` calls; `check_workflows`, `shellcheck -x`, `actionlint`, `charts/parchwell/tests/check.sh`, and `kubeconform` pass |
| 7, 8, 9 | `python3 -I -m unittest discover -s infra/scripts/tests -p 'test_*.py'` (includes `test_phase_bridge.py` discovering `infra/scripts/phase/tests/test_*.py`) | repo + synthetic temp fixtures | all tests pass, zero skipped, exit 0; `test_workflow.py` verifies `scenario.yml` SHA-256 `a7f10057...` and `sweeper.yml` SHA-256 `0a1b9aab...` and `c06`/`c18` line-count parity (`271 == 271`) |
| 10 | `python3 -I -m unittest discover -s scripts/tests -p test_azure_cli_session.py -v` | `.github/workflows/scenario.yml` + 6 failure modes (`absent`, `non-executable`, `mktemp`, `env-append`, `path-append`, `login-failed`) | all 20+ tests pass, `SETUP` matches `scenario.yml` block literally |
| 11 | `./scripts/verify-dotnet.sh --project tests/Parchwell.ArchitectureTests/Parchwell.ArchitectureTests.csproj` | `.github/workflows/sweeper.yml` and `.github/workflows/scenario.yml` | all tests in `Parchwell.ArchitectureTests` (including `WorkflowAuthenticationContractTests` and `WorkflowBudgetContractTests`) pass, zero skipped |
| 12 | `python3 scripts/run-mutation-tests.py --start-dir tests/Parchwell.Verifier.Tests/Mutation --pattern 'test_c5_*.py'` and `c5_runtime.py check` | `test_c5_sizing_rows.py` + `c5_*.py` + `--base origin/main` | `run-mutation-tests.py` exits 0 with zero skipped (`test_t17`..`test_t24` + `ValidatorTests` pass); `c5_runtime.py check` outputs `not_applicable`, exit 0 |
| 12 (G2/G3) | `python3 -I scripts/mutation-gate-inputs.py check --base origin/main --head HEAD` and `python3 -I scripts/check-verifier-tests.py` | PR diff | `mutation-gate-inputs.py` prints `mutation-gate-inputs: pass` (exit 0); `check-verifier-tests.py` reports only expected findings on `test_c5_sizing_rows.py` (no accidental findings elsewhere in `tests/Parchwell.Verifier*/`) |
| 14 | Recorded `git grep` checks | final PR head | matches only approved retained/exempt paths under OQ1/OQ2 |

## 7. Deployment assumptions

None. Every change in scope is offline repository text, YAML header comments, documentation, shell/Python scripts, or offline unit/architecture tests. No deployed container, Helm chart, Kubernetes cluster, or live Azure resource is changed or depended upon.

## 8. Acceptance commands

Run after implementation on the PR branch (with pinned tools installed via `bash infra/scripts/lifecycle/install-tools.sh <dir> ci` when running `check-offline.sh`), and before cold review:

1. Docs tests and scan:
   - `npm run test:docs` (must exit 0)
   - `npm run check:docs` (must exit 0 with zero new warnings on changed files)
2. Offline lifecycle, phase, and gate Python suites:
   - `python3 -I -m unittest discover -s infra/scripts/tests -p 'test_*.py' -v` (must exit 0, zero skipped; runs `test_phase_bridge.py` covering `test_workflow.py` as well as `test_tools_offline.py`, `test_archive_smoke_workflow.py`, `test_c06_static_smoke_workflow.py`, `test_c18_stop_smoke_workflow.py`, `test_cleanup_wip_branches.py`)
   - `python3 -I -m unittest discover -s scripts/tests -p test_azure_cli_session.py -v` (must exit 0)
   - `python3 -I -m unittest discover -s scripts/tests -p test_docs_skip_gate.py -v` (must exit 0)
   - `python3 -I scripts/azure-trigger-gate.py` (with PyYAML 6.0.3 in the pinned venv; must exit 0 with `pass: 17 workflow files checked`)
   - `python3 -I -m unittest discover -s scripts/tests -p test_azure_trigger_gate.py -v` (with PyYAML 6.0.3; must exit 0)
3. Full offline lifecycle and chart verification:
   - `PARCHWELL_TOOLS_DIRECTORY=<tools_dir> PATH=<tools_dir>:<tools_dir>/venv/bin:$PATH bash infra/scripts/lifecycle/check-offline.sh` (must exit 0)
4. .NET Architecture tests (and full `./scripts/verify-dotnet.sh` via hosted `.NET verification` or locally if SDK is available):
   - `./scripts/verify-dotnet.sh --project tests/Parchwell.ArchitectureTests/Parchwell.ArchitectureTests.csproj` (must exit 0, zero skipped)
5. Mutation test suite and G2/G3 gates:
   - `python3 scripts/run-mutation-tests.py --start-dir tests/Parchwell.Verifier.Tests/Mutation --pattern 'test_c5_*.py'` (must exit 0, zero skipped)
   - `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --base origin/main` (must print `status: not_applicable` or exit 0)
   - `python3 -I scripts/mutation-gate-inputs.py check --base origin/main --head HEAD` (must print `mutation-gate-inputs: pass`, exit 0)
   - `python3 -I scripts/check-verifier-tests.py` (confirm findings are limited solely to `test_c5_sizing_rows.py` per OQ3)
6. Deterministic searches and diff hygiene:
   - `git ls-files docs/operations/workflows` (empty output)
   - `git grep -n "docs/operations/workflows"` (only approved retained files per OQ1/OQ2)
   - `git grep -n "\.yml\.txt"` (only approved retained files per OQ1/OQ2)
   - `git grep -n -i "byte for byte\|byte-identical\|committed copy"` (zero workflow-copy/mirror matches outside approved retained files per OQ1)
   - `git diff --check` (exit 0) and ASCII-punctuation scan on all added/edited lines.

## 9. Sources

Read on `main` at `44f999a6314d0a0b3a3629cec59f13ee903c27ff` (and `e34c3494dcbe39161a61c0dae24fb7153b0af0f6` prior to PR #796 merge, verified byte-identical for unchanged files):

1. `AGENTS.md`: lines 25-44 (Hard safety rules 1-12, Verdict integrity), 46-60 (Merge rule), 129-145 (Code Review Rules), 146-153 (Writing standards).
2. `CLAUDE.md`: lines 7-28 (Model bindings, Haiku task list).
3. `docs/agents/factory.md`: lines 43-69 (Outcome responsibility), 70-105 (Authority reads), 116-148 (Item lifecycle), 160-189 (Control session -> Plan approval).
4. `docs/agents/factory-implementation.md`: lines 7-10 (Standing approval), 23-38 (Escalation), 39-60 (Ruleset), 61-106 (Merge autonomy & Gate routing).
5. `docs/agents/pull-requests.md`: rules 1, 2, 4, 8, 10, and "Verification gates" (lines 15-61).
6. `docs/agents/antigravity.md`: lines 1-36.
7. `docs/engineering/dotnet.md`: lines 48-63 (Testing rules).
8. `docs/engineering/dotnet-verification.md`: lines 173-190 (Hosted CI and `Docs skip gate`).
9. `docs/engineering/documentation-checks.md`, `.remarkrc.mjs`, `package.json`, `scripts/check-docs.mjs`, `scripts/docs-rules.mjs`, `scripts/tests/docs-check.test.mjs`.
10. `docs/adr/ADR-018.md`, `docs/adr/ADR-020.md`, `docs/adr/ADR-023.md` (verified no references to `docs/operations/workflows/`).
11. `.github/CODEOWNERS` (lines 1-20), `.github/workflows/dotnet-verification.yml` (lines 1-494), `.github/workflows/docs-advisory.yml` (lines 1-24), and the 9 `.github/workflows/*.yml` files + 9 `docs/operations/workflows/*.yml.txt` files.
12. `docs/operations/a01-workflow.md` (lines 9, 103), `a01-runner.md` (line 37), `c06-static-smoke.md` (lines 9, 61), `c18-stop-smoke.md` (lines 9, 51), `issue-212-receipt.md` (lines 5, 16, 19), `lifecycle.md` (lines 159-240), `rehearsal.md` (lines 105, 113), `single-action-contract.md` (lines 256, 260).
13. Scripts and gate tests: `scripts/docs-skip-gate.py`, `scripts/tests/test_docs_skip_gate.py`, `scripts/azure-trigger-gate.py`, `scripts/tests/test_azure_trigger_gate.py`, `scripts/gate-route.py`, `scripts/check-verifier-tests.py`, `scripts/mutation-gate-inputs.py`, `scripts/build-file-gate.py`, `scripts/codex-review-gate.py`, `scripts/check-dotnet-matrix.py`, `scripts/run-mutation-tests.py`, `scripts/verify-dotnet.sh`, `scripts/verify-worker-images.sh`, `scripts/tests/test_azure_cli_session.py`.
14. Lifecycle, phase, architecture, and mutation test files: `infra/scripts/lifecycle/check-offline.sh`, `infra/scripts/tests/test_tools_offline.py`, `infra/scripts/tests/test_archive_smoke_workflow.py`, `infra/scripts/tests/test_c06_static_smoke_workflow.py`, `infra/scripts/tests/test_c18_stop_smoke_workflow.py`, `infra/scripts/tests/test_cleanup_wip_branches.py`, `infra/scripts/tests/test_phase_bridge.py`, `infra/scripts/tests/test_c18_attribution_extract.py`, `infra/scripts/phase/tests/test_workflow.py`, `tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowAuthenticationContractTests.cs`, `WorkflowBudgetContractTests.cs`, `tests/Parchwell.Verifier.Tests/Mutation/test_c5_sizing_rows.py`, `c5_runtime.py`, `docs/operations/verifier-mutation.md`.

External behaviour (`plan-pr` "Plan rules" rule 1): none. This plan relies on no Kafka, librdkafka, Confluent.Kafka, or Azure Event Hubs runtime behaviour, so no external documentation lookup was required.

## 10. Plan-check questions (`docs/agents/factory.md` "Item lifecycle" step 1)

(a) **Steps whose effort scales with a number unknown at planning time:** None. Every deleted copy (9), modified workflow header (6), modified doc, modified script, and modified test file is enumerated statically in section 2. The deterministic `git grep` acceptance search scans a fixed committed repository tree.

(b) **Where the plan is stricter than its authority, and why:**
- Adds `tests/Parchwell.Verifier.Tests/Mutation/test_c5_sizing_rows.py` (omitted from issue #789's `git grep` list because it joins path parts `"docs" / "operations" / "workflows" / "verifier-c5-sizing.yml.txt"` at line 23) to section 2 under OQ3, because deleting `verifier-c5-sizing.yml.txt` would otherwise break `mutation-qualification` in `.NET verification`.
- Adds unlisted active operations docs (`c06-static-smoke.md`, `c18-stop-smoke.md`, `single-action-contract.md`, `docs/engineering/dotnet-verification.md`) under OQ1, because leaving relative `` `[workflows/*.yml.txt](...)` `` links breaks `npm run check:docs` with `missing-file` warnings and leaves active prose contradicting the code.
- Requires keeping all non-mirror assertions across repointed tests (`WorkflowAuthenticationContractTests`, `WorkflowBudgetContractTests`, `test_azure_cli_session.py`, `test_c5_sizing_rows.py`, `test_workflow.py`, `test_tools_offline.py`, `test_archive_smoke_workflow.py`, `test_c06_static_smoke_workflow.py`, `test_c18_stop_smoke_workflow.py`, `test_cleanup_wip_branches.py`), enforcing issue #789 acceptance criterion 3 and `AGENTS.md` "Code Review Rules".

(c) **Tests or checks that depend on code, data, or behaviour neither on `main` nor in the pull request:** None. Every test and acceptance command executes offline against repository files on `main` (`44f999a6314d0a0b3a3629cec59f13ee903c27ff`) plus the PR's changes.

(d) **Routes on `main` (`44f999a6314d0a0b3a3629cec59f13ee903c27ff`) that the plan depends on:**

1. **`Docs skip gate` (`scope-gate`)** in `.github/workflows/dotnet-verification.yml` lines 15-34 and `scripts/docs-skip-gate.py` lines 136-166: deleting `.yml.txt` and editing workflows, scripts, and tests returns `docs_only=false` (`reason=non_doc_path`), so all full verification jobs run. `scripts/tests/test_docs_skip_gate.py` lines 251-308 (`test_t14_workflow_contract_wiring`) runs in `dotnet-verification` (`.github/workflows/dotnet-verification.yml` lines 308-309) and passes because `.github/workflows/dotnet-verification.yml` is unchanged (including its pre-`jobs:` header at line 305) and `test_t3` matches OQ2's chosen option.
2. **`.NET tests` (`dotnet-tests`)** in `.github/workflows/dotnet-verification.yml` lines 35-129, `scripts/verify-dotnet.sh` lines 428-638, `scripts/dotnet-verification.proj` lines 7-125, `scripts/verification/ValidateKafkaDocumentation.cs` lines 70-75, and `scripts/check-dotnet-matrix.py`: runs all 10 test units including `Parchwell.ArchitectureTests`; passes because `WorkflowAuthenticationContractTests.cs` and `WorkflowBudgetContractTests.cs` are repointed to `.github/workflows/` and keep all contract assertions, while `docs/blueprint.md` and `Parchwell.Kafka` are unchanged.
3. **`Worker image smoke` (`worker-images`)** in `.github/workflows/dotnet-verification.yml` lines 130-146 and `scripts/verify-worker-images.sh` lines 34-63: runs unaffected because worker source, Docker/SDK image configs, and `scripts/verify-worker-images.sh` are unchanged.
4. **`Build-file gate` (G4)** in `.github/workflows/dotnet-verification.yml` lines 147-186, `scripts/gate-route.py` lines 228-266, `scripts/build-file-gate.py` lines 108-119 and 384-389, and `scripts/tests/test_build_file_gate.py`: exits 0 with `build-file-gate: no build files changed` because no `*.csproj`, `*.sln*`, or lock file changes.
5. **`Mutation runtime qualification` (`mutation-qualification`)**:
   - G3 (`scripts/gate-route.py --gate G3` -> `scripts/mutation-gate-inputs.py` lines 76-80, 364-417) at `.github/workflows/dotnet-verification.yml` lines 203-213 and 251-261: passes (`mutation-gate-inputs: pass`) because `stryker-c5-config.json`, `c5-runtime-qualification.json`, `c5-fast-suite-excluded.json`, `Parchwell.Verifier.Tests.csproj`, and `.cs` paths are unchanged.
   - `scripts/run-mutation-tests.py` lines 64-75 and 140-162 at `.github/workflows/dotnet-verification.yml` line 228: discovers and runs `tests/Parchwell.Verifier.Tests/Mutation/test_c5_*.py` (including `test_c5_sizing_rows.py`); passes once `test_c5_sizing_rows.py` repoints `WorkflowTextTests.setUpClass` to `WORKFLOW` and removes `WORKFLOW_COPY` and `test_t16_copy` (OQ3).
   - `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` (`input_maps` lines 568-613, `check` lines 3697-3710) at `.github/workflows/dotnet-verification.yml` lines 229-233: `test_c5_sizing_rows.py`, `verifier-c5-sizing.yml`, and `verifier-c5-sizing.yml.txt` are outside `input_maps` and `CAMPAIGN_LIMITS` (which cover only `verifier-c5-mutation.yml` and `verifier-c5-mutation-companion.yml`), so `c5_runtime.py check` returns `status: not_applicable` and exits 0.
6. **G2 (`Check verifier tests against main`)** in `.github/workflows/dotnet-verification.yml` lines 262-265, `scripts/check-verifier-tests.py` lines 1092-1186 and 1247-1331, and `scripts/gate-route.py` lines 183-199 and 269-291: **rejects** the edit to `tests/Parchwell.Verifier.Tests/Mutation/test_c5_sizing_rows.py` (emitting `deleted-test-method` for `test_t16_copy`, `changed-test-discovery` for removing `WORKFLOW_COPY`, and `changed-test-dependency` on `test_t17`..`test_t24` for changing `setUpClass`). `gate-route.py --gate G2` prints `ROUTED-TO-HARI` on `pull_request` (exit 0) and passes on `merge_group` once Hari (`user.id == 32069184`) approves the exact PR head commit (`docs/agents/factory-implementation.md` "Gate routing" line 78; see OQ3).
7. **`Check Azure workflow triggers` and `Test the Azure trigger gate`** in `.github/workflows/dotnet-verification.yml` lines 281-297, `scripts/azure-trigger-gate.py` lines 253-301, and `scripts/tests/test_azure_trigger_gate.py` lines 64-74 and 443-457: scans all 17 `.github/workflows/*.yml` files with PyYAML `BaseLoader` (comments ignored) and verifies `dotnet-verification.yml` `R10_BLOCK`; passes because removing line 1 `# Installed at ...` comments changes no triggers or `dotnet-verification.yml`.
8. **Remaining gate unit tests in `dotnet-verification` aggregate job** in `.github/workflows/dotnet-verification.yml` lines 298-319 (`test_check_verifier_tests.py`, `test_check_dotnet_matrix.py`, `test_decision_log.py`, `test_mutation_gate_inputs.py`, `test_gate_route.py`, `test_codex_review_gate.py`, `test_run_mutation_tests.py`): none read `docs/operations/workflows/` or the 6 edited workflow headers; all pass unchanged.
9. **`Lifecycle verification` (`lifecycle-verification`)** in `.github/workflows/dotnet-verification.yml` lines 332-406: runs `infra/scripts/tests/test_*.py` (including `test_phase_bridge.py` -> `test_workflow.py` and `test_c18_attribution_extract.py`), `scripts/tests/test_azure_cli_session.py`, `infra/scripts/lifecycle/check-offline.sh`, and `charts/parchwell/tests/check-loadgen-host.sh`. `test_c06_static_smoke_workflow.py` line 74 compares `len(C18_WORKFLOW.splitlines()) == len(WORKFLOW.splitlines())`, which stays true (`271 == 271`) when line 1 is removed from both. `check-offline.sh` and all listed tests are updated in section 3 to remove mirror reads and update `BASE_WORKFLOWS` hashes in `test_workflow.py`, so `lifecycle-verification` passes.
10. **`Terraform verification` (`terraform-verification`)** in `.github/workflows/dotnet-verification.yml` lines 426-493 and `infra/scripts/lifecycle/check-offline.sh` lines 24-34, 131-133, 149-150: passes unaffected because no Terraform files change.
11. **`Codex review gate` (`codex-review-gate`)** in `.github/workflows/dotnet-verification.yml` lines 407-425 and `scripts/codex-review-gate.py` lines 460-595: on `merge_group`, fails on any unresolved Codex P0/P1 code finding or any Codex security finding (`lines 524-570`). Because removing mirror/header assertions in the same PR as deleting the copies/headers touches `AGENTS.md` "Code Review Rules" line 136, Codex may raise a P1; if Codex does not clear it on re-review after citing Hari's plan approval, `Codex review gate` requires Hari's merge bypass (see OQ3).
12. **`docs-advisory.yml` and `npm run check:docs` / `npm run test:docs`** in `.github/workflows/docs-advisory.yml` lines 11-24, `scripts/check-docs.mjs` lines 10-30, `.remarkrc.mjs` lines 1-7, `scripts/docs-rules.mjs` lines 26-90, and `docs/engineering/documentation-checks.md` lines 3, 12, 26, 36: `remark-validate-links` validates relative Markdown links across tracked `.md` files; updating active links in `a01-workflow.md:9`, `c06-static-smoke.md:9`, and `c18-stop-smoke.md:9` under OQ1 prevents new `missing-file` warnings.
13. **`main-protection` ruleset (`Required reviewers` / merge queue)** (`docs/agents/factory-implementation.md` "Ruleset" lines 43-55): requires Hari's `repo-owners` approval because the PR touches Hari-only paths.

## 11. Open questions for Hari

### OQ1: Historical validation receipts in `docs/operations/` and Acceptance Criterion 2 `git grep` scope

- **Facts (`main` at `44f999a6314d0a0b3a3629cec59f13ee903c27ff`):**
  1. Active operations/engineering docs not listed in issue #789 reference the copies or contain relative Markdown links to deleted `.yml.txt` files: `docs/operations/c06-static-smoke.md` (lines 9, 61), `docs/operations/c18-stop-smoke.md` (lines 9, 51), `docs/operations/single-action-contract.md` (lines 256, 260), and `docs/engineering/dotnet-verification.md` (line 177). Leaving the Markdown links in `c06-static-smoke.md:9` and `c18-stop-smoke.md:9` produces `missing-file` warnings in `npm run check:docs`.
  2. Three `docs/operations/` files named in issue #789 contain dated historical validation receipts (`2026-10-24` to `2026-10-26`): `docs/operations/a01-workflow.md` line 103 (`## Validation receipt`), `docs/operations/issue-212-receipt.md` lines 5, 16, 19, and `docs/operations/lifecycle.md` lines 159, 161, 188, 189, 197, 199, 200, 209, 240 (`## Offline acceptance and authored receipt`), plus `docs/operations/a01-runner.md` line 37. Issue #789 listed only `items/` under "Historical records, kept unchanged" and listed those first three files under "Operations docs that point to the copies".
  3. On `main`, `git grep -n -i "byte for byte\|byte-identical\|committed copy"` also matches non-workflow files outside `items/` that cannot or must not be edited: 15 files under `results/` (33 lines; `AGENTS.md` Verdict integrity bars editing `results/`), `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` (34 lines; protected by G3), `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` (line 345), `scripts/test-verify-dotnet.sh` (line 277), `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerRecordCodec.cs` (line 20), `docs/operations/b10-abrupt-contract.md` (lines 205, 406, 410), `docs/operations/evidence/issue-782-c04-verdict/receipt.md` (line 37), `docs/operations/factory-overview/receipt.md` (line 28), `docs/operations/verifier-c5-sizing.md` (line 13), `docs/operations/verifier-contract.md` (line 590), and `docs/operations/verifier-mutation.md` (line 718). Therefore Acceptance Criterion 2 cannot literally find "only files under `items/`" for that search.
- **Options:**
  - **Option 1A (recommended):** Update the unlisted active docs (`c06-static-smoke.md`, `c18-stop-smoke.md`, `single-action-contract.md`, `docs/engineering/dotnet-verification.md`); keep the historical validation receipts (`a01-workflow.md` line 103, `issue-212-receipt.md`, `lifecycle.md` lines 159-240, `a01-runner.md` line 37) unchanged so dated command records are not rewritten; and amend Acceptance Criterion 2 to verify zero workflow-copy / workflow-mirror / `# Installed at ...` matches outside `items/` and those retained historical receipts (while recording all non-workflow `byte-identical` / `byte for byte` matches as unrelated and retained).
  - **Option 1B:** Also edit `a01-workflow.md` line 103, `issue-212-receipt.md`, and `lifecycle.md` lines 159-240 to remove `docs/operations/workflows` / `byte-identical` / `committed copy` strings from `docs/operations/` (still amending Acceptance Criterion 2 to exclude `results/`, `c5-runtime-qualification.json`, and the other non-workflow matches above).
- **Verdict route effect:** Purely documentation/acceptance wording; no effect on live scenario verdicts.

### OQ2: `scripts/docs-skip-gate.py` exclusion for `docs/operations/workflows/`

- **Facts:** `scripts/docs-skip-gate.py` line 138 contains `and not path.startswith("docs/operations/workflows/")`, and `scripts/tests/test_docs_skip_gate.py` lines 109-110 (`test_t3`) test `"docs/operations/workflows/scenario.yml.txt"` and `"docs/operations/workflows/extra.md"`.
- **Options:**
  - **Option 2A (recommended):** Remove `and not path.startswith("docs/operations/workflows/")` from `scripts/docs-skip-gate.py` line 138, remove those two entries from `scripts/tests/test_docs_skip_gate.py` lines 109-110 (keeping its other 6 non-md paths), and remove the exclusion from `docs/engineering/dotnet-verification.md` line 177 so `git grep -n "docs/operations/workflows"` is clean in `scripts/` and `docs/engineering/`. (Even without that exclusion, any `.yml.txt` file is still rejected by `.endswith(".md")`.)
  - **Option 2B:** Keep `scripts/docs-skip-gate.py` line 138 and `scripts/tests/test_docs_skip_gate.py` lines 109-110 unchanged as a defensive guard against anyone recreating files under `docs/operations/workflows/`, and list them as kept in Acceptance Criterion 2.
- **Verdict route effect:** None on live runs; Option 2A drops two synthetic path inputs from `test_t3` in the same PR as changing `docs-skip-gate.py` (see OQ3).

### OQ3: Scope addition for `tests/Parchwell.Verifier.Tests/Mutation/test_c5_sizing_rows.py`, G2 routing, and same-PR assertion removals

- **Facts:** `tests/Parchwell.Verifier.Tests/Mutation/test_c5_sizing_rows.py` (omitted from issue #789) reads `docs/operations/workflows/verifier-c5-sizing.yml.txt` (lines 23, 248, 254) and runs in `mutation-qualification`. Deleting the copy requires repointing `WorkflowTextTests.setUpClass` to `WORKFLOW` and deleting `WORKFLOW_COPY` and `test_t16_copy` (keeping `test_t17`..`test_t24` intact). That edit causes G2 (`scripts/check-verifier-tests.py`) to exit 1 (`deleted-test-method`, `changed-test-discovery`, `changed-test-dependency`), routing G2 to Hari via `scripts/gate-route.py`. In addition, deleting the mirror-equality and `# Installed at ...` assertions across 7 test files (plus `test_t3`'s two paths under OQ2 Option 2A) in the same PR as deleting the copies/headers falls under `AGENTS.md` "Code Review Rules" line 136 and `docs/engineering/dotnet.md` line 60 (same-PR assertion removal P1).
- **Decision requested (recommended: approve all):**
  1. Add `tests/Parchwell.Verifier.Tests/Mutation/test_c5_sizing_rows.py` to scope with `setUpClass` repointed to `WORKFLOW` and `WORKFLOW_COPY` / `test_t16_copy` removed, accepting G2 routing via Hari's approval of the PR head (`docs/agents/factory-implementation.md` "Gate routing").
  2. Authorize removing the obsolete mirror-equality, `# Installed at ...` header, and `b04-scenario.yml.txt` assertions listed in section 3 (plus the two `test_docs_skip_gate.py` paths if Option 2A is approved) in this single PR alongside deleting `docs/operations/workflows/`, noting that if Codex raises a P1 on these authorized removals and does not clear it on re-review, Hari merges via bypass past `Codex review gate`.
- **Verdict route effect:** None on scenario verdicts; determines whether `test_c5_sizing_rows.py` and the same-PR assertion removals proceed in one PR with Hari's approval and merge.

## 12. Stop rule

The implementer stops and hands off under `AGENTS.md` GOVERNANCE "Handoffs" when it needs to change a contract in section 3, a requirement in section 4, or the scope in section 2, or if any requirement or test fails unexpectedly.
