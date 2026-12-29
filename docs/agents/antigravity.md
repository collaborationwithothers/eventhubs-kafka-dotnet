# Antigravity bindings

Antigravity tool-specific bindings for this repository. Every tool-neutral rule lives in [AGENTS.md](../../AGENTS.md); do not repeat AGENTS.md rules here.

Status: approved by Hari's interactive decision of 2026-12-04 ([#726 decision 7433244066](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/726#issuecomment-7433244066)). Hari's merge of the pull request for issue #726 adopts this file.

## Identity

In interactive and implementing sessions, Antigravity acts on GitHub as `haripraghash-bot` (AGENTS.md "Implementer and reviewer"), through the Antigravity GitHub plugin (`gh` CLI and git credential helper). On 2026-12-04 a session acting as that account read login `haripraghash-bot`, repository permissions `push` true, `admin` and `maintain` false, and `current_user_can_bypass: null` on `main-protection`. Branch names start with `antigravity/` and include the issue number. Before committing, verify repo-local `git config user.name` and `user.email` are set to `haripraghash-bot` rather than Hari's personal account.

## Attribution

AGENTS.md "Implementer and reviewer" defines the commit trailer and bans session links and generated-by footers. Antigravity's trailer is `Co-Authored-By: Antigravity <model name> <noreply@google.com>`.

## Merging

For pull requests that touch no Hari-only path and satisfy AGENTS.md GOVERNANCE "Merge rule", Antigravity uses the REST `merge-async` route in [merge-procedure.md](merge-procedure.md#merge-queue-rest-procedure).

For pull requests that touch a Hari-only path, once every other condition in [merge-procedure.md "Merge rule"](merge-procedure.md#merge-rule) holds on the recorded head, Antigravity may enable auto-merge in local sessions authenticated as `haripraghash-bot` using `gh api graphql` (`enablePullRequestAutoMerge` with `expectedHeadOid` set to the recorded head SHA) and disable it with `disablePullRequestAutoMerge`. On `main`, the merge queue configuration sets the merge method (currently merge commit; [factory-implementation.md "Ruleset"](factory-implementation.md#ruleset)), regardless of any `mergeMethod` input. The ruleset's required reviewers rule holds the merge until Hari approves. If a configured GitHub MCP server exposes an auto-merge tool, Antigravity verifies the exact tool name from that server's live metadata before using it; the official remote GitHub MCP server's auto-merge tool names are not verified in this file (the `enable_pr_auto_merge` and `disable_pr_auto_merge` names in [claude-operations.md](claude-operations.md#merging) come from Claude Code's connector metadata). If `gh api graphql` is unavailable or fails, the pull request waits for Hari to approve and merge it.

## Before opening a pull request

AGENTS.md "Before opening a pull request" applies in full, including [docs/agents/session-rules.md](session-rules.md) (rules 1, 2, 4, and 11 to 13) and [docs/agents/pull-requests.md](pull-requests.md) (rules 3 and 5 to 10). In addition:

1. Run the cold review (AGENTS.md "Before opening a pull request" rule 8) with a fresh-context subagent as follows:
   - Stage exactly the files you intend to commit with `git add <paths>`. Never use `git add -A`.
   - Write the review diff defined by AGENTS.md "Before opening a pull request" rule 8 to a file outside the repository: `git fetch origin main && git diff --cached --merge-base origin/main -- ':(top)' > <file>` (or against the stacked base under docs/agents/factory-stacked.md "Stacked pull requests"). Check that the diff command succeeded before going on.
   - Invoke a `research` subagent via `invoke_subagent` with `Model: "inherit"`, giving it the review-diff path, the direct task inputs required by rule 8, and instructions to follow `.agents/skills/repo-review/SKILL.md` exactly and leave every file and branch unchanged. When the subagent has no shell tool, first run the script that step 1 of that skill assigns to the calling session, and give the subagent its output file. Source: the `invoke_subagent` and `research` descriptions as they appeared in one Antigravity session, read 2026-12-04 ("Research subagent with read-only tools for exploring the codebase... runs in a read-only sandbox with no network access"; `Model: "inherit"` uses the calling agent's model). This is tool metadata, not official documentation; whether OS-level read-only enforcement applies beyond tool selection is not verified. Record the result in the pull request's self-review record.

## Plan check

Antigravity loads `.agents/skills/` natively, but does not auto-load `.claude/agents/` or `.codex/agents/`. For a plan check under [factory-planning.md](factory-planning.md#contract-grade-plans-and-plan-check-subagents), define or invoke a fresh-context subagent given only the issue number, the plan file path and the commit SHA, instructed to follow `.agents/skills/plan-check/SKILL.md` exactly. Pass `Model: "Gemini Neon (High)"`, not `inherit`, which takes the calling session's effort. Because `plan-check` must read GitHub and post one check comment via `gh`, a custom subagent equipped with write tools is read-only by instruction except for that single comment (the same constraint as Codex's `plan_checker`). Until fresh-context isolation and read-only enforcement are independently verified for Antigravity plan-check subagents, a plan checked by an Antigravity subagent follows the same rule as Codex under [docs/agents/factory.md](factory.md) "Item lifecycle" step 3 and requires Hari's `## Approval`.

## Hooks

The hooks in `.claude/settings.json` do not run in Antigravity sessions. Until harness-neutral enforcement lands (proposed in [#726](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/726)), Antigravity sessions check AGENTS.md hard safety rule 10, which no hook checks in any tool, and GOVERNANCE "Handoffs" explicitly before posting any GitHub issue or pull request comment.
