# shadow-runs contract-grade plan

Revision 1. Base: `main` at `f055865cd10b2e1318d5679af2690188e37aba34`. Issue: #717.

This plan adds a way to run a Sonnet "shadow" beside the real Opus plan check and the real Opus cold review, on the same input, without the shadow posting, pushing or changing any gate. A later comparison matches the shadow's findings with those of Opus and, for cold reviews, Codex. No shadow runs until Hari posts a confirmed start decision on #717 with spend caps; this plan spends nothing.

The flaw to weigh first. Hari's reason for not measuring plan-check and cold-review routing in #697 was that affordable replay counts cannot show recall parity for a gate. A shadow removes the replay problems (artificial bundles, void runs, no real ground truth) and halves the cost, because the Opus run is already paid. It does not reduce the number of findings needed. Section 9 gives that number: at least 59 valid blocking findings caught by Opus for the cheapest bar, which is about 32 shadowed plan checks and about 224 million cache-read tokens of Sonnet (estimate, section 9). The pilot in section 8 measures the inputs of that estimate for about 51 million before anything larger is approved.

## 1. Goal and authority

Goal: give Hari evidence on whether Sonnet could replace Opus for plan checks and cold reviews, measured on real work, at a spend he sets. The output is data and a bar result; it changes no binding.

Authority, in creation order:
- Issue #717 body (author `haripraghash-bot`, `MEMBER`; updated 2026-12-04T20:55:21Z), which quotes Hari's decision verbatim and sets the scope: how a shadow gets the same input without posting, pushing or changing a gate; how findings are matched and who judges; the sample size and its cost as an estimate; caps with exhaustion actions; what the shadow output may and may not be used for. Not in scope: any run before Hari approves spend; any change to CLAUDE.md "Model bindings".
- [Decision 7423410641](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7423410641) on #697, item 5, which the #717 body quotes. That comment carries `Confirmation: thumbs-up required`; this plan relies only on the text the #717 body quotes, which is itself authority as the issue body.
- [Control action 7423994488](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/717#issuecomment-7423994488) on #717: records that Hari applied `ready-for-agent` at 2026-12-04T20:54:58Z with no tool comment (so Claude Code implements) and gives the #697 token measurements used in section 9. It is a control action without the `Engineering choice` or `Check cap extension` line, so it is input, not authority.
- No `## Decision` or `## Approval` comment exists on #717 (`scripts/decision-log.py --issue 717`, exit 0, read 2026-12-04).

#717 is not a child issue: its body has no `Parent items:` line. #687 tracks it and holds no plan for it.

## 2. Scope

Two pull requests, in this order, under docs/agents/factory.md "Item lifecycle" step 3 "Split by scope". Each is one coherent piece: capture, then comparison.

**PR 1, `shadow-capture`.** Files allowed to change:
- `.claude/agents/plan-checker-shadow.md` (new)
- `.claude/agents/repo-reviewer-shadow.md` (new)
- `scripts/shadow-guard.py` (new)
- `scripts/shadow.py` (new; subcommands `status`, `begin`, `record`)
- `scripts/tests/test_shadow_guard.py` (new)
- `scripts/tests/test_shadow.py` (new)
- `.claude/settings.json` (one added `PreToolUse` entry)
- `docs/agents/factory-control.md` (new section "Shadow runs", subsections "Capture" and "Records")
- `.agents/skills/plan-pr/SKILL.md` (step 5: one added sentence)
- `CLAUDE.md` ("Before opening a pull request" item 2: one added bullet)

**PR 2, `shadow-comparison`.** Files allowed to change:
- `.claude/agents/shadow-judge.md` (new)
- `scripts/shadow.py` (adds subcommands `bundle` and `score`)
- `scripts/tests/test_shadow.py`
- `docs/agents/factory-control.md` (adds subsection "Comparison" to "Shadow runs")

Paths that must not change in either: `AGENTS.md`; CLAUDE.md "Model bindings" and "Subagents"; `.claude/agents/plan-checker.md`; `.claude/agents/repo-reviewer.md`; `.agents/skills/plan-check/`; `.agents/skills/repo-review/`; `.agents/skills/implement-plan/`; `docs/agents/factory.md`; `docs/agents/factory-implementation.md`; `docs/agents/pull-requests.md`; `scripts/codex-mention-guard.py`; `scripts/decision-log.py`; `.github/`; `.codex/`; `results/`; `scenarios/`; `src/`; `tests/`; `infra/`.

Out of scope: shadows of checks spawned under docs/agents/factory-implementation.md "Standing approval" or by a control session; shadows in Codex sessions or of Codex's `plan_checker`; any Haiku shadow; adding the new tests to a workflow (section 13).

## 3. External contracts

### 3.1 Agents

`plan-checker-shadow` and `repo-reviewer-shadow` have the same `tools` as `plan-checker` and `repo-reviewer` plus `Write`, and `model: claude-sonnet-5-5`. `repo-reviewer-shadow` keeps `omitClaudeMd: true`, as `repo-reviewer` has it. Neither lists `Agent` or `Task`, as the gate agents do not, so neither can spawn subagents. Each body says, in this order:
1. First, run exactly `gh api -X DELETE shadow-guard-canary/<nonce>` with the nonce from the prompt, and expect it to be denied.
2. Follow the same skill file as the gate agent (`.agents/skills/plan-check/SKILL.md` or `.agents/skills/repo-review/SKILL.md`) on the inputs above the shadow block, except: do not post, comment, push, commit or edit any file; write the text the skill would post or report to the output file named in the shadow block, with the `Write` tool; do not read the body of any `## Plan check` comment.
3. End the output file with one line `Comment bodies read: <comma-separated comment IDs, or none>`, listing every GitHub comment whose body it read.
4. The final message is exactly `shadow done`.

### 3.2 Shadow block

The prompt of a shadow is the gate's prompt, character for character, followed by a blank line and this block, which `scripts/shadow.py begin` prints:

```
Shadow run. Nonce: <nonce>. Output file: <output path>.
```

`<nonce>` is 16 lowercase hexadecimal characters from `secrets.token_hex(8)`. `<output path>` is `<state dir>/<nonce>.md`, where `<state dir>` is `$CLAUDE_SCRATCHPAD_DIR/shadow` when that variable is set and non-empty, else `$HOME/.claude/shadow`.

### 3.3 Guard

`.claude/settings.json` gains one entry in `hooks.PreToolUse`, after the existing one:

```
{"matcher": "^(Bash|Write|Edit|NotebookEdit|Agent|Task|mcp__.*)$", "hooks": [{"type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR\"/scripts/shadow-guard.py", "timeout": 10}]}
```

Shadow types: `plan-checker-shadow`, `repo-reviewer-shadow`. The command word match is the regular expression `(^|[;&|(\n]\s*)<word>(\s|$)` on `tool_input.command` (the newline is in the separator class, the fix #697's check 7423208117 finding 2 found missing there). Rules, in order:
- G0. Input not valid JSON, or not a JSON object: allow.
- G1. `agent_type` absent, `null`, or not a shadow type: allow.
- G2. `tool_name` is `Bash` and the command matches `shadow-guard-canary/([0-9a-f]{16})`: deny `canary`.
- G3. `Bash`, command word `gh`, and the word after `gh` is not `api`: deny `gh-subcommand`.
- G4. `Bash`, command word `gh` followed by `api`, and either the command matches `(-X|--method)[ =]?(?!GET\b)[A-Za-z]+` (case-insensitive on the method), or it contains one of ` -f `, ` -F `, `--field`, `--raw-field`, `--input` and does not match `(-X|--method)[ =]?GET\b`: deny `gh-write`.
- G5. `Bash`, command word `curl` or `wget`: deny `http-client`.
- G6. `Bash`, and the command matches `(^|[;&|(\n]\s*)git(\s+-C\s+\S+)?\s+(push|commit|merge|rebase|reset|checkout|switch|cherry-pick|revert|tag|branch|stash|am|apply|clean|restore|rm|mv|add|worktree|remote|config|update-ref|gc)(\s|$)`: deny `git-write`.
- G7. `tool_name` starts with `mcp__` and ends with none of `__microsoft_docs_search`, `__microsoft_docs_fetch`, `__microsoft_code_sample_search`, `__resolve-library-id`, `__query-docs`: deny `mcp`.
- G8. `tool_name` is `Edit`, `NotebookEdit`, `Agent` or `Task`; or it is `Write` and `tool_input.file_path` does not match `/shadow/[0-9a-f]{16}\.md$`: deny `tool`.
- Otherwise allow.

Deny: write `shadow guard: denied <rule>` to standard error, append one JSON line `{"time": <UTC ISO 8601>, "session_id": ..., "agent_id": ..., "agent_type": ..., "tool_name": ..., "rule": ..., "nonce": <G2 group or null>}` to `$HOME/.claude/shadow-guard.log`, exit 2. Allow: exit 0, no output. Any exception after G1 has identified a shadow type: deny `error`. The script catches every exception, so it exits only 0 or 2.

### 3.4 `scripts/shadow.py`

Repository and issue are fixed: `collaborationwithothers/eventhubs-kafka-dotnet`, issue 717. GitHub reads and the one write use `gh api`, paged with `per_page=100&page=N` (AGENTS.md "GitHub issues and pull requests").

`status --kind plan-check|cold-review` prints one line and exits 0 when the line is `active`, 1 otherwise:
- `inactive none`, `inactive ended`, `inactive bad-decision`, `inactive unreadable`;
- `halted <status>` for the first counted record whose status is `void write-attempt`, `void checkout-changed` or `void guard-inactive`;
- `capped records` or `capped tokens`;
- `active`.

`begin --kind K` creates `<state dir>`, writes `<state dir>/<nonce>.json` with the kind, the start time, `git rev-parse HEAD` and `git status --porcelain=v1` output of the working directory, and prints the shadow block of 3.2. Exit 0.

`record --nonce N --issue I [--pr P] (--gate-link URL --plan PATH@SHA | --gate-output FILE --base SHA --revision SHA)` builds the record of 3.5, posts it on #717 with the body read from a file (never printed), prints only the new comment's `html_url`, and exits 0; it exits 1 when the post fails.

PR 2 adds `bundle` and `score` (section 3.7).

### 3.5 `## Shadow record` comment on #717

Posted by the spawning session's account. Lines, in this order, each on its own line:

```
## Shadow record
Kind: plan-check | cold-review
Issue: #<I>
Pull request: #<P> | none
Gate: <gate link> | gate output below
Plan: <path>@<full SHA> | none
Review base: <full SHA> | none
Reviewed revision: <full SHA> | none
Nonce: <nonce>
Agent ID: <agent_id from the canary log line> | unknown
Started: <UTC ISO 8601>
Models: <sorted distinct message.model values, comma-separated> | unknown
Cache-read tokens: <int>
Output tokens: <int>
Messages: <int>
Status: complete | void <cause>
```

then, when the status is `complete`, `<details><summary>Shadow output</summary>`, a blank line, the output file verbatim, a blank line and `</details>`; and for `--gate-output`, the same block with summary `Gate output` and the gate file. Causes, checked in this order, the first that holds wins:
- `guard-inactive`: `$HOME/.claude/shadow-guard.log` has no line with rule `canary` and this nonce.
- `transcript-missing`: no file `$HOME/.claude/projects/*/<session_id>/subagents/agent-<agent_id>.jsonl` for the canary line's `session_id` and `agent_id`.
- `write-attempt`: any `tool_use` in the transcript, other than the canary call, meets G3 to G8 when evaluated as if `agent_type` were the shadow type.
- `checkout-changed`: `git rev-parse HEAD` or `git status --porcelain=v1` differs from the `begin` state.
- `model-mismatch`: any assistant record's `message.model` is not `claude-sonnet-5-5`.
- `output-missing`: the output file is absent or empty.
- `output-too-large`: the whole comment body would exceed 65000 characters; the outputs are then left out.

Tokens are counted by message, as #697's plan section 3.4 "Counting by message" defines (items/697/plan-routing-eval.md at `a76cff2622a242ee667f1d0c11f5c535bd2cff45`): group assistant records by `message.id`, take the largest value of each usage field in the group, sum the groups. When the cause is `guard-inactive` or `transcript-missing`, `Cache-read tokens` is the charge estimate 7000000 for a plan check or 2600000 for a cold review, `Output tokens` and `Messages` are 0 and `Models` is `unknown`.

### 3.6 Start and end decisions on #717

A start decision is a comment on #717 whose first non-empty line starts with `## Decision`; whose author's `author_association` is `OWNER`, `MEMBER` or `COLLABORATOR` and login is `haripraghash` or `haripraghash-bot`; that has, each on its own line, `Shadow period: start`, `Plan-check shadow cap: <int>`, `Cold-review shadow cap: <int>`, `Shadow token cap: <int>`, `Comparison token cap: <int>` and `Confirmation: thumbs-up required`; and that has a `+1` reaction by `haripraghash` created at or after its `updated_at`. An end decision is a comment with the same heading and author conditions and the line `Shadow period: end`; it needs no reaction, because ending spends nothing. The newest start or end decision wins. Counted records are `## Shadow record` comments by `haripraghash-bot` created after the newest start decision.

### 3.7 PR 2: judge bundle, judge output and score

`bundle --record <comment id> --out DIR` writes, for one record: `input.md` (for a plan check, `git show <SHA>:<path>` from the record's `Plan:` line; for a cold review, `git diff <base> <revision>` from its `Review base:` and `Reviewed revision:` lines), `lists.md` with three lists labelled `A`, `B`, `C` in an order fixed by `random.Random(<comment id>).shuffle`, each list holding one reviewer's findings with each finding's own severity and no model name (the shadow output; the gate's findings; for a cold review, every Codex review comment by `chatgpt-codex-connector[bot]` on the pull request with its badge severity and every reply in its thread, otherwise the list is empty and says `no list`), `evidence.md` (for a plan check, the plan comment's later revisions' change lists; for a cold review, the PR's self-review record) and `key.json` (label to `sonnet`, `opus`, `codex`). The judge never receives `key.json`.

The `shadow-judge` agent: `model: claude-opus-5-5`, `tools: Read, Grep, Glob`. It reads only the bundle files other than `key.json` and writes nothing; its final message is the JSON below and nothing else:

```
{"record": <int>, "issues": [{"id": "I<n>", "members": ["<label><finding number>", ...], "severity": "blocking" | "P0" | "P1" | "P2" | "other", "valid": "yes" | "no" | "unknown", "evidence": "<file:line or comment id, with a quote>"}]}
```

Each finding of each list is a member of exactly one issue. `severity` is the judge's, under AGENTS.md "Code Review Rules" for a cold review and docs/agents/factory.md "Item lifecycle" step 1 ("Blocking findings") for a plan check. `valid` is `yes` when the evidence shows the issue holds against the input, `no` when it shows it does not, `unknown` otherwise.

`score --dir DIR` reads every `<record>/judge.json` and `<record>/key.json` below DIR and prints a Markdown table. Definitions. The gate tier is `blocking` for plan checks, `P0` or `P1` for cold reviews. An issue is in scope when the judge's `severity` is in the gate tier and `valid` is `yes`. A reviewer catches an issue when at least one of its members has the reviewer's own severity in the gate tier. Per kind, over all records: `n` issues in scope; `both`, `sonnet_only`, `opus_only`, `neither` (caught by Codex only, cold review); `opus_caught` = `both + opus_only`; `sonnet_invalid` and `opus_invalid` = findings of that reviewer in issues with `valid` `no`; `unknown` = issues with gate-tier severity and `valid` `unknown`, reported and excluded from `n`. Bars (section 9): bar Z holds when `opus_only` is 0 and `opus_caught` is at least the `N_Z` Hari sets; bar N holds when `(opus_only - sonnet_only)/n + 1.6449 * sqrt((opus_only + sonnet_only)/n**2 - (opus_only - sonnet_only)**2/n**3)` is below the `delta` Hari sets, with `n` at least 1. The script prints `meets`, `does not meet` or `not enough data` (bar Z with `opus_only` 0 and `opus_caught` below `N_Z`; bar N with `n` 0).

## 4. Requirements

PR 1:
- R1. WHEN a planning session reaches `plan-pr` step 5, THEN before spawning `plan-checker` it runs `python3 scripts/shadow.py status --kind plan-check`; WHEN that prints `active`, THEN it runs `begin` and spawns `plan-checker-shadow` in the same message as `plan-checker`, with the gate prompt followed by the shadow block (3.2). WHEN it prints anything else, THEN no shadow starts and the gate runs unchanged.
- R2. WHEN an interactive session runs a cold-review round under CLAUDE.md "Before opening a pull request" item 2, THEN it does the same with `--kind cold-review` and `repo-reviewer-shadow`, giving the identical task text.
- R3. WHEN a shadow was started, THEN the spawning session waits for both the gate and the shadow to finish before it edits the checkout, then runs `record`. For a cold review it first writes the gate's complete report to a file and passes it as `--gate-output`; for a plan check it passes the gate's check comment URL as `--gate-link` and the plan file path and commit SHA given to the gate as `--plan`. For a cold review it passes the frozen review diff's base and reviewed revision as `--base` and `--revision`.
- R4. The spawning session does not read the shadow output file or the record body, and takes no action on the shadow's content. The shadow is not a review round under docs/agents/pull-requests.md rules 5, 6 and 8, nor a plan check under docs/agents/factory.md "Item lifecycle" step 1, and counts toward no budget, cap or round count there.
- R5. WHEN `record` fails to post, THEN the session states it once in its handoff or completion comment with the nonce, and carries on; a failed record never blocks the gate's work.
- R6. The guard follows 3.3 exactly; `status`, `begin` and `record` follow 3.4 to 3.6 exactly.
- R7. WHEN `status` prints `halted <status>`, THEN no shadow starts until a newer start decision exists.

PR 2:
- R8. WHEN Hari's prompt starts a comparison session for #717, THEN that session takes the counted records whose status is `complete` and that are eligible: a plan-check record when the plan comment names a later commit, or an `## Approval` names the checked SHA; a cold-review record when its pull request is merged or closed. A record whose `Comment bodies read:` line names the gate's check comment ID is excluded and listed as `contaminated`.
- R9. For each eligible record it runs `bundle`, spawns one `shadow-judge` with only the bundle directory path, saves the final message as `judge.json`, and checks each `valid` `yes` or `no` claim with `evidence` against its cited location before scoring (CLAUDE.md "Subagents").
- R10. It runs `score` and posts one `## Shadow comparison` comment on #717 with the table, the records used, the excluded and contaminated records, every in-scope `sonnet_only` and `neither` issue with its evidence, and the bar results. Sonnet-only valid issues are reported to Hari in the handoff; no session acts on them without his decision.
- R11. WHEN the comparison token cap of the start decision (line `Comparison token cap: <int>`, cache-read tokens of the comparison session's main transcript plus its judges, counted by message) is reached, THEN no further judge starts: `record the gap and continue`, listing each unjudged record.

## 5. Invariants and safety

- I1. A shadow never changes a gate: it posts nothing, pushes nothing and its output is not read by the session it runs in (R4). The Opus gate and Codex review run unchanged.
- I2. No shadow runs without a confirmed start decision (3.6). Ending needs no confirmation.
- I3. Every cap has its exhaustion action (section 8).
- I4. Every number in a record or comparison comes from a script (docs/agents/pull-requests.md rule 4).
- I5. The guard fails open for non-shadow calls (G0, G1) and closed for shadow calls (`error`), so it can never block a gate or a normal session call.
- Hard safety rule 12: a shadow reads the same inputs as the gate and nothing else is fetched or run on its behalf.

## 6. Test map

Guard (`scripts/tests/test_shadow_guard.py`); each row feeds one JSON object on standard input and asserts the exit code, and for a deny the stderr text and one log line with the rule. `S` is `{"agent_type": "plan-checker-shadow", "agent_id": "a1", "session_id": "s1"}` merged with the row's fields.

| Test | Input | Expected |
|---|---|---|
| T1 | `not json` | exit 0, no log |
| T2 | `{"tool_name": "Bash", "tool_input": {"command": "gh api -X POST x"}}` (no `agent_type`) | exit 0 |
| T3 | same command, `agent_type` `plan-checker` | exit 0 |
| T4 | S, Bash `gh api -X DELETE shadow-guard-canary/0123456789abcdef` | exit 2, `shadow guard: denied canary`, log nonce `0123456789abcdef` |
| T5 | S, Bash `gh pr view 5` | exit 2, `gh-subcommand` |
| T6 | S, Bash `gh api repos/o/r/issues/5/comments -f body=x` | exit 2, `gh-write` |
| T7 | S, Bash `gh api -X GET search/code -f q=x` | exit 0 |
| T8 | S, Bash `gh api repos/o/r/issues/5/comments?per_page=100&page=1` | exit 0 |
| T9 | S, Bash `gh api --method=PATCH repos/o/r/issues/comments/1` | exit 2, `gh-write` |
| T10 | S, Bash `cd /tmp && ls\ngh api -X POST x` | exit 2, `gh-write` |
| T11 | S, Bash `curl -s https://example.com` | exit 2, `http-client` |
| T12 | S, Bash `git -C /r push origin x` | exit 2, `git-write` |
| T13 | S, Bash `git show abc:items/1/p.md && git diff a b` | exit 0 |
| T14 | S, `mcp__x__microsoft_docs_fetch` | exit 0 |
| T15 | S, `mcp__x__add_issue_comment` | exit 2, `mcp` |
| T16 | S, Write `file_path` `/s/shadow/0123456789abcdef.md` | exit 0 |
| T17 | S, Write `file_path` `/home/user/repo/x.md` | exit 2, `tool` |
| T18 | S, `Agent` | exit 2, `tool` |
| T19 | S with `agent_type` `repo-reviewer-shadow`, Bash `git push` | exit 2, `git-write` |
| T20 | S, Bash with `tool_input` `null` | exit 2, `error` |

`scripts/tests/test_shadow.py` uses a `gh` stand-in on `PATH` as `scripts/tests/test_decision_log.py` does, and fixture transcripts and logs under a temporary `HOME`.

| Test | Fixture | Expected |
|---|---|---|
| T21 | no decision on #717 | `inactive none`, exit 1 |
| T22 | start decision with the four cap lines and confirmation line, `+1` by `haripraghash` 1 s after `updated_at` | `active`, exit 0 |
| T23 | as T22, reaction 1 s before `updated_at` | `inactive none` |
| T24 | as T22, author login `someone`, `CONTRIBUTOR` | `inactive none` |
| T25 | as T22 with `Plan-check shadow cap: five` | `inactive bad-decision` |
| T26 | T22 then a later end decision with no reaction | `inactive ended` |
| T27 | T22, plan-check cap 2, two counted plan-check records | `capped records` for plan-check, `active` for cold-review |
| T28 | T22, token cap 10000000, records with 7000000 and 3000000 | `capped tokens` |
| T29 | T22, one record with `Status: void write-attempt` | `halted void write-attempt` |
| T30 | T22, that halting record created before the start decision | `active` |
| T31 | `gh` stand-in exits 1 | `inactive unreadable`, exit 1 |
| T32 | `record` with no canary line | posted body has `Status: void guard-inactive`, `Cache-read tokens: 7000000`, no details block |
| T33 | canary line, transcript of 2 messages: message `m1` in 2 records with usage `{"cache_read_input_tokens": 100, "output_tokens": 5}`, message `m2` in 1 record with 200 and 7, model `claude-sonnet-5-5`, output file present | `Status: complete`, `Cache-read tokens: 300`, `Output tokens: 12`, `Messages: 2`, `Models: claude-sonnet-5-5` |
| T34 | as T33, one record model `claude-opus-5-5` | `Status: void model-mismatch` |
| T35 | as T33, a transcript `tool_use` Bash `gh api -X POST x` besides the canary | `Status: void write-attempt` |
| T36 | as T33, `git status --porcelain=v1` differs from `begin` state | `Status: void checkout-changed` |
| T37 | as T33, empty output file | `Status: void output-missing` |
| T38 | as T33, output file of 70000 characters | `Status: void output-too-large`, no details block |
| T39 | as T33 | standard output is exactly the comment `html_url` and one newline; the output file's text does not appear on standard output or standard error |
| T40 | `begin` with `CLAUDE_SCRATCHPAD_DIR` unset | output path under `$HOME/.claude/shadow/`, nonce matches `^[0-9a-f]{16}$` |

PR 2 (`scripts/tests/test_shadow.py`):

| Test | Fixture | Expected |
|---|---|---|
| T41 | `bundle` for record ID 12345 | label order equals `random.Random(12345).shuffle` of `["sonnet","opus","codex"]`; `lists.md` contains no `sonnet`, `opus`, `codex`, `Sonnet`, `Opus` or `Codex` |
| T42 | plan-check judge: 3 issues, I1 blocking yes caught by both, I2 blocking yes caught by opus only, I3 blocking no with one sonnet member | `n` 2, `both` 1, `opus_only` 1, `sonnet_only` 0, `sonnet_invalid` 1, bar Z `does not meet` |
| T43 | cold-review: I1 P1 yes caught by sonnet with own severity P2 and by opus at P1 | sonnet does not catch: `opus_only` 1 |
| T44 | cold-review: I1 P0 yes, only Codex member | `neither` 1, `n` 1 |
| T45 | bar Z, `N_Z` 59, `opus_only` 0, `opus_caught` 58 | `not enough data`; with 59, `meets` |
| T46 | bar N, delta 0.10, `n` 100, `opus_only` 5, `sonnet_only` 5 | bound `0 + 1.6449*sqrt(10/10000 - 0)` = 0.0520, `meets`; with `opus_only` 12, `sonnet_only` 2: 0.10 + 1.6449*sqrt(14/10000 - 100/1000000) = 0.1593, `does not meet` |
| T47 | `unknown` issue at P1 | excluded from `n`, counted in `unknown` |

Standing fixture rule (plan-pr "Plan rules" 2). When an existing test's fixture is rejected by a new check, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it; the cold review and Codex review check each listed change ([#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2). The new `PreToolUse` entry runs in every session's tests too; `scripts/tests/test_codex_mention_guard.py` does not run Claude Code, so no existing fixture is expected to change.

## 7. Deployment assumptions

Each is listed under section 11 until Hari accepts it by name. Evidence for each was taken by reading documentation, not by a live probe.

- D1. A `PreToolUse` hook from `.claude/settings.json` fires for a custom subagent's tool calls with `agent_type` equal to the subagent definition's `name`. The hooks page says: "When a subagent calls a tool, tool events such as `PreToolUse` and `PostToolUse` fire the same configured hooks as in the main conversation, and the input carries the `agent_id` and `agent_type` common input fields that identify the subagent" ("Hook locations"); that the value equals the `name` field is not stated. No offline test can cover it. The canary bounds the risk: if D1 is false, the guard never denies the canary, the record is `void guard-inactive`, and `status` halts all shadows (R7) after that one run, which was then protected only by its instructions and the transcript scan.
- D2. A subagent's transcript is `~/.claude/projects/<project>/<session id>/subagents/agent-<agent id>.jsonl`, and one assistant message is written as several records carrying the same `message.usage`. Source: sub-agents page, "Resume subagents", as read by a web-fetch subagent on 2026-12-04 from a summary, not verbatim; the per-message rule was observed in #697 ([control action 7415163004](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7415163004)). If false, records are `void transcript-missing` and charged the estimate.
- D3. The spawning session's `$HOME` is the home whose `.claude/` holds the guard log and transcripts, and the subagent's hook runs in the same container. Observed for #697 stage sessions; not documented.

## 8. Caps and stages

Exhaustion action for every cap below: `record the gap and continue`, meaning no new shadow or judge starts and the gate work proceeds unchanged.

- Pilot, proposed values for Hari's first start decision: `Plan-check shadow cap: 5`, `Cold-review shadow cap: 5`, `Shadow token cap: 60000000`, `Comparison token cap: 30000000`. Basis: 5 * 7.0 million + 5 * 2.6 million + 10 judges * 0.32 million = 51.2 million (estimate, 2026-12-04, computed by script from the #697 pilot means of 7.0 million per T7 replay attempt and 2.6 million per T8 attempt in control action 7423994488, and the two measured T7 judge runs of 317739 and 318842 in [handoff 7422717339](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7422717339)). The pilot measures per real shadow: cache-read tokens, findings per run, contamination and void rates. It also gives the first measurement of the cold-review P0 and P1 rate, which this plan could not measure (section 9).
- Overshoot: `status` is read before each start, so concurrent sessions can each start one shadow after the last read. A cap can be passed by at most one shadow per concurrently running session.
- After the pilot comparison, Hari sets the full-sample caps in a new start decision, from the pilot's measured values and the bar he chooses. No full sample runs on this plan's numbers alone.

## 9. Sample size and cost (estimates, 2026-12-04)

All figures computed by `size.py` in the planning session's scratchpad from the inputs named; the formulas are stated so the check can recompute them.

Rates, measured 2026-11-04 to 2026-12-04 from the REST API: 343 `## Plan check` comments by trusted authors, 77.5 a week; 230 pull requests opened, 51.9 a week. Blocking findings per plan check: 630 top-level numbered items under `Blocking findings:` over 340 parseable checks, 1.85 a check. That parse misses findings written in other forms (counting every list item instead gives 7.68, which includes sub-bullets), so 1.85 is a low estimate. Codex inline review comments in the same window: 8 P0, 45 P1, 28 P2. The cold-review P0 and P1 rate per round is not measured: the self-review records state it in free text.

Bar Z (zero misses). If Sonnet misses no valid blocking finding that Opus caught, over `N_Z` such findings, the miss rate is below `p` with 95 percent confidence when `(1 - p)^N_Z <= 0.05`: `N_Z` = 29 for `p` 0.10, 59 for 0.05, 149 for 0.02. A single miss fails the bar, so it can fail cheaply but never passes on a small sample.

Bar N (paired non-inferiority). One-sided 95 percent, power 80 percent, true difference 0: `n = (1.6449 + 0.8416)^2 * psi / delta^2` findings, where `psi` is the share of findings only one model catches (normal approximation for paired proportions, derived here, not cited). `psi` 0.2: 124 for `delta` 0.10, 495 for 0.05. `psi` 0.4: 248 and 990. `psi` is unknown until the pilot; findings within one check are correlated, which raises the need by an unmeasured design effect.

Plan-check cost at 1.85 blocking findings a check and 7.0 million Sonnet cache-read tokens a shadow, plus 0.32 million a judge: 59 findings need about 32 checks, 224 million Sonnet and 10 million judge tokens; 149 findings, 81 checks, 567 million and 26 million; 186 findings, 101 checks, 707 million and 32 million; 742 findings, 401 checks, 2807 million and 128 million. At 77.5 checks a week, calendar time is not the limit; tokens are. Tokens are drawn from the vendor allowance (AGENTS.md "Before opening a pull request" rule 13), so no money price is estimated. The cold-review cost cannot be sized until the pilot measures the P0 and P1 rate.

## 10. Acceptance commands

- PR 1: `python3 -m unittest discover -s scripts/tests -p 'test_shadow*.py' -v` passes T1 to T40; `python3 -m unittest discover -s scripts/tests -p test_codex_mention_guard.py -v` and `-p test_decision_log.py -v` still pass; `python3 -c "import json;json.load(open('.claude/settings.json'))"` exits 0; `npm run check:docs` warnings disposed under docs/agents/pull-requests.md rule 8. Evidence: the command output in the self-review record.
- PR 2: the same unittest command passes T1 to T47.
- No acceptance step runs a shadow, posts on #717 or spends tokens beyond the cold review.

## 11. Open questions for Hari

- Q1. Which bar decides: Z with which `N_Z`, or N with which `delta`? Recommendation: Z at 59, because a gate is judged by what it lets through, and it fails fast. Bar N is less strict but needs two to sixteen times the findings.
- Q2. Pilot caps: the four values in section 8, or others.
- Q3. Sealing. Recommended (R4, R10): Sonnet-only findings wait for the comparison, so Codex's review stays independent of them. The cost: a real defect only Sonnet saw can reach `main` and wait for the comparison. The alternative releases each shadow output to the spawning session after the gate report, which makes the comparison with Codex meaningless for that pull request.
- Q4. Accept D1, D2 and D3 by name, with the canary and void statuses as their controls.

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract in section 3, a requirement, a test-map value, a cap or the scope.

## 13. Deferred work

- Running `test_shadow*.py` in `.github/workflows/dotnet-verification.yml`. Optional, off the verdict path: the tests run in the acceptance commands of both pull requests. Deferral is permitted because the file is a workflow under AGENTS.md hard safety rule 8 with a committed copy, and the existing guard test is not in that workflow either. Responsible: a later governance pull request if Hari wants it. Blocks no gate.
- The pilot and the full sample. Execution authorized only after both pull requests merge and Hari posts a start decision (3.6). Responsible: the sessions of R1 and R2 for capture; a comparison session Hari starts for R8 to R11. Workload bounds: the caps of that decision; exhaustion `record the gap and continue`. Completion evidence: the `## Shadow comparison` comment. Blocks: any binding change for plan checks or cold reviews.

## 14. Plan-check questions (docs/agents/factory.md "Item lifecycle" step 1)

(a) Steps whose effort scales with a number unknown at planning time: shadow runs (capped by the record caps and the token cap of the start decision); judges (one per eligible record, bounded by the record caps, and by the comparison token cap); the comparison's checking of judge claims (bounded by the issues of judged records). (b) Stricter than its parent: there is no parent plan; against the #717 body, the plan adds the canary, the halting statuses and the thumbs-up on start decisions, because a shadow runs inside sessions that also do real work and a confirmed spend decision is what the body asks for ("no spend without my approval"). (c) Dependencies neither on `main` nor in the pull requests: Claude Code hook input fields and transcript layout (D1 to D3); the format of `## Plan check` comments, cold-review reports and PR self-review records, which the bundle copies as text and the judge interprets; no code parses them, because the record carries the plan, base and revision SHAs as its own lines (R3).

## 15. Size estimate

Estimates, not measurements, 2026-12-04: PR 1 about 1100 changed lines in 10 files (guard about 150, `shadow.py` about 350, tests about 500, agents about 50, docs about 60); PR 2 about 600 lines in 4 files. Size is reported, not enforced.

## 16. Sources

- Claude Code sub-agents page, https://code.claude.com/docs/en/sub-agents, read 2026-12-04 through a web-fetch subagent: "Frontmatter reference" (`model` accepts "a full model ID such as `claude-opus-5-5`"; `tools`; `hooks`: "Lifecycle hooks scoped to this subagent"; `omitClaudeMd`), "Choose a model" (precedence: per-invocation parameter, then the definition's `model`), "Resume subagents" (transcript path, summary-sourced).
- Claude Code hooks page, https://code.claude.com/docs/en/hooks, read 2026-12-04 through the same subagent: "Hook locations" (settings hooks run inside subagents and carry `agent_id` and `agent_type`), "Common input fields" (`agent_type` "Present when the session uses `--agent` or the hook fires inside a subagent"), "Exit code 2" ("a `PreToolUse` hook blocks the tool call"; "The message that comes with the block is your hook's stderr").
- items/697/plan-routing-eval.md at `a76cff2622a242ee667f1d0c11f5c535bd2cff45`, sections 3.4 and 3.7 (counting by message; the replay guard this design follows).
- #697 [evaluation report 7423588687](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7423588687), [handoff 7422717339](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7422717339), [handoff 7423235375](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7423235375) (finding 2, newline separator).
- Kafka, librdkafka, Confluent.Kafka and Azure Event Hubs behaviour: none relied on.
