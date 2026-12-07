@AGENTS.md

# CLAUDE.md

Claude Code entry point. The first line imports AGENTS.md, which holds every tool-neutral rule. Do not repeat AGENTS.md rules here; this file holds only Claude-specific bindings.

## Model bindings

Status: approved by Hari on 2026-10-12 (amendment history: [docs/agents/history.md](docs/agents/history.md#claudemd-amendment-and-tool-metadata-history)). Each workflow pins its model with `claude_args: --model <id>`.

| Role | Model |
|---|---|
| Plan drafting | `claude-opus-5-5` |
| Implementation | `claude-sonnet-5-5` |
| Self-review against docs/engineering/ before opening a pull request | `claude-opus-5-5` |
| Control session | `claude-opus-5-5` |
| Code-location work (definition below) | `claude-sonnet-5-5` |
| Tool-verified mechanical work (task list below) | `claude-haiku-5-5` |

The Haiku row covers only these tasks, and only when a deterministic tool or script verifies the output afterwards: running the repository's checks and reporting their output; ASCII and punctuation scans; counts and totals computed by script; fetching run logs and artifacts; polling run status. Work that needs judgement, or whose output no tool verifies, stays on Sonnet or Opus under the other rows.

The Control session row is `claude-opus-5-5` because the role makes judgement calls (`control-session` "Act or ask" and "Deferred work in plans"). Polling run status, fetching run logs and comparing heads go to `claude-haiku-5-5` subagents only as the Haiku row allows. Whether a cheaper model would do the judgement well enough is not measured.

The Code-location row covers finding files, symbols and call sites for a caller who verifies each located file, symbol or call site by reading it before relying on it. Extracting decisions from issue comments and writing control records stay on `claude-opus-5-5`. A Sonnet search result is a lead, not proof of completeness; a complete search uses a deterministic tool (`git grep` or a script) with its command recorded.

A session started with `create_session` sets `model` to the identifier in this table for its role; without `model`, `create_session` defaults to the calling session's model. Codex's review model is set in Codex's own settings, not in this repository.

## Identity

In hosted interactive sessions, Claude acts as `haripraghash-bot` (AGENTS.md "Implementer and reviewer") through the claude.ai GitHub connector. In GitHub Actions, Claude acts through the factory's GitHub App using `actions/create-github-app-token`. Branch names start with `claude/` and include the issue number.

## Merging

Claude Code enables auto-merge with the GitHub MCP server's `enable_pr_auto_merge` tool (`mergeMethod`: `MERGE`) and disables it with `disable_pr_auto_merge` (AGENTS.md GOVERNANCE "Merge rule"). A Codex session has no known route to auto-merge, so a Codex-implemented pull request waits for Hari to merge it. Basis and tool-metadata records: [docs/agents/history.md](docs/agents/history.md#claudemd-amendment-and-tool-metadata-history).

## Before opening a pull request

AGENTS.md's "Before opening a pull request" applies in full, including [docs/agents/pull-requests.md](docs/agents/pull-requests.md), which holds rules 1 to 13. In addition:

1. Apply docs/agents/pull-requests.md "Verification gates" for the required checks and their order; in an interactive session, its cold review runs as item 2 describes. Warnings are errors for builds; documentation warning dispositions follow AGENTS.md "Before opening a pull request" rule 8. Verification repetition follows that section's rule 13.
2. In an interactive session, run the cold review (AGENTS.md "Before opening a pull request" rule 8) as follows. The steps for GitHub Actions are not written yet (issue #27).
   - Stage exactly the files you intend to commit with `git add <paths>`. Never use `git add -A`.
   - Write the review diff defined by docs/agents/pull-requests.md rule 8 to a file outside the repository: `git fetch origin main && git diff --cached --merge-base origin/main -- ':(top)' > <file>`. Prepare the direct task inputs required by that rule. For focused review, include the changes since the last reviewed revision and supply the full PR diff as context under that rule. For a stacked build under [docs/agents/factory-stacked.md](docs/agents/factory-stacked.md), before its rebase onto `main`, write `git diff --cached <stacked base> -- ':(top)' > <file>` instead. Check that the diff command succeeded before going on.
   - Give the review-diff path (including the focused change diff when applicable) and the direct task inputs required by rule 8 to the `repo-reviewer` subagent. Spawn it without a `model` parameter, as the one exception to "Subagents" below, so its `claude-opus-5-5` definition pin applies. A per-invocation `model` parameter, a mod `agent.spawn` hook, or `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` overrides the pin (details: [docs/agents/history.md](docs/agents/history.md#claudemd-amendment-and-tool-metadata-history)). Record the resolved model, as "Subagents" requires. Its definition sets `omitClaudeMd: true` (not yet verified in this repository); the reviewer reads the rules its skill names at the versions step 2 sets. Override and frontmatter notes: [docs/agents/history.md](docs/agents/history.md#claudemd-amendment-and-tool-metadata-history).

## Subagents

- Research and design subagents run on Opus. Code-location subagents and mechanical work that needs judgement or that no tool verifies (bulk edits, renames) run on Sonnet. Mechanical work in the Haiku row's task list, verified by a tool afterwards, runs on Haiku. Pin exact identifiers (`claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`) wherever a full ID is accepted (`--model`, a subagent definition's `model` frontmatter, or `CLAUDE_CODE_SUBAGENT_MODEL`). An Agent tool call cannot pass a full ID; pass an explicit alias (`sonnet`, `opus`, `haiku` or `fable`). An alias resolves to the version it points to, except when the main conversation's model belongs to the same family: then the subagent runs on the main conversation's exact model (an Opus session passing `opus` gets its own Opus version). Set one explicitly on every spawn and record the resolved model when reported.
- A subagent's output is unverified input. Check its claims against their sources before anything built on them is committed.

## Handoffs

Start both handoff and completion comments under AGENTS.md GOVERNANCE "Handoffs" with `**Decision needed:**`. For completion, follow the marker with `None;` and the completion report required there. This keeps the report recognizable by the Stop hook.

The Stop hook in `.claude/settings.json` checks for that comment on the session's issue or branch PR, requiring the marker first in the body, created after session start (`handoff-session-start.sh`), from `OWNER`, `MEMBER` or `COLLABORATOR` (the trusted set of AGENTS.md hard safety rule 12 without Codex's review app, which posts no handoff). `handoff-session-start.sh` and `require-handoff.sh` act only when `GITHUB_ACTIONS=true` or `PARCHWELL_HANDOFF=enforce`. While the comment is missing, the Stop hook blocks the stop and tells the agent what to post; after three blocks, or if it cannot check or finds multiple marked comments, it stops with a warning. Hook references and tests: [docs/agents/history.md](docs/agents/history.md#claudemd-amendment-and-tool-metadata-history).

## Attribution

AGENTS.md "Implementer and reviewer" defines the commit trailer and bans session links and generated-by footers. Claude Code's trailer is `Co-Authored-By: Claude <model name> <noreply@anthropic.com>`.
