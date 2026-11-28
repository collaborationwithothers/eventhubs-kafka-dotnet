# Environment gap: contract-grade plan (issue #609)

Revision: R1.

This plan puts the 20 minute gap between environment jobs into the workflows themselves. Every job that uses the GitHub environment `parchwell-scenarios` gets a first step that waits, before anything else runs, until 20 minutes have passed since the previous such job ended. After the pull request merges, Hari sets the environment's own wait timer to none. One pull request, `environment-gap`, does the work; Hari merges it because it changes files under `.github/workflows/`.

Base commit: `main` at `ab9e442b2ca033688bfdab411e91eb2a8864cf68` (the merge of pull request #626, the C18 workflow change).

Models: plan drafting on `claude-opus-5-5` (CLAUDE.md "Model bindings").

## 1. Goal and authority

Goal: a job that uses `parchwell-scenarios` never starts its Azure work sooner than 1200 seconds (20 minutes) after the previous job that used `parchwell-scenarios` ended, without the environment wait timer and without Hari's timing.

Authority, in creation order (docs/agents/factory.md "Item lifecycle" step 3), read with `python3 scripts/decision-log.py --issue 609`, exit 0, on 2026-11-28:

1. Issue #609 body, `updated_at` 2026-11-28T20:21:02Z. It is a proposal and authorizes nothing by itself.
2. [Decision 7244477217](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/609#issuecomment-7244477217), posted by `haripraghash-bot` from Hari's chat in the #597 control session. Its point 1 ("No plan is made for that now") is replaced by item 4. It links [#618 decision 7244404713](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7244404713) (20 minute wait timer, required reviewers removed, deployment branches `main` only).
3. `ready-for-agent` applied by `haripraghash` at 2026-11-28T19:27:19Z (issue events API). No comment names a tool, so Claude Code implements (AGENTS.md "Implementer and reviewer").
4. [Decision 7244561075](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/609#issuecomment-7244561075), posted by `haripraghash-bot` from Hari's chat ("go and delted"). It sets the scope (point 1), the value (point 2, 1200 seconds from decision 7244404713, unchanged), the environment change after merge (point 3), what is not done (point 4), the 360 minute check (point 5) and the route (point 6). It links and adopts decision 7244404713 for the value and its basis.

Recognition notes. Decision 7244561075 carries no `Confirmation: thumbs-up required` line. It keeps the 20 minute value and moves its enforcement from the environment into the workflows; it does not relax a cap, accept a risk by name or amend an approved plan (step 3). The environment change it names (point 3) is Hari's own act after merge. There is no parent item plan and no scenario hypothesis; the plan template's scientific fields do not apply. Decision 7244561075 point 6 says every file the session changes is under `.github/workflows/` or its committed copy; this plan also changes offline tests and one operations document (section 2), which the workflow change needs, and Hari merges the pull request either way.

The issue body's "What a plan must settle", answered:
- Credentials for later jobs without a reviewer: not needed. Required reviewers are already removed (decision 7244404713 point 2); no second environment or federated credential (decision 7244561075 point 4).
- What stops a later job when the first did not run: unchanged. `full-C0` already needs `probe` and is skipped when `probe` fails; `full-C3` runs under `always()` so the dispatch-end AKS stop always runs (`scenario.yml` line 518, `main` at the base). Its workload still runs only when its `allowed` step says so (lines 556 to 571).
- Hard safety rules 2, 5, 6 and 8 and blueprint section 9: no change. The wait creates nothing and reaches no Azure (section 5).
- The value: 1200 seconds, counted from the previous job's end (decision 7244561075 point 1).
- Which workflows: the five that use `parchwell-scenarios` (decision 7244561075 point 1).

## 2. Scope

One pull request, `environment-gap`, on branch `claude/609-environment-gap`. It is one coherent piece: one workflow behaviour with its tests and its operations text.

Files allowed to change:
- `.github/workflows/scenario.yml` and `docs/operations/workflows/scenario.yml.txt`
- `.github/workflows/archive-smoke.yml` and `docs/operations/workflows/archive-smoke.yml.txt`
- `.github/workflows/b10-abrupt-trial.yml` and `docs/operations/workflows/b10-abrupt-trial.yml.txt`
- `.github/workflows/c18-stop-smoke.yml` and `docs/operations/workflows/c18-stop-smoke.yml.txt`
- `.github/workflows/cluster-smoke.yml` (it has no committed copy on `main`)
- `infra/scripts/tests/test_environment_gap.py` (new)
- `infra/scripts/phase/tests/test_workflow.py`
- `infra/scripts/tests/test_c18_stop_smoke_workflow.py`
- `infra/scripts/tests/test_archive_smoke_workflow.py`
- `docs/operations/lifecycle.md`

Paths that must not change: every other file, including `sweeper.yml`, `wait-timer-test.yml`, `infra/scripts/lifecycle/dispatch-state.py`, `infra/scripts/phase/phase.py`, `infra/scripts/lifecycle/check-offline.sh`, `tests/`, `src/`, `docs/blueprint.md`, AGENTS.md, CLAUDE.md, docs/agents/, and `results/`. No job of any workflow other than the eight covered jobs (C1) changes, and no step of a covered job other than those R1 to R6 name changes.

## 3. External contracts

### C1. Covered jobs

The covered jobs are exactly the jobs whose `environment` is `parchwell-scenarios` on `main` at the base (read by script over `.github/workflows/*.yml`):

| Workflow | Job | Needs a covered job |
|---|---|---|
| `scenario.yml` | `probe` | no |
| `scenario.yml` | `full-C0` | `probe` |
| `scenario.yml` | `full-C3` | `probe`, `full-C0` |
| `scenario.yml` | `batch` | no |
| `archive-smoke.yml` | `smoke` | no |
| `b10-abrupt-trial.yml` | `trial` | no |
| `c18-stop-smoke.yml` | `smoke` | no |
| `cluster-smoke.yml` | `smoke` | no |

The other jobs of those five workflows use `parchwell-sweeper` and only stop AKS: `scenario.yml` `batch-stop`, and `stop` in `archive-smoke.yml`, `b10-abrupt-trial.yml` and `c18-stop-smoke.yml`. They are not covered and do not change.

### C2. The wait step

Each covered job's first step, at index 0 of `steps`, before the existing `Require the main branch before login` step:

```yaml
      - name: Wait for the gap after the previous environment job
        id: environment_gap
        shell: bash
        timeout-minutes: 30
        env:
          GITHUB_TOKEN: ${{ github.token }}
          PARCHWELL_GAP_NEEDS: ${{ toJSON(needs) }}
        run: |
          <identical text in all eight jobs, written by the implementer to R2 to R5>
```

The step is inline because it precedes the checkout: decision 7244561075 point 1 makes it the job's first step, so no repository file is on the runner yet. The `run` text is a bash wrapper around one Python program passed on standard input with a quoted heredoc (`python3 - <<'PYTHON'`). The Python program uses only the standard library, defines its constants at module level, and calls its entry point only under `if __name__ == "__main__":`, so a test can load it without running it. Its constants, by these exact names and values:

| Name | Value |
|---|---|
| `GAP_SECONDS` | `1200` |
| `WORKFLOWS` | `("scenario.yml", "archive-smoke.yml", "b10-abrupt-trial.yml", "c18-stop-smoke.yml", "cluster-smoke.yml")` |
| `ENVIRONMENT_JOBS` | `frozenset({"probe", "full-C0", "full-C3", "batch", "smoke", "trial"})` |
| `OTHER_JOBS` | `frozenset({"batch-stop", "stop"})` |
| `RUN_PAGE_CAP` | `10` |
| `JOB_PAGE_CAP` | `3` |
| `INSPECTED_RUNS` | `10` |
| `REQUEST_TIMEOUT_SECONDS` | `30` |
| `LOOKUP_DEADLINE_SECONDS` | `300` |
| `MAX_BYTES` | `4194304` |

Output: the program prints one line to standard output, the wait in whole seconds as a decimal integer from 0 to 1200, and one JSON object on one line to standard error with at least the keys `event` (always `environment_gap`), `source`, `reason` and `wait_seconds`. `source` is one of `handover`, `lookup`, `handover_and_lookup`, `none` or `failure`. `reason` is `null` except when `source` is `failure`; then it is one of the failure names in C4. The wrapper writes `wait_seconds=<n>` to `$GITHUB_OUTPUT` and then runs `sleep <n>` exactly once, with `n` as its only argument, `0` included.

### C3. The release step and job output

`probe` and `full-C0`, the covered jobs that a covered job needs (C1), get a last step, after `report`:

```yaml
      - name: Record when this job released the environment
        id: environment_release
        if: always()
        shell: bash
        timeout-minutes: 5
        env:
          GITHUB_TOKEN: ${{ github.token }}
        run: |
          <identical text in both jobs, written by the implementer to R6>
```

and the job output `environment_released_at: ${{ steps.environment_release.outputs.released_at }}`, added to `probe`'s existing `outputs` and as `full-C0`'s only output. No other job gets this step or output.

### C4. Failure names

`token_missing`, `environment_invalid`, `needs_invalid`, `handover_missing`, `http_<status code>`, `response_invalid`, `response_byte_cap`, `date_missing`, `pagination_shape`, `pagination_cap`, `run_shape`, `job_shape`, `unknown_job`, `own_job_missing`, `lookup_deadline`. Their triggers are in R2 to R5.

### C5. Job permissions

Each covered job gets the job-level key:

```yaml
    permissions:
      actions: read
      contents: read
      id-token: write
```

The top-level `permissions` of the five workflows stays `contents: read` and `id-token: write`, so the uncovered stop jobs keep it. GitHub: "You can use `permissions` either as a top-level key, to apply to all jobs in the workflow, or within specific jobs", and "If you specify the access for any of these permissions, all of those that are not specified are set to `none`" (workflow syntax, read 2026-11-28). The sweeper already holds `actions: read` for the same API (`sweeper.yml` line 9).

### C6. GitHub behaviour the wait relies on

Documented (read with WebFetch on 2026-11-28; no documentation MCP tool covers GitHub):
- List workflow runs: `status` "Returns workflow runs with the check run status or conclusion that you specify", `completed` among its values; `per_page` "max 100"; "Anyone with read access to the repository can use this endpoint"; "This endpoint will return up to 1,000 results for each search when using" `status`. The page states no sort order, so the step sorts the runs itself (R3). [Workflow runs](https://docs.github.com/en/rest/actions/workflow-runs).
- List jobs for a workflow run: `filter` "Filters jobs by their completed_at timestamp. latest returns jobs from the most recent execution of the workflow run", one of `latest` or `all`, default `latest`. [Workflow jobs](https://docs.github.com/en/rest/actions/workflow-jobs).
- "The rate limit for `GITHUB_TOKEN` is 1,000 requests per hour per repository." [Rate limits](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api).
- `needs.<job_id>.result`: "Possible values are `success`, `failure`, `cancelled`, or `skipped`"; `needs.<job_id>.outputs`: "The set of outputs of a job that the current job depends on"; the `needs` context "is only populated for workflow runs that have dependent jobs". [Contexts](https://docs.github.com/en/actions/reference/workflows-and-actions/contexts).
- Job outputs "are available to all downstream jobs that depend on this job"; "If an output evaluates to an empty string, the output is not set"; job `timeout-minutes` "Default: 360". [Workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax).
- `GITHUB_API_URL` "Returns the API URL"; `GITHUB_JOB` "The job_id of the current job"; `GITHUB_RUN_ID` "does not change if you re-run the workflow run"; `GITHUB_RUN_ATTEMPT` "A unique number for each attempt of a particular workflow run". [Variables](https://docs.github.com/en/actions/reference/workflows-and-actions/variables).
- Re-runs: "Jobs that aren't included keep their outputs from the previous attempt, which the newly run jobs can use", and "When you re-run failed jobs or a specific job, GitHub also re-runs the jobs that depend on them". [Re-run workflows and jobs](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs). This is why a job of a re-run attempt also does the lookup (R2).
- Concurrency: "there can be at most one running job or workflow in a concurrency group at any time". All five workflows and the sweeper use the group `parchwell-ephemeral`. [Concurrency](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency).
- HTTP `Date`: "represents the date and time at which the message was originated"; "An origin server with a clock ... MUST generate a Date header field in all 2xx (Successful), 3xx (Redirection), and 4xx (Client Error) responses". [RFC 9110 section 6.6.1](https://www.rfc-editor.org/rfc/rfc9110#section-6.6.1).

Recorded output, not documented. Read with `gh api` in this planning session on 2026-11-28 at about 20:30Z, while no run of the five workflows was in progress (all 80 runs listed had status `completed`), over every completed run of the five workflows with `filter=all`: 80 runs and 289 jobs.
- The jobs API reports each job's `name` as its job id: the names seen were exactly `probe`, `full-C0`, `full-C3`, `batch`, `batch-stop` (`scenario.yml`), `smoke`, `stop` (`archive-smoke.yml`, `c18-stop-smoke.yml`), `trial`, `stop` (`b10-abrupt-trial.yml`) and `smoke` (`cluster-smoke.yml`). The step depends on this only for efficiency: a name in neither `ENVIRONMENT_JOBS` nor `OTHER_JOBS` is `unknown_job`, which waits the full 1200 seconds.
- 149 jobs with conclusion `skipped` carried a `completed_at`, one of them a second before its `started_at`. The step ignores skipped jobs (R3).
- No completed run had an `updated_at` earlier than the `completed_at` of any of its jobs. The step uses `updated_at` only to choose which runs to inspect (R3). Limit: a job that ended within the last 1200 seconds in a run outside the 10 most recently updated completed runs of the five workflows is not seen. The step does not detect that case.

Inferred, not documented: the `Date` values of two GitHub REST responses come from clocks that agree to within the one second the step adds (R4). How far they differ is not measured.

### C7. Operations text

In `docs/operations/lifecycle.md`, section "Actions and recovery", the sentence fragment `and requires contents:read/id-token:write.` becomes `and requires contents:read/id-token:write, plus actions:read in its smoke job for the environment gap below.` A new paragraph follows the sweeper paragraph ("The sweeper keeps its existing 15-minute schedule. ..."), as the one place that states the rule; the workflows and tests cite it:

> Each job that uses `parchwell-scenarios` starts with the step `environment_gap`, before the main-branch guard and before any Azure sign-in. The step waits so that the job's later steps start at least 1200 seconds (20 minutes) after the previous job that used `parchwell-scenarios` ended ([decision 7244561075](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/609#issuecomment-7244561075); the value is Hari's, from [decision 7244404713](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7244404713)). A later job of a scenario run reads the earlier job's end from that job's `environment_released_at` output. A run's first job, and every job of a re-run attempt, reads it from the Actions runs and jobs API: every completed run of the five workflows that use the environment, at most 10 pages of 100 per workflow; the jobs of the 10 most recently updated of those runs and of the current run, at most 3 pages each; 30 seconds and 4 MiB per response, and 300 seconds for the whole lookup. Any failure waits the full 1200 seconds. The wait holds a runner but no Azure resource. Its 30-minute step bound counts toward the job's bound. Leftover destroys by the sweeper are not counted, because the sweeper uses `parchwell-sweeper`.

## 4. Requirements

R1. Placement. WHEN any covered job (C1) starts, THEN its first step is `environment_gap` (C2), and every other step of the job runs after it. The step text, `name`, `shell`, `timeout-minutes` and `env` are identical in all eight jobs. No uncovered job has the step. Each covered job carries the job-level `permissions` of C5.

R2. Sources of the end time. WHEN `PARCHWELL_GAP_NEEDS` is empty, `null`, or a JSON object with no entry whose `result` is not `skipped`, THEN the step does the lookup (R3) and no hand-over. WHEN it is a JSON object with at least one entry whose `result` is not `skipped`, THEN for each such entry `outputs.environment_released_at` must be a decimal integer of 1 to 12 digits; the largest is the hand-over end (R4). WHEN any such entry lacks that output or holds another value, THEN the step fails with `handover_missing`. WHEN the value is not valid JSON, is not an object, or an entry is not an object with a string `result`, THEN the step fails with `needs_invalid`. WHEN `GITHUB_RUN_ATTEMPT` is not `1`, THEN the step does the lookup as well as any hand-over. WHEN `GITHUB_RUN_ATTEMPT` is `1` and a hand-over exists, THEN the step does no lookup.

R3. Lookup. WHEN the step does the lookup, THEN, with `Authorization: Bearer $GITHUB_TOKEN` on every request and no redirect followed:
1. for each workflow in `WORKFLOWS`, it reads `GET {GITHUB_API_URL}/repos/{GITHUB_REPOSITORY}/actions/workflows/{file}/runs?status=completed&per_page=100&page={n}` for `n` from 1 until it holds `total_count` runs; more than `RUN_PAGE_CAP` pages is `pagination_cap`;
2. it drops any run whose `id` equals `GITHUB_RUN_ID`, sorts the rest by `updated_at`, newest first, and keeps the first `INSPECTED_RUNS`;
3. for each kept run and for the current run (`GITHUB_RUN_ID`), it reads `GET .../actions/runs/{id}/jobs?filter=all&per_page=100&page={n}` until it holds `total_count` jobs; more than `JOB_PAGE_CAP` pages is `pagination_cap`;
4. a job counts when its `name` is in `ENVIRONMENT_JOBS`, its `conclusion` is not `skipped` and its `completed_at` is not null; the lookup end is the latest counted `completed_at`, or none when no job counts;
5. a job whose `conclusion` is not `skipped` and whose `name` is in neither `ENVIRONMENT_JOBS` nor `OTHER_JOBS` is `unknown_job`;
6. in the current run, exactly one job has `name` equal to `GITHUB_JOB`, `status` equal to `in_progress` and `run_attempt` equal to `GITHUB_RUN_ATTEMPT`; its `started_at` is the lookup's "now". No such job, or more than one, is `own_job_missing`.

A page whose list is missing, holds more than 100 items, has a `total_count` that is not a non-negative integer, changes `total_count` between pages, or is empty before the count is reached, is `pagination_shape`. A run without an integer `id`, a parseable `updated_at` or `status` `completed` is `run_shape`. A job without an integer `id`, a string `name`, or a parseable timestamp where one is present, is `job_shape`.

R4. Wait. WHEN the step has a hand-over end, THEN it reads "now" for it from the `Date` header of `GET {GITHUB_API_URL}/repos/{GITHUB_REPOSITORY}`; a missing or unparseable `Date` is `date_missing`. For each end it has (hand-over end against that "now", lookup end against the lookup's "now"), the elapsed time is "now" minus the end in whole seconds, and the wait for it is `min(1200, max(0, 1201 - elapsed))`. The extra second covers the one-second resolution of both timestamps. The step's wait is the larger of its waits. WHEN it has no end at all (lookup found none, no hand-over), THEN the wait is `0` with `source` `none`. `source` is `handover`, `lookup` or `handover_and_lookup` by the ends used.

R5. Failure. WHEN any check in R2 to R4 fails, or a request returns a status other than 2xx (`http_<code>`, a redirect included), times out or returns a body that is not a JSON object (`response_invalid`), a body over `MAX_BYTES` (`response_byte_cap`), or the lookup passes `LOOKUP_DEADLINE_SECONDS` (`lookup_deadline`), or `GITHUB_TOKEN` is empty (`token_missing`), or `GITHUB_API_URL`, `GITHUB_REPOSITORY`, `GITHUB_RUN_ID`, `GITHUB_RUN_ATTEMPT` or `GITHUB_JOB` is missing or malformed (`environment_invalid`), THEN the wait is 1200 with `source` `failure` and that `reason`. Each request's own bound is `REQUEST_TIMEOUT_SECONDS`, enforced for the whole response, not only per socket operation. WHEN the Python program exits non-zero or prints anything other than one integer from 0 to 1200, THEN the bash wrapper waits 1200 and writes `wait_seconds=1200`. No log line carries the token or a response body.

R6. Release. WHEN `probe` or `full-C0` reaches its last step, whatever the outcome of earlier steps, THEN `environment_release` reads `GET {GITHUB_API_URL}/repos/{GITHUB_REPOSITORY}` with the token, converts its `Date` header to Unix seconds and writes `released_at=<seconds>` to `$GITHUB_OUTPUT`. WHEN the request, the header or the write fails, or 60 seconds pass, THEN it writes no `released_at` line. In every case the step exits 0, so it never changes the job's result. It writes one JSON line to standard error with `event` `environment_release` and `released_at`, or `event` `environment_release_unknown` and `reason`.

R7. Reports. WHEN a covered job reports, THEN `environment_gap` is the first entry of `REQUIRED_STEPS` in each of its `science_report` and `report` steps that has that variable, and the first entry of the `required` tuple in `cluster-smoke.yml`'s report step. `environment_release` is in no report list, because it runs after the reports.

R8. Mirrors and pins. WHEN a workflow with a committed copy changes, THEN its copy changes byte for byte (AGENTS.md hard safety rule 8). The SHA-256 values for `.github/workflows/cluster-smoke.yml` and `.github/workflows/scenario.yml` in `B10AbruptWorkflowTests.BASE_WORKFLOWS` (`infra/scripts/phase/tests/test_workflow.py`) become the hashes of the committed files, and its comment adds "and the environment gap of issue #609" to its list of authorized changes. No other hash changes.

## 5. Invariants and safety rules

- No Azure. The wait and release steps sign in to nothing, read no secret, create nothing and run no Terraform. They read GitHub's REST API with the job's `GITHUB_TOKEN` only.
- Fail long, never short. Every failure path waits 1200 seconds from the step's start, which is after the previous job ended. A wait step that itself fails or times out fails the job before the main-branch guard, so no later step that creates or signs in runs; in `full-C3` the AKS stop then does not run and the sweeper stops AKS 60 minutes after the dispatch ended (AGENTS.md hard safety rule 6).
- The release step never fails its job, so it cannot skip `full-C0` or change `full-C3`'s inputs.
- Unchanged: workflow triggers, `concurrency`, job `if` conditions, `needs`, job `timeout-minutes`, environments, secrets, Azure login steps, cleanup steps and their conditions, and top-level `permissions`. Hard safety rules 2, 3, 5, 6, 8 and 9 hold as before.
- The `GITHUB_TOKEN` of a covered job gains read access to Actions data. The API pages it reads are readable by "anyone with read access to the repository" (C6), and the repository is public (AGENTS.md "What this repo is"). The Azure identity's scope is unchanged.
- `scenario.yml` keeps no `|| true` (existing test `test_no_obsolete_text`) and no `continue-on-error` beyond the steps `assert_archive_suppression_only` allows.
- Re-runs. A re-run uses "the same `GITHUB_SHA`" as the original run (C6 source), so a re-run of a run created before the merge uses that run's workflow text and has no wait step (inferred). After Hari sets the environment's wait timer to none, such a re-run would have no gap. Any re-run already needs Hari's decision under AGENTS.md hard safety rule 8; the control session tells Hari this with the merge notice.
- Time budget (decision 7244561075 point 5). The step adds at most 30 minutes to a job. Measured from Actions job times on 2026-11-28 over 100 completed, non-skipped covered jobs: the longest was 127.9 minutes (`scenario.yml` `batch`, run 41866017867); per job, `probe` 65.8, `full-C3` 58.9, `trial` 25.2, `c18` `smoke` 22.5, `cluster-smoke` `smoke` 17.7, `archive-smoke` `smoke` 9.4. 127.9 plus 30 is under 360, and 17.7 plus 30 is under `cluster-smoke.yml`'s 300. Runs not yet made, such as C18's own configurations, are not measured.

## 6. Test map

New file `infra/scripts/tests/test_environment_gap.py`, run by the existing discovery `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'` (`dotnet-verification.yml` line 209). It loads workflows with `yaml.BaseLoader`. For behaviour it extracts the `run` text of `environment_gap` (and of `environment_release`) from `scenario.yml` job `probe`, and runs it with `bash` against a local fake GitHub API: an HTTP server on `127.0.0.1` that serves fixed JSON per path, sets the `Date` header, and records each request path and its `Authorization` header. `GITHUB_API_URL` points at it. A fake `sleep` first on `PATH` records its arguments and returns at once. Common inputs unless a case says otherwise: `GITHUB_TOKEN=synthetic-token`, `GITHUB_REPOSITORY=example/repository`, `GITHUB_RUN_ID=900`, `GITHUB_RUN_ATTEMPT=1`, `GITHUB_JOB=probe`, `PARCHWELL_GAP_NEEDS={}`; "now" is 2026-11-28T12:00:00Z (Unix 1795867200), served as `Date: Sat, 28 Nov 2026 12:00:00 GMT` and as the own job's `started_at`. The current run 900 lists its own job `{"id": 9001, "name": "probe", "status": "in_progress", "run_attempt": 1, "conclusion": null, "started_at": "2026-11-28T12:00:00Z", "completed_at": null}`. Workflows not named in a case return `{"total_count": 0, "workflow_runs": []}`. Each case asserts the recorded `sleep` argument, the `wait_seconds=` line in `$GITHUB_OUTPUT`, and the logged `source` and `reason`.

| Test | Requirement | Inputs | Expected |
|---|---|---|---|
| `test_covered_jobs_are_exactly_the_environment_jobs` | R1, C1 | every `.github/workflows/*.yml` | the set of (workflow, job) with `environment: parchwell-scenarios` equals the eight pairs of C1; the set of `WORKFLOWS` equals the five files that hold them; `ENVIRONMENT_JOBS` equals their job ids; `OTHER_JOBS` equals the ids of the other jobs of those five workflows |
| `test_wait_step_is_first_and_identical` | R1, C2 | the eight covered jobs, and every other job | each covered job's `steps[0]` has `id` `environment_gap`, `name` `Wait for the gap after the previous environment job`, `shell` `bash`, `timeout-minutes` `30`, `env` `{GITHUB_TOKEN: ${{ github.token }}, PARCHWELL_GAP_NEEDS: ${{ toJSON(needs) }}}`, and a `run` equal to `probe`'s; `steps[1]` has `name` `Require the main branch before login`; no other job has a step with that id |
| `test_constants` | C2 | the Python program loaded with `__name__` other than `__main__` | each constant of C2 has exactly its value |
| `test_job_permissions` | C5 | the five workflows | each covered job's `permissions` is `{actions: read, contents: read, id-token: write}`; each uncovered job has no `permissions` key; each top-level `permissions` is `{contents: read, id-token: write}` |
| `test_release_step_and_outputs` | C3, R6 | the eight covered jobs | exactly `probe` and `full-C0` end with `environment_release` (`if: always()`, `shell: bash`, `timeout-minutes: 5`, `env {GITHUB_TOKEN: ${{ github.token }}}`, identical `run`), and exactly they have output `environment_released_at` equal to `${{ steps.environment_release.outputs.released_at }}`; every job named in a covered job's `needs` is one of them |
| `test_reports_require_the_wait` | R7 | the covered jobs' report steps, `cluster-smoke.yml` report | `REQUIRED_STEPS` starts with `environment_gap` in every `science_report` and `report` step of a covered job; the `required` tuple in `cluster-smoke.yml` starts with `'environment_gap'`; `environment_release` appears in no `REQUIRED_STEPS` or `WORKLOAD_STEPS` |
| `test_lookup_waits_from_the_latest_environment_job` | R3, R4 | scenario.yml run 800 (`updated_at` 11:51:00Z) with jobs `probe` completed 11:30:00Z and `full-C3` completed 11:50:00Z (elapsed 600) | sleep `601`, `source` `lookup`; requests carry `Authorization: Bearer synthetic-token` |
| `test_wait_boundaries` | R4 | as above with the latest end at elapsed 1199, 1200, 1201, 0, -5 (11:40:01Z, 11:40:00Z, 11:39:59Z, 12:00:00Z, 12:00:05Z) | sleep `2`, `1`, `0`, `1200`, `1200` |
| `test_skipped_and_stop_jobs_do_not_count` | R3 | run 800 with `probe` completed 11:30:00Z (elapsed 1800), a skipped `full-C0` with `completed_at` 11:59:00Z, and `stop` completed 11:58:00Z | sleep `0`, `source` `lookup` |
| `test_unknown_job_waits_full` | R3, R5 | run 800 with a non-skipped job `mystery` | sleep `1200`, `failure`, `unknown_job` |
| `test_latest_across_workflows` | R3 | scenario.yml run 800 with `probe` ended 11:30:00Z; archive-smoke.yml run 801 (`updated_at` 11:56:00Z) with `smoke` ended 11:55:00Z | sleep `901` |
| `test_only_ten_most_recently_updated_runs_are_inspected` | R3 | 12 completed scenario.yml runs 701 to 712 with `updated_at` 11:01:00Z to 11:12:00Z, each with `probe` ended at its `updated_at` minus 60 seconds | jobs are requested for runs 703 to 712 and 900 only; sleep `0` |
| `test_no_environment_job_ever` | R4 | no runs in any workflow | sleep `0`, `source` `none` |
| `test_current_run_earlier_attempt_counts` | R2, R3 | `GITHUB_RUN_ATTEMPT=2`, `GITHUB_JOB=full-C3`; needs `{"probe": {"result": "success", "outputs": {"environment_released_at": "1795865700"}}, "full-C0": {"result": "skipped", "outputs": {}}}` (elapsed 1500); current run 900 also lists `full-C3` attempt 1 completed 11:58:20Z (elapsed 100) and own `full-C3` attempt 2 in progress | sleep `1101`, `source` `handover_and_lookup` |
| `test_handover_only_in_first_attempt` | R2, R4 | `GITHUB_JOB=full-C0`; needs `{"probe": {"result": "failure", "outputs": {"environment_released_at": "1795866600"}}}` (elapsed 600) | sleep `601`, `source` `handover`; only `/repos/example/repository` is requested |
| `test_handover_uses_latest_non_skipped_need` | R2 | `GITHUB_JOB=full-C3`; needs `probe` `success` with `1795865200` (elapsed 2000), `full-C0` `success` with `1795866900` (elapsed 300) | sleep `901`, `source` `handover` |
| `test_handover_missing_or_invalid` | R2, R5 | needs with a non-skipped entry whose outputs are `{}`; or `"12a"`; or 13 digits; or `PARCHWELL_GAP_NEEDS` of `[1]`, `not json`, `{"probe": "x"}` | sleep `1200`; `handover_missing` for the first three, `needs_invalid` for the last three |
| `test_null_or_empty_needs_take_the_lookup` | R2 | `PARCHWELL_GAP_NEEDS` empty, `null`, `{}`, `{"probe": {"result": "skipped", "outputs": {}}}`, with run 800 as in the first lookup case | sleep `601`, `source` `lookup` each |
| `test_date_missing` | R4, R5 | hand-over case with no `Date` header, then with `Date: yesterday` | sleep `1200`, `date_missing` |
| `test_http_and_body_failures` | R5 | runs page status 500; status 302 with `Location`; body `[]`; body `not json`; body of 4194305 bytes | sleep `1200`; `http_500`, `http_302`, `response_invalid`, `response_invalid`, `response_byte_cap`; the 302 target is never requested |
| `test_pagination` | R3, R5 | scenario.yml with `total_count` 150 over two pages; then 1001 over pages of 100; then a second page with a different `total_count`; then an empty second page | first: both pages read and the result as for its latest job; then `pagination_cap`, `pagination_shape`, `pagination_shape`, each sleep `1200` |
| `test_own_job_missing` | R3 | current run lists no `probe` in progress; then two | sleep `1200`, `own_job_missing` |
| `test_environment_and_token_checks` | R5 | `GITHUB_TOKEN` empty; `GITHUB_RUN_ATTEMPT=0`; `GITHUB_RUN_ID=abc`; `GITHUB_REPOSITORY` unset | sleep `1200`; `token_missing`, then `environment_invalid` for the rest; no request made |
| `test_wrapper_falls_back_when_python_fails` | R5 | a fake `python3` first on `PATH` that exits 1; then one that prints `5000`; then one that prints `abc` | sleep `1200` and `wait_seconds=1200` each; the step exits 0 |
| `test_no_secret_in_logs` | R5 | the first lookup case and `test_http_and_body_failures` with a body containing `synthetic-token` | standard error contains neither `synthetic-token` nor the body |
| `test_release_records_date` | R6 | `Date: Sat, 28 Nov 2026 12:00:00 GMT` | `$GITHUB_OUTPUT` holds exactly `released_at=1795867200`; exit 0 |
| `test_release_never_fails` | R6 | server status 500; no `Date`; a fake `python3` that exits 1 | no `released_at` line; exit 0 each |

Changes to existing tests. Each keeps its assertion's strength and adds only the new steps; each listed change is forced by R1, R3, R6, R7 or R8:

- `infra/scripts/phase/tests/test_workflow.py`, `WorkflowTests.test_job_topology_routing_and_main_guards`: `steps[0]` guard becomes `steps[1]`; `steps[2]` select becomes `steps[3]`; `steps[1]` checkout becomes `steps[2]`; `assertLess(2, login)` and `assertLess(2, index)` become `assertLess(3, ...)`; it also asserts `steps[0]['id'] == 'environment_gap'` (R1).
- Same file, `test_reports_and_cleanup`: the exact `full-C3` id list gains `environment_gap` first; the `REQUIRED_STEPS` strings for `probe` and `full-C0` become `environment_gap guard checkout select tools prepare azure_session`, and for `full-C3` `environment_gap guard checkout select allowed stop_prepare azure_session stop` (R7).
- Same file, `test_final_workload_predicates_and_exact_job_order`: the `probe` and `full-C0` lists gain `environment_gap` first and `environment_release` last; `full-C3` gains `environment_gap` first (R1, R6).
- Same file, `test_batch_topology_and_exact_steps`: the `batch` list gains `environment_gap` first; `batch`'s `REQUIRED_STEPS` becomes `environment_gap guard checkout select tools prepare azure_session`; `batch-stop` is unchanged (R1, R7).
- Same file, `B10AbruptWorkflowTests.test_guards_before_login_with_real_shell_and_no_cloud`: for `trial`, `steps[0]` guard becomes `steps[1]`, `assertLess(0, ...)` becomes `assertLess(1, ...)`, and the guard run under `subprocess` is `self.trial['steps'][1]['run']`; for `stop`, unchanged (R1). `test_only_diagnostic_upload_and_required_steps_match` holds once `trial`'s `REQUIRED_STEPS` starts with `environment_gap` (R7).
- Same file, `B10AbruptWorkflowTests.BASE_WORKFLOWS`: as R8.
- `infra/scripts/tests/test_c18_stop_smoke_workflow.py`: `SMOKE_STEPS` gains `environment_gap` first (R1).
- `infra/scripts/tests/test_archive_smoke_workflow.py`, `test_guard_prepare_preflight_apply_and_probe_order`: the `ordered` list gains `environment_gap` first (R1).

Standing fixture rule (modelled on [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2). When an existing test's fixture is rejected by a check this plan adds, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; or (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it, including each change listed above. The cold review and Codex review check each listed change.

## 7. Deployment assumptions

None about a deployed container, image, chart or runtime of this repository: the change adds no image, chart or Azure resource. The GitHub behaviour the steps rely on is in C6, each item with its documentation or recorded output and, where undocumented, its effect when it does not hold.

## 8. Acceptance

The implementer runs, on the branch, and records each in the PR (docs/agents/pull-requests.md "Verification gates"; this change touches no `src/` or `tests/` file, so steps 1 and 3 there do not apply and the offline checks below are its verification):
1. `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'`: passes, with `test_environment_gap` and the phase bridge's `test_workflow` cases run.
2. `bash infra/scripts/lifecycle/check-offline.sh` with the pinned tools (`PARCHWELL_TOOLS_DIRECTORY` set after `install-tools.sh`): passes, including `actionlint` on every workflow and the mirror `cmp` checks. Where the pinned tools cannot be installed in the session, the same command in the pull request's hosted `dotnet-verification.yml` run (line 215 on `main`) is the evidence, and the PR says so.
3. `cmp` of each changed workflow with its copy: identical (four pairs).
4. A script that checks the eight `environment_gap` steps and the two `environment_release` steps are byte-identical by job, and that the diff against the base touches only the files of section 2.
5. `npm run check:docs`: warnings disposed under docs/agents/pull-requests.md rule 8.
6. The hosted `.NET verification` check on the final head passes (GOVERNANCE "Merge rule").

Merge: Hari merges (AGENTS.md hard safety rule 8; the paths are protected).

## 9. Deferred work

- Environment wait timer to none. Evidence: decision 7244561075 point 3. Not on the verdict path before merge: until Hari acts, the 20 minute environment timer and the step both apply, which can only lengthen a gap. Responsible: Hari, told by the control session when the pull request merges. Stage: after merge. Completion evidence: Hari's statement, recorded by the control session. It blocks nothing in this plan.
- First observation. Evidence needed: the next run that an approved plan or Hari's decision already names, after the merge, shows each covered job's `environment_gap` log line and `wait_seconds`, and the gap between the previous covered job's `completed_at` and the next covered job's guard step start. Responsible: the control session that dispatches that run. Stage: after merge, within that run's existing authority; this plan authorizes no run. Workload bound: no extra run. Exhaustion action: `record the gap and continue`. Completion evidence: the run link and the measured gaps in that issue's record. It blocks no gate of this plan; a gap under 1200 seconds is a finding for a fix issue.

## 10. Plan-check questions (docs/agents/factory.md "Item lifecycle" step 1)

(a) Effort that scales with a number unknown at planning time: none in the implementation; the tests are fixed. At run time the lookup's work scales with the number of runs and jobs, capped by `RUN_PAGE_CAP` 10 per workflow, `INSPECTED_RUNS` 10 plus the current run, `JOB_PAGE_CAP` 3, 30 seconds and 4 MiB per response and 300 seconds overall. Exhaustion of any cap waits the full 1200 seconds (R5).

(b) Stricter than its authority, and why: decision 7244561075 is the parent; there is no parent plan. Stricter: a job of a re-run attempt also does the lookup, because GitHub keeps the outputs of jobs not re-run (C6), so a hand-over alone could miss the previous attempt's job; an unknown job name waits the full gap rather than being ignored; the release step never fails, so it cannot skip `full-C0`; the job token gains `actions: read` per covered job, not per workflow.

(c) Tests that depend on code, data or behaviour neither on `main` nor in the pull request: the behaviour tests run against a local fake API, not GitHub. The GitHub behaviour they model is in C6: documented items are cited; job names, skipped jobs' `completed_at` and the `updated_at` relation were checked against recorded output of GitHub's API on 2026-11-28; the `Date` clock agreement is inferred and stated. Section 7 lists no deployment assumption.

## 11. Size estimate

Estimate, 2026-11-28, from the step shapes above, totals computed by script: about 120 lines per `environment_gap` step (a short bash wrapper around a Python program of about 100 lines) in 8 jobs, about 30 lines per release step in 2 jobs and 4 permission lines per covered job give about 1,050 lines in the 5 workflows and 930 in the 4 copies; about 600 lines for the new test file and 30 for the existing test changes; 2 lines in `docs/operations/lifecycle.md`. About 2,600 changed lines in 14 files. Size is reported, not enforced.

## 12. Sources

- Issue #609 and decisions 7244477217 and 7244561075; #618 decision 7244404713.
- On `main` at the base: `.github/workflows/scenario.yml` (lines 51 to 63, 290 to 295, 516 to 571, 755 to 784, 785 to 789), `archive-smoke.yml`, `b10-abrupt-trial.yml`, `c18-stop-smoke.yml`, `cluster-smoke.yml`, `sweeper.yml` (line 9), `infra/scripts/lifecycle/dispatch-state.py`, `infra/scripts/lifecycle/check-offline.sh`, `infra/scripts/phase/phase.py` (`report`, lines 1738 to 1777), `infra/scripts/phase/tests/test_workflow.py`, `infra/scripts/phase/tests/test_storage_readiness_workflow.py`, `infra/scripts/tests/test_c18_stop_smoke_workflow.py`, `infra/scripts/tests/test_archive_smoke_workflow.py`, `tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowBudgetContractTests.cs` and `WorkflowAuthenticationContractTests.cs` (their line counts of `timeout-minutes: 360` and of job-level `if:` are unaffected), `docs/operations/lifecycle.md` (line 128 and "Actions and recovery").
- GitHub documentation pages in C6, read 2026-11-28 with WebFetch; RFC 9110 section 6.6.1, read 2026-11-28.
- Recorded output in C6 and the job times in section 5, read with `gh api` on 2026-11-28.

## 13. Open questions for Hari

None.

## 14. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract (C1 to C7), a requirement (R1 to R8), a literal expected value in section 6, or the scope (section 2).
