@AGENTS.md

# CLAUDE.md

Claude Code entry point. The first line imports AGENTS.md, which holds every tool-neutral rule. Do not repeat AGENTS.md rules here; this file holds only Claude-specific bindings.

## Model bindings

Status: approved by Hari on 2026-10-12 (amendment history: [docs/agents/history.md](docs/agents/history.md#claudemd-amendment-and-tool-metadata-history)). A workflow that runs Claude pins its model with `claude_args: --model <id>`; no workflow under `.github/workflows/` runs Claude yet.

| Role | Model |
|---|---|
| Plan drafting | `claude-opus-5-6` |
| Implementation | `claude-sonnet-5-6` |
| Cold review and plan check subagents (pinned in `.claude/agents/`) | `claude-opus-5-6` |
| Control session | `claude-opus-5-6` |
| Code-location work (definition below) | `claude-sonnet-5-6` |
| Tool-verified mechanical work (task list below) | `claude-haiku-5-5` |

The Haiku row covers only these tasks, and only when a deterministic tool or script verifies the output afterwards: running the repository's checks and reporting their output; ASCII and punctuation scans; counts and totals computed by script; fetching run logs and artifacts; polling run status. Work that needs judgement, or whose output no tool verifies, stays on Sonnet or Opus under the other rows.

The Control session row is `claude-opus-5-6` because the role makes judgement calls (`control-session` "Act or ask" and "Deferred work in plans"). Work in the Haiku row's task list may go to `claude-haiku-5-5` subagents; do a single quick read directly. Whether a cheaper model would do the judgement well enough is not measured.

The Code-location row covers finding files, symbols and call sites for a caller who verifies each located file, symbol or call site by reading it before relying on it. Extracting decisions from issue comments and writing control records stay on `claude-opus-5-6`. A Sonnet search result is a lead, not proof of completeness; a complete search uses a deterministic tool (`git grep` or a script) with its command recorded.

When you start a session (`create_session` in the cloud, `start_session` in the desktop app), set `model` to the identifier in this table for its role; otherwise the tool's own default applies, not this table. Codex's review model is set in Codex's own settings, not in this repository.

## Identity

In hosted interactive sessions, Claude acts as `haripraghash-bot` (AGENTS.md "Implementer and reviewer") through the claude.ai GitHub connector. In GitHub Actions, once a workflow runs Claude, Claude acts through the factory's GitHub App using `actions/create-github-app-token`; no workflow uses it yet. Branch names start with `claude/` and include the issue number.

## Subagents

- Research and design subagents run on Opus. Code-location subagents and mechanical work that needs judgement or that no tool verifies (bulk edits, renames) run on Sonnet. Mechanical work in the Haiku row's task list, verified by a tool afterwards, runs on Haiku. Pin exact identifiers (`claude-opus-5-6`, `claude-sonnet-5-6`, `claude-haiku-5-5`) wherever a full ID is accepted (`--model`, a subagent definition's `model` frontmatter, or `CLAUDE_CODE_SUBAGENT_MODEL`). An Agent tool call cannot pass a full ID (https://code.claude.com/docs/en/sub-agents, "Choose a model"); pass an explicit alias (`sonnet`, `opus`, `haiku` or `fable`). An alias resolves to the version it points to, except when the main conversation's model belongs to the same family: then the subagent runs on the main conversation's exact model (same page; an Opus session passing `opus` gets its own Opus version). Spawn an agent whose definition sets `model` without a `model` parameter, which would override its pin; set one explicitly on every other spawn. Record the resolved model when reported.
- A subagent's output is unverified input. Check its claims against their sources before anything built on them is committed.

## Task tracking

In a main session that has `TaskCreate` and no `mcp__ccd_turn__update_plan` (cloud and background sessions get the task tools on every model: https://code.claude.com/docs/en/tools-reference, "Task tool availability"), plan multi-step work as tasks before acting. Subagents skip this section.

1. When a request will edit a file or run more than one command, call `TaskCreate` once per step, in order, before any other tool call except the one that loads the task tools. Each task names its completion criterion: a result the task's own commands produce, such as a passing build, a script's output, a posted comment or a pushed commit. Replying to the user is never part of a task.
2. Keep exactly one task `in_progress` with `TaskUpdate`. Mark it `completed` once its criterion appears in a tool result, then start the next.
3. When the plan changes, update or delete the affected tasks before doing the new work.

Where `mcp__ccd_turn__update_plan` exists, it is the task list and this section does not apply.

## On-demand Claude bindings

Load only the section your task triggers; this file holds only startup bindings.

| When | Read |
|---|---|
| Merging or enabling auto-merge | [claude-operations.md#merging](docs/agents/claude-operations.md#merging) |
| Opening a PR or running cold review | [claude-operations.md#before-opening-a-pull-request](docs/agents/claude-operations.md#before-opening-a-pull-request) |
| Posting a handoff or completion comment | [claude-operations.md#handoffs](docs/agents/claude-operations.md#handoffs) |
| Commit trailer format | [claude-operations.md#attribution](docs/agents/claude-operations.md#attribution) |
