# Environment gap: contract-grade plan (issue #609)

Revision: R2.

This plan puts the 20 minute gap between environment jobs into the workflows themselves. Before each job that uses the GitHub environment `parchwell-scenarios`, a small job with no environment, no Azure credential and no secret reads from the GitHub Actions jobs API when the previous such job ended, and sleeps until 20 minutes after that. The environment job needs the small job, so it keeps its own full job time limit. After the pull request merges, Hari sets the environment's own wait timer to none. One pull request, `environment-gap`, does the work; Hari merges it because it changes files under `.github/workflows/`.

Base commit: `main` at `94c40bdaf7e255c500f2297f03b35fed03bc0030` (the merge of pull request #629).

Models: plan drafting on `claude-opus-5-5` (CLAUDE.md "Model bindings"). Reader subagents on Opus.

## Changes since R1

R1 is `items/609/plan-environment-gap.md` at `d227eb68fbbfb81649d9dc6b2ca6f467374f300c`, checked in [plan check 7245629257](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/609#issuecomment-7245629257). R2 applies [decision 7251979799](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/609#issuecomment-7251979799).

1. The wait moves out of the environment jobs into a separate job before each of them (decision 7251979799 point 1). R1's first step `environment_gap` in each environment job, its hand-over through `PARCHWELL_GAP_NEEDS`, the release step `environment_release`, the job output `environment_released_at`, the `Date` header readings and the job-level `permissions` on the environment jobs are removed. The environment jobs' steps, `env`, `permissions`, `timeout-minutes` and outputs no longer change.
2. Check finding 1 (the hand-over end came before the job's end): the end is now always the previous job's `completed_at` from the jobs API, which comes after its post steps (R4, C6).
3. Check finding 2 (the C18 test that forbids `archive` in the smoke job's run text): the wait is no longer in that job, so that assertion is untouched. The test map lists every existing test that the new jobs do change (section 6), each with its literal replacement.
4. Check finding 3 (the 360 minute budget): the environment jobs keep their full `timeout-minutes`; the wait job has its own 30 minute bound (section 5).
5. Check finding 4 (untested failure paths and the deadline seam): every failure name in C4 has a test with literal inputs and expected values, and the deadline and timeout tests patch module constants of the loaded program (section 6, "Seams").
6. Check finding 5 (`apply in revision`): applied; the recorded-output sentence in C6 now reads as the check gave it, re-read on 2026-11-29.
7. The program moves from inline workflow text into the new file `infra/scripts/lifecycle/environment-gap.py`, which the wait job checks out, because the wait job may check out the repository: it holds no Azure credential.
8. Two risks that R1 did not name are under "Open questions for Hari": a re-run of one environment job alone does not re-run its wait job, and a wait job that does not succeed skips `full-C3`, which carries the dispatch-end AKS stop.

## 1. Goal and authority

Goal: a job that uses `parchwell-scenarios` never starts sooner than 1200 seconds (20 minutes) after the `completed_at` of the previous job that used `parchwell-scenarios`, without the environment wait timer, without Hari's timing, and without using the environment job's own time limit.

Authority, in creation order (docs/agents/factory.md "Item lifecycle" step 3), read with `python3 scripts/decision-log.py --issue 609`, exit 0, on 2026-11-29:

1. Issue #609 body, `updated_at` 2026-11-29T06:38:36Z. It is a proposal and authorizes nothing by itself.
2. [Decision 7244477217](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/609#issuecomment-7244477217). Its point 1 is replaced by item 4. It links [#618 decision 7244404713](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7244404713) (20 minute wait timer, required reviewers removed, deployment branches `main` only).
3. `ready-for-agent` applied by `haripraghash` at 2026-11-28T19:27:19Z (issue events API). No comment names a tool, so Claude Code implements (AGENTS.md "Implementer and reviewer").
4. [Decision 7244561075](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/609#issuecomment-7244561075): the five workflows and their copies (point 1), the value of 1200 seconds after the previous job's end (point 2), the environment change after merge (point 3), no second environment or federated credential (point 4), the time-limit check (point 5), and the route (point 6). Its point 1's placement of the wait as each job's first step is replaced by item 5.
5. [Decision 7251979799](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/609#issuecomment-7251979799): the wait moves into its own job before each environment job, with no environment, no Azure credential or resource and no secrets; it reads `completed_at` from the jobs API; the environment job `needs` it; a run's first wait job reads the last such job of any earlier run; a failed or ambiguous read waits the full 20 minutes (point 1). Findings 2 and 4 are fixed without loosening, deleting or skipping any assertion, and the `apply in revision` finding is applied (point 3). Point 4 keeps the rest of decision 7244561075. Point 5: one fresh check, then Hari approves with an `## Approval`.

Recognition notes. None of the decisions carries `Confirmation: thumbs-up required`. Decision 7251979799 directs the revision of a plan that was never approved; it amends no approved plan, relaxes no cap and accepts no risk by name (step 3). There is no parent item plan and no scenario hypothesis, so the plan template's scientific fields do not apply. Decision 7244561075 point 6 says every file the session changes is under `.github/workflows/` or its committed copy; this plan also adds a script and a test file and changes existing tests and one operations document (section 2), which the workflow change needs. Hari merges the pull request either way. The wait job's `GITHUB_TOKEN` is the job's automatic token, not a repository or environment secret; decision 7251979799 point 1 ("has no secrets") is read that way.

The issue body's "What a plan must settle", answered:
- Credentials for later jobs without a reviewer: not needed. Required reviewers are already removed (decision 7244404713 point 2); no second environment or federated credential (decision 7244561075 point 4).
- What stops a later job when the first did not run: unchanged for `full-C0`, which needs `probe` and is skipped when it fails. `full-C3` runs under `always()` so the dispatch-end AKS stop runs (`scenario.yml` line 518 at the base); its workload runs only when its `allowed` step says so (lines 556 to 571). R2 adds the condition that its wait job succeeded (C5); the consequence is open question 2.
- Hard safety rules 2, 5, 6 and 8 and blueprint section 9: no text changes. The wait job reaches no Azure (section 5). Open question 2 names the one effect on rule 6's dispatch-end AKS stop.
- The value: 1200 seconds after the previous job's `completed_at` (decisions 7244561075 point 2 and 7251979799 point 1).
- Which workflows: the five that use `parchwell-scenarios` (decision 7244561075 point 1).

## 2. Scope

One pull request, `environment-gap`, on branch `claude/609-environment-gap`. It is one coherent piece: one workflow behaviour, its program, its tests and its operations text ("Split by scope").

Files allowed to change:
- `.github/workflows/scenario.yml` and `docs/operations/workflows/scenario.yml.txt`
- `.github/workflows/archive-smoke.yml` and `docs/operations/workflows/archive-smoke.yml.txt`
- `.github/workflows/b10-abrupt-trial.yml` and `docs/operations/workflows/b10-abrupt-trial.yml.txt`
- `.github/workflows/c18-stop-smoke.yml` and `docs/operations/workflows/c18-stop-smoke.yml.txt`
- `.github/workflows/cluster-smoke.yml` (it has no committed copy on `main`)
- `infra/scripts/lifecycle/environment-gap.py` (new)
- `infra/scripts/tests/test_environment_gap.py` (new)
- `infra/scripts/phase/tests/test_workflow.py`
- `infra/scripts/tests/test_c18_stop_smoke_workflow.py`
- `tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowAuthenticationContractTests.cs`
- `docs/operations/lifecycle.md`

Paths that must not change: every other file, including `sweeper.yml`, `wait-timer-test.yml`, `infra/scripts/lifecycle/dispatch-state.py`, `infra/scripts/phase/phase.py`, `infra/scripts/phase/phase.sh`, `infra/scripts/lifecycle/check-offline.sh`, `infra/scripts/tests/test_archive_smoke_workflow.py`, `src/`, every other file under `tests/`, `docs/blueprint.md`, AGENTS.md, CLAUDE.md, `docs/agents/` and `results/`. In the five workflows, nothing changes except the added wait jobs (C2), the `needs` of the eight covered jobs and the `if` of `full-C3` (C5), and the comment line R8 allows.

## 3. External contracts

### C1. Covered jobs and their wait jobs

The covered jobs are exactly the jobs whose `environment` is `parchwell-scenarios` on `main` at the base (`scenario.yml` lines 62, 294, 520, 788; `archive-smoke.yml` line 14; `b10-abrupt-trial.yml` line 21; `c18-stop-smoke.yml` line 21; `cluster-smoke.yml` line 14):

| Workflow | Covered job | Wait job | Wait job `needs` | Covered job `needs` after |
|---|---|---|---|---|
| `scenario.yml` | `probe` | `probe-gap` | none | `[probe-gap]` |
| `scenario.yml` | `full-C0` | `full-C0-gap` | `[probe]` | `[probe, full-C0-gap]` |
| `scenario.yml` | `full-C3` | `full-C3-gap` | `[probe, full-C0]` | `[probe, full-C0, full-C3-gap]` |
| `scenario.yml` | `batch` | `batch-gap` | none | `[batch-gap]` |
| `archive-smoke.yml` | `smoke` | `smoke-gap` | none | `[smoke-gap]` |
| `b10-abrupt-trial.yml` | `trial` | `trial-gap` | none | `[trial-gap]` |
| `c18-stop-smoke.yml` | `smoke` | `smoke-gap` | none | `[smoke-gap]` |
| `cluster-smoke.yml` | `smoke` | `smoke-gap` | none | `[smoke-gap]` |

Each wait job is placed in the `jobs` mapping immediately before its covered job. The other jobs of those five workflows use `parchwell-sweeper` and only stop AKS: `scenario.yml` `batch-stop`, and `stop` in `archive-smoke.yml`, `b10-abrupt-trial.yml` and `c18-stop-smoke.yml`. They do not change; their `needs` stay `[batch]`, `[smoke]`, `[trial]` and `[smoke]`.

Resulting job order: `scenario.yml` `probe-gap, probe, full-C0-gap, full-C0, full-C3-gap, full-C3, batch-gap, batch, batch-stop`; `archive-smoke.yml` and `c18-stop-smoke.yml` `smoke-gap, smoke, stop`; `b10-abrupt-trial.yml` `trial-gap, trial, stop`; `cluster-smoke.yml` `smoke-gap, smoke`.

### C2. The wait job

Every wait job is this text, with `<id>` its job id from C1, and with the `needs` line present only when C1 gives the wait job `needs` and the `if` line present only when its covered job has an `if`:

```yaml
  <id>:
    needs: [<the wait job's needs from C1>]
    if: <the covered job's `if` text on main at the base, byte for byte>
    runs-on: ${{ vars.PARCHWELL_RUNNER_LABEL }}
    timeout-minutes: 30
    permissions:
      actions: read
      contents: read
    steps:
      - name: Check out the main head this run started from
        id: checkout
        uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          ref: ${{ github.sha }}
          persist-credentials: false
      - name: Wait for the gap after the previous environment job
        id: environment_gap
        shell: bash
        env:
          GITHUB_TOKEN: ${{ github.token }}
        run: |
          set -uo pipefail
          wait_seconds="$(python3 infra/scripts/lifecycle/environment-gap.py)" || wait_seconds=1200
          if [[ ! "$wait_seconds" =~ ^(0|[1-9][0-9]{0,3})$ ]] || (( wait_seconds > 1201 )); then wait_seconds=1200; fi
          printf 'wait_seconds=%s\n' "$wait_seconds" >> "$GITHUB_OUTPUT"
          sleep "$wait_seconds"
```

So `probe-gap`, `full-C0-gap` and `batch-gap` carry the `if` of `probe`, `full-C0` and `batch` at the base (lines 60, 292 and 786), and `full-C3-gap` carries `full-C3`'s `if` at the base (line 518), without the term C5 adds. `smoke-gap` and `trial-gap` have no `if`, because their covered jobs have none. A wait job has no `environment`, no `env` at job level, no `outputs`, no `continue-on-error` and no reference to `secrets`. None of the five workflows has a top-level `env` or `defaults` that a wait job would inherit (their top-level keys are `name`, `on`, `permissions`, `concurrency` and `jobs`).

### C3. The program `infra/scripts/lifecycle/environment-gap.py`

Standard-library Python 3. It defines its constants at module level, reads them at call time (not as default argument values), defines `main() -> int`, and runs `sys.exit(main())` only under `if __name__ == "__main__":`, so a test can load the file with `importlib.util.spec_from_file_location` and patch a constant before calling `main()`. Its constants, by these exact names and values:

| Name | Value |
|---|---|
| `GAP_SECONDS` | `1200` |
| `FAILURE_WAIT_SECONDS` | `1200` |
| `WORKFLOWS` | `("scenario.yml", "archive-smoke.yml", "b10-abrupt-trial.yml", "c18-stop-smoke.yml", "cluster-smoke.yml")` |
| `ENVIRONMENT_JOBS` | `frozenset({"probe", "full-C0", "full-C3", "batch", "smoke", "trial"})` |
| `GAP_JOBS` | `frozenset({"probe-gap", "full-C0-gap", "full-C3-gap", "batch-gap", "smoke-gap", "trial-gap"})` |
| `OTHER_JOBS` | `frozenset({"batch-stop", "stop"})` |
| `RUN_PAGE_CAP` | `10` |
| `JOB_PAGE_CAP` | `3` |
| `INSPECTED_RUNS` | `10` |
| `REQUEST_TIMEOUT_SECONDS` | `30` |
| `LOOKUP_DEADLINE_SECONDS` | `300` |
| `MAX_BYTES` | `4194304` |

Inputs: the environment variables `GITHUB_TOKEN`, `GITHUB_API_URL`, `GITHUB_REPOSITORY`, `GITHUB_RUN_ID`, `GITHUB_RUN_ATTEMPT` and `GITHUB_JOB`. Every request carries `Authorization: Bearer <GITHUB_TOKEN>`, `Accept: application/vnd.github+json`, `X-GitHub-Api-Version: 2022-11-28` and `User-Agent: parchwell-environment-gap`, the same headers as `dispatch-state.py` lines 83 to 88 apart from the user agent, and follows no redirect.

Output: exactly one line on standard output, the wait in whole seconds as a decimal integer from 0 to 1201; and exactly one JSON object on one line on standard error with the keys `event` (always `environment_gap`), `source`, `reason`, `wait_seconds`, `end` and `now`. `source` is `lookup`, `none` or `failure`. `reason` is `null` unless `source` is `failure`; then it is one of the failure names in C4. `end` and `now` are the UTC timestamps used, in the form `2026-11-28T12:00:00Z`, or `null` when not known. The exit status is 0 in every case the program handles, failures included.

### C4. Failure names

`token_missing`, `environment_invalid`, `http_<status code>`, `request_timeout`, `response_invalid`, `response_byte_cap`, `pagination_shape`, `pagination_cap`, `run_shape`, `job_shape`, `unknown_job`, `environment_job_running`, `own_job_missing`, `clock_order`, `lookup_deadline`. Their triggers are in R3 and R5.

### C5. Changes to the covered jobs

- `needs` of each covered job becomes the value in C1's last column, with the wait job last. In `scenario.yml` the existing one-line flow form is kept (`needs: [probe, full-C0-gap]`); a covered job that had no `needs` gets `needs: [<wait job>]` as its first key, where the wait job's `needs` would sit.
- `full-C3`'s `if` changes from `(always() && inputs.scenario != 'probe-batch' && ...` to `(always() && needs.full-C3-gap.result == 'success' && inputs.scenario != 'probe-batch' && ...`. The rest of the expression is unchanged. No other `if` of a covered job changes; `probe`, `full-C0`, `batch`, `smoke` and `trial` need no new term, because without a status function GitHub applies `success()`, so they run only when their wait job succeeded (C6).
- Nothing else in a covered job changes.

### C6. GitHub behaviour the wait relies on

Documented. The R1 quotes were checked by plan check 7245629257 on 2026-11-28; the quotes added in R2 were read on 2026-11-29 through a web-fetch subagent (no documentation MCP tool covers GitHub), and the `needs` quotes come from the raw source of the reusable section that the workflow-syntax page includes.
- List jobs for a workflow run: `filter` "Filters jobs by their completed_at timestamp"; "all returns all jobs for a workflow run, including from old executions of the workflow run". The job `status` is one of `queued`, `in_progress`, `completed`, `waiting`, `requested`, `pending`; `conclusion` is one of `success`, `failure`, `neutral`, `cancelled`, `skipped`, `timed_out`, `action_required` or null; `completed_at` is a nullable date-time; `run_attempt` is an integer. The page states no sort order. [Workflow jobs](https://docs.github.com/en/rest/actions/workflow-jobs).
- List workflow runs: `status` "Returns workflow runs with the check run status or conclusion that you specify", `completed` among its values; `per_page` "max 100"; "Anyone with read access to the repository can use this endpoint"; "This endpoint will return up to 1,000 results for each search when using" `status`. No sort order is stated, so the program sorts (R3). [Workflow runs](https://docs.github.com/en/rest/actions/workflow-runs).
- "The rate limit for `GITHUB_TOKEN` is 1,000 requests per hour per repository." [Rate limits](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api).
- `needs`: "Use `jobs.<job_id>.needs` to identify any jobs that must complete successfully before this job will run." If a needed job fails or is skipped, the jobs that need it are skipped unless they use a conditional expression that lets them continue (paraphrase of the next sentence, which is longer than the subagent's quote limit). To run a job even when a job it depends on did not succeed, "use the `always()` conditional expression in `jobs.<job_id>.if`". [Source of the `needs` section](https://raw.githubusercontent.com/github/docs/main/data/reusables/actions/jobs/section-using-jobs-in-a-workflow-needs.md), included in [Workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax).
- "A default status check of `success()` is applied unless you include one of these functions." [Expressions](https://docs.github.com/en/actions/reference/workflows-and-actions/expressions), "Status check functions".
- Permissions: "You can use `permissions` either as a top-level key, to apply to all jobs in the workflow, or within specific jobs", and "If you specify the access for any of these permissions, all of those that are not specified are set to `none`" (workflow syntax, checked 2026-11-28). The sweeper already holds `actions: read` for the same API (`sweeper.yml` lines 7 to 10).
- Job `timeout-minutes` "Default: 360" (workflow syntax, checked 2026-11-28).
- Re-runs: "When you re-run failed jobs or a specific job, GitHub also re-runs the jobs that depend on them. Jobs that aren't included keep their outputs from the previous attempt, which the newly run jobs can use." A re-run uses "the same `GITHUB_SHA` (commit SHA) and `GITHUB_REF` (git ref) of the original event". [Re-run workflows and jobs](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs). That a wait job, which a covered job needs and which does not depend on it, is not re-run when only the covered job is re-run is inferred from the first sentence; it is open question 1.
- `GITHUB_JOB` "The job_id of the current job"; `GITHUB_RUN_ID` "does not change if you re-run the workflow run"; `GITHUB_RUN_ATTEMPT` "A unique number for each attempt of a particular workflow run"; `GITHUB_API_URL` "Returns the API URL". [Variables](https://docs.github.com/en/actions/reference/workflows-and-actions/variables).
- Concurrency: "there can be at most one running job or workflow in a concurrency group at any time". All five workflows and the sweeper use the workflow-level group `parchwell-ephemeral`. [Concurrency](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency).

Recorded output, not documented. Read with `gh api` in this planning session on 2026-11-29 at 06:44Z, while no run of the five workflows was in progress (all 80 runs listed had status `completed`), over every run of the five workflows with `filter=all`: 80 runs and 289 jobs, counted by script.
- The jobs API reports each job's `name` as its job id, because no job of these workflows has a `name:` key: the names seen were exactly `probe`, `full-C0`, `full-C3`, `batch`, `batch-stop` (`scenario.yml`), `smoke`, `stop` (`archive-smoke.yml`, `c18-stop-smoke.yml`), `trial`, `stop` (`b10-abrupt-trial.yml`) and `smoke` (`cluster-smoke.yml`). The wait jobs have no `name:` key either. The program depends on this only for efficiency: a non-skipped name in none of `ENVIRONMENT_JOBS`, `GAP_JOBS` and `OTHER_JOBS` is `unknown_job`, which waits the full 1200 seconds.
- 149 jobs with conclusion `skipped` carried a `completed_at`; 55 of them had a `completed_at` before their `started_at`, 49 by 1 second and the others by 7 to 161 seconds. The program ignores skipped jobs (R3).
- Every job object carried `run_attempt`. The one run with a second attempt (run 40081651458) listed the jobs of both attempts under `filter=all`, each with its own `run_attempt`.
- In the 60 pairs where a job and a job it needs both ran in the same attempt (`full-C0` after `probe`, `full-C3` after `probe` or `full-C0`, `stop` after `trial` or `smoke`, `batch-stop` after `batch`), the dependent job's `started_at` was 1 to 36956 seconds after the needed job's `completed_at`, median 56.5; never earlier. The program relies on this only for its own job's start: an environment job still `in_progress` when its wait job reads it is `environment_job_running`, which waits the full 1200 seconds.
- No completed run had an `updated_at` earlier than the `completed_at` of any of its jobs. The program uses `updated_at` only to choose which runs to inspect (R3). Limit: a job that ended within the last 1200 seconds in a run outside the 10 most recently updated completed runs of the five workflows is not seen. Because all five workflows share one concurrency group, that needs 10 later completed runs inside 20 minutes; the program does not detect it.

Inferred, not documented: a job's `started_at` and an earlier job's `completed_at` come from the same GitHub clock, so their difference is exact to the one second the program adds (R4).

### C7. Operations text

In `docs/operations/lifecycle.md`, section "Actions and recovery", line 128, the fragment `and requires contents:read/id-token:write.` becomes `and requires contents:read/id-token:write; its \`smoke-gap\` job holds only actions:read and contents:read (environment gap below).` A new paragraph follows the paragraph that begins "The sweeper keeps its existing 15-minute schedule.", as the one place that states the rule; the workflows and tests cite it:

> Before each job that uses `parchwell-scenarios`, a wait job (`probe-gap`, `full-C0-gap`, `full-C3-gap`, `batch-gap`, `smoke-gap` or `trial-gap`) runs [environment-gap.py](../../infra/scripts/lifecycle/environment-gap.py) and sleeps, so that the environment job starts at least 1200 seconds (20 minutes) after the `completed_at` of the previous job that used `parchwell-scenarios` ([decision 7251979799](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/609#issuecomment-7251979799); the value is Hari's, from [decision 7244404713](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7244404713)). The wait job has no environment, no Azure credential and no secret; it holds only actions:read and contents:read and a 30-minute bound, and the environment job needs it, so the environment job keeps its own bound. It reads the jobs of the current run, every attempt, and of the 10 most recently updated completed runs of the five workflows that use the environment: at most 10 pages of 100 runs per workflow, 3 pages of jobs per run, 30 seconds and 4 MiB per response and 300 seconds overall. Any failure or unexpected job waits the full 1200 seconds. A re-run of an environment job alone does not re-run its wait job, so a re-run of these workflows re-runs all jobs. If `full-C3-gap` does not succeed, `full-C3` is skipped and the sweeper stops AKS under the idle delay above.

The last two sentences hold only if Hari answers open questions 1 and 2 with the recommended options; otherwise they follow his answer.

## 4. Requirements

R1. Placement. WHEN the workflows are read, THEN each covered job of C1 has its wait job, with exactly the text of C2, immediately before it in the `jobs` mapping, and its `needs` as C1's last column; no other job id ends in `-gap`; the `run` text of `environment_gap` is identical in all eight wait jobs.

R2. Conditions. WHEN a covered job other than `full-C3` would run under its `if`, THEN its wait job runs under the same `if`, and the covered job runs only if the wait job succeeded (default `success()`, C6). WHEN `full-C3`'s `if` at the base is true, THEN `full-C3-gap` runs, and `full-C3` runs only if `needs.full-C3-gap.result == 'success'`.

R3. Lookup. WHEN `main()` runs with valid inputs (R5), THEN, within `LOOKUP_DEADLINE_SECONDS`:
1. for each workflow in `WORKFLOWS`, it reads `GET {GITHUB_API_URL}/repos/{GITHUB_REPOSITORY}/actions/workflows/{file}/runs?status=completed&per_page=100&page={n}` for `n` from 1 until it holds `total_count` runs; needing more than `RUN_PAGE_CAP` pages is `pagination_cap`;
2. it drops any run whose `id` equals `GITHUB_RUN_ID`, sorts the rest by `updated_at`, newest first, ties by larger `id` first, and keeps the first `INSPECTED_RUNS`;
3. for each kept run and for the current run, it reads `GET .../actions/runs/{id}/jobs?filter=all&per_page=100&page={n}` until it holds `total_count` jobs; needing more than `JOB_PAGE_CAP` pages is `pagination_cap`;
4. a job with `conclusion` `skipped` is ignored;
5. a job whose `name` is in none of `ENVIRONMENT_JOBS`, `GAP_JOBS` and `OTHER_JOBS` is `unknown_job`;
6. a job whose `name` is in `ENVIRONMENT_JOBS` and whose `status` is `in_progress` is `environment_job_running`; one whose `status` is `queued`, `waiting`, `requested` or `pending` is ignored;
7. a job whose `name` is in `ENVIRONMENT_JOBS` and whose `status` is `completed` counts; its `completed_at` must not be null (else `job_shape`); the end is the latest counted `completed_at`, or none when no job counts;
8. in the current run, exactly one job has `name` equal to `GITHUB_JOB`, `status` `in_progress` and `run_attempt` equal to `GITHUB_RUN_ATTEMPT`; its `started_at` is "now". No such job, or more than one, is `own_job_missing`.

A page whose list key (`workflow_runs` or `jobs`) is missing or not a list, holds more than 100 items, has a `total_count` that is not a non-negative integer, changes `total_count` between pages, or is empty before the count is reached, is `pagination_shape`. A run that is not an object, or lacks an integer `id`, a parseable `updated_at` or `status` `completed`, is `run_shape`. A job that is not an object, or lacks an integer `id`, a string `name`, a `status` from C6's list, an integer `run_attempt`, a `conclusion` that is a string or null, or has a `started_at` or `completed_at` that is present, not null and not parseable, is `job_shape`. A timestamp parses only in the form `YYYY-MM-DDTHH:MM:SSZ`.

R4. Wait. WHEN the lookup ends with no end, THEN the wait is `0` with `source` `none`. WHEN it ends with an end, THEN elapsed is "now" minus the end in whole seconds; WHEN elapsed is negative, THEN it is `clock_order`; otherwise the wait is `max(0, GAP_SECONDS + 1 - elapsed)` with `source` `lookup`. The extra second covers the one-second resolution of both timestamps, so the covered job, which starts after the wait job's sleep ends, starts more than 1200 seconds after the end.

R5. Failure. WHEN `GITHUB_TOKEN` is empty or unset (`token_missing`, checked first); or `GITHUB_API_URL` does not start with `https://` or `http://127.0.0.1:`, `GITHUB_REPOSITORY` does not match `^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$`, `GITHUB_RUN_ID` or `GITHUB_RUN_ATTEMPT` does not match `^[1-9][0-9]{0,19}$`, or `GITHUB_JOB` is not in `GAP_JOBS` (`environment_invalid`); or a request returns a status other than 2xx, a redirect included (`http_<code>`); or a request does not complete within `REQUEST_TIMEOUT_SECONDS`, enforced for the whole response and not only per socket operation (`request_timeout`); or a body exceeds `MAX_BYTES` (`response_byte_cap`); or a body is not a JSON object (`response_invalid`); or the lookup passes `LOOKUP_DEADLINE_SECONDS` (`lookup_deadline`); or any check in R3 or R4 fails, THEN no further request is made, the wait is `FAILURE_WAIT_SECONDS` with `source` `failure` and that `reason`, and the program exits 0. No request is made before the input checks pass. No log line carries the token or a response body.

R6. Wrapper. WHEN the program exits non-zero, prints nothing, or prints anything other than one integer from 0 to 1201, THEN the wrapper of C2 writes `wait_seconds=1200` and runs `sleep 1200`. Otherwise it writes `wait_seconds=<n>` to `$GITHUB_OUTPUT` and runs `sleep <n>` exactly once with `n` as its only argument, `0` included. The step's exit status is `sleep`'s.

R7. Mirrors and pins. WHEN a workflow with a committed copy changes, THEN its copy changes byte for byte (AGENTS.md hard safety rule 8). The SHA-256 values for `.github/workflows/cluster-smoke.yml` and `.github/workflows/scenario.yml` in `B10AbruptWorkflowTests.BASE_WORKFLOWS` (`infra/scripts/phase/tests/test_workflow.py` lines 854 and 857) become the hashes of the committed files, and the comment's last list line (line 851) becomes `# the coordinated C5 campaign of issue #494, the full-suite mode of issue #602, the merge_group trigger of issue #618, and the environment gap of issue #609.` No other hash changes.

R8. Operations text. WHEN the pull request merges, THEN `docs/operations/lifecycle.md` holds the text of C7.

## 5. Invariants and safety rules

- No Azure in the wait job. It signs in to nothing, names no environment, reads no secret, creates nothing and runs no Terraform. It reads GitHub's REST API with its own `GITHUB_TOKEN`, which holds only `actions: read` and `contents: read` (C6: unspecified permissions are `none`, so it has no `id-token`). The pages it reads are readable by "anyone with read access to the repository" (C6), and the repository is public.
- Fail long, never short. Every failure the program or the wrapper handles waits 1200 seconds from the wait job's sleep, which starts after the previous environment job's `completed_at`. A wait job that fails outright (checkout failure, the 30-minute bound, cancellation, a lost runner) does not succeed, so its covered job is skipped and never starts early (R2).
- The environment jobs keep their own bounds: `timeout-minutes` 360, and 300 for `cluster-smoke.yml` `smoke`. Decision 7244561075 point 5's check: the wait no longer counts toward them. The wait job's own bound is 30 minutes against at most 300 seconds of lookup (plus one in-flight request of at most 30 seconds), the checkout and at most 1201 seconds of sleep. The check's estimate of 346 to 358 of 360 minutes for B10 applied to R1's in-job wait and no longer arises.
- The dispatch takes longer: each covered job starts up to about 21 minutes later than it would without a gap, as with the environment timer today. Until Hari sets that timer to none, both apply, which can only lengthen a gap. When `probe` fails, `full-C3-gap` still waits 1200 seconds after `probe` ended, so the dispatch-end AKS stop in `full-C3` comes up to about 20 minutes later than it would without a gap.
- The sweeper is unaffected: `dispatch-state.py` uses only each job's `id` and `completed_at` (lines 192 to 202) and no job name, and a run whose wait job is sleeping is `in_progress`, which already defers cleanup (lines 173 to 175). A wait job ends before its covered job starts, so the dispatch end it computes is unchanged unless the covered job is skipped, and then the wait job's end is the true end.
- `check-offline.sh` `check_workflows` constrains only jobs with `environment: parchwell-scenarios` to `workflow_dispatch` triggers (lines 99 to 103); the triggers do not change. actionlint runs on all five workflows and checks that `needs.full-C3-gap.result` names a job in `full-C3`'s `needs`.
- Unchanged: workflow triggers, `concurrency`, top-level `permissions`, environments, secrets, Azure login steps, cleanup steps and their conditions, the stop jobs, and every covered job's steps, `env`, `permissions`, `timeout-minutes` and outputs. Hard safety rules 2, 3, 5, 6, 8 and 9 hold as before, subject to open question 2 for rule 6's dispatch-end stop.
- `scenario.yml` keeps none of the strings `test_no_obsolete_text` forbids (`|| true`, `READINESS`, `PARCHWELL_COST`, `PARCHWELL_DEBUG_FAILURES`, `A01_OUTPUT`, `Parchwell.Runner`), no `continue-on-error` beyond what `assert_archive_suppression_only` allows, still exactly 5 lines `timeout-minutes: 360`, exactly 4 lines `run: bash infra/scripts/lifecycle/lifecycle.sh destroy-ephemeral` and exactly 2 steps with `lifecycle.sh stop-cluster`. `c18-stop-smoke.yml` contains no `pull_request`. No wait step is named `Enable renewable serialized Azure CLI session`. The wait job's only action is the pinned checkout already used by these workflows.
- Request load: with today's 80 runs, a wait job makes 5 run-list requests and 11 job-list requests. The worst case under the caps is 50 plus 33. Both are well under the `GITHUB_TOKEN` rate limit (C6). Once one workflow has more than 1,000 completed runs, every lookup hits `pagination_cap` and waits 1200 seconds; `scenario.yml` has 60 today.

## 6. Test map

New file `infra/scripts/tests/test_environment_gap.py`, run by the existing discovery `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'` (`dotnet-verification.yml` line 211) and by `test_bridge_discovery` in `test_workflow.py`, so it must import cleanly. It loads workflows with `yaml.BaseLoader` and loads the program by file path with `importlib.util.spec_from_file_location`, because the file name has a hyphen.

Seams. Behaviour tests call the loaded module's `main()` in-process with a patched `os.environ`, capturing standard output and standard error, against a local fake GitHub API: an HTTP server on `127.0.0.1` in a thread that serves fixed JSON per path and query, can delay or drip a response, and records each request path, query and `Authorization` header. `GITHUB_API_URL` points at it. Deadline and timeout tests set the loaded module's `REQUEST_TIMEOUT_SECONDS` and `LOOKUP_DEADLINE_SECONDS` before calling `main()` and restore them afterwards; each such test asserts it finished within its stated wall-clock bound. Wrapper tests run the `run` text of `probe-gap`'s `environment_gap` step with `bash`, with `cwd` the repository root, a fake `sleep` first on `PATH` that records its arguments and returns at once, and, where stated, a fake `python3` first on `PATH`.

Common inputs unless a case says otherwise: `GITHUB_TOKEN=synthetic-token`, `GITHUB_REPOSITORY=example/repository`, `GITHUB_RUN_ID=900`, `GITHUB_RUN_ATTEMPT=1`, `GITHUB_JOB=probe-gap`. "Now" is 2026-11-28T12:00:00Z (Unix 1795867200): the current run 900 lists its own job `{"id": 9001, "name": "probe-gap", "status": "in_progress", "run_attempt": 1, "conclusion": null, "started_at": "2026-11-28T12:00:00Z", "completed_at": null}`. A workflow not named in a case returns `{"total_count": 0, "workflow_runs": []}`. A run named in a case is `{"id": <id>, "status": "completed", "updated_at": <time>}` and a job is `{"id": <id>, "name": <name>, "status": "completed", "run_attempt": 1, "conclusion": "success", "started_at": <time>, "completed_at": <time>}` unless the case says otherwise. Each behaviour case asserts the printed wait, and the logged `source` and `reason`; a failure case also asserts exit status 0. The data are synthetic.

| Test | Requirement | Inputs | Expected |
|---|---|---|---|
| `test_covered_and_wait_jobs` | R1, C1 | every `.github/workflows/*.yml` | the set of (workflow, job) with `environment: parchwell-scenarios` equals C1's eight pairs; each has its wait job immediately before it; the job orders equal C1's "Resulting job order"; no other job id ends in `-gap`; `set(WORKFLOWS)` equals the five files; `ENVIRONMENT_JOBS`, `GAP_JOBS` and `OTHER_JOBS` equal the covered, wait and other job ids of those files |
| `test_wait_job_text` | R1, C2 | the eight wait jobs | each equals C2's mapping exactly (keys, values, step order), with `needs` as C1 and `if` equal to the covered job's base `if` (for `full-C3-gap`, `full-C3`'s `if` with `needs.full-C3-gap.result == 'success' && ` removed); no `environment`, `env`, `outputs` or `continue-on-error` key; the job's text contains no `secrets.`; the `environment_gap` `run` is identical in all eight and equals C2's five lines |
| `test_covered_job_conditions` | R2, C5 | the covered jobs | `needs` as C1's last column; `full-C3`'s `if` equals the base `if` with `needs.full-C3-gap.result == 'success' && ` inserted after `(always() && `; every other covered job's `if` equals its base text, or is absent for `smoke` and `trial` |
| `test_constants` | C3 | the loaded module | each constant of C3 has exactly its value |
| `test_lookup_from_an_earlier_run` | R3, R4 | `scenario.yml` run 800 (`updated_at` 11:51:00Z) with `probe` completed 11:30:00Z and `full-C3` completed 11:50:00Z (elapsed 600) | `601`, `source` `lookup`, `end` `2026-11-28T11:50:00Z`, `now` `2026-11-28T12:00:00Z`; every request carries `Authorization: Bearer synthetic-token`; the jobs requests use `filter=all` |
| `test_wait_boundaries` | R4 | as above with the latest end at 11:40:01Z, 11:40:00Z, 11:39:59Z, 11:39:58Z, 12:00:00Z (elapsed 1199, 1200, 1201, 1202, 0) | `2`, `1`, `0`, `0`, `1201` |
| `test_negative_elapsed` | R4, R5 | latest end 12:00:01Z (elapsed -1) | `1200`, `failure`, `clock_order` |
| `test_within_the_run` | R3, R4 | `GITHUB_JOB=full-C0-gap`; current run 900 lists `probe-gap` completed 11:39:00Z, `probe` completed 11:59:58Z (elapsed 2) and own `full-C0-gap` in progress; `scenario.yml` run 800 with `probe` completed 11:00:00Z | `1199`, `lookup` |
| `test_earlier_attempt_counts` | R3 | `GITHUB_RUN_ATTEMPT=2`, `GITHUB_JOB=full-C3-gap`; current run 900 lists `full-C0` attempt 1 completed 11:40:00Z, `full-C3` attempt 1 completed 11:58:20Z (elapsed 100), `full-C3-gap` attempt 1 completed 11:30:00Z, and own `full-C3-gap` attempt 2 in progress | `1101`, `lookup` |
| `test_skipped_stop_and_wait_jobs_do_not_count` | R3 | run 800 with `probe` completed 11:30:00Z (elapsed 1800), `full-C0` with conclusion `skipped` and `completed_at` 11:59:00Z, `stop` completed 11:58:00Z, `probe-gap` completed 11:59:30Z | `0`, `lookup` |
| `test_unstarted_environment_jobs_are_ignored` | R3 | no runs; current run 900 also lists `probe` with `status` `queued`, then `waiting`, then `pending`, then `requested`, each with `conclusion` null and `completed_at` null | `0`, `source` `none`, each |
| `test_running_environment_job_waits_full` | R3, R5 | current run 900 also lists `probe` with `status` `in_progress`; then run 800 with `trial` in progress | `1200`, `failure`, `environment_job_running`, each |
| `test_unknown_job` | R3, R5 | run 800 with a job `mystery` with conclusion `success`; then the same job with conclusion `skipped` | first `1200`, `failure`, `unknown_job`; then `0`, `none` |
| `test_latest_across_workflows` | R3 | `scenario.yml` run 800 with `probe` ended 11:30:00Z; `archive-smoke.yml` run 801 (`updated_at` 11:56:00Z) with `smoke` ended 11:55:00Z | `901` |
| `test_only_ten_most_recently_updated_runs_are_inspected` | R3 | 12 completed `scenario.yml` runs 701 to 712 with `updated_at` 11:01:00Z to 11:12:00Z, each with `probe` ended at its `updated_at` minus 60 seconds; then the same with runs 711 and 712 both at 11:12:00Z | jobs are requested for runs 703 to 712 and 900 only, each time; `0` |
| `test_current_run_is_not_listed_twice` | R3 | `scenario.yml` runs page also lists run 900 as completed | jobs for run 900 requested once; result as without that entry |
| `test_no_environment_job_ever` | R4 | no runs in any workflow | `0`, `source` `none`, `end` `null` |
| `test_http_and_body_failures` | R5 | the first runs page returns status 500; status 302 with `Location: /elsewhere`; body `[]`; body `not json`; body of 4194305 bytes | `1200` each; `http_500`, `http_302`, `response_invalid`, `response_invalid`, `response_byte_cap`; `/elsewhere` is never requested; no request follows the failing one |
| `test_request_timeout` | R5 | `REQUEST_TIMEOUT_SECONDS=1`; the first runs response sends its headers, then one byte of body every 0.4 s for 5 s | `1200`, `request_timeout`; finished within 3 s |
| `test_lookup_deadline` | R5 | `REQUEST_TIMEOUT_SECONDS=1`, `LOOKUP_DEADLINE_SECONDS=2`; every response delayed 0.6 s | `1200`, `lookup_deadline`; finished within 5 s |
| `test_run_pagination` | R3, R5 | `scenario.yml` with `total_count` 150 over two pages of 100 and 50; then `total_count` 1001 over pages of 100; then a second page with `total_count` 151; then an empty second page; then a page of 101 runs; then a page without `workflow_runs`; then `total_count` `-1` | first: both pages read and the result from its latest job; then `pagination_cap`, `pagination_shape`, `pagination_shape`, `pagination_shape`, `pagination_shape`, `pagination_shape`, each `1200` |
| `test_job_pagination` | R3, R5 | run 800 whose jobs `total_count` is 301 over pages of 100 | `1200`, `pagination_cap`; exactly 3 jobs pages of run 800 requested |
| `test_run_shape` | R3, R5 | a run with `id` `"800"`; without `updated_at`; with `updated_at` `yesterday`; with `status` `in_progress` | `1200`, `run_shape`, each |
| `test_job_shape` | R3, R5 | a job with `id` `"1"`; with `name` `5`; with `status` `done`; without `run_attempt`; with `started_at` `yesterday`; a `probe` with status `completed`, conclusion `success` and `completed_at` null | `1200`, `job_shape`, each |
| `test_own_job_missing` | R3 | current run lists no `probe-gap` in progress; then two; then one with `run_attempt` 2 while `GITHUB_RUN_ATTEMPT=1` | `1200`, `own_job_missing`, each |
| `test_input_checks` | R5 | `GITHUB_TOKEN` empty; unset; `GITHUB_RUN_ATTEMPT=0`; `GITHUB_RUN_ID=abc`; `GITHUB_REPOSITORY` unset; `GITHUB_JOB=probe`; `GITHUB_API_URL=ftp://127.0.0.1:1` | `1200`; `token_missing` twice, then `environment_invalid` for the rest; no request made |
| `test_no_secret_in_logs` | R5 | the first lookup case; `test_http_and_body_failures` with a body containing `synthetic-token` | standard error contains neither `synthetic-token` nor the body |
| `test_wrapper_with_the_real_program` | R6, C2 | the first lookup case through the wrapper, `GITHUB_OUTPUT` a temporary file | fake `sleep` called once with `601`; `$GITHUB_OUTPUT` holds exactly `wait_seconds=601`; exit 0 |
| `test_wrapper_falls_back` | R6 | a fake `python3` that exits 1; prints `5000`; prints `abc`; prints nothing; prints `1202`; prints `1201`; prints `0` | `sleep` argument and `wait_seconds` `1200`, `1200`, `1200`, `1200`, `1200`, `1201`, `0`; exit 0 each |

Changes to existing tests. Each keeps its assertion's strength and the boundary it exercises; each is forced by R1, R2 or R7, and each replacement is literal:

- `infra/scripts/phase/tests/test_workflow.py`, `WorkflowTests.test_job_topology_routing_and_main_guards`: line 144 `self.assertNotIn('needs', self.jobs['probe'])` becomes `self.assertEqual(['probe-gap'], self.jobs['probe']['needs'])`; line 145's list becomes `['probe', 'full-C0-gap']`; line 148's list becomes `['probe', 'full-C0', 'full-C3-gap']`; line 149's expected string becomes `f"(always() && needs.full-C3-gap.result == 'success' && inputs.scenario != 'probe-batch' && inputs.scenario != 'probe-batch-2' && inputs.scenario != 'idle-observation' && inputs.scenario != 'ledger-batch') && {factor} && " + NATIVE_FACTOR`; line 179 becomes `smoke_steps = self.smoke['jobs']['smoke']['steps']`, which keeps the comparison with the smoke job, now no longer the first job (R1).
- Same file, `test_b10_routes_c0_and_c1_without_the_a01_full_c0_job` line 196, `test_idle_observation_routes_only_to_batch_and_batch_stop` line 749 and `test_ledger_batch_routes_only_to_batch_and_batch_stop` line 796: each evaluator gains `.replace('needs.full-C3-gap.result', "'success'")` after its `needs.probe.outputs.full_allowed` replacement (R2). The expected lists at lines 765, 766, 767, 812 and 816 become `['batch-gap', 'batch', 'batch-stop']`, and the sets at lines 784 and 828 become `{'batch-gap', 'batch'}`, because `batch-gap` carries `batch`'s `if` (R1, C2). The lists at lines 191 to 193 are unchanged.
- Same file, `test_batch_topology_and_exact_steps`: line 500's list becomes `['probe-gap', 'probe', 'full-C0-gap', 'full-C0', 'full-C3-gap', 'full-C3', 'batch-gap', 'batch', 'batch-stop']`; line 505 becomes `self.assertEqual(['batch-gap'], batch['needs'])`; line 517's `job['environment']` becomes `job.get('environment')`, keeping the expected `['batch-stop']` (R1).
- Same file, `B10AbruptWorkflowTests.test_manual_confirmation_and_fixed_diagnostic_selection`: line 880's list becomes `['trial-gap', 'trial', 'stop']`; line 888 becomes `self.assertEqual(['trial-gap'], self.trial['needs'])` (R1).
- Same file, `B10AbruptWorkflowTests.BASE_WORKFLOWS` and its comment: as R7.
- `infra/scripts/tests/test_c18_stop_smoke_workflow.py`, `test_trigger_jobs_and_steps` line 55: the list becomes `['smoke-gap', 'smoke', 'stop']` (R1).
- `tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowAuthenticationContractTests.cs`, `Given_NativeAuthenticationWorkflowFlag_When_Dispatched_Then_DefaultOffTupleGatesEveryJob` line 101: `Assert.Equal(5, conditions.Length);` becomes `Assert.Equal(9, conditions.Length);`, because the four wait jobs of `scenario.yml` carry their covered jobs' `if` lines; line 102 still requires every one to end with the native factor (R1, C2).
- Same file, `GivenRefreshPathWorkflowFlag_When_Dispatched_Then_DefaultOffTupleGatesEntryAndStop` line 87: `Assert.Contains("    if: (inputs.scenario == 'probe-batch' || ... ) && " + factor + " && " + NativeFactor, lines);` becomes `Assert.Equal(2, lines.Count(line => line == "<the same string>"));`, because `batch-gap` carries an identical line and `Contains` would no longer pin `batch`'s own line (R1, C2).

Tests that read these workflows and do not change, as the readers and this session confirmed at the cited lines: `test_archive_smoke_workflow.py` (it reads only `jobs['smoke']` and `jobs['stop']`; its forbidden words cover only the smoke job's run text); `test_storage_readiness_workflow.py` (it skips jobs without `lifecycle.sh apply-ephemeral`); `test_tools_offline.py` (it runs `check_workflows`, section 5); `scripts/tests/test_azure_cli_session.py` (it splits on the first step named `Enable renewable serialized Azure CLI session`); `test_dispatch_state.py` (it reads no workflow file); `WorkflowBudgetContractTests` (its counts hold, section 5); the loops in `test_workflow.py` over every job at lines 226 to 229, 562 to 563, 621 to 623, 932 to 937 and 947 to 949, each of which holds for the wait jobs as C2 defines them.

Standing fixture rule (modelled on [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2). When an existing test's fixture is rejected by a check this plan adds, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; or (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it, including each change listed above. The cold review and Codex review check each listed change.

## 7. Deployment assumptions

None about a deployed container, image, chart or runtime of this repository: the change adds no image, chart or Azure resource. The wait job runs `python3` on `${{ vars.PARCHWELL_RUNNER_LABEL }}` before any setup action; the `select` step of the covered jobs already does the same on the same label (`scenario.yml` line 102, `python3 infra/scripts/phase/phase.py validate-scenario`, before the Terraform and SDK set-up steps). This is evidence, not an assumption. The GitHub behaviour the program relies on is in C6, each item with its documentation or recorded output (read on an idle repository, with no run in progress, through completed-run history) and, where undocumented, its effect when it does not hold.

## 8. Acceptance

The implementer runs, on the branch, and records each in the PR, in the order of docs/agents/pull-requests.md "Verification gates". The change touches a file under `tests/`, so that section's steps 1 and 3 apply.
1. Focused: `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'` and `python3 -m unittest infra/scripts/phase/tests/test_workflow.py` pass, with `test_environment_gap` run; `./scripts/verify-dotnet.sh --project Parchwell.ArchitectureTests` passes, recorded as a partial run.
2. `bash infra/scripts/lifecycle/check-offline.sh` with the pinned tools (`PARCHWELL_TOOLS_DIRECTORY` set after `install-tools.sh`) passes, including actionlint on every workflow and the mirror `cmp` checks. Where the pinned tools cannot be installed in the session, the same command in the pull request's hosted `dotnet-verification.yml` run (line 217 on `main`) is the evidence, and the PR says so.
3. `cmp` of each changed workflow with its copy: identical (four pairs).
4. A script that checks the eight wait jobs against C2 and the diff against the base touches only the files of section 2.
5. `npm run check:docs`: warnings disposed under docs/agents/pull-requests.md rule 8.
6. The cold review under docs/agents/pull-requests.md rule 8, then `./scripts/verify-dotnet.sh --tier sandbox` once on the cleared source, recorded as a partial run with its exclusion.
7. The hosted `.NET verification` check on the final head passes (GOVERNANCE "Merge rule").

Merge: Hari merges (AGENTS.md hard safety rule 8; the paths are protected).

## 9. Deferred work

- Environment wait timer to none. Evidence: decision 7244561075 point 3, kept by decision 7251979799 point 4. Not on the verdict path before merge: until Hari acts, the 20 minute environment timer and the wait job both apply, which can only lengthen a gap. Responsible: Hari, told by the control session when the pull request merges. Stage: after merge. Completion evidence: Hari's statement, recorded by the control session. It blocks nothing in this plan.
- First observation. Evidence needed: the next run that an approved plan or Hari's decision already names, after the merge, shows each wait job's `environment_gap` log line and `wait_seconds`, and the gap between the previous covered job's `completed_at` and the next covered job's `started_at`. Responsible: the control session that dispatches that run. Stage: after merge, within that run's existing authority; this plan authorizes no run. Workload bound: no extra run. Exhaustion action: `record the gap and continue`. Completion evidence: the run link and the measured gaps in that issue's record. It blocks no gate of this plan; a gap under 1200 seconds is a finding for a fix issue.

## 10. Plan-check questions (docs/agents/factory.md "Item lifecycle" step 1)

(a) Effort that scales with a number unknown at planning time: none in the implementation; the tests and the files are fixed in number. At run time the lookup's work scales with the number of runs and jobs, capped by `RUN_PAGE_CAP` 10 per workflow, `INSPECTED_RUNS` 10 plus the current run, `JOB_PAGE_CAP` 3, 30 seconds and 4 MiB per response and 300 seconds overall. Exhaustion of any cap waits the full 1200 seconds (R5).

(b) Stricter than its authority, and why: decisions 7244561075 and 7251979799 are the parent; there is no parent plan. Stricter: the wait job reads every attempt of the current run, because a re-run attempt's previous jobs ended in the same run (C6, `filter=all`); an unknown job name or a running environment job waits the full gap rather than being ignored; the wait adds one second for timestamp resolution; `full-C3` runs only when its wait job succeeded.

(c) Tests that depend on code, data or behaviour neither on `main` nor in the pull request: the behaviour tests run against a local fake API, not GitHub. The GitHub behaviour they model is in C6: documented items are cited; job names, `run_attempt`, `filter=all` across attempts, skipped jobs' timestamps, the order of a needed job's end and its dependent's start, and the `updated_at` relation were checked against recorded output of GitHub's API on 2026-11-29. What the API reports for an environment job that has not started yet in the current run is not in the recorded output; the program ignores the four unstarted statuses and treats `in_progress` as a failure, so either report is safe. The clock agreement between `started_at` and `completed_at` is inferred and stated. Section 7 lists no deployment assumption.

## 11. Size estimate

Estimate, 2026-11-29, from the shapes in C2 and C3 and the test map, totals computed by script: about 25 lines per wait job and 10 changed `needs` and `if` lines give about 210 lines in the 5 workflows (8 wait jobs) and 183 in the 4 copies (7 wait jobs, 8 changed lines); about 250 lines for the program and 750 for the new test file; about 30 lines in `test_workflow.py`, 1 in the C18 test, 2 in the C# test and 2 in `docs/operations/lifecycle.md`. About 1,428 changed lines in 15 files. Size is reported, not enforced.

## 12. Sources

- Issue #609 body and decisions 7244477217, 7244561075 and 7251979799; #618 decision 7244404713; plan check 7245629257 and handoff 7245636926 as the evidence decision 7251979799 answers.
- On `main` at the base: `.github/workflows/scenario.yml` (lines 51 to 63, 291 to 295, 516 to 575, 785 to 789, 1008), `dotnet-verification.yml` (lines 211 and 217), `archive-smoke.yml`, `b10-abrupt-trial.yml`, `c18-stop-smoke.yml`, `cluster-smoke.yml`, `sweeper.yml` (lines 7 to 14, 108 to 113), `infra/scripts/lifecycle/dispatch-state.py` (lines 16 to 19, 26 to 31, 83 to 88, 173 to 175, 186 to 216), `infra/scripts/lifecycle/check-offline.sh` (`check_workflows`, lines 39 to 126 and 167 to 178), `infra/scripts/phase/tests/test_workflow.py`, `infra/scripts/phase/tests/test_storage_readiness_workflow.py`, `infra/scripts/tests/test_c18_stop_smoke_workflow.py`, `infra/scripts/tests/test_archive_smoke_workflow.py`, `infra/scripts/tests/test_tools_offline.py`, `infra/scripts/tests/test_dispatch_state.py`, `scripts/tests/test_azure_cli_session.py`, `tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowBudgetContractTests.cs` and `WorkflowAuthenticationContractTests.cs`, `docs/operations/lifecycle.md` ("Actions and recovery", lines 126 to 140), `docs/agents/pull-requests.md` "Verification gates".
- GitHub documentation pages in C6: read 2026-11-28 with WebFetch (checked by plan check 7245629257) and 2026-11-29 through a web-fetch subagent.
- Recorded output in C6, read with `gh api` on 2026-11-29.

## 13. Open questions for Hari

1. **A re-run of one environment job alone skips its wait.** GitHub re-runs a chosen job and the jobs that depend on it; the jobs it needs keep their results from the earlier attempt (C6). The wait job is a job the environment job needs, so "Re-run failed jobs" or "Re-run job" on, for example, a failed `full-C3` starts `full-C3` with no new wait, possibly seconds after its earlier attempt destroyed the environment. Recorded output shows such a re-run gap: in run 40081651458, `probe` attempt 2 started 5 minutes 40 seconds after attempt 1 ended (C6). A re-run of a run created before the merge also uses that run's old workflow text, which has no wait job (C6, "the same `GITHUB_SHA`"). Every re-run already needs a decision of yours under AGENTS.md hard safety rule 8. Options:
   - (A, recommended) Accept this risk by name: any re-run of these five workflows is "Re-run all jobs", which re-runs the wait jobs, and the decision that authorizes a re-run says so. The operations text of C7 states it. No code change. A re-run of a run created before the merge is not made after you set the environment timer to none.
   - (B) Add a guard that fails closed: each wait job gets the output `run_attempt: ${{ github.run_attempt }}`, and each covered job's `if` gains `needs.<wait job>.outputs.run_attempt == github.run_attempt`, so a covered job re-run without its wait job is skipped. This changes the `if` of all eight covered jobs and more existing tests; it is a design change and needs a new plan check.
2. **A wait job that does not succeed skips `full-C3`, which carries the dispatch-end AKS stop.** `full-C3` runs under `always()` so that AKS stops when the dispatch ends (AGENTS.md hard safety rule 6). R2 adds `needs.full-C3-gap.result == 'success'` so that `full-C3`'s workload never starts without its wait. If `full-C3-gap` fails (checkout failure, its 30-minute bound, cancellation of the run while it sleeps, a lost runner), `full-C3` is skipped, and AKS is stopped by the sweeper 60 minutes after the dispatch ended instead (rule 6's sweeper path; `dispatch-state.py` counts the wait job's `completed_at`). The program and wrapper themselves never fail the job (R5, R6). Options:
   - (A, recommended) Accept this risk by name: in those cases the dispatch-end stop falls to the sweeper.
   - (B) Keep `full-C3`'s `if` unchanged and pass `needs.full-C3-gap.result` to its `allowed` step, so that only its workload, not its stop, depends on the wait. This changes `infra/scripts/phase/phase.sh` or `phase.py` (`allow-c3` and `allow-images`), widens the scope and needs a new plan check.

## 14. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract (C1 to C7), a requirement (R1 to R8), a literal expected value in section 6, or the scope (section 2).
