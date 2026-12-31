# Dispatch budget gate

`scripts/dispatch-budget-gate.py` checks authorization, rehearsal prerequisites, and remaining run budget before a manual-dispatch workflow enters the `parchwell-scenarios` environment or acquires Azure OIDC credentials or secrets. It reads GitHub REST records with bounded pagination and fails closed on any missing, malformed, ambiguous, or out-of-budget input. It runs inside the pre-environment `authorize` job and writes nothing to GitHub.

This document defines the gate contract introduced for issue #1134 and linked to [ADR-023](../adr/ADR-023.md).

## Budget declaration syntax

Budget lines are parsed only outside Markdown fenced code blocks (backtick or tilde fences). Each budget line stands on its own line with optional leading or trailing horizontal whitespace.

Standard budget lines live in a trusted pre-approval item-plan comment (a comment whose first non-empty line does not start with `## Decision`, `## Approval`, `## Plan check`, or `## Control action`):

- No Azure workflow dispatches in the item plan: `Dispatch budget: none` (contributes 0 standard runs and cannot be mixed with another `Dispatch budget:` line in the same comment).
- Registered smoke: `Dispatch budget: workflow=scenario-smoke.yml target=<T> runs=<N>`
- Workflows other than `scenario-smoke.yml` and `scenario.yml`: `Dispatch budget: workflow=<workflow> runs=<N>`
- `scenario.yml`, non-batch scenario: `Dispatch budget: workflow=scenario.yml scenario=<scenario> runs=<N>`
- `scenario.yml`, batch scenario (`probe-batch`, `probe-batch-2`, `probe-batch-3`, `idle-observation`, `ledger-batch`): `Dispatch budget: workflow=scenario.yml scenario=<scenario> run_kind=<smoke|batch> runs=<N>`

Extra-run budget lines live in a trusted `## Decision` or `## Approval` comment on the dispatched issue itself and never on a parent issue. They use the prefix `Dispatch extra budget:` with the same `workflow=...` forms above. `Dispatch extra budget: none` is rejected as `malformed_budget_line`.

For a registered smoke, use `Dispatch extra budget: workflow=scenario-smoke.yml target=<T> runs=<N>`. Each key has its own standard and extra allowances, parent selection, counting window and consumed attempts. A legacy workflow-only smoke entry remains readable in a mixed plan but grants no runs and adds nothing to a targeted allowance. Without matching funds the gate returns `no_approved_budget`.

An extra-run comment counts toward `extra` only when it contains `Confirmation: thumbs-up required` on its own line and has a `+1` reaction from `owner_login` (defined in `scripts/repository.json`) with `reaction.created_at >= comment.updated_at`.

Field constraints:

- `<workflow>` matches `^[a-z0-9][a-z0-9._-]*\.yml$`.
- `<T>` must match the entire ASCII pattern `[a-z0-9][a-z0-9-]*`. Only `scenario-smoke.yml` accepts `target`. Budget parsing checks spelling so a retired key leaves unrelated budgets usable.
- `<scenario>` matches `^[A-Za-z0-9][A-Za-z0-9-]*$`.
- `<run_kind>` is `smoke` or `batch`. It is required when `<workflow>` is `scenario.yml` and `<scenario>` is a batch scenario, and forbidden otherwise on budget lines.
- `<N>` matches `^[1-9][0-9]*$`.
- Tokens are separated by single ASCII spaces in exact order (`workflow=...`, then `target=...` for `scenario-smoke.yml` or `scenario=...` for `scenario.yml`, then `run_kind=...` for batch `scenario.yml` scenarios only, then `runs=...`).

## CLI and environment contract

```text
python3 -I scripts/dispatch-budget-gate.py \
  --workflow <file.yml> \
  --issue-number <N> \
  [--target <T>] \
  [--scenario <S>] \
  [--run-kind <smoke|batch>] \
  [--github-output <path>] \
  [--step-summary <path>] \
  [--offline <dir>]
```

Only `scenario-smoke.yml` requires and accepts `--target <T>`. Supply the exact key in the checked-out [registry](../../charts/parchwell/scenario-registry.json) under `smokes`, including its suffix. The gate performs no trimming or case conversion. A repeated flag or a flag without an argument is a usage error.

On success the [smoke workflow](../../.github/workflows/scenario-smoke.yml) receives `target=scenario-smoke.yml:<T>` in the pass line and `authorized_target=<T>` as the final output line. Before either environment can start, the resolver requires the authorized key to be nonempty and equal to the original input. It resolves only the authorized key.

Required environment variables:

- `GITHUB_REPOSITORY`: must match `repository` in `scripts/repository.json`.
- `GITHUB_REF`: must equal `refs/heads/main`.
- `GITHUB_EVENT_NAME`: must equal `workflow_dispatch`.
- `GITHUB_SHA`: must be a 40-character lowercase hex commit SHA.
- `GITHUB_RUN_ID`: must be a positive integer.
- `GITHUB_RUN_ATTEMPT`: must be a positive integer.
- `GITHUB_WORKFLOW_REF`: must equal `<repository>/.github/workflows/<workflow>@refs/heads/main`.
- `GITHUB_TOKEN`: must be non-empty when `--offline` is not used.

Exit codes:

- `0`: all checks passed. Prints `dispatch_budget_gate=pass ...`, writes `authorized=true`, `authorized_attempt`, `budget_allowed`, `budget_used`, and `issue_number` to `--github-output`, and appends the pass line to `--step-summary`.
- `1`: check failed or could not complete. Prints `dispatch_budget_gate=fail reason=<code> workflow=<w> issue=<N>`, leaves `--github-output` untouched, and appends the fail line to `--step-summary`.
- `2`: CLI usage error.

## Failure codes

- `invalid_environment`: required runtime environment variable missing, malformed, or wrong repository.
- `non_main_ref`: `GITHUB_REF` is not `refs/heads/main`.
- `invalid_event`: `GITHUB_EVENT_NAME` is not `workflow_dispatch`.
- `workflow_ref_mismatch`: `GITHUB_WORKFLOW_REF` does not match `--workflow` on `refs/heads/main`.
- `invalid_issue_number`: `--issue-number` is not a positive integer.
- `invalid_target`: invalid `--workflow`, `--target`, `--scenario`, or `--run-kind` combination. A missing, invalid or unregistered smoke key, a missing or non-object `smokes` map for a smoke dispatch, or combining a smoke key with scenario or run-kind flags also fails here.
- `issue_not_open`: issue is closed or is a pull request.
- `invalid_parent_items`: malformed, duplicate, self-referencing, or oversized `Parent items:` line.
- `nested_parent_not_supported`: a parent issue carries its own `Parent items:` line.
- `parent_not_open`: a parent issue is closed or is a pull request.
- `parent_not_authorized`: a parent issue lacks active `ready-for-agent` approval by `owner_login`.
- `ambiguous_parent_budget`: more than one parent declares a budget for the same target.
- `malformed_budget_line`: invalid syntax on an inspected `Dispatch budget:` or `Dispatch extra budget:` line, or mixing `Dispatch budget: none` with another entry.
- `duplicate_budget_entry`: the same target appears more than once in one comment.
- `item_plan_edited_after_approval`: the newest trusted `Dispatch budget:` item-plan comment has `updated_at > T_approved`.
- `no_approved_budget`: total approved budget (`standard + extra`) is zero.
- `budget_exhausted`: consumed non-gate-rejected attempts plus this attempt exceed the total budget.
- `rehearsal_missing`: a rehearsal-gated target lacks a passing `main` `scenario-rehearsal.yml` run for `GITHUB_SHA`.
- `api_unavailable`: network failure, non-200 HTTP status, redirect, timeout, deadline breach, or response over 4 MiB.
- `invalid_api_response`: invalid JSON or unexpected field types.
- `pagination_limit_exceeded`: an endpoint still filled the final allowed page.
- `run_inspection_cap_exceeded`: job inspection exceeded 50 attempts.

## Rehearsal and counting rules

`scripts/dispatch-budget-gate.py` loads `REHEARSAL_GATED` directly from `charts/parchwell/scenario-registry.json` (entries with `"rehearsal": true`) using standard-library JSON parsing and fails closed (exit 2) if the registry is missing or malformed. A unit test in `scripts/tests/test_dispatch_budget_gate.py` enforces exact parity with `REHEARSAL_GATED` in `infra/scripts/phase/phase.py`. Five smoke/trial workflows also map directly to rehearsal targets (`c14-fencing-smoke.yml`, `k02-cpu-smoke.yml`, `k03-memory-smoke.yml`, `k03-producer-smoke.yml`, and `k03-heap-cluster-trial.yml`).

Run counting covers all `main` workflow runs at or after `T_window` (the earliest of `T_approved` when `standard > 0` and confirmed extra comment creation times) with `id < current_run_id`, plus prior attempts of `current_run_id`. A `scenario.yml` run is skipped only when its `display_title` matches `^Scenario ([A-Za-z0-9-]+) \((smoke|batch)\) issue #([1-9][0-9]*)$` and provably targets a different scenario (or a different `run_kind` for batch scenarios). Any unparseable title at or after `T_window` counts.

For `scenario-smoke.yml`, the gate skips an otherwise eligible earlier run only if its entire title matches `Scenario smoke \(([a-z0-9][a-z0-9-]*)\) issue #([1-9][0-9]*)` and the captured key differs. Issues can share a parent budget, so a different issue number alone never excludes a run. Missing, non-string and malformed titles count conservatively. Titles never grant authority. The gate reports `rehearsal=not_applicable` for this workflow. The smoke job retains its registry-driven rehearsal check.

An attempt is excluded as gate-rejected only when all its jobs pages are read, exactly one job named `Authorize dispatch` concluded `failure` or `cancelled`, and every other job concluded `skipped`.

## Pre-existing open issues

Open issues approved before `Dispatch budget:` was added to the item plan template receive `standard = 0`. They fail closed with `no_approved_budget` until Hari confirms a `Dispatch extra budget:` decision with a post-edit thumbs-up reaction, or approves a new item plan containing `Dispatch budget:`. There is no unbudgeted fallback.

## Offline directory layout

When `--offline <dir>` is passed, the script makes no network calls and reads JSON files under `<dir>`:

- `<dir>/issues/<N>.json`
- `<dir>/issues/<N>/events/page-<P>.json` (or `<dir>/issues/<N>/events.json` for page 1)
- `<dir>/issues/<N>/comments/page-<P>.json` (or `<dir>/issues/<N>/comments.json` for page 1)
- `<dir>/issues/comments/<comment_id>/reactions/page-<P>.json` (or `<dir>/issues/comments/<comment_id>/reactions.json` for page 1)
- `<dir>/actions/workflows/<workflow>/runs/page-<P>.json` (or `<dir>/actions/workflows/<workflow>/runs.json` for page 1)
- `<dir>/actions/runs/<run_id>/attempts/<attempt>/jobs/page-<P>.json` (or `<dir>/actions/runs/<run_id>/attempts/<attempt>/jobs.json` for page 1)
