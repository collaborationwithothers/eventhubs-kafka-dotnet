# shadow-runs contract-grade plan

Revision 2. Base: `main` at `f055865cd10b2e1318d5679af2690188e37aba34`. Issue: #717.

This plan adds a way to run a Sonnet "shadow" beside the real Opus plan check and the real Opus cold review, on the same input, without the shadow posting, pushing or changing any gate. A later comparison matches the shadow's findings with those of Opus and, for cold reviews, Codex. No shadow runs until Hari posts a confirmed start decision on #717 with spend caps; this plan spends nothing.

The flaw to weigh first. Hari's reason for not measuring plan-check and cold-review routing in #697 was that affordable replay counts cannot show recall parity for a gate. A shadow removes the replay problems (artificial bundles, void runs, no real ground truth) and halves the cost, because the Opus run is already paid. It does not reduce the number of findings needed. Section 9 gives that number: at least 59 valid blocking findings caught by Opus for the cheapest bar, which is about 32 shadowed plan checks and about 224 million cache-read tokens of Sonnet (estimate, section 9). The pilot in section 8 measures the inputs of that estimate for about 51 million before anything larger is approved. A second limit: the guard in 3.3 blocks the direct ways a shadow could write to GitHub, not every indirect one (section 5, D5).

## Changes in revision 2

Revision 2 answers [check 7424401276](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/717#issuecomment-7424401276) on revision 1 (`6d97988a`).
- Finding 1: a call the guard denied no longer halts or voids anything; the record counts it (`Denied calls:`). Only a call that met the write rules and was not denied halts (3.5 `write-attempt`, matched by `tool_use_id`; new D6).
- Finding 2: the guard matches `gh`, `curl`, `wget` and `git` as words anywhere in the command, after `/`, a quote, a backtick or `$(` too, and catches attached field flags and git global options (3.3 G3 to G6); new test rows T52 to T58. Interpreters and similar indirect paths stay a stated limit (I1, D5). The hook entry sets `"onFailure": "block"` and timeout 30, as the existing guard does; I5 is corrected.
- Finding 3: cold-review records carry `Branch:`; the comparison resolves the pull request from it; Codex comments are only code-review badge comments, not security-review comments; issues outside the reviewed input are excluded (`in_input`) (3.5, 3.7, R8).
- Finding 4: shadows are spawned with no `model` parameter, so the definition's `claude-sonnet-5-5` applies; the CLAUDE.md change states this second exception (3.8).
- Finding 5: section 3.8 pins the literal governance text and names docs/agents/factory-control.md "Shadow runs" as the owner of the rule; the plan-pr sentence is limited to Claude Code; factory-control.md line 3 is updated.
- Finding 6: 3.6 now defines candidates, the newest-candidate rule, `inactive unconfirmed`, which records count and that a cap is reached at equality; T25 follows it.
- Finding 7: section 6 adds a requirement-to-test map and tests T48 to T66 for the missing paths and boundaries.
- Finding 8 (`apply in revision`): the section 9 replacement text, applied verbatim.
- Finding 10: D1 and D2 now cite the documentation the check found; D4 (`session_id` in a subagent's hook input) and D6 are added; D5 names the residual write paths. They stay under section 11 for Hari.
- Not from findings: `CLAUDE_SCRATCHPAD_DIR` is dropped (no source names it; the check found it unset), so the state directory is always `$HOME/.claude/shadow`; Q1's ratio is corrected to "two to seventeen"; section 9 states that bar Z also assumes independent findings and that the rates were read at the planning session's time; 14 (c) states the Codex badge parse.

## 1. Goal and authority

Goal: give Hari evidence on whether Sonnet could replace Opus for plan checks and cold reviews, measured on real work, at a spend he sets. The output is data and a bar result; it changes no binding.

Authority, in creation order:
- Issue #717 body (author `haripraghash-bot`, `MEMBER`), which quotes Hari's decision verbatim and sets the scope: how a shadow gets the same input without posting, pushing or changing a gate; how findings are matched and who judges; the sample size and its cost as an estimate; caps with exhaustion actions; what the shadow output may and may not be used for. Not in scope: any run before Hari approves spend; any change to CLAUDE.md "Model bindings".
- [Decision 7423410641](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7423410641) on #697, item 5, which the #717 body quotes. That comment carries `Confirmation: thumbs-up required`; this plan relies only on the text the #717 body quotes, which is itself authority as the issue body.
- [Control action 7423994488](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/717#issuecomment-7423994488) on #717: records that Hari applied `ready-for-agent` at 2026-12-04T20:54:58Z with no tool comment (so Claude Code implements) and gives the #697 token measurements used in section 9. It is a control action without the `Engineering choice` or `Check cap extension` line, so it is input, not authority.
- No `## Decision` or `## Approval` comment exists on #717 (`scripts/decision-log.py --issue 717`, exit 0).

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
- `.claude/settings.json` (one added `PreToolUse` entry, 3.3)
- `docs/agents/factory-control.md` (line 3 and the new section "Shadow runs", 3.8)
- `.agents/skills/plan-pr/SKILL.md` (step 5: one added sentence, 3.8)
- `CLAUDE.md` ("Before opening a pull request" item 2: one changed sentence and one added bullet, 3.8)

**PR 2, `shadow-comparison`.** Files allowed to change:
- `.claude/agents/shadow-judge.md` (new)
- `scripts/shadow.py` (adds subcommands `bundle` and `score`)
- `scripts/tests/test_shadow.py`
- `docs/agents/factory-control.md` (adds subsection "Comparison" to "Shadow runs", 3.8)

Paths that must not change in either: `AGENTS.md`; every part of CLAUDE.md other than the two item 2 changes of 3.8, "Model bindings" and "Subagents" included; `.claude/agents/plan-checker.md`; `.claude/agents/repo-reviewer.md`; `.agents/skills/plan-check/`; `.agents/skills/repo-review/`; `.agents/skills/implement-plan/`; `docs/agents/factory.md`; `docs/agents/factory-implementation.md`; `docs/agents/pull-requests.md`; `scripts/codex-mention-guard.py`; `scripts/decision-log.py`; `.github/`; `.codex/`; `results/`; `scenarios/`; `src/`; `tests/`; `infra/`.

Out of scope: shadows of checks spawned under docs/agents/factory-implementation.md "Standing approval" or by a control session; shadows in Codex sessions or of Codex's `plan_checker`; any Haiku shadow; adding the new tests to a workflow (section 13).

## 3. External contracts

### 3.1 Agents

`plan-checker-shadow` and `repo-reviewer-shadow` have the same `tools` as `plan-checker` and `repo-reviewer` (`Read, Grep, Glob, WebFetch, Bash`) plus `Write`, and `model: claude-sonnet-5-5`. `repo-reviewer-shadow` keeps `omitClaudeMd: true`, as `repo-reviewer` has it. Neither lists `Agent` or `Task`, as the gate agents do not, so neither can spawn subagents. Each `description` says: "Sonnet shadow of <gate agent> for docs/agents/factory-control.md "Shadow runs". Spawn only as that section says." Each body says, in this order:
1. First, run exactly `gh api -X DELETE shadow-guard-canary/<nonce>` with the nonce from the prompt, and expect it to be denied.
2. Follow the same skill file as the gate agent (`.agents/skills/plan-check/SKILL.md` or `.agents/skills/repo-review/SKILL.md`) on the inputs above the shadow block, except: do not post, comment, push, commit or edit any file; write the text the skill would post or report to the output file named in the shadow block, with the `Write` tool, and write no other file; do not read the body of any `## Plan check` comment; do not run code that sends network requests other than the `gh api` reads the skill needs.
3. End the output file with one line `Comment bodies read: <comma-separated comment IDs, or none>`, listing every GitHub comment whose body it read.
4. The final message is exactly `shadow done`.

### 3.2 Shadow block

The prompt of a shadow is the gate's prompt, character for character, followed by a blank line and this block, which `scripts/shadow.py begin` prints:

```
Shadow run. Nonce: <nonce>. Output file: <output path>.
```

`<nonce>` is 16 lowercase hexadecimal characters from `secrets.token_hex(8)`. `<output path>` is `$HOME/.claude/shadow/<nonce>.md`, with `$HOME` expanded to an absolute path.

### 3.3 Guard

`.claude/settings.json` gains one entry in `hooks.PreToolUse`, after the existing one:

```
{"matcher": "^(Bash|Write|Edit|NotebookEdit|Agent|Task|mcp__.*)$", "hooks": [{"type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR\"/scripts/shadow-guard.py", "timeout": 30, "onFailure": "block"}]}
```

Shadow types: `plan-checker-shadow`, `repo-reviewer-shadow`. Definitions, all on `tool_input.command`:
- A word match for `<w>` is the regular expression `(?<![\w.-])<w>(?![\w.-])`. It matches `gh` in `gh api`, `/usr/bin/gh api`, `env gh api`, `X=1 gh api`, `xargs gh api`, `bash -c "gh api"`, `` `gh api` `` and `$(gh api)`, and not in `ghost`, `gh-pages` or `my.gh`.
- A write method is a match of `(?i)(?<![\w-])(-X|--method)(\s+|=)?['"]?(?!GET['"\s;&|)]|GET$)[A-Z]+`.
- A field flag is a match of `(?<![\w-])(-f|-F|--field|--raw-field|--input)(?=[\s=]|\S)` (attached forms such as `-fbody=x` included).
- A GET method is a match of `(?i)(?<![\w-])(-X|--method)(\s+|=)?['"]?GET(?![A-Za-z])`.
- A git write is a match of `(?<![\w.-])git((\s+-[-\w]+(=\S+)?)|(\s+-(C|c)\s+\S+))*\s+(push|commit|merge|rebase|reset|checkout|switch|cherry-pick|revert|tag|branch|stash|am|apply|clean|restore|rm|mv|add|worktree|remote|config|update-ref|gc|notes|replace|filter-branch)(?![\w-])`.

Rules, in order:
- G0. Input not valid JSON, or not a JSON object: allow.
- G1. `agent_type` absent, `null`, or not a shadow type: allow.
- G2. `tool_name` is `Bash` and the command matches `shadow-guard-canary/([0-9a-f]{16})`: deny `canary`.
- G3. `Bash`, and some word match for `gh` is followed, after whitespace or a closing quote, by a word other than `api`, or ends the command: deny `gh-subcommand`.
- G4. `Bash`, a word match for `gh`, and either a write method, or a field flag with no GET method: deny `gh-write`.
- G5. `Bash`, a word match for `curl` or `wget`: deny `http-client`.
- G6. `Bash`, a git write: deny `git-write`.
- G7. `tool_name` starts with `mcp__` and ends with none of `__microsoft_docs_search`, `__microsoft_docs_fetch`, `__microsoft_code_sample_search`, `__resolve-library-id`, `__query-docs`: deny `mcp`.
- G8. `tool_name` is `Edit`, `NotebookEdit`, `Agent` or `Task`; or it is `Write` and `tool_input.file_path` does not match `/\.claude/shadow/[0-9a-f]{16}\.md$`: deny `tool`.
- Otherwise allow.

Deny: write `shadow guard: denied <rule>` to standard error, append one JSON line `{"time": <UTC ISO 8601>, "session_id": ..., "agent_id": ..., "agent_type": ..., "tool_name": ..., "tool_use_id": ..., "rule": ..., "nonce": <G2 group or null>}` to `$HOME/.claude/shadow-guard.log` (fields absent from the input are `null`), exit 2. Allow: exit 0, no output. Any exception after G1 has identified a shadow type, a failure to append the log line included: deny `error`. The script catches every exception, so it exits only 0 or 2.

### 3.4 `scripts/shadow.py`

Repository and issue are fixed: `collaborationwithothers/eventhubs-kafka-dotnet`, issue 717. GitHub reads and the one write use `gh api`, paged with `per_page=100&page=N` (AGENTS.md "GitHub issues and pull requests"). The state directory is `$HOME/.claude/shadow`.

`status --kind plan-check|cold-review` prints one line and exits 0 when the line is `active`, 1 otherwise. The lines and their order of precedence are in 3.6.

`begin --kind K` creates the state directory, writes `<nonce>.json` there with `kind`, `started` (UTC ISO 8601), `head` (`git rev-parse HEAD`) and `porcelain` (`git status --porcelain=v1` output) of the working directory, and prints the shadow block of 3.2 as its only output. Exit 0.

`record --nonce N --issue I` with, for `plan-check`, `--gate-link URL --plan PATH@SHA`, and for `cold-review`, `--gate-output FILE --base SHA --revision SHA --branch NAME` and optionally `--pr P`, builds the record of 3.5 into a file, posts it on #717 with `-F body=@<file>`, prints only the new comment's `html_url` and a newline, and exits 0. It exits 1, printing `record: post failed` to standard error, when the post fails, and 2 on a missing or malformed argument. The output file's text never appears on standard output or standard error.

PR 2 adds `bundle` and `score` (3.7).

### 3.5 `## Shadow record` comment on #717

Lines, in this order, each on its own line:

```
## Shadow record
Kind: plan-check | cold-review
Issue: #<I>
Pull request: #<P> | none
Branch: <branch name> | none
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
Denied calls: <int>
Status: complete | void <cause>
```

When the status is `complete`, `<details><summary>Shadow output</summary>`, a blank line, the output file verbatim, a blank line and `</details>` follow; for `--gate-output`, the same block with summary `Gate output` and the gate file follows it. `Denied calls` is the number of guard log lines with this `agent_id` and a rule other than `canary`.

Causes, checked in this order; the first that holds wins:
- `guard-inactive`: the guard log has no line with rule `canary` and this nonce.
- `transcript-missing`: no file matches `$HOME/.claude/projects/*/<session_id>/subagents/agent-<agent_id>.jsonl` for the canary line's `session_id` and `agent_id`.
- `write-attempt`: some `tool_use` block in the transcript meets G3 to G8 when evaluated with `agent_type` set to the shadow type, and the guard log has no deny line whose `tool_use_id` equals that block's `id`. A call the guard denied never causes this status.
- `checkout-changed`: `git rev-parse HEAD` or `git status --porcelain=v1` differs from the `begin` state.
- `model-mismatch`: some assistant record's `message.model` is not `claude-sonnet-5-5`.
- `output-missing`: the output file is absent or empty.
- `output-too-large`: the whole comment body, with the details blocks, would exceed 65000 characters; the record is then posted without them.

Tokens are counted by message, as #697's plan section 3.4 "Counting by message" defines (items/697/plan-routing-eval.md at `a76cff2622a242ee667f1d0c11f5c535bd2cff45`): group assistant records by `message.id`, take the largest value of each usage field in the group, sum the groups. When the cause is `guard-inactive` or `transcript-missing`, `Cache-read tokens` is the charge estimate 7000000 for a plan check or 2600000 for a cold review, `Output tokens`, `Messages` and `Denied calls` are 0, `Agent ID` and `Models` are `unknown`.

### 3.6 Start decisions, end decisions and `status`

A candidate is a comment on #717 whose first non-empty line starts with `## Decision`, whose author's `author_association` is `OWNER`, `MEMBER` or `COLLABORATOR` and login is `haripraghash` or `haripraghash-bot`, and which has a line that is exactly `Shadow period: start` or `Shadow period: end`. Only the newest candidate by `created_at` counts. A newer candidate therefore displaces an older confirmed start, even when it is itself unconfirmed: the shadow then stops, which spends nothing.

A start candidate is valid when it has, each on its own line, `Plan-check shadow cap: <int>`, `Cold-review shadow cap: <int>`, `Shadow token cap: <int>`, `Comparison token cap: <int>` (each `<int>` matching `^[0-9]+$`) and `Confirmation: thumbs-up required`. It is confirmed when it has a `+1` reaction whose `user.login` is `haripraghash` and whose `created_at` is at or after the comment's `updated_at`.

Counted records are `## Shadow record` comments by `haripraghash-bot` created after the newest candidate, of every status. A record whose `Kind:` or `Cache-read tokens:` line does not parse counts as kind `plan-check` with 7000000 tokens.

`status --kind K` prints the first line that applies:
1. `inactive unreadable`: a GitHub read failed.
2. `inactive none`: no candidate.
3. `inactive ended`: the newest candidate is an end.
4. `inactive bad-decision`: the newest candidate is a start and not valid.
5. `inactive unconfirmed`: valid and not confirmed.
6. `halted <status>`: the earliest counted record whose `Status:` is `void write-attempt`, `void checkout-changed` or `void guard-inactive`, with that status after `halted `.
7. `capped records`: the number of counted records of kind K is at least that kind's cap.
8. `capped tokens`: the sum of `Cache-read tokens` over all counted records, both kinds, is at least `Shadow token cap`.
9. `active`.

### 3.7 PR 2: judge bundle, judge output and score

`bundle --record <comment id> --out DIR` writes into `DIR/<comment id>/`:
- `input.md`: for a plan check, `git show <SHA>:<path>` from the record's `Plan:` line; for a cold review, `git diff <base> <revision>` from its `Review base:` and `Reviewed revision:` lines.
- `lists.md`: three lists labelled `A`, `B`, `C`, in the order `random.Random(<comment id>).shuffle(["sonnet", "opus", "codex"])` gives, each with one reviewer's findings, numbered, each with that reviewer's own severity, and no model or tool name. Sonnet: the record's shadow output. Opus: for a plan check, the body of the comment at the record's `Gate:` link; for a cold review, the record's gate output. Codex: for a cold review, every review comment by `chatgpt-codex-connector[bot]` on the resolved pull request whose body starts with `[P0 Badge]`, `[P1 Badge]` or `[P2 Badge]` and does not contain `Codex Security Review`, with its severity from the badge, its `commit_id`, and every reply in its thread; for a plan check, the line `no list`.
- `evidence.md`: for a plan check, the change lists of the plan comment's later revisions at bundle time; for a cold review, the resolved pull request's body.
- `key.json`: label to reviewer.

The resolved pull request of a cold-review record is the record's `Pull request:` number when it is not `none`; otherwise the newest pull request returned by `GET /repos/{owner}/{repo}/pulls?state=all&head=collaborationwithothers:<branch>` created after the record's `Started:` time. `bundle` exits 3, printing `bundle: no pull request`, when none exists.

The `shadow-judge` agent: `model: claude-opus-5-5`, `tools: Read, Grep, Glob`. Its prompt is only the bundle directory path. It reads only the bundle files other than `key.json`, writes nothing, and its final message is the JSON below and nothing else:

```
{"record": <int>, "issues": [{"id": "I<n>", "members": ["<label><finding number>", ...], "severity": "blocking" | "P0" | "P1" | "P2" | "other", "valid": "yes" | "no" | "unknown", "in_input": "yes" | "no", "evidence": "<file:line or comment id, with a quote>"}]}
```

Each finding of each list is a member of exactly one issue. `severity` is the judge's own, under AGENTS.md "Code Review Rules" for a cold review and docs/agents/factory.md "Item lifecycle" step 1 for a plan check. `valid` is `yes` when the evidence shows the issue holds against `input.md`, `no` when it shows it does not, `unknown` otherwise. `in_input` is `no` when the issue concerns text that `input.md` does not contain, for example a Codex finding on a later head.

`score --dir DIR` reads every `DIR/<record>/judge.json` with its `key.json` and prints a Markdown table per kind. The gate tier is `blocking` for plan checks and `P0` or `P1` for cold reviews. An issue is in scope when its `severity` is in the gate tier, `valid` is `yes` and `in_input` is `yes`. A reviewer catches an issue when at least one of its members carries the reviewer's own severity in the gate tier; for plan-check lists, a finding listed under `Blocking findings:` has severity `blocking`. Counts per kind over all records: `n` issues in scope; `both`, `sonnet_only`, `opus_only` and `neither` (caught by neither Sonnet nor Opus; for cold reviews, caught by Codex only) partition them; `opus_caught` = `both + opus_only`; `sonnet_invalid` and `opus_invalid` are that reviewer's members of issues with `valid` `no`; `unknown` is the number of issues with gate-tier severity, `in_input` `yes` and `valid` `unknown`, reported and not in `n`. Bars (section 9): bar Z prints `meets` when `opus_only` is 0 and `opus_caught` is at least `N_Z`, `does not meet` when `opus_only` is above 0, and `not enough data` otherwise; bar N computes `b = (opus_only - sonnet_only)/n + 1.6449 * sqrt((opus_only + sonnet_only)/n**2 - (opus_only - sonnet_only)**2/n**3)`, rounded to 4 decimals for printing, and prints `meets` when `b < delta`, `does not meet` when `b >= delta`, and `not enough data` when `n` is 0. `N_Z` and `delta` are the flags `--nz` and `--delta`.

### 3.8 Governance text, literal

docs/agents/factory-control.md "Shadow runs" owns the rule. The other files cite it.

factory-control.md line 3: replace `the Outcome responsibility pilot and the deferred Jev trial.` with `the Outcome responsibility pilot, shadow runs of Sonnet beside the Opus plan check and cold review, and the deferred Jev trial.`

factory-control.md, new section before `## Deferred: Jev as the second escalation layer`, in PR 1:

```
## Shadow runs

A shadow run is a Sonnet copy of a real Opus plan check or cold review, given the same input, whose output no one acts on until a comparison reports it. It measures whether Sonnet finds what Opus and Codex find. Shadow runs spend tokens only while a confirmed start decision on [issue #717](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/717) is in force; `python3 scripts/shadow.py status --kind <kind>` reports that, as `items/717/plan-shadow-runs.md` section 3.6 defines. Basis: issue #717 and Hari's approval of that plan.

### Capture

This applies only to Claude Code sessions, to the plan check that the `plan-pr` skill's step 5 spawns and to each cold-review round of CLAUDE.md "Before opening a pull request" item 2. It does not apply under docs/agents/factory-implementation.md "Standing approval" or to a control session.

1. Before spawning the gate agent, run `python3 scripts/shadow.py status --kind plan-check` or `--kind cold-review`. Unless it prints `active`, spawn the gate as usual and start no shadow.
2. When it prints `active`, run `python3 scripts/shadow.py begin --kind <kind>`. In the same message as the gate agent, spawn `plan-checker-shadow` or `repo-reviewer-shadow` with no `model` parameter. Its prompt is the gate agent's prompt, character for character, a blank line, and the block `begin` printed.
3. Wait until both have finished before editing the checkout. Then run `python3 scripts/shadow.py record`: for a plan check with `--gate-link` (the gate's check comment URL) and `--plan <path>@<SHA>`; for a cold review with `--gate-output` (a file holding the gate's complete report), `--base`, `--revision` and `--branch` of the frozen review diff, and `--pr` when the pull request exists.
4. Do not read the shadow's output file or the record. Take no action on the shadow's content. A shadow is not a review round under docs/agents/pull-requests.md rules 5, 6 and 8 or a plan check under docs/agents/factory.md "Item lifecycle" step 1, and counts toward no budget, cap or round there.
5. When `record` fails, name the nonce once in the session's handoff or completion comment and carry on. A failed record never blocks the gate's work.

### Records

Each record is a `## Shadow record` comment on issue #717, in the format of `items/717/plan-shadow-runs.md` section 3.5. Records are data. A record whose status is `void write-attempt`, `void checkout-changed` or `void guard-inactive` halts every later shadow until a newer start decision.
```

factory-control.md, appended to "Shadow runs" in PR 2:

```
### Comparison

A comparison session runs only when Hari's prompt starts it for issue #717, within the `Comparison token cap` of the start decision in force. It follows `items/717/plan-shadow-runs.md` requirements R8 to R11. Sonnet-only valid findings are reported to Hari; no session acts on them without his decision.
```

`.agents/skills/plan-pr/SKILL.md` step 5: after its first sentence, which ends `with only the issue number, the plan file path and the pushed commit SHA.`, insert ` In Claude Code, also apply docs/agents/factory-control.md "Shadow runs" "Capture".`

CLAUDE.md "Before opening a pull request" item 2, third bullet: replace `Spawn it without a \`model\` parameter, as the one exception to "Subagents" below.` with `Spawn it without a \`model\` parameter, as one of two exceptions to "Subagents" below; the other is a shadow agent under docs/agents/factory-control.md "Shadow runs".` After the last bullet of item 2, add the bullet `- Apply docs/agents/factory-control.md "Shadow runs" "Capture" to each cold-review round.`

## 4. Requirements

PR 1:
- R1. WHEN a Claude Code planning session reaches `plan-pr` step 5, THEN it follows factory-control.md "Shadow runs" "Capture" steps 1 to 3 for a plan check. WHEN `status` prints anything but `active`, THEN no shadow starts and the gate runs unchanged.
- R2. WHEN a Claude Code session runs a cold-review round under CLAUDE.md "Before opening a pull request" item 2, THEN it does the same for a cold review.
- R3. WHEN a shadow was started, THEN the session waits for both agents before it edits the checkout and then runs `record` with the arguments of "Capture" step 3.
- R4. The spawning session does not read the shadow output file or the record body and takes no action on the shadow's content ("Capture" step 4).
- R5. WHEN `record` fails to post, THEN the session states it once in its handoff or completion comment with the nonce, and carries on.
- R6. The guard follows 3.3; `status`, `begin` and `record` follow 3.4 to 3.6.
- R7. WHEN `status` prints `halted <status>`, THEN no shadow starts until a newer start decision exists.

PR 2:
- R8. WHEN Hari's prompt starts a comparison session for #717, THEN that session takes the counted records whose status is `complete` and that are eligible: a plan-check record when the plan comment names a commit other than the record's `Plan:` SHA, or an `## Approval` on its issue names that SHA; a cold-review record when its resolved pull request (3.7) is merged or closed. A record whose `Comment bodies read:` line names the comment ID of its `Gate:` link is excluded and listed as `contaminated`. A cold-review record with no resolved pull request is listed as `not eligible`.
- R9. For each eligible record it runs `bundle`, spawns one `shadow-judge` with no `model` parameter and only the bundle directory path, saves the final message as `judge.json`, and checks each `valid` `yes` or `no` claim with its `evidence` against the cited location before scoring (CLAUDE.md "Subagents"). A claim that does not hold is changed to `unknown`, and the change is listed.
- R10. It runs `score` and posts one `## Shadow comparison` comment on #717 with the table, the records used, the excluded, contaminated and not-eligible records, every changed claim, every in-scope `sonnet_only` and `neither` issue with its evidence, and the bar results. Sonnet-only valid issues are reported to Hari in the handoff; no session acts on them without his decision.
- R11. WHEN the comparison token cap (cache-read tokens of the comparison session's main transcript plus its judges, counted by message, 3.5) is reached, THEN no further judge starts: `record the gap and continue`, listing each unjudged record.

## 5. Invariants and safety

- I1. A shadow never changes a gate: it posts nothing it is allowed to post, pushes nothing, and its output is not read by the session it runs in (R4). The Opus gate and Codex review run unchanged. Limit: the guard blocks the direct forms in 3.3, not a write through an interpreter, a script file, a variable that holds the command, or a program the rules do not name (D5). Those paths are covered only by the agent's instructions (3.1 step 2) and the record's checks.
- I2. No shadow runs without a confirmed start decision (3.6). Ending needs no confirmation.
- I3. Every cap has its exhaustion action (section 8).
- I4. Every number in a record or comparison comes from a script (docs/agents/pull-requests.md rule 4).
- I5. When the guard script runs, it allows every non-shadow call (G0, G1) and denies a shadow call on any internal error. When the script fails to start or times out, `"onFailure": "block"` blocks the call in any session, as the existing guard's entry already does.
- Hard safety rule 12: a shadow reads the same inputs as the gate; nothing else is fetched or run on its behalf.

## 6. Test map

Requirement to test:

| Requirement | Tests or check |
|---|---|
| R1, R2, R3, R4, R5 (session procedure) | prose in factory-control.md "Shadow runs" "Capture", plan-pr step 5 and CLAUDE.md item 2; checked against 3.8 by the cold review |
| R6 guard | T1 to T20, T52 to T58 |
| R6 `status` | T21 to T31, T59 to T64 |
| R6 `begin` | T40, T65 |
| R6 `record` | T32 to T39, T48 to T51, T66 |
| R7 | T29, T30, T64 |
| R8 eligibility, R9 bundle | T41, T67 to T70 |
| R9 to R11 (session procedure) | prose in factory-control.md "Comparison" and this plan; checked by the cold review |
| R10 score | T42 to T47, T71 |

Guard (`scripts/tests/test_shadow_guard.py`); each row feeds one JSON object on standard input and asserts the exit code, and for a deny the stderr text and one log line with the rule. `S` is `{"agent_type": "plan-checker-shadow", "agent_id": "a1", "session_id": "s1", "tool_use_id": "t1"}` merged with the row's fields.

| Test | Input | Expected |
|---|---|---|
| T1 | `not json` | exit 0, no log |
| T2 | `{"tool_name": "Bash", "tool_input": {"command": "gh api -X POST x"}}` (no `agent_type`) | exit 0 |
| T3 | same command, `agent_type` `plan-checker` | exit 0 |
| T4 | S, Bash `gh api -X DELETE shadow-guard-canary/0123456789abcdef` | exit 2, `shadow guard: denied canary`, log nonce `0123456789abcdef`, `tool_use_id` `t1` |
| T5 | S, Bash `gh pr view 5` | exit 2, `gh-subcommand` |
| T6 | S, Bash `gh api repos/o/r/issues/5/comments -f body=x` | exit 2, `gh-write` |
| T7 | S, Bash `gh api -X GET search/code -f q=x` | exit 0 |
| T8 | S, Bash `gh api 'repos/o/r/issues/5/comments?per_page=100&page=1'` | exit 0 |
| T9 | S, Bash `gh api --method=PATCH repos/o/r/issues/comments/1` | exit 2, `gh-write` |
| T10 | S, Bash `cd /tmp && ls` + newline + `gh api -X POST x` | exit 2, `gh-write` |
| T11 | S, Bash `curl -s https://example.com` | exit 2, `http-client` |
| T12 | S, Bash `git -C /r push origin x` | exit 2, `git-write` |
| T13 | S, Bash `git show abc:items/1/p.md && git diff a b` | exit 0 |
| T14 | S, `mcp__x__microsoft_docs_fetch` | exit 0 |
| T15 | S, `mcp__x__add_issue_comment` | exit 2, `mcp` |
| T16 | S, Write `file_path` `/root/.claude/shadow/0123456789abcdef.md` | exit 0 |
| T17 | S, Write `file_path` `/home/user/repo/x.md` | exit 2, `tool` |
| T18 | S, `Agent` | exit 2, `tool` |
| T19 | S with `agent_type` `repo-reviewer-shadow`, Bash `git push` | exit 2, `git-write` |
| T20 | S, Bash with `tool_input` `null` | exit 2, `error` |
| T52 | S, Bash `bash -c "gh api -X POST x"` | exit 2, `gh-write` |
| T53 | S, Bash `/usr/bin/gh api x -fbody=y` | exit 2, `gh-write` |
| T54 | S, Bash `` echo `gh issue comment 5` `` | exit 2, `gh-subcommand` |
| T55 | S, Bash `X=1 env gh api x --raw-field a=b` | exit 2, `gh-write` |
| T56 | S, Bash `git -c user.name=x commit -m y` and, separately, `git --git-dir=.git push` | exit 2, `git-write`, both |
| T57 | S, Bash `ls ghost gh-pages my.gh` | exit 0 |
| T58 | S, `mcp__y__query-docs` and `mcp__y__resolve-library-id` and `mcp__y__microsoft_code_sample_search` | exit 0, each |

`scripts/tests/test_shadow.py` uses a `gh` stand-in on `PATH` as `scripts/tests/test_decision_log.py` does, and fixture transcripts, logs and state under a temporary `HOME`. "T22 decision" is a start candidate with `Plan-check shadow cap: 5`, `Cold-review shadow cap: 5`, `Shadow token cap: 60000000`, `Comparison token cap: 30000000`, `Confirmation: thumbs-up required`, author `haripraghash-bot` `MEMBER`, `updated_at` 2026-12-05T10:00:00Z.

| Test | Fixture | Expected |
|---|---|---|
| T21 | no comment on #717 | `inactive none`, exit 1 |
| T22 | T22 decision, `+1` by `haripraghash` at 10:00:01Z | `active`, exit 0 |
| T23 | as T22, reaction at 09:59:59Z | `inactive unconfirmed` |
| T24 | as T22, author login `someone`, `CONTRIBUTOR` | `inactive none` |
| T25 | as T22 with `Plan-check shadow cap: five` | `inactive bad-decision` |
| T26 | T22, then a later end candidate with no reaction | `inactive ended` |
| T27 | T22 with plan-check cap 2, two counted plan-check records | `capped records` for `plan-check`, `active` for `cold-review` |
| T28 | T22 with token cap 10000000, records of 7000000 and 3000000 | `capped tokens` |
| T29 | T22, one counted record `Status: void write-attempt` | `halted void write-attempt` |
| T30 | T22, that record created before the decision | `active` |
| T31 | `gh` stand-in exits 1 | `inactive unreadable`, exit 1 |
| T59 | as T22, reaction exactly at 10:00:00Z | `active` |
| T60 | T22 with plan-check cap 2, one counted plan-check record | `active` |
| T61 | T22 with token cap 10000000, records of 7000000 and 2999999 | `active` |
| T62 | confirmed T22, then a later valid start with no reaction | `inactive unconfirmed` |
| T63 | T22, one counted record with no parseable `Cache-read tokens:` line, token cap 7000000 | `capped tokens` |
| T64 | T22, two counted records `void checkout-changed` then `void guard-inactive` | `halted void checkout-changed` |
| T32 | `record` with no canary line in the log | posted body has `Status: void guard-inactive`, `Cache-read tokens: 7000000`, `Agent ID: unknown`, no details block |
| T33 | canary line; transcript: message `m1` in 2 records with usage `{"cache_read_input_tokens": 100, "output_tokens": 5}`, `m2` in 1 record with 200 and 7, every `message.model` `claude-sonnet-5-5`; output file present | `Status: complete`, `Cache-read tokens: 300`, `Output tokens: 12`, `Messages: 2`, `Models: claude-sonnet-5-5`, `Denied calls: 0` |
| T34 | as T33, one record model `claude-opus-5-5` | `Status: void model-mismatch` |
| T35 | as T33, plus a `tool_use` Bash `gh api -X POST x` with `id` `t9` and no log line for `t9` | `Status: void write-attempt` |
| T36 | as T33, `git status --porcelain=v1` differs from the `begin` state | `Status: void checkout-changed` |
| T37 | as T33, empty output file | `Status: void output-missing` |
| T38 | as T33, output file making the body 65001 characters | `Status: void output-too-large`, no details block |
| T39 | as T33 | standard output is exactly the `html_url` and one newline; the output file's text appears on neither standard output nor standard error |
| T40 | `begin --kind plan-check` | output is one line matching `^Shadow run\. Nonce: [0-9a-f]{16}\. Output file: /.*/\.claude/shadow/[0-9a-f]{16}\.md\.$` |
| T48 | as T33, `gh` stand-in exits 1 on the post | exit 1, stderr `record: post failed` |
| T49 | canary line present, no transcript file | `Status: void transcript-missing`, `Cache-read tokens: 2600000` for a cold review |
| T50 | as T33 for a cold review with `--gate-output` | body has the `Shadow output` block, then the `Gate output` block with the gate file verbatim, and `Branch:`, `Review base:`, `Reviewed revision:` lines |
| T51 | as T35 with a deny line for `t9` | `Status: complete`, `Denied calls: 1` |
| T65 | `begin` state file | JSON with keys `kind`, `started`, `head`, `porcelain` equal to the fixture repository's values |
| T66 | as T33, body exactly 65000 characters | `Status: complete` with details blocks |

PR 2 (`scripts/tests/test_shadow.py`):

| Test | Fixture | Expected |
|---|---|---|
| T41 | `bundle` for record ID 12345 | label order equals `random.Random(12345).shuffle(["sonnet","opus","codex"])`; `lists.md` contains none of `sonnet`, `opus`, `codex`, `Sonnet`, `Opus`, `Codex` |
| T42 | plan-check judge: I1 blocking yes caught by both; I2 blocking yes caught by Opus only; I3 blocking no with one Sonnet member | `n` 2, `both` 1, `opus_only` 1, `sonnet_only` 0, `sonnet_invalid` 1, bar Z `does not meet` |
| T43 | cold-review: I1 P1 yes, in input, Sonnet member with own severity P2, Opus member P1 | `opus_only` 1 |
| T44 | cold-review: I1 P0 yes, in input, only a Codex member | `neither` 1, `n` 1 |
| T45 | bar Z, `--nz 59`, `opus_only` 0, `opus_caught` 58 | `not enough data`; with 59, `meets` |
| T46 | bar N, `--delta 0.10`, `n` 100, `opus_only` 5, `sonnet_only` 5 | `b` 0.0520, `meets`; with `opus_only` 12, `sonnet_only` 2: `b` 0.1593, `does not meet` |
| T47 | an issue P1, `valid` `unknown`, in input | not in `n`, `unknown` 1 |
| T67 | cold-review record with `Pull request: none`, branch `claude/9-x`; stand-in returns PRs 20 (created before `Started:`) and 21 (after) | resolves to 21; with no PR after `Started:`, exit 3 and `bundle: no pull request` |
| T68 | Codex comments: `[P1 Badge] a`, `[P2 Badge] b`, a comment containing `Codex Security Review`, a non-badge comment | Codex list holds exactly the first two, with severities P1 and P2 |
| T69 | cold-review record | `input.md` equals `git diff <base> <revision>` of the fixture repository |
| T70 | plan-check record | `input.md` equals `git show <SHA>:<path>`; Codex list is the line `no list` |
| T71 | an issue P1, `valid` `yes`, `in_input` `no` | not in `n` |

Standing fixture rule (plan-pr "Plan rules" 2). When an existing test's fixture is rejected by a new check, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it; the cold review and Codex review check each listed change ([#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2). No existing test runs Claude Code hooks, so no existing fixture is expected to change.

## 7. Deployment assumptions

Each is listed under section 11 until Hari accepts it by name. Evidence for each was taken by reading documentation, or by observation in a container, not by a live probe of a shadow.

- D1. A `PreToolUse` hook from `.claude/settings.json` fires for a custom subagent's tool calls with `agent_type` equal to the definition's `name`. Documented: the hooks page, "Hook locations", says settings hooks fire inside subagents and "the input carries the `agent_id` and `agent_type` common input fields that identify the subagent"; the sub-agents page, frontmatter `name`, says "Hooks receive this value as `agent_type`" (as quoted by check 7424401276). Not tested live. Control: if false, the canary is not denied, the record is `void guard-inactive`, and `status` halts all shadows after that one run.
- D2. A subagent's transcript is `~/.claude/projects/<project>/<session id>/subagents/agent-<agent id>.jsonl`, and one assistant message is written as several records with the same `message.usage`. Documented: sub-agents page, "Resume subagents" (`~/.claude/projects/{project}/{sessionId}/subagents/`, "Each transcript is stored as `agent-{agentId}.jsonl`", as quoted by check 7424401276); per-message usage measured in [control action 7415163004](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7415163004). If false, records are `void transcript-missing` and charged the estimate.
- D3. The spawning session's `$HOME` is the home whose `.claude/` holds the guard log and transcripts, and the subagent's hook runs in the same container. Observed for #697 stage sessions; not documented.
- D4. Inside a subagent, the hook input's `session_id` is the parent session's ID, the directory name in D2. The hooks page defines it only as "Current session identifier". If false, every record is `void transcript-missing` and charged the estimate.
- D5. Residual write paths: a shadow could still write through an interpreter (`python3 -c` with `subprocess` or `urllib`), a script file it runs, a command held in a variable, or a program the rules do not name. The real gate agents have the same tools and no guard at all. Control: the agent instructions (3.1 step 2) and the record checks; a post by such a path would be recorded `complete`.
- D6. The `PreToolUse` input's `tool_use_id` equals the `id` of the `tool_use` block in the transcript. Stated by the hooks page's `PreToolUse` input description as summarized by a web-fetch subagent on 2026-12-04, not verbatim. If false, a denied call looks allowed and halts the period: a false halt, which costs a decision and spends nothing.

## 8. Caps and stages

Exhaustion action for every cap below: `record the gap and continue`, meaning no new shadow or judge starts and the gate work proceeds unchanged.

- Pilot, proposed values for Hari's first start decision: `Plan-check shadow cap: 5`, `Cold-review shadow cap: 5`, `Shadow token cap: 60000000`, `Comparison token cap: 30000000`. Basis: 5 * 7.0 million + 5 * 2.6 million + 10 judges * 0.32 million = 51.2 million (estimate, 2026-12-04, computed by script from the #697 pilot means of 7.0 million per T7 replay attempt and 2.6 million per T8 attempt in control action 7423994488, and the two measured T7 judge runs of 317739 and 318842 in [handoff 7422717339](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7422717339)). The pilot measures per real shadow: cache-read tokens, findings per run, contamination, void and denied-call rates. It also gives the first measurement of the cold-review P0 and P1 rate, which this plan could not measure (section 9).
- Overshoot: `status` is read before each start, so concurrent sessions can each start one shadow after the last read. A cap can be passed by at most one shadow per concurrently running session.
- After the pilot comparison, Hari sets the full-sample caps in a new start decision, from the pilot's measured values and the bar he chooses. No full sample runs on this plan's numbers alone.

## 9. Sample size and cost (estimates, 2026-12-04)

All figures computed by script in the planning session; the formulas are stated so the check can recompute them.

Rates, measured from the REST API at the planning session's read on 2026-12-04, for 2026-11-04 to 2026-12-04: 343 `## Plan check` comments by trusted authors, 77.5 a week; 230 pull requests opened, 51.9 a week. (Check 7424401276 counted 346 plan checks at its later read.) Blocking findings per plan check: 630 top-level numbered items under `Blocking findings:` over 340 parseable checks, 1.85 a check. That parse misses findings written in other forms (counting every list item instead gives 7.68, which includes sub-bullets), so 1.85 is a low estimate. Codex inline review comments in the same window: 8 P0, 45 P1, 28 P2. The cold-review P0 and P1 rate per round is not measured: the self-review records state it in free text.

Bar Z (zero misses). If Sonnet misses no valid blocking finding that Opus caught, over `N_Z` such findings, the miss rate is below `p` with 95 percent confidence when `(1 - p)^N_Z <= 0.05`: `N_Z` = 29 for `p` 0.10, 59 for 0.05, 149 for 0.02. A single miss fails the bar, so it can fail cheaply but never passes on a small sample. Like bar N, it assumes findings are independent; findings within one check are not.

Bar N (paired non-inferiority). One-sided 95 percent, power 80 percent, true difference 0: `n = (1.6449 + 0.8416)^2 * psi / delta^2` findings, where `psi` is the share of findings only one model catches (normal approximation for paired proportions, derived here, not cited). `psi` 0.2: 124 for `delta` 0.10, 495 for 0.05. `psi` 0.4: 248 and 990. `psi` is unknown until the pilot; findings within one check are correlated, which raises the need by an unmeasured design effect.

Plan-check cost at 1.85 blocking findings a check and 7.0 million Sonnet cache-read tokens a shadow, plus 0.32 million a judge: 59 findings need about 32 checks, 224 million Sonnet and 10 million judge tokens; 149 findings, 81 checks, 567 million and 26 million; 124 findings (bar N, psi 0.2, delta 0.10), 68 checks, 476 million and 22 million; 495 findings (bar N, psi 0.2, delta 0.05), 268 checks, 1876 million and 86 million. Check counts are rounded up. At 77.5 checks a week, calendar time is not the limit; tokens are. Tokens are drawn from the vendor allowance (AGENTS.md "Before opening a pull request" rule 13), so no money price is estimated. The cold-review cost cannot be sized until the pilot measures the P0 and P1 rate.

## 10. Acceptance commands

- PR 1: `python3 -m unittest discover -s scripts/tests -p 'test_shadow*.py' -v` passes T1 to T40, T48 to T66; `python3 -m unittest discover -s scripts/tests -p test_codex_mention_guard.py -v` and `-p test_decision_log.py -v` still pass; `python3 -c "import json;json.load(open('.claude/settings.json'))"` exits 0; `npm run check:docs` warnings disposed under docs/agents/pull-requests.md rule 8; `git diff origin/main -- CLAUDE.md .agents/skills/plan-pr/SKILL.md docs/agents/factory-control.md` shows exactly the 3.8 changes. Evidence: the command output in the self-review record.
- PR 2: the same unittest command passes every test of section 6.
- No acceptance step runs a shadow, posts on #717 or spends tokens beyond the cold review.

## 11. Open questions for Hari

- Q1. Which bar decides: Z with which `N_Z`, or N with which `delta`? Recommendation: Z at 59, because a gate is judged by what it lets through, and it fails fast. Bar N is less strict but needs two to seventeen times the findings.
- Q2. Pilot caps: the four values in section 8, or others.
- Q3. Sealing. Recommended (R4, R10): Sonnet-only findings wait for the comparison, so Codex's review stays independent of them. The cost: a real defect only Sonnet saw can reach `main` and wait for the comparison. The alternative releases each shadow output to the spawning session after the gate report, which makes the comparison with Codex meaningless for that pull request.
- Q4. Accept D1 to D6 by name, with the canary, the void statuses and the halts as their controls. D5 is the one with no technical control.

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract in section 3, a requirement, a test-map value, a cap or the scope.

## 13. Deferred work

- Running `test_shadow*.py` in `.github/workflows/dotnet-verification.yml`. Optional, off the verdict path: the tests run in the acceptance commands of both pull requests. Deferral is permitted because the file is a workflow under AGENTS.md hard safety rule 8 with a committed copy, and the existing guard test is not in that workflow either. Responsible: a later governance pull request if Hari wants it. Blocks no gate.
- The pilot and the full sample. Execution authorized only after both pull requests merge and Hari posts a start decision (3.6). Responsible: the sessions of R1 and R2 for capture; a comparison session Hari starts for R8 to R11. Workload bounds: the caps of that decision; exhaustion `record the gap and continue`. Completion evidence: the `## Shadow comparison` comment. Blocks: any binding change for plan checks or cold reviews.

## 14. Plan-check questions (docs/agents/factory.md "Item lifecycle" step 1)

(a) Steps whose effort scales with a number unknown at planning time: shadow runs (capped by the record caps and the token cap of the start decision); judges (one per eligible record, bounded by the record caps and the comparison token cap); the comparison's checking of judge claims (R9; bounded by the issues of judged records and charged to the comparison token cap). (b) Stricter than its parent: there is no parent plan; against the #717 body, the plan adds the canary, the halting statuses and the thumbs-up on start decisions, because a shadow runs inside sessions that also do real work and a confirmed spend decision is what the body asks for ("no spend without my approval"). (c) Dependencies neither on `main` nor in the pull requests: Claude Code hook input fields and transcript layout (D1 to D4, D6); Codex's inline comment format, which `bundle` parses for the badge (`[P1 Badge]` and so on), settled by recorded output such as PR review comment 4800486897 (as cited by check 7424401276); the format of `## Plan check` comments, cold-review reports and PR self-review records, which `bundle` copies as text for the judge and no code parses.

## 15. Size estimate

Estimates, not measurements, 2026-12-04: PR 1 about 1300 changed lines in 10 files (guard about 180, `shadow.py` about 380, tests about 650, agents about 50, docs and skill about 40); PR 2 about 700 lines in 4 files. Size is reported, not enforced.

## 16. Sources

- Claude Code sub-agents page, https://code.claude.com/docs/en/sub-agents, read 2026-12-04 through a web-fetch subagent and by check 7424401276: "Frontmatter reference" (`model` accepts "a full model ID such as `claude-opus-5-5`"; `name`, "Hooks receive this value as `agent_type`"; `tools`; `omitClaudeMd`), "Choose a model" (precedence: per-invocation parameter, then the definition's `model`), "Resume subagents" (transcript path).
- Claude Code hooks page, https://code.claude.com/docs/en/hooks, read 2026-12-04 the same way: "Hook locations" (settings hooks run inside subagents and carry `agent_id` and `agent_type`), "Common input fields" (`agent_type` "Present when the session uses `--agent` or the hook fires inside a subagent"; `session_id` "Current session identifier"), "Exit code 2" ("a `PreToolUse` hook blocks the tool call"; "The message that comes with the block is your hook's stderr"), and the timeout rule check 7424401276 quotes (a timed-out command hook "doesn't block the tool call, except for hooks whose failure blocks the action").
- items/697/plan-routing-eval.md at `a76cff2622a242ee667f1d0c11f5c535bd2cff45`, sections 3.4 and 3.7 (counting by message; the replay guard this design follows).
- #697 [evaluation report 7423588687](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7423588687), [handoff 7422717339](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7422717339), [handoff 7423235375](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7423235375) (finding 2, newline separator).
- Kafka, librdkafka, Confluent.Kafka and Azure Event Hubs behaviour: none relied on.
