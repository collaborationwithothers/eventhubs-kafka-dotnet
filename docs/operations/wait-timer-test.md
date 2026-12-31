# Wait timer test

This test finds out whether a GitHub environment wait timer spaces two jobs that depend on each other. It reaches no Azure. Its result decides whether Hari may replace the required reviewers on `parchwell-scenarios` with a wait timer ([issue 618 decision 7240549272](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7240549272), point 1, and the plan Hari approved in [approval 7243127499](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7243127499)).

GitHub says: "Use a wait timer to delay a job for a specific amount of time after the job is initially triggered." (Deployments and environments, "Wait timer", https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments, read 2026-11-28). GitHub does not define "initially triggered" for a job with `needs:`. The timer may start when the run is created or when the job becomes ready. That is why the test exists.

## What it measures

[Wait timer test](../../.github/workflows/wait-timer-test.yml) has one trigger, `workflow_dispatch`. It has two jobs on the environment `parchwell-wait-timer-test`, which has a wait timer of 1 minute, no required reviewers, no secrets and no variables. Hari creates the environment before the dispatch. The workflow has no `id-token` permission, no Azure login, no checkout and no secret.

The first job runs for 90 s, longer than the 60 s timer. The second job needs the first. Each job writes epoch seconds to its log: `first_start_epoch`, `first_end_epoch` and `second_start_epoch`.

Two numbers are computed by script, in seconds:

- `gap = second_start_epoch - first_end_epoch`
- `first_wait = first_start_epoch - run_created_at`, where `run_created_at` is `created_at` from `GET /repos/{owner}/{repo}/actions/runs/{run_id}`.

If the second job's timer started with the run, it has expired when the first job ends, so the gap is only runner start-up. If the timer starts when the second job becomes ready, the gap is at least 60 s.

## Dispatch rule

After Hari states on issue 618 that he has created the environment, the control session dispatches the workflow once, on `main`. The workflow reaches no Azure, so the control-session skill's "Act or ask" condition 1 covers it.

Cap: one run. Exhaustion action: `record the gap and continue`. A failed, cancelled or `inconclusive` run is recorded as below, the required reviewers stay on `parchwell-scenarios`, and a second run needs Hari's decision.

## Decision rule

In this order:

1. `first_wait < 50`: the timer was not applied. The result is `inconclusive`.
2. `gap >= 50`: `the timer spaces dependent jobs`. Hari then sets a wait timer on `parchwell-scenarios`, with his own value, and removes its required reviewers. He does this only after the pull request `dispatch-gate` has merged and this result is known (plan section 9, "Settings Hari changes", step 3).
3. `gap <= 20`: `the timer does not space dependent jobs`. The reviewers stay until issue 609 delivers a gap mechanism.
4. Otherwise: `inconclusive`.

An `inconclusive` result goes to Hari with the evidence. The thresholds are policy choices, not measurements. The 20 s bound assumes that runner start-up on `ubuntu-24.04` is under 20 s. That is an assumption, not a measurement. A slower start shows as `inconclusive` while the gap stays under 50 s.

## Evidence comment

The control session posts one `## Control action` comment on issue 618 with the run link, the three epochs, `created_at`, `gap`, `first_wait`, the classification above and the script it used. No file with the results is committed.

## Recorded result

- [Run 46177492258](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/46177492258) executed `wait-timer-test.yml` once on `main` (`3a69de5db66e914a45767a73a8a2fb3b3c24dad2`) on `2026-11-28T18:44:39Z` (`conclusion: success`).
- [Issue #618 comment 7244115952](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7244115952) (`2026-11-28T18:52:16Z`) recorded `first_wait = 65` s, `gap = 67` s, and classification `the timer spaces dependent jobs`.
- Under [issue #618 decisions 7244404713](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7244404713) and [7244620763](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7244620763), Hari set a 20-minute wait timer on `parchwell-scenarios`, removed its required reviewers, and kept the `main`-only deployment branch policy.
- Live GitHub REST reads (`GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/environments` and `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/environments/parchwell-scenarios/deployment-branch-policies`) on `2026-12-30` confirmed `parchwell-scenarios` (id `25035057681`) carries `branch_policy` (id `69732759`, branch `main` policy id `68660627`) and `wait_timer: 20` (id `74387444`), with no `required_reviewers` rule.
