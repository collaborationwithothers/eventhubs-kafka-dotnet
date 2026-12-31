# Claude Code on-demand bindings

This file holds Claude-specific bindings that only some roles or end-of-session steps need, loaded on demand rather than at startup and referenced from [CLAUDE.md](../../CLAUDE.md#on-demand-claude-bindings). Where repository rules cite Claude bindings moved from `CLAUDE.md`, this file counts as part of `CLAUDE.md`.

## Merging

Claude Code enables auto-merge with the GitHub MCP server's `enable_pr_auto_merge` tool (`mergeMethod`: `MERGE`) and disables it with `disable_pr_auto_merge` (AGENTS.md GOVERNANCE "Merge rule"). For manual handling under the [queue procedure](merge-procedure.md#queue-handoff), a Codex session has no known route to auto-merge, so a Codex-implemented pull request waits for Hari to merge it. Basis and tool-metadata records: [docs/agents/history.md](history.md#claudemd-amendment-and-tool-metadata-history).

## Before opening a pull request

AGENTS.md's "Before opening a pull request" applies in full, including [docs/agents/session-rules.md](session-rules.md) (rules 1, 2, 4, and 11 to 13) and [docs/agents/pull-requests.md](pull-requests.md) (rules 3 and 5 to 10). In addition:

1. In an interactive session, run the cold review (AGENTS.md "Before opening a pull request" rule 8) as follows.
   - Stage exactly the files you intend to commit with `git add <paths>`. Never use `git add -A`.
   - Write the review diff defined by docs/agents/pull-requests.md rule 8 to a file outside the repository: `git fetch origin main && git diff --cached --merge-base origin/main -- ':(top)' > <file>`. Prepare the direct task inputs required by that rule. For focused review, include the changes since the last reviewed revision and supply the full PR diff as context under that rule. For a stacked build under [docs/agents/factory-stacked.md](factory-stacked.md), before its rebase onto `main`, write `git diff --cached <stacked base> -- ':(top)' > <file>` instead. Check that the diff command succeeded before going on.
   - Give the review-diff path (including the focused change diff when applicable) and the direct task inputs required by rule 8 to the `repo-reviewer` subagent. Spawn it without a `model` parameter (CLAUDE.md "Subagents"), so its `claude-opus-5-6` definition pin applies. A per-invocation `model` parameter, a mod `agent.spawn` hook, or `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` overrides the pin (details: [docs/agents/history.md](history.md#claudemd-amendment-and-tool-metadata-history)). In a desktop worktree session, definitions, hooks and skills load from the main checkout's root, not from the worktree (https://code.claude.com/docs/en/worktrees, "What worktrees share with the main checkout"). After a merge that changes one, update the main checkout and start a new session before relying on it. Record the resolved model, as CLAUDE.md "Subagents" requires. Its definition sets `omitClaudeMd: true`; the reviewer reads the rules its skill names at the versions step 2 sets. Override and frontmatter notes: [docs/agents/history.md](history.md#claudemd-amendment-and-tool-metadata-history).

## Handoffs

Start both handoff and completion comments under AGENTS.md GOVERNANCE "Handoffs" with `**Decision needed:**`. For completion, follow the marker with `None;` and the completion report required there. This keeps the report recognizable by the Stop hook.

The Stop hook in `.claude/settings.json` checks for that comment on the session's issue or branch PR, requiring the marker first in the body, created after session start (`handoff-session-start.sh`), from `OWNER`, `MEMBER` or `COLLABORATOR` (the trusted set of AGENTS.md hard safety rule 12 without Codex's review app, which posts no handoff). `handoff-session-start.sh` and `require-handoff.sh` act only when `GITHUB_ACTIONS=true` or `PARCHWELL_HANDOFF=enforce`. While the comment is missing, the Stop hook blocks the stop and tells the agent what to post; after three blocks, or if it cannot check or finds multiple marked comments, it stops with a warning. Hook references and tests: [docs/agents/history.md](history.md#claudemd-amendment-and-tool-metadata-history).

## Attribution

AGENTS.md "Implementer and reviewer" defines the commit trailer and bans session links and generated-by footers. Claude Code's trailer is `Co-Authored-By: Claude <model name> <noreply@anthropic.com>`.
