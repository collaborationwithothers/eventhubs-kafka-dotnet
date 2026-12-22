# Issue 978: prompt-changes contract-grade plan

This plan makes the prompt-audit changes that Hari accepted, in two pull requests. The first, `prompt-rules`, corrects rule text in four files and adds a hook that blocks a spawn that would override a pinned reviewer model. The second, `reviewer-settings`, sets the cold reviewer's effort and corrects one sentence of its skill; it waits for two events on issue 948. Both change only Hari-only paths, so Hari merges both.

Revision: r3
Base commit: `0e062ad127cc2e04dbc21197e98e64689de2a0ae` (`main`, 2026-12-22)
Plan branch: `claude/978-plan`
Set name: prompt-changes. Pull requests, in order: `prompt-rules`, then `reviewer-settings` (docs/agents/factory.md "Item lifecycle" step 3 "Split by scope").
Planning model: `claude-opus-5-6` (CLAUDE.md "Model bindings", Plan drafting row)

"The report" below is [audit report 7960002323](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/978#issuecomment-7960002323), `updated_at` 2026-12-22T17:04:25Z. "Finding N" is its numbered finding.

## Goal and authority

Authorities, in creation order (`scripts/issue-context.py catchup --issue 978 --role planning`, exit 0, 2026-12-22):

1. Issue body, updated 2026-12-22T17:07:25Z. It has neither an `Outcome` nor an `Acceptance criteria` heading, so all of it is context. Its "Delivery" item 2 asks for "a separate pull request for the changes Hari accepts".
2. [Decision 7955395934](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/978#issuecomment-7955395934): the pin pull request first, then the audit report, then the accepted prompt changes.
3. Item approval: `ready-for-agent` applied by `haripraghash` at 2026-12-22T14:54:32Z (event 40283731046). Tool: Claude Code, [comment 7955588470](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/978#issuecomment-7955588470).
4. [Approval 7956628005](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/978#issuecomment-7956628005) of the `model-pins` plan, whose deferred item D2 is this work. Decisions 7958148523 and 7958299290 bind only the `model-pins` pull request, which merged as pull request 979.
5. [Decision 7960092119](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/978#issuecomment-7960092119): the accepted findings, the rejected ones, the split, and what is not decided.

Outcome read from the issue:

1. Findings 1, 2, 3, 5, 6, 7, 9, 10 and 11 are on `main` through one pull request (decision 7960092119 points 1 and 3).
2. Finding 4 and the `.claude/agents/repo-reviewer.md` half of finding 8 (`effort: high`) are on `main` through a second pull request. Finding 4 waits until the `review-reading-bound-pins` pull request of issue 948 merges. The half of finding 8 waits until issue 948 has recorded its three reviews (point 3).
3. The `.claude/agents/plan-checker.md` half of finding 8, finding 12 and finding 13 are not made (point 2). Flags 14 to 20, the Codex cold-review draft issue, and a workflow run of the hook's test are not made (point 4).

## Scope

| Pull request | Files allowed to change |
|---|---|
| `prompt-rules` | `CLAUDE.md`, `docs/agents/claude-operations.md`, `docs/agents/antigravity.md`, `docs/agents/history.md`, `docs/engineering/startup-budgets.md`, `.agents/skills/control-session/SKILL.md`, `.claude/settings.json`, `scripts/agent-model-guard.py` (new), `scripts/tests/test_agent_model_guard.py` (new) |
| `reviewer-settings` | `.agents/skills/repo-review/SKILL.md`, `.claude/agents/repo-reviewer.md`, `docs/agents/history.md`, `docs/engineering/startup-budgets.md` |

Paths that must not change in either pull request: `AGENTS.md`, `.claude/agents/plan-checker.md`, `.claude/agents/factory-learner.md`, `.codex/`, `.github/`, `scripts/review-reading.py`, `scripts/codex-mention-guard.py`, `results/`, `scenarios/`, and every file not in the table. In `.agents/skills/repo-review/SKILL.md` only the step 2 paragraph changes; the `review-reading.py` paragraph above it belongs to issue 948.

## External contracts

### C1. Rule text of `prompt-rules`

Each edit replaces the `-` lines of the finding's diff in the report with its `+` lines, literally. Nothing else in these files changes.

| File | Edits | Blob on base | Blob after | Bytes |
|---|---|---|---|---|
| `CLAUDE.md` | findings 1 (line 34), 9 (line 15), 10 (line 22), 11 (line 26) | `f0b9334ac10edb35ce5bfa146c8af4a137cd8a7d` | `d8250444fcbe389f02359bf4154c2235afabe74f` | 5470 to 5596 |
| `docs/agents/claude-operations.md` | findings 1, 3 and 7, all on line 16; combined text in C2 | `b722332cdd21fc1423cf1bfc090160c17aacfdfa` | `aee7f70c2211aec10566801dc36ef2fd28034d19` | 4205 to 4244 |
| `docs/agents/antigravity.md` | finding 5 (line 28) | `16879460840450bf44538dd79514f180dd4e9b5d` | `6600f8d9a2af3fbdebf9a9504013393a7dfa73aa` | 5670 to 5825 |
| `.agents/skills/control-session/SKILL.md` | finding 6 (lines 50 to 52 become one line) | `92ecacf8f64c28d70dfbe6daee6fa9abd7569fa5` | `a5c8021ab3e6bdae3bb725d2bd7f7f2fdf5a78fa` | 7862 to 7814 |

The "after" blobs were computed by applying the report's diffs by script to a scratch clone at the base commit. They make the literal text checkable even if the report is edited.

### C2. `docs/agents/claude-operations.md` line 16 after findings 1, 3 and 7

The report shows three separate diffs of this line. Together they give this line, with its three leading spaces:

```text
   - Give the review-diff path (including the focused change diff when applicable) and the direct task inputs required by rule 8 to the `repo-reviewer` subagent. Spawn it without a `model` parameter (CLAUDE.md "Subagents"), so its `claude-opus-5-6` definition pin applies. A per-invocation `model` parameter, a mod `agent.spawn` hook, or `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` overrides the pin (details: [docs/agents/history.md](history.md#claudemd-amendment-and-tool-metadata-history)). In a desktop worktree session, definitions, hooks and skills load from the main checkout's root, not from the worktree (https://code.claude.com/docs/en/worktrees, "What worktrees share with the main checkout"). After a merge that changes one, update the main checkout and start a new session before relying on it. Record the resolved model, as CLAUDE.md "Subagents" requires. Its definition sets `omitClaudeMd: true`; the reviewer reads the rules its skill names at the versions step 2 sets. Override and frontmatter notes: [docs/agents/history.md](history.md#claudemd-amendment-and-tool-metadata-history).
```

### C3. The hook

`scripts/agent-model-guard.py` reads the PreToolUse hook JSON on stdin. It fixes the two pinned agent names, `repo-reviewer` and `plan-checker`, as a constant in the script. It compares `tool_input.subagent_type` with them after case-folding both and removing every character other than `a` to `z`, `0` to `9` and `:`. So `Plan-Checker`, ` repo-reviewer` and `repo_reviewer` match a pinned name, and `x:repo-reviewer` does not: the sub-agents page reserves `:` for plugin agents, which have their own definitions. It prints nothing on stdout, makes no network call and writes no file.

| Input | Exit code | stderr |
|---|---|---|
| `tool_name` is `Agent`, `tool_input.subagent_type` matches a pinned name, and `tool_input.model` is present and not null (the empty string counts as present) | 2 | ``agent-model-guard: spawn <name> again without `model`; its definition sets the model.``, where `<name>` is the pinned name as the constant spells it |
| Input that is not JSON, or lacks the expected object shape (a `subagent_type` that is present, not empty and not a string included), and whose text contains a pinned name | 2 | `agent-model-guard: the hook input could not be read and it names a pinned agent.` |
| Anything else, including unreadable input that names no pinned agent | 0 | empty |

Each stderr message ends with one newline. The implementer starts from the report's draft script under finding 2, which compares names exactly, and adds the comparison above. A draft with that change passed the R2 tests below in a scratch folder on 2026-12-22.

### C4. The settings entry

`hooks.PreToolUse` in `.claude/settings.json` gains this second element. The existing element and every other key stay as they are.

```json
{
  "matcher": "Agent",
  "hooks": [
    {
      "type": "command",
      "command": "python3 -I \"$CLAUDE_PROJECT_DIR\"/scripts/agent-model-guard.py",
      "timeout": 10,
      "onFailure": "block"
    }
  ]
}
```

Finding 2 says to match the file's existing command style, because the audit did not read the file. The existing PreToolUse entry (`.claude/settings.json` lines 85 to 95 on the base) quotes only the variable and sets `"onFailure": "block"`, so this entry does the same. Effect to know before approving: if the script is missing, crashes or times out, every Agent call is blocked, not only a pinned one. Without the field, a crash or a timeout would let the overriding call through; a missing script blocks either way, because `python3` then exits 2. This removes the report's limit "A hook that times out does not block the call".

### C5. Text and settings of `reviewer-settings`

- `.agents/skills/repo-review/SKILL.md`, step 2: in the sentence that starts "This does not protect the reviewer itself:", the text ``: `.claude/agents/repo-reviewer.md` and this skill load from the working tree, so a branch that edits them, including this step, changes the review.`` becomes ``: a reviewer definition and this skill load from a checkout, not from `origin/main`, so a branch that edits them, including this step, can change the review.`` This is finding 4's literal change. It adds 9 bytes.
- `.claude/agents/repo-reviewer.md`: the frontmatter gains the line `effort: high` directly after the `model:` line. This is the accepted half of finding 8. It adds 13 bytes. Blob after, if the file is unchanged since the base: `ce18eeca07e4d691787bfc37149b8563137ee62b`.

### C6. Byte budgets

`docs/engineering/startup-budgets.md` changes only `budget` values, each to what `scripts/startup-bytes.py measure` reports. `prompt-rules`, measured in the scratch clone:

| Cell | Before | After |
|---|---|---|
| planning, claude-code | 87823 | 87949 |
| planning, antigravity | 88023 | 88178 |
| implementation, claude-code | 95263 | 95389 |
| implementation, antigravity | 95463 | 95618 |
| control-session, claude-code | 78087 | 78165 |
| control-session, codex | 72617 | 72569 |
| control-session, antigravity | 78287 | 78394 |

`reviewer-settings` adds 22 bytes to cold-review claude-code and 9 bytes each to cold-review codex and antigravity, relative to its own merge base. At the base commit that would be 50942, 50123 and 50123. The issue 948 pull request changes the same three budgets first, so the implementer uses the measured values.

## Requirements

`prompt-rules`:

- R1. WHEN the pull request is built, THEN the four files of C1 hold exactly the text C1 and C2 set.
- R2. WHEN the hook receives an input of C3, THEN it returns the exit code and stderr that C3 gives.
- R3. WHEN Claude Code loads `.claude/settings.json`, THEN `hooks.PreToolUse` holds the existing entry unchanged and the entry of C4.
- R4. WHEN the rule text is changed, THEN the budgets are those of C6.
- R5. WHEN `prompt-rules` changes CLAUDE.md, THEN `docs/agents/history.md` "CLAUDE.md amendment and tool-metadata history" records it. The first bullet's list of amendments gains issue #978's prompt changes, linking decision 7960092119. One new bullet names the hook, its known gaps (`CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1`, a mod's `agent.spawn` hook, a per-call `effort`, and the cloud sessions of A2), and the hooks and worktrees pages with their read date. The wording of both is the implementer's. Directly after the `create_session` bullet, this bullet is added literally:

  ```text
  - `start_session` tool metadata source (read 2026-12-22, quoted in [audit report 7960002323](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/978#issuecomment-7960002323) finding 11): the desktop app starts a session with `start_session`, and that tool ignores a requested model above the caller's. No official page on `start_session` was read.
  ```

- R6. WHEN `main` has moved and one of the four C1 files differs from its base blob, THEN the implementer applies the same line replacements to the new text and records the new blob and why it differs. IF a line to be replaced has itself changed, THEN it stops and hands off.

`reviewer-settings`:

- R7. WHEN a session selects this pull request, THEN before editing it checks both entry conditions and records the evidence in the pull request description: (a) the `review-reading-bound-pins` pull request of issue 948 is merged into `main`; (b) issue 948 holds the comment that records its three reviews.
- R8. WHEN (a) or (b) does not hold, THEN the session changes nothing and hands off, naming the missing condition. A record that closes with fewer than three reviews does not meet (b): that goes to Hari.
- R9. WHEN both hold, THEN the two files change as C5 sets, the cold-review budgets change as C6 sets, and one bullet in the same `docs/agents/history.md` section records that `repo-reviewer` sets `effort: high`, that `high` is a policy choice and not a measured result, and the sub-agents page with its read date.
- R10. WHEN issue 948's merged change has altered the sentence C5 replaces, THEN the session stops and hands off.

## Invariants and safety rules

- No assertion, gate, cap or review budget changes. The hook adds a stop and removes none.
- ASCII punctuation only in every changed or added line.
- No Azure access, no workflow dispatch, no secret. `.github/workflows/` is unchanged (AGENTS.md hard safety rule 8).
- Standing fixture rule: if an existing test's fixture is rejected by the new hook, the implementer either (a) changes the fixture so that it passes, keeping every assertion and the boundary the test exercises, or (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what C3 produces. It never removes a case, loosens an assertion or changes a check. No existing test sends an Agent call to a hook, so none is expected.

## Test map

| Req | Test | Input | Expected |
|---|---|---|---|
| R1 | `git rev-parse HEAD:<path>` for each C1 file | PR head | the "Blob after" values, or R6's record |
| R2 | `test_pinned_agent_with_model_is_blocked` | both names, each with `model` `opus`, `sonnet`, `claude-opus-5-6` and `""` (8 cases) | exit 2; stderr equals the first C3 message with that name and a newline |
| R2 | `test_spelling_variants_are_blocked` | `subagent_type` ` repo-reviewer` (leading space), `Plan-Checker`, `repo_reviewer`, and `plan checker` followed by a newline, each with `model` `opus` | exit 2; stderr equals the first C3 message with `repo-reviewer`, `plan-checker`, `repo-reviewer`, `plan-checker` in that order |
| R2 | `test_pinned_agent_without_model_is_allowed` | both names, each with no `model` key and with `"model": null` (4 cases) | exit 0, empty stderr |
| R2 | `test_other_agents_keep_their_model` | `general-purpose` with `sonnet`; `x:repo-reviewer` with `opus`; no `subagent_type`, `model` `sonnet`, `prompt` `repo-reviewer` | exit 0, empty stderr for all three |
| R2 | `test_unreadable_input` | `{`; `{"subagent_type": "plan-checker"`; `{"tool_name": "Agent", "tool_input": {"subagent_type": ["plan-checker"], "model": "opus"}}` | exit 0, empty stderr; then exit 2 with the second C3 message and a newline for the other two |
| R3 | The C4 command, read from `.claude/settings.json` and run with `/bin/sh -c`, `CLAUDE_PROJECT_DIR` set to the repository root | `{"tool_name":"Agent","tool_input":{"subagent_type":"plan-checker","model":"opus","prompt":"x"}}`; the same without `model`; `general-purpose` with `sonnet` | exit 2 with the first C3 message for `plan-checker`; exit 0; exit 0 |
| R3 | `git diff origin/main...HEAD -- .claude/settings.json` | PR head | only added lines, plus the comma that joins the two elements |
| R4, R9 | `python3 -I scripts/startup-bytes.py check --rev HEAD` | PR head | `startup-bytes: PASS 15 cells` |
| R5, R9 | `python3 -I scripts/doc-section.py docs/agents/history.md --heading "CLAUDE.md amendment and tool-metadata history"` | PR head | shows the entries R5 or R9 names |
| R7 | GitHub REST reads of the issue 948 pull request and its record comment | before editing | `merged_at` set; the comment link |
| R9 | `git diff --numstat origin/main...HEAD -- .agents/skills/repo-review/SKILL.md .claude/agents/repo-reviewer.md` | PR head | `1 1` and `1 0` |
| Scope | `git diff --name-only origin/main...HEAD` | PR head | exactly the files of the pull request's "Scope" row |

R6, R8 and R10 are stops; their evidence is the record or the handoff they name.

## Deployment assumptions

- A1. Claude Code runs a repository PreToolUse hook for the Agent tool and gives it `tool_name`, `subagent_type` and `model`. Shown as follows.
  - The hooks page lists `subagent_type` and `model` as Agent `tool_input` fields, matches the matcher against `tool_name`, and says exit code 2 blocks a PreToolUse call.
  - Read of Hari's local transcripts of this repository, 2026-12-22, by script: 38 tool calls in `claude-desktop` sessions on version 2.1.354 returned a `PreToolUse:` error from the existing `codex-mention-guard.py` hook. So this file's PreToolUse hooks run and block there.
  - Same read: every spawn of the two pinned agents is a tool call named `Agent`. It either has a `model` key with an alias or has no `model` key.
  - Offline: the R3 test runs the configured command itself.
  - Not shown: a live block of an Agent call by this hook. That is deferred item D1. If the assumption were false, the rule text of finding 1 still applies, and nothing published depends on the hook.
- A2. Where the hook does not load. The settings page says that repository hooks do not apply in a cloud thread of a claude.ai project, or in an Anthropic-hosted session with several repositories. There only the rule text applies. This is a documented limit, not an assumption that needs acceptance.
- A3. `effort` in a subagent definition takes effect. The sub-agents page says that it "Overrides the session effort level, but not the `CLAUDE_CODE_EFFORT_LEVEL` environment variable", and that a per-call `effort` overrides it. Whether `high` improves reviews is not measured, and no requirement depends on it.
- No assumption concerns a Kafka or Event Hubs connection.

## Plan-check questions

- (a) No step's effort scales with a number unknown at planning time. The edits are fixed.
- (b) Stricter or broader than the authority, with reasons:
  - `docs/agents/history.md` is not in a finding. CLAUDE.md "Model bindings" names it as the amendment history, and `model-pins` recorded its change there.
  - `docs/engineering/startup-budgets.md` is not in a finding's diff. The report says that a change to a counted file must update it.
  - `"onFailure": "block"` is not in the report's entry. C4 gives the reason and the effect.
  - The hook compares names more loosely than the report's draft, and its tests compare whole messages. Reason: question (e).
  - The `start_session` source bullet of R5 gives finding 11's text a recorded source.
  - The report's script, tests and diffs are otherwise unchanged.
- (c) Only A1 and A3 depend on something neither on `main` nor in the pull requests. Both are documented; A1 also has the recorded reads above.
- (d) Routes at `0e062ad127cc2e04dbc21197e98e64689de2a0ae`:
  - `.github/workflows/dotnet-verification.yml` line 34 runs `scripts/docs-skip-gate.py`. Its `is_allowlisted_doc` (lines 136 to 138) does not class `.claude/`, `.agents/` or `scripts/` paths as docs, so the full test legs run for both pull requests. No .NET source changes.
  - Same workflow, line 333: `scripts/startup-bytes.py check --rev HEAD`. It fails on the text edits alone and passes with the C6 budgets, which are its own measured values. The skills' read sentences do not change.
  - Same workflow, lines 297 to 335: each Python test step names its own file. `test_agent_model_guard.py` is in none, so no hosted check runs it. The implementer runs it. Decision 7960092119 point 4 leaves a workflow run undecided.
  - `.github/workflows/docs-advisory.yml` lines 21 to 23: `npm run test:docs` and `npm run check:docs` (`scripts/check-docs.mjs`). No heading or relative link target changes.
  - `scripts/review-reading.py` line 321 prints `CLAUDE.md` and `docs/agents/claude-operations.md` for the cold review. It reads no text that changes.
  - Same workflow, gates that judge files neither pull request touches, so they accept: `scripts/build-file-gate.py` (lines 168 to 183; project, solution and lock files), `scripts/mutation-gate-inputs.py` (lines 203 to 213 and 255 to 261; mutation inputs of the Verifier tests), `scripts/check-verifier-tests.py` (line 265; `tests/Parchwell.Verifier*/`) and `scripts/azure-trigger-gate.py` (line 293; `.github/workflows`).
  - `reviewer-settings` depends on issue 948's pull request and record (R7, R8).
  - Merge is Hari's: every changed path is Hari-only (docs/agents/merge-procedure.md "Merge rule"). That is a judgement, not a route.
- (e) The plan defines one check, the hook. Its inputs:
  - The pinned names: a constant in the script, independent of the call. They are the two agents whose definitions under `.claude/agents/` set `model`. An agent pinned later is not covered until its name is added.
  - `model`: the value judged. `tool_name`: read from the call; the `Agent` matcher in `.claude/settings.json` also filters it.
  - `subagent_type`: read from the call, and it selects whether the rule applies. This derivation cannot accept an overriding call. The sub-agents page says that a subagent's "identity comes only from the `name` frontmatter field". So a value that starts a pinned agent is its name, or at most a variant in case, spacing or punctuation if Claude Code tolerates one, which the page does not say. The C3 comparison blocks both. `test_pinned_agent_with_model_is_blocked` and `test_spelling_variants_are_blocked` show it. A value with other letters or digits, or with a plugin prefix, names another agent.
- (f) Three files that a startup-budgets cell lists lose text: `CLAUDE.md`, `.agents/skills/control-session/SKILL.md` and `.agents/skills/repo-review/SKILL.md`. No rule moves out of a cell:

| Deleted text | Where the rule is after the plan |
|---|---|
| CLAUDE.md line 34, "Set one explicitly on every spawn" | Same line, reworded, with the exception for pinned agents added |
| CLAUDE.md line 15, the self-review row | Same row, renamed to the cold review and plan check |
| CLAUDE.md line 22, "Polling run status, fetching run logs and comparing heads" | Same line, now by reference to the Haiku row's list on line 20, which names the first two. "Comparing heads" was never in that list and is dropped, as finding 10 accepts |
| CLAUDE.md line 26, "`create_session` defaults to the calling session's model" | Same line, as "the tool's own default applies". The specific default is a fact, already recorded in `docs/agents/history.md`; no role needs it, because the rule is to set `model` always |
| control-session SKILL.md, "Classify each item as that section defines it" | A duplicate; the sentence before it stays |
| repo-review SKILL.md step 2, the definition's path | Same sentence, tool-neutral |

  So no added read and no extra bytes beyond C6.

## Acceptance commands

Run on the pull request head; paste the output into the description.

1. Each command of the test map for that pull request.
2. `prompt-rules` only: `python3 -I -m unittest discover -s scripts/tests -p test_agent_model_guard.py -v`. Expected: 5 tests, `OK`.
3. `npm run test:docs` and `npm run check:docs`. Expected: exit 0, and no warning on a changed line.

## Size estimate

Estimate, 2026-12-22, from the scratch-clone diff. `prompt-rules`: 9 files, about 145 changed lines, of which about 105 are the new script and test. `reviewer-settings`: 4 files, about 10 changed lines. Not enforced.

## Deferred work

- D1. Live check of the hook.
  - Evidence: A1. Not on the verdict path.
  - Why after merge: a desktop worktree session loads hooks from the main checkout's root (worktrees page), and on 2026-12-22 that checkout was on another session's branch ([control action 7959656837](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/978#issuecomment-7959656837)). A desktop test before merge would mean switching it under that session. A terminal session started in the pull request's worktree could test it earlier; that is optional.
  - Responsible: the control session of issue 978, once the main checkout holds the merged `prompt-rules`, from a session started after that.
  - Action: spawn `repo-reviewer` once with `model` `opus` and a one-word prompt, then once without `model`. It posts nothing by its instructions, unlike `plan-checker`. Bound: these two spawns. Exhaustion action: `record the gap and continue`.
  - Completion evidence: a comment on issue 978 with both results. Expected: the first is refused with the C3 message; the second runs. If the first runs, the control session brings a fix or a revert to Hari.
  - Gate it blocks: closing issue 978.
- D2. `reviewer-settings` itself waits for issue 948 (R7, R8). Not on the verdict path. Responsible: the control session starts its implementing session when both conditions hold. Gate it blocks: closing issue 978.

## Sources

All read 2026-12-22 by `curl` of the page's Markdown form.

- https://code.claude.com/docs/en/hooks: "PreToolUse input", Agent fields; "Matcher patterns" (`Agent` is an exact string); "Exit code 2"; "Block the action when a hook fails" (`onFailure`, Claude Code v2.1.295 or later; a timed-out PreToolUse hook does not block unless it is set).
- https://code.claude.com/docs/en/sub-agents: "Choose a model" (the per-invocation `model` comes before the definition's `model`); "Supported frontmatter fields" and "Choose an effort level" (`effort`); "identity comes only from the `name` frontmatter field"; names "can't contain `:`", which is reserved for plugin-scoped identifiers.
- https://code.claude.com/docs/en/worktrees, "What worktrees share with the main checkout": a desktop worktree session "reads project configuration such as settings, hooks, skills, agents, commands" from "the main checkout's root", hook commands run there, and `CLAUDE.md` still loads from the worktree.
- https://code.claude.com/docs/en/settings: the two cloud cases of A2.

## Reading list

```reading-list
base 0e062ad127cc2e04dbc21197e98e64689de2a0ae
change CLAUDE.md
change docs/agents/claude-operations.md
change docs/agents/antigravity.md
change docs/agents/history.md
change docs/engineering/startup-budgets.md
change .agents/skills/control-session/SKILL.md
change .agents/skills/repo-review/SKILL.md
change .claude/settings.json
change .claude/agents/repo-reviewer.md
change scripts/agent-model-guard.py
change scripts/tests/test_agent_model_guard.py
section CLAUDE.md heading Model bindings
section CLAUDE.md heading Subagents
section docs/agents/claude-operations.md heading Before opening a pull request
section docs/agents/antigravity.md heading Before opening a pull request
section docs/agents/history.md heading CLAUDE.md amendment and tool-metadata history
section docs/engineering/startup-budgets.md lines 1-28
section docs/engineering/startup-budgets.md lines 64-64
section docs/engineering/startup-budgets.md lines 94-94
section docs/engineering/startup-budgets.md lines 129-129
section docs/engineering/startup-budgets.md lines 166-166
section docs/engineering/startup-budgets.md lines 201-201
section docs/engineering/startup-budgets.md lines 231-231
section docs/engineering/startup-budgets.md lines 273-273
section docs/engineering/startup-budgets.md lines 308-308
section docs/engineering/startup-budgets.md lines 348-348
section docs/engineering/startup-budgets.md lines 380-380
section docs/engineering/startup-budgets.md lines 405-405
section docs/engineering/startup-budgets.md lines 430-430
section docs/engineering/startup-budgets.md lines 467-467
section docs/engineering/startup-budgets.md lines 497-497
section docs/engineering/startup-budgets.md lines 532-532
section .agents/skills/control-session/SKILL.md heading Deferred work in plans
section .agents/skills/repo-review/SKILL.md lines 12-16
section .claude/settings.json lines 82-98
section .claude/agents/repo-reviewer.md lines 1-11
section .claude/agents/plan-checker.md lines 1-8
section .claude/agents/factory-learner.md lines 1-6
section scripts/codex-mention-guard.py lines 1-14
section scripts/docs-skip-gate.py lines 130-139
section scripts/startup-bytes.py lines 1-24
section scripts/review-reading.py lines 319-334
section scripts/doc-section.py lines 1-12
section scripts/issue-context.py lines 1-12
section scripts/check-docs.mjs lines 1-24
section .github/workflows/dotnet-verification.yml lines 30-36
section .github/workflows/dotnet-verification.yml lines 292-336
section .github/workflows/dotnet-verification.yml lines 166-184
section .github/workflows/dotnet-verification.yml lines 200-214
section .github/workflows/dotnet-verification.yml lines 253-266
section scripts/build-file-gate.py lines 1-14
section scripts/mutation-gate-inputs.py lines 1-10
section scripts/check-verifier-tests.py lines 1-10
section scripts/azure-trigger-gate.py lines 1-10
section .github/workflows/docs-advisory.yml lines 1-23
section docs/agents/factory.md heading Item lifecycle
section docs/agents/merge-procedure.md heading Merge rule
section docs/agents/plan-check-moved-rules.md heading Question (f)
section AGENTS.md heading Hard safety rules
```

## Open questions for Hari

None.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope, and in the cases R6, R8 and R10 name.
