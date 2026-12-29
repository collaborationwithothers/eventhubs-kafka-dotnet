Revision: 2

Changes since revision 1 (`2c6a3cedcc55c579b3392a22bebe4ea3823c86de`), for its [plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/981#issuecomment-8186831126):
- Finding 1: section 3 says when each condition is checked.
- Finding 2: section 4 has both merge routes, for a pull request that touches a Hari-only path and for one that does not.
- Finding 3: the start record is posted again after each change of a head, the newest one counts, and a later session can continue the trial (R7, R8, section 8).
- Finding 4: section 9 covers a stack that was never created.
- Finding 5: the exception binds the session that builds P (section 6), and R3 covers a P that is already merging.
- Finding 6: A4 quotes GitHub's plainer page and says that the November stack is no evidence. R11 allows one stack rebase, and Q4 asks Hari about it.
- Non-blocking findings: the auto-merge source, A2's source, and R18 for an approval on an old commit.

These change requirements and the exception, so this revision gets a new check.

# Plan: trial of GitHub's native stacked pull requests (native-stack-trial)

This plan sets out one trial of GitHub's native stacked pull requests on one real split of two pull requests. The trial opens the second pull request while the first is still open, sends both through the merge queue one at a time, and records what happened. This plan changes no file on `main`. Its output is a record on issue #981 and one recommendation for Hari.

**Read this first.**
- **No approved split fits today.** The two splits with unmerged pull requests (#1066 and #1078) both change a workflow, which the acceptance criteria exclude (section 3). Q1 asks Hari which split to use. The recommendation is #1022, which needs his `ready-for-agent` label first.
- **A moving `main` probably blocks a stack.** GitHub says that after "the trunk moved ahead" you will "need to rebase the stack before you can merge" [G2]. Of the 50 pull requests sampled on 2026-12-29, 28 were behind `main` when they merged (section 11, M1). Whether this also holds for the merge queue is not stated. Q4 asks what the trial does then.
- **The rebase has a cost that the current protocol avoids.** GitHub's rebase gives the second pull request new commit SHAs after Codex has reviewed it. Both Codex reviews must then run again. A Codex finding fixed before the rebase can also turn into a gate failure after it (section 5, C3).

Base commit: `main` at `5299ee53e7c0a6c6398aab63bdd544fd4e53ba4a`. Every repository citation is read at that commit. Plan branch `claude/981-plan`. P is the first pull request of the split and S is the second. "The split issue" is the issue whose plan holds P and S. [G1] to [G7] are the sources in section 11.

## 1. Goal and authority

Issue #981 has no decision, approval or other comment when this revision is written. Its body is the only authority. Quoted:

> ## Outcome
>
> Hari can decide whether native stacked pull requests replace the current stacked protocol, using the recorded result of one real two-part split that went through the merge queue and every required check.

> ## Acceptance criteria
>
> - [ ] Hari's exception for the trial is recorded before the second pull request is opened, and it names the one split it covers.
> - [ ] The split is real planned work with exactly two pull requests. It carries no `verdict` label and changes no `results/` file, `expected.yaml` or workflow.
> - [ ] GitHub's API shows both pull requests in one stack while the first is unmerged.
> - [ ] The two pull requests enter the merge queue one at a time, the first before the second.
> - [ ] A record on this issue answers each question with a link or a command and its output:
>   - Did the required checks and both Codex reviews complete on the second pull request before the first merged?
>   - Did the first pull request pass the merge queue while the second was stacked on it?
>   - Did GitHub rebase and retarget the second pull request without a manual step?
>   - Did the second pull request's own diff stay the same after the rebase?
>   - Did an approval by Hari on the second pull request survive the rebase, or was none given before it?
>   - Did every agent commit keep its `Co-Authored-By` trailer after the rebase?
>   - Did the second pull request pass the merge queue?
> - [ ] The record gives the time from the first merge to the second merge, the number of Codex reviews on each pull request, and every manual step taken.
> - [ ] The record ends with one recommendation: adopt, reject, or adopt with a stated limit. Hari's decision on it is recorded on this issue.
> - [ ] If any step fails, the trial stops, the failure is recorded, and the second pull request is finished under the current protocol or handed to Hari.
> - [ ] No ruleset setting, required check, merge queue setting or merge rule is changed or bypassed for the trial.
> - [ ] The current stacked protocol is not changed or removed under this issue. Adoption is separate work.

This is a procedure run once, outside any pull request of its own. P and S keep the plan, approval, review budget and gates of the split issue.

## 2. Scope

**Files this plan allows to change on `main`: none.** P and S change only the files that the split issue's own approved plan allows.

**Must not change:** `docs/agents/factory-stacked.md` and every other rule file, `scripts/`, `.github/workflows/`, the `main-protection` ruleset, the merge queue settings and the required checks. This bars those changes *for the trial*. A split whose own approved plan changes a file under `scripts/`, such as #1022, still changes it.

**Written on GitHub:** comments on #981, the pull requests P and S, one stack, and the branches of P and S.

## 3. The split

The control session of the split issue checks E1 to E4 against the split issue's plan before Hari records the exception. The trial session checks E2 to E5 on the real branches just before it opens S (R3).

- **E1.** The split issue's approved plan has exactly two pull requests. When the exception is recorded, neither has a pull request on GitHub.
- **E2.** Neither carries the `verdict` label. Neither changes a file under `results/`, an `expected.yaml` or a file under `.github/workflows/`.
- **E3.** Neither changes a file under `src/Parchwell.Verifier/` or `tests/Parchwell.Verifier.Tests/Mutation/`.
- **E4.** The split issue is not a child issue. docs/agents/factory-stacked.md item 2 keeps this condition, and the trial does not relax it.
- **E5.** Neither branch holds a merge commit that `main` lacks. No session merges `main` into P or S during the trial.

E1, E2 and E4 come from the criteria and the current protocol. E3 and E5 are stricter than the issue, for these reasons:
- E3: a mutation rule applies only to a head that descends from one fixed commit (`_descends_from` in `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py`). A rebase that rewrites that commit would switch the rule off.
- E5: GitHub's only definition of a linear history, given for `gh stack modify`, is "no merge commits and no diverged branches" [G6]. Whether merging a stack uses the same definition is not stated. The condition keeps a known cause of failure out of the trial.

**Splits read on 2026-12-29:**

| Split | Result |
|---|---|
| #1066, `c09-run-verifier` and `c09-run-rehearsal` | Fails E1 (they are two of four), E2 (the first changes `verifier-c5-mutation.yml`, the second deletes `c09-commit-smoke.yml`), E3, E4 and E5. Its backup branch at `76142fd21c5fdc3c938fcf85d387dd392e82e917` holds the merge commit `339a4be` |
| #1078, `h02-run-workers` and `h02-run-workflow` | Fails E1 (two of three), E2 (`scenarios/H02/expected.yaml`, `scenario.yml`) and E4 |
| #989 | One pull request, labelled `verdict`. Fails E1 and E2 |
| #1022 | Not approved: it has no `ready-for-agent` label and no plan. Its outcome has two separate parts, a compile-time condition on a checking helper and a shortened calculated case list, so a split into two pull requests is likely (inference). They would change files under `scripts/` and `docs/agents/` |

No other issue labelled `ready-for-agent` showed an unmerged split in its newest comments. That was a reading of the newest comments, not of every plan.

## 4. Requirements

The **P session** builds P with the prompt `Use the implement-plan skill on issue <split issue>.` The **trial session** builds S with the prompt `Use the implement-plan skill on issue <split issue>, stacked.` Both follow the existing rules except where the exception of section 6 replaces them.

**Two merge routes.** docs/agents/merge-procedure.md "Merge rule" sets which one applies to a pull request:
- **Hari route,** when it touches a Hari-only path. The session enables auto-merge once every other condition of the merge rule holds. Hari's approval then queues it. #1085 merged this way on 2026-12-29.
- **Agent route,** when it touches none. The session sends the `merge-async` request of that file with the recorded head.

On either route Hari may queue the pull request himself. The record says who did.

**Before S opens**

- **R1.** WHEN the exception of section 6 is not recorded as a `## Decision` or `## Approval` on the split issue that links this plan and names P and S, THEN the session opens no pull request for S and builds S under the current protocol.
- **R2.** WHEN the P session has P ready, THEN it enables no auto-merge on P and sends no merge request for it. Its handoff says that the trial session follows, and asks Hari not to approve or merge P until that session asks.
- **R3.** WHEN E2, E3, E4 or E5 fails, or P is already merged, queued or set to auto-merge, THEN the trial does not start. The session records why on #981 and builds S under the current protocol. The exception then lapses, and another split needs a new one.
- **R4.** WHEN P's head lacks a passed required check or a completed Codex code or security review, or has an open P0 or P1 finding, THEN the session does not open S yet. A later push to P would break the stack's linear history [G1].
- **R5.** WHEN R1 to R4 allow it and S's cold review under docs/agents/pull-requests.md rule 8 is done, THEN the session pushes S's branch and opens S as a pull request that is not a draft, with P's branch as its base.

**The stack**

- **R6.** WHEN S is open, THEN the session creates the stack with the command T1 of section 7 and reads it back with T2. The stack must list P first and S second, with base `main` and `open` true. Otherwise this step has failed.
- **R7.** WHEN R6 passes, THEN the session posts a start record (section 8) on #981. WHEN the head of P or S changes after that and before P is queued, THEN it posts a new one. The newest start record counts.
- **R8.** WHEN S's required checks have passed, both Codex reviews of S's head have completed with no open P0 or P1, and the newest start record names the current heads of P and S, THEN the session does these in order: it asks Hari to approve S (Q3), then starts P's merge route under R10. It asks him to use no merge button on S.
- **R9.** The session never enables auto-merge on S and never sends a merge request for S while P is unmerged. GitHub includes the pull requests below in both cases [G1][G5].

**P merges**

- **R10.** WHEN R8 is done and the merge rule holds for P, apart from Hari's approval on the Hari route, THEN the session starts P's merge route. On the Hari route it enables auto-merge and then asks Hari to approve P. WHEN Hari approves or queues P before R8 is done, THEN the trial goes on, and the record says which of S's checks and reviews were not complete.
- **R11.** WHEN GitHub does not queue P because the stack is not linear, or shows "Rebase stack" on P as the reason, THEN one stack rebase is allowed in the whole trial (Q4). The session turns auto-merge off on P and asks Hari to press "Rebase stack" on P's page. GitHub's pages read give no REST request for it. The session then compares the patch IDs of P and S with those before the rebase, applies R15 and R16 to both, requests both Codex reviews of both new heads, posts a new start record, and returns to R8. WHEN GitHub refuses P for this reason a second time, THEN this step has failed.
- **R12.** WHEN P's queue request is refused or returns `failed` for another reason, or P leaves the queue unmerged, THEN this step has failed. One exception: WHEN P's merge-group run was cancelled or failed for a cause outside the diff, such as a job time limit or a failed download, THEN P may be queued once more, and the record names the run and the cause.

**After P merges**

- **R13.** WHEN P has merged, THEN the session reads S at most once every 5 minutes for at most 30 minutes, until S's base is `main` and S's head SHA has changed. It pushes nothing to S in that time. At the limit this step has failed. The 30 minutes are a governance choice, not a measurement: in November GitHub took 6 seconds (M2).
- **R14.** WHEN S is rebased, THEN the session runs T4 to T7 before any other action on S.
- **R15.** WHEN a patch ID differs, a trailer is missing, or no `.NET verification` run for the `pull_request` event exists on the new head 10 minutes after the rebase was seen, THEN this step has failed.
- **R16.** WHEN `git diff --quiet <Trial main> origin/main -- AGENTS.md CLAUDE.md docs/agents/ docs/engineering/ docs/blueprint.md docs/adr/ .agents/skills/` exits other than 0, THEN the pull request needs cold-review coverage before it is queued, as docs/agents/factory-stacked.md item 6 sets today. A change that P itself made counts.
- **R17.** WHEN R14 to R16 pass, THEN the session requests both Codex reviews of the new head in the forms that AGENTS.md hard safety rule 10 allows, and counts each request as a manual step.
- **R18.** WHEN the merge rule holds for S on its new head, apart from Hari's approval on the Hari route, THEN the session starts S's merge route. It asks Hari to approve S again WHEN his approval did not survive, or WHEN a gate reports `ROUTED-TO-HARI` and his approval names an older commit (C4). R12 applies to S as well.

**The end**

- **R19.** WHEN S has merged or a step has failed, THEN the session posts the trial record of section 8 on #981, with one recommendation, and hands off to Hari for his decision.
- **R20.** WHEN a step fails, THEN section 9 applies.

## 5. How the existing gates treat a stack

No gate changes. This is what their source shows.

- **C1. The Codex gate, P in the queue.** `bind` in `scripts/codex-review-gate.py` (lines 486 to 511) takes the second parent of the merge-group commit. It needs exactly one open pull request with that head SHA and base `main`. S contains P's commits, but S's head SHA differs and its base is P's branch, so only P matches. `scripts/gate-route.py` (lines 190 to 212) has the same rule.
- **C2. Both at once.** A group that ended in S while S's base is P's branch would match no pull request on `main`, so the gate would fail it. R9 prevents that case.
- **C3. A fixed finding can come back as a pushback.** A reply `Fixed in <sha>` counts as a fix only when that SHA is in the pull request's current commit list (`is_fix_reply`, lines 418 to 428). After the rebase the old SHAs are gone, so the reply counts as a pushback. If Codex then raises a P0 or P1 on the same file, `find_repeats` (line 431) reports `blocking-finding-repeated`, and S can merge only through Hari. The current protocol opens S after its rebase, so it does not have this effect. The trial does not work around it. The record says whether it happened.
- **C4. A surviving approval may not satisfy `gate-route.py`.** Its `approval` function (line 215) accepts Hari's review only when the review's `commit_id` is the current head. If GitHub keeps the approval but leaves the old `commit_id`, a gate that routed S to Hari still does not count it. T6 records the `commit_id`.
- **C5. S runs its tests again in the queue.** `scripts/merge-group-reuse.py` (lines 32 and 179 to 184) does not reuse a pull request run after an `automatic_base_change_succeeded` event. S's merge-group run is therefore a full run.

## 6. The exception

Hari records it, or approves it with the split issue's plan, in this wording, with the placeholders filled:

> For the trial of #981 only, this covers one split: `<P name>` (P) and `<S name>` (S) of #`<split issue>`, under the plan `items/981/plan-native-stack-trial.md` at `<approved commit>`.
>
> 1. **P.** The session that builds P enables no auto-merge on it and sends no merge request for it. It ends with a handoff that says the trial session follows. Only the trial session starts P's merge, as the plan's section 4 sets.
> 2. **S.** S may be opened as a pull request on P's branch while P is unmerged, and the two may be put in one native GitHub stack. The plan replaces these parts of docs/agents/factory-stacked.md for this split: the last sentence of item 4, item 5, item 6 and the first sentence of item 7.
> 3. **Continuing.** The condition of item 2 about an existing stacked branch does not stop a session that continues this trial from a start record on #981.
> 4. **GitHub's pushes.** GitHub's own force-pushes of S's branch after P merges, and of both branches in the one stack rebase that the plan allows, are accepted.
>
> Every other rule, gate and review budget applies unchanged. If the trial does not start or stops, points 1 to 4 end, except that the plan's section 9 says how S is finished.

The issue names only item 4. Items 5 to 7 contradict an early S as well: item 5 forbids any later push to S, item 6 makes a session rebase S by hand, and item 7 says that S opens only after P merges. Item 2 would stop a second trial session, because S's branch then exists.

This wording names no scenario run, so it needs no thumbs-up (docs/agents/factory.md "Item lifecycle" step 3).

## 7. Commands

`R` is `repos/collaborationwithothers/eventhubs-kafka-dotnet`. Each output goes into the record, or a link to it.

| | Purpose | Command |
|---|---|---|
| T1 | Create the stack | `gh api -X POST -H 'X-GitHub-Api-Version: 2026-03-10' $R/stacks -F 'pull_requests[]=<P>' -F 'pull_requests[]=<S>'` |
| T2 | Read the stack | `gh api -H 'X-GitHub-Api-Version: 2026-03-10' $R/stacks/<stack number>` |
| T3 | Commits P was behind `main` when it merged | After the merge: `git fetch origin main && git rev-list --count <P merge commit>^2..<P merge commit>^1`. This works whoever queued P |
| T4 | S's base, head and events | `gh api $R/pulls/<S>` and `gh api "$R/issues/<S>/timeline?per_page=100&page=N"`, events `automatic_base_change_succeeded` and `head_ref_force_pushed` |
| T5 | S's own diff | Before: `git diff <P head> <S head> \| git patch-id --verbatim`. After: `git diff --merge-base origin/main <new S head> \| git patch-id --verbatim`. Compare the first field. Fetch the old head by its full SHA: `git fetch origin <old S head>` |
| T6 | Hari's approval of S | `gh api "$R/pulls/<S>/reviews?per_page=100&page=N"`: `state`, `commit_id` and `submitted_at` of each review by user ID 32069184, before and after the rebase |
| T7 | Trailers and committer | `git log --format='%H%x09%cn%x09%(trailers:key=Co-Authored-By,valueonly,separator=%x2C)' origin/main..<new S head>`, against the same command for `<P head>..<old S head>` |
| T8 | Checks | `gh api "$R/commits/<sha>/check-runs?per_page=100&page=N"` for each head, and `gh api "$R/actions/runs?event=merge_group&per_page=100"` for the queue |
| T9 | Codex reviews | `gh api "$R/issues/<n>/comments?per_page=100&page=N"` and `gh api "$R/pulls/<n>/reviews?per_page=100&page=N"`: items of user ID 199175422 that hold `<!-- codex-review-receipt:v1 -->`, counted per kind and commit |
| T10 | Times | `merged_at` of P and S from `gh api $R/pulls/<n>`, with the difference computed by script |

## 8. The records on #981

**Start record.** A comment headed `## Native stack trial: start`, never edited. R7 says when a new one is posted. The newest one by the machine account (`user.id` `303996504`) whose `updated_at` equals its `created_at` counts. It has each of these on its own line:

```
Trial split: #<split issue>
Trial P: #<number> <head SHA>
Trial S: #<number> <head SHA>
Trial stack: <stack number>
Trial P patch: <patch ID of P's own diff>
Trial patch: <patch ID of S's own diff>
Trial main: <SHA of origin/main at S's last cold review>
```

It also gives T2's output with the UTC time of the read, T7's output for P and S, whether the one stack rebase was used, and the manual steps so far.

**Continuing.** A session that takes over reads the newest start record and the state of P and S on GitHub, and goes on at the first requirement that is not met. Its prompt is that of the trial session while P is unmerged, and `Use the implement-plan skill on issue <split issue>.` after P has merged. WHEN the heads on GitHub differ from the record for a reason that no comment or GitHub event explains, THEN it stops under section 9.

**Trial record.** One comment headed `## Native stack trial: record`, with:

1. The answer to each of the seven questions of section 1, in their order: `yes`, `no` or `not reached`, with a link or a command and its output. The approval question may also be answered `none given before it`.
2. The time from P's merge to S's merge, from T10.
3. The number of Codex code and security reviews on P and on S, before and after the rebase.
4. Every manual step from the moment S opened, in order, with who took it. Approvals, review requests and queue requests count.
5. How far P was behind `main` when it merged (T3), whether GitHub asked for a stack rebase, and whether the one allowed was used.
6. Whether C3 or C4 happened.
7. How long P waited for S: from the time P met R4 until Hari approved it.
8. One line: `Recommendation: adopt`, `Recommendation: reject`, or `Recommendation: adopt with this limit: <limit>`, with its reason.

**How the recommendation follows:**
- `adopt` needs `yes` to six of the questions. The approval question may be `yes` or `none given before it`.
- `reject` follows when P could not pass the queue with S stacked on it, when GitHub did not rebase S, or when S's diff or trailers changed. The record names the cause. A second refusal because `main` moved counts here.
- WHEN the one stack rebase was used and the rest passed, THEN the limit is that a stack needs a rebase, and new reviews of both pull requests, whenever `main` moves first.
- Any other result gives `adopt with this limit`, and the limit names what failed.
- The record says that it is one trial. When P was not behind `main`, it also says that the trial does not show what a moving `main` does.

## 9. When a step fails

1. Stop. Turn auto-merge off on P if it is on and P is not queued. Send no further merge or stack request, except as below. Post the trial record with the failure and its output.
2. **P is queued.** An unstack request leaves a queued pull request in place [G3], so wait first. Read P at most once every 5 minutes for at most 60 minutes, until it has merged or left the queue. Then use item 3, 4 or 5. At the limit, hand off to Hari and say that S is still open on P's unprotected branch.
3. **P is unmerged and not queued.**
   - WHEN a stack exists, THEN dissolve it with `gh api -X POST -H 'X-GitHub-Api-Version: 2026-03-10' $R/stacks/<stack number>/unstack`, and read P and S back. WHEN no stack exists, for example because T1 was refused, THEN skip this.
   - In both cases, and also when the unstack request is refused, close S's pull request without merging. Its base is P's unprotected branch, so it must not stay open. WHEN GitHub refuses to close it, THEN hand off to Hari and say so.
   - P then continues as an ordinary pull request.
   - WHEN Codex raised no P0 or P1 on S, THEN the session posts the handoff of docs/agents/factory-stacked.md item 5, and S is finished under item 6 with a new pull request. The cold-review budget carries over.
   - WHEN Codex raised a P0 or P1 on S, THEN S goes to Hari. A new pull request would restart the gate's count of fix rounds.
4. **P has merged and S is not rebased, or its diff or trailers changed.** Hand S to Hari with the outputs of T4, T5 and T7. Push nothing to S.
5. **P has merged, S is rebased with the same diff and trailers, and a later step fails.** S is then an ordinary pull request on `main`. The existing review, merge and handoff rules apply to it.

## 10. Checks of this plan, and assumptions

### 10.1 Test map

The trial adds no code, so it has no unit test. Each requirement is shown by one output.

| Requirement | Evidence | Expected |
|---|---|---|
| R1 | Link to the exception | Its `created_at` is earlier than S's `created_at` |
| R2 | P's `auto_merge` field and timeline at the handoff | `null`; no `added_to_merge_queue` event |
| R3 | File lists of P and S (`git diff --name-only`), `git rev-list --merges --count origin/main..<head>` for each branch, and P's state | No path that E2 or E3 names; 0 and 0; P open, not queued, no auto-merge |
| R4, R5 | T8 and T9 on P's head | Complete before S's `created_at` |
| R6 to R8 | T2 in the newest start record, posted before P's `added_to_merge_queue` event and naming the heads current at that event | `pull_requests` is P, then S; `merged_at` of P is `null` |
| R9 | S's `auto_merge` field, and S's timeline | `null`; no `added_to_merge_queue` event before P's `merged_at` |
| R10, R12 | P's timeline and merge-group run | Run succeeded, then `merged` |
| R11 | Timelines of P and S, when a stack rebase was used | At most one; same patch IDs for P and S; both Codex reviews on both new heads |
| R13 | T4 | Base `main`, new head, no push by a session |
| R14, R15 | T5, T7, T8 | Same patch ID; same number of commits, each with its trailer; a run on the new head |
| R17, R18 | T9, S's timeline and merge-group run | Both reviews on the new head, then `merged` |
| R19 | The record | All eight parts present |

Boundaries: one missing trailer fails R15, and a patch ID that differs in any character fails it.

### 10.2 Deployment assumptions

GitHub's pages or the November stack support each of these, but no read shows it for this repository today. Q2 asks Hari to accept them by name. Finding out is the purpose of the trial, and each one that proves false ends in section 9.

- **A1.** The bot account may create and dissolve a stack. Shown: it can read stacks (stack 424, read 2026-12-29), and it has push permission. The API page states no required permission [G3].
- **A2.** The queue takes P alone while S is stacked on it, and builds a commit with two parents whose second is P's head. GitHub says that a stack can merge "individually" from the bottom [G2]. It also says that stacks "fully support merge queues" [G1]. Not shown with this queue: stack 424 merged on 2026-11-10, and issue #981 dates the queue to #618, opened on 2026-11-28.
- **A3.** GitHub rebases and retargets S after a merge through the queue, and the new head starts the workflows. Both happened after direct merges in November (M2). The pages read do not say so for a queue.
- **A4.** A `main` that moved after P was pushed stops the trial at most once. GitHub's page says that when a stack is not linear, "for example, after changes were pushed to a lower branch or after the trunk moved ahead", you need to "rebase the stack before you can merge" [G2]. No page read says whether that applies to the merge queue. The November stack is no evidence: `main` was 0 commits ahead at each of its three merges (M2). This is the assumption most likely to prove false.
- **A5.** Codex reviews S while its base is not `main`. It did on pull request #422 (M3).

**What could go wrong for Hari's work.** If he used the merge button on S while P is open, GitHub would take both pull requests [G2]. C2 says that the gate would then stop the group (inference from its source).

### 10.3 Plan-check questions

- **(a) Effort of unknown size.** The wait for the rebase: 30 minutes, 5 minutes between reads (R13). The wait for the workflow run: 10 minutes (R15). Other waits follow docs/agents/merge-procedure.md. At each limit the step has failed and section 9 applies. The wait for a queued P after a failure: 60 minutes (section 9). One stack rebase (R11) and one repeat of a queue entry for each pull request (R12). One trial, with no second attempt.
- **(b) Stricter or broader than the issue.** Stricter: E3 and E5, with reasons in section 3; the order of approvals in R8, which is a request and not a condition; R11, which allows one stack rebase and stops at the second (Q4); R4, because a later push to P breaks the stack. Broader: the exception covers one condition of item 2, items 5 to 7 and the P session as well as item 4 (section 6), which Q1 puts to Hari. R11 and the repeat in R12 treat a documented rebase and an outside failure as counted steps, not as the failed step that ends the trial, which Q4 puts to Hari. The record's parts 5 to 7 are additions that the recommendation needs.
- **(c) Dependence on what is not on `main`.** The split's plan and pull requests do not exist yet (section 3). A1 to A5 are listed.
- **(d) Routes,** each on `main` at the base commit:
  - `Codex review gate`: `scripts/codex-review-gate.py` lines 486 to 511 (C1). For S after the rebase, the same lines accept a head whose pull request has base `main`.
  - `.NET verification` and `Lifecycle verification`: `.github/workflows/dotnet-verification.yml` line 4 runs on every `pull_request` with no branch filter, and `scripts/docs-skip-gate.py` lines 83 to 98 accept a base other than `main`.
  - Gates G2 to G5: `scripts/gate-route.py` reports only on a pull request event. In the queue it binds as in C1 (lines 190 to 212), and a failed gate needs Hari's approval of that head (line 215, C4). Before the rebase, a gate that compares S with `main` also sees P's changes.
  - The merge routes: docs/agents/merge-procedure.md "Merge rule". It allows auto-merge on a Hari-only pull request and `merge-async` on any other (section 4).
  - The start of a trial session: docs/agents/factory-stacked.md item 2 needs P open and not a draft, which R2 gives. Section 6 point 3 covers a second session.
  - Run reuse in the queue: `scripts/merge-group-reuse.py` lines 179 to 184 (C5). It falls back to a full run and does not reject S.
  - The merge queue's own handling of a stack is not in the source. It is A2 to A4.
- **(e) Inputs of checks.** `none`. The plan adds no validator or gate. The comparisons in section 7 take their expected values from the start record, which is posted before the rebase.
- **(f) Moved rule text.** `none`.

**Dry run for the plan check.** T1, the unstack request and the queue requests write to GitHub, so a check must not run them. T2 can be read on stack 424. T4, T6, T7 and T9 can be read on pull request #422, and T5 can be tried in a scratch clone.

## 11. Sources

GitHub's pages were read on 2026-12-29 through the web-fetch subagent.

- [G1] https://docs.github.com/en/pull-requests/reference/stacked-pull-requests: "Linear history", merge requirements, rules evaluated from the stack base, approvals kept after a rebase with an unchanged diff, and auto-merge, which covers "the entire group below and including that pull request".
- [G2] https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/merging-stacked-pull-requests: merging from the bottom "individually, or in contiguous groups"; the next pull request "is automatically rebased"; the need to rebase a stack that is not linear.
- [G3] https://docs.github.com/en/rest/pulls/stacks: create, read and unstack.
- [G4] https://docs.github.com/en/pull-requests/how-tos/create-pull-requests/managing-stacked-pull-requests: a pull request unstacked on the website "keeps its current base branch". The API page does not say this for the unstack request.
- [G5] https://docs.github.com/en/rest/pulls/pulls: `merge-async` "includes all open downstack pull requests".
- [G6] https://docs.github.com/en/pull-requests/reference/stacked-prs-cli-commands: the precondition of `gh stack modify`.
- [G7] https://docs.github.com/en/pull-requests/tutorials/roll-out-stacked-prs: "no setup or enablement". [G6] also has an error for a repository without stacks, so the pages disagree. Stack 424 shows that stacks worked here. No page read gives a preview or general availability status.

Measurements from this repository, read on 2026-12-29:

- **M1.** The 50 merged pull requests among the 60 most recently updated closed ones into `main`: `git rev-list --count <merge>^2..<merge>^1` was above 0 for 28 of them, and 3 had a merge commit on their branch.
- **M2.** Timelines of #422 and #423. #421 merged at 06:22:43Z on 2026-11-10. #422 was retargeted at 06:22:45Z and force-pushed at 06:22:49Z. `.NET verification` started on its new head at 06:22:54Z ([run 42768119373](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/42768119373)) and passed. The five commits of #422 and the six of #423 each have committer GitHub and a `Co-Authored-By` trailer. The patch ID of #422's own diff was `85cf944b0816746f2525d50f9bfae34fdee5b2dc` before the rebase (`45c7655252`, on #421's head) and after it (`b6737c2053`), by the T5 commands. At each of the three merges, `main` was 0 commits ahead of the branch. These were direct merges by Hari's account.
- **M3.** On #422, Codex code and security receipts for `45c7655252` came at 06:05:36Z and 06:07:35Z, before #421 merged. New reviews of `b6737c2053` were requested by comment at 06:31Z, and #422 merged at 06:40:56Z.
- **M4.** Queue settings from `GET /repos/{owner}/{repo}/rules/branches/main`: merge method `MERGE`, `max_entries_to_merge` 1.

## 12. Open questions for Hari

- **Q1. Which split, and is the exception's wording accepted?**
  - (a) **#1022, recommended.** Apply `ready-for-agent` to it. Its planning session writes its plan. If that plan has exactly two pull requests and meets E1 to E5, your approval of it carries the wording of section 6 with the names filled in. It is off the path to any verdict, and both pull requests need your approval anyway, so the approval question gets a real answer. The cost is that you take on gate work that is only a proposal today.
  - (b) The next approved split that meets E1 to E5. This costs nothing now, but no such split is known, so #981 and the paused #1097 wait.
  - (c) The last two C09 pull requests, by waiving the workflow criterion. **Not recommended.** They fail all five conditions, a rebase of the first could switch off its mutation rule, and a failed trial would delay the C09 verdict.
- **Q2. Do you accept A1 to A5 by name, for this one trial?** Recommended: yes. A false one stops the trial, or for A4 uses the one stack rebase, and no gate is relaxed.
- **Q3. Will you approve S before P?** Recommended: yes. It is the only way to see whether your approval survives the rebase. Your approval of S merges nothing while P is open, because auto-merge stays off on S. If you prefer not to, the record says `none given before it`.
- **Q4. What does the trial do when GitHub asks for a stack rebase, or when the queue run fails for an outside cause?** The issue says that the trial stops if any step fails.
  - (a) **Allow one stack rebase and one repeat of a queue entry for each pull request, as counted manual steps (R11, R12). Recommended.** `main` moves often, so a strict stop could end the trial before it answers anything about S. The cost is new Codex reviews of both pull requests, and you press "Rebase stack" once.
  - (b) Stop at the first one. This is the stricter reading of the issue. R11 and R12 then count the first refusal as the failure.

## 13. Acceptance commands

1. `python3 scripts/decision-log.py --issue 981 --issue <split issue>` exits 0 and shows this plan's approval and the exception.
2. T2, saved in the start record while P is unmerged.
3. T3 to T10, saved in the trial record.
4. After the trial, `gh api $R/rules/branches/main` gives the same rules as M4's read and the ruleset's three required checks: `.NET verification`, `Lifecycle verification` and `Codex review gate`.

## 14. Invariants and safety rules

- AGENTS.md GOVERNANCE "Merge rule" and docs/agents/merge-procedure.md apply to P and S unchanged. `bypass_rules` is never sent.
- P and S are never in the queue at the same time.
- No Azure run and no workflow dispatch belongs to this trial.
- No session merges S into P's branch.

## Deferred work

- **Choosing the split and running the trial.** On the path to this issue's outcome, not to a verdict. It cannot be done before Hari answers Q1. Responsible: Hari for the label and the approvals, then the control session of the split issue, which checks E1 to E4 and starts the P session and the trial session. Bound: one trial. Completion evidence: the trial record. It blocks Hari's decision on adoption, and the resumption or withdrawal of #1097.
- **Adoption.** A separate issue after Hari's decision, if he adopts. Not on a verdict path. It would cover docs/agents/factory-stacked.md and, if C3 or C4 matters, the two gate scripts.

## 15. Stop rule

The session stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a requirement, the scope or the exception of this plan, or when any gate would have to change for the trial to go on.

## 16. Size estimate

This plan: 0 files and 0 lines on `main`. P and S: estimated in the split issue's own plan.

## Reading list

```reading-list
base 5299ee53e7c0a6c6398aab63bdd544fd4e53ba4a
section docs/agents/factory-stacked.md heading Stacked pull requests
section docs/agents/factory.md heading Item lifecycle
section AGENTS.md heading Merge rule
section scripts/decision-log.py lines 1-30
section docs/agents/merge-procedure.md heading Merge rule
section docs/agents/merge-procedure.md heading Merge queue REST procedure
section docs/agents/factory-implementation.md heading Ruleset
section docs/agents/pull-requests.md heading Rules
section scripts/codex-review-gate.py lines 418-511
section scripts/gate-route.py lines 190-236
section scripts/merge-group-reuse.py lines 29-32
section scripts/merge-group-reuse.py lines 166-189
section scripts/docs-skip-gate.py lines 82-100
section .github/workflows/dotnet-verification.yml lines 1-46
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol _descends_from
```
