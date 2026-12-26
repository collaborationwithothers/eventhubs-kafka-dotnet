# Merge-group reuse: contract-grade plan

Revision r2. Issue: [#1041](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1041). One pull request.

Changes since r1, all from [plan check 8094396888](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1041#issuecomment-8094396888):

- The G4 row of docs/agents/factory-merge-autonomy.md joins the scope (R18), because `check-jobs` checks that gate's result on a reused run.
- The unobserved issue-events read becomes open question 2.
- AC1 runs the hash test from its real folder.
- `check-jobs` names its environment values. The evidence for the jobs route and for the base-change events is corrected or added, and the reading list is completed.

When the merge queue is about to test exactly the files that already passed on the pull request, it will skip the heavy tests and name the run it relied on. Every gate that compares a change with `main` still runs, and any doubt runs the full suite. The change adds one script and its tests, and edits the verification workflow, its hash pin and the two documents that describe it.

Base commit: `565ff0ae627d0382d139c4bb1d5285e3d71e287e`.

## Goal and authority

Authority is the issue body. There is no `## Decision`, `## Approval` or authority-bearing `## Control action` (`python3 scripts/decision-log.py --issue 1041`, 2026-12-26, exit 0, none). Hari applied `ready-for-agent` on 2026-12-26 at 13:22:21 UTC. The body says:

> **Outcome**
>
> A pull request whose merge-group commit has exactly the same files as its already-passed head goes through the merge queue without repeating the heavy tests. Every other pull request is tested in the queue as it is today.
>
> **Acceptance criteria**
>
> - A hosted merge-group run whose files are identical to a passed pull request head skips the heavy tests, and the pull request merges.
> - The run states that it skipped them, and names the pull request run it relied on.
> - A merge-group run whose files differ from the pull request head in any way, including file mode, runs the full suite.
> - The full suite runs when the earlier run on that head failed, was cancelled, is still running, or cannot be found or read.
> - Only a run of this repository's own `.NET verification` workflow on that exact head counts as an earlier pass. A status with the same name from another source does not.
> - `Codex review gate`, and the gates that compare a change with `main`, still run on every merge group and can still block it.
> - All three required checks still report on every merge group. None stays pending.
> - Automated tests cover the identical, different and unreadable cases above.
> - No workflow trigger, ruleset setting or required check is changed.
> - No test is removed, weakened or skipped on pull requests.
> - The median duration of the skipped runs is reported from hosted runs, beside the 12.7 minute baseline.

The workflow and `scripts/` are class H2 (docs/agents/factory-merge-autonomy.md "Merge autonomy"), so Hari approves this plan and the pull request.

### Findings that shape the design

1. **A successful run may not have run the heavy tests.** Pull request run 49628951318 (2026-12-15) concluded `success` while `Terraform verification`, `Worker image smoke`, `Build-file gate` and `.NET tests` were `skipped`, because its change was docs-only. A pull request can be docs-only against one base branch and not against `main`. So the plan checks each job's conclusion, not only the run's.
2. **The run record does not show its base branch.** `pull_requests` was empty in all 200 newest `pull_request` runs read on 2026-12-26. The default `pull_request` types are `opened`, `synchronize` and `reopened` (S4), so moving a pull request to another base starts no new run. The plan therefore reads the pull request and its base-change events.
3. **Tree IDs decide "same files".** A git tree ID covers every path, content and mode, so equal tree IDs mean equal files. No diff is needed.
4. **The merge-group commit has the pull request head as its second parent.** `scripts/codex-review-gate.py` (`bind`) and `scripts/gate-route.py` (`bind`) already rely on this. `565ff0a` has second parent `486865d`, the head of #1040.

## Scope

May change:

| File | Change |
|---|---|
| `scripts/merge-group-reuse.py` | New: the decision, and the check of the gate jobs on a reused run |
| `scripts/tests/test_merge_group_reuse.py` | New: tests T1 to T20 |
| `.github/workflows/dotnet-verification.yml` | Wiring, R10 to R16 |
| `infra/scripts/phase/tests/test_workflow.py` | In `B10AbruptWorkflowTests`, only the `BASE_WORKFLOWS` hash of that workflow, and the comment above it, which gains "and the merge-group reuse of issue #1041" |
| `docs/engineering/dotnet-verification.md` | "Hosted CI and completion", R17 |
| `docs/agents/factory-merge-autonomy.md` | "Merge autonomy", only row G4 of the gate table, R18 |
| `items/1041/receipt.md` | New: acceptance evidence, if the implementer needs a file for it |

Must not change: any `on:` block; job names; the `codex-review-gate` and `build-file-gate` jobs; every step that calls `scripts/gate-route.py`; `scripts/docs-skip-gate.py`, `scripts/check-dotnet-matrix.py`, `scripts/gate-route.py`, `scripts/codex-review-gate.py` and their tests; anything under `tests/`; the ruleset; every other workflow.

docs/agents/pull-requests.md "Verification gates" step 3 needs no edit. It describes the check on the pull request's final head, where this plan changes nothing.

Size (estimate, 2026-12-26, basis: the 207-line `scripts/docs-skip-gate.py` and its test file, plus API reads): about 750 changed lines in 6 or 7 files.

## External contracts

### Command `decide`

`python3 -I scripts/merge-group-reuse.py decide [--repo <dir>] --github-output <file> --step-summary <file>`

Environment: `GITHUB_EVENT_NAME`, `GITHUB_REPOSITORY`, `GITHUB_SHA`, `GH_TOKEN`; optional `GITHUB_API_URL` (default `https://api.github.com`) and `GITHUB_SERVER_URL` (default `https://github.com`).

It prints one result line, appends the same line to the step summary, then appends one line to the output file. The output line comes last, so a crash leaves no output.

| Decision | Result line | Output line | Exit |
|---|---|---|---|
| Reuse | `merge-group-reuse: SKIP run=<id> attempt=<n> pr=<n> head=<sha> url=<server>/<repository>/actions/runs/<id>` | `reused_run_id=<id>` | 0 |
| Full suite | `merge-group-reuse: RUN reason=<reason>` | `reused_run_id=` | 0 |
| Usage error | stderr: `merge-group-reuse: error: <text>` | none | 2 |

Reasons, a closed list: `git-error`, `files-differ`, `binding-pull-request`, `base-changed`, `no-earlier-run`, `earlier-run-unexpected`, `earlier-run-not-passed`, `earlier-jobs-not-passed`, `api-error`.

### Command `check-jobs`

`python3 -I scripts/merge-group-reuse.py check-jobs --run-id <id> --step-summary <file> dotnet-tests=<result> worker-images=<result> build-file-gate=<result> mutation-qualification=<result>`

| Case | Output | Exit |
|---|---|---|
| All as required by R9 | `merge-group-reuse: heavy tests skipped; relied on pull request run <url>`, also in the step summary | 0 |
| Any other result | stderr, one line per job: `merge-group-reuse: job-result: <job> is '<result>', expected '<expected>'` | 1 |
| Missing, repeated or unknown job, or a run ID that is not a positive integer | stderr: `merge-group-reuse: error: <text>` | 2 |

`<url>` is built as in `decide`, from `GITHUB_REPOSITORY` and the optional `GITHUB_SERVER_URL`. A missing or malformed `GITHUB_REPOSITORY` is exit 2, with the same stderr line as the last row.

### Workflow output

Job `scope-gate` gains the output `reused_run_id`. It is empty unless a run is reused.

### GitHub REST reads

All are `GET` under `/repos/{GITHUB_REPOSITORY}`, with the headers `scripts/gate-route.py` (`make_get`) sends, except `User-Agent: parchwell-merge-group-reuse`.

| Read | Permission (S6) |
|---|---|
| `/commits/<head>/pulls?per_page=100` | `pull-requests: read` |
| `/issues/<number>/events?per_page=100&page=<n>` | `pull-requests: read` |
| `/actions/workflows/dotnet-verification.yml/runs?event=pull_request&head_sha=<head>&per_page=100` | `actions: read` |
| `/actions/runs/<id>/jobs?filter=latest&per_page=100` | `actions: read` |

## Requirements

The checks run in the order R1 to R7. The first one that fails gives the reason.

- **R1 Event.** WHEN the event is not `merge_group`, or a required environment value or argument is missing or malformed, THEN `decide` is a usage error.
- **R2 Files.** WHEN `HEAD` is not `GITHUB_SHA`, the commit does not have exactly 2 parents, or a git command fails, THEN `git-error`. WHEN the tree ID of the merge-group commit differs from the tree ID of its second parent (the head), THEN `files-differ`. Neither case makes an API request.
- **R3 Pull request.** WHEN the head is not the head of exactly one open pull request with base ref `main`, THEN `binding-pull-request`.
- **R4 Base.** WHEN that pull request has any `base_ref_changed` or `automatic_base_change_succeeded` event (S5), THEN `base-changed`.
- **R5 Earlier runs.** WHEN the list is empty, THEN `no-earlier-run`. WHEN any listed run has another `head_sha`, an `event` other than `pull_request`, a `path` other than `.github/workflows/dotnet-verification.yml`, or a `repository.full_name` other than `GITHUB_REPOSITORY`, THEN `earlier-run-unexpected`. WHEN any listed run does not have `status` `completed` and `conclusion` `success`, THEN `earlier-run-not-passed`. Otherwise the run with the highest `id` is selected.
- **R6 Earlier jobs.** WHEN any job of the selected run has a `conclusion` other than `success`, or a required job is absent, THEN `earlier-jobs-not-passed`. The required jobs are a constant in the script: `Docs skip gate`, `Worker image smoke`, `Build-file gate`, `Mutation runtime qualification`, `.NET verification`, `Lifecycle verification`, `Codex review gate`, `Terraform verification`, and at least one job whose name starts with `.NET tests (`. The earlier `.NET verification` job already proved that every test unit ran (`scripts/check-dotnet-matrix.py`), so the script does not repeat the unit list.
- **R7 Unreadable data.** WHEN a request returns a status other than 200, fails, returns JSON of the wrong shape or type, or lists a `total_count` that differs from the number of items returned, THEN `api-error`. The events read pages up to 50 pages, and a full 50th page is `api-error`. All reads together have 90 seconds, after which the reason is `api-error`. One request waits at most 30 seconds.
- **R8 Reuse.** WHEN R2 to R7 raise nothing, THEN `decide` prints `SKIP` and writes the selected run's ID.
- **R9 Gate jobs on a reused run.** `check-jobs` requires `skipped` for `dotnet-tests` and `worker-images`, and `success` for `build-file-gate` and `mutation-qualification`.

Workflow:

- **R10 Decision step.** `scope-gate` gains a last step `Decide merge-group reuse`, `id: reuse`, with `if: ${{ github.event_name == 'merge_group' && steps.classify.outputs.docs_only != 'true' }}`, `continue-on-error: true`, `GH_TOKEN: ${{ github.token }}` in its `env`, and a run line that calls `decide`. The job gains `permissions` of exactly `contents: read`, `actions: read` and `pull-requests: read`, and the output `reused_run_id: ${{ steps.reuse.outputs.reused_run_id }}`. WHEN the step fails for any reason, THEN the job still passes, the output is empty, and the full suite runs.
- **R11 Skipped jobs.** `dotnet-tests`, `worker-images` and `terraform-verification` run only when `needs.scope-gate.outputs.docs_only != 'true' && needs.scope-gate.outputs.reused_run_id == ''`.
- **R12 Mutation job.** `Install pinned offline tools` and `Qualify verifier mutation runtime` in `mutation-qualification` gain `&& needs.scope-gate.outputs.reused_run_id == ''`. Its G3 step is unchanged.
- **R13 Aggregate job.** In `dotnet-verification`, `Download verification reports` and `Check every test project passed` take the condition `!cancelled() && (needs.scope-gate.result != 'success' || (needs.scope-gate.outputs.docs_only != 'true' && needs.scope-gate.outputs.reused_run_id == ''))`. A new last step `Check gate jobs on a reused run` runs `check-jobs` with `if: ${{ !cancelled() && needs.scope-gate.result == 'success' && needs.scope-gate.outputs.docs_only != 'true' && needs.scope-gate.outputs.reused_run_id != '' }}`. So a failed `Build-file gate` or G3 still fails the required check. Every other step of the job runs as today.
- **R14 Lifecycle job.** Each step of `lifecycle-verification` whose condition is `needs.scope-gate.result == 'success' && needs.scope-gate.outputs.docs_only != 'true'` gains `&& needs.scope-gate.outputs.reused_run_id == ''`. `Upload failed pinned-tool installation log` may stay as it is. A new last step `Report reused lifecycle run`, with `if: ${{ needs.scope-gate.result == 'success' && needs.scope-gate.outputs.docs_only != 'true' && needs.scope-gate.outputs.reused_run_id != '' }}`, prints `Lifecycle verification skipped; relied on pull request run <url>` and appends it to the step summary. The job has no checkout in that case, so the step uses only shell and the `github` context, and receives values through `env`.
- **R15 Script tests.** `dotnet-verification` gains a step `Test the merge-group reuse decision`, directly after `Test the docs skip gate`, that runs `python3 -I -m unittest discover -s scripts/tests -p test_merge_group_reuse.py -v`. It has no condition.
- **R16 Hash pin.** The `BASE_WORKFLOWS` value is the SHA-256 of the final workflow file.
- **R17 Document.** docs/engineering/dotnet-verification.md "Hosted CI and completion" states: when a merge group reuses an earlier run; what is skipped and what still runs; that any doubt runs the full suite; the reasons; and the added permissions of `scope-gate`. Its sentence on what makes `.NET verification` fail names the reuse case.
- **R18 Gate table.** In docs/agents/factory-merge-autonomy.md "Merge autonomy", row G4, the text "`.NET verification` checks its result via `scripts/check-dotnet-matrix.py` (condition 1)" becomes "`.NET verification` checks its result via `scripts/check-dotnet-matrix.py`, or via `scripts/merge-group-reuse.py check-jobs` on a merge group that reuses an earlier run (condition 1)". Nothing else in that file changes.

## Invariants and safety rules

- On `pull_request`, `push` and `workflow_dispatch` the output is always empty, so those runs do exactly what they do today.
- G2, G3, G4, G5 and `Codex review gate` run on every merge group. No condition in this plan touches their steps.
- All three required checks still start on every merge group. `dotnet-verification` keeps `if: always()`, `lifecycle-verification` keeps `if: ${{ !cancelled() }}`, and `codex-review-gate` is unchanged.
- The script writes nothing to GitHub, runs no file from the pull request, and never prints the token or a response body.
- The new permissions are read-only. No job gains an Azure identity, and no trigger changes (AGENTS.md hard safety rules 8 and 9).
- A pull request that changes the decision script changes `/scripts/`, so it needs Hari's approval.

## Existing tests

No existing test is expected to need a change other than R16's hash. Wiring tests that read this workflow, and must pass unchanged: `test_docs_skip_gate.py` (t14), `test_gate_route.py`, `test_check_verifier_tests.py` (t50), `test_azure_trigger_gate.py` (t29), `test_mutation_gate_inputs.py` (t17), `test_codex_review_gate.py`, `test_run_mutation_tests.py`, `infra/scripts/tests/test_tools_offline.py` and `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py`.

If a new check does reject an existing fixture, the implementer does exactly one of these: (a) change the fixture so that it passes, keeping every assertion and the boundary it exercises; or (b) where invalid input is the test's purpose, keep the input and change the expected values to exactly what this plan's checks produce. Removing a case, loosening an assertion or changing a check is not allowed. The PR implementation notes list each change and the check that forces it.

## Test map

All tests are in `scripts/tests/test_merge_group_reuse.py` and use only the standard library. T1 to T16 run the script as a child process against a real temporary git repository and a local HTTP server given by `GITHUB_API_URL`. The valid world is: merge commit `C` with parents `M` and `H` and the tree of `H`; pull request 7, open, base `main`, head `H`, no base-change event; one run, `id` 100, `run_attempt` 1; and the 8 required jobs plus `.NET tests (A)`, all `success`.

| Test | Covers | Input | Expected |
|---|---|---|---|
| T1 | R8 | Valid world | Exit 0; line `merge-group-reuse: SKIP run=100 attempt=1 pr=7 head=<H> url=https://github.com/o/r/actions/runs/100`; output `reused_run_id=100`; summary holds the line |
| T2 | R2 | `M` changes a file that `H` does not have | `RUN reason=files-differ`; output `reused_run_id=`; 0 requests |
| T3 | R2 | `C` and `H` differ only in one file's mode, 100644 and 100755 | `files-differ`; 0 requests |
| T4 | R2 | `C` with 1 parent; `C` with 3 parents; `GITHUB_SHA` not `HEAD` | `git-error` each; 0 requests |
| T5 | R3 | No pull request; pull request closed; base `other`; head another SHA; two matches | `binding-pull-request` each |
| T6 | R4 | Event `base_ref_changed`; event `automatic_base_change_succeeded`; `base_ref_changed` as item 101, on page 2 | `base-changed` each |
| T7 | R4 | Events `labeled` and `added_to_merge_queue` only | `SKIP run=100` |
| T8 | R5 | Empty run list with `total_count` 0 | `no-earlier-run` |
| T9 | R5 | One run each: `completed` with `failure`, `cancelled`, `skipped`, `timed_out`; `in_progress` with null; `queued` with null | `earlier-run-not-passed` each |
| T10 | R5 | Runs 100 `success` and 101 `failure`; then 100 `failure` and 101 `success`; then both `success` | `earlier-run-not-passed`; `earlier-run-not-passed`; `SKIP run=101` |
| T11 | R5 | One field wrong each: `head_sha`; `event` `push`; `path` `.github/workflows/other.yml` with `name` `.NET verification`; `repository.full_name` `x/r` | `earlier-run-unexpected` each |
| T12 | R6 | The docs-only shape of run 49628951318: run `success`, 4 heavy jobs `skipped` | `earlier-jobs-not-passed` |
| T13 | R6 | Each of the 8 required jobs absent in turn; no `.NET tests (` job; one extra job `failure` | `earlier-jobs-not-passed` each |
| T14 | R7 | For each of the 4 routes: status 403, 404 and 500; body not JSON; wrong JSON type. For the runs and jobs routes: `total_count` one above the items returned | `api-error` each |
| T15 | R7 | Connection refused; the 50th events page is full; the total deadline has passed (in-process, with a replaced clock) | `api-error` each |
| T16 | R1 | Event `pull_request`, `push`, `workflow_dispatch` and unset; `GH_TOKEN` unset; `GITHUB_SHA` `abc` | Exit 2; stderr starts `merge-group-reuse: error: `; output file empty |
| T17 | R9 | `skipped`, `skipped`, `success`, `success` with run 100 | Exit 0; the line names `https://github.com/o/r/actions/runs/100`; summary holds it |
| T18 | R9 | Each job in turn with `failure`, `cancelled`, and the other valid value (`success` for `skipped` and the reverse); then a missing, a repeated and an unknown job; run ID `0` and empty; `GITHUB_REPOSITORY` unset | Exit 1 with that job's `job-result` line; exit 2 for the rest |
| T19 | R10 to R15 | The workflow text | Each condition, permission, output and step position of R10 to R15 is present. The jobs and steps that R11 to R14 name are the only ones that mention `reused_run_id`, besides `scope-gate` |
| T20 | R6 | The workflow's `name:` value of every job | Equals the script's required job names plus the `.NET tests (` job, so a renamed or added job fails here instead of turning reuse off unnoticed |

R16 is covered by the existing hash test in `infra/scripts/phase/tests/test_workflow.py`. R17 and R18 have no test; the cold review checks them.

## Deployment assumptions

| Assumption | Evidence |
|---|---|
| The workflow token can list runs and jobs with `actions: read` | S6 lists both routes under "Actions", read. With that permission, the scheduled sweeper reads the runs route and the per-attempt jobs route `/actions/runs/<id>/attempts/<n>/jobs` (`.github/workflows/sweeper.yml` lines 6 to 9; `infra/scripts/lifecycle/dispatch-state.py`, `lookup`). Its run 51953141574 on `565ff0a` succeeded on 2026-12-26. Fresh connections, normal load |
| The workflow token can read a commit's pull requests in a merge group | `Codex review gate` makes the same read with `pull-requests: read`, and passed in merge-group run 51937049092 on 2026-12-26 |
| The issue-events route returns base changes | On 2026-12-26 it returned `base_ref_changed` for #71 (event 33425053398) and `automatic_base_change_succeeded` for #423 (event 35652087903) |
| A finished run is listed under its head with `event=pull_request` | On 2026-12-26 the exact query returned one completed, successful run for each of the 8 newest merge-group heads read, for example 51935716895 for `486865d` |
| A rerun lists every job under `filter=latest` | Runs 51745882925, 50690258579 and 48427616103, each at attempt 2, listed 18 of 18 jobs |
| A failed step with `continue-on-error: true` does not fail its job | S3 |
| A job skipped by its `if` gives `needs.<job>.result` the value `skipped` | Docs-only runs show the job conclusion `skipped` (49628951318). If the value differed, `check-jobs` would fail and block the merge, not pass it |

One more assumption waits for Hari: open question 2. The implementing pull request tests all of these together: its own merge-group run executes the new wiring (AC2). Nothing here touches Azure.

## Routes the plan depends on

| Route on `main` at `565ff0a` | Why it accepts the change |
|---|---|
| `.NET verification`: wiring tests listed under "Existing tests" | t14 needs `docs_only != 'true'` in each guarded step, which every new condition keeps, and fixed neighbours that R13 to R15 do not split. `test_gate_route.py` needs the two aggregate steps directly after the gates and an unchanged run line; R13 edits only their `if` |
| `.NET verification`: `scripts/azure-trigger-gate.py` | It rejects a workflow that reaches Azure on a pull request or merge-group trigger. The change adds no Azure use |
| `.NET verification`: G2, G3, G5; `Build-file gate`: G4 | The change touches nothing under `tests/`, no mutation input and no build file |
| `Lifecycle verification`: `check-offline.sh` (`check_workflows`, `actionlint`) | Triggers are unchanged and no `id-token` is added; AC1 runs `actionlint` |
| `Lifecycle verification`: `infra/scripts/tests`, where `test_phase_bridge.py` loads the phase tests that hold the hash pin | R16 updates the pin |
| Startup budgets (`scripts/startup-bytes.py check`) | No file this plan changes is in a `reads` list of docs/engineering/startup-budgets.md; the check passes on the base commit |
| `main-protection` ruleset | Read on 2026-12-26: the three required contexts are job names this plan keeps, with GitHub Actions as their source |

## Acceptance commands and evidence

| ID | Command or read | Evidence |
|---|---|---|
| AC1 | `python3 -I -m unittest discover -s scripts/tests -p 'test_*.py'`; `python3 -m unittest discover -s infra/scripts/phase/tests -p test_workflow.py`; `actionlint .github/workflows/dotnet-verification.yml`; `git diff origin/main -- .github/workflows/dotnet-verification.yml` | All pass; the diff shows no change to `on:`, to `codex-review-gate`, to `build-file-gate` or to a `gate-route.py` step |
| AC2 | The implementing pull request's own merge-group run | If its files equal the head's: `SKIP` naming the pull request run, the three heavy jobs `skipped`, the three required checks `success`, and the pull request merged. If they differ: `RUN reason=files-differ` and a full run; AC3 then supplies the skip evidence |
| AC3 | After merge: the runs under "Deferred work" | The table that section names |

## Deferred work

**Median duration of skipped runs.** It cannot be measured before the change is on `main`, because each measurement is a hosted merge-group run.

- Not on a verdict path. It blocks closing issue #1041, not the merge.
- Responsible: the control session of the issue.
- Work: read the first 5 merge-group runs after the merge whose `Docs skip gate` prints `SKIP`. The implementing pull request's own run counts if it skipped. Read nothing beyond them.
- Evidence: one comment on the issue with each run ID, the pull request run it relied on, its duration (`updated_at` minus `run_started_at`), and the median by script, beside the issue's 12.7 minute baseline. The comment also links one run with `reason=files-differ` that ran the full suite, if one exists by then.
- Cap: 14 days after the merge. Exhaustion action: record the gap and continue, reporting the runs that exist and their count.

Expected result, an estimate of 2026-12-26: about 2 to 3 minutes. Basis: the issue's 1.9 minute median for the 13 short runs, plus the `Build-file gate` job, which took 20 seconds in run 51937049092 and runs in parallel.

## Plan-check questions

- **(a) Effort that scales with an unknown number.** Only the deferred measurement: 5 runs, 14 days.
- **(b) Stricter or broader than the outcome.** Never broader. Stricter in five cases, each of which runs the full suite: a pull request whose base was ever changed (finding 2); a head with several runs where any did not pass, because "the earlier run" is then ambiguous (0 of the 200 newest pull request runs shared a head); a run whose heavy jobs did not all pass or were skipped (finding 1); more than 100 listed runs or jobs; and reads that take longer than 90 seconds. The heavy tests are the jobs and steps of R11 to R14. The Python gate tests in `.NET verification` still run: that whole job took 134 seconds in run 51937049092.
- **(c) Dependencies outside `main` and this pull request.** GitHub's REST API and Actions behaviour only, listed under "Deployment assumptions".
- **(d) Routes.** See "Routes the plan depends on".
- **(e) Inputs of each check.** `decide`: the commit from `GITHUB_SHA`; the parents and trees from git; the repository from `GITHUB_REPOSITORY`; the workflow file name, event, base ref, blocked event names and required job names from constants in the script; pull request, events, runs and jobs from the GitHub API. The run list is judged against the head from git, not against a value in the list. `check-jobs`: expected results from constants, and actual results from the `needs` context. No check takes its expected value from the data it judges.
- **(f) Rule text moved out of a startup file.** none.

## Sources

Read on 2026-12-26 with a web fetch tool, except where a repository read is named.

- S1. https://docs.github.com/en/rest/actions/workflow-runs "List workflow runs for a workflow": file name as `workflow_id`; `event`, `head_sha` and `per_page` (max 100).
- S2. https://docs.github.com/en/rest/actions/workflow-jobs "List jobs for a workflow run": "`latest` returns jobs from the most recent execution of the workflow run"; the `conclusion` values.
- S3. https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions `permissions` ("all of those that are not specified are set to `none`") and `jobs.<job_id>.steps[*].continue-on-error`.
- S4. https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows `pull_request` (default types; `GITHUB_SHA` is the merge branch commit) and `merge_group`.
- S5. https://docs.github.com/en/rest/using-the-rest-api/issue-event-types `base_ref_changed`, `automatic_base_change_succeeded`: both in the issue events API.
- S6. https://docs.github.com/en/rest/authentication/permissions-required-for-github-apps sections "Actions" and "Pull requests": the four routes, each read.
- S7. https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/troubleshooting-required-status-checks "Handling skipped but required checks".
- Live reads through `gh api` on 2026-12-26: runs 51937049092, 51935716895, 49628951318, 50622758664, 51953141574, 51745882925, 50690258579 and 48427616103; the 200 newest `pull_request` runs of `dotnet-verification.yml`; `GET /repos/{owner}/{repo}/rules/branches/main`.

## Reading list

```reading-list
base 565ff0ae627d0382d139c4bb1d5285e3d71e287e
change scripts/merge-group-reuse.py
change scripts/tests/test_merge_group_reuse.py
change .github/workflows/dotnet-verification.yml
change infra/scripts/phase/tests/test_workflow.py
change docs/engineering/dotnet-verification.md
change docs/agents/factory-merge-autonomy.md
change items/1041/receipt.md
section .github/workflows/dotnet-verification.yml lines 1-519
section infra/scripts/phase/tests/test_workflow.py lines 925-940
section docs/engineering/dotnet-verification.md heading Hosted CI and completion
section AGENTS.md heading Hard safety rules
section scripts/decision-log.py symbol main
section scripts/factory-baseline.py lines 1105-1125
section scripts/issue-context.py lines 322-340
section docs/agents/pull-requests.md heading Verification gates
section docs/agents/factory-merge-autonomy.md heading Merge autonomy
section docs/agents/factory-implementation.md heading Ruleset
section scripts/docs-skip-gate.py lines 1-207
section scripts/gate-route.py symbol make_get
section scripts/gate-route.py symbol bind
section scripts/codex-review-gate.py symbol bind
section scripts/check-dotnet-matrix.py symbol run
section scripts/azure-trigger-gate.py symbol main
section scripts/startup-bytes.py symbol main
section scripts/tests/test_docs_skip_gate.py symbol DocsSkipGateTests.test_t14_workflow_contract_wiring
section scripts/tests/test_gate_route.py symbol WorkflowContractTests.violations
section scripts/tests/test_check_verifier_tests.py symbol ErrorAndWiringTests.test_t50_workflow_wiring
section scripts/tests/test_azure_trigger_gate.py symbol WiringTests.test_t29_wiring
section scripts/tests/test_mutation_gate_inputs.py symbol WorkflowStepTests.test_t17_step_text_and_placement
section scripts/tests/test_codex_review_gate.py symbol WorkflowContractTests.test_workflow_job_contract
section scripts/tests/test_run_mutation_tests.py symbol RunnerTests.test_workflow_runs_runner_unit_tests
section infra/scripts/tests/test_phase_bridge.py symbol load_tests
section docs/engineering/startup-budgets.md lines 1-60
section infra/scripts/tests/test_tools_offline.py symbol ToolsOfflineTests.run_workflow_installer
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py symbol RequiredCheckIntegrationTests
section infra/scripts/lifecycle/check-offline.sh lines 74-150
section infra/scripts/lifecycle/dispatch-state.py symbol lookup
section .github/workflows/sweeper.yml lines 1-20
```

## Open questions for Hari

1. **Do you accept this remaining risk by name: a forged earlier run?** GitHub's run record does not show which base branch a run was made against (finding 2). Someone with write access could open a second pull request from the same head into their own branch, where the workflow file is changed to do nothing, and get a "successful" run. R5 blocks this while the real run exists, because every run on the head must have passed. R4 blocks it when the real pull request's base was moved. It works only if the real run is also deleted or never started. The gates and `Codex review gate` would still run, so only the heavy tests could be avoided. My inference, not tested: the same person could already forge a required check on the merge-group commit in a similar way, so this adds no new kind of exposure. Recommendation: accept.
2. **Do you accept this risk by name: the workflow token may be refused the issue-events read?** GitHub lists the route under "Pull requests", read (S6), which is the permission the plan grants. No workflow on `main` makes this read, so no run record can show it. The searches: `git grep` at the base commit finds callers only in `scripts/factory-baseline.py` and `scripts/issue-context.py`, which no workflow runs against GitHub (plan check 8094396888, finding 3). If the read is refused, every merge group reports `api-error` and runs the full suite. That is safe, but the time is not saved, and it shows first in the implementing pull request's own merge-group run. Recommendation: accept.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope.
