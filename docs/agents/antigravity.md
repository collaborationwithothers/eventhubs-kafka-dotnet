# Antigravity bindings

Antigravity tool-specific bindings for this repository. Every tool-neutral rule lives in [AGENTS.md](../../AGENTS.md); do not repeat AGENTS.md rules here.

Status: approved by Hari's interactive decision of 2026-12-04 ([#726 decision 7433244066](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/726#issuecomment-7433244066)). Hari's merge of the pull request for issue #726 adopts this file.

## Identity

In interactive and implementing sessions, Antigravity acts on GitHub as `haripraghash-bot` (AGENTS.md "Implementer and reviewer"), through the Antigravity GitHub plugin (`gh` CLI and git credential helper). On 2026-12-04 a session acting as that account read login `haripraghash-bot`, repository permissions `push` true, `admin` and `maintain` false, and `current_user_can_bypass: null` on `main-protection`. Branch names start with `antigravity/` and include the issue number. Before committing, verify repo-local `git config user.name` and `user.email` are set to `haripraghash-bot` rather than Hari's personal account.

## Model bindings

| Role | Model |
|---|---|
| Planning | `Gemini Neon (High)` |
| Plan check | `Gemini Neon (High)` |
| Cold review | `Gemini Neon (High)` |
| Implementation | `Gemini Helium (High)` |

Hari chose these models; no test on Gemini compared them with others ([history.md](history.md), "Antigravity models per role").

- **Sessions.** Hari starts a planning or implementing session on the model of its row. A session that runs on another model, or cannot see its own, records that and goes on: a planning session in its handoff comment, an implementing session on the pull request's "Models" line.
- **Subagents.** A session that starts a planning, plan check or cold review subagent passes the model of that row as `Model` in the `invoke_subagent` call, never `inherit`, which takes the calling session's model and effort. This table is Hari's explicit request for that model; the tool's description tells an agent to name a model only on such a request.
- **Record.** The calling session records the model it requested and the model that ran: for a cold review on the pull request's "Models" line, for a planning or plan check subagent in its own handoff comment. Only the tool's output or the tool's local record of the call shows which model ran, not what the subagent says about itself. When neither shows it, the session writes `model not shown` and goes on.
- **No substitute.** When Antigravity refuses the model, or the tool shows that another model ran, the calling session starts no subagent on another model and does not rely on a result it got. It records this and hands off under AGENTS.md GOVERNANCE "Handoffs". When this stops a cold review before the pull request exists, the session pushes its work only as a backup under [session-rules.md](session-rules.md) rule 12 and puts the record in the handoff comment.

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
   - Invoke a `research` subagent via `invoke_subagent` with the cold review model of [Model bindings](#model-bindings) as `Model`, giving it the review-diff path, the direct task inputs required by rule 8, and instructions to follow `.agents/skills/repo-review/SKILL.md` exactly and leave every file and branch unchanged. When the subagent has no shell tool, first run the script that step 1 of that skill assigns to the calling session, and give the subagent its output file. Source: the `research` description as it appeared in one Antigravity session, read 2026-12-04 ("Research subagent with read-only tools for exploring the codebase... runs in a read-only sandbox with no network access"). This is tool metadata, not official documentation; whether OS-level read-only enforcement applies beyond tool selection is not verified. Record the result in the pull request's self-review record.

## Plan check

Antigravity loads `.agents/skills/` natively, but does not auto-load `.claude/agents/` or `.codex/agents/`. For a plan check under [factory-planning.md](factory-planning.md#contract-grade-plans-and-plan-check-subagents), define or invoke a fresh-context subagent given only the issue number, the plan file path and the commit SHA, instructed to follow `.agents/skills/plan-check/SKILL.md` exactly. Pass the plan check model of [Model bindings](#model-bindings) as `Model` in the `invoke_subagent` call. Because `plan-check` must read GitHub and post one check comment via `gh`, a custom subagent equipped with write tools is read-only by instruction except for that single comment (the same constraint as Codex's `plan_checker`). The documentation says that each subagent runs "with a clean context window instead of inheriting the parent's conversation history" (https://antigravity.google/docs/subagents, read 2026-12-29); no test in this repository has confirmed it. Until fresh-context isolation and read-only enforcement are independently verified for Antigravity plan-check subagents, a plan checked by an Antigravity subagent follows the same rule as Codex under [docs/agents/factory.md](factory.md) "Item lifecycle" step 3 and requires Hari's `## Approval`.

## Hooks

The hooks in `.claude/settings.json` do not run in Antigravity sessions. No guard is built for them, so Antigravity sessions check AGENTS.md hard safety rule 10, which no hook checks in any tool, and GOVERNANCE "Handoffs" explicitly before posting any GitHub issue or pull request comment.
