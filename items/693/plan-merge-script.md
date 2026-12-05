# merge-script contract-grade plan (issue #693)

Revision: r2. Base commit: `49404c69a453ca54209d9a3318a179aabe442874` (`main`). One pull request; no split.

This plan adds `scripts/pr-merge.py`, which sends the merge-queue request that AGENTS.md "GitHub issues and pull requests" now describes by hand, reads its result and reports one outcome. It changes no merge condition of AGENTS.md GOVERNANCE "Merge rule". Three live assumptions about GitHub and the session are not settled offline, and two choices about stopping and about the session's permission check are Hari's; all wait under "Open questions for Hari".

Changes in r2, after [check 7433221374](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/693#issuecomment-7433221374): R15 states per outcome what the session does, with no catch-all sentence (finding 1); R15, I5 and DA2 state both cases of the permission check, and Q3 and Q4 are new (finding 2); DA2 states how its evidence was taken (finding 3, literal text); `test_wait_read_failure_continues` gives all its inputs (P2-a, literal text); section 9 (b) lists the outcomes that newly stop.

## 1. Goal and authority

- Authority: the issue body of #693 (author `haripraghash-bot`, created 2026-12-04T09:20:10Z). No `## Decision` or `## Approval` comment exists on #693 at this revision (`scripts/decision-log.py --issue 693`, exit 0, read 2026-12-05). Comment 7433079517 is a `## Control action` without an engineering-choice or check-cap line; it records that Hari asked in chat to start this planning session. It is not a decision under docs/agents/factory.md "Item lifecycle" step 3.
- Issue text this plan implements: "one script under `scripts/` that takes the pull request number and recorded head SHA, refuses if the head differs, sends the request, polls the result and reports the outcome, never trying another route. It changes no merge condition of GOVERNANCE \"Merge rule\"." And: "Hari-only path; Hari merges."
- Not authority but read: #687 decision [7407184281](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7407184281) says this item's timing follows the #687 order, after #682 to #686 and #17, until Hari decides. No comment on #693 adopts it. See Q1.
- Goal: a session merges by running one command, and the command can only take the route AGENTS.md names.

## 2. Scope

Files allowed to change:

1. `scripts/pr-merge.py` (new).
2. `scripts/tests/test_pr_merge.py` (new).
3. `.github/workflows/dotnet-verification.yml`: one new step only (R14).
4. `AGENTS.md`: the merge bullet of "GitHub issues and pull requests" only (R15).

Paths that must not change: every other file, including CLAUDE.md (its "Merging" section, the auto-merge route for pull requests awaiting Hari, stays as it is), docs/agents/, .agents/skills/, .claude/, every other workflow and script, and docs/operations/workflows/ (it holds no copy of `dotnet-verification.yml`; listing read on the base commit).

Not in scope: any check of the merge rule's conditions (checks, Codex review, protected paths). The script trusts the caller to have verified them, as the manual route does now. Enabling auto-merge for a pull request awaiting Hari stays with CLAUDE.md "Merging".

Every path above is protected (`.github/CODEOWNERS` on the base commit lists `/scripts/`, `/.*/` and `/*.md`), so Hari merges this pull request.

## 3. External contracts

### 3.1 Command line

```
python3 scripts/pr-merge.py --pr <N> --sha <SHA> [--poll-interval <S>] [--result-timeout <S>] [--wait-merged <S>]
```

| Flag | Accepted value | Default |
|---|---|---|
| `--pr` | decimal integer, at least 1 | required |
| `--sha` | exactly 40 characters, each in `0123456789abcdef` | required |
| `--poll-interval` | decimal integer, at least 0, seconds between reads | `5` |
| `--result-timeout` | decimal integer, at least 0, seconds to read a pending result | `120` |
| `--wait-merged` | decimal integer, at least 0, seconds to wait for the merge after `enqueued`; `0` means do not wait | `0` |

Any other value, a missing required flag or an unknown flag is a usage error: exit status 2, and no `gh` call. The defaults are governance choices proposed by this plan, not measurements (Q2). `--help` prints usage whose text lists every outcome of 3.3 with its exit status.

### 3.2 GitHub calls

The repository is fixed: `collaborationwithothers/eventhubs-kafka-dotnet` (written `R` below). The script runs `gh` with exactly these argument vectors and no others:

| Call | Argument vector |
|---|---|
| read pull request | `gh api repos/R/pulls/<N>` |
| merge request | `gh api -X PUT repos/R/pulls/<N>/merge-async -f sha=<SHA> -f merge_action=merge_queue` |
| read result | `gh api repos/R/pulls/<N>/merge-async/<uuid>` |

`-f` adds a string parameter to the request payload (`gh api --help`, gh in this session, read 2026-12-05). The script never sends `merge_method`, `bypass_rules`, `commit_title` or `commit_message`, never calls `repos/R/pulls/<N>/merge`, and sends the merge request at most once per run.

### 3.3 Output and exit status

Standard output holds exactly one line: a JSON object with the keys `outcome`, `pr`, `sha`, `uuid`, `merge_commit`, `message`. `pr` is the integer, `sha` the recorded SHA, and the other three are a string or `null`. Progress lines go to standard error and are not a contract.

| `outcome` | Exit | When | Merge request sent |
|---|---|---|---|
| `refused-pr-unread` | 3 | the pull request read fails, or its JSON lacks string `state`, string `head.sha` or boolean `merged` | no |
| `refused-not-open` | 3 | `state` is not `open`, or `merged` is true | no |
| `refused-head-mismatch` | 3 | `head.sha` differs from `--sha` | no |
| `request-refused` | 4 | `gh` exits non-zero on the merge request | yes |
| `failed` | 4 | the merge response or a result read has `status` `failed` | yes |
| `closed-unmerged` | 4 | while waiting, the pull request reads `state` `closed` and `merged` false | yes |
| `merged-head-mismatch` | 4 | while waiting, the pull request reads `merged` true with `head.sha` other than `--sha` | yes |
| `outstanding` | 5 | the result is still `pending` at `--result-timeout`, or a merge response or result read cannot be read as 3.4 requires | yes |
| `not-merged-yet` | 5 | `--wait-merged` elapses with the pull request open and not merged | yes |
| `enqueued` | 0 | the result is `enqueued` and `--wait-merged` is 0 | yes |
| `merged` | 0 | the result is `merged`, or while waiting the pull request reads `merged` true with `head.sha` equal to `--sha` | yes |

`message` values the script sets: for `refused-head-mismatch`, `head <actual> differs from recorded <SHA>`; for `refused-not-open`, `state=<state> merged=<true|false>`; for `request-refused`, the last non-empty line of `gh`'s standard error; for `failed`, `details.message` when it is a string, else `null`; for `outstanding`, `result still pending`, `unreadable merge response` or `unreadable merge result`. Other outcomes set `message` to `null`. `merge_commit` is `details.sha` of a `merged` result when it is a string, or `merge_commit_sha` of the pull request read when merged while waiting and it is a string; otherwise `null`. `uuid` is `details.uuid` of a `pending` merge response; otherwise `null`.

### 3.4 Reading GitHub's responses

GitHub documents (REST API version 2026-03-10, https://docs.github.com/en/rest/pulls/pulls, read 2026-12-05 through a web-fetch subagent and checked by grep against the page body):

- the merge request: "A new asynchronous merge request returns a 202 response with a UUID that can be used to fetch the result of the merge"; "If the pull request is already merged or already in a merge queue, a 200 response is returned immediately"; 409 "if there is an existing merge request already enqueued for this pull request"; 400 "if the pull request is not ready to be merged";
- `merge_action`: "merge_queue adds the pull request to a merge queue"; `merge_method`: "Only supported for direct merges";
- the response has `status`, one of `pending`, `merged`, `enqueued`, `failed`, and `details`, whose pending shape has a required string `uuid`;
- the result: "An enqueued result is final for the merge queue requests and does not mean the pull request has merged ... To get the eventual merge status, check if a pull request has been merged"; results are "retained for 24 hours after its most recent update";
- the pull request read has `state` (`open`, `closed`), boolean `merged`, `head.sha` and `merge_commit_sha`.

A merge response or result is readable when `gh` exits 0, standard output is a JSON object, `status` is one of the four values, and, for `pending` from the merge request, `details.uuid` is a non-empty string. A non-object `details` reads as no `uuid`, no `message` and no `sha`.

### 3.5 AGENTS.md wording

R15 pins the new merge bullet.

## 4. Requirements

- R1. WHEN an argument is invalid under 3.1 THEN the script exits 2 and makes no `gh` call.
- R2. WHEN the script starts with valid arguments THEN its first call is the pull request read.
- R3. WHEN the pull request read fails or is unreadable under 3.3 THEN outcome `refused-pr-unread`, exit 3, no further call.
- R4. WHEN the pull request is not open or is merged THEN outcome `refused-not-open`, exit 3, no further call.
- R5. WHEN `head.sha` differs from `--sha` THEN outcome `refused-head-mismatch`, exit 3, no further call.
- R6. WHEN the pull request is open, unmerged and at `--sha` THEN the script sends the merge request of 3.2 once.
- R7. WHEN `gh` exits non-zero on the merge request THEN outcome `request-refused`, exit 4, no further call; the script does not retry and does not try another route.
- R8. WHEN the merge response is unreadable under 3.4 THEN outcome `outstanding`, message `unreadable merge response`, exit 5, no further call.
- R9. WHEN the merge response is `enqueued`, `merged` or `failed` THEN the script treats it as the result (R11 to R13) without a result read.
- R10. WHEN the merge response is `pending` THEN the script reads the result: at least once, waiting `--poll-interval` seconds before each read, and again while the result is `pending` and fewer than `--result-timeout` seconds have passed since the merge response, measured on a monotonic clock. WHEN a read is unreadable THEN outcome `outstanding`, message `unreadable merge result`, exit 5. WHEN the last read is still `pending` THEN outcome `outstanding`, message `result still pending`, exit 5.
- R11. WHEN the result is `failed` THEN outcome `failed`, exit 4.
- R12. WHEN the result is `merged` THEN outcome `merged`, exit 0.
- R13. WHEN the result is `enqueued` and `--wait-merged` is 0 THEN outcome `enqueued`, exit 0. WHEN it is `enqueued` and `--wait-merged` is above 0 THEN the script reads the pull request at least once, waiting `--poll-interval` seconds between reads, until it reads `merged` true (outcome `merged` or `merged-head-mismatch` under 3.3), `state` `closed` with `merged` false (`closed-unmerged`), or `--wait-merged` seconds have passed since the result (`not-merged-yet`). A failed or unreadable read while waiting counts as open and not merged.
- R14. `.github/workflows/dotnet-verification.yml` gains this step in job `dotnet-verification`, directly after the step named `Test the decision log`, and nothing else in the file changes:

  ```yaml
        - name: Test the merge script
          run: python3 -m unittest discover -s scripts/tests -p test_pr_merge.py -v
  ```

- R15. In AGENTS.md "GitHub issues and pull requests", the third bullet (it starts "Merge only under GOVERNANCE") is replaced by exactly this text: the quoted lines below, each with its leading `  > ` (two spaces, `>`, one space) removed, so the outcome list is nested two spaces under the bullet:

  > - Merge only under GOVERNANCE "Merge rule". Use the head `sha` recorded when you verified the gates, and run `python3 scripts/pr-merge.py --pr <pull_number> --sha <recorded sha>`. Run it only with the same authorization in the session that a direct merge request needs; if the session's permission check denied the direct request for that head, do not run the script for it. The script refuses when the head differs from that SHA. Otherwise it sends `PUT /repos/{owner}/{repo}/pulls/{pull_number}/merge-async` once, with only that `sha` and `merge_action` set to `merge_queue`, reads the result at `GET /repos/{owner}/{repo}/pulls/{pull_number}/merge-async/{uuid}`, and prints one outcome; `--help` lists each outcome and its exit status. The [REST reference](https://docs.github.com/en/rest/pulls/pulls#merge-a-pull-request-asynchronously) documents this action for queue entry and restricts `merge_method` to direct merges. The [older synchronous route](https://docs.github.com/en/rest/pulls/pulls#merge-a-pull-request) cannot enqueue a pull request. [Issue 664](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/664) records a rejection with the earlier parameters and does not establish that the corrected request succeeded here. The [queue configuration](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue#managing-a-merge-queue) sets the merge method. The queue merges with a merge commit under [Hari's decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/499#issuecomment-6958521790). A change of method is his decision. For a pull request awaiting Hari's approval, GOVERNANCE "Merge rule" sets the route. Required checks run on the merge-group commit. Codex reviews the pull request head. Act on each outcome as follows ([result reference](https://docs.github.com/en/rest/pulls/pulls#get-the-result-of-an-asynchronous-merge)):
  >   - `merged`: the pull request has merged.
  >   - `enqueued`: this is not a merge. Confirm the eventual merge on the pull request itself, or with the script's `--wait-merged` option.
  >   - `outstanding` or `not-merged-yet`: the outcome is not known yet. Read the result or the pull request again; do not send another merge request for that head.
  >   - `refused-head-mismatch`: no request was sent. Verify the gates again on the new head before any new run.
  >   - `refused-pr-unread`: no request was sent. You may run the script again for the same head.
  >   - `refused-not-open`: no request was sent. Read the pull request; there is nothing to merge.
  >   - `request-refused` or `failed`: the route was refused or failed. Do not merge by another route. The pull request waits for Hari.
  >   - `closed-unmerged` or `merged-head-mismatch`: the queue did not merge the recorded head. Do not merge by another route. The pull request waits for Hari.

## 5. Invariants and safety rules

- I1. One merge request per run, with only `sha` and `merge_action=merge_queue` (3.2). No retry, no other route, no `bypass_rules`.
- I2. No merge request unless the pull request read shows it open, unmerged and at `--sha`.
- I3. The script reads and writes no file, holds no credential of its own and uses only the caller's `gh` login. It adds no secret, tenant or subscription ID (AGENTS.md hard safety rule 7).
- I4. The script does not decide whether the merge rule holds. Running it is the caller's merge decision, made under AGENTS.md GOVERNANCE "Merge rule".
- I5. The script is not a way around a session's permission check. A session runs it only with the same authorization in the session that the direct merge request needs, and a session whose permission check denied the direct request for a head does not run the script for that head (R15, subject to Q4). A session whose check denies the script reports the denial and does not send the request another way (DA2).
- I6. The new workflow step adds no trigger, secret, permission or Azure access (AGENTS.md hard safety rules 8 and 9).

## 6. Test map

All tests are in `scripts/tests/test_pr_merge.py`, run the script as a subprocess with a stand-in `gh` first on `PATH` (as `scripts/tests/test_decision_log.py` does), and record every `gh` argument vector. `A` = `aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa`, `B` = `bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb`, `C` = `cccccccccccccccccccccccccccccccccccccccc`, pull request 42, `R` as in 3.2. `OPEN` = `{"state":"open","merged":false,"head":{"sha":"A"},"merge_commit_sha":null}`. `PENDING` = `{"status":"pending","details":{"message":"m","uuid":"u-1","merge_method":"default","merge_action":"merge_queue","expected_head_sha":"A","bypass_rules":false}}`. Unless a row says otherwise, flags are `--pr 42 --sha A --poll-interval 0`. "Calls" lists the exact `gh` argument vectors in order, written as P (pull request read), M (merge request of 3.2 with `<N>`=42 and `<SHA>`=A) and G (result read with `u-1`). Every test also asserts that no recorded vector contains `merge_method`, `bypass_rules`, `commit_title`, `commit_message` or `-F`, and none ends in `/merge`.

| Test | Req | Input | Expected |
|---|---|---|---|
| `test_usage_errors_make_no_call` | R1 | each in turn: `--sha` of 39 hex characters; `--sha` of 41; `--sha` A in upper case; `--pr 0`; `--pr -1`; `--poll-interval -1`; `--result-timeout x`; `--wait-merged -1`; no `--sha`; unknown flag `--merge-method merge` | exit 2 each; no call |
| `test_boundary_values_accepted` | R1 | `--pr 1 --sha A --poll-interval 0 --result-timeout 0 --wait-merged 0`; P serves OPEN with number 1 route `repos/R/pulls/1`; M serves `{"status":"enqueued","details":{"message":"m"}}` | exit 0; outcome `enqueued` |
| `test_pull_request_unread` | R3 | P: `gh` exits 1; then separately P serves `{"state":"open","head":{"sha":"A"}}` (no `merged`) | exit 3; outcome `refused-pr-unread`; calls [P] |
| `test_not_open` | R4 | P: `{"state":"closed","merged":false,"head":{"sha":"A"}}`; then separately `{"state":"closed","merged":true,"head":{"sha":"A"}}` | exit 3; `refused-not-open`; message `state=closed merged=false`, then `state=closed merged=true`; calls [P] |
| `test_head_mismatch` | R5 | P: OPEN with `head.sha` B | exit 3; `refused-head-mismatch`; message `head bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb differs from recorded aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa`; calls [P] |
| `test_enqueued_after_pending` | R6, R10, R13 | P: OPEN; M: PENDING; G: PENDING, PENDING, then `{"status":"enqueued","details":{"message":"m"}}` | exit 0; JSON `{"outcome":"enqueued","pr":42,"sha":A,"uuid":"u-1","merge_commit":null,"message":null}`; calls [P, M, G, G, G]; M is exactly `["gh","api","-X","PUT","repos/R/pulls/42/merge-async","-f","sha=A","-f","merge_action=merge_queue"]` |
| `test_already_enqueued_response` | R9 | P: OPEN; M: `{"status":"enqueued","details":{"message":"m"}}` | exit 0; `enqueued`; uuid null; calls [P, M] |
| `test_request_refused_no_retry` | R7 | P: OPEN; M: `gh` exits 1 with standard error `gh: Conflict (HTTP 409)` | exit 4; `request-refused`; message `gh: Conflict (HTTP 409)`; calls [P, M] |
| `test_failed_result` | R11 | P: OPEN; M: PENDING; G: `{"status":"failed","details":{"message":"Custom merge params are not supported when merging via a merge queue"}}` | exit 4; `failed`; that message; uuid `u-1`; calls [P, M, G] |
| `test_failed_response` | R9, R11 | P: OPEN; M: `{"status":"failed","details":{"message":"x"}}` | exit 4; `failed`; message `x`; calls [P, M] |
| `test_merged_result` | R12 | P: OPEN; M: PENDING; G: `{"status":"merged","details":{"message":"m","sha":"C"}}` | exit 0; `merged`; merge_commit C; calls [P, M, G] |
| `test_pending_at_timeout` | R10 | `--result-timeout 0`; P: OPEN; M: PENDING; G: PENDING always | exit 5; `outstanding`; message `result still pending`; uuid `u-1`; calls [P, M, G] |
| `test_unreadable_response` | R8 | P: OPEN; M each in turn: `{"status":"pending","details":{}}`; `{"status":"queued"}`; standard output `not json` | exit 5; `outstanding`; message `unreadable merge response`; uuid null; calls [P, M] |
| `test_unreadable_result` | R10 | P: OPEN; M: PENDING; G: `gh` exits 1 | exit 5; `outstanding`; message `unreadable merge result`; calls [P, M, G] |
| `test_wait_merged` | R13 | `--wait-merged 60`; P: OPEN, then OPEN, then `{"state":"closed","merged":true,"head":{"sha":"A"},"merge_commit_sha":"C"}`; M: PENDING; G: enqueued | exit 0; `merged`; merge_commit C; calls [P, M, G, P, P] |
| `test_wait_read_failure_continues` | R13 | `--pr 42 --sha A --poll-interval 0 --wait-merged 60`; M: PENDING; G: `{"status":"enqueued","details":{"message":"m"}}`; P in order: OPEN, OPEN, `gh` exit 1, then `{"state":"closed","merged":true,"head":{"sha":"A"},"merge_commit_sha":"C"}` | exit 0; `merged`; merge_commit C; calls [P, M, G, P, P, P] |
| `test_wait_closed_unmerged` | R13 | `--wait-merged 60`; P after G: `{"state":"closed","merged":false,"head":{"sha":"A"}}` | exit 4; `closed-unmerged`; calls [P, M, G, P] |
| `test_wait_merged_other_head` | R13 | `--wait-merged 60`; P after G: `{"state":"closed","merged":true,"head":{"sha":"B"},"merge_commit_sha":"C"}` | exit 4; `merged-head-mismatch`; calls [P, M, G, P] |
| `test_wait_elapses` | R13 | `--wait-merged 1`; P: OPEN always; M: `{"status":"enqueued","details":{"message":"m"}}` | exit 5; `not-merged-yet`; calls start [P, M, P] and contain only P after M |
| `test_help_lists_outcomes` | 3.1 | `--help` | exit 0; standard output contains each of the 11 outcome names of 3.3 |

R2 is covered by every row whose calls start with P. R14 and R15 are checked by the acceptance commands, not by unit tests. No existing test changes; no existing check is tightened, so no fixture rule is needed.

## 7. Deployment assumptions

None is settled offline. Each is listed under "Open questions for Hari" (DA1 to DA3) until a decision or approval by Hari accepts its risk by name.

## 8. Acceptance commands

1. `python3 -m unittest discover -s scripts/tests -p test_pr_merge.py -v`: every test of section 6 runs and passes.
2. `python3 scripts/pr-merge.py --help`: exit 0, lists the 11 outcomes.
3. `git diff --name-only origin/main...HEAD`: exactly the four files of section 2.
4. `git diff origin/main...HEAD -- .github/workflows/dotnet-verification.yml`: only the two added lines of R14.
5. `git diff origin/main...HEAD -- AGENTS.md`: only the bullet of R15, matching its text byte for byte.
6. `npm run check:docs`: each warning fixed or explained (docs/agents/pull-requests.md rule 8).
7. The hosted `.NET verification` check on the final head passes and its log shows the step `Test the merge script` ran the tests of section 6.

No acceptance command calls GitHub's merge routes: a live call would merge or enqueue a real pull request.

## 9. Plan-check questions

- (a) Effort that scales with a number unknown at planning time: none in the build. The script's own loops are bounded by `--result-timeout` and `--wait-merged`.
- (b) Stricter than the parent: there is no parent plan; the authority is the issue body. The plan adds three things the issue does not name: `--wait-merged`, because the result reference says `enqueued` is not a merge; the head check while waiting (`merged-head-mismatch`), to keep the recorded-SHA binding visible; and the CI step of R14, because `.NET verification` runs only the named test files in `scripts/tests` (`dotnet-verification.yml` lines 133 to 136 on the base commit), so without it the new tests would run in no required check. R15 also sends two outcomes to Hari that the current bullet does not name, `closed-unmerged` and `merged-head-mismatch`, because the queue did not merge the recorded head; and it bars running the script where the permission check denied the direct request. The current bullet sends only a refused route or `failed` to Hari, and R15 keeps that for `request-refused` and `failed`. Q3 and Q4 ask Hari to confirm both.
- (c) Dependencies neither on `main` nor in the pull request: GitHub's live behaviour for this repository and the session's permission check and proxy, DA1 to DA3. The script's handling of documented response shapes is tested offline; GitHub's acceptance of the request is not.

## 10. Deferred work

- First live use. Evidence: no recorded run of the corrected request succeeding end to end (DA1). On the verdict path: no; it is factory tooling. Deferral is required: a live call merges a real pull request, and this pull request touches Hari-only paths, so it cannot test itself. Responsible: the first implementing or control session that merges an agent-mergeable pull request after this merges, under AGENTS.md GOVERNANCE "Merge rule". Stage: after merge. Workload bound: one run per head; exhaustion action: on any outcome other than `enqueued` or `merged`, the pull request waits for Hari (R15). Completion evidence: the script's JSON line quoted in that session's handoff or completion comment. Gate it blocks: none; until then the manual route is the same request.

## 11. Size estimate

Estimate, 2026-12-05, from the size of `scripts/decision-log.py` and its test: about 180 lines in `scripts/pr-merge.py`, about 350 in `scripts/tests/test_pr_merge.py`, 2 in the workflow, 1 bullet in AGENTS.md; 4 files. Reported, not enforced.

## 12. Sources

- Issue #693 body; #687 decision 7407184281 (read, not adopted).
- GitHub REST, "Pull requests": https://docs.github.com/en/rest/pulls/pulls, sections "Merge a pull request asynchronously", "Get the result of an asynchronous merge", "Merge a pull request", "Get a pull request" (API version 2026-03-10; read 2026-12-05 with a web-fetch subagent, quotes checked by grep against the page body fetched in this session).
- `gh api --help`, gh in this session, read 2026-12-05.
- Repository records: #664 body (2026-11-29 refusal with `merge_method` `merge`); #647 comment 7256860206 (a call without `merge_method` reported the pull request already enqueued); #618 comment 7242337701 (DA6: the proxy passed a result read; the `PUT` was not tried); #651 comment 7420253498 (2026-12-04: the session's permission check denied the corrected `PUT`).
- Base-commit files: AGENTS.md line 114; `.github/workflows/dotnet-verification.yml` lines 124 to 136; `.github/CODEOWNERS`; `scripts/decision-log.py`; `scripts/tests/test_decision_log.py`.

## 13. Open questions for Hari

- Q1. Timing. #687 decision 7407184281 puts this item after #682 to #686 and #17 until you decide. Your chat request to start this planning is recorded only in control action 7433079517, which is not a decision. Should implementation start once the plan is approved, or wait behind #17, whose merge workflow overlaps this script? Recommendation: implement once approved; the script is a building block #17 can call, and it changes no merge condition.
- Q2. Defaults: `--poll-interval 5`, `--result-timeout 120`, `--wait-merged 0`. Governance choices, not measurements. Approve or replace.
- DA1. GitHub accepts `PUT .../merge-async` with only `sha` and `merge_action=merge_queue` for this repository's queue and answers as documented. Evidence: the documentation (3.4); #647 comment 7256860206, one call without `merge_method` that reported the pull request already enqueued. No end-to-end success is recorded. Evidence taken from single REST calls by sessions, idle, each on a fresh `gh` process; not under load. If it fails, the script reports `request-refused` or `failed` and the pull request waits for you, as today.
- DA2. The session's permission check and the script. On 2026-12-04 the check denied the direct `PUT` (#651 comment 7420253498). Two cases follow. If the check denies the script, the session reports the denial and the pull request waits. If the check allows the script, it may be because it does not see the `PUT` inside it; the script would then reach a request the check denied when sent directly. R15 and I5 bar that use in words only; nothing technical prevents it (Q4). If it is denied, the session reports the denial and the pull request waits. Evidence taken from one call in one session (comment 7420253498); that comment does not record whether the connection was already open or fresh, or the load; the denial was a decision of the session's permission check on the command, not a network response.
- Q3. Per-outcome stops in R15. Today only a refused route or `failed` waits for you. R15 keeps that, lets a session read again for `outstanding` and `not-merged-yet`, re-verify on a new head for `refused-head-mismatch`, run again for `refused-pr-unread`, and read the pull request for `refused-not-open`, and adds `closed-unmerged` and `merged-head-mismatch` to the outcomes that wait for you. Approve or change each.
- Q4. A session runs the script only with the authorization a direct merge request needs, and not where the check denied the direct request for that head (R15, I5). Options: (a) keep that rule, which is the plan's text; (b) accept by name that the script may be allowed where the direct request was denied, and remove the rule; (c) drop the script and keep the manual route. Recommendation: (a). A 409 answer (an earlier request still pending) is reported as `request-refused` and the pending request's UUID is not read, so the earlier request can still complete.
- DA3. The session proxy passes the `PUT`. #618 comment 7242337701: the result read passed, the `PUT` was not tried. Evidence taken from one idle read on a fresh connection.

## 14. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract of section 3, a requirement, a test-map value or the scope of section 2.
