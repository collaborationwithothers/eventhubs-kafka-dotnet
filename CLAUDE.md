@AGENTS.md

# CLAUDE.md

Claude Code entry point. The first line imports AGENTS.md, which holds every tool-neutral rule. Do not repeat AGENTS.md rules here; this file holds only Claude-specific bindings.

## Model bindings

Status: approved by Hari on 2026-10-12. The pull request for issue #286 amends this section (spawned sessions, and the Haiku row); Hari's merge of that pull request is the approval of the amendment. The pull request for issue #476 amends this section (the Control session row and the paragraph that explains it); Hari's merge of that pull request is the approval of that amendment. The pull request for issue #719 amends this section (the Code-location row and the paragraph that explains it); Hari's merge of that pull request is the approval of that amendment. The pull request for issue #789 amends this section (the Haiku row's task list); Hari's merge of that pull request is the approval of that amendment. Each workflow pins its model with `claude_args: --model <id>`.

| Role | Model |
|---|---|
| Plan drafting | `claude-opus-5-5` |
| Implementation | `claude-sonnet-5-5` |
| Self-review against docs/engineering/ before opening a pull request | `claude-opus-5-5` |
| Control session | `claude-opus-5-5` |
| Code-location work (definition below) | `claude-sonnet-5-5` |
| Tool-verified mechanical work (task list below) | `claude-haiku-5-5` |

The Haiku row covers only these tasks, and only when a deterministic tool or script verifies the output afterwards: running the repository's checks and reporting their output; ASCII and punctuation scans; counts and totals computed by script; fetching run logs and artifacts; polling run status. Work that needs judgement, or whose output no tool verifies, stays on Sonnet or Opus under the other rows. The Haiku row is a governance policy choice by Hari, decided on 2026-11-01 without measurement; it is not a measured result (AGENTS.md hard safety rule 11).

The Control session row is `claude-opus-5-5` because the role makes judgement calls (the `control-session` skill, "Act or ask" and "Deferred work in plans"). Polling run status, fetching run logs and comparing heads go to `claude-haiku-5-5` subagents only as the Haiku row allows. Whether a cheaper model would do the judgement well enough is not measured.

The Code-location row covers finding files, symbols and call sites for a caller who then reads them. The basis is the consequence of an error: the caller verifies each located file, symbol or call site by reading it before relying on it. Extracting decisions from issue comments and writing control records are not code-location work and stay on `claude-opus-5-5`. The Code-location row is a governance policy choice by Hari, decided on 2026-12-04 ([decision 7424072352](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7424072352), item 1); it is not a measured result, because the evaluation in issue #697 could not separate the models (AGENTS.md hard safety rule 11). A Sonnet search result is a lead, not proof of completeness. A search that must be complete, such as every caller or every pin of a value, is done with a deterministic search (git grep or a script), and its command is recorded.

A session started with the `create_session` tool sets `model` to the identifier in this table for the role it will perform. Without `model`, the tool gives the new session the calling session's model, so an Opus session would start an implementation session on Opus. Source: the `model` parameter description of the `create_session` tool as it appeared in one cloud session, read 2026-11-01: "Model ID for the new session. Defaults to the calling session's model." It is tool metadata, not official documentation. No official page on `create_session` was read.

Codex's review model is set in Codex's own settings, not in this repository.

## Identity

In hosted interactive sessions, Claude acts as `haripraghash-bot` (AGENTS.md "Implementer and reviewer"), through the claude.ai GitHub connector signed in to that account; a test session confirmed the login, push, pull request and comment authorship on 2026-11-28 ([#270 test record](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/270#issuecomment-7235738178)). In GitHub Actions, Claude acts through the factory's GitHub App, using a token minted per run with `actions/create-github-app-token`. Branch names start with `claude/` and include the issue number.

## Merging

Claude Code enables auto-merge with the GitHub MCP server's `enable_pr_auto_merge` tool, with `mergeMethod` `MERGE`, and disables it with `disable_pr_auto_merge` (AGENTS.md GOVERNANCE "Merge rule"). Source: the tools' descriptions as they appeared in one cloud session, read 2026-11-28: "Enable auto-merge for a pull request. The PR will merge automatically once all required checks pass and approvals are met. Fails gracefully if auto-merge is not enabled for the repository or if the PR is already mergeable (clean status)." and "Disable auto-merge for a pull request that currently has it enabled." It is tool metadata, not official documentation. A Codex session has no known route to auto-merge, so a Codex-implemented pull request waits for Hari to merge it ([decision 7240549272](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7240549272) point 3).

## Before opening a pull request

AGENTS.md's "Before opening a pull request" applies in full, including docs/agents/pull-requests.md, which holds that section's rules 1 to 10. In addition:

1. Apply docs/agents/pull-requests.md "Verification gates" for the required checks and their order; in an interactive session, its cold review runs as item 2 describes. Warnings are errors for builds; documentation warning dispositions follow AGENTS.md "Before opening a pull request" rule 8. Verification repetition follows that section's rule 13.
2. In an interactive session, run the cold review (AGENTS.md, "Before opening a pull request", rule 8) as follows. The steps for GitHub Actions are not written yet (issue #27).
   - Stage exactly the files you intend to commit with `git add <paths>`. Never use `git add -A`.
   - Write the review diff defined by AGENTS.md "Before opening a pull request" rule 8 to a file outside the repository: `git fetch origin main && git diff --cached --merge-base origin/main -- ':(top)' > <file>`. Prepare the direct task inputs required by that rule. For focused review, include the changes since the last reviewed revision and supply the full PR diff as context under that rule. For a stacked build under docs/agents/factory.md "Item lifecycle" step 3 "Stacked pull requests", before its rebase onto `main`, write `git diff --cached <stacked base> -- ':(top)' > <file>` instead, where `<stacked base>` is the commit that bullet names. Check that the diff command succeeded before going on.
   - Give the review-diff path (including the focused change diff when applicable) and the direct task inputs required by that rule to the `repo-reviewer` subagent. Spawn it without a `model` parameter, as the one exception to "Subagents" below. A per-invocation `model` overrides the `claude-opus-5-5` pin in its definition (https://code.claude.com/docs/en/sub-agents, "Choose a model"). Two settings override the pin as well, per the same page: a mod whose `agent.spawn` hook sets a model, which replaces the per-invocation parameter ("Choose a model"), and `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` set to `1`, under which the definition's `model` field is ignored ("Run every subagent on one model"). Record the resolved model, as "Subagents" requires. The definition sets `omitClaudeMd: true`. The same page ("Supported frontmatter fields") says that field starts a subagent without the user, project and local CLAUDE.md files, and that it requires Claude Code v2.1.271 or later. The reviewer reads the rules its skill names, at the versions the skill's step 2 sets. Whether the field takes effect in this repository's sessions is not verified.

## Subagents

- Research and design subagents run on Opus. Code-location subagents run on Sonnet (the Code-location row). Mechanical work that needs judgement or that no tool verifies (bulk edits, renames) runs on Sonnet. Mechanical work in the Haiku row's task list, verified by a tool afterwards, runs on Haiku. Pin the exact identifiers from the model bindings table (`claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`) wherever a full ID is accepted: `--model`, a subagent definition's `model` frontmatter, or `CLAUDE_CODE_SUBAGENT_MODEL`. An Agent tool call cannot pass a full ID (the sub-agents page, "Choose a model"); there its `model` parameter accepts the aliases `sonnet`, `opus`, `haiku` and `fable` (observed in the tool definition on 2026-11-01; the official page lists the same four, https://code.claude.com/docs/en/sub-agents, "Choose a model"). An alias resolves to the version it points to, except when the main conversation's model belongs to the same family: then the subagent runs on the main conversation's exact model (same page). An Opus session that passes `opus` therefore gets its own Opus version. Set one explicitly on every spawn and record the resolved model when it is reported.
- A subagent's output is unverified input. Check its claims against their sources before anything built on them is committed.

## Handoffs

Start both handoff and completion comments under AGENTS.md GOVERNANCE "Handoffs" with `**Decision needed:**`. For completion, follow the marker with `None;` and the completion report required there. This keeps the report recognizable by the Stop hook.

A Stop hook is a script Claude Code runs each time the agent finishes responding (https://code.claude.com/docs/en/hooks). The one in `.claude/settings.json` looks for that comment on the session's issue or on its branch's open pull request. The comment counts only if the marker is the first text in its body, it was created after the session started, and its `author_association` is `OWNER`, `MEMBER` or `COLLABORATOR`. That is the trusted set of AGENTS.md hard safety rule 12 without Codex's review app, which posts no handoff. The `handoff-session-start.sh` SessionStart hook records the start time. The handoff hooks `handoff-session-start.sh` and `require-handoff.sh` act only when `GITHUB_ACTIONS=true` or the session was launched with `PARCHWELL_HANDOFF=enforce`. While the comment is missing, the Stop hook blocks the stop and tells the agent what to post. After three blocks in one session, it lets the session stop with a warning. It also lets the session stop with a warning when it cannot check, or when it finds more than one marked comment.

Whether `claude-code-action` loads the hook is not yet verified (issue #31). Tests: `.claude/hooks/tests/require-handoff.test.sh` (issue #29).

## Attribution

AGENTS.md "Implementer and reviewer" defines the commit trailer and bans session links and generated-by footers. Claude Code's trailer is `Co-Authored-By: Claude <model name> <noreply@anthropic.com>`.
