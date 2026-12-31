# Dispatch budget gate

`scripts/dispatch-budget-gate.py` checks authorization, rehearsal prerequisites, and remaining run budget before a manual-dispatch workflow enters the `parchwell-scenarios` environment or acquires Azure OIDC credentials or secrets. It reads GitHub REST records with bounded pagination and fails closed on any missing, malformed, ambiguous, or out-of-budget input. The combined workflows run it twice, in `qualify` and `authorize`. Other callers run it once in `authorize`. Both jobs precede environment access.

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
- `<T>` must match the entire ASCII pattern `[a-z0-9][a-z0-9-]*`. Only `scenario-smoke.yml` accepts `target`. The single-stage parser checks spelling only. Both combined stages also require each scoped smoke key in a budget declaration to exist in the pinned registry. A retired key can therefore block a mixed plan, including an inherited grant.
- `<scenario>` matches `^[A-Za-z0-9][A-Za-z0-9-]*$`.
- `<run_kind>` is `smoke` or `batch`. It is required when `<workflow>` is `scenario.yml` and `<scenario>` is a batch scenario, and forbidden otherwise on budget lines.
- `<N>` matches `^[1-9][0-9]*$`.
- Tokens are separated by single ASCII spaces in exact order (`workflow=...`, then `target=...` for `scenario-smoke.yml` or `scenario=...` for `scenario.yml`, then `run_kind=...` for batch `scenario.yml` scenarios only, then `runs=...`).

## CLI and environment contract

```text
python3 -I scripts/dispatch-budget-gate.py \
  [--stage <preflight|authorize>] \
  --workflow <file.yml> \
  --issue-number <N> \
  [--target <T>] \
  [--scenario <S>] \
  [--run-kind <smoke|batch>] \
  [--github-output <path>] \
  [--step-summary <path>] \
  [--offline <dir>]
```

Only `scenario-smoke.yml` requires and accepts `--target <T>`. Supply the exact key in the checked-out [registry](../../charts/parchwell/scenario-registry.json) under `smokes`, including its suffix. The gate performs no trimming or case conversion. Repeating `--target` or omitting its argument is a usage error.

On successful authorization the [smoke workflow](../../.github/workflows/scenario-smoke.yml) receives `target=scenario-smoke.yml:<T>` in the pass line and `authorized_target=<T>` as the final output line. Before either environment can start, the resolver requires the authorized key to be nonempty and equal to the original input. It resolves only the authorized key.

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

- `0`: the requested stage passed. The gate prints `dispatch_budget_gate=pass ...`, writes the stage outputs below to `--github-output` and appends the pass line to `--step-summary`.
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
- `rehearsal_missing`: required qualification evidence is missing.
- `rehearsal_invalid`: qualification, report or binding failed verification.
- `invalid_registry`: staged registry validation failed. Failure to load the initial registry at import exits 2.
- `rerun_forbidden`: the combined workflow requires a fresh dispatch.
- `grant_after_dispatch`: the run predates a contributing grant.
- `grant_changed`: the approval basis differs between stages.
- `history_unknown`: inconsistent or incomplete run, attempt or job history prevents accounting.
- `api_unavailable`: network failure, non-200 HTTP status, redirect, timeout, deadline breach, or response over 4 MiB.
- `invalid_api_response`: invalid JSON or unexpected field types.
- `pagination_limit_exceeded`: an endpoint still filled the final allowed page.
- `run_inspection_cap_exceeded`: job inspection exceeded 50 attempts.

## Rehearsal and counting rules

The [combined workflows](rehearsal.md#the-gate) require an explicit stage in Actions. Both stages compare the typed `DISPATCH_INPUTS` with the original `GITHUB_EVENT_PATH` inputs, applying declared defaults and normalizing boolean strings. They verify the CLI selection, positive decimal `GITHUB_RUN_NUMBER`, dispatch identity and [registry](../../charts/parchwell/scenario-registry.json) at the checked-out commit. Only attempt 1 can proceed. A smoke needs its confirmation and a registered target. A dedicated workflow uses its filename stem as the registry key and keeps its own workflow budget.

1. `--stage preflight` returns only `checked_attempt`, `required`, `rehearsal_scenario`, `route_sha256` and `grant_sha256`. No run is reserved. The route binds repository, workflow, issue, typed inputs, execution scenario, rehearsal prerequisite, commit, run ID and attempt.
2. `--stage authorize` reconstructs that route and verifies `QUALIFICATION` (the JSON value of `needs.qualify`) and the files in `PROOF_DIR`. It reads the approvals and consumption again. Authorization returns `authorized=true`, `authorized_attempt`, `budget_allowed`, `budget_used` including this attempt, and `issue_number`. Combined workflows also receive `route_sha256` and `proof`, the base64 binding or `none` for direct execution. The generic smoke also receives `authorized_target`.

Both stages check the open issue and parents, approval events, trusted comments and confirmations. Original run creation must be at or after every contributing approval and each extra's first valid confirmation after its last edit. The grant digest covers each positive contribution's issue, comment, edit time, allowance, window start and effective time in issue and comment order. A replacement grant of equal size changes the digest. Keep the earliest contributing standard approval or extra comment creation as the inclusive history cutoff. To reallocate an unused workflow-wide smoke balance, Hari must retire the old allocation and confirm a scoped extra in the same decision. Retain historical use. The gate grants no additional rehearsal attempts.

The combined gate reads all branches to check run-number continuity through the cutoff, then counts applicable `main` attempts across issues. It compares the listing with original run records, attempts and job inventories. A queued first attempt with a higher number can wait behind the current holder. Earlier unfinished runs, competing ownership and gaps block admission. Completed higher numbers count too.

Only an exact title for a different scenario, batch kind or registered smoke key can exclude that target. Strip the `V2 ` prefix once for this comparison. Ambiguous titles cannot prove a different target. On a V2 attempt, a successful `Authorize dispatch` costs one Azure run, even if the workload never starts or cleanup fails. A failed, cancelled or skipped authorization costs zero when the complete inventory confirms all downstream jobs skipped and no contradictory execution. A later rejection cannot erase an earlier debit. For older titles, the gate excludes a rejected attempt only when the sole `Authorize dispatch` job failed or was cancelled and every other job skipped. Workflows outside this migration retain their original run-ID accounting.

## Pre-existing open issues

Open issues approved before `Dispatch budget:` was added to the item plan template receive `standard = 0`. They fail closed with `no_approved_budget` until Hari confirms a `Dispatch extra budget:` decision with a post-edit thumbs-up reaction, or approves a new item plan containing `Dispatch budget:`. There is no unbudgeted fallback.

## Offline directory layout

When `--offline <dir>` is passed, the script makes no network calls and reads JSON files under `<dir>`:

- `<dir>/issues/<N>.json`
- `<dir>/issues/<N>/events/page-<P>.json` (or `<dir>/issues/<N>/events.json` for page 1)
- `<dir>/issues/<N>/comments/page-<P>.json` (or `<dir>/issues/<N>/comments.json` for page 1)
- `<dir>/issues/comments/<comment_id>/reactions/page-<P>.json` (or `<dir>/issues/comments/<comment_id>/reactions.json` for page 1)
- `<dir>/actions/workflows/<workflow>/runs/page-<P>.json` (or `<dir>/actions/workflows/<workflow>/runs.json` for page 1)
- `<dir>/actions/runs/<run_id>.json`
- `<dir>/actions/runs/<run_id>/attempts/<attempt>.json`
- `<dir>/actions/runs/<run_id>/attempts/<attempt>/jobs/page-<P>.json` (or `<dir>/actions/runs/<run_id>/attempts/<attempt>/jobs.json` for page 1)
