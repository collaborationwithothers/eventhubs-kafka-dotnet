# verification-merge-queue contract-grade plan

Give the aggregate .NET verification job 20 minutes and correct the instructions for putting a reviewed pull request into the merge queue. Both changes address the same merge delay reported in [issue 664](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/664). They ship together in one pull request for Hari to merge.

## Goal and authority

Revision R1. Base on `main` at `10fadd1e4656ba9f1a9b54e79478e7eda72f7e78`. The issue body records Hari's decision on both changes and his instruction to identify what the queue evidence establishes. Hari [assigned Codex](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/664#issuecomment-7263545654) before applying the item approval. The 20-minute limit is his policy choice. The historical [cancelled aggregate job](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/46307834346/job/141491210229) identifies the affected job and step.

## Scope

- Change only the `timeout-minutes` line of `jobs.dotnet-verification` in `.github/workflows/dotnet-verification.yml` and the merge-route bullet in AGENTS.md under "GitHub issues and pull requests".
- Every other path is outside scope, including CLAUDE.md, the other workflows, workflow copies, tests, results and the tracker plan itself on the implementation branch. All other bytes of the two allowed files stay as on the base. The [workflow copies at the base](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/tree/10fadd1e4656ba9f1a9b54e79478e7eda72f7e78/docs/operations/workflows) contain no copy of this workflow.
- Size estimate, 2026-11-29: two files and four changed lines counting deletions and additions, based on the two single-line substitutions below.

## External contracts and published text

In the aggregate job replace the line `    timeout-minutes: 10` with `    timeout-minutes: 20`, including the same leading four spaces. For AGENTS.md replace the entire existing merge-route bullet with the following single line, including the links:

```markdown
- Merge only under GOVERNANCE "Merge rule". Use the head `sha` recorded when you verified the gates. Send `PUT /repos/{owner}/{repo}/pulls/{pull_number}/merge-async` with only that `sha` and `merge_action` set to `merge_queue`. The head must match the recorded SHA. The [REST reference](https://docs.github.com/en/rest/pulls/pulls#merge-a-pull-request-asynchronously) documents this action for queue entry and restricts `merge_method` to direct merges. The [older synchronous route](https://docs.github.com/en/rest/pulls/pulls#merge-a-pull-request) cannot enqueue a pull request. [Issue 664](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/664) records a rejection with the earlier parameters and does not establish that the corrected request succeeded here. For HTTP 202, read the result at `GET /repos/{owner}/{repo}/pulls/{pull_number}/merge-async/{uuid}`. While pending, the result is outstanding. For `enqueued`, confirm the eventual merge on the pull request itself ([result reference](https://docs.github.com/en/rest/pulls/pulls#get-the-result-of-an-asynchronous-merge)). The [queue configuration](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue#managing-a-merge-queue) sets the merge method. The queue merges with a merge commit under [Hari's decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/499#issuecomment-6958521790). A change of method is his decision. For a pull request awaiting Hari's approval, GOVERNANCE "Merge rule" sets the route. Required checks run on the merge-group commit. Codex reviews the pull request head. If the route is refused or returns `failed`, do not merge by another route. The pull request waits for Hari.
```

## Requirements and test map

1. WHEN GitHub runs the aggregate job for any existing trigger, THEN the job-level timeout is 20 minutes. **Aggregate timeout and workflow boundary:** compare the proposed workflow bytes against the base with exactly the substitution above. Expected match. This checks the old value, job placement, triggers, all jobs and steps, and absence of a second timeout change. The timeout bounds a job, and acceptance makes no promise about the duration of a future run.
2. WHEN an agent meets the existing merge gates, THEN its queue request on the recorded head uses only `sha` and `merge_action: merge_queue`. A changed head cannot be substituted. The queue supplies the merge method. **Request contract:** compare the AGENTS.md bullet against the literal above. Given recorded head A and a current head B, the request still carries A. Expected action is `merge_queue`. Expected `merge_method`, custom title, message, bypass flag and a second route are all absent from the request body. The recorded failure involved a combination of fields. It does not isolate the server's reason by experiment.
3. WHEN GitHub accepts a request asynchronously, THEN an agent uses the returned UUID to read its status. WHEN the outcome is `enqueued`, THEN the agent checks the eventual pull request merge. WHEN the route is refused or fails, THEN the pull request waits for Hari. **Result and refusal contract:** compare the literal text against the documented HTTP 202/pending, terminal enqueued and failed outcomes below. Input `enqueued` alone is insufficient evidence of merge. Input `failed` yields no alternate call. The existing path for a pull request awaiting Hari stays under the merge rule.

## Invariants and safety rules

Apply AGENTS.md GOVERNANCE "Hard safety rules", "Merge rule" and "Verdict integrity". The reviewed object is the pull request head. Preserve all existing rules outside the specified bullet, including workflow triggers, protected merge authority and the approved merge-commit policy. No dispatch, live merge experiment, merge-queue setting change or Azure operation is part of verification. Enforced application checks: none.

## Deployment assumptions and plan-check answers

No container, chart, image or scenario-runtime assumption is involved. GitHub's documented request contract supplies the external behavior. Repository evidence supplies the old refusal and merge-queue configuration. A live successful enqueue with the corrected request on this repository is unverified and is not an acceptance claim. The issue explicitly permits stating that evidence limit.

The test map has fixed inputs. For documentation warnings in the changed file, inspect at most ten (plan allowance). At exhaustion, push -wip and hand off to the next session. Warnings outside the diff take the blanket disposition in docs/agents/pull-requests.md rule 8. For in-scope cold and hosted review findings, allow up to ten distinct finding dispositions in total (plan allowance). If more are needed, push -wip and hand off to the next session. The existing review-round limits and handoff to Hari on review-budget exhaustion in docs/agents/pull-requests.md rule 8 take precedence. No new test, validator, retry loop or runtime sample is required. No requirement is stricter than the issue: the explicit queue action implements the queue-only route without a possible direct-merge default. No acceptance check needs uncommitted producer code or external deployment data. Hosted checks use the ordinary pull request and merge group.

## Acceptance commands and evidence

- On the staged implementation diff run `git diff --cached --check` and `git diff --cached --numstat origin/main`. Expect clean whitespace and a single addition and deletion in each allowed file only. Inspect the hunks with `git diff --cached origin/main -- AGENTS.md .github/workflows/dotnet-verification.yml`.
- For the exact-content tests run the following from the implementation checkout, supplying the approved plan from its pinned commit. Success exits zero. No checker or fixture is added to the repository.

```bash
git show "${PLAN_SHA}:items/664/plan-verification-merge-queue.md" > "${TMPDIR:-/tmp}/664-accepted-plan.md"
python3 - "${TMPDIR:-/tmp}/664-accepted-plan.md" <<'PY'
import pathlib
import re
import subprocess
import sys

base = "10fadd1e4656ba9f1a9b54e79478e7eda72f7e78"
plan = pathlib.Path(sys.argv[1]).read_bytes()
bullet, = re.findall(rb"^```markdown\n([^\n]+)\n```$", plan, re.M)
for path, old, new in [
    ("AGENTS.md", rb"^- Merge only under GOVERNANCE [^\n]+$", bullet),
    (".github/workflows/dotnet-verification.yml", rb"^    timeout-minutes: 10$", b"    timeout-minutes: 20"),
]:
    original = subprocess.check_output(["git", "show", f"{base}:{path}"])
    expected, count = re.subn(old, lambda _: new, original, flags=re.M)
    assert count == 1 and subprocess.check_output(["git", "show", f":{path}"]) == expected, path
PY
```

- Run `npm ci --ignore-scripts` if dependencies are missing, then `npm run check:docs`. Record warning dispositions per docs/agents/pull-requests.md rule 8. Follow that rule for cold review and its "Verification gates" section for the final-head hosted check. Link the hosted check against the actual final head. The plan-branch commit is not implementation evidence.

## Sources

- [Base workflow, aggregate job and qualification step](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/10fadd1e4656ba9f1a9b54e79478e7eda72f7e78/.github/workflows/dotnet-verification.yml#L120-L154), [merge-route paragraph](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/10fadd1e4656ba9f1a9b54e79478e7eda72f7e78/AGENTS.md#L110-L114) and [merge rule](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/10fadd1e4656ba9f1a9b54e79478e7eda72f7e78/AGENTS.md#L45-L58).
- GitHub Docs, read 2026-11-29 using web search and page inspection: [merge asynchronously, body parameters](https://docs.github.com/en/rest/pulls/pulls#merge-a-pull-request-asynchronously), [get the result](https://docs.github.com/en/rest/pulls/pulls#get-the-result-of-an-asynchronous-merge) and [managing a merge queue](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue#managing-a-merge-queue). The explicit action selects the queue, the SHA binds the head and the method override is direct-only. An omitted or default action may select a direct merge on a branch without a configured queue.
- Read-only REST evidence on 2026-11-29: `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main` returned `merge_queue.parameters.merge_method = MERGE` (the entry with `type = merge_queue`). The [issue body](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/664) records the earlier REST parameters, failed status and separate MCP action. Reading the async result for the UUID in that issue returned `failed` with `Custom merge params are not supported when merging via a merge queue`. The eventual [merged pull request](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/663) does not demonstrate success of the proposed REST request.

## Open questions for Hari

None.

## Stop rule

Apply AGENTS.md GOVERNANCE "Handoffs" if implementation needs to change a contract, requirement or scope. Apply docs/agents/pull-requests.md rule 8 to review budget and AGENTS.md "Before opening a pull request" rules 11 to 13 to runtime-sized effort, backup pushes and verification. Hari merges the protected changes.
