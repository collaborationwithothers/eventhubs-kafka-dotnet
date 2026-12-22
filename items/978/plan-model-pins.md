# Issue 978: model-pins contract-grade plan

This plan moves the factory's Opus pins to `claude-opus-5-6` and its Sonnet pins to `claude-sonnet-5-6`, and leaves the Haiku pin at `claude-haiku-5-5`, in one pull request. The prompt audit and the pull request for the prompt changes Hari accepts come after it, and are listed under "Deferred work". Two points are open for Hari: whether to run a before-and-after quality comparison, and whether to accept the risk that a session outside the one tested before merge runs on another model than its pin.

Revision: r2
Base commit: `fd1084d1623f31835d7d8e13dc4f641b7911d38f` (`main`, 2026-12-22)
Plan branch: `claude/978-plan`
Pull request name: model-pins (one pull request; no split under docs/agents/factory.md "Item lifecycle" step 3 "Split by scope")
Planning model: `claude-opus-5-5` (CLAUDE.md "Model bindings", Plan drafting row, on the base commit)

## Goal and authority

Authorities, in creation order (catch-up by `scripts/issue-context.py catchup --issue 978 --role planning`, exit 0, 2026-12-22):

1. Issue body, updated 2026-12-22T14:57:01Z by `haripraghash-bot`. It has neither an `Outcome` nor an `Acceptance criteria` heading, so the whole body is context (docs/agents/factory.md "Item lifecycle" step 3 "Authority").
2. [Decision 7955395934](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/978#issuecomment-7955395934), `haripraghash-bot`, 2026-12-22T14:48:57Z. It records Hari's choice of Option B, per family, given in the control session chat. No `Confirmation: thumbs-up required` line; none is required, because it authorizes no `parchwell-scenarios` run.
3. Item approval: `ready-for-agent` applied by `haripraghash` at 2026-12-22T14:54:32Z (event 40283731046). Tool: Claude Code, [comment 7955588470](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/978#issuecomment-7955588470).
4. [Control action 7955677091](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/978#issuecomment-7955677091) (continuation, not authority): started this planning session and states the plan is reserved to Hari under docs/agents/factory-control.md "Plan approval", reserved item 2.

Outcome read from the issue:

1. The Opus rows and pins move to `claude-opus-5-6`, the Sonnet rows move to `claude-sonnet-5-6`, and the Haiku row stays `claude-haiku-5-5`, in one pull request that also records the amendment and the cited docs pages in `docs/agents/history.md`. The files are those decision 7955395934 names.
2. Before changing any pin, the implementing session reads the live Anthropic model pages and cites them for both new identifiers (decision 7955395934), and checks against the live docs the points the issue body lists: the Opus 5.6 data retention requirement, default effort `medium` with thinking always on, and fast mode for Opus 5.6 (issue body "Model ID check").
3. After that pull request, a prompt audit of the in-scope files is posted on the issue as a report (file and line, pattern, why dated, confidence, proposed diff), using the `prompt-audit` procedure of the `claude-api` skill.
4. Then a separate pull request makes the audit changes Hari accepts. Model swap and prompt changes never share a pull request (issue body "Delivery"; decision 7955395934 keeps that order).
5. Hari merges both pull requests (Hari-only paths, docs/agents/merge-procedure.md "Merge rule").

This plan pins item 1 and item 2 as the model-pins pull request. Items 3 to 5 are "Deferred work" D1 and D2, because their content depends on the audit's findings and on Hari's acceptance of them, which do not exist yet.

## Scope

Files allowed to change in the model-pins pull request:

- `CLAUDE.md`
- `.claude/agents/plan-checker.md`
- `.claude/agents/repo-reviewer.md`
- `docs/agents/claude-operations.md`
- `docs/agents/history.md`

Paths that must not change:

- `AGENTS.md`, every file under `.agents/skills/` and `.claude/skills/`, `skills-lock.json`.
- `.codex/` (its `plan-checker.toml` line 7 sets a Codex model, outside this issue).
- `.claude/agents/factory-learner.md` (no `model` line; inherits the caller's model).
- `docs/operations/factory-braintrust.md` (line 114 uses the `haiku` alias, not a pinned ID).
- Everything under `scripts/`, including `scripts/tests/test_session_usage.py`. Its `claude-opus-5-5` and `claude-haiku-5-5` strings (lines 475, 616, 705, 1760, 1832, 1871, 2712) are fixture data. `git grep -n -i -E "opus|sonnet|haiku" origin/main -- scripts ':!scripts/tests'` at the base commit returns no line, so no script matches on a model ID and the fixtures need no change. Decision 7955395934 does not name them.
- `items/` (historical records), `.github/workflows/`, `results/`, `scenarios/`.
- Every other line of the five allowed files.

## External contracts

The pull request pins these exact strings, which Claude Code reads.

| File | Line on base | Text on base (role or context) | Identifier before | Identifier after |
|---|---|---|---|---|
| `.claude/agents/plan-checker.md` | 5 | frontmatter `model:` | `claude-opus-5-5` | `claude-opus-5-6` |
| `.claude/agents/repo-reviewer.md` | 5 | frontmatter `model:` | `claude-opus-5-5` | `claude-opus-5-6` |
| `CLAUDE.md` | 13 | row "Plan drafting" | `claude-opus-5-5` | `claude-opus-5-6` |
| `CLAUDE.md` | 14 | row "Implementation" | `claude-sonnet-5-5` | `claude-sonnet-5-6` |
| `CLAUDE.md` | 15 | row "Self-review against docs/engineering/ before opening a pull request" | `claude-opus-5-5` | `claude-opus-5-6` |
| `CLAUDE.md` | 16 | row "Control session" | `claude-opus-5-5` | `claude-opus-5-6` |
| `CLAUDE.md` | 17 | row "Code-location work (definition below)" | `claude-sonnet-5-5` | `claude-sonnet-5-6` |
| `CLAUDE.md` | 18 | row "Tool-verified mechanical work (task list below)" | `claude-haiku-5-5` | unchanged |
| `CLAUDE.md` | 22 | "The Control session row is ..." | `claude-opus-5-5` (first identifier) | `claude-opus-5-6`; the `claude-haiku-5-5` later in the line is unchanged |
| `CLAUDE.md` | 24 | "... writing control records stay on ..." | `claude-opus-5-5` | `claude-opus-5-6` |
| `CLAUDE.md` | 34 | "Pin exact identifiers (...)" | `claude-opus-5-5`, `claude-sonnet-5-5` | `claude-opus-5-6`, `claude-sonnet-5-6`; `claude-haiku-5-5` unchanged |
| `docs/agents/claude-operations.md` | 16 | "so its ... definition pin applies" | `claude-opus-5-5` | `claude-opus-5-6` |

Only the identifier changes on each line; every other character of the line stays.

Each replacement swaps `5-5` for `5-6` inside an identifier, so the byte size of each of the first four files is unchanged: `CLAUDE.md` 5470, `.claude/agents/plan-checker.md` 1047, `.claude/agents/repo-reviewer.md` 806, `docs/agents/claude-operations.md` 4205 (`wc -c` at the base commit).

## Requirements

R1. WHEN the implementing session starts, THEN before editing any file it reads https://platform.claude.com/docs/en/models/opus-5-6/overview, https://platform.claude.com/docs/en/models/sonnet-5-6/overview and https://code.claude.com/docs/en/model-config ("Model aliases" and "Fallback models"), and records in the PR description, for each: the URL, the read date, and quotes of: each model ID and its status; the Opus 5.6 data retention requirement; each model's default effort and thinking mode; the Claude Code version requirement; and what the page says of fast mode for Opus 5.6. It also records the output of `git grep -n -i -E "fast mode|fastMode|effort" HEAD -- AGENTS.md CLAUDE.md docs/agents .claude`. Disposition, fixed by this plan: data retention is tested by R5; default effort, always-on thinking and fast mode change no pin, because no factory file sets an effort level or fast mode (the same grep at the base commit returns only AGENTS.md line 83, which asks PR descriptions to record effort, and no fast-mode line); any prompt consequence of them is an input to the audit D1, not to this pull request.

R2. WHEN either model page does not list its ID (`claude-opus-5-6` or `claude-sonnet-5-6`) with status `Active`, THEN the session changes no file and hands off under AGENTS.md GOVERNANCE "Handoffs" with the page text it read.

R3. WHEN R1 passes, THEN every "After" cell of "External contracts" is applied exactly, and no other line of `CLAUDE.md`, the two agent files or `docs/agents/claude-operations.md` changes.

R4. WHEN the edits are made, THEN `docs/agents/history.md` section "CLAUDE.md amendment and tool-metadata history", first bullet ("Model bindings status and amendments"), gains the amendment in the same form as its earlier entries: issue #978, the Opus rows and pins to `claude-opus-5-6`, the Sonnet rows to `claude-sonnet-5-6`, the Haiku row unchanged, citing [decision 7955395934](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/978#issuecomment-7955395934), and stating Hari's merge records approval. A new bullet in the same section names the three pages of R1 with their read date and what each showed, including the model-config note that Opus 5.6 and Sonnet 5.6 need Claude Code v2.1.354 or later. Wording is the implementer's; it names no number not in a cited source (AGENTS.md hard safety rule 11).

R5. WHEN the PR's cold review runs under docs/agents/claude-operations.md "Before opening a pull request" item 1, THEN the `repo-reviewer` subagent is spawned from the PR branch's working tree without a `model` parameter, so its new `claude-opus-5-6` pin is the one exercised. R5 passes only when both hold: the harness reports the subagent's model as `claude-opus-5-6`, and the session shows no notice that it switched or substituted a model (the model-config page names `Switched to <fallback> because <model> is not available`, and says interactive sessions warn when a top-level subagent's model is substituted). The PR description records the reported model and states that no such notice appeared.

R6. WHEN that spawn errors, OR the harness reports any model other than `claude-opus-5-6`, OR reports no model, OR a switch or substitution notice appears, THEN the session does not override the pin with a `model` parameter, does not open the PR, and hands off with the exact text it saw. This is the failure path for the deployment assumptions A1 and A2. A cold review run that R6 stops does not count as the cold review of the pull request.

R7. WHEN the PR is opened, THEN it carries no change from the prompt audit (D1, D2), and its description links this plan, decision 7955395934 and the R1 reads.

## Invariants and safety rules

- The Haiku row and every `claude-haiku-5-5` mention stay as they are.
- No file outside "Scope" changes. Hari merges (Hari-only paths: `CLAUDE.md`, `.claude/`, `docs/agents/`; docs/agents/merge-procedure.md "Merge rule").
- No Azure access, no workflow dispatch, no secrets.
- ASCII punctuation only in every changed line.

## Test map

The pull request changes no code and defines no check. Each requirement is shown by a command whose literal expected output is fixed here; run from the repository root on the PR head.

| Req | Test | Expected |
|---|---|---|
| R3 | `git grep -c -F claude-opus-5-6 HEAD -- CLAUDE.md .claude/agents/plan-checker.md .claude/agents/repo-reviewer.md docs/agents/claude-operations.md` | `HEAD:.claude/agents/plan-checker.md:1`, `HEAD:.claude/agents/repo-reviewer.md:1`, `HEAD:CLAUDE.md:6`, `HEAD:docs/agents/claude-operations.md:1` |
| R3 | `git grep -c -F claude-sonnet-5-6 HEAD -- CLAUDE.md` | `HEAD:CLAUDE.md:3` |
| R3 | `git grep -c -F claude-haiku-5-5 HEAD -- CLAUDE.md` | `HEAD:CLAUDE.md:3` (lines 18, 22, 34) |
| R3 | `git grep -n -F -e claude-opus-5-5 -e claude-sonnet-5-5 HEAD -- . ':!items/' ':!scripts/tests/test_session_usage.py' ':!docs/agents/history.md'` | no output, exit 1 |
| R3 | `wc -c CLAUDE.md .claude/agents/plan-checker.md .claude/agents/repo-reviewer.md docs/agents/claude-operations.md` | 5470, 1047, 806, 4205 |
| R3, scope | `git diff --name-only origin/main...HEAD` | exactly the five files of "Scope" |
| R3 | `git diff --numstat origin/main...HEAD -- CLAUDE.md .claude/agents docs/agents/claude-operations.md` | `8 8 CLAUDE.md`, `1 1` for each of the other three files |
| R1 | PR description | the three URLs with read date and the quotes R1 lists, and the grep output |
| R4 | `python3 -I scripts/doc-section.py docs/agents/history.md --heading "CLAUDE.md amendment and tool-metadata history"` | shows the #978 entry, the decision link and the three URLs of R1 |
| R5, R6 | Cold-review record in the PR description | resolved model line, or the handoff of R6 |
| Routes | `python3 -I scripts/startup-bytes.py check --rev HEAD` | `startup-bytes: PASS 15 cells` |
| Routes | `npm run check:docs` | exit 0 |

## Deployment assumptions

- A1. Every Claude Code that runs a factory session on the new pins is v2.1.354 or later. Source: https://code.claude.com/docs/en/model-config, "Model aliases" note, read 2026-12-22: "Use Claude Code v2.1.354 or later with Opus 5.6 and Sonnet 5.6." The page does not state what an older version does with the new IDs. Reads: `claude --version` in a terminal on Hari's Mac on 2026-12-22 returned `2.1.354 (Claude Code)`; the same page says the Desktop Code tab's Claude Code version "can differ from your terminal's", so this read does not show the version the Desktop sessions use. No workflow under `.github/workflows/` runs Claude (CLAUDE.md line 9 on the base commit), so no workflow run record can show a version. R5 tests the Desktop path the implementing session runs in, before merge. Other environments are not shown by any read: open question Q2.
- A2. Hari's account may use `claude-opus-5-6` and `claude-sonnet-5-6`. The Opus 5.6 page states it "requires 30-day data retention unless your organization is eligible to use it with zero data retention" and that a request that does not meet this returns a 400 error on the Claude API. The model-config page ("Fallback models", "When a model is not available to your account") states that when the Anthropic API refuses a model, Claude Code can retry on another model and show `Switched to <fallback> because <model> is not available`, and that fallback applies to subagents; so a refusal need not surface as an error. Read: a one-prompt probe `claude -p --model claude-opus-5-6` (and `claude-sonnet-5-6`) from this planning session on 2026-12-22 failed before reaching the model: "Failed to authenticate: this login reached its time limit and cannot be renewed ... Programs started in a Claude app session can't use the app's sign-in". The probe was not retried. R5 tests `claude-opus-5-6` on the account that runs the cold review, with R6 as its failure path. `claude-sonnet-5-6` is not exercised before merge: Q2.
- Rule 3 (open or fresh connection, idle or under load) does not apply: no assumption concerns a Kafka or Event Hubs connection.

## Plan-check questions

- (a) Effort scaling with an unknown number: none in the model-pins pull request (five files, fixed edits). D1's audit scales with the in-scope file count, bounded there.
- (b) Stricter or broader than the authority: the decision names four files; the plan adds `docs/agents/history.md`, which the issue body's "Delivery" item 1 asks for. The plan keeps `scripts/tests/test_session_usage.py` unchanged; the issue body left it to the implementer to confirm, and this plan confirms it under "Scope" with the grep shown. R1 records the issue body's four "Model ID check" points and fixes their disposition (retention tested by R5; effort, thinking and fast mode change no pin). The outcome is read from a body with neither binding heading; approval confirms that reading.
- (c) Tests that depend on code or data neither on `main` nor in the PR: R5 depends on the installed Claude Code and the account (A1, A2).
- (d) Routes, at base commit `fd1084d1623f31835d7d8e13dc4f641b7911d38f`:
  - `.github/workflows/dotnet-verification.yml`: line 34 runs `scripts/docs-skip-gate.py`; its `ROOT_DOCS` (line 17) and lines 137-138 class `CLAUDE.md` and `docs/**/*.md` as docs, and `.claude/agents/*.md` as not docs, so the full .NET legs run. No build or test file reads these files' model IDs (grep under "Scope"). Line 333 runs `python3 -I scripts/startup-bytes.py check --rev HEAD`, which counts `CLAUDE.md` and `.claude/agents/plan-checker.md` among its cells (docs/engineering/startup-budgets.md lines 34, 238 and 437 for `CLAUDE.md`, line 141 for `.claude/agents/plan-checker.md`, line 360 for `.claude/agents/repo-reviewer.md`); the edits are byte-neutral, and it returned `startup-bytes: PASS 15 cells` at the base.
  - `.github/workflows/docs-advisory.yml`: lines 21-23 run `npm run test:docs` and `npm run check:docs` (`node scripts/check-docs.mjs`, which checks every tracked `.md` file). The changed lines stay ASCII and keep their Markdown table shape.
  - `scripts/review-reading.py` line 321 prints `CLAUDE.md` and `docs/agents/claude-operations.md` in full for cold review; it reads no model ID.
- (e) Checks the plan defines: none.
- (f) The plan deletes no rule text from a file read at startup; it replaces identifiers in place. Answer: none.

## Acceptance commands

Run each command of the test map on the PR head. Evidence: their output pasted into the PR description's validation section, plus the R1 reads and the R5 record.

## Size estimate

Estimate, 2026-12-22, from the external-contracts table: 5 files, about 12 to 16 changed lines (8 in `CLAUDE.md`, 1 in each agent file, 1 in `claude-operations.md`, 1 or 2 in `history.md`). Not enforced.

## Deferred work

- D1. Prompt audit report.
  - Evidence: issue body "Prompt audit scope" and "Delivery" item 2; decision 7955395934 keeps the order pins first, then the report.
  - Verdict path: no. Deferral is permitted because the report must follow the pin change and its content cannot be planned before it is written.
  - Responsible: a session the control session of the issue starts after the model-pins pull request merges.
  - Prerequisites: model-pins merged; Hari's answer to Q3 (scope).
  - Workload bound: the in-scope files on `main` at the base commit, counted by `git ls-tree -r --name-only` over `AGENTS.md`, `CLAUDE.md`, `docs/agents`, `.claude/agents` and the five named skill folders: 25 files, 268795 bytes. Exhaustion action: `record the gap and continue`, naming each unaudited file in the report.
  - Completion evidence: one comment on issue 978 with the report.
  - Gate it blocks: D2.
- D2. Pull request for the audit changes Hari accepts.
  - Evidence: issue body "Delivery" item 2.
  - Verdict path: no.
  - Responsible: an implementing session under a new contract-grade plan for that pull request, after Hari's acceptance on the issue.
  - Completion evidence: the pull request merged by Hari.
  - Gate it blocks: closing issue 978.

## Sources

- https://platform.claude.com/docs/en/models/opus-5-6/overview, read 2026-12-22 with the `claude-platform` docs tool: "Model ID: `claude-opus-5-6`"; status "Active (latest)"; the 30-day data retention requirement; default effort `medium`; thinking "Adaptive (always on)".
- https://platform.claude.com/docs/en/models/sonnet-5-6/overview, read 2026-12-22 with the same tool: "Model ID: `claude-sonnet-5-6`"; status "Active (latest)".
- https://code.claude.com/docs/en/model-config, "Model aliases", read 2026-12-22 with the `fetch` tool: the v2.1.354 requirement; on the Anthropic API `opus` gives Opus 5.6, `sonnet` Sonnet 5.6, `haiku` Haiku 5.5; "To pin a model version, use its full name".
- https://code.claude.com/docs/en/sub-agents, read 2026-12-22 with `curl`: the `model` field accepts "a full model ID such as `claude-opus-5-5`"; Claude Code watches `.claude/agents/` and "the next delegation uses the updated definition, with no restart needed" (basis for R5 exercising the branch's pin).
- https://code.claude.com/docs/en/sub-agents, read 2026-12-22: "Project subagents are discovered by walking up from the current working directory" and, where more than one directory defines the same `name`, "Claude Code uses the definition closest to the working directory"; so the PR worktree's `repo-reviewer` definition is the one R5 spawns.
- https://code.claude.com/docs/en/model-config, "Fallback models", read 2026-12-22 with `curl`: the `Switched to <fallback> because <model> is not available` notice, fallback without a configured chain when the Anthropic API refuses a model, `CLAUDE_CODE_DISABLE_MODEL_ACCESS_FALLBACK=1` to fail instead, fallback chains applied to subagents, and the warning in interactive sessions when a top-level subagent's model is substituted.

## Reading list

```reading-list
base fd1084d1623f31835d7d8e13dc4f641b7911d38f
change CLAUDE.md
change .claude/agents/plan-checker.md
change .claude/agents/repo-reviewer.md
change docs/agents/claude-operations.md
change docs/agents/history.md
section CLAUDE.md heading Model bindings
section CLAUDE.md heading Subagents
section .claude/agents/plan-checker.md lines 1-7
section .claude/agents/repo-reviewer.md lines 1-7
section docs/agents/claude-operations.md heading Before opening a pull request
section docs/agents/history.md heading CLAUDE.md amendment and tool-metadata history
section scripts/docs-skip-gate.py lines 17-17
section scripts/docs-skip-gate.py lines 130-139
section .github/workflows/dotnet-verification.yml lines 30-36
section .github/workflows/dotnet-verification.yml lines 330-336
section .github/workflows/docs-advisory.yml lines 1-23
section docs/engineering/startup-budgets.md lines 30-40
section docs/engineering/startup-budgets.md lines 136-144
section docs/engineering/startup-budgets.md lines 234-240
section docs/engineering/startup-budgets.md lines 356-362
section docs/engineering/startup-budgets.md lines 433-439
section scripts/review-reading.py lines 319-334
section .codex/agents/plan-checker.toml lines 1-10
section docs/operations/factory-braintrust.md lines 110-116
section docs/agents/factory.md heading Item lifecycle
section docs/agents/factory-control.md heading Plan approval
section docs/agents/merge-procedure.md heading Merge rule
section AGENTS.md heading Skills
section .claude/agents/factory-learner.md lines 1-6
section scripts/check-docs.mjs lines 13-19
section scripts/tests/test_session_usage.py lines 475-475
section scripts/tests/test_session_usage.py lines 616-616
section scripts/tests/test_session_usage.py lines 705-705
section scripts/tests/test_session_usage.py lines 1760-1760
section scripts/tests/test_session_usage.py lines 1832-1832
section scripts/tests/test_session_usage.py lines 1871-1871
section scripts/tests/test_session_usage.py lines 2712-2712
section scripts/startup-bytes.py lines 1-20
section skills-lock.json lines 1-5
section AGENTS.md lines 83-83
```

## Open questions for Hari

- Q1. Before-and-after quality comparison (issue body "Open question for the audit"). Whether Opus 5.6 changes cold-review or plan-check quality is not measured. Should one be run? If yes, any fresh "before" sample on Opus 5.5 must be taken before the model-pins pull request merges, because after merge the pins no longer select Opus 5.5. If no, or if existing records suffice, nothing blocks the merge.
- Q2. Accept by name the risk under A1 and A2: a factory session started on the new pins in an environment R5 does not test (a cloud session, another machine, a Claude Code older than v2.1.354), or any session pinned to `claude-sonnet-5-6`, may run on a fallback model rather than its pin, with only a `Switched to ...` notice, or may fail; the docs read do not say which for a version older than v2.1.354. Reads: listed under A1 and A2. Alternative to acceptance: Hari decides that factory sessions run with `CLAUDE_CODE_DISABLE_MODEL_ACCESS_FALLBACK=1`, so a refused model fails instead of switching; that adds a rule and a file to this plan's scope, so it needs a revision and a new check.
- Q3. Audit scope for D1. AGENTS.md "Skills" lists six repository-owned skills; the issue body lists five and omits `draft-issue`, which merged in commit `d8d7e854b7520cbf4cd2e152b66a813bc6b95671` at 2026-12-22T11:13:15Z, before the issue was written. Include `draft-issue` in the audit? This does not affect the model-pins pull request.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope, and in the cases R2 and R6 name. Q1 and Q2 affect the model-pins pull request, so an unanswered one blocks it (docs/agents/factory.md "Item lifecycle" step 3 "Approval and execution"). Q3 affects only D1.
