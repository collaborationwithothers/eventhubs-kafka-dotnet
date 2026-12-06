# Contract-grade plan: docs-only skip gate for `.NET verification`

Issue: [#785](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/785).
Short name: `docs-skip-gate`.
Base commit: `ee14296b5a7fa0087a0df9a85ebc861ab033cf96` (current `origin/main` at plan time; issue #785 opened at `3e91b3b7e5d3b97c902f7c45accc42a7b16334f7`, and the four commits in `3e91b3b7..ee14296b` touch only `.claude/` and `docs/operations/factory-braintrust.md`, leaving every file in this plan's scope and routes unchanged).

This plan defines one pull request (`docs-skip-gate`) that adds a conservative, fail-closed path-based skip gate inside `.github/workflows/dotnet-verification.yml` so purely non-code documentation changes skip heavy `.NET`, worker-image, build-file, Terraform, and mutation runtime qualification work while keeping all three required status checks (`.NET verification`, `Lifecycle verification`, `Codex review gate`) reporting `success` and keeping `Codex review gate` running on every `pull_request` and `merge_group`.

## 1. Goal and authority

Goal: Reduce CI runtime on purely documentation-only changes across `pull_request`, `merge_group`, and unambiguous `push` to `main` without changing workflow `on:` triggers, weakening any required status check, or treating any code, test, workflow, Terraform, chart, scenario, result, or mutation-gate input file as skippable documentation.

Authorities in creation order:

1. Issue #785 body (`https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/785`, created 2026-12-06T10:12:11Z by `haripraghash-bot` from Hari's interactive control session): establishes the ask, measured baseline (PR #779 ran 26.7m on `pull_request` run `47628921672` and 26.3m on `merge_group` run `47633193681`), five constraints, and Hari-only H2 approval/merge authority.
2. Decision comment 7455676155 (`https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/785#issuecomment-7455676155`, created 2026-12-06T10:11:51Z by `haripraghash-bot`): records Hari's interactive chat instruction assigning Antigravity as the implementing tool and keeping the parent session as the control session.

Repository rules bound into this plan:

- `AGENTS.md` hard safety rule 8: agents never change an existing workflow's `on:` triggers; `.github/workflows/` is a Hari-only H2 path.
- `docs/agents/factory-implementation.md` "Ruleset": the three required status checks on `main-protection` are `.NET verification`, `Lifecycle verification`, and `Codex review gate`. Both `.github/workflows/dotnet-verification.yml` and `scripts/` are class H2 Hari-only paths.
- `docs/agents/factory.md` "Item lifecycle" step 3 and `docs/agents/antigravity.md` "Plan check": this plan touches Hari-only paths and is checked by an Antigravity subagent, so it requires Hari's `## Approval` (and `ready-for-agent` on the issue) before implementation and Hari's merge on the pull request.

## 2. Scope

Files allowed to change:

- `.github/workflows/dotnet-verification.yml`
- `scripts/docs-skip-gate.py` (new)
- `scripts/tests/test_docs_skip_gate.py` (new)
- `infra/scripts/phase/tests/test_workflow.py` (`B10AbruptWorkflowTests` comment and `BASE_WORKFLOWS['.github/workflows/dotnet-verification.yml']` SHA-256 pin)
- `docs/engineering/dotnet-verification.md` (`## Hosted CI and completion` section)

Paths that must not change:

- Top-level `on:` triggers in `.github/workflows/dotnet-verification.yml`
- Job `codex-review-gate` in `.github/workflows/dotnet-verification.yml` (must stay byte-identical to `main`)
- `scripts/gate-route.py`, `scripts/check-dotnet-matrix.py`, `scripts/mutation-gate-inputs.py`, `scripts/check-verifier-tests.py`, `scripts/build-file-gate.py`, `scripts/codex-review-gate.py`
- `scripts/tests/test_gate_route.py`, `scripts/tests/test_mutation_gate_inputs.py`, `scripts/tests/test_check_verifier_tests.py`, `scripts/tests/test_codex_review_gate.py`, `scripts/tests/test_check_dotnet_matrix.py`, `scripts/tests/test_build_file_gate.py`
- `infra/scripts/lifecycle/check-offline.sh`, `infra/scripts/tests/test_tools_offline.py`
- `docs/operations/a01-runtime-limits.json`, `docs/operations/workflows/`
- `src/`, `tests/Parchwell.*/`, `scenarios/`, `results/`, `infra/persistent/`, `infra/ephemeral/`

Size estimate (AGENTS.md hard safety rule 11): estimated 5 files changed and roughly 350 to 500 lines added/modified across the workflow YAML, Python gate script, unit tests, workflow SHA pin, and documentation update. Basis: inspection of `scripts/gate-route.py` (299 lines), `scripts/tests/test_gate_route.py` (407 lines), and `.github/workflows/dotnet-verification.yml` (371 lines) on `main` at `ee14296b5a7fa0087a0df9a85ebc861ab033cf96` on 2026-12-06.

## 3. External contracts

### 3.1 `scripts/docs-skip-gate.py` CLI and outputs

- Runtime: Python 3 standard library only, invoked under isolated mode (`python3 -I`). No third-party packages (runs without `infra/scripts/lifecycle/install-tools.sh`).
- CLI signature:
  `python3 -I scripts/docs-skip-gate.py [--repo <dir>] [--github-output <path>] [--step-summary <path>]`
  Defaults: `--repo` defaults to `.`; `--github-output` and `--step-summary` are optional paths (when omitted, nothing is written to those files).
- Environment inputs: `GITHUB_EVENT_NAME`, `GITHUB_EVENT_PATH`, `GITHUB_SHA`.
- Standard output / standard error contract (prefix `docs-skip-gate: `):
  - Skip decision (exit `0`):
    - stdout: `docs-skip-gate: SKIP docs_only=true event=<event> files=<n>`
    - `--github-output` (if given): appends `docs_only=true\n`
    - `--step-summary` (if given): appends a concise single-line summary naming the event and file count.
  - Non-skip decision (exit `0`):
    - stdout: `docs-skip-gate: RUN docs_only=false event=<event> reason=<reason>`
    - `--github-output` (if given): appends `docs_only=false\n`
    - `--step-summary` (if given): appends a concise single-line summary naming the event and reason.
  - Usage / event-payload error (exit `2`) or unresolvable git / diff error (exit `1`):
    - stderr: `docs-skip-gate: error: <detail>`
    - `--github-output`: nothing written (never emits `docs_only=true`).

### 3.2 Strict docs-only allowlist

A changed diff entry is eligible for skip (`is_allowlisted_doc`) only when ALL of the following hold:

1. Its diff status from `git -c core.quotePath=false diff --raw --no-renames --no-ext-diff -z` is one of `A`, `M`, `D`, `T` (`--no-renames` disables rename/copy folding so a rename from non-doc to doc emits `D` + `A`).
2. Both `old_mode` and `new_mode` in the raw diff entry are `000000` (absent) or regular file modes (`100644` or `100755`). Symlinks (`120000`), gitlinks/submodules (`160000`), and any other mode fail closed (`reason=non_regular_file_mode`).
3. Its path is valid UTF-8, non-empty, relative POSIX format with no leading `/`, no trailing `/`, no `\`, no NUL, no `//`, and no `.` or `..` path component.
4. Its path matches one of:
   - Exact root documentation filename in `{"AGENTS.md", "CLAUDE.md", "CONTEXT.md", "README.md"}`, OR
   - `path.startswith("docs/")` AND `path.endswith(".md")` (exact lowercase `.md`) AND `not path.startswith("docs/operations/workflows/")`.

This explicitly excludes (non-exhaustive):
- `docs/operations/a01-runtime-limits.json` (read by `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` line 574, `tests/Parchwell.LoadGen.Tests/Host/LoadGenBudgetTests.cs` lines 29, 87, 106, 311, `tests/Parchwell.Verifier.Tests/Window/ConsumedRecordBudgetTests.cs` lines 146-148, and `charts/parchwell/tests/test_chart.py` line 14)
- `docs/operations/idle-observation-runtime-limits.json` and `docs/operations/probe-v2-runtime-limits.json` (read by `charts/parchwell/tests/test_idle_observation_chart.py` line 12 and `charts/parchwell/tests/test_probe_v2_chart.py` line 13)
- `docs/operations/workflows/` (`.yml.txt` workflow mirrors checked by `infra/scripts/lifecycle/check-offline.sh` lines 121-126, 167-172, and any file placed under that directory)
- Any non-`.md` file under `docs/` (`.json`, `.json.gz`, `.xml`, `.py`, `.svg`, `.yml.txt`)
- `tests/fixtures/verifier-v1/README.md` (included in mutation `input_maps` by `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` lines 556-557) and `tests/terraform/fixtures/README.md`
- `results/` (`.md` and `.json` verdict/result files), `scenarios/`, `expected.yaml`, `.github/`, `.agents/`, `.claude/`, `.codex/`, `src/`, `tests/`, `scripts/`, `infra/`, `charts/`, `items/`.

### 3.3 Event diff-resolution rules

- `workflow_dispatch`: immediately returns `docs_only=false`, `reason=workflow_dispatch`, exit `0`.
- `pull_request`:
  - Reads JSON from `GITHUB_EVENT_PATH`. Requires `pull_request.head.sha` (40-hex lowercase SHA), `pull_request.base.sha` (40-hex lowercase SHA), and `pull_request.base.ref` (non-empty string).
  - Resolves `HEAD` via `git rev-parse --verify HEAD^{commit}` and verifies it equals `pull_request.head.sha`.
  - If `pull_request.base.ref == "main"` and `git rev-parse --verify refs/remotes/origin/main^{commit}` succeeds, uses `refs/remotes/origin/main`; otherwise resolves `pull_request.base.sha^{commit}`.
  - Computes `merge_base` via `git merge-base <base_commit> <head_sha>` and diffs `<merge_base>..<head_sha>`.
- `merge_group`:
  - Reads JSON from `GITHUB_EVENT_PATH` (must be a JSON object; if `merge_group.head_sha` is present, it must be a 40-hex lowercase SHA matching `GITHUB_SHA`). Requires `GITHUB_SHA` (40-hex lowercase SHA) matching `git rev-parse --verify HEAD^{commit}`.
  - Reads parents via `git rev-list --parents -n 1 <head_sha>`. Must have exactly 2 parents (`<head> <p1> <p2>`). Diffs `<p1>..<head_sha>`.
- `push`:
  - Reads JSON from `GITHUB_EVENT_PATH` (must be a JSON object). Requires `GITHUB_SHA` (40-hex lowercase SHA) matching `git rev-parse --verify HEAD^{commit}`.
  - Ambiguity checks (any true -> exit `0` with `docs_only=false`, `reason=ambiguous_push`):
    - `ref != "refs/heads/main"`
    - `created` is truthy or `deleted` is truthy or `forced` is truthy
    - `after` is missing, not 40-hex, or `after != head_sha`
    - `before` is missing, not 40-hex, or `before == "0" * 40`
    - `before == head_sha`
    - `before^{commit}` does not resolve, or `git merge-base --is-ancestor <before> <head_sha>` exits non-zero
  - Otherwise diffs `<before>..<head_sha>`.
- Any other or unset `GITHUB_EVENT_NAME`: exit `2`.
- Empty diff (`0` changed entries) on `pull_request`, `merge_group`, or unambiguous `push`: exit `0` with `docs_only=false`, `reason=empty_diff`.

### 3.4 Workflow contract in `.github/workflows/dotnet-verification.yml`

- `on:` triggers remain unchanged (`pull_request`, `push` branches `[main]`, `merge_group` types `[checks_requested]`, `workflow_dispatch`).
- New job `scope-gate` (`name: Docs skip gate`, `runs-on: ubuntu-24.04`, `timeout-minutes: 5`, `outputs.docs_only: ${{ steps.classify.outputs.docs_only }}`):
  - Step 1: `Check out repository` (`actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1` with `ref: ${{ github.event.pull_request.head.sha || github.sha }}`, `persist-credentials: false`, `fetch-depth: 0`).
  - Step 2 (`id: classify`): `Classify changed files` running `python3 -I scripts/docs-skip-gate.py --github-output "$GITHUB_OUTPUT" --step-summary "$GITHUB_STEP_SUMMARY"` with `GITHUB_EVENT_NAME`, `GITHUB_EVENT_PATH`, `GITHUB_SHA`.
- Jobs `dotnet-tests`, `worker-images`, `build-file-gate`, `terraform-verification`:
  - Add `needs: [scope-gate]` and `if: ${{ needs.scope-gate.outputs.docs_only != 'true' }}` (GitHub Actions evaluates implicit `success()` so `scope-gate` failure skips these jobs and fails the workflow).
- Job `codex-review-gate`: unchanged (`if: github.event_name == 'pull_request' || github.event_name == 'merge_group'`, no `needs:`).
- Job `dotnet-verification` (`name: .NET verification`):
  - `needs: [scope-gate, dotnet-tests, worker-images, build-file-gate]`, `if: always()`.
  - `Check out repository`, `Reject weakened mutation gate inputs` (G3), `Check verifier tests against main` (G2): unchanged in text and order.
  - `Download verification reports`: `if: ${{ !cancelled() && (needs.scope-gate.result != 'success' || needs.scope-gate.outputs.docs_only != 'true') }}`.
  - `Check every test project passed`: change `if: always()` to `if: ${{ !cancelled() && (needs.scope-gate.result != 'success' || needs.scope-gate.outputs.docs_only != 'true') }}`, keeping the exact `run:` command line.
  - Existing fast Python unit test steps (`Test the verifier test gate`, `Test the aggregate checker`, `Test the decision log`, `Test the mutation gate input check`, `Test the gate routing`): unchanged.
  - Add step `Test the docs skip gate` right after `Test the gate routing`:
    `run: python3 -I -m unittest discover -s scripts/tests -p test_docs_skip_gate.py -v`
  - `Install pinned offline tools`, `Test the Codex review gate`, `Qualify verifier mutation runtime`: add `if: ${{ needs.scope-gate.result == 'success' && needs.scope-gate.outputs.docs_only != 'true' }}`.
  - Add step `Require passing scope gate` with `if: ${{ !cancelled() && needs.scope-gate.result != 'success' }}`, passing `SCOPE_GATE_RESULT: ${{ needs.scope-gate.result }}` via `env:` and exiting `1`.
  - Add step `Report docs-only verification skip` with `if: ${{ needs.scope-gate.result == 'success' && needs.scope-gate.outputs.docs_only == 'true' }}`, writing a short skip notice to stdout and `$GITHUB_STEP_SUMMARY`.
- Job `lifecycle-verification` (`name: Lifecycle verification`):
  - Add `needs: [scope-gate]` and `if: ${{ !cancelled() }}`.
  - Add step `Require passing scope gate` with `if: ${{ needs.scope-gate.result != 'success' }}`, passing `SCOPE_GATE_RESULT: ${{ needs.scope-gate.result }}` via `env:` and exiting `1`.
  - Add step `Report docs-only lifecycle skip` with `if: ${{ needs.scope-gate.result == 'success' && needs.scope-gate.outputs.docs_only == 'true' }}`, writing a short skip notice to stdout and `$GITHUB_STEP_SUMMARY`.
  - All existing steps in `lifecycle-verification` add `if: ${{ needs.scope-gate.result == 'success' && needs.scope-gate.outputs.docs_only != 'true' }}` (and `Upload failed pinned-tool installation log` uses `if: ${{ failure() && needs.scope-gate.result == 'success' && needs.scope-gate.outputs.docs_only != 'true' }}`), preserving `Install and verify pinned offline tools` `name` and `run`.

## 4. Requirements

1. WHEN `GITHUB_EVENT_NAME=pull_request` has valid `head.sha`, `base.sha`, and `base.ref`, `HEAD` equals `head.sha`, `merge-base` resolves, and every changed entry (at least one) is a regular file matching the strict docs-only allowlist (`AGENTS.md`, `CLAUDE.md`, `CONTEXT.md`, `README.md`, or `docs/**/*.md` excluding `docs/operations/workflows/**`) THEN `scripts/docs-skip-gate.py` writes `docs_only=true`, prints `docs-skip-gate: SKIP docs_only=true event=pull_request files=<n>`, and exits `0`.
2. WHEN any changed path is a non-`.md` file under `docs/` (including `docs/operations/a01-runtime-limits.json`, `docs/operations/idle-observation-runtime-limits.json`, `docs/operations/probe-v2-runtime-limits.json`, `docs/operations/workflows/scenario.yml.txt`, `docs/operations/evidence/.../*.py`, `docs/operations/factory-overview/*.svg`), a file under `docs/operations/workflows/`, or uses uppercase `.MD` THEN `scripts/docs-skip-gate.py` writes `docs_only=false`, prints `docs-skip-gate: RUN docs_only=false event=<event> reason=non_doc_path`, and exits `0`.
3. WHEN any changed path is outside the allowlist (including `src/`, `tests/`, `tests/fixtures/verifier-v1/README.md`, `tests/terraform/fixtures/README.md`, `scripts/`, `.github/`, `.agents/`, `infra/`, `charts/`, `scenarios/`, `results/`, `expected.yaml`, `items/`, or a mixed diff containing both an allowlisted doc and a non-allowlisted file) THEN `scripts/docs-skip-gate.py` writes `docs_only=false`, prints `docs-skip-gate: RUN docs_only=false event=<event> reason=non_doc_path`, and exits `0`.
4. WHEN a diff renames a non-allowlisted file into an allowlisted doc THEN `--no-renames` exposes the deleted source path and produces `docs_only=false` (`reason=non_doc_path`, exit `0`); WHEN a diff entry has symlink mode `120000` or gitlink mode `160000` THEN `docs_only=false` (`reason=non_regular_file_mode`, exit `0`); WHEN a diff has 0 changed files THEN `docs_only=false` (`reason=empty_diff`, exit `0`).
5. WHEN `GITHUB_EVENT_NAME=merge_group` and `HEAD` (`GITHUB_SHA`) is a 2-parent merge commit `(p1, p2)` THEN `scripts/docs-skip-gate.py` classifies `git diff p1..HEAD` identically to R1-R4; WHEN `HEAD` does not have 2 parents THEN it writes nothing to `--github-output`, prints `docs-skip-gate: error: ...` to stderr, and exits `1`.
6. WHEN `GITHUB_EVENT_NAME=push` on `refs/heads/main` with non-forced, non-created, non-deleted `before..HEAD` where `before` is a distinct ancestor of `HEAD` THEN `scripts/docs-skip-gate.py` classifies `before..HEAD`; WHEN `before` is all zeros, `forced`/`created`/`deleted` is true, `ref != "refs/heads/main"`, `before == HEAD`, or `before` does not resolve / is not an ancestor of `HEAD` THEN it writes `docs_only=false`, prints `docs-skip-gate: RUN docs_only=false event=push reason=ambiguous_push`, and exits `0`.
7. WHEN `GITHUB_EVENT_NAME=workflow_dispatch` THEN `scripts/docs-skip-gate.py` writes `docs_only=false`, prints `docs-skip-gate: RUN docs_only=false event=workflow_dispatch reason=workflow_dispatch`, and exits `0`.
8. WHEN `GITHUB_EVENT_NAME` is unset or unsupported, `GITHUB_EVENT_PATH` is missing/malformed/incomplete, or `GITHUB_SHA`/`pull_request.head.sha` disagrees with `HEAD` THEN `scripts/docs-skip-gate.py` writes nothing to `--github-output`, prints `docs-skip-gate: error: ...` to stderr, and exits `2`; WHEN `git rev-parse`, `merge-base`, or `diff` fails on `pull_request` or `merge_group` THEN it writes nothing to `--github-output`, prints `docs-skip-gate: error: ...` to stderr, and exits `1`.
9. WHEN `.github/workflows/dotnet-verification.yml` runs THEN `scope-gate` gates `dotnet-tests`, `worker-images`, `build-file-gate`, `terraform-verification`, and the heavy steps of `dotnet-verification` and `lifecycle-verification` while preserving all existing workflow-contract assertions (`test_gate_route.py`, `test_mutation_gate_inputs.py`, `test_check_verifier_tests.py`, `test_codex_review_gate.py`, `test_tools_offline.py`, `check-offline.sh`), updating `infra/scripts/phase/tests/test_workflow.py` (`BASE_WORKFLOWS`) to the exact SHA-256 of the modified workflow, and updating `docs/engineering/dotnet-verification.md` "Hosted CI and completion".

## 5. Invariants and safety rules

- Trigger safety: `on:` in `.github/workflows/dotnet-verification.yml` is never changed (`AGENTS.md` hard safety rule 8; `infra/scripts/lifecycle/check-offline.sh` line 89).
- Review safety: `codex-review-gate` always runs on `pull_request` and `merge_group` and is unchanged (`scripts/tests/test_codex_review_gate.py` lines 1215-1234).
- Fail-closed default: `docs_only` becomes `true` only after event validation, commit/base resolution, non-empty `--raw --no-renames` diff parsing, regular-file mode verification, and full allowlist matching succeed. Any error exits non-zero without emitting `docs_only=true`, and downstream jobs skip heavy work only when `needs.scope-gate.result == 'success' && needs.scope-gate.outputs.docs_only == 'true'` (or `needs.scope-gate.outputs.docs_only != 'true'` with implicit `success()`).
- Required check reporting: `.NET verification` and `Lifecycle verification` always execute and report `success` on `docs_only=true` and `failure` if `scope-gate` fails (while avoiding turning a cancelled run into `failure` via `!cancelled()`).
- No `.gitattributes` / `diff.external` blinding: `git -c core.quotePath=false diff --raw --no-renames --no-ext-diff -z` bypasses external diff drivers and rename collapsing.
- Standard library only: `scripts/docs-skip-gate.py` and `scripts/tests/test_docs_skip_gate.py` use only Python 3 standard library modules.

## 6. Test map

All unit tests live in `scripts/tests/test_docs_skip_gate.py` (inheriting `unittest.TestCase`, using isolated temporary git repos and subprocess calls under `python3 -I`).

| Requirement | Test name | Input / setup | Literal expectation |
|---|---|---|---|
| R1 | `test_t1_pr_allowlisted_docs_skips` | `pull_request` modifying `AGENTS.md`, `CLAUDE.md`, `CONTEXT.md`, `README.md`, `docs/agents/factory.md`, `docs/blueprint.md` | exit `0`, stdout `docs-skip-gate: SKIP docs_only=true event=pull_request files=6`, `GITHUB_OUTPUT` has `docs_only=true` |
| R1 | `test_t2_pr_uses_origin_main_when_available` | `pull_request` with `base.ref=main`, `refs/remotes/origin/main` ahead of `base.sha` with a `.cs` commit merged into PR | exit `0`, stdout `docs-skip-gate: SKIP docs_only=true event=pull_request files=1`, `docs_only=true` |
| R2 | `test_t3_pr_rejects_non_md_in_docs_and_runtime_limits` | Separate subtests for `docs/operations/a01-runtime-limits.json`, `docs/operations/idle-observation-runtime-limits.json`, `docs/operations/probe-v2-runtime-limits.json`, `docs/operations/workflows/scenario.yml.txt`, `docs/operations/workflows/extra.md`, `docs/operations/evidence/make_results.py`, `docs/operations/factory-overview/diagram.svg`, `docs/foo.MD` | each subtest: exit `0`, stdout `docs-skip-gate: RUN docs_only=false event=pull_request reason=non_doc_path`, `docs_only=false` |
| R3 | `test_t4_pr_rejects_code_infra_results_dotdirs_and_mixed` | Separate subtests for `src/A.cs`, `tests/fixtures/verifier-v1/README.md`, `tests/terraform/fixtures/README.md`, `scripts/x.py`, `.github/workflows/dotnet-verification.yml`, `.agents/skills/x/SKILL.md`, `infra/ephemeral/main.tf`, `scenarios/A01/expected.yaml`, `results/A01/2026-10-25.md`, `items/785/plan.md`, and mixed `docs/blueprint.md` + `src/A.cs` | each subtest: exit `0`, stdout `docs-skip-gate: RUN docs_only=false event=pull_request reason=non_doc_path`, `docs_only=false` |
| R4 | `test_t5_pr_rename_from_code_to_doc_does_not_skip` | `pull_request` renaming `src/Foo.cs` -> `docs/foo.md` (`git mv`) | exit `0`, stdout `docs-skip-gate: RUN docs_only=false event=pull_request reason=non_doc_path`, `docs_only=false` |
| R4 | `test_t6_pr_symlink_in_docs_does_not_skip` | `pull_request` adding symlink (`120000`) at `docs/link.md` pointing to `../src/Foo.cs` | exit `0`, stdout `docs-skip-gate: RUN docs_only=false event=pull_request reason=non_regular_file_mode`, `docs_only=false` |
| R4 | `test_t7_empty_diff_does_not_skip` | `pull_request` with empty commit (`--allow-empty`) over `base` | exit `0`, stdout `docs-skip-gate: RUN docs_only=false event=pull_request reason=empty_diff`, `docs_only=false` |
| R5 | `test_t8_merge_group_docs_only_and_non_doc` | 2-parent merge commit at `HEAD` (`GITHUB_SHA`) for docs-only PR and for code PR | docs-only: exit `0`, `SKIP docs_only=true event=merge_group files=1`; code: exit `0`, `RUN docs_only=false event=merge_group reason=non_doc_path` |
| R5 | `test_t9_merge_group_non_two_parents_fails_closed` | Subtests with 1-parent commit and 3-parent octopus commit at `HEAD` | exit `1`, stderr starts with `docs-skip-gate: error: `, `GITHUB_OUTPUT` untouched (empty) |
| R6 | `test_t10_push_main_docs_only_and_code` | `push` with `ref=refs/heads/main`, `before` ancestor of `HEAD`, `forced=false` for docs-only and code | docs-only: exit `0`, `SKIP docs_only=true event=push files=1`; code: exit `0`, `RUN docs_only=false event=push reason=non_doc_path` |
| R6 | `test_t11_push_ambiguous_cases_do_not_skip` | Subtests: zero `before`, `forced=true`, `created=true`, `deleted=true`, `ref=refs/heads/other`, `before=HEAD`, non-ancestor `before`, unresolvable `before` | each subtest: exit `0`, stdout `docs-skip-gate: RUN docs_only=false event=push reason=ambiguous_push`, `docs_only=false` |
| R7 | `test_t12_workflow_dispatch_does_not_skip` | `GITHUB_EVENT_NAME=workflow_dispatch` | exit `0`, stdout `docs-skip-gate: RUN docs_only=false event=workflow_dispatch reason=workflow_dispatch`, `docs_only=false` |
| R8 | `test_t13_invalid_events_payloads_and_unresolvable_git_fail_closed` | Subtests: unset event, unknown event, missing `GITHUB_EVENT_PATH`, invalid JSON, missing `head.sha`, `HEAD` != `GITHUB_SHA`, unresolvable `base.sha`, orphan `base` (`no merge base`) | exit `2` for event/payload/HEAD-mismatch errors, exit `1` for git/merge-base errors, stderr `docs-skip-gate: error: ...`, `GITHUB_OUTPUT` untouched |
| R9 | `test_t14_workflow_contract_wiring` | Parses `.github/workflows/dotnet-verification.yml` and checks `scope-gate` job (`fetch-depth: 0`, `python3 -I scripts/docs-skip-gate.py`), `needs` and `if` on `dotnet-tests`, `worker-images`, `build-file-gate`, `terraform-verification`, `dotnet-verification`, `lifecycle-verification`, and untouched `on:` / `codex-review-gate` | all assertions pass |

## 7. Deployment assumptions

None. Every job and step runs on GitHub-hosted `ubuntu-24.04` without Azure credentials, containers, or deployed clusters. The `GITHUB_EVENT_PATH` webhook payload fields (`pull_request.head.sha`, `pull_request.base.sha`, `pull_request.base.ref`, `merge_group.head_sha`, `push.ref`, `push.before`, `push.after`, `push.forced`, `push.created`, `push.deleted`) and GitHub Actions `if:` implicit `success()` / `!cancelled()` / `needs.<job>.outputs` semantics are verified against official GitHub documentation (Sources 1-3) and are already used on `main` in `.github/workflows/dotnet-verification.yml`. Hosted execution on a docs-only pull request and merge queue run is verified in CI on the pull request before merge.

## 8. Acceptance commands

1. `python3 -I -m unittest discover -s scripts/tests -p test_docs_skip_gate.py -v` -> exits `0`, all 14 tests (`test_t1` through `test_t14`) pass.
2. `python3 -I -m unittest discover -s scripts/tests -p test_gate_route.py -v` -> exits `0`.
3. `python3 -I -m unittest discover -s scripts/tests -p test_mutation_gate_inputs.py -v` -> exits `0`.
4. `python3 -I -m unittest discover -s scripts/tests -p test_check_verifier_tests.py -v` -> exits `0`.
5. `python3 -m unittest discover -s scripts/tests -p test_check_dotnet_matrix.py -v` -> exits `0`.
6. `python3 -I -m unittest discover -s scripts/tests -p test_build_file_gate.py -v` -> exits `0`.
7. `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py' -v` (with PyYAML available or in hosted `Lifecycle verification`, verifying `test_phase_bridge.py` / `test_workflow.py` updated `BASE_WORKFLOWS` SHA-256 and `test_tools_offline.py`).
8. `npm run test:docs` and `npm run check:docs` -> `test:docs` exits `0`; `check:docs` reports zero warnings in files changed by this pull request.
9. Hosted CI on the pull request head and merge queue: `.NET verification`, `Lifecycle verification`, and `Codex review gate` all report `success` (note: this PR changes `.github/`, `scripts/`, `infra/`, and `docs/engineering/`, so `scope-gate` will classify it as `docs_only=false` and run the full verification suite; the first subsequent docs-only PR exercises the fast skip path end-to-end).

## 9. Sources

- `.github/workflows/dotnet-verification.yml` on `main` at `ee14296b5a7fa0087a0df9a85ebc861ab033cf96` (lines 1-371)
- `docs/agents/factory-implementation.md` "Ruleset" line 51 (required status checks: `.NET verification`, `Lifecycle verification`, `Codex review gate`)
- `docs/engineering/dotnet-verification.md` "Hosted CI and completion" (lines 173-189)
- `infra/scripts/lifecycle/check-offline.sh` (lines 72-127, `expected_triggers['dotnet-verification.yml']` at line 89; lines 173-183, `actionlint`)
- `infra/scripts/tests/test_tools_offline.py` (lines 154-197, `test_workflow_installer_*`)
- `infra/scripts/phase/tests/test_workflow.py` (lines 865-877, 1004-1007, `BASE_WORKFLOWS`)
- `scripts/tests/test_gate_route.py` (lines 253-404, `WorkflowContractTests` R1-R6 and M1-M10)
- `scripts/tests/test_mutation_gate_inputs.py` (lines 547-592, `WorkflowStepTests`)
- `scripts/tests/test_check_verifier_tests.py` (lines 84-94, 625-641, `test_t50_workflow_wiring`)
- `scripts/tests/test_codex_review_gate.py` (lines 1210-1235, `WorkflowContractTests`)
- `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` (`input_maps`, lines 515-614; `docs/operations/a01-runtime-limits.json` at line 574; `tests/fixtures/verifier-v1/**/*` at lines 556-557)
- `charts/parchwell/tests/test_chart.py` (line 14), `test_idle_observation_chart.py` (line 12), `test_probe_v2_chart.py` (line 13)
- `tests/Parchwell.LoadGen.Tests/Host/LoadGenBudgetTests.cs` (lines 29, 87, 106, 311) and `tests/Parchwell.Verifier.Tests/Window/ConsumedRecordBudgetTests.cs` (lines 146-148)
- Source 1: GitHub Docs, "Expressions - Status check functions" (implicit `success()` wrapping on `if:` conditionals and `always()`/`!cancelled()`)
- Source 2: GitHub Docs, "Webhook events and payloads" (`push` event `ref`, `before`, `after`, `forced`, `created`, `deleted`; `merge_group` event `head_sha`)
- Source 3: GitHub Docs, "Events that trigger workflows" (`pull_request`, `merge_group`, `push`, `workflow_dispatch`)

## 10. Plan-check questions

(a) Steps whose effort scales with a number unknown at planning time: none. `scripts/docs-skip-gate.py` iterates linearly once over the changed paths returned by `git diff --raw --no-renames -z` for one pull request/commit range, and the test suite is a fixed set of 14 test methods.
(b) Where stricter than a parent plan: not applicable; issue #785 has no parent plan.
(c) Tests or checks depending on code, data, or behaviour neither on `main` nor in this pull request: none for the offline unit tests (all 14 tests in `test_docs_skip_gate.py` run against temporary local git repositories using Python stdlib). Hosted GitHub Actions runtime execution of `scope-gate` depends on GitHub Actions' `GITHUB_EVENT_PATH` payloads and `needs.<job>.outputs` evaluation, which are covered in Section 7 and Section 8 item 9.
(d) Routes the plan depends on on `main` (`ee14296b5a7fa0087a0df9a85ebc861ab033cf96`):
- `infra/scripts/lifecycle/check-offline.sh` lines 72-120, 173-183 (`expected_triggers['dotnet-verification.yml']` at line 89, `check_queue` at lines 52-69, PR Azure-identity ban at lines 113-120, `actionlint` at lines 173-183): accepts the planned change because `on:` triggers, absence of `queue`, and absence of `id-token: write`/`azure/login@` are preserved, and `scope-gate` and step conditions are valid GitHub Actions syntax.
- `infra/scripts/tests/test_tools_offline.py` lines 154-197: accepts the planned change because `Install and verify pinned offline tools` in `lifecycle-verification` and `terraform-verification` retains its exact `name` and `run` script.
- `infra/scripts/phase/tests/test_workflow.py` lines 865-877, 1004-1007 (`test_mirror_and_all_preexisting_workflows_unchanged`): would reject an unpinned change to `.github/workflows/dotnet-verification.yml`; this plan includes updating `BASE_WORKFLOWS['.github/workflows/dotnet-verification.yml']` to the new SHA-256 and verifying it passes.
- `scripts/tests/test_codex_review_gate.py` lines 1210-1235: accepts the planned change because `workflow[True]` (`on:`) and `workflow["jobs"]["codex-review-gate"]` stay unchanged.
- `scripts/tests/test_gate_route.py` lines 253-404 (R1-R6 and M1-M10): accepts the planned change because `scope-gate` has no `gate-route.py` step, `build-file-gate` steps are untouched, and `dotnet-verification` keeps `timeout-minutes: 20`, `permissions`, `Check out repository` -> `Reject weakened mutation gate inputs` -> `Check verifier tests against main` -> `Download verification reports` -> `Check every test project passed` (exact `AGGREGATE_RUN` line), and `Test the gate routing` immediately after `Test the mutation gate input check`.
- `scripts/tests/test_mutation_gate_inputs.py` lines 547-592 (`test_t17_step_text_and_placement`): accepts the planned change because `Reject weakened mutation gate inputs` and `Test the mutation gate input check` remain verbatim and in place.
- `scripts/tests/test_check_verifier_tests.py` lines 84-94, 625-641 (`test_t50_workflow_wiring`): accepts the planned change because `WORKFLOW_BLOCK`, `TEST_STEP`, and relative step ordering before `Test the aggregate checker` remain unchanged.
- `scripts/check-dotnet-matrix.py` lines 179-206: accepts the planned change because on `docs_only == 'true'` `Check every test project passed` is skipped, on `docs_only == 'false'` all matrix and smoke jobs run and upload their artifacts, and on `scope-gate` failure `Check every test project passed` runs and fails closed.
- `.github/workflows/docs-advisory.yml` lines 1-23 and `scripts/check-docs.mjs`: accepts the planned change (`npm run test:docs` and `npm run check:docs` check `.md` files independently on `pull_request`).

## 11. Open questions for Hari

None.

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" if implementing the plan requires changing any external contract, requirement, allowlist entry, workflow trigger, `codex-review-gate` job, or scope path outside Section 2.
