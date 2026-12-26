# Push reuse: contract-grade plan

Revision r1. Issue: [#1042](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1042). One pull request.

When a push to `main` brings a commit that the merge queue already passed, the push run will skip the heavy tests and name the merge-group run it relied on. Any other commit, and any doubt, runs the full suite as today. The change extends the merge-group reuse script of #1041 and its tests, and edits the verification workflow, its hash pin and the document that describes it.

Base commit: `213b0569060824459f737b712d0c07781ef81f7e`.

## Goal and authority

Authority is the issue body. There is no `## Decision`, `## Approval` or authority-bearing `## Control action` (`python3 scripts/decision-log.py --issue 1042`, 2026-12-26, exit 0, none). Hari applied `ready-for-agent` on 2026-12-26 at 16:19:15 UTC. The body says:

> **Outcome**
>
> A push to `main` does not repeat the heavy tests when the merge queue has already passed that exact commit. A commit that reached `main` any other way is still tested in full.
>
> **Acceptance criteria**
>
> - A hosted push run for a commit that passed in the merge queue skips the heavy tests and succeeds.
> - The run states that it skipped them, and names the merge-group run it relied on.
> - A push of a commit with no successful merge-group run, such as a merge made without the queue, runs the full suite unless the existing documentation-only rule applies.
> - The full suite runs when the merge-group run failed, was cancelled, is still running, or cannot be found or read.
> - Only a merge-group run of this repository's own `.NET verification` workflow on the exact same commit SHA counts.
> - A manual dispatch still runs the full suite.
> - Automated tests cover the passed, missing, failed and unreadable cases above.
> - No workflow trigger, ruleset setting or required check is changed.
> - Behaviour on pull requests and merge groups is unchanged by this issue.

The workflow, `scripts/` and `docs/engineering/` are class H2 (docs/agents/factory-merge-autonomy.md "Merge autonomy"), so Hari approves this plan and the pull request.

### Findings that shape the design

1. **The merge queue pushes the commit it tested.** Of the 278 push runs created from 2026-11-28 to 2026-12-26, 216 had a successful merge-group run on the same SHA, 2 had a failed one and 60 had none. No SHA had more than one merge-group run. (Counted by script from the runs API on 2026-12-26. The issue's own count, 215 of 260, was made earlier.)
2. **The merge-group run is finished when the push run starts.** In all 216 cases the merge-group run's `updated_at` was before the push run's `created_at`. The smallest gap was 4 seconds.
3. **A successful merge-group run has one of three shapes.** The job conclusions, read on 2026-12-26:

   | Shape | Example run | `.NET tests`, `Worker image smoke`, `Terraform verification` | `Build-file gate` | Step `Check gate jobs on a reused run` |
   |---|---|---|---|---|
   | Full | 51937049092 | `success` | `success` | not present before #1041; `skipped` by its condition since |
   | Reused a pull request run (#1041) | 51971669552 | `skipped` | `success` | `success` |
   | Docs-only | 51829072142 | `skipped` | `skipped` | not present before #1041; `skipped` by its condition since |

   So a run conclusion of `success` does not show that heavy tests passed. The plan checks the jobs.
4. **The wiring exists.** Since #1041, every heavy job and step already skips when `scope-gate` outputs a `reused_run_id`. Only the decision step's condition, the decision itself and two messages are specific to merge groups.

## Scope

May change:

| File | Change |
|---|---|
| `scripts/merge-group-reuse.py` | The push decision (R1 to R6) and the message of `check-jobs` (R7) |
| `scripts/tests/test_merge_group_reuse.py` | Tests P1 to P12, and the two changes under "Existing tests" |
| `.github/workflows/dotnet-verification.yml` | Only the `if` of step `Decide merge-group reuse` (R8) and the step `Report reused lifecycle run` (R9) |
| `infra/scripts/phase/tests/test_workflow.py` | In `B10AbruptWorkflowTests`, only the `BASE_WORKFLOWS` hash of that workflow, and the comment above it, which gains "and the push reuse of issue #1042" |
| `docs/engineering/dotnet-verification.md` | "Hosted CI and completion" and its "Merge-group reuse" section, R11 |
| `items/1042/receipt.md` | New: acceptance evidence, if the implementer needs a file for it |

Must not change: any `on:` block; any `permissions` block; job names; any other job or step of the workflow; `scripts/docs-skip-gate.py`, `scripts/check-dotnet-matrix.py`, `scripts/gate-route.py`, `scripts/codex-review-gate.py` and their tests; anything under `tests/`; the ruleset; every other workflow.

docs/agents/factory-merge-autonomy.md row G4 needs no edit. It describes how a merge is stopped, and a push run stops no merge. On a push, `Build-file gate` applies no comparison and only runs its tests, today and after this change.

Size (estimate, 2026-12-26, basis: the 314-line script and 482-line test file that this plan extends): about 250 changed lines in 5 or 6 files.

## External contracts

### Command `decide`

The arguments, environment variables, output order and exit codes stay as they are. `GITHUB_EVENT_NAME` may now be `merge_group` or `push`.

| Event | Decision | Result line | Output line | Exit |
|---|---|---|---|---|
| `push` | Reuse | `merge-group-reuse: SKIP run=<id> attempt=<n> event=merge_group commit=<sha> url=<server>/<repository>/actions/runs/<id>` | `reused_run_id=<id>` | 0 |
| `push` | Full suite | `merge-group-reuse: RUN reason=<reason>` | `reused_run_id=` | 0 |
| `merge_group` | Both | Unchanged | Unchanged | 0 |
| Any other or none | Usage error | stderr: `merge-group-reuse: error: <text>` | none | 2 |

`<sha>` is `GITHUB_SHA`. Reasons on a push, a closed list and all existing names: `git-error`, `no-earlier-run`, `earlier-run-unexpected`, `earlier-run-not-passed`, `earlier-jobs-not-passed`, `api-error`.

### Command `check-jobs`

The arguments, the required results and the exit codes for results stay as they are. It now also reads `GITHUB_EVENT_NAME`.

| `GITHUB_EVENT_NAME` | Line when all results are as required, also in the step summary |
|---|---|
| `push` | `merge-group-reuse: heavy tests skipped; relied on merge-group run <url>` |
| `merge_group` | `merge-group-reuse: heavy tests skipped; relied on pull request run <url>` (unchanged) |
| Any other or none | None. stderr `merge-group-reuse: error: <text>`, exit 2 |

### Lifecycle report

On a push that reuses a run, `Report reused lifecycle run` prints `Lifecycle verification skipped; relied on merge-group run <url>` and appends it to the step summary. On a merge group its text is unchanged.

### GitHub REST reads on a push

Exactly these two, in this order, both `GET` under `/repos/{GITHUB_REPOSITORY}`, both under the job's existing `actions: read`:

1. `/actions/workflows/dotnet-verification.yml/runs?event=merge_group&head_sha=<GITHUB_SHA>&per_page=100`
2. `/actions/runs/<id>/jobs?filter=latest&per_page=100`

## Requirements

On a push, the checks run in the order R2 to R5. The first one that fails gives the reason.

- **R1 Event.** WHEN the event is `push`, THEN `decide` applies R2 to R6. WHEN it is `merge_group`, THEN `decide` does what it does today. WHEN it is anything else or unset, or a required value or argument is missing or malformed, THEN it is a usage error.
- **R2 Commit.** WHEN `HEAD` is not `GITHUB_SHA`, or the git command fails, THEN `git-error`, with no API request. The number of parents does not matter.
- **R3 Merge-group runs.** WHEN the list is empty, THEN `no-earlier-run`. WHEN any listed run has a `head_sha` other than `GITHUB_SHA`, an `event` other than `merge_group`, a `path` other than `.github/workflows/dotnet-verification.yml`, or a `repository.full_name` other than `GITHUB_REPOSITORY`, THEN `earlier-run-unexpected`. WHEN any listed run does not have `status` `completed` and `conclusion` `success`, THEN `earlier-run-not-passed`. Otherwise the run with the highest `id` is selected.
- **R4 Jobs.** The jobs of the selected run must have one of two shapes. Otherwise the reason is `earlier-jobs-not-passed`. In both, every job in the script's `REQUIRED_JOBS` and at least one job whose name starts with `.NET tests (` must be present.
  - *Full:* every job has the conclusion `success`. This is the rule for a pull request run today.
  - *Reused:* `Worker image smoke`, `Terraform verification` and every `.NET tests (` job have the conclusion `skipped`; every other job has `success`; and in the job `.NET verification`, exactly one step is named `Check gate jobs on a reused run`, with the conclusion `success`.

  The names of the skipped jobs and of the step are constants in the script. A mixture, such as one heavy job `skipped` and another `success`, has neither shape. The *Reused* shape depends on open question 1.
- **R5 Unreadable data.** WHEN a request returns a status other than 200, fails, returns JSON of the wrong shape or type, or lists a `total_count` that differs from the number of items returned, THEN `api-error`. When R4 reads the steps of `.NET verification`, a missing or non-list `steps`, or a step that is not an object or has no text `name`, is also `api-error`. The 90-second total and 30-second request limits apply unchanged.
- **R6 Reuse.** WHEN R2 to R5 raise nothing, THEN `decide` prints the push `SKIP` line and writes the selected run's ID.
- **R7 Gate jobs on a reused run.** `check-jobs` requires the same four job results on a push as on a merge group, and prints the line for its event.

Workflow:

- **R8 Decision step.** The `if` of `Decide merge-group reuse` becomes exactly `${{ (github.event_name == 'merge_group' || github.event_name == 'push') && steps.classify.outputs.docs_only != 'true' }}`. Its name, `id`, `continue-on-error: true`, `env` and run line stay. WHEN the step fails for any reason, THEN the output is empty and the full suite runs. WHEN the event is `workflow_dispatch` or `pull_request`, THEN the step does not run and the output is empty, as today.
- **R9 Lifecycle report.** `Report reused lifecycle run` prints the text for its event under "Lifecycle report". It keeps its name, its position as last step and its `if`. It has no checkout, so it uses only shell and values passed through `env`.
- **R10 Hash pin.** The `BASE_WORKFLOWS` value is the SHA-256 of the final workflow file.
- **R11 Document.** docs/engineering/dotnet-verification.md states: when a push reuses a merge-group run; that a merge-group run which itself reused a pull request run counts, and a docs-only one does not; that a manual dispatch never reuses; and that any doubt runs the full suite. Each sentence there that limits reuse to merge groups, or says that ambiguous pushes always take the full path, is corrected. The heading `Merge-group reuse` stays, because other text links to it.

## Invariants and safety rules

- On `merge_group`, `decide` makes the same requests, applies the same rules and prints the same lines as on the base commit. In particular, a pull request run in the *Reused* shape still does not count there.
- On `pull_request` and `workflow_dispatch`, the decision step does not run.
- The documentation-only rule is decided first and is unchanged. A docs-only push never reaches the decision.
- On a reused push, these still run: G2, G3 and G5 (which `scripts/gate-route.py` passes through on a push, as today), `Build-file gate`, and the script tests in `.NET verification`.
- No job gains a permission or an Azure identity, and no trigger changes (AGENTS.md hard safety rules 8 and 9).
- The script writes nothing to GitHub and never prints the token or a response body.
- What is lost, as the issue states: the repeat run was one more sample for finding flaky tests.

## Existing tests

This plan changes the contract of two existing tests in `scripts/tests/test_merge_group_reuse.py`. They change exactly as follows:

- `test_t16_usage_errors`: `push` leaves the list of invalid events, because R1 makes it valid. P1 to P9 cover it instead. The values `pull_request`, `workflow_dispatch` and unset stay.
- `test_t19_decision_step_and_job_output`: the expected `if` line becomes R8's text.

Every other test there passes unchanged, which shows that merge groups behave as before. That includes `test_t19_reused_run_reports`, which requires the text `Lifecycle verification skipped; relied on pull request run $RUN_URL` in the workflow. So R9 keeps that text for a merge group.

These tests also read the workflow and must pass unchanged: `test_docs_skip_gate.py` (t14), `test_gate_route.py`, `test_check_verifier_tests.py` (t50), `test_azure_trigger_gate.py` (t29), `test_mutation_gate_inputs.py` (t17), `test_codex_review_gate.py`, `test_run_mutation_tests.py`, `infra/scripts/tests/test_tools_offline.py` and `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py`.

If a new check rejects any other existing fixture, the implementer does exactly one of these: (a) change the fixture so that it passes, keeping every assertion and the boundary it exercises; or (b) where invalid input is the test's purpose, keep the input and change the expected values to exactly what this plan's checks produce. Removing a case, loosening an assertion or changing a check is not allowed. The PR implementation notes list each change and the check that forces it.

## Test map

All tests are in `scripts/tests/test_merge_group_reuse.py`. P1 to P9 run the script as a child process against the file's real git repository and local HTTP server, with `GITHUB_EVENT_NAME=push`. The valid push world is: `HEAD` and `GITHUB_SHA` are `C`; one run, `id` 100, `run_attempt` 1, `event` `merge_group`, `head_sha` `C`, `completed`, `success`; and the 8 required jobs plus `.NET tests (A)`, all `success`.

"Reused shape" means the valid world with `Worker image smoke`, `Terraform verification` and `.NET tests (${{ matrix.unit }})` `skipped`, and with the step `Check gate jobs on a reused run` `success` in `.NET verification`. "Docs-only shape" means the reused shape with `Build-file gate` `skipped` and that step `skipped`.

| Test | Covers | Input | Expected |
|---|---|---|---|
| P1 | R1, R6 | Valid push world | Exit 0; line `merge-group-reuse: SKIP run=100 attempt=1 event=merge_group commit=<C> url=https://github.com/o/r/actions/runs/100`; output `reused_run_id=100`; summary holds the line; the requests are exactly the two contract reads, in order |
| P2 | R2 | `C` with 1 parent and with 2 parents; then `GITHUB_SHA` not `HEAD` | `SKIP run=100` for both; then `git-error` with 0 requests |
| P3 | R3 | Empty run list with `total_count` 0 | `no-earlier-run`; output `reused_run_id=` |
| P4 | R3 | One run each: `completed` with `failure`, `cancelled`, `skipped`, `timed_out`; `in_progress` with null; `queued` with null | `earlier-run-not-passed` each |
| P5 | R3 | Runs 100 `success` and 101 `failure`; then 100 `failure` and 101 `success`; then both `success` | `earlier-run-not-passed`; `earlier-run-not-passed`; `SKIP run=101` |
| P6 | R3 | One field wrong each: `head_sha`; `event` `pull_request`; `path` `.github/workflows/other.yml` with `name` `.NET verification`; `repository.full_name` `x/r` | `earlier-run-unexpected` each |
| P7 | R4 | Reused shape; then reused shape with a second `.NET tests (B)` job `skipped` | `SKIP run=100` each |
| P8 | R4 | Docs-only shape. Reused shape with one change each: the step `skipped`, `failure`, absent, or listed twice; the step `success` but in the job `Lifecycle verification` instead; one of the three heavy names `success`; each of the 6 other required jobs `skipped`, and `failure`; each required job absent; no `.NET tests (` job; one extra job `skipped`. Full shape with one extra job `failure` | `earlier-jobs-not-passed` each |
| P9 | R5 | For each of the two routes: status 403, 404 and 500; body not JSON; wrong JSON type; `total_count` one above the items returned. Reused shape with `steps` absent, not a list, holding `1`, and holding a step without `name`. Connection refused | `api-error` each |
| P10 | Invariant | Event `merge_group`, valid merge-group world of T1, but with the pull request run in the reused shape | `RUN reason=earlier-jobs-not-passed` |
| P11 | R7 | `check-jobs` with the four required results: event `push`; then event `pull_request`, `workflow_dispatch` and unset. Event `push` with `build-file-gate=failure` | Exit 0 with the push line naming run 100, also in the summary; exit 2 for the three; exit 1 with that job's `job-result` line |
| P12 | R8, R9, R4 | The workflow text. The shell of `Report reused lifecycle run` is run with `bash` for the events `push` and `merge_group` | The step has R8's `if`; the shell prints the exact line for each event and appends it to the summary; the script's step-name constant is the name of a step of `dotnet-verification`; the script's three heavy job names are exactly the names of the jobs whose job-level `if` reads `reused_run_id` |

R10 is covered by the existing hash test in `infra/scripts/phase/tests/test_workflow.py`. R11 has no test; the cold review checks it.

## Deployment assumptions

| Assumption | Evidence |
|---|---|
| The commit pushed to `main` is the commit the queue tested | Finding 1. For example, push run 51972166510 and merge-group run 51971669552 both have the head `213b056` |
| The exact runs query finds the merge-group run | On 2026-12-26 the contract's first read, with `head_sha` `213b0569060824459f737b712d0c07781ef81f7e`, returned `total_count` 1: run 51971669552, `completed`, `success` |
| The run is complete and readable when the push run asks | Finding 2. If GitHub shows it late, the reason is `no-earlier-run` or `earlier-run-not-passed` and the full suite runs |
| The jobs route returns the steps of a finished job, with names and conclusions | Read for run 51971669552 on 2026-12-26. Its `.NET verification` job lists `Check gate jobs on a reused run` with `success` |
| The workflow token can make both reads | `scope-gate` in merge-group run 51971669552 read the same two routes with the same `permissions` block and printed `SKIP` ([completion comment 8097264975](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1041#issuecomment-8097264975)). The block belongs to the job, not to an event |

The live reads used fresh connections, with no special load. Each assumption that fails gives the full suite, not a wrong skip. Nothing here touches Azure.

## Routes the plan depends on

All read on `main` at `213b056`.

| Route | Why it accepts the change |
|---|---|
| `.NET verification` aggregate job on a reused push: `.github/workflows/dotnet-verification.yml` lines 282 to 296 and 372 to 380 | The conditions read only `scope-gate` outputs, not the event. The report steps skip and `check-jobs` runs |
| The four results `check-jobs` needs on a push | `dotnet-tests` and `worker-images` skip on a non-empty `reused_run_id` (lines 50 and 145). `build-file-gate` succeeds on a push (lines 187 to 198). `mutation-qualification` runs G3, which passes through on a push (`scripts/gate-route.py`, `MODES`), and skips its two costly steps (lines 227 and 232). `Build-file gate` and `Mutation runtime qualification` succeeded in push run 51972166510 |
| `.NET verification`: tests listed under "Existing tests" | t14 needs `docs_only` conditions, step order and an unchanged `on:` block, none of which R8 or R9 changes. `test_gate_route.py`, t50, t29 and t17 pin steps this plan does not touch. `test_codex_review_gate.py` pins a job this plan does not touch |
| `.NET verification`: `scripts/azure-trigger-gate.py` | It judges workflows that reach Azure. The change adds no Azure use |
| `.NET verification`: G2, G3, G5; `Build-file gate`: G4 | Nothing under `tests/`, no mutation input and no build file changes |
| `Lifecycle verification`: `infra/scripts/lifecycle/check-offline.sh` (`expected_triggers` line 94, `actionlint`) | Triggers are unchanged; AC1 runs `actionlint` |
| `Lifecycle verification`: the hash pin, `infra/scripts/phase/tests/test_workflow.py` line 935 | R10 updates it |
| `.NET verification`: `scripts/startup-bytes.py check` | No file this plan changes is in docs/engineering/startup-budgets.md |
| Later step: the first push run after the merge | Rows 1 and 2, and "Deployment assumptions" |

## Acceptance commands and evidence

| ID | Command or read | Evidence |
|---|---|---|
| AC1 | `python3 -I -m unittest discover -s scripts/tests -p 'test_*.py'`; `python3 -m unittest discover -s infra/scripts/phase/tests -p test_workflow.py`; `actionlint .github/workflows/dotnet-verification.yml`; `git diff origin/main -- .github/workflows/dotnet-verification.yml` | All pass; the diff shows only the two steps of R8 and R9 |
| AC2 | The pull request's own hosted run, then its merge-group run | The three required checks succeed. The merge-group run behaves as #1041 defines |
| AC3 | After the merge: the runs under "Deferred work" | The comment that section names |

## Deferred work

**Hosted proof of a skipped push run.** It cannot be made before the merge, because `push` runs only on `main`.

- Not on a verdict path. It blocks closing issue #1042, not the merge.
- Responsible: the implementing session if it is still open, otherwise the control session of the issue.
- Work: read the first 3 push runs of `.NET verification` created after the merge that are not docs-only, starting with the merge's own. Read nothing beyond them.
- Evidence: one comment on the issue. For a commit that passed in the queue: the push run ID, its `SKIP` line, the merge-group run it names, the three heavy jobs `skipped` and the run conclusion `success`. If one of the 3 commits did not go through the queue: its `RUN` reason and its full run.
- Failure: if a run on a commit that passed in the queue printed `RUN`, or a reused run failed, the comment gives the reason line, and the control session decides the next step.
- Cap: 14 days after the merge. Exhaustion action: record the gap and continue.

## Plan-check questions

- **(a) Effort that scales with an unknown number.** Only the deferred read: 3 runs, 14 days.
- **(b) Stricter or broader than the outcome.** Broader: none, if Hari answers open question 1 with yes. Stricter in three cases, each of which runs the full suite. First, a commit whose merge-group run was docs-only while the push is not: that run did not run the heavy tests. The issue's third criterion could be read as satisfied by any successful run, but its Outcome is about not *repeating* the heavy tests. Second, a commit with several merge-group runs where any did not pass (0 such commits in finding 1). Third, more than 100 listed runs or jobs, or reads that take longer than 90 seconds.
- **(c) Dependencies outside `main` and this pull request.** GitHub's REST API and Actions behaviour only, listed under "Deployment assumptions".
- **(d) Routes.** See "Routes the plan depends on".
- **(e) Inputs of each check.** `decide` on a push: the commit from `GITHUB_SHA` and git; the repository from `GITHUB_REPOSITORY`; the workflow path, event, required jobs, heavy jobs and step name from constants in the script; runs and jobs from the GitHub API. `check-jobs`: expected results from constants, actual results from the `needs` context, the event from `GITHUB_EVENT_NAME`. One rule is chosen by the data: R4 accepts either shape. This cannot accept a wrongly formed run. Both shapes are fixed in full by constants, so a run must match every job of one of them. The only other successful shape, docs-only, fails both, because its `Build-file gate` is `skipped`. The step adds separate evidence: it succeeds only when `check-jobs` itself passed in that run. P8 shows each near miss rejected.
- **(f) Rule text moved out of a startup file.** none.

## Sources

Read on 2026-12-26. GitHub's pages were read with a web fetch tool.

- S1. https://docs.github.com/en/rest/actions/workflow-runs: `event`, "Returns workflow run triggered by the event you specify"; `head_sha`, "Only returns workflow runs that are associated with the specified `head_sha`". The workflow-level route takes the same parameters, as the live read under "Deployment assumptions" shows.
- S2. https://docs.github.com/en/rest/actions/workflow-jobs "List jobs for a workflow run": "`latest` returns jobs from the most recent execution of the workflow run"; each job has `steps` with `name` and `conclusion`.
- S3. https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue: it does not state that the merged commit keeps the tested SHA. The plan relies on the measurement in finding 1 for that.
- Live reads through `gh api`: all `push` and `merge_group` runs of `dotnet-verification.yml` created from 2026-11-28 to 2026-12-26; the jobs of runs 51971669552, 51829072142, 51937049092, 51972166510 and 51830596731.
- Repository files at the base commit, as the reading list names them.

## Reading list

```reading-list
base 213b0569060824459f737b712d0c07781ef81f7e
change scripts/merge-group-reuse.py
change scripts/tests/test_merge_group_reuse.py
change .github/workflows/dotnet-verification.yml
change infra/scripts/phase/tests/test_workflow.py
change docs/engineering/dotnet-verification.md
change items/1042/receipt.md
section scripts/merge-group-reuse.py lines 20-53
section scripts/merge-group-reuse.py lines 147-311
section scripts/tests/test_merge_group_reuse.py lines 68-168
section scripts/tests/test_merge_group_reuse.py lines 324-478
section .github/workflows/dotnet-verification.yml lines 1-51
section .github/workflows/dotnet-verification.yml lines 142-238
section .github/workflows/dotnet-verification.yml lines 282-296
section .github/workflows/dotnet-verification.yml lines 367-400
section .github/workflows/dotnet-verification.yml lines 456-486
section infra/scripts/phase/tests/test_workflow.py lines 926-940
section docs/engineering/dotnet-verification.md heading Hosted CI and completion
section scripts/docs-skip-gate.py lines 114-128
section scripts/gate-route.py lines 88-100
section scripts/tests/test_docs_skip_gate.py lines 251-310
section infra/scripts/lifecycle/check-offline.sh lines 88-100
section docs/agents/factory-merge-autonomy.md lines 13-23
section docs/agents/factory-merge-autonomy.md lines 60-70
section docs/engineering/startup-budgets.md lines 1-12
section infra/scripts/tests/test_tools_offline.py lines 145-175
section scripts/azure-trigger-gate.py lines 1-27
section scripts/check-dotnet-matrix.py lines 165-200
section scripts/codex-review-gate.py lines 1-20
section scripts/startup-bytes.py lines 1-30
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py lines 78-105
```

## Open questions for Hari

1. **May a push rely on a merge-group run that itself skipped the heavy tests because the pull request run had passed (#1041)?** The files are identical in all three, so the heavy tests did pass on them, once, in the pull request run. With yes, that is the only heavy run such a change ever gets. With no, `main` gets one full run for each such change after it merges.
   - What yes gives up: a second run that could catch a wrong pass. When Hari approved #1041 he accepted by name the risk of a forged earlier pull request run ([approval 8094692988](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1041#issuecomment-8094692988), point 2). Today the push run would still show such a pass on `main` afterwards. With yes, it would not.
   - What no gives up: most of the saving where it applies. Issue #1041 found that 111 of 215 compared merge-group runs had the same files as an already passed head.
   - The issue's context says that a push "may rely on a queue run that itself relied on a pull request run", but that section does not bind.
   - Recommendation: yes. The plan is written for it. With no, the *Reused* shape leaves R4, P7 expects `earlier-jobs-not-passed`, and P8, P12 and question (e) lose their step cases.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope.
