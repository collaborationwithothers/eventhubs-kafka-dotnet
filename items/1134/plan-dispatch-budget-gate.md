# Dispatch budget gate and intermediate thumbs-up retirement contract-grade plan

This plan delivers issue #1134 across four ordered pull requests under the set name `dispatch-budget-gate`. It adds a protected pre-environment gate script that verifies `main`-only execution, issue authorization, rehearsal prerequisites, and remaining run budget from GitHub records before any job enters `parchwell-scenarios` or acquires Azure OIDC credentials or secrets. Once all 17 manual-dispatch `parchwell-scenarios` workflows enforce that gate and offline checks guard it repository-wide, the final pull request retires mid-item thumbs-up stops and deferred-work reservations on preparation plans and updates ADR-023 and the wait-timer runbook with the already-completed wait-timer evidence.

- **Issue:** #1134
- **Plan set short name:** `dispatch-budget-gate`
- **Revision:** R2 (addresses all four blocking findings from [Plan check R1](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1134#issuecomment-8235577583))
- **Base commit (`main`):** `902fa3eb5e2eb94b18f55feeb0bb46db940c1989`
- **Ordered pull requests (Split by scope):**
  1. `dispatch-budget-gate-script` -- Pre-environment gate script `scripts/dispatch-budget-gate.py`, unit tests, CI test step, and operational contract doc.
  2. `scenario-and-ephemeral-workflows` -- Wire the pre-environment `authorize` job and per-job OIDC permissions into `scenario.yml` and the 10 ephemeral smoke/trial workflows, with offline test and contract updates.
  3. `extract-workflows-and-guard` -- Wire the pre-environment `authorize` job into the 6 archive/extract/recount workflows and add the repository-wide `parchwell-scenarios` pre-environment gate invariant to `infra/scripts/lifecycle/check-offline.sh`.
  4. `governance-and-adr-023` -- Narrow reserved item 4 and thumbs-up requirements for non-dispatching preparation plans, add `Dispatch budget:` to the item plan template, update startup read budgets, and record the completed wait-timer test and live `parchwell-scenarios` settings in ADR-023 and `docs/operations/wait-timer-test.md`.

---

## 1. Goal and authority

### Quoted issue #1134 `Outcome`

> Mentioning a future Azure run as deferred work in a preparation plan neither reserves that plan to Hari nor requires a thumbs-up reaction. Hari's initial `ready-for-agent` approval on a scenario issue authorizes the bounded standard run budget stated in the approved item plan without mid-item thumbs-up reactions, and a technical pre-environment check in every Azure-reaching scenario or smoke dispatch verifies that authorization, rehearsal prerequisites, and remaining run budget before any job enters the Azure OIDC environment. Manual environment reviewer clicks on scenario runs are retired if the job-spacing wait-timer check passes, while any retry after failure, cap increase, or unbudgeted Azure run fails closed before Azure login unless confirmed by Hari's explicit thumbs-up decision.

### Quoted issue #1134 `Acceptance criteria`

> - [ ] A preparation plan that neither authorizes an immediate Azure workflow dispatch nor raises an existing run budget is eligible for control-session approval and Standing Approval without a thumbs-up reaction, even when its deferred-work tracking mentions a later scenario run.
> - [ ] Every manual-dispatch Azure scenario or smoke run executes a technical check before acquiring Azure environment secrets or OIDC tokens, verifying from GitHub records that Hari authorized the scenario's issue and that prior dispatches have not exhausted the approved run budget.
> - [ ] Any dispatch exceeding the approved run budget (including a retry after a failed run or an unbudgeted diagnostic run) fails closed before Azure login unless a trusted decision comment carries Hari's valid post-edit thumbs-up reaction for the extra run count.
> - [ ] The job-spacing wait-timer test is executed and recorded; if its decision rule passes, environment wait-timer protection replaces per-job human environment reviewer approvals on `main`-only scenario runs.
> - [ ] No Azure-reaching job can acquire OIDC tokens or secrets from any ref other than `main` or bypass rehearsal and single-ephemeral-environment concurrency guards.

### Authority list (creation order)

1. Issue #1134 `ready-for-agent` label event `41296445115` by `haripraghash` (`2026-12-30T21:21:39Z`).
2. Issue #1134 body authored by `haripraghash-bot` (`MEMBER`, trusted; `updated_at` `2026-12-30T21:21:49Z`). Only `Outcome` and `Acceptance criteria` bind under `docs/agents/factory.md` "Item lifecycle" step 3.
3. Issue #1134 comment `8235050501` by `haripraghash` (`2026-12-30T21:21:49Z`): `Tool: Antigravity`.
4. `python3 scripts/decision-log.py --issue 1134` exited 0 on `2026-12-30`: no decision or approval comments.

### Live-fact disposition for Acceptance Criterion 4

Live GitHub REST reads on `2026-12-30` (listed in Section 7) establish that Acceptance Criterion 4's operational test and environment change already completed under issue #618:

- `wait-timer-test.yml` ran once on `main` (`3a69de5db66e914a45767a73a8a2fb3b3c24dad2`) as run `46177492258` on `2026-11-28T18:44:39Z` (conclusion `success`).
- Issue #618 comment `7244115952` (`2026-11-28T18:52:16Z`) recorded `first_wait = 65` s, `gap = 67` s, and classification `the timer spaces dependent jobs`.
- Issue #618 decisions `7244404713` and `7244620763` recorded Hari setting a 20-minute wait timer, removing required reviewers, and keeping the `main`-only deployment branch policy on `parchwell-scenarios`.
- Live reads of `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/environments` and `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/environments/parchwell-scenarios/deployment-branch-policies` on `2026-12-30` confirm `parchwell-scenarios` (id `25035057681`) currently has protection rules `branch_policy` (id `69732759`, branch `main` policy id `68660627`) and `wait_timer: 20` (id `74387444`), and no `required_reviewers` rule.

Therefore, no new `wait-timer-test.yml` dispatch or manual environment edit is needed. PR 4 updates `docs/adr/ADR-023.md` and `docs/operations/wait-timer-test.md` to record these verified facts in place of the outdated pre-test text.

---

## 2. Scope and size estimates

Every pull request touches Hari-only protected paths (`H2` under `docs/agents/factory-merge-autonomy.md` "Merge autonomy": `/scripts/`, `/.*/`, `/docs/agents/`, `/docs/engineering/`, `/docs/adr/`), so every pull request waits for Hari's approval under `docs/agents/merge-procedure.md` "Merge rule".

### PR 1: `dispatch-budget-gate-script`

- **Files allowed to change or create:**
  - `scripts/dispatch-budget-gate.py` (new)
  - `scripts/tests/test_dispatch_budget_gate.py` (new)
  - `docs/operations/dispatch-budget-gate.md` (new)
  - `docs/adr/review-map.md` (add rows mapping `scripts/dispatch-budget-gate.py`, `scripts/tests/test_dispatch_budget_gate.py`, and `docs/operations/dispatch-budget-gate.md` to ADR `023`)
  - `.github/workflows/dotnet-verification.yml` (add one unconditional step named `Test the dispatch budget gate` in job `dotnet-verification` immediately after `Test the agent model guard` at line 341 and before `Install pinned offline tools` at line 342, running `python3 -I -m unittest discover -s scripts/tests -p test_dispatch_budget_gate.py -v`)
  - `infra/scripts/phase/tests/test_workflow.py` (update the `BASE_WORKFLOWS` SHA-256 entry for `.github/workflows/dotnet-verification.yml` and its header comment under the standing fixture rule)
- **Size estimate (estimate, basis: comparable Python gate scripts `scripts/codex-review-gate.py` and `scripts/decision-log.py`, 2026-12-30):** 6 files, roughly 900 to 1,260 lines added/changed.

### PR 2: `scenario-and-ephemeral-workflows`

- **Files allowed to change:**
  - `.github/workflows/scenario.yml`
  - `.github/workflows/archive-smoke.yml`
  - `.github/workflows/b10-abrupt-trial.yml`
  - `.github/workflows/c06-static-smoke.yml`
  - `.github/workflows/c14-fencing-smoke.yml`
  - `.github/workflows/c18-stop-smoke.yml`
  - `.github/workflows/cluster-smoke.yml`
  - `.github/workflows/k02-cpu-smoke.yml`
  - `.github/workflows/k03-heap-cluster-trial.yml`
  - `.github/workflows/k03-memory-smoke.yml`
  - `.github/workflows/k03-producer-smoke.yml`
  - `infra/scripts/lifecycle/check-offline.sh` (update `expected_triggers` for the modified workflows and add `'scenario.yml'` to `required` in `check_queue`)
  - `infra/scripts/phase/tests/test_workflow.py` (update workflow assertions, `without_dispatch_budget_gate`, and `BASE_WORKFLOWS` hashes for `cluster-smoke.yml` and `scenario.yml`)
  - `infra/scripts/tests/test_archive_smoke_workflow.py`
  - `infra/scripts/tests/test_c06_static_smoke_workflow.py`
  - `infra/scripts/tests/test_c14_fencing_smoke_workflow.py`
  - `infra/scripts/tests/test_c18_stop_smoke_workflow.py`
  - `infra/scripts/tests/test_k02_cpu_smoke_workflow.py`
  - `infra/scripts/tests/test_k03_heap_cluster_trial_workflow.py`
  - `infra/scripts/tests/test_k03_memory_smoke_workflow.py`
  - `infra/scripts/tests/test_k03_producer_smoke_workflow.py`
  - `infra/scripts/tests/test_c18_attribution_extract.py` (update `test_guard_and_session_steps_match_scenario_workflow` under the standing fixture rule to select job `probe` explicitly on `scenario.yml` instead of `next(iter(document['jobs'].values()))`)
  - `infra/scripts/tests/test_judge_recount.py` (update `test_guard_and_session_steps_match_scenario_workflow` under the standing fixture rule to select job `probe` explicitly on `scenario.yml` instead of `next(iter(document['jobs'].values()))`)
  - `infra/scripts/tests/test_tools_offline.py` (add `test_scenario_missing_concurrency_fails_check_queue` covering `scenario.yml` required concurrency in `check_queue`)
  - `tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowAuthenticationContractTests.cs` (update the two `scenario.yml` job `if:` assertions on lines 87 to 88 to include the `authorize` guard prefix)
- **Size estimate (estimate, basis: 11 workflow files adding ~38 lines each plus 14 existing test/checker files, 2026-12-30):** 25 files, roughly 680 to 940 lines changed.

### PR 3: `extract-workflows-and-guard`

- **Files allowed to change:**
  - `.github/workflows/c05-throttle-extract.yml`
  - `.github/workflows/c18-attribution-extract.yml`
  - `.github/workflows/h02-client-lag.yml`
  - `.github/workflows/h02-lag-log.yml`
  - `.github/workflows/judge-recount.yml`
  - `.github/workflows/published-inputs-smoke.yml`
  - `infra/scripts/lifecycle/check-offline.sh` (add `check_scenario_dispatch_gate` enforcing the pre-environment `authorize` contract across every workflow using `environment: parchwell-scenarios`)
  - `infra/scripts/tests/test_c05_throttle_extract.py`
  - `infra/scripts/tests/test_c18_attribution_extract.py`
  - `infra/scripts/tests/test_h02_client_lag.py`
  - `infra/scripts/tests/test_h02_lag_log.py`
  - `infra/scripts/tests/test_judge_recount.py`
  - `infra/scripts/tests/test_published_inputs_smoke.py`
  - `infra/scripts/tests/test_tools_offline.py` (add unit tests for `check_scenario_dispatch_gate` and update the two minimal synthetic `parchwell-scenarios` fixtures on lines 138 to 143 under the standing fixture rule)
- **Size estimate (estimate, basis: 6 extract workflows adding ~35 lines each plus `check-offline.sh` guard and 7 test files, 2026-12-30):** 14 files, roughly 450 to 650 lines changed.

### PR 4: `governance-and-adr-023`

- **Files allowed to change:**
  - `docs/agents/factory.md` (narrow `Confirmation: thumbs-up required` items (a), (b), (c) in "Item lifecycle" step 3)
  - `docs/agents/factory-control.md` (narrow reserved item 4 in "Plan approval"; update "Scenario workflow dispatch" items 1 and 2)
  - `docs/agents/factory-planning.md` (add `Dispatch budget:` to "Plan template" with its syntax contract)
  - `.agents/skills/control-session/SKILL.md` (update the "Act or ask" dispatch sentence to reference the approved dispatch budget and confirmed extra-run decision)
  - `docs/engineering/startup-budgets.md` (set the 15 cell budgets to the exact values reported by `python3 -I scripts/startup-bytes.py measure --rev HEAD`)
  - `docs/adr/ADR-023.md` (update Decision, Rehearsal/Dispatch budget gate, and Consequences with the completed wait-timer test, live `parchwell-scenarios` state, and technical pre-environment gate, keeping the phrase `the environment admits only \`main\`` intact for `docs/adr/review-map.md`)
  - `docs/adr/review-map.md` (update row `023`'s blob SHA to the new `git hash-object docs/adr/ADR-023.md` value so `scripts/tests/test_review_reading.py` passes)
  - `docs/operations/wait-timer-test.md` (add a recorded-result section citing run `46177492258`, issue #618 comments `7244115952`, `7244404713`, `7244620763`, and live `parchwell-scenarios` protection rules)
- **Size estimate (estimate, basis: targeted paragraph updates in 8 Markdown files, 2026-12-30):** 8 files, roughly 105 to 165 lines changed.

### Paths that must not change

- `AGENTS.md` (already 14,083 of 14,085 bytes; hard safety rule 8 already delegates to `docs/agents/factory-control.md` "Scenario workflow dispatch").
- `infra/persistent/`, `infra/ephemeral/`, `infra/cluster/`, `charts/`.
- `src/`, `scenarios/`, `results/`.
- `.github/workflows/sweeper.yml`, `.github/workflows/scenario-rehearsal.yml`, `.github/workflows/wait-timer-test.yml`, `.github/workflows/docs-advisory.yml`, `.github/workflows/verifier-c5-*.yml`, `.github/workflows/b10-offline-image.yml`, `.github/workflows/cleanup-wip-branches.yml`, `.github/workflows/k03-heap-trial.yml`.
- `scripts/azure-trigger-gate.py`, `scripts/codex-review-gate.py`, `scripts/decision-log.py`, `scripts/gate-route.py`, `scripts/startup-bytes.py`, `scripts/docs-skip-gate.py`, `scripts/repository.json`.

---

## 3. External contracts

### 3.1 Budget declaration grammar (GitHub issue comments)

Budget lines are parsed only outside Markdown fenced code blocks (lines whose stripped text begins with three or more backticks ```` ``` ```` or three or more tildes `~~~` toggle fence state when matching the opening fence character and length). Each budget line stands on its own line (leading/trailing horizontal whitespace stripped):

1. **Standard budget line (in a pre-approval item plan comment):**
   - No Azure workflow dispatches in the item plan:
     `Dispatch budget: none` (contributes `0` standard runs; disallowed alongside any other `Dispatch budget:` line in the same comment)
   - Non-`scenario.yml` workflow:
     `Dispatch budget: workflow=<workflow> runs=<N>`
   - `scenario.yml`, non-batch scenario:
     `Dispatch budget: workflow=scenario.yml scenario=<scenario> runs=<N>`
   - `scenario.yml`, batch scenario (`probe-batch`, `probe-batch-2`, `probe-batch-3`, `idle-observation`, `ledger-batch`):
     `Dispatch budget: workflow=scenario.yml scenario=<scenario> run_kind=<smoke|batch> runs=<N>`
2. **Extra-run budget line (in a `## Decision` or `## Approval` comment with Hari's valid post-edit thumbs-up):**
   - Same exact `workflow=...` key-value forms as above, with prefix `Dispatch extra budget:` instead of `Dispatch budget:` (`Dispatch extra budget: none` is not valid and fails closed as `malformed_budget_line`).

Field constraints:
- `<workflow>` matches `^[a-z0-9][a-z0-9._-]*\.yml$`.
- `<scenario>` matches `^[A-Za-z0-9][A-Za-z0-9-]*$`.
- `<run_kind>` is `smoke` or `batch`; required iff `<workflow> == "scenario.yml"` and `<scenario> in BATCH_SCENARIOS`, forbidden otherwise.
- `<N>` matches `^[1-9][0-9]*$` (strictly positive integer; zero, negative, leading zeros, or non-numeric values are rejected).
- Tokens are separated by single ASCII spaces in exact order (`workflow=...`, optional `scenario=...`, optional `run_kind=...`, `runs=...`), or the exact literal `none` for `Dispatch budget:` only. Any other syntax on a `Dispatch budget:` line inside an inspected item-plan comment, or on a `Dispatch extra budget:` line inside an inspected `## Decision` / `## Approval` comment, fails closed as `malformed_budget_line`.

### 3.2 `scripts/dispatch-budget-gate.py` CLI, environment, API, and outputs

- **Invocation:**
  `python3 -I scripts/dispatch-budget-gate.py --workflow <file.yml> --issue-number <N> [--scenario <S>] [--run-kind <smoke|batch>] [--github-output <path>] [--step-summary <path>] [--offline <dir>]`
- **Dependencies:** Python 3.12 standard library only (plus loading `scripts/repository.json` via `scripts/repository-settings.py`, matching `scripts/decision-log.py` line 15). No network call in `--offline` mode.
- **Required environment variables:**
  - `GITHUB_REPOSITORY`: must equal `repository` from `scripts/repository.json` (`collaborationwithothers/eventhubs-kafka-dotnet`).
  - `GITHUB_REF`: must equal `refs/heads/main`.
  - `GITHUB_EVENT_NAME`: must equal `workflow_dispatch`.
  - `GITHUB_SHA`: must match `^[0-9a-f]{40}$`.
  - `GITHUB_RUN_ID`: must match `^[1-9][0-9]*$`.
  - `GITHUB_RUN_ATTEMPT`: must match `^[1-9][0-9]*$`.
  - `GITHUB_WORKFLOW_REF`: must equal `<repository>/.github/workflows/<workflow>@refs/heads/main`.
  - `GITHUB_TOKEN`: must be non-empty when `--offline` is not set.
- **Protected static tables inside `scripts/dispatch-budget-gate.py`:**
  - `BATCH_SCENARIOS = frozenset(("probe-batch", "probe-batch-2", "probe-batch-3", "idle-observation", "ledger-batch"))`
  - `REHEARSAL_GATED = ("C01", "C03", "C10", "C04", "C02", "C07", "C14", "K02", "K03", "K03-producer", "K04", "K03-heap-limit", "C09", "H02")` (must match `infra/scripts/phase/phase.py` `REHEARSAL_GATED`, enforced by unit test)
  - `REHEARSAL_WORKFLOW_SCENARIOS = {"c14-fencing-smoke.yml": "C14", "k02-cpu-smoke.yml": "K02", "k03-memory-smoke.yml": "K03", "k03-producer-smoke.yml": "K03-producer", "k03-heap-cluster-trial.yml": "K03-heap-limit"}`
  - `REHEARSAL_WORKFLOW_PATH = ".github/workflows/scenario-rehearsal.yml"`
  - `AUTHORIZE_JOB_NAME = "Authorize dispatch"`
  - `CONFIRMATION_MARKER = "Confirmation: thumbs-up required"`
  - `TRUSTED_ASSOCIATIONS = frozenset(("OWNER", "MEMBER", "COLLABORATOR"))`
- **Bounded API limits (fail closed on breach):**
  - `PAGE_SIZE = 100`, `MAX_ISSUE_PAGES = 20`, `MAX_RUN_PAGES = 10`, `MAX_JOB_CHECKS = 50`, `MAX_REHEARSAL_PAGES = 5`, `MAX_PARENTS = 20`, `MAX_RESPONSE_BYTES = 4 * 1024 * 1024`, `REQUEST_TIMEOUT_SECONDS = 30`, `TOTAL_DEADLINE_SECONDS = 120`, HTTP redirects disabled (`NoRedirect`).
- **GitHub REST endpoints read:**
  - `GET /repos/{repo}/issues/{N}`
  - `GET /repos/{repo}/issues/{N}/events?per_page=100&page={P}`
  - `GET /repos/{repo}/issues/{N}/comments?per_page=100&page={P}`
  - `GET /repos/{repo}/issues/comments/{comment_id}/reactions?per_page=100&page={P}`
  - `GET /repos/{repo}/actions/workflows/{workflow}/runs?branch=main&per_page=100&page={P}`
  - `GET /repos/{repo}/actions/runs/{run_id}/attempts/{attempt}/jobs?per_page=100&page={P}`
  - `GET /repos/{repo}/actions/workflows/scenario-rehearsal.yml/runs?head_sha={sha}&per_page=100&page={P}` (when rehearsal applies)
- **Exit codes:**
  - `0`: PASS (all enforced checks succeeded).
  - `1`: FAIL (authorization refused, budget exhausted, rehearsal missing, malformed budget line, API/network/parse error, or cap breach).
  - `2`: Usage error (invalid CLI arguments).
- **Outputs:**
  - On PASS (`exit 0`):
    - stdout: `dispatch_budget_gate=pass workflow=<w> issue=<N> target=<key> standard=<S> extra=<E> used=<U> attempt=<A> rehearsal=<pass:<id>|not_applicable>`
    - `--github-output` (if provided): appends five lines:
      `authorized=true`, `authorized_attempt=<A>`, `budget_allowed=<S+E>`, `budget_used=<U+1>`, `issue_number=<N>`.
    - `--step-summary` (if provided): appends the single stdout line.
  - On FAIL (`exit 1`):
    - stdout: `dispatch_budget_gate=fail reason=<code> workflow=<w> issue=<N>` (with optional safe numeric fields `allowed=<B> used=<U>` when budget-related; never prints token or untrusted comment text).
    - `--github-output`: untouched (never writes `authorized` or `authorized_attempt`).
    - `--step-summary` (if provided): appends the single stdout line.
- **Exact failure codes (`reason=<code>`):**
  `invalid_environment`, `non_main_ref`, `invalid_event`, `workflow_ref_mismatch`, `invalid_issue_number`, `invalid_target`, `issue_not_open`, `invalid_parent_items`, `nested_parent_not_supported`, `parent_not_open`, `parent_not_authorized`, `ambiguous_parent_budget`, `malformed_budget_line`, `duplicate_budget_entry`, `item_plan_edited_after_approval`, `no_approved_budget`, `budget_exhausted`, `rehearsal_missing`, `api_unavailable`, `invalid_api_response`, `pagination_limit_exceeded`, `run_inspection_cap_exceeded`.

### 3.3 Enforced checks (numbered list)

#### A. Enforced checks in `scripts/dispatch-budget-gate.py`

1. **CLI and target check:** `--workflow` matches `^[a-z0-9][a-z0-9._-]*\.yml$`; `--issue-number` matches `^[1-9][0-9]*$`; for `scenario.yml`, `--scenario` is required (`^[A-Za-z0-9][A-Za-z0-9-]*$`), and `--run-kind` (`smoke` or `batch`) is required when `--scenario in BATCH_SCENARIOS` and accepted (validated as `smoke` or `batch`, omitted from the target key) when `--scenario not in BATCH_SCENARIOS`; for non-`scenario.yml`, `--scenario` and `--run-kind` are omitted.
2. **Runtime environment and `main`-ref check:** `GITHUB_REPOSITORY` equals `scripts/repository.json`'s `repository`; `GITHUB_REF == "refs/heads/main"`; `GITHUB_EVENT_NAME == "workflow_dispatch"`; `GITHUB_SHA` is 40 lowercase hex; `GITHUB_RUN_ID` and `GITHUB_RUN_ATTEMPT` are positive integers; `GITHUB_WORKFLOW_REF == f"{repository}/.github/workflows/{workflow}@refs/heads/main"`; `GITHUB_TOKEN` is non-empty (unless `--offline`).
3. **Open issue check:** `GET /issues/{N}` returns an issue (not a pull request: `"pull_request"` key absent) with `state == "open"`.
4. **Parent resolution check:** Scan non-fenced lines of issue `#N`'s body for `^Parent items:\s*(.+)$`. More than one matching line fails (`invalid_parent_items`). If present, parse comma/space-separated `#<positive-int>` IDs (1 to `MAX_PARENTS`, no duplicates, no self-reference). Each listed parent issue must exist, not be a pull request, have `state == "open"` (`parent_not_open`), carry no `Parent items:` line of its own (`nested_parent_not_supported`), and have an active `ready-for-agent` approval by `owner_login` (`parent_not_authorized`).
5. **Active `ready-for-agent` approval check:** For an issue `#I`, walk all `labeled`/`unlabeled` events in chronological order (`(created_at, id)`): a `labeled` event for `ready-for-agent` with `actor.login.lower() == owner_login` sets `approved_at = created_at`; an `unlabeled` event for `ready-for-agent` by any actor clears `approved_at = None`; a `labeled` event by any other actor is ignored. Active approval holds iff `approved_at is not None` and `"ready-for-agent"` is present in `#I`'s current `labels`.
6. **Standard budget extraction and tamper check:**
   - Only comments with `author_association in TRUSTED_ASSOCIATIONS` and `user.login.lower() in (owner_login, agent_login)` are inspected.
   - `Dispatch budget:` lines are parsed and syntax-checked ONLY in trusted comments whose first non-empty line does NOT start with `## Decision`, `## Approval`, `## Plan check`, or `## Control action`; `Dispatch budget:` lines in those four comment classes are ignored (neither granting standard budget nor raising `malformed_budget_line`). Conversely, `Dispatch extra budget:` lines outside `## Decision` / `## Approval` comments are ignored.
   - For a standalone issue (no `Parent items:`): if active `ready-for-agent` holds at `T_approved`, find all inspected item-plan comments carrying at least one `Dispatch budget:` line, ordered by `(created_at, id)`. If any inspected item-plan comment carries a syntactically invalid `Dispatch budget:` line, or mixes `Dispatch budget: none` with another `Dispatch budget:` line in the same comment, fail (`malformed_budget_line`). If the newest such comment has `updated_at > T_approved`, fail (`item_plan_edited_after_approval`). Otherwise take that newest comment (with `updated_at <= T_approved`). If it lists the same target twice, fail (`duplicate_budget_entry`). If it declares `Dispatch budget: none`, `standard_budget = 0` and `standard_window = None` (allowing later confirmed `Dispatch extra budget:` decisions to authorize runs). Otherwise extract `standard_budget` for this target (0 if this target is not listed) and set `standard_window = T_approved` when `standard_budget > 0`.
   - For a child issue (with `Parent items:`): apply the same extraction to each listed parent using that parent's `T_approved`. If more than one parent declares a `Dispatch budget:` for this target, fail (`ambiguous_parent_budget`). Otherwise take the single matching parent's `standard_budget` and `standard_window = parent_T_approved` (or 0 if none lists this target).
7. **Extra-run budget extraction and thumbs-up confirmation check:**
   - Scan all trusted comments on issue `#N` (never on parent issues) whose first non-empty line starts with `## Decision` or `## Approval` and that contain at least one `Dispatch extra budget:` line. If any such comment carries a syntactically invalid `Dispatch extra budget:` line (including `Dispatch extra budget: none`), fail (`malformed_budget_line`).
   - Reject duplicate entries for the same target within one comment (`duplicate_budget_entry`).
   - A comment's `Dispatch extra budget:` entries count toward `extra_budget` iff BOTH hold:
     (a) the comment contains `Confirmation: thumbs-up required` on its own stripped line, AND
     (b) `GET /issues/comments/{comment_id}/reactions` contains at least one reaction with `content == "+1"`, `user.login.lower() == owner_login`, and `reaction.created_at >= comment.updated_at` (ISO-8601 UTC string comparison, matching `scripts/decision-log.py` line 139).
   - Comments lacking (a) or (b) contribute 0 extra runs (unconfirmed; never counted).
   - Sum matching confirmed extra runs into `extra_budget`; record `extra_window = min(comment.created_at)` across contributing confirmed comments.
8. **Non-zero budget check:** `total_budget = standard_budget + extra_budget`. If `total_budget == 0`, fail (`no_approved_budget`). Let `T_window = min` of non-None values among `(standard_window, extra_window)`.
9. **Rehearsal prerequisite check:** Determine `rehearsal_target`:
   - If `workflow == "scenario.yml"` and `scenario in REHEARSAL_GATED`: `rehearsal_target = scenario`.
   - Else if `workflow in REHEARSAL_WORKFLOW_SCENARIOS`: `rehearsal_target = REHEARSAL_WORKFLOW_SCENARIOS[workflow]`.
   - Else: `rehearsal_target = None` (`not_applicable`).
   When `rehearsal_target is not None`, paginate `GET /actions/workflows/scenario-rehearsal.yml/runs?head_sha={GITHUB_SHA}&per_page=100&page={P}` up to `MAX_REHEARSAL_PAGES` and require at least one run with `head_sha == GITHUB_SHA`, `head_branch == "main"`, `path == REHEARSAL_WORKFLOW_PATH`, `conclusion == "success"`, `display_title == f"Rehearsal {rehearsal_target}"`, and `type(id) is int`. Fail (`rehearsal_missing`) otherwise.
10. **Consumed-run counting and budget enforcement check:**
    - Paginate `GET /actions/workflows/{workflow}/runs?branch=main&per_page=100&page={P}` up to `MAX_RUN_PAGES`.
    - For each run with `head_branch == "main"`, `path == f".github/workflows/{workflow}"`, `created_at >= T_window`, and `id < current_run_id`:
      - For `scenario.yml`: parse `display_title` against `^Scenario ([A-Za-z0-9-]+) \((smoke|batch)\) issue #([1-9][0-9]*)$`. Skip the run ONLY when it matches and provably targets a different scenario (or, for `scenario in BATCH_SCENARIOS`, a different `run_kind`). Any unparseable title created at/after `T_window` counts (fail closed).
      - For each attempt `a` in `1 .. run.run_attempt`, inspect `GET /actions/runs/{run.id}/attempts/{a}/jobs` (counting against `MAX_JOB_CHECKS`). Classify attempt `a` as gate-rejected (0 consumed) ONLY when all jobs pages were read, exactly one job has `name == AUTHORIZE_JOB_NAME` with `status == "completed"` and `conclusion in ("failure", "cancelled")`, and every other job in that attempt has `status == "completed"` and `conclusion == "skipped"`. Otherwise add 1 to `used`.
    - For `current_run_id` itself, for each prior attempt `a` in `1 .. current_run_attempt - 1`, inspect its jobs under the same rule and add 1 to `used` for each non-gate-rejected prior attempt.
    - Require `used + 1 <= total_budget`; otherwise fail (`budget_exhausted`).
11. **Fail-closed transport and schema check:** Any network error, HTTP status != 200, redirect, timeout, response > `MAX_RESPONSE_BYTES`, invalid JSON, unexpected field type, pagination cap breach (`pagination_limit_exceeded`), or job-check cap breach (`run_inspection_cap_exceeded`) fails with exit 1.

#### B. Workflow pre-environment contract (all 17 `parchwell-scenarios` workflows, enforced by `infra/scripts/lifecycle/check-offline.sh` in PR 3)

Every workflow in `.github/workflows/*.yml` that contains any job with `environment: parchwell-scenarios` (string or mapping `{name: parchwell-scenarios}`) must satisfy all of:

12. Trigger is `workflow_dispatch`-only, with input `issue_number` (`type: string`, `required: true`, description naming the authorizing GitHub issue number).
13. Top-level `run-name` is a non-empty string containing `issue #${{ inputs.issue_number }}` (for `scenario.yml`: `"Scenario ${{ inputs.scenario }} (${{ inputs.run_kind }}) issue #${{ inputs.issue_number }}"`).
14. Top-level `permissions` is `{contents: read}` (never grants `id-token: write` or `write-all`).
15. Contains job `authorize` with:
    - `name: Authorize dispatch`
    - `runs-on: ubuntu-24.04`
    - `timeout-minutes: 5`
    - no `environment` key
    - `permissions: {contents: read, actions: read, issues: read}` (never `id-token: write`)
    - `outputs: {authorized_attempt: ${{ steps.budget.outputs.authorized_attempt }}}`
    - no `secrets.` reference anywhere inside the `authorize` job
    - steps: (1) `checkout` pinned to `actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1` with `ref: ${{ github.sha }}` and `persist-credentials: false`, and (2) `budget` step passing `GITHUB_TOKEN: ${{ github.token }}` and running `python3 -I scripts/dispatch-budget-gate.py --workflow <this-file-name> --issue-number "$ISSUE_NUMBER" ... --github-output "$GITHUB_OUTPUT" --step-summary "$GITHUB_STEP_SUMMARY"` (with `ISSUE_NUMBER: ${{ inputs.issue_number }}` in `env:`, never interpolated into shell text).
16. Every other job in that workflow that uses `environment: parchwell-scenarios`, `environment: parchwell-sweeper`, or `azure/login@`:
    - declares its own job-level `permissions` (carrying `id-token: write`, `contents: read`, plus `actions: read` only where that job requires it);
    - includes `authorize` in `needs`;
    - includes `needs.authorize.outputs.authorized_attempt == github.run_attempt` in its job `if:` expression;
    - when its `if:` contains `always()`, also includes `needs.authorize.result == 'success'` so a failed `authorize` job never triggers `stop`, `batch-stop`, or `full-C3`.
17. `check_queue` in `infra/scripts/lifecycle/check-offline.sh` includes `'scenario.yml'` in `required` (so removing `concurrency: {group: parchwell-ephemeral, queue: max, cancel-in-progress: false}` from `scenario.yml` or any of the 10 ephemeral smoke/trial workflows or `sweeper.yml` fails offline checks).

### 3.4 Governance contract changes (PR 4)

- `docs/agents/factory-control.md` "Plan approval", reserved item 4: reserves a plan to Hari only when the plan authorizes a new Azure-reaching workflow dispatch not covered by the issue's `ready-for-agent` item-plan `Dispatch budget:`, changes its workflow or inputs, or raises an existing run budget. A preparation plan whose `Deferred work` section merely tracks or references a future scenario run without authorizing an immediate dispatch or raising a budget is not reserved under item 4.
- `docs/agents/factory-control.md` "Scenario workflow dispatch": item 1 covers runs within the bounded `Dispatch budget:` of an issue's `ready-for-agent` item plan (or a confirmed `Dispatch extra budget:` decision), enforced before environment entry by `scripts/dispatch-budget-gate.py`; item 2 continues to require a trusted `## Decision` or `## Approval` with `Dispatch extra budget:`, `Confirmation: thumbs-up required`, and Hari's valid post-edit thumbs-up for any retry after failure, re-run, cap increase, or unbudgeted diagnostic/smoke/extract run.
- `docs/agents/factory.md` "Item lifecycle" step 3 ("Approval and execution"): narrows `Confirmation: thumbs-up required` items (a), (b), and (c) so only extra-budget / unbudgeted / input-changing / cap-raising Azure dispatches require it, and preparation plan approvals that merely reference future runs in `Deferred work` do not.
- `docs/agents/factory-planning.md` "Plan template": adds `Dispatch budget:` field with exact syntax from Section 3.1 (and `"none"` for items that dispatch no Azure workflow).
- `.agents/skills/control-session/SKILL.md` "Act or ask": updates the dispatch sentence to align with `factory-control.md` "Scenario workflow dispatch" without weakening any ask-list restriction.
- `docs/engineering/startup-budgets.md`: updates affected cell byte budgets to exact `scripts/startup-bytes.py measure --rev HEAD` values.
- `docs/adr/ADR-023.md` and `docs/operations/wait-timer-test.md`: record run `46177492258` (`first_wait=65` s, `gap=67` s, `the timer spaces dependent jobs`), Hari's `#618` decisions `7244404713` and `7244620763`, the live `parchwell-scenarios` state (20-minute wait timer, `main`-only branch policy, no required reviewers), and the new technical pre-environment dispatch-budget gate.

---

## 4. Numbered requirements

### PR 1 (`dispatch-budget-gate-script`)

- **R1.1:** WHEN `scripts/dispatch-budget-gate.py` runs with valid `main` workflow-dispatch inputs, an open authorized issue (or child of open authorized parent) whose pre-approval item plan declares `Dispatch budget:` with `runs=N`, rehearsal passing (when applicable), and `used + 1 <= N`, THEN it exits `0`, prints the `dispatch_budget_gate=pass` line, writes `authorized=true` and `authorized_attempt=<GITHUB_RUN_ATTEMPT>` to `--github-output`, and appends the summary line to `--step-summary`.
- **R1.2:** WHEN `GITHUB_REF != "refs/heads/main"`, `GITHUB_EVENT_NAME != "workflow_dispatch"`, `GITHUB_REPOSITORY` mismatches `scripts/repository.json`, or `GITHUB_WORKFLOW_REF` mismatches `--workflow`, THEN it exits `1` with the matching failure code (`non_main_ref`, `invalid_event`, `invalid_environment`, or `workflow_ref_mismatch`) and writes nothing to `--github-output`.
- **R1.3:** WHEN the issue (or any listed parent) is closed, is a pull request, lacks active `ready-for-agent` applied by `owner_login` without a later `unlabeled` event, or has no matching `Dispatch budget:` or confirmed `Dispatch extra budget:`, THEN it exits `1` (`issue_not_open`, `parent_not_open`, `parent_not_authorized`, or `no_approved_budget`) and writes nothing to `--github-output`.
- **R1.4:** WHEN the newest trusted `Dispatch budget:` item-plan comment was edited or posted after `T_approved`, THEN it exits `1` (`item_plan_edited_after_approval`), never falling back to an earlier draft comment.
- **R1.5:** WHEN an inspected item-plan comment carries a malformed `Dispatch budget:` line or mixes `Dispatch budget: none` with another `Dispatch budget:` entry, OR an inspected `## Decision`/`## Approval` comment carries a malformed `Dispatch extra budget:` line (including `Dispatch extra budget: none`), OR one comment duplicates a target, OR two parent issues declare a budget for the same target, THEN it exits `1` (`malformed_budget_line`, `duplicate_budget_entry`, or `ambiguous_parent_budget`). WHEN an inspected item-plan comment declares `Dispatch budget: none` alone, THEN it contributes `0` standard runs without failing `malformed_budget_line` (allowing a later confirmed `Dispatch extra budget:` decision to authorize runs); WHEN a `## Plan check`, `## Control action`, `## Decision`, or `## Approval` comment contains `Dispatch budget:` prose, THEN it is ignored for standard budget extraction.
- **R1.6:** WHEN prior non-gate-rejected runs/attempts of the target on `main` at/after `T_window` already equal or exceed `standard_budget + extra_budget` (including a retry after a failed run or a re-run attempt), THEN it exits `1` (`budget_exhausted`).
- **R1.7:** WHEN a prior attempt was gate-rejected (`Authorize dispatch` concluded `failure` or `cancelled` and every other job concluded `skipped`), THEN that attempt contributes `0` to `used`.
- **R1.8:** WHEN a trusted `## Decision` or `## Approval` comment on issue `#N` carries `Dispatch extra budget:` for the target, `Confirmation: thumbs-up required`, and a `+1` reaction by `owner_login` with `reaction.created_at >= comment.updated_at`, THEN its `runs` count is added to `extra_budget`; IF the marker is absent, the reactor is not `owner_login` (e.g. `agent_login`), the comment author is untrusted, or `reaction.created_at < comment.updated_at`, THEN it contributes `0`.
- **R1.9:** WHEN the workflow/scenario is rehearsal-gated (`scenario in REHEARSAL_GATED` for `scenario.yml`, or `workflow in REHEARSAL_WORKFLOW_SCENARIOS`), THEN it queries `scenario-rehearsal.yml` runs for `GITHUB_SHA` and exits `1` (`rehearsal_missing`) unless a `main`-branch `success` run with `display_title == "Rehearsal <target>"` exists; `REHEARSAL_GATED` matches `infra/scripts/phase/phase.py`.
- **R1.10:** WHEN any GitHub REST call returns HTTP != 200, redirects, times out, exceeds 4 MiB, returns malformed JSON/types, or breaches `MAX_ISSUE_PAGES` / `MAX_RUN_PAGES` / `MAX_REHEARSAL_PAGES` / `MAX_JOB_CHECKS`, THEN it exits `1` with the fail-closed code (`api_unavailable`, `invalid_api_response`, `pagination_limit_exceeded`, or `run_inspection_cap_exceeded`) and never prints `GITHUB_TOKEN`.
- **R1.11:** WHEN `.NET verification` runs on `.github/workflows/dotnet-verification.yml`, THEN job `dotnet-verification` executes an unconditional step named `Test the dispatch budget gate` placed immediately after `Test the agent model guard` (line 341) and before `Install pinned offline tools` (line 342) running `python3 -I -m unittest discover -s scripts/tests -p test_dispatch_budget_gate.py -v`, and `docs/operations/dispatch-budget-gate.md` documents the gate contract and transition rule for pre-existing issues without `Dispatch budget:`.

### PR 2 (`scenario-and-ephemeral-workflows`)

- **R2.1:** WHEN any of the 11 workflows (`scenario.yml`, `archive-smoke.yml`, `b10-abrupt-trial.yml`, `c06-static-smoke.yml`, `c14-fencing-smoke.yml`, `c18-stop-smoke.yml`, `cluster-smoke.yml`, `k02-cpu-smoke.yml`, `k03-heap-cluster-trial.yml`, `k03-memory-smoke.yml`, `k03-producer-smoke.yml`) is dispatched, THEN it requires `issue_number`, sets `run-name` per Section 3.3 B.13, keeps top-level `permissions: {contents: read}`, runs the pre-environment `authorize` job on `ubuntu-24.04` with no `environment`, no `id-token: write`, and no `secrets.`, and gates every Azure/sweeper job on `needs: [authorize, ...]` and `needs.authorize.outputs.authorized_attempt == github.run_attempt` (plus `needs.authorize.result == 'success'` wherever `always()` is used).
- **R2.2:** WHEN `authorize` fails on any of those 11 workflows, THEN neither any `parchwell-scenarios` job nor any `parchwell-sweeper` `stop`/`batch-stop` job runs, and zero Azure secrets or OIDC tokens are acquired; WHEN `authorize` succeeds and the workload job fails, THEN `stop`/`batch-stop`/`full-C3` teardown still runs unconditionally per hard safety rule 6.
- **R2.3:** WHEN `infra/scripts/lifecycle/check-offline.sh` runs, THEN `check_queue` requires `concurrency: {group: parchwell-ephemeral, queue: max, cancel-in-progress: false}` on `scenario.yml` as well as the 10 ephemeral smoke/trial workflows and `sweeper.yml`, and existing workflow/architecture tests pass under the standing fixture rule.

### PR 3 (`extract-workflows-and-guard`)

- **R3.1:** WHEN any of the 6 extract/recount workflows (`c05-throttle-extract.yml`, `c18-attribution-extract.yml`, `h02-client-lag.yml`, `h02-lag-log.yml`, `judge-recount.yml`, `published-inputs-smoke.yml`) is dispatched, THEN it enforces the exact Section 3.3 B pre-environment `authorize` contract before entering `parchwell-scenarios`.
- **R3.2:** WHEN `infra/scripts/lifecycle/check-offline.sh` checks `.github/workflows/*.yml`, THEN `check_scenario_dispatch_gate` enforces checks 12 to 16 of Section 3.3 B on EVERY workflow containing a `parchwell-scenarios` job, failing closed on any missing `authorize` job, workflow-level `id-token: write`, `secrets.` or `environment` in `authorize`, mismatched `--workflow`, missing `needs: authorize`, missing `authorized_attempt == github.run_attempt`, or unguarded `always()` Azure/sweeper job.

### PR 4 (`governance-and-adr-023`)

- **R4.1:** WHEN a preparation plan's `Deferred work` section references a future Azure run already covered by the issue's `ready-for-agent` item-plan `Dispatch budget:` (or deferred to a later decision) without authorizing an immediate dispatch or raising an existing run budget, THEN `docs/agents/factory-control.md` "Plan approval" reserved item 4 does not reserve that plan to Hari (making it eligible for control-session approval and Standing Approval when no other reserved condition holds) and `docs/agents/factory.md` "Item lifecycle" step 3 requires no `Confirmation: thumbs-up required` line or thumbs-up reaction.
- **R4.2:** WHEN a scenario issue's item plan is drafted under `docs/agents/factory-planning.md` "Plan template", THEN it includes the `Dispatch budget:` field specifying exact bounded run counts using Section 3.1 syntax, and `docs/agents/factory-control.md` "Scenario workflow dispatch" + `.agents/skills/control-session/SKILL.md` authorize the control session to dispatch within that `ready-for-agent` budget while still requiring a confirmed thumbs-up `Dispatch extra budget:` decision for any retry, re-run, cap increase, or unbudgeted diagnostic run.
- **R4.3:** WHEN `docs/adr/ADR-023.md` and `docs/operations/wait-timer-test.md` are read, THEN they record the completed wait-timer test run `46177492258` (issue #618 comment `7244115952`), the live `parchwell-scenarios` 20-minute wait-timer and removed-reviewers configuration (decisions `7244404713` and `7244620763`, verified via GitHub REST API on `2026-12-30`), and the technical pre-environment dispatch-budget gate.
- **R4.4:** WHEN `python3 -I scripts/startup-bytes.py check --rev HEAD` and `npm run check:docs` run on PR 4, THEN all 15 cells in `docs/engineering/startup-budgets.md` match measured UTF-8 byte counts exactly and `npm run check:docs` reports zero new warnings.

---

## 5. Invariants, safety rules, and standing fixture rule

- **Hard safety rules preserved:**
  - Rules 1 to 3: No Terraform apply/destroy, no Azure credentials in agent sessions.
  - Rule 5: Single ephemeral environment concurrency (`parchwell-ephemeral`, `queue: max`, `cancel-in-progress: false`) preserved and now also enforced on `scenario.yml` in `check_queue`.
  - Rule 6: Ephemeral destroy and dispatch-end AKS stop still execute unconditionally whenever `authorize` succeeded.
  - Rule 8 and Rule 9: All 17 `parchwell-scenarios` workflows remain `workflow_dispatch`-only; `sweeper.yml`, `dotnet-verification.yml`, and `docs-advisory.yml` keep their exact existing triggers; `scripts/azure-trigger-gate.py` continues to enforce rule 9.
  - Rule 12: Untrusted issue comments and `chatgpt-codex-connector[bot]` comments are ignored by `scripts/dispatch-budget-gate.py`.
- **In-flight issue transition invariant:** Pre-existing open issues approved before PR 4 that have no `Dispatch budget:` line in their pre-approval item plan get `standard_budget = 0` and fail closed until Hari confirms an explicit `Dispatch extra budget:` thumbs-up decision (or approves a new item plan with `Dispatch budget:`). No unbudgeted fallback exists.
- **Standing fixture rule (Plan rule 2, modeled on `#404 decision 6830544567` point 2):** When an existing test's fixture or pinned workflow expectation (such as `expected_triggers`, `document['permissions']`, `list(document['jobs'])`, `WorkflowAuthenticationContractTests.cs` `if:` lines, or `BASE_WORKFLOWS` SHA-256 hashes in `infra/scripts/phase/tests/test_workflow.py`) is rejected by this plan's changes, the implementer does exactly one of:
  - (a) updates the fixture or expected workflow shape so it reflects the new pre-environment `authorize` contract, keeping every assertion and every boundary the test exercises (including preserving the historical H02 SHA-256 assertion via a `without_dispatch_budget_gate` helper in `test_workflow.py`);
  - (b) where invalid input is the test's purpose, keeps the input and updates the expected values to exactly what the new checks produce.
  This rule never permits removing a test case, loosening an assertion, or weakening a check. The PR implementation notes list every updated test with the requirement that forces it, for cold review and Codex review to verify.

---

## 6. Test map

Each test below includes exact inputs, literal expected values/boundaries, and one concrete wrong implementation it must reject.

### PR 1 (`scripts/tests/test_dispatch_budget_gate.py`)

| Req | Test name | Inputs and boundaries | Literal expected outcome | Wrong implementation rejected |
|---|---|---|---|---|
| R1.1 | `test_pass_standard_budget_standalone_and_batch` | Open issue with `ready-for-agent` by `haripraghash` at `T=10:00:00Z`; pre-approval comment (`updated_at=09:59:59Z` and boundary `10:00:00Z`) declaring `Dispatch budget: workflow=scenario.yml scenario=H02 runs=1` and `workflow=scenario.yml scenario=probe-batch-3 run_kind=smoke runs=1`; rehearsal pass on `GITHUB_SHA`; 0 prior runs. | Exit `0`, stdout `dispatch_budget_gate=pass ... standard=1 extra=0 used=0 attempt=1 ...`, `--github-output` contains `authorized=true` and `authorized_attempt=1`. | Rejects a gate that uses strict `<` instead of `<=` for `updated_at <= T_approved` or omits `authorized_attempt`. |
| R1.2 | `test_rejects_non_main_wrong_event_wrong_repo_and_workflow_ref_mismatch` | Four cases: `GITHUB_REF=refs/heads/feature`, `GITHUB_EVENT_NAME=pull_request`, `GITHUB_REPOSITORY=other/repo`, `GITHUB_WORKFLOW_REF=.../other.yml@refs/heads/main` with `--workflow scenario.yml`. | Exit `1` with `reason=non_main_ref`, `invalid_event`, `invalid_environment`, `workflow_ref_mismatch`; `--github-output` empty. | Rejects a gate that trusts `--workflow` without cross-checking `GITHUB_WORKFLOW_REF`. |
| R1.3 | `test_rejects_closed_issue_pr_unlabeled_and_bot_labeled` | Cases: `state=closed`; issue containing `pull_request` key; `ready-for-agent` labeled by `haripraghash` then unlabeled by `haripraghash-bot`; `ready-for-agent` labeled only by `haripraghash-bot`; issue missing `ready-for-agent` and no confirmed extra decision. | Exit `1` with `issue_not_open`, `issue_not_open`, `no_approved_budget`, `no_approved_budget`, `no_approved_budget`. | Rejects a gate that checks only current `labels` without verifying `actor.login == owner_login` or `state == open`. |
| R1.4 | `test_rejects_item_plan_edited_after_approval_without_fallback` | Older pre-approval comment (`09:00:00Z`, `runs=1`) plus newer comment (`09:30:00Z`) edited at `10:00:01Z` (`> T_approved=10:00:00Z`, `runs=5`). | Exit `1` with `reason=item_plan_edited_after_approval`. | Rejects a gate that silently filters out post-approval comments and falls back to an older draft. |
| R1.5 | `test_rejects_malformed_duplicate_and_ambiguous_parent_budgets` | Cases: `runs=0`, `runs=abc`, extra token `foo=bar`, missing `run_kind` on `probe-batch-3`, `run_kind` on `H02`, `Dispatch budget: none` mixed with another `Dispatch budget:` line, `Dispatch extra budget: none`, duplicate target in one comment, two parents both declaring `H02`; positive/ignored cases: `Dispatch budget: none` alone -> `no_approved_budget` (0 standard runs, NOT `malformed_budget_line`), `Dispatch budget: none` plus confirmed `Dispatch extra budget:` -> PASS, fenced-code-block example line ignored, un-fenced `Dispatch budget: bad` inside a `## Plan check` or `## Control action` comment ignored. | Exit `1` with `malformed_budget_line`, `duplicate_budget_entry`, `ambiguous_parent_budget`, or `no_approved_budget` per case; exit `0` for `Dispatch budget: none` + confirmed extra decision and for ignored non-item-plan / fenced examples. | Rejects a gate that fails `Dispatch budget: none` as malformed, scans `## Plan check` comments for `Dispatch budget:`, silently ignores malformed lines, or sums duplicate/multi-parent lines. |
| R1.6, R1.7 | `test_budget_counting_retries_reruns_concurrent_and_gate_rejected_exclusion` | Budget `runs=1`: (a) 1 completed prior run -> `budget_exhausted`; (b) `run_attempt=2` with non-rejected attempt 1 -> `budget_exhausted`; (c) concurrent earlier `id < current_run_id` in `queued` state -> `budget_exhausted`; (d) prior run with `Authorize dispatch` `failure` and `probe` `skipped` -> excluded (`used=0`, PASS); (e) prior run with `Authorize dispatch` `failure` but `stop` `success` -> counted (`budget_exhausted`); (f) legacy unparseable `display_title="Scenario"` at `created_at >= T_window` -> counted (`budget_exhausted`); (g) prior run at `created_at < T_window` -> ignored (PASS); (h) prior `scenario.yml` run for different scenario `C09` -> ignored (PASS); (i) `probe-batch-3` `smoke` vs `batch` isolated. | Exact exit codes (`0` or `1`) and `used`/`allowed` counts per subcase. | Rejects a gate that excludes runs with `stop` executed, ignores `run_attempt > 1`, or ignores unparseable legacy titles after `T_window`. |
| R1.3, R1.6 | `test_child_issue_cannot_double_spend_or_spoof_parent_budget` | Parent `#1061` authorized for `H02 runs=1`; child `#1078` (`Parent items: #1061`) runs once -> PASS; second child `#9999` (`Parent items: #1061`) attempts `H02` -> sees `#1078`'s run after `#1061`'s `T_approved` -> `budget_exhausted`; child `#1078` attempts unbudgeted `K04` -> `no_approved_budget`; nested grandparent -> `nested_parent_not_supported`. | Exact `0` then `1` (`budget_exhausted`, `no_approved_budget`, `nested_parent_not_supported`). | Rejects a gate that scopes run counting to `issue_number` instead of `(workflow, target)` since `T_window`. |
| R1.8 | `test_extra_budget_requires_marker_owner_and_post_edit_thumbs_up` | `standard=1`, `used=1` (or `standard=0`, `used=0` diagnostic): (a) `## Decision` with `Dispatch extra budget: ... runs=1`, `Confirmation: thumbs-up required`, `haripraghash` `+1` at `created_at == updated_at` -> PASS (`extra=1`); (b) `+1` 1 second before `updated_at` -> FAIL; (c) `+1` by `haripraghash-bot` -> FAIL; (d) missing `Confirmation: thumbs-up required` -> FAIL; (e) untrusted author `NONE` -> FAIL; (f) `## Control action` heading -> ignored (FAIL). | Exact exit `0` only on (a), exit `1` on (b)-(f). | Rejects a gate that accepts stale thumbs-up, bot thumbs-up, or missing confirmation marker. |
| R1.9 | `test_rehearsal_gate_enforced_and_matches_phase_py` | `scenario.yml` with `H02` and `k02-cpu-smoke.yml` with `K02`: missing rehearsal, failed rehearsal, wrong SHA, wrong branch, wrong title -> `rehearsal_missing`; passing `main` rehearsal with matching SHA and title -> PASS; non-rehearsal `A01` -> `rehearsal=not_applicable`; assert `dispatch_budget_gate.REHEARSAL_GATED == phase.REHEARSAL_GATED`. | Exact exit `1` (`rehearsal_missing`) / `0` (`rehearsal=pass:<id>`) and tuple equality. | Rejects a gate that skips rehearsal on smoke workflows or drifts from `phase.REHEARSAL_GATED`. |
| R1.10 | `test_fail_closed_on_api_errors_redirects_caps_and_no_token_leak` | HTTP 500, 403, 302 redirect, malformed JSON, > `MAX_ISSUE_PAGES`, > `MAX_RUN_PAGES`, > `MAX_JOB_CHECKS`, response > 4 MiB, with fake secret `GITHUB_TOKEN=ghs_secret_sentinel`. | Exit `1` with matching code; `ghs_secret_sentinel` absent from stdout, stderr, output, and summary. | Rejects a gate that follows redirects, truncates pages silently, or leaks token in exception output. |

### PR 2 (`infra/scripts/phase/tests/test_workflow.py`, `infra/scripts/tests/test_*workflow*.py`, `WorkflowAuthenticationContractTests.cs`)

| Req | Test name | Inputs and boundaries | Literal expected outcome | Wrong implementation rejected |
|---|---|---|---|---|
| R2.1, R2.2 | Updated workflow tests across all 11 workflows + `test_authorize_gates_every_azure_and_stop_job` | Parsed YAML of `scenario.yml` and 10 ephemeral smoke/trial workflows; evaluate `if:` expressions for `(authorize=failure, workload=skipped)` and `(authorize=success, workload=failure)` and `(authorized_attempt='1', run_attempt='2')`. | `authorize` fails -> all Azure/sweeper jobs evaluate `False`; `authorize` passes & workload fails -> `stop`/`batch-stop`/`full-C3` evaluate `True`; rerun-failed-jobs (`'1' != '2'`) -> Azure jobs evaluate `False`; top-level `permissions == {'contents': 'read'}`. | Rejects a workflow where `stop` runs on bare `always()` after `authorize` failure or lacks the `authorized_attempt` check. |
| R2.3 | `test_scenario_missing_concurrency_fails_check_queue` (in `infra/scripts/tests/test_tools_offline.py`) | Copy of `scenario.yml` with `concurrency` deleted. | `check_queue` raises `ValueError('scenario.yml: concurrency must be exactly ...')`. | Rejects `check_queue` still treating `scenario.yml` concurrency as optional. |

### PR 3 (`infra/scripts/tests/test_tools_offline.py` and 6 extract workflow tests)

| Req | Test name | Inputs and boundaries | Literal expected outcome | Wrong implementation rejected |
|---|---|---|---|---|
| R3.1 | Updated 6 extract/recount workflow tests | Parsed YAML of `c05-throttle-extract.yml`, `c18-attribution-extract.yml`, `h02-client-lag.yml`, `h02-lag-log.yml`, `judge-recount.yml`, `published-inputs-smoke.yml`. | All 6 pass with `authorize` job, `issue_number` input, `run-name`, per-job permissions, and `needs: [authorize]` + `authorized_attempt == github.run_attempt`. | Rejects an extract workflow left with workflow-level `id-token: write` or missing `authorize`. |
| R3.2 | `test_check_scenario_dispatch_gate_rejects_every_bypass` (in `infra/scripts/tests/test_tools_offline.py`) | Synthetic `parchwell-scenarios` workflow mutated one defect at a time: missing `issue_number`, missing `run-name`, workflow-level `id-token: write`, `authorize` missing, `authorize` with `environment`, `authorize` with `id-token: write`, `authorize` referencing `secrets.`, wrong `--workflow` flag, Azure job missing `needs: authorize`, Azure job missing `authorized_attempt == github.run_attempt`, `always()` stop job missing `needs.authorize.result == 'success'`. | Every single mutation raises `ValueError` naming the violated contract; committed repo passes `check_workflows(ROOT)`. | Rejects a `check-offline.sh` guard that checks only `scenario.yml` or misses `always()` stop jobs or `--workflow` mismatches. |

### PR 4 (verification commands)

| Req | Check | Inputs and boundaries | Literal expected outcome | Wrong implementation rejected |
|---|---|---|---|---|
| R4.1-R4.4 | `scripts/startup-bytes.py check --rev HEAD` and `npm run check:docs` | PR 4 commit with updated governance docs, ADR-023, `wait-timer-test.md`, and `startup-budgets.md`. | `startup-bytes: PASS 15 cells` (exit `0`), `npm run check:docs` exits `0` with no new warnings on changed files, `AGENTS.md` unchanged (14,083 bytes). | Rejects a PR that edits `factory.md`/`factory-control.md`/`factory-planning.md`/`control-session/SKILL.md` without updating `startup-budgets.md` or breaks an ADR/local link. |

---

## 7. Live facts and deployment assumptions

### Live facts verified on `2026-12-30` (Plan rule 8)

1. **`wait-timer-test.yml` completed run:** `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/workflows/wait-timer-test.yml/runs?per_page=10` (read `2026-12-30`) returned run `46177492258` (`created_at: 2026-11-28T18:44:39Z`, `head_branch: main`, `head_sha: 3a69de5db66e914a45767a73a8a2fb3b3c24dad2`, `status: completed`, `conclusion: success`). Issue #618 comment `7244115952` (`2026-11-28T18:52:16Z`) recorded `first_wait = 65` s, `gap = 67` s, classification `the timer spaces dependent jobs`.
2. **`parchwell-scenarios` environment configuration:** `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/environments` and `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/environments/parchwell-scenarios/deployment-branch-policies` (read `2026-12-30`) returned environment `parchwell-scenarios` (id `25035057681`), `protection_rules`: `branch_policy` (id `69732759`) and `wait_timer: 20` (id `74387444`), zero `required_reviewers` rules, and `branch_policies`: `[{id: 68660627, name: "main", type: "branch"}]`. Consistent with issue #618 decisions `7244404713` and `7244620763`.
3. **`parchwell-sweeper` environment configuration:** Same endpoints on `2026-12-30` returned `parchwell-sweeper` (id `25035156637`), `protection_rules`: `[branch_policy (id 69732879)]`, `branch_policies`: `[{id: 63979870, name: "main", type: "branch"}]`.
4. **Live `main-protection` ruleset:** `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/rulesets` (read `2026-12-30`) confirmed active ruleset `main-protection` (id `24907776`).

### Deployment assumptions (Plan rule 3)

No unverified deployment assumption waits for Hari:

- **GitHub Actions `GITHUB_TOKEN` permissions (`issues: read`, `actions: read`):** Verified against official GitHub REST API documentation (read `2026-12-30` via `search_web`: `List issue events` and `List reactions for an issue comment` require `Issues: read`, and public resources are readable; `codex-review-gate` in `.github/workflows/dotnet-verification.yml` lines 473 to 486 already uses `issues: read` with `${{ github.token }}` on `main`, and `scenario.yml` lines 119 to 123 already uses `actions: read` with `${{ github.token }}` on `main`). Evidence basis: official docs plus production workflow runs on `main` (fresh GitHub Actions job tokens, idle/CI).
- **GitHub Actions `needs.<job>.outputs` on "Re-run failed jobs" and `github.run_attempt` type:** Verified against official GitHub Actions documentation (read `2026-12-30` via `search_web`: excluded successful jobs retain previous-attempt outputs while `github.run_attempt` increments as a string). Evidence basis: official documentation; covered offline by expression evaluation tests in PR 2 and PR 3.
- **GitHub Actions `GITHUB_WORKFLOW_REF` format and `workflow_dispatch` input limit (25):** Verified against official GitHub Actions documentation (read `2026-12-30` via `search_web`: `<owner>/<repo>/<path>@<ref>` and max 25 inputs; `scenario.yml` uses 7 inputs after adding `issue_number`). Evidence basis: official documentation.
- **No Azure run is dispatched by this plan:** All four pull requests are verified offline via CI checks and unit tests; the first live execution of `authorize` happens on the next authorized scenario dispatch after PR 2 merges.

---

## 8. Acceptance commands

- **PR 1:**
  - `python3 -I -m unittest discover -s scripts/tests -p test_dispatch_budget_gate.py -v` -> exits `0`, every test in Section 6 PR 1 passes.
  - `python3 -I -m unittest discover -s scripts/tests -p test_docs_skip_gate.py -v && python3 -I -m unittest discover -s scripts/tests -p test_merge_group_reuse.py -v && python3 -I -m unittest discover -s scripts/tests -p test_review_reading.py -v` -> exits `0` (verifies `dotnet-verification.yml` step adjacency and `docs/adr/review-map.md`).
  - `./scripts/mac-checks.sh --python infra/scripts/phase/tests/test_workflow.py` (on macOS, partial run) or `python3 -m unittest discover -s infra/scripts/phase/tests -p test_workflow.py -v` (on Linux) -> exits `0` (`B10AbruptWorkflowTests` passes with updated `dotnet-verification.yml` hash).
  - `npm ci --ignore-scripts && npm run check:docs` -> exits `0`, zero warnings on `docs/operations/dispatch-budget-gate.md`.
  - Required hosted gates on PR 1 head: `.NET verification`, `Lifecycle verification`, `Codex review gate` all green.
- **PR 2:**
  - `./scripts/mac-checks.sh --project Parchwell.ArchitectureTests --python infra/scripts/phase/tests/test_workflow.py --python infra/scripts/tests/test_tools_offline.py --python infra/scripts/tests/test_archive_smoke_workflow.py --python infra/scripts/tests/test_c06_static_smoke_workflow.py --python infra/scripts/tests/test_c14_fencing_smoke_workflow.py --python infra/scripts/tests/test_c18_stop_smoke_workflow.py --python infra/scripts/tests/test_k02_cpu_smoke_workflow.py --python infra/scripts/tests/test_k03_heap_cluster_trial_workflow.py --python infra/scripts/tests/test_k03_memory_smoke_workflow.py --python infra/scripts/tests/test_k03_producer_smoke_workflow.py --python infra/scripts/tests/test_c18_attribution_extract.py --python infra/scripts/tests/test_judge_recount.py` (Mac partial run; on Linux run `check-offline.sh`, `verify-dotnet.sh --project Parchwell.ArchitectureTests`, and the listed unittest modules directly) -> exits `0`.
  - `./scripts/mac-checks.sh --python scripts/tests/test_azure_trigger_gate.py` (Mac partial run; on Linux run `python3 -I scripts/azure-trigger-gate.py --root .` with the pinned PyYAML venv) -> exits `0`.
  - Required hosted gates on PR 2 head: `.NET verification`, `Lifecycle verification` (including `actionlint` and `check-offline.sh`), `Codex review gate` all green.
- **PR 3:**
  - `./scripts/mac-checks.sh --group chart` (Mac partial run for `check-offline.sh`, `actionlint`, and chart checks; on Linux run `bash infra/scripts/lifecycle/check-offline.sh` directly) -> exits `0`.
  - `./scripts/mac-checks.sh --python infra/scripts/tests/test_tools_offline.py --python infra/scripts/tests/test_c05_throttle_extract.py --python infra/scripts/tests/test_c18_attribution_extract.py --python infra/scripts/tests/test_h02_client_lag.py --python infra/scripts/tests/test_h02_lag_log.py --python infra/scripts/tests/test_judge_recount.py --python infra/scripts/tests/test_published_inputs_smoke.py --python scripts/tests/test_azure_trigger_gate.py` (Mac partial run; on Linux run `azure-trigger-gate.py --root .` with pinned PyYAML and the listed unittest modules directly) -> exits `0`.
  - Required hosted gates on PR 3 head: `.NET verification`, `Lifecycle verification`, `Codex review gate` all green.
- **PR 4:**
  - `python3 -I scripts/startup-bytes.py check --rev HEAD` -> prints `startup-bytes: PASS 15 cells`, exits `0`.
  - `python3 -I -m unittest discover -s scripts/tests -p test_startup_bytes.py -v` -> exits `0`.
  - `python3 -I -m unittest discover -s scripts/tests -p test_review_reading.py -v` -> exits `0`.
  - `npm ci --ignore-scripts && npm run check:docs` -> exits `0`, zero warnings on changed files, `AGENTS.md` byte size unchanged (`14083 <= 14085`).
  - Required hosted gates on PR 4 head: `.NET verification`, `Lifecycle verification`, `Codex review gate` all green.

---

## 9. Plan-check questions (a) to (f)

### (a) Steps with runtime-scaled effort and their caps

- `scripts/dispatch-budget-gate.py` reads GitHub REST endpoints whose item counts are unknown at planning time. Every loop carries a hard fail-closed cap:
  - Issue events, issue comments, and comment reactions: `MAX_ISSUE_PAGES = 20` pages of `PAGE_SIZE = 100` (exhaustion action: exit `1` with `pagination_limit_exceeded`).
  - Workflow runs: `MAX_RUN_PAGES = 10` pages of `100` (exhaustion action: exit `1` with `pagination_limit_exceeded`).
  - Per-attempt job inspections: `MAX_JOB_CHECKS = 50` (exhaustion action: exit `1` with `run_inspection_cap_exceeded`).
  - Rehearsal runs lookup: `MAX_REHEARSAL_PAGES = 5` pages of `100` (exhaustion action: exit `1` with `rehearsal_lookup` / `pagination_limit_exceeded`).
  - Parent items: `MAX_PARENTS = 20` (exhaustion action: exit `1` with `invalid_parent_items`).
  - Response size and wall time: `MAX_RESPONSE_BYTES = 4 MiB`, `REQUEST_TIMEOUT_SECONDS = 30`, `TOTAL_DEADLINE_SECONDS = 120` (exhaustion action: exit `1` with `api_unavailable`).
- Planning and implementation edit fixed finite file sets (6, 25, 14, and 8 files).

### (b) Stricter or broader than authority?

- **No broadening of authority:** Every change maps directly to issue #1134's `Outcome` and `Acceptance criteria` 1 to 5.
- **Explicit clarifications within authority:**
  - Covering all 17 `parchwell-scenarios` workflows (including the 6 archive/extract/recount workflows in PR 3) fulfills AC 2 ("Every manual-dispatch Azure scenario or smoke run") and AC 5 ("No Azure-reaching job can acquire OIDC tokens or secrets from any ref other than `main`") with no ungated loophole.
  - Gating `stop` / `batch-stop` / `full-C3` on `needs.authorize.result == 'success'` prevents a gate-rejected dispatch from entering `parchwell-sweeper` and logging into Azure while preserving unconditional cleanup after any authorized run.
  - Requiring `Dispatch budget:` in pre-approval item plan comments (`comment.updated_at <= T_approved`) rather than issue bodies prevents post-approval tampering because GitHub's REST API exposes `comment.updated_at` per comment whereas `issue.updated_at` changes on every new comment.
  - Keeping `AGENTS.md` unchanged (14,083 / 14,085 bytes) and not altering `sweeper.yml` (which is a scheduled destroy-only safety sweeper, not a scenario/smoke dispatch) preserves hard safety rules 6, 8, and 9 without exceeding scope.

### (c) Tests or checks depending on code/data neither on `main` nor in the PR

- None. Every test in PR 1 to PR 4 uses offline synthetic fixtures (`--offline` directory or mocked HTTP responses / temporary YAML copies) and depends only on files on `main` at `902fa3eb5e2eb94b18f55feeb0bb46db940c1989` and in the pull request itself.

### (d) Routes the plan depends on (base `902fa3eb5e2eb94b18f55feeb0bb46db940c1989`)

1. **`.NET verification` required check (`.github/workflows/dotnet-verification.yml`):**
   - `scope-gate` (`scripts/docs-skip-gate.py` lines 136 to 166): PRs 1 to 3 modify non-doc paths (`scripts/`, `.github/workflows/`, `infra/scripts/`, `tests/`), so `docs_only=false` and full `.NET tests` + `Lifecycle verification` run; PR 4 modifies `.agents/skills/control-session/SKILL.md` (non-doc under `is_allowlisted_doc`), so full checks also run on PR 4.
   - `azure-trigger-gate` (`scripts/azure-trigger-gate.py` lines 199 to 260, run in `.NET verification`): checks `pull_request`, `pull_request_target`, `merge_group` triggers on Azure-reaching workflows; all 17 modified workflows remain `workflow_dispatch`-only, so `azure-trigger-gate.py` accepts them.
   - `startup-bytes` (`scripts/startup-bytes.py` lines 290 to 365, run in `.github/workflows/dotnet-verification.yml` line 357): PRs 1 to 3 touch no startup-counted file; PR 4 updates `docs/engineering/startup-budgets.md` to exact measured values (R4.4).
   - `review-reading` (`scripts/tests/test_review_reading.py` lines 1321 to 1378, run in `.github/workflows/dotnet-verification.yml` line 339): validates `docs/adr/review-map.md` blob hashes and quoted sentences; PR 1 maps the three new files to ADR `023` and PR 4 updates row `023`'s blob hash while keeping `the environment admits only \`main\`` in `docs/adr/ADR-023.md`.
   - `dotnet-verification.yml` step-adjacency tests (`scripts/tests/test_docs_skip_gate.py` lines 285 to 297 and `scripts/tests/test_merge_group_reuse.py` lines 644 to 648): enforce contiguous step ordering before line 331 and from line 348 onward; PR 1 pins `Test the dispatch budget gate` immediately after `Test the agent model guard` (line 341) and before `Install pinned offline tools` (line 342), outside both pinned chains.
   - `G5` (`scripts/check-tests.py`, run via `scripts/gate-route.py --gate G5`): PR 2 updates `tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowAuthenticationContractTests.cs` lines 87 to 88; because PR 2 also touches Hari-only `/.*/` paths, Hari's approval of the PR head satisfies both `main-protection` required reviewers and `gate-route.py` (`docs/agents/factory-merge-autonomy.md` "Gate routing").
   - `Parchwell.ArchitectureTests` (`WorkflowBudgetContractTests.cs` lines 25 to 41): counts `timeout-minutes: 360` (5) and `destroy-ephemeral` (4) in `scenario.yml`; `authorize` uses `timeout-minutes: 5` and no `destroy-ephemeral`, so this route passes unchanged.
   - `Parchwell.ArchitectureTests` (`WorkflowAuthenticationContractTests.cs` lines 79 to 103): updated in PR 2 (R2.3) so its exact `if:` line checks match the `authorize`-guarded expressions while keeping `conditions.Length == 5` and `EndsWith(" && " + NativeFactor)`.
2. **`Lifecycle verification` required check (`.github/workflows/dotnet-verification.yml` lines 381 to 467):**
   - `infra/scripts/lifecycle/check-offline.sh` lines 56 to 126 and 166 to 176 (`check_queue`, `expected_triggers`, `actionlint`): updated in PR 2 (`expected_triggers` and `required` concurrency list) and PR 3 (`check_scenario_dispatch_gate`); `run-name:` and `needs.authorize.outputs.authorized_attempt == github.run_attempt` are valid GitHub Actions syntax accepted by `actionlint` (existing `scenario-rehearsal.yml` line 2 uses `run-name:`).
   - `infra/scripts/tests/test_*.py` (line 443 of `dotnet-verification.yml`): updated in PR 2 and PR 3 under the standing fixture rule. Specifically, `infra/scripts/tests/test_c18_attribution_extract.py` (lines 126 to 133) and `infra/scripts/tests/test_judge_recount.py` (lines 544 to 551) read `next(iter(document['jobs'].values()))` on `scenario.yml`, so PR 2 updates both files to select job `probe` explicitly on `scenario.yml`; `infra/scripts/tests/test_tools_offline.py` (lines 138 to 143) has two minimal synthetic `parchwell-scenarios` fixtures that PR 3 updates under the standing fixture rule when `check_scenario_dispatch_gate` lands.
   - `infra/scripts/lifecycle/dispatch-state.py` (lines 137 to 205): reads Actions runs and job completion times for the 11 ephemeral workflows; adding job `authorize` is accepted without code changes (a gate-rejected run's `Authorize dispatch` completion time conservatively resets the 60-minute AKS idle timer without breaking `destroy-ephemeral` or hard safety rule 6).
   - `scripts/tests/test_azure_cli_session.py` (line 447 of `dotnet-verification.yml`, lines 1135 to 1144): checks the literal `Enable renewable serialized Azure CLI session` step in `scenario.yml`, which PR 2 does not alter.
   - `infra/scripts/phase/tests/test_workflow.py` (`B10AbruptWorkflowTests.BASE_WORKFLOWS` lines 1052 to 1059 and `without_h02` lines 387 to 399): updated in PR 1 (`dotnet-verification.yml` hash) and PR 2 (`cluster-smoke.yml`, `scenario.yml` hashes and `without_dispatch_budget_gate`).
   - `infra/scripts/phase/tests/test_storage_readiness_workflow.py` (lines 11 to 50): checks `apply-ephemeral` immediately followed by `check-dns` in each job; unchanged by adding the `authorize` job.
   - `infra/scripts/tests/test_log_format_variable.py` (lines 40 to 44): checks only `scenario.yml` `probe` sets `TF_VAR_eventhubs_legacy_log_format_enabled`; unchanged by adding `authorize`.
3. **`Codex review gate` required check (`.github/workflows/dotnet-verification.yml` lines 468 to 486):** checks completed Codex review on PR head; standard PR route.
4. **`docs-advisory.yml` (advisory, `npm run check:docs`):** checks punctuation, local links, ADR references, and `AGENTS.md` byte size (`<= 14085` bytes); PR 1 and PR 4 run `npm run check:docs` before cold review, and `AGENTS.md` is untouched.
5. **Downstream `parchwell-scenarios` GitHub environment:** verified live on `2026-12-30` (`branch_policy: main`, `wait_timer: 20`, no required reviewers). Pre-environment `authorize` runs outside the environment and exits before any `parchwell-scenarios` job starts.

### (e) Input sources of every check the plan defines

1. **`scripts/dispatch-budget-gate.py`:**
   - Independent fixed sources (Hari-only `H2` files on `main`): `scripts/repository.json` (`repository`, `owner_login`, `agent_login`); static constants in `scripts/dispatch-budget-gate.py` (`BATCH_SCENARIOS`, `REHEARSAL_GATED`, `REHEARSAL_WORKFLOW_SCENARIOS`, `REHEARSAL_WORKFLOW_PATH`, `AUTHORIZE_JOB_NAME`, `CONFIRMATION_MARKER`, `TRUSTED_ASSOCIATIONS`, and all pagination/size/timeout caps).
   - Independent runtime sources (GitHub Actions runner): `GITHUB_REPOSITORY`, `GITHUB_REF`, `GITHUB_EVENT_NAME`, `GITHUB_SHA`, `GITHUB_RUN_ID`, `GITHUB_RUN_ATTEMPT`, `GITHUB_WORKFLOW_REF`, `GITHUB_TOKEN`.
   - Caller request parameters (`--workflow`, `--issue-number`, `--scenario`, `--run-kind`): select ONLY which target is requested (`--workflow` is cross-checked against runtime `GITHUB_WORKFLOW_REF`); they never supply approval status, budget counts, or rehearsal membership.
   - Judged data (GitHub REST API issue/events/comments/reactions/runs/jobs): verified against independent `owner_login`, `agent_login`, `TRUSTED_ASSOCIATIONS`, `T_approved`, `CONFIRMATION_MARKER`, and `reaction.created_at >= comment.updated_at`.
   - Special note on `Parent items:` read from a child issue's body: this cannot accept unauthorized or over-budget data because (i) every listed parent must independently be open and carry an active `ready-for-agent` label event by `owner_login` with an unedited pre-approval `Dispatch budget:` naming the exact target, and (ii) consumed runs are counted across all non-gate-rejected runs of `(workflow, target)` on `main` since `T_window` regardless of child issue number, so pointing fake or duplicate child issues at a parent cannot authorize unlisted targets or multiply budget. Verified by `test_child_issue_cannot_double_spend_or_spoof_parent_budget`.
2. **`check_scenario_dispatch_gate` and `check_queue` in `infra/scripts/lifecycle/check-offline.sh`:**
   - Independent fixed sources: the filesystem filename `path.name`, the required concurrency dictionary and workflow allowlist, and the fixed `authorize` job / permissions / `needs` / `if:` rules hardcoded in `check-offline.sh`.
   - Judged data: YAML files under `.github/workflows/*.yml`. No judged workflow can choose a weaker rule from its own content (`test_check_scenario_dispatch_gate_rejects_every_bypass`).

### (f) Rule text moved out of startup files

- `none`. At base commit `902fa3eb5e2eb94b18f55feeb0bb46db940c1989`, `docs/engineering/startup-budgets.md` lists `docs/agents/factory.md`, `docs/agents/factory-control.md`, `docs/agents/factory-planning.md`, and `.agents/skills/control-session/SKILL.md` under `reads`. PR 4 narrows/revises existing dispatch and thumbs-up rules in place inside those files and adds the new `Dispatch budget:` field directly to `docs/agents/factory-planning.md` "Plan template". No existing rule text is deleted from any startup-counted file and relocated exclusively to a file outside any cell's `reads`.

---

## 10. Sources

- Official GitHub Docs, "Re-running workflows and jobs" (excluded successful jobs retain prior outputs; `github.run_attempt` increments per attempt), read `2026-12-30` via `search_web`.
- Official GitHub Docs, "Contexts reference" (`github.run_attempt` type is string), read `2026-12-30` via `search_web`.
- Official GitHub Docs, "Events that trigger workflows" (`workflow_dispatch` max 25 inputs; `run-name` supports `inputs` and `github` contexts), read `2026-12-30` via `search_web`.
- Official GitHub Docs, "Variables" (`GITHUB_WORKFLOW_REF` format `<owner>/<repo>/<path>@<ref>`), read `2026-12-30` via `search_web`.
- Official GitHub REST API Docs, "List issue events" and "List reactions for an issue comment" (`Issues: read` permission), read `2026-12-30` via `search_web`.
- Issue #618 wait-timer evidence and decisions: run `46177492258`, comments `7244115952`, `7244404713`, `7244620763`; live GitHub REST API reads on `2026-12-30`.
- Repository files at `main` commit `902fa3eb5e2eb94b18f55feeb0bb46db940c1989` (listed in Section 11).

---

## 11. Reading list

```reading-list
base 902fa3eb5e2eb94b18f55feeb0bb46db940c1989
change scripts/dispatch-budget-gate.py
change scripts/tests/test_dispatch_budget_gate.py
change docs/operations/dispatch-budget-gate.md
change .github/workflows/dotnet-verification.yml
change .github/workflows/scenario.yml
change .github/workflows/archive-smoke.yml
change .github/workflows/b10-abrupt-trial.yml
change .github/workflows/c06-static-smoke.yml
change .github/workflows/c14-fencing-smoke.yml
change .github/workflows/c18-stop-smoke.yml
change .github/workflows/cluster-smoke.yml
change .github/workflows/k02-cpu-smoke.yml
change .github/workflows/k03-heap-cluster-trial.yml
change .github/workflows/k03-memory-smoke.yml
change .github/workflows/k03-producer-smoke.yml
change .github/workflows/c05-throttle-extract.yml
change .github/workflows/c18-attribution-extract.yml
change .github/workflows/h02-client-lag.yml
change .github/workflows/h02-lag-log.yml
change .github/workflows/judge-recount.yml
change .github/workflows/published-inputs-smoke.yml
change infra/scripts/lifecycle/check-offline.sh
change infra/scripts/phase/tests/test_workflow.py
change infra/scripts/tests/test_archive_smoke_workflow.py
change infra/scripts/tests/test_c06_static_smoke_workflow.py
change infra/scripts/tests/test_c14_fencing_smoke_workflow.py
change infra/scripts/tests/test_c18_stop_smoke_workflow.py
change infra/scripts/tests/test_k02_cpu_smoke_workflow.py
change infra/scripts/tests/test_k03_heap_cluster_trial_workflow.py
change infra/scripts/tests/test_k03_memory_smoke_workflow.py
change infra/scripts/tests/test_k03_producer_smoke_workflow.py
change infra/scripts/tests/test_c05_throttle_extract.py
change infra/scripts/tests/test_c18_attribution_extract.py
change infra/scripts/tests/test_h02_client_lag.py
change infra/scripts/tests/test_h02_lag_log.py
change infra/scripts/tests/test_judge_recount.py
change infra/scripts/tests/test_published_inputs_smoke.py
change infra/scripts/tests/test_tools_offline.py
change tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowAuthenticationContractTests.cs
change docs/agents/factory.md
change docs/agents/factory-control.md
change docs/agents/factory-planning.md
change .agents/skills/control-session/SKILL.md
change docs/engineering/startup-budgets.md
change docs/adr/ADR-023.md
change docs/adr/review-map.md
change docs/operations/wait-timer-test.md
section AGENTS.md heading Hard safety rules
section docs/agents/factory.md heading Item lifecycle
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-control.md heading Scenario workflow dispatch
section docs/agents/factory-planning.md heading Plan template
section docs/agents/factory-merge-autonomy.md heading Merge autonomy
section docs/agents/merge-procedure.md heading Merge rule
section .agents/skills/control-session/SKILL.md heading Act or ask
section docs/adr/ADR-023.md lines 1-16
section docs/adr/review-map.md lines 20-48
section docs/adr/review-map.md lines 150-165
section scripts/tests/test_review_reading.py lines 1321-1378
section scripts/tests/test_docs_skip_gate.py lines 285-297
section scripts/tests/test_merge_group_reuse.py lines 644-648
section scripts/tests/test_azure_trigger_gate.py lines 1-20
section infra/scripts/tests/test_c18_attribution_extract.py lines 126-134
section infra/scripts/tests/test_judge_recount.py lines 544-552
section infra/scripts/tests/test_tools_offline.py lines 135-145
section infra/scripts/lifecycle/dispatch-state.py lines 137-205
section docs/operations/wait-timer-test.md lines 1-39
section docs/engineering/startup-budgets.md lines 1-20
section scripts/decision-log.py lines 15-30
section scripts/decision-log.py symbol confirmation
section scripts/repository-settings.py lines 1-50
section scripts/repository.json lines 1-5
section scripts/azure-trigger-gate.py symbol grants_id_token
section scripts/codex-review-gate.py lines 1-30
section scripts/docs-skip-gate.py symbol is_allowlisted_doc
section scripts/gate-route.py lines 1-30
section scripts/startup-bytes.py symbol run
section scripts/check-tests.py lines 1-30
section infra/scripts/phase/phase.py symbol require_rehearsal
section infra/scripts/lifecycle/check-offline.sh lines 56-126
section infra/scripts/phase/tests/test_workflow.py lines 118-160
section infra/scripts/phase/tests/test_workflow.py lines 375-405
section infra/scripts/phase/tests/test_workflow.py lines 1047-1065
section infra/scripts/phase/tests/test_storage_readiness_workflow.py lines 11-50
section infra/scripts/tests/test_log_format_variable.py lines 40-50
section scripts/tests/test_azure_cli_session.py lines 1135-1145
section tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowAuthenticationContractTests.cs lines 79-104
section tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowBudgetContractTests.cs lines 25-42
section .github/workflows/dotnet-verification.yml lines 350-385
section .github/workflows/dotnet-verification.yml lines 440-486
section .github/workflows/scenario.yml lines 1-130
section .github/workflows/scenario-rehearsal.yml lines 1-30
section .github/workflows/sweeper.yml lines 1-30
section .github/workflows/wait-timer-test.yml lines 1-25
section .github/workflows/docs-advisory.yml lines 1-20
section .github/workflows/b10-offline-image.yml lines 1-20
section .github/workflows/cleanup-wip-branches.yml lines 1-20
section .github/workflows/k03-heap-trial.yml lines 1-20
section scripts/mac-checks.sh lines 1-35
section scripts/mac-checks.sh lines 85-100
```

---

## 12. Open questions for Hari

None

---

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" whenever it needs to change a contract, a requirement, an enforced check, a failure code, or the scope of any pull request in this plan.
