# merge-route contract-grade plan (issue #774)

Revision: r2. Base commit: `bb9164cf014081be456a54d707fd9fa7681ec61f` (`main`). One pull request; no split.

Agents did not merge the pull requests they were allowed to merge for four different reasons. The auto-mode permission check also denied two of the four recorded Claude Code calls of the merge request, both on pull requests Hari had approved, under a broad policy whose wording is not published. This plan keeps the one route AGENTS.md already names, a single visible `merge-async` request bound to the verified head, lets Claude Code sessions send exactly that request through one narrow allow rule, and adds a hook that blocks every other command the rule's wildcards could match. GitHub's merge queue, required checks and required reviewers still decide each merge; the live test runs once on the next eligible pull request after this one merges.

Changes in r2, after [check 7453944607](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/774#issuecomment-7453944607): section 2 and Q1 state the denials as recorded, with no assumed classifier rule (finding 1); DA2 cites the documented hook precedence, workspace trust, cloud settings and Code Mode, DA3 is removed because #647 shows the `PUT` passed the proxy, and section 12 gives the real reason for deferral (finding 2); the guard's scope is now only commands that contain the allow rule's fixed text, so reports that name the route are not blocked, and the probe changes to match (finding 3); R7 keeps "The head must match the recorded SHA." and names Codex-implemented pull requests (finding 4); P2-a is written into the test map; the #676 source is corrected; R1 to R11 are in WHEN/THEN form; two more routes are listed in 11 (d).

## 1. Goal and authority

- Authority: the issue body of #774 (author `haripraghash-bot`, `MEMBER`, created and last updated 2026-12-06T07:24:07Z / 07:24:32Z). It cites [#687 decision 7453645039](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7453645039) point 3, which opened this item. `python3 scripts/decision-log.py --issue 774` (exit 0, 2026-12-06): no `## Decision` or `## Approval` comment. The one comment, 7453652659, is a `## Control action` without an engineering-choice, check-cap or plan-approval line; it records that this planning session was started.
- Inputs named by the issue body: the #693 plan r2 at `5c3ad658c9a69f44958b00f7fa406160e0667896` on `claude/693-plan` (`items/693/plan-merge-script.md`) and its Q1 to Q4 and DA1 to DA3. Section 3 says how each is used.
- Out of scope, from the issue body: admitting any A class of docs/agents/factory-implementation.md "Merge autonomy", and any change to the merge conditions of AGENTS.md GOVERNANCE "Merge rule". This plan changes no GOVERNANCE text.
- Goal: an agent session merges a pull request that GOVERNANCE "Merge rule" lets it merge, by one command that GitHub decides and that no agent can use to pass a guardrail or hide a request from the permission check.

## 2. Findings: why agents did not merge (issue scope 1)

Method. On 2026-12-06 a script read the 198 most recently updated closed pull requests (`pulls?state=closed&sort=updated`, pages 1 and 2), kept the merged ones, sorted them by `merged_at`, and took the newest 60: #663 to #770. For each it read the file list (`pulls/<n>/files`, paged) and `merged_by`, and matched each file against the 15 required-reviewer patterns of the live ruleset, read the same day from `rules/branches/main` (they equal the "Required reviewers" row of docs/agents/factory-implementation.md "Ruleset"), with `.gitignore` semantics: a leading `/` anchors the pattern, a trailing `/` matches a directory, `*` does not cross `/`, and the later `!/docs/operations/` re-includes. The script is not committed; its result:

| Pull request | Files touched | Merged by | Why the agent did not merge | Source |
|---|---|---|---|---|
| #668 | `docs/operations/`, `infra/scripts/phase/` | Hari | The implementing session handed off at pull request creation with the merge as the continuation, while checks and Codex review were pending; no later session took it, and Hari merged | #650 comment 7272225777 |
| #669 | one test under `tests/Parchwell.LoadGen.Tests/` | Hari | Codex-implemented (`codex/` branch). CLAUDE.md "Merging": a Codex session has no known route to auto-merge, so its pull request waits for Hari ([decision 7240549272](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7240549272) point 3) | CLAUDE.md line 36 on the base commit |
| #676 | `docs/operations/verifier-mutation.md` | Hari | Codex-implemented; its handoff asked Hari to merge | #676 comment 7307405855 |
| #725 | `docs/operations/verifier-mutation.md` | Hari | The session did not decide whether a Hari-only path was touched ("Whether it is a Hari-only path is not checked here; the ruleset decides") and asked Hari to merge | #651 comment 7433011891 |
| #758 | `docs/operations/`, `infra/scripts/phase/` | Hari | Hari's decision: the c04-redesign plan makes Hari its merger (decision 7438691182 point 6, plan section 2) | #651 comment 7443685521; `items/651/plan-c04-redesign.md` line 42 on `claude/651-plan` |
| #763 | `docs/operations/`, `infra/scripts/phase/` | Hari | Hari's decision: "Hari merges pull requests 2 and 4" | [#736 decision 7439120105](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/736#issuecomment-7439120105) point 2; #736 comment 7444957510 |
| #769 | `docs/operations/`, `infra/scripts/phase/` | Hari | Same decision; the handoff says "Not done, by instruction: no merge, no enqueue, no auto-merge" | #736 comment 7447296790 |

Seven of the 60 touched no protected path, and Hari merged all seven. The issue body counts 9, with #663 as the one agent merge. Under the live patterns #663 touched a protected path (`tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, pattern `Parchwell.Verifier*/`), Hari approved its head (timeline, 2026-11-29T20:10:22Z) and said "Merge 663" in a control session chat (#650 comment 7262975455), so it is not an agent-only merge. The difference between 9 and 7 is not explained; the method above is the one this plan relies on.

The permission check. Four Claude Code calls of the `merge-async` request are recorded in the comments. On 2026-11-29 a session sent it twice for #652: the first call, with `merge_method` `merge`, was answered "Custom merge params are not supported when merging via a merge queue", and the second, without it, reported the pull request already enqueued (#647 comment 7256860206). Later the auto-mode classifier denied it twice: for #663 on 2026-11-29 ("Permission for this action was denied by the Claude Code auto mode classifier. Reason: [Destructive or Unwanted Actions].", #650 comment 7262248492) and for #712 on 2026-12-04 (#651 comment 7420253498). Hari had approved the head of both denied pull requests (#663 timeline, 2026-11-29T20:10:22Z; #651 comment 7420253498, "you approved that head"). Claude Code documents that a denial naming such a policy comes from "the server-side classifier", which "gave a broad policy as its reason", and that "`claude auto-mode defaults` doesn't list its wording" (https://code.claude.com/docs/en/auto-mode-config, "Fix `Destructive or Unwanted Actions` and other policy denials", as quoted in check 7453944607). Which rule denied the two requests is therefore not known, and the classifier judged the same request differently on different days. None of the seven pull requests above reached the request: the causes in the table stopped first. Once those causes are removed, the classifier's judgement is the next stop for every Claude Code session. An allow rule removes that judgement for the one request, because actions that match an allow rule "resolve immediately", before the classifier (https://code.claude.com/docs/en/permission-modes, "How the classifier evaluates actions", as quoted in check 7453944607), subject to DA2.

Causes and what this plan does with each:

1. The permission check can deny the request (#663, #712), and its judgement is not predictable. R1 to R6: one allow rule for the exact request, guarded by a hook.
2. A session stops before the merge conditions can hold (#668). R8: the session waits, with a cap.
3. A session does not decide whether a Hari-only path is touched (#725). R9.
4. Codex sessions have no route (#669, #676). No change: decision 7240549272 point 3 is Hari's; Q3.
5. Hari decided to merge specific pull requests (#758, #763, #769). No change: these are Hari's decisions, and R9 keeps them.

## 3. Route choice (issue scope 2)

Chosen: the `merge-async` request AGENTS.md "GitHub issues and pull requests" already names, sent as one fixed command:

```
gh api -X PUT repos/collaborationwithothers/eventhubs-kafka-dotnet/pulls/<pull_number>/merge-async -f sha=<recorded sha> -f merge_action=merge_queue
```

Why it meets the issue's three tests:

- GitHub decides the merge. The request only enters the pull request in the merge queue (AGENTS.md line 115 on the base commit, citing the REST reference). The live ruleset, read 2026-12-06 from `rules/branches/main`, requires the merge queue (merge method `MERGE`, at most 1 entry per merge), the status checks `.NET verification`, `Lifecycle verification` and `Codex review gate`, and the required reviewers rule for the 15 patterns. A pull request that fails any of these does not merge.
- It is bound to the verified head: `sha` is the head the session verified, and the request carries nothing else.
- Nothing is hidden. The command is sent alone, never from a script or inside a compound command (R7), so the transcript and the permission system see the whole request. The allow rule (R1) is a committed, reviewed permission decision by Hari, not an agent's; the hook (R2 to R5) blocks every other command that the rule's wildcards could match, so the rule admits this request and nothing else.

Rejected:

- Enabling auto-merge. Antigravity and Codex sessions have no auto-merge tool (docs/agents/antigravity.md line 17; CLAUDE.md line 36), and this hosted Claude Code session has no GitHub MCP server (`ToolSearch` for GitHub auto-merge tools, 2026-12-06, found none), so it is not one route for every session. It is not bound to a head. It worked once, from a control session after Hari's chat instruction (#650 comment 7262638944).
- The #693 merge script. A script that sends the request hides it from the permission check, which the issue excludes. #693 DA2 and Q4 named that case; this plan answers it by not wrapping the request. #693 Q1 and Q2 fall away with the script. #693 Q3 (per-outcome stops) is covered by the unchanged AGENTS.md text on `enqueued`, `failed` and refusal. #693 DA1 carries over as DA1 below. #693 DA3 (the proxy passes the `PUT`) is settled by #647 comment 7256860206, where two `PUT` requests to `merge-async` got answers from GitHub.
- No permission change. Every Claude Code merge would stay subject to a classifier judgement that denied the same request on two of four recorded calls (section 2), and each denial sends the pull request to Hari.

## 4. Scope

Files allowed to change:

1. `scripts/merge-command-guard.py` (new).
2. `scripts/tests/test_merge_command_guard.py` (new).
3. `.claude/settings.json`: one `permissions` key and one `PreToolUse` entry (R1, R2).
4. `.github/workflows/dotnet-verification.yml`: one new step only (R10).
5. `infra/scripts/phase/tests/test_workflow.py`: the `dotnet-verification.yml` value of `B10AbruptWorkflowTests.BASE_WORKFLOWS` and the comment above it only (R11).
6. `AGENTS.md`: the merge bullet of "GitHub issues and pull requests" only (R7 to R9).
7. `CLAUDE.md`: the "Merging" section only (R6).

Paths that must not change: every other file, including AGENTS.md GOVERNANCE, docs/agents/ (including factory-implementation.md "Merge autonomy" and docs/agents/antigravity.md), .agents/skills/, `.codex/`, `.claude/hooks/`, `scripts/codex-mention-guard.py`, every other workflow, and docs/operations/workflows/ (it holds no copy of `dotnet-verification.yml`; listing read on the base commit).

Paths 1 to 4, 6 and 7 are protected (`/scripts/`, `/.*/`, `/*.md`), so Hari merges this pull request.

## 5. External contracts

### 5.1 Allow rule

`.claude/settings.json` gains this top-level key, and no other permission rule:

```json
  "permissions": {
    "allow": [
      "Bash(gh api -X PUT repos/collaborationwithothers/eventhubs-kafka-dotnet/pulls/*/merge-async -f sha=* -f merge_action=merge_queue)"
    ]
  },
```

The rule text is pinned byte for byte. Claude Code documents that "A `*` can go anywhere in the rule" and "A `*` in a Bash rule matches any text, including spaces", that every subcommand of a compound command must be allowed, and that in auto mode "narrow Bash and PowerShell allow rules such as `Bash(npm test)` stay in effect. Claude Code resolves them before the classifier runs" (https://code.claude.com/docs/en/permissions, "Wildcard patterns" and "Compound commands"; https://code.claude.com/docs/en/auto-mode-config, "Suspend shell allow rules"; read 2026-12-06 through a web-fetch subagent). Because `*` matches any text, the rule alone could admit other commands that contain its fixed text, including forms with a wrapper Claude Code strips before matching, such as `timeout 30` or `nohup` (permissions, "Wrappers"); 5.2 blocks them. Project `permissions.allow` rules apply only in a trusted workspace (DA2).

### 5.2 Guard hook

`.claude/settings.json` `hooks.PreToolUse` gains this entry after the existing one, which stays unchanged:

```json
      {
        "matcher": "^Bash$",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"$CLAUDE_PROJECT_DIR\"/scripts/merge-command-guard.py",
            "timeout": 10,
            "onFailure": "block"
          }
        ]
      }
```

`scripts/merge-command-guard.py` reads the hook JSON on standard input. It makes no network call and reads and writes no file. Its contract:

- `C` is `tool_input.command` when the input is a JSON object whose `tool_name` is `Bash` and whose `tool_input.command` is a string; `S` is `C` with leading and trailing whitespace removed.
- The command is in scope when `C`, with every letter lowered, contains `K` = `gh api -x put repos/collaborationwithothers/eventhubs-kafka-dotnet/pulls/`, which is the allow rule's text before its first `*`, lowered. Every command the allow rule can match contains that text: Claude Code "matches everything before the first `*` as written" (permissions, "Wildcard patterns"), a wrapper it strips before matching stays in `C`, and each subcommand of a compound command is part of `C`. A command that does not contain it cannot match the rule and goes to the permission check as before, so narrowing the scope to it loses no coverage of the rule's reach.
- An in-scope command is allowed only when `S` fully matches F1 `^gh api -X PUT repos/collaborationwithothers/eventhubs-kafka-dotnet/pulls/[1-9][0-9]{0,5}/merge-async -f sha=[0-9a-f]{40} -f merge_action=merge_queue$`.
- Exit status and standard error:

| Case | Exit | Standard error |
|---|---|---|
| not in scope, or in scope and F1 | 0 | empty |
| in scope, not F1 | 2 | `merge-command-form: a command with the merge allow rule's fixed text must be exactly the merge request of AGENTS.md "GitHub issues and pull requests", alone.` and a newline |
| standard input is not a JSON object, and its raw text, lowered, contains `K` | 2 | `merge-command-unreadable: the hook input could not be read and it contains the merge allow rule's fixed text.` and a newline |
| standard input is not a JSON object, and its raw text, lowered, does not contain `K` | 0 | empty |
| a JSON object whose `tool_name` is not `Bash`, or whose `tool_input.command` is not a string | 0 | empty |

Exit 2 blocks the call. Claude Code documents: "A blocking hook also takes precedence over allow rules. A hook that exits with code 2 stops the tool call before permission rules are evaluated, so the block applies even when an allow rule would otherwise let the call proceed." (https://code.claude.com/docs/en/permissions, "Precedence among rules, hooks, and mods", read 2026-12-06 through a web-fetch subagent). The existing guard relies on the same contract (`scripts/codex-mention-guard.py` lines 7 and 8 on the base commit). Whether this repository's hooks run at all in hosted sessions is DA2.

A report that names the route, such as a handoff or the `## Route test` comment, is not blocked unless it contains `K`; R6 tells sessions to describe the request, not quote it.

### 5.3 AGENTS.md wording

R7 to R9 pin the new merge bullet in section 6 ("Requirements"), R7.

### 5.4 CLAUDE.md wording

R6 pins the new paragraph.

## 6. Requirements

- R1. WHEN this pull request merges THEN `.claude/settings.json` parses as JSON, its `permissions.allow` is exactly the one-element list of 5.1, and it has no `permissions.deny` or `permissions.ask`.
- R2. WHEN this pull request merges THEN `hooks.PreToolUse` has exactly two entries: the existing `^(Bash|mcp__.*)$` entry for `scripts/codex-mention-guard.py`, unchanged, then the entry of 5.2. `hooks.SessionStart`, `hooks.Stop` and `env` are unchanged.
- R3. WHEN the guard reads an in-scope command that is F1 THEN it exits 0 with empty standard error.
- R4. WHEN the guard reads an in-scope command that is not F1 THEN it exits 2 with the `merge-command-form` line of 5.2.
- R5. WHEN the guard reads input that is not in scope THEN it exits 0 with empty standard error. WHEN the input is not a JSON object THEN it applies the two unreadable rows of 5.2.
- R6. WHEN this pull request merges THEN CLAUDE.md "Merging" holds this paragraph after the existing paragraph, which stays unchanged, written without the leading `> ` as one paragraph:

  > For a pull request that GOVERNANCE "Merge rule" lets it merge, Claude Code sends the request of AGENTS.md "GitHub issues and pull requests". The allow rule in `.claude/settings.json` lets exactly that request run without the auto-mode classifier's judgement, which denied it on 2026-11-29 ([#650 comment 7262248492](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7262248492)) and on 2026-12-04 ([#651 comment 7420253498](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7420253498)). The `PreToolUse` hook `scripts/merge-command-guard.py` blocks every other command that contains the rule's fixed text. Before the first request in a session, run `gh api -X PUT repos/collaborationwithothers/eventhubs-kafka-dotnet/pulls/<pull_number>/merge-async-probe` once, as a command on its own. The hook must block it with `merge-command-form`. If it is not blocked that way, the hook is not active in the session: do not send the request, and report it in the handoff; the pull request waits for Hari. Report the probe result, the request's response and the merge outcome in the handoff or completion comment, describing the request in words rather than quoting its command, which the hook blocks in any command. Basis: [issue 774](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/774).

- R7. WHEN this pull request merges THEN the AGENTS.md "GitHub issues and pull requests" bullet that starts "Merge only under GOVERNANCE" is replaced by exactly this text, written without the leading `> ` as one bullet line:

  > - Merge only under GOVERNANCE "Merge rule". Use the head `sha` recorded when you verified the gates. The head must match the recorded SHA. Send the request as exactly `gh api -X PUT repos/collaborationwithothers/eventhubs-kafka-dotnet/pulls/<pull_number>/merge-async -f sha=<recorded sha> -f merge_action=merge_queue`, as one command on its own, never from a script or inside a compound command, so the session's permission check sees all of it. The request only enters the pull request in the merge queue; the queue, the required status checks on the merge-group commit and the required reviewers rule decide the merge. The [REST reference](https://docs.github.com/en/rest/pulls/pulls#merge-a-pull-request-asynchronously) documents this action for queue entry and restricts `merge_method` to direct merges. The [older synchronous route](https://docs.github.com/en/rest/pulls/pulls#merge-a-pull-request) cannot enqueue a pull request. [Issue 664](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/664) records a rejection with the earlier parameters and does not establish that the corrected request succeeded here. For HTTP 202, read the result with exactly `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/pulls/<pull_number>/merge-async/<uuid>`. While pending, the result is outstanding. For `enqueued`, confirm the eventual merge on the pull request itself ([result reference](https://docs.github.com/en/rest/pulls/pulls#get-the-result-of-an-asynchronous-merge)). The [queue configuration](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue#managing-a-merge-queue) sets the merge method. The queue merges with a merge commit under [Hari's decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/499#issuecomment-6958521790). A change of method is his decision. For a pull request awaiting Hari's approval, GOVERNANCE "Merge rule" sets the route. Codex reviews the pull request head. If the session's permission check denies the request, or the route is refused or returns `failed`, do not retry and do not merge by another route; report it in the handoff. The pull request waits for Hari. An implementing session whose only remaining step is the merge waits for the required checks and for Codex's completed review of the head, reading them at most once every 5 minutes for at most 60 minutes after its last push; then it sends the request, or, at that limit, hands off under GOVERNANCE "Handoffs", naming the head and what is pending. A session that asks Hari to merge a pull request states whether it touches a Hari-only path, from its file list read against the "Required reviewers" row of docs/agents/factory-implementation.md "Ruleset". It asks him to merge a pull request that touches none only when a condition of GOVERNANCE "Merge rule" fails, when the pull request is Codex-implemented ([decision 7240549272](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7240549272) point 3), or when an approved plan or a decision names Hari as its merger.

- R8. WHEN R7's wait applies THEN its values are the 5 and 60 minutes R7 states. They are governance choices proposed by this plan, not measurements (Q2). The 60 minutes match the review-unavailable window of docs/agents/factory-implementation.md "Escalation" layer 1, which is also a governance choice.
- R9. WHEN R7's last two sentences apply THEN they change no merge condition: they say what a handoff states, and keep the Codex rule and each plan or decision that names Hari as a merger. R7 keeps every sentence of the current bullet except "Send `PUT /repos/{owner}/{repo}/pulls/{pull_number}/merge-async` with only that `sha` and `merge_action` set to `merge_queue`.", which the fixed command replaces, "For HTTP 202, read the result at `GET /repos/{owner}/{repo}/pulls/{pull_number}/merge-async/{uuid}`.", which the fixed read replaces, "Required checks run on the merge-group commit.", which the new queue sentence contains, and "If the route is refused or returns `failed`, do not merge by another route.", which the new denial sentence contains.
- R10. WHEN this pull request merges THEN `.github/workflows/dotnet-verification.yml` holds this step in job `dotnet-verification`, directly after the step named `Test the Codex review gate`, and nothing else in the file changes:

  ```yaml
        - name: Test the merge command guard
          run: python3 -I -m unittest discover -s scripts/tests -p test_merge_command_guard.py -v
  ```

- R11. WHEN this pull request merges THEN, in `infra/scripts/phase/tests/test_workflow.py`, the value for `'.github/workflows/dotnet-verification.yml'` in `B10AbruptWorkflowTests.BASE_WORKFLOWS` is the SHA-256 of the file as R10 leaves it, and the comment line that lists the authorized changes ends `..., and the rehearsal gate of issue #736, and the merge command guard of issue #774.` instead of `..., and the rehearsal gate of issue #736.` Nothing else in the file changes.

## 7. Invariants and safety rules

- I1. GOVERNANCE "Merge rule" is unchanged. A session sends the request only when every condition holds on the recorded head; the allow rule changes who judges the command, not when it may be sent.
- I2. The allow rule admits, through the guard, only F1. Every other command that contains the rule's fixed text, in any letter case, is blocked before the permission rules are evaluated.
- I3. No agent can merge through the rule without GitHub's gates: the bot cannot bypass the ruleset (`current_user_can_bypass: never`, docs/agents/factory-implementation.md "Ruleset"), and F1 only enters the queue.
- I4. The guard makes no network call, writes no file, holds no credential and adds no secret (AGENTS.md hard safety rule 7).
- I5. The new workflow step adds no trigger, secret, permission or Azure access (AGENTS.md hard safety rules 8 and 9).
- I6. Codex and Antigravity sessions are unchanged: the rule and the hook bind Claude Code only. Antigravity already uses this request (docs/agents/antigravity.md line 17).

## 8. Test map

All tests are in `scripts/tests/test_merge_command_guard.py`. Guard tests run `python3 -I scripts/merge-command-guard.py` as a subprocess with the hook JSON `{"tool_name":"Bash","tool_input":{"command":<C>}}` on standard input unless the row says otherwise, and assert the exit status and the exact standard error. `R` = `repos/collaborationwithothers/eventhubs-kafka-dotnet`. `A` = `aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa` (40 characters). `P42` = `gh api -X PUT R/pulls/42/merge-async -f sha=A -f merge_action=merge_queue` with `R` and `A` expanded. `FORM` and `UNREAD` are the two exit-2 lines of 5.2, each followed by a newline.

| Test | Req | Input `C` | Expected |
|---|---|---|---|
| `test_exact_request_allowed` | R3 | `P42` | exit 0, empty |
| `test_exact_request_padded_allowed` | R3 | `P42` followed by a newline; and separately two spaces then `P42` | exit 0, empty, each |
| `test_pull_number_boundaries` | R3, R4 | `P42` with `42` replaced by each of `1`, `999999` (exit 0, empty); `0`, `1234567`, `01`, `-1` (exit 2, `FORM`) | as listed |
| `test_sha_boundaries` | R4 | `P42` with `A` replaced by each of 39 `a`; 41 `a`; 40 `A` (upper case); 39 `a` then `g` | exit 2, `FORM`, each |
| `test_extra_field_blocked` | R4 | `P42` with ` -f merge_method=merge` inserted after `sha=A`; and separately ` -f bypass_rules=true` appended | exit 2, `FORM`, each |
| `test_compound_blocked` | R4 | `true && P42`; `P42; echo done`; `P42 | cat`; `cd '/tmp' && P42` | exit 2, `FORM`, each |
| `test_wrapper_blocked` | R4 | `timeout 30 P42`; `nohup P42` | exit 2, `FORM`, each |
| `test_wildcard_reach_blocked` | R4 | `gh api -X PUT R/pulls/42/merge -f x=/merge-async -f sha=A -f merge_action=merge_queue`; `gh api -X PUT R/pulls/42/merge`; `gh api -X PUT R/pulls/42/update-branch` | exit 2, `FORM`, each |
| `test_case_variant_blocked` | R4 | `P42` with `merge-async` written `MERGE-ASYNC`; `P42` with `gh api -X PUT` written `gh api -x put` | exit 2, `FORM`, each |
| `test_probe_blocked` | R4, R6 | `gh api -X PUT R/pulls/42/merge-async-probe` | exit 2, `FORM` |
| `test_unrelated_allowed` | R5 | `git grep merge-async`; `gh api R/pulls/42`; `ls`; `grep -n merge-async AGENTS.md`; `gh api R/pulls/42/merge-async/0f1e2d3c-4b5a-6978-8a9b-0c1d2e3f4a5b`; `gh api -X PUT repos/other/repo/pulls/42/merge-async -f sha=A -f merge_action=merge_queue` | exit 0, empty, each |
| `test_report_naming_route_allowed` | R5 | `gh api R/issues/774/comments -f body='The merge-async request was sent once and the pull request merged.'` | exit 0, empty |
| `test_report_quoting_request_blocked` | R4 | `gh api R/issues/774/comments -f body='sent: P42'` | exit 2, `FORM` |
| `test_non_bash_allowed` | R5 | stdin `{"tool_name":"Read","tool_input":{"file_path":"merge-async"}}`; stdin `{"tool_name":"Bash","tool_input":{"command":7}}` | exit 0, empty, each |
| `test_unreadable_input` | R5 | stdin `not json ` followed by `P42` (exit 2, `UNREAD`); stdin `not json merge-async` (exit 0, empty); stdin `[` followed by `P42` as a JSON string and `]` (exit 2, `UNREAD`) | as listed |
| `test_allow_rule_text` | R1 | parse `.claude/settings.json` from the repository root | `permissions` equals `{"allow": [<5.1 rule>]}` |
| `test_allow_rule_reach_is_guarded` | R1, R4 | translate the 5.1 rule's command into a regular expression (`re.escape` of each literal piece, `*` as `.*`, anchored at both ends); match `P42` and the first command of `test_wildcard_reach_blocked`; and check that the rule's text before its first `*`, lowered, equals `K` of 5.2 | both commands match the rule; the guard exits 0 for `P42` and 2 with `FORM` for the other; the prefix equals `K` |
| `test_hook_entries` | R2 | parse `.claude/settings.json` | `hooks.PreToolUse` equals the existing entry followed by the 5.2 entry, exactly |
| `test_workflow_step` | R10 | read `.github/workflows/dotnet-verification.yml` | the step text of R10 occurs once, directly after the step named `Test the Codex review gate` in job `dotnet-verification` |

R6, R7, R8, R9 and R11 are checked by the acceptance commands, not by unit tests. R11 is also checked by the existing `B10AbruptWorkflowTests` run in `Lifecycle verification`.

Standing fixture rule. When an existing test's fixture is rejected by a check this plan adds, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it. The cold review and Codex review check each listed change. The one fixture change this plan expects is R11's hash, which R11 pins.

## 9. Deployment assumptions

None is settled offline. Each is listed under "Open questions for Hari" (DA1 and DA2) until a decision or approval by Hari accepts its risk by name. The live test of section 12 is their first evidence.

## 10. Acceptance commands

1. `python3 -I -m unittest discover -s scripts/tests -p test_merge_command_guard.py -v`: every test of section 8 runs and passes.
2. `python3 -m unittest discover -s infra/scripts/phase/tests -p test_workflow.py -v`: passes, including `B10AbruptWorkflowTests`.
3. `git diff --name-only origin/main...HEAD`: exactly the seven files of section 4.
4. `git diff origin/main...HEAD -- .github/workflows/dotnet-verification.yml`: only the two added lines of R10.
5. `git diff origin/main...HEAD -- AGENTS.md CLAUDE.md`: only the bullet of R7 and the paragraph of R6, each matching byte for byte.
6. `git diff origin/main...HEAD -- infra/scripts/phase/tests/test_workflow.py`: only the two lines of R11; `sha256sum .github/workflows/dotnet-verification.yml` equals the new pinned value.
7. `python3 -c "import json;json.load(open('.claude/settings.json'))"`: exit 0.
8. `npm run check:docs`: each warning fixed or explained (docs/agents/pull-requests.md rule 8).
9. The hosted `.NET verification` and `Lifecycle verification` checks on the final head pass, and the `.NET verification` log shows the step `Test the merge command guard` ran the tests of section 8.

No acceptance command sends F1: a live call would enqueue a real pull request.

## 11. Plan-check questions

- (a) Effort that scales with a number unknown at planning time: none in the build. R7's wait is capped at 60 minutes per head, with exhaustion action: hand off under GOVERNANCE "Handoffs". The live test is one request on one head (section 12).
- (b) Stricter than the parent: there is no parent plan; the authority is the issue body. The plan adds the hook (the issue asks that no agent can use the route to pass a guardrail, and the allow rule's wildcards would otherwise admit other commands), the probe in R6 (so the rule is used only where the hook is shown active), the wait cap and the handoff statement in R7 (causes 2 and 3 of section 2), and the CI step and pin of R10 and R11 (without R10 the tests run in no required check; without R11 `B10AbruptWorkflowTests` fails).
- (c) Dependencies neither on `main` nor in the pull request: GitHub's live acceptance of F1, and Claude Code's live handling of a project allow rule and a blocking hook in hosted auto-mode sessions (DA1 and DA2). The guard's matching is tested offline.
- (d) Routes on `main` at `bb9164cf014081be456a54d707fd9fa7681ec61f` that must accept the change:
  - `.NET verification` (required). Job `dotnet-verification` runs the named test files of `scripts/tests` (workflow lines 203 to 218); R10 adds the new file. Its step-order tests do not cover the new step's place: `scripts/tests/test_gate_route.py` lines 261 to 274 pin the step after `Test the mutation gate input check`; `scripts/tests/test_check_verifier_tests.py` lines 625 to 640 pin positions before `Test the aggregate checker`; `scripts/tests/test_mutation_gate_inputs.py` and `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py` find steps by name; `scripts/tests/test_codex_review_gate.py` lines 1210 to 1234 pin the `codex-review-gate` job, which R10 does not touch. The gates G2, G3 and G4 judge `tests/Parchwell.Verifier*/`, the mutation inputs and build files, none of which this pull request touches.
  - `Lifecycle verification` (required). It runs `infra/scripts/tests` and `infra/scripts/phase/tests`, where `test_workflow.py` line 873 pins the SHA-256 of `dotnet-verification.yml` (`b465f8ef...` today); R11 changes the pin with the file. `infra/scripts/lifecycle/check-offline.sh` line 89 checks only that workflow's triggers, which do not change; `infra/scripts/tests/test_tools_offline.py` lines 154 to 157 read the step named `Install and verify pinned offline tools` in other jobs, which R10 does not touch.
  - `Codex review gate` (required). It reads Codex's review of the head; it judges no file of this change.
  - The merge queue and required reviewers rule: this pull request touches Hari-only paths, so it waits for Hari's approval.
  - The live test of section 12 depends on GitHub and Claude Code behaviour that no source on `main` settles: DA1 and DA2.

## 12. Deferred work

- Live test (issue scope 3). Evidence: no end-to-end success of F1 is recorded (#664; #647 comment 7256860206), and the two latest Claude Code attempts were denied (section 2). On the verdict path: no; it is factory tooling. Deferral is required for F1: only an eligible pull request can be merged by it, and this pull request touches Hari-only paths. Hooks and settings load from the session's checkout (permissions, as quoted in check 7453944607), so a session started on this pull request's branch could run R6's probe before merge. The plan does not require that probe: it needs a separate session started on the branch, and its result would not change the design, because R6 makes every session run the probe before its first request and stop when the hook is not active. Responsible: the implementing session of the first pull request, after this one merges, that is implemented by Claude Code, touches no Hari-only path, has no plan or decision naming Hari as its merger, and meets every condition of GOVERNANCE "Merge rule"; it runs the probe and the request under R6 and R7 and reports them. Then the control session of issue 774, or a session Hari starts on it, posts one comment on issue 774 headed `## Route test`, with: the pull request and head SHA, the probe result, whether the permission check let F1 run, the response `status`, the final merged state with the merge commit, and links to the handoff and the pull request's timeline. Stage: after merge. Workload bound: one request on one head. Exhaustion action: on any outcome other than a merge of the recorded head, the pull request waits for Hari (R7), and the `## Route test` comment records the outcome. Completion evidence: that comment. Gate it blocks: closing issue 774.
- Stale gate status, not on the route's path. docs/agents/factory-implementation.md "Merge autonomy" row G1 says the `Codex review gate` "is not a required status check in "Ruleset" yet", and the "Ruleset" row "Required status checks" lists only two checks; the live ruleset read on 2026-12-06 lists `Codex review gate` as required. This plan does not change those rows: whether G1 now meets the bar also needs condition 3 ("Shown"), which is Merge autonomy work outside this issue. Responsible: the item that next changes "Merge autonomy" or "Ruleset", or Hari. Gate it blocks: none for this route; R7's wording does not depend on it.

## 13. Size estimate

Estimate, 2026-12-06, from the size of `scripts/codex-mention-guard.py` and `scripts/gate-route.py` and their tests: about 70 lines in the guard, about 220 in its test, about 16 in `.claude/settings.json`, 2 in the workflow, 2 in `test_workflow.py`, 1 bullet in AGENTS.md, 1 paragraph in CLAUDE.md; 7 files. Reported, not enforced.

## 14. Sources

- Issue #774 body; #687 decision 7453645039.
- #693 plan r2, `items/693/plan-merge-script.md` at `5c3ad658c9a69f44958b00f7fa406160e0667896`.
- Pulls API reads of 2026-12-06: closed pull requests pages 1 and 2; files, `merged_by` and timelines of #663, #668, #669, #676, #725, #758, #763, #769.
- Comments: #650 7262248492, 7262638944, 7262975455, 7272225777; #651 7420253498, 7433011891, 7443685521; #676 7307405855; #736 7439120105, 7444957510, 7447296790; #647 7256860206; #618 7240549272 (cited by CLAUDE.md, not re-read).
- Live ruleset: `GET repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main`, 2026-12-06, as `haripraghash-bot`.
- Claude Code documentation, read 2026-12-06 through a web-fetch subagent: https://code.claude.com/docs/en/permissions ("Wildcard patterns", "Compound commands", "Wrappers", "Precedence among rules, hooks, and mods"), https://code.claude.com/docs/en/auto-mode-config ("Suspend shell allow rules", "Where the classifier reads configuration", "Fix `Destructive or Unwanted Actions` and other policy denials"), https://code.claude.com/docs/en/permission-modes ("How the classifier evaluates actions"), https://code.claude.com/docs/en/settings ("A committed key doesn't reach teammates", "Settings in cloud sessions"), https://code.claude.com/docs/en/code-mode ("Permission checks"). Quotes marked "as quoted in check 7453944607" come from that check's reading and were not re-read verbatim by this session.
- Base-commit files: AGENTS.md line 115; CLAUDE.md lines 34 to 36; docs/agents/antigravity.md line 17; docs/agents/factory-implementation.md "Escalation", "Ruleset", "Merge autonomy"; `.claude/settings.json`; `.github/workflows/dotnet-verification.yml` lines 203 to 219; `infra/scripts/phase/tests/test_workflow.py` lines 866 to 877; `scripts/codex-mention-guard.py` lines 1 to 12; the step-order tests named in 11 (d).
- Kafka, librdkafka, Confluent.Kafka and Event Hubs behaviour: none relied on (plan-pr "Plan rules" rule 1 does not apply).

## 15. Open questions for Hari

- Q1. Accept by name that the allow rule takes the auto-mode classifier's judgement off exactly one request, F1, for this repository. Today that judgement is not predictable: two calls ran on 2026-11-29 and two later calls were denied under a broad server-side policy whose wording is not published, both on pull requests you had approved (section 2). With the rule, GitHub's queue, required checks (`Codex review gate` included) and required reviewers decide the merge, and the classifier does not. Accept also that if the hook does not act in a session (DA2) while the rule does, the rule's wildcards would admit other `PUT` requests under `repos/collaborationwithothers/eventhubs-kafka-dotnet/pulls/` that contain its fixed text; R6's probe stops the merge request in such a session, and GitHub's gates still apply to anything such a request could do. Options: (a) accept; (b) keep the classifier's judgement, so Claude Code merges stay unpredictable and fall back to you when denied; (c) another route you name. Recommendation: (a).
- Q2. R7's wait: at most once every 5 minutes, for at most 60 minutes after the last push. Governance choices, not measurements. Approve or replace.
- Q3. Codex sessions. Two of the seven pull requests (#669, #676) were Codex's, and decision 7240549272 point 3 keeps them with you; R7 names that case. This plan changes nothing for Codex. Options: (a) keep that; (b) a later item lets Codex sessions send the same request, which no hook would guard there. Recommendation: (a) until the live test has run.
- DA1. GitHub accepts F1 for this repository's queue and answers as AGENTS.md describes. Evidence: #647 comment 7256860206, one call without `merge_method` that reported the pull request already enqueued, so the session proxy passed the `PUT`; no end-to-end success recorded. Taken from single REST calls by one session on 2026-11-29, each a fresh `gh` process, idle, not under load. If it fails, R7 sends the pull request to you, as today.
- DA2. In the hosted Claude Code sessions that will merge, the project allow rule of 5.1 applies and resolves F1 before the classifier, and the hook of 5.2 runs. What the documentation settles: a hook that exits 2 blocks even when an allow rule matches (5.2); project `permissions.allow` rules "apply only after each teammate trusts the folder", while deny and ask rules apply at once (https://code.claude.com/docs/en/settings, "A committed key doesn't reach teammates"); for `claude -p` or SDK sessions in a folder never trusted, project allow rules are not used while settings hooks are (permissions, "What runs before you trust a folder", as quoted in check 7453944607); "In a cloud thread in a project, none of a repository's `.claude/settings.json` permission rules, hooks, or `env` apply" (settings, "Settings in cloud sessions"). With Code Mode on, "the code that Claude writes goes to the classifier once before it runs, and the tool calls inside it don't" (permission-modes, "How the classifier evaluates actions"), and a call can reach a hook as `cd 'app' && git push` (code-mode, "Permission checks"); the guard then blocks F1, which fails closed. What is not settled: whether hosted cloud sessions and GitHub Actions sessions count as trusted, and whether this repository's hooks act in hosted sessions (AGENTS.md hard safety rule 10; issue #31). No live evidence taken. If the rule does not apply, the classifier judges F1 as today, and a denial sends the pull request to you; if the hook does not act, R6's probe stops the request.

## 16. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract of section 5, a requirement, a test-map value or the scope of section 4.
