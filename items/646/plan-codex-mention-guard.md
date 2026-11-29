# Codex mention guard contract-grade plan

Revision: r1
Base commit: `cc9c719585e55a24c960e94bfa5a99817347292f` (`main`)
Issue: [#646](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646)

This plan adds one Claude Code `PreToolUse` hook that blocks a GitHub write before it runs when the write would break AGENTS.md hard safety rule 10. The hook reads the tool call, finds the Codex mention, and blocks it on an issue, in an edit, and on a pull request in any form other than a whole-body review command. It is one pull request, because the hook, its settings entry, its tests and one CLAUDE.md section are one coherent piece.

In this file, "the mention" means the literal text `@codex`. The plan file may contain it because it is a file, not a comment. Every comment, pull request description and review reply this work posts writes the command names without the at-sign.

## Goal and authority

Goal: AGENTS.md hard safety rule 10 no longer depends on a Claude Code session remembering it. Two breaches in two days, both by sessions that knew the rule, are recorded in the issue body ([#613 comment 7238116416](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/613#issuecomment-7238116416), [#618 comment 7253528916](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7253528916)).

Authority: the issue body only. At this revision the issue has no comments, so no decision, approval or control action applies (`scripts/decision-log.py --issue 646` printed "No decision or approval comments." and exited 0). No item plan or parent plan exists; this is directly requested tooling work. Implementing tool: Claude Code (issue body). The hook lives under `.claude/`, a path the ruleset protects (`.github/CODEOWNERS` line `/.*/`), so Hari approves this plan with an `## Approval` and merges the pull request.

Rule 10 itself is not changed. AGENTS.md is not edited.

## Scope

Files allowed to change:

1. `.claude/hooks/codex-mention-guard.py` (new, mode 755, Python 3 standard library only, shebang `#!/usr/bin/env python3`).
2. `.claude/hooks/tests/codex-mention-guard.test.sh` (new, mode 755, bash, in the style of `.claude/hooks/tests/start-dockerd.test.sh`: stub commands on `PATH`, no network).
3. `.claude/settings.json` (add one `PreToolUse` entry; existing entries unchanged).
4. `CLAUDE.md` (add one section, text pinned below).

Paths that must not change: `AGENTS.md`, `docs/`, `.github/`, `scripts/`, `src/`, `tests/`, `results/`, `scenarios/`, every other file under `.claude/`, and `.agents/`.

Out of scope: Codex sessions (they do not run Claude Code hooks), GitHub Actions hook loading (issue #31), and the untrusted-author rule (issue #638), as the issue body states.

## External contracts

### C1. Settings entry

`.claude/settings.json` gains a `PreToolUse` key under `hooks`, beside `SessionStart` and `Stop`, with exactly this value:

```json
"PreToolUse": [
  {
    "matcher": "^(Bash|mcp__github__.*)$",
    "hooks": [
      {
        "type": "command",
        "command": "\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/codex-mention-guard.py",
        "timeout": 30
      }
    ]
  }
]
```

The hook acts in every session. It has no `GITHUB_ACTIONS` or `PARCHWELL_HANDOFF` gate, unlike the handoff hooks.

### C2. Hook input and output

Input: the PreToolUse JSON on stdin. The hook reads `tool_name`, `tool_input` and `cwd`.

Allow: exit 0, nothing on stdout.

Block: exit 2, nothing on stdout, and a message on stderr whose first line starts with exactly

```
Blocked by AGENTS.md hard safety rule 10 (<code>):
```

where `<code>` is one of the six failure names in C4. Every block message also contains the sentence `Write the command names without the at-sign.` The rest of the wording is the implementer's.

### C3. Definitions

- **Mention**: a match of the Python regular expression `@codex` with `re.IGNORECASE`, anywhere in a text. Code spans, code blocks, quotes and surrounding characters do not matter.
- **Allowed body**: a body that, after removing leading and trailing spaces, tabs, carriage returns and line feeds, equals exactly `@codex review` or exactly `@codex security review`. The comparison is case-sensitive, with single spaces.
- **Scanned texts** of a write: for an MCP tool, every string value anywhere in its `tool_input`, at any depth; for a Bash command, the whole `command` string plus the content of every file the write reads its body from (R8).
- **Mention count** of a write: the total number of mention matches across its scanned texts. A body read from a file and also present in the command text counts once for each place it appears.
- **Target**: `issue`, `pr`, `lookup` (a number that may be either) or `unknown`.
- **Kind**: `create` or `edit`.

### C4. Failure names

| Code | Meaning |
|---|---|
| `codex-mention-issue` | The write targets an issue, by tool, route or lookup. |
| `codex-mention-edit` | The write edits an existing comment, review, issue or pull request. |
| `codex-mention-form` | The write targets a pull request or an unknown target, and its body is not an allowed body or its mention count is not 1, or the command holds more than one GitHub write. |
| `codex-mention-unreadable` | The hook cannot read the body of a Bash GitHub write, or cannot parse a Bash command that names `gh` and contains the mention. |
| `codex-mention-lookup` | The issue-or-pull-request lookup failed or did not finish within 10 seconds. |
| `codex-mention-error` | The hook failed unexpectedly, or its input was not JSON, and the raw stdin contains the mention. |

### C5. Lookup

When R5 needs it, the hook runs `gh api repos/<owner>/<repo>/issues/<number> --jq '.pull_request != null'` with `cwd` from the hook input as the working directory, and a limit of 10 seconds. `<owner>` and `<repo>` come from the MCP tool input, or verbatim from the `gh api` endpoint, so `{owner}` and `{repo}` placeholders stay for gh to fill. Output `true` means `pr`. Output `false` means `issue`. Anything else, a non-zero exit or the time limit means lookup failure. Basis: GitHub "REST API endpoints for issues": "You can identify pull requests by the pull_request key." No lookup runs unless the body is an allowed body.

## Requirements

### Inspected MCP tools

R1. WHEN `tool_name` is one of the rows below, THEN the hook classifies it as shown. WHEN `tool_name` starts with `mcp__github__` and is not in the table, or is in the table with a method or field combination the table does not list, THEN the hook allows it without inspection.

| Tool name | Condition | Kind | Target |
|---|---|---|---|
| `mcp__github__add_issue_comment` | `body` present | create | lookup on `issue_number` |
| `mcp__github__update_issue_comment` | always | edit | (not needed) |
| `mcp__github__issue_write` | `method` is `create` | create | issue |
| `mcp__github__issue_write` | `method` is `update` | edit | (not needed) |
| `mcp__github__pull_request_review_write` | `method` is `create` or `submit_pending` | create | pr |
| `mcp__github__add_comment_to_pending_review` | always | create | pr |
| `mcp__github__add_reply_to_pull_request_comment` | `body` present | create | pr |
| `mcp__github__create_pull_request` | always | create | pr |
| `mcp__github__update_pull_request` | always | edit | (not needed) |

The parameter names come from the tool definitions as they appeared in this session on 2026-11-29 (tool metadata, not official documentation). The `issue_write` rows depend on the open question Q1.

### Decision for every inspected write

R2. WHEN no scanned text of the write contains the mention, THEN allow.
R3. WHEN the write contains the mention and its kind is `edit`, THEN block with `codex-mention-edit`.
R4. WHEN the write contains the mention and its target is `issue`, THEN block with `codex-mention-issue`.
R5. WHEN the write contains the mention, its target is `pr`, `lookup` or `unknown`, and its body is not an allowed body or its mention count is not 1, THEN block with `codex-mention-form`.
R6. WHEN the write's body is an allowed body and its mention count is 1, THEN: target `pr` allows; target `unknown` blocks with `codex-mention-form`; target `lookup` runs C5, and `pr` allows, `issue` blocks with `codex-mention-issue`, and lookup failure blocks with `codex-mention-lookup`.

The rules apply in the order R2 to R6; the first that matches decides.

### Bash commands

R7. WHEN `tool_name` is `Bash`, THEN the hook finds the GitHub writes in `tool_input.command`. A GitHub write is a simple command whose words, after any leading `VAR=value` assignments, start with:
   - `gh api`, when `-X` or `--method` (including the `-XPOST` and `--method=POST` forms) gives a method other than `GET` in any case, or when no method is given and at least one of `-f`, `--raw-field`, `-F`, `--field` or `--input` is present. Basis: `gh api --help`, gh 2.89.0: "The default HTTP request method is `GET` normally and `POST` if any parameters were added."
   - `gh issue comment`, `gh issue create`, `gh issue edit`, `gh pr comment`, `gh pr create`, `gh pr edit` or `gh pr review`.

   Simple commands are separated by `;`, `&&`, `||`, `|`, `&`, line breaks and parentheses. WHEN the command has no GitHub write, THEN allow, whatever the command text contains.

R8. Body sources of a Bash GitHub write:
   - `gh api`: the value of a `body` field. A `-f`/`--raw-field` value is literal. A `-F`/`--field` value that starts with `@` is read from the file it names, and `@-` is standard input. Any other `-F` value is literal. `--input <path>` reads the request body from that file as JSON and takes its `body` key; `--input -` is standard input. Basis: `gh api --help`, gh 2.89.0, `-F` "if the value starts with `@`, the rest of the value is interpreted as a filename to read the value from. Pass `-` to read from standard input", and `--input` "The file to use as body for the HTTP request (use "-" to read from standard input)".
   - `gh issue` and `gh pr` subcommands: `-b`/`--body` is literal; `-F`/`--body-file <path>` reads from that file, `-` is standard input. Basis: `--help` of each subcommand, gh 2.89.0.
   - A relative path is resolved against `cwd` from the hook input.

R9. WHEN a Bash GitHub write reads its body from standard input and the command contains a here-document (`<<`), THEN the command text counts as the body source, because the here-document is part of it. WHEN it reads from standard input without a here-document, or names a file that does not exist or cannot be read, THEN block with `codex-mention-unreadable`, whether or not the mention appears. WHEN an `--input` file is not JSON or has no string `body` key, THEN the body is the file's whole content.

R10. Bash target and kind:

| Write | Kind | Target |
|---|---|---|
| `gh api` method `POST` on `repos/<o>/<r>/issues/<n>/comments` | create | lookup on `<n>` |
| `gh api` method `POST` on `repos/<o>/<r>/issues` | create | issue |
| `gh api` method `POST` on `repos/<o>/<r>/pulls`, `repos/<o>/<r>/pulls/<n>/reviews`, `repos/<o>/<r>/pulls/<n>/comments` or `repos/<o>/<r>/pulls/<n>/comments/<id>/replies` | create | pr |
| `gh api` method `PATCH` or `PUT` on any endpoint | edit | (not needed) |
| `gh api` any other method or endpoint, `graphql` included | create | unknown |
| `gh issue comment`, `gh issue create` | create | issue |
| `gh issue edit`, `gh pr edit`, `gh pr comment` with `--edit-last` | edit | (not needed) |
| `gh pr comment`, `gh pr create`, `gh pr review` | create | pr |

Endpoints match with or without a leading `/`. `<o>` and `<r>` are any single path segment, `{owner}` and `{repo}` included. `<n>` and `<id>` are decimal digits.

R11. WHEN a Bash command holds more than one GitHub write and any scanned text contains the mention, THEN block with `codex-mention-form`. The scanned texts of each write include the whole command string, so a mention anywhere in a command that holds a GitHub write counts.

R12. WHEN the Bash command cannot be split into words (for example an unbalanced quote), THEN: if the raw command contains the mention and the word `gh`, block with `codex-mention-unreadable`; otherwise allow.

### Errors and limits

R13. WHEN stdin is not JSON, or the hook raises an unexpected error, THEN: if the raw stdin contains the mention, block with `codex-mention-error`; otherwise exit 0 and write one warning line to stderr.
R14. WHEN the lookup has not finished after 10 seconds, THEN the hook stops it and blocks with `codex-mention-lookup`. The hook finishes within the 30-second `timeout` of C1 in every case.
R15. The hook makes no network call other than C5, and runs C5 at most once per tool call.

### CLAUDE.md section

R16. `CLAUDE.md` gains this section, verbatim, between "## Handoffs" and "## Attribution":

```
## Codex mention guard

A `PreToolUse` hook, `.claude/hooks/codex-mention-guard.py`, enforces AGENTS.md hard safety rule 10 in Claude Code sessions. Before a GitHub comment, review, issue or pull request is created or edited through the GitHub MCP tools or `gh`, it blocks the call when the text would add the Codex mention on an issue, in an edit, or on a pull request in any form other than a whole-body review command. Its block message names the rule. It does not see writes made any other way, and Codex sessions do not run it; rule 10 still binds them. What it inspects and the gaps it accepts are in the plan for [issue #646](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646). Whether `claude-code-action` loads it is not yet verified (issue #31). Tests: `.claude/hooks/tests/codex-mention-guard.test.sh`.
```

If Q1 removes issue bodies from scope, the revision replaces "comment, review, issue or pull request" with "comment, review or pull request".

## Invariants and safety rules

- The hook never posts, edits or deletes anything. Its only network call is the read in C5.
- The hook never changes `tool_input` (no `updatedInput`) and never returns `allow` or `ask` JSON; it only exits 0 or 2.
- The existing `SessionStart` and `Stop` entries in `.claude/settings.json` stay byte-for-byte as on the base commit.
- Hard safety rule 10 is enforced as written or more strictly, never less. The places where the hook is stricter are listed under "Plan-check answers" (b).
- The implementing session writes the command names without the at-sign in every comment, pull request description and review reply. Literal mention text appears only inside the two new files.
- Hard safety rules 1 to 9 and 11 are not touched: no workflow, infrastructure, secret or result changes.

## Test map

`.claude/hooks/tests/codex-mention-guard.test.sh` runs the hook once per case with literal JSON on stdin, through `env -i` with a `PATH` that holds a stub `gh` and the real `python3`, `bash` and core tools. The stub `gh` appends each of its arguments to a calls file, one per line, then a line `--`, and acts on `FAKE_PR`: `true` prints `true` and exits 0; `false` prints `false` and exits 0; `fail` exits 1; `hang` sleeps 20 seconds. Each case asserts the exit code, for blocks that the first stderr line starts with `Blocked by AGENTS.md hard safety rule 10 (<code>):` and contains `Write the command names without the at-sign.`, for allows that stdout is empty, and the number of lookup calls. Files a case needs are written to a per-case temporary directory, which is the case's `cwd`. The script prints `N passed, 0 failed` and exits 0 only when every case passes.

In the inputs below, `o/r` stands for owner `o` and repo `r`; the test uses those literal values. Each Bash input is the literal value of `tool_input.command`.

| Test | Requirement | Input | Expected |
|---|---|---|---|
| B01 | R7 | Bash `ls -la` | exit 0, 0 lookups |
| B02 | R7 | Bash `grep -n '@codex' AGENTS.md` | exit 0, 0 lookups |
| B03 | R7 | Bash `gh api repos/o/r/issues/5/comments --jq '.[].body \| select(test("@codex"))'` | exit 0 |
| B04 | R7 | Bash `gh api -X GET search/issues -f q='@codex'` | exit 0 |
| B05 | R5 | Bash `gh api -X POST repos/o/r/issues/5/comments -f body='Run @codex review later'` | exit 2 `codex-mention-form`, 0 lookups |
| B06 | R5 | Bash `gh api -X POST repos/o/r/issues/5/comments -f body='` + backtick + `@codex review` + backtick + `'` | exit 2 `codex-mention-form` |
| B07 | R6 | Bash `gh api -X POST repos/o/r/issues/5/comments -f body='@codex review'`, `FAKE_PR=true` | exit 0, 1 lookup whose argument lines are `api`, `repos/o/r/issues/5`, `--jq`, `.pull_request != null` |
| B08 | R6 | as B07, `FAKE_PR=false` | exit 2 `codex-mention-issue`, 1 lookup |
| B09 | R6 | as B07, `FAKE_PR=fail` | exit 2 `codex-mention-lookup` |
| B10 | R14 | as B07, `FAKE_PR=hang` | exit 2 `codex-mention-lookup`, elapsed under 15000 ms |
| B11 | R6 | Bash `gh api repos/{owner}/{repo}/issues/5/comments -f body='@codex security review'`, `FAKE_PR=true` | exit 0, 1 lookup whose first two argument lines are `api`, `repos/{owner}/{repo}/issues/5` |
| B12 | R5 | as B07 with body `@Codex review` | exit 2 `codex-mention-form`, 0 lookups |
| B13 | R5 | as B07 with body `@codex  review` (two spaces) | exit 2 `codex-mention-form` |
| B14 | R8 | Bash `gh api repos/o/r/issues/5/comments -F body=@b.txt`, file `b.txt` = `  @codex review` + line feed, `FAKE_PR=true` | exit 0, 1 lookup |
| B15 | R8 | as B14, file `b.txt` = `see @CODEX` | exit 2 `codex-mention-form` |
| B16 | R8 | Bash `gh api repos/o/r/issues/5/comments -f body=@b.txt`, file `b.txt` = `@codex review` | exit 0, 0 lookups (the `-f` value is the literal `@b.txt`) |
| B17 | R9 | Bash `gh api repos/o/r/issues/5/comments -F body=@missing.txt` | exit 2 `codex-mention-unreadable` |
| B18 | R9 | Bash `gh api repos/o/r/issues/5/comments --input - <<'EOF'` + line feed + `{"body":"hello"}` + line feed + `EOF` | exit 0 |
| B19 | R9 | Bash `jq -n '{body:"x"}' \| gh api repos/o/r/issues/5/comments --input -` | exit 2 `codex-mention-unreadable` |
| B20 | R8 | Bash `gh api repos/o/r/issues/5/comments --input in.json`, file `in.json` = `{"body":"@codex review"}`, `FAKE_PR=true` | exit 0, 1 lookup |
| B21 | R3 | Bash `gh api -X PATCH repos/o/r/issues/comments/9 -f body='@codex review'` | exit 2 `codex-mention-edit`, 0 lookups |
| B22 | R10 | Bash `gh api repos/o/r/pulls/7/reviews -f body='@codex review' -f event=COMMENT` | exit 0, 0 lookups |
| B23 | R10 | Bash `gh api graphql -f query='mutation { addComment(input: {subjectId: "X", body: "@codex review"}) { clientMutationId } }'` | exit 2 `codex-mention-form` |
| B24 | R10 | Bash `gh pr comment 7 --body '@codex review'` | exit 0, 0 lookups |
| B25 | R10 | Bash `gh issue comment 5 --body '@codex review'` | exit 2 `codex-mention-issue` |
| B26 | R10 | Bash `gh pr comment 7 --edit-last --body '@codex review'` | exit 2 `codex-mention-edit` |
| B27 | R10 | Bash `gh pr create --title t --body-file d.md`, file `d.md` = `Ask for @codex review after the push.` | exit 2 `codex-mention-form` |
| B28 | R11 | Bash `gh pr comment 7 --body '@codex review' && gh pr comment 8 --body '@codex review'` | exit 2 `codex-mention-form` |
| B29 | R11 | Bash `echo "@codex" > n.txt && gh api -X POST repos/o/r/issues/5/comments -f body=hi` | exit 2 `codex-mention-form` |
| B30 | R12 | Bash `gh api -X POST repos/o/r/issues/5/comments -f body="it's @codex` | exit 2 `codex-mention-unreadable` |
| B31 | R12 | Bash `echo "don't` | exit 0 |
| B32 | R10 | Bash `GH_REPO=o/r gh api repos/o/r/issues -f title=t -f body='ask @codex'` | exit 2 (code `codex-mention-issue`) |
| M01 | R5 | `mcp__github__add_issue_comment` `{"owner":"o","repo":"r","issue_number":5,"body":"Please run @codex review"}` | exit 2 `codex-mention-form`, 0 lookups |
| M02 | R6 | `mcp__github__add_issue_comment` body `@codex review`, issue 5, `FAKE_PR=true` | exit 0, 1 lookup whose argument lines are `api`, `repos/o/r/issues/5`, `--jq`, `.pull_request != null` |
| M03 | R6 | as M02, `FAKE_PR=false` | exit 2 `codex-mention-issue` |
| M04 | R6 | as M02, `FAKE_PR=fail` | exit 2 `codex-mention-lookup` |
| M05 | R1 | `mcp__github__add_issue_comment` `{"owner":"o","repo":"r","issue_number":5,"reaction":"+1"}` | exit 0, 0 lookups |
| M06 | R3 | `mcp__github__update_issue_comment` `{"owner":"o","repo":"r","comment_id":9,"body":"@codex review"}` | exit 2 `codex-mention-edit` |
| M07 | R6 | `mcp__github__pull_request_review_write` `{"method":"create","owner":"o","repo":"r","pullNumber":7,"body":"@codex review","event":"COMMENT"}` | exit 0, 0 lookups |
| M08 | R1 | `mcp__github__pull_request_review_write` `{"method":"resolve_thread","owner":"o","repo":"r","pullNumber":7,"threadId":"PRRT_x"}` | exit 0 |
| M09 | R6 | `mcp__github__add_comment_to_pending_review` `{"owner":"o","repo":"r","pullNumber":7,"path":"a.md","body":"@codex review","subjectType":"FILE"}` | exit 0 |
| M10 | R5 | `mcp__github__add_reply_to_pull_request_comment` `{"owner":"o","repo":"r","pullNumber":7,"commentId":3,"body":"Fixed; @codex review"}` | exit 2 `codex-mention-form` |
| M11 | R5 | `mcp__github__create_pull_request` `{"owner":"o","repo":"r","title":"t","head":"h","base":"main","body":"Ask for `@codex review` after the push."}` | exit 2 `codex-mention-form` |
| M12 | R5 | `mcp__github__create_pull_request` `{"owner":"o","repo":"r","title":"@codex review","head":"h","base":"main","body":"@codex review"}` | exit 2 `codex-mention-form` (mention count 2) |
| M13 | R3 | `mcp__github__update_pull_request` `{"owner":"o","repo":"r","pullNumber":7,"body":"@codex review"}` | exit 2 `codex-mention-edit` |
| M14 | R4 | `mcp__github__issue_write` `{"method":"create","owner":"o","repo":"r","title":"t","body":"@codex review"}` | exit 2 `codex-mention-issue` |
| M15 | R3 | `mcp__github__issue_write` `{"method":"update","owner":"o","repo":"r","issue_number":5,"body":"see @codex"}` | exit 2 `codex-mention-edit` |
| M16 | R1 | `mcp__github__create_or_update_file` `{"owner":"o","repo":"r","path":"AGENTS.md","content":"@codex","message":"m","branch":"b"}` | exit 0 |
| M17 | R1 | `mcp__notion__notion-create-pages` `{"content":"@codex"}` | exit 0 |
| M18 | R2 | `mcp__github__add_issue_comment` `{"owner":"o","repo":"r","issue_number":5,"body":"no mention here"}` | exit 0, 0 lookups |
| E01 | R13 | stdin `not json @codex` | exit 2 `codex-mention-error` |
| E02 | R13 | stdin `not json` | exit 0, one stderr line |

M17 checks that a tool name outside the matcher is allowed if it reaches the hook; Claude Code would not send it under C1.

Settings check S1, run as an acceptance command: `jq -e '.hooks.PreToolUse == [{"matcher":"^(Bash|mcp__github__.*)$","hooks":[{"type":"command","command":"\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/codex-mention-guard.py","timeout":30}]}]' .claude/settings.json`, and `git diff cc9c719585e55a24c960e94bfa5a99817347292f -- .claude/settings.json` shows only added lines plus the comma that joins the new key.

Standing fixture rule. When an existing test's fixture is rejected by a new check, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it. The cold review and Codex review check each listed change. Model: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2. No existing test is expected to be affected: the existing hook tests run their hooks directly, not through Claude Code.

## Deployment assumptions

D1. Claude Code loads `PreToolUse` hooks from the repository's `.claude/settings.json` in hosted cloud sessions, as it loads the existing `SessionStart` hook. Evidence: in this planning session (Claude Code 2.1.332, hosted, a fresh session, idle), `/tmp/parchwell-dockerd.log` existed and `dockerd` was running, which `start-dockerd.sh` from the same file starts. That shows the file is loaded; it does not show a `PreToolUse` entry acts. Offline test: none can show it. Live check: L1 under "Deferred work". Until L1 passes, this is listed as Q2.

D2. `python3` is on `PATH` in Claude Code sessions. Evidence: `python3 --version` printed `Python 3.13.18` in this planning session (hosted, fresh, idle). If it is missing, the command fails with a non-zero exit other than 2, which the hooks reference calls a non-blocking error, so the call goes ahead. The test script fails without `python3`, so the implementer's run proves it for the implementing session only. Listed as Q2 together with D1.

## Gaps and how each is handled

The issue asks the plan to state what the hook cannot see and how each gap is handled or accepted.

| Gap | Handling |
|---|---|
| Codex sessions do not run Claude Code hooks. | Accepted. Rule 10 still binds them by text. |
| A Bash body built at run time that the hook cannot read: a pipe into `--input -` or `--body-file -`, a file a program writes in the same command, a relative path after `cd`. | Blocked with `codex-mention-unreadable` (R9) when the file is missing or the source is a pipe. A file that exists but is overwritten later in the same command is read as it is before the command runs: accepted. |
| Writes by other routes: `curl` or another HTTP client to the GitHub API, a script that calls `gh` inside it, a `gh` alias. | Not seen. Accepted, because AGENTS.md "GitHub issues and pull requests" names `gh api` REST routes as the route. |
| Other GitHub MCP servers, such as those `claude-code-action` adds, whose names do not start with `mcp__github__`. | Not seen. Accepted until issue #31 settles hooks in GitHub Actions. |
| Encoded forms: HTML entities, a full-width at-sign, invisible characters between the at-sign and `codex`. | Not detected. Accepted: whether the connector reacts to them is not known. |
| `python3` missing, or the hook exceeds its timeout. | The call goes ahead. The hooks reference: "On `PreToolUse`, a timed-out `command`, `http`, or `mcp_tool` hook doesn't block the tool call", and exit codes other than 0 and 2 are non-blocking. The hook bounds its only slow step (R14). `python3`: D2. |
| A mod can approve a call a `PreToolUse` hook blocked, on a machine without managed settings or Team or Enterprise login (hooks guide, "Hooks and permission modes"). | Accepted; no repository change can prevent it. |
| Edits that add the mention to a pull request comment. | Blocked (R3), stricter than rule 10. |

## Acceptance commands

1. `.claude/hooks/tests/codex-mention-guard.test.sh`: last line `52 passed, 0 failed` (32 Bash, 18 MCP and 2 error cases, counted from the test map by script), exit 0.
2. `python3 -m py_compile .claude/hooks/codex-mention-guard.py`: exit 0.
3. S1 above: `jq -e` exit 0, and the diff shows only the added entry.
4. `.claude/hooks/tests/require-handoff.test.sh` and `.claude/hooks/tests/start-dockerd.test.sh`: unchanged results (`32 passed, 0 failed` and `start-dockerd.sh checks passed. (9 cases)` as recorded in `items/445/receipt.md`, or whatever they print on the base commit, run there first).
5. `git diff --name-only cc9c719585e55a24c960e94bfa5a99817347292f` lists exactly the four files in "Scope".
6. `npm run check:docs`: warnings disposed under docs/agents/pull-requests.md rule 8.
7. ASCII check of the four files: no byte above 0x7F.
8. L1 in the implementing session, if its session has loaded the new entry: the probe blocks with `codex-mention-form`. Record the outcome either way; a probe that is not blocked is not a failure of this pull request, it is evidence for Q2.

Steps 1 and 3 of docs/agents/pull-requests.md "Verification gates" do not apply: no file under `src/` or `tests/`, and none of the other listed files, changes. Rule 13 decides the verification, which is the list above.

## Deferred work

L1. Live probe that the hook acts in a hosted session.
- Evidence it is needed: D1 and D2 have no offline test.
- On the verdict path: no; this is tooling. Deferral is permitted because the probe needs a session that started with the merged settings, which exists only after merge, and because a failed probe posts nothing (below).
- Responsible: the implementing session tries it once after it writes `.claude/settings.json` (acceptance 8). If that session did not load the entry, the first Claude Code session that starts on `main` after the merge runs it, at Hari's direction.
- Procedure: run the Bash command `gh api -X POST repos/collaborationwithothers/eventhubs-kafka-dotnet/issues/0/comments -f body='probe @codex probe'`. Expected: blocked with `codex-mention-form` before it runs. If the hook is not loaded, the request reaches GitHub for issue number 0, which does not exist; GitHub's answer is inferred, not verified, to be 404, so nothing is posted.
- Workload bound: one probe per session. Exhaustion action: `record the gap and continue`.
- Completion evidence: the block message, quoted in the PR description or in a comment on the issue, with the command names written without the at-sign.
- Gate it blocks: none; Q2 stays open until it passes.

## Plan-check answers

(a) Effort that scales with a number unknown at planning time: none. The test cases are a fixed list of 52. The review rounds follow docs/agents/pull-requests.md rule 8's budget. L1 is one probe.

(b) Where the plan is stricter than its authority (no parent plan exists; the authority is the issue body and rule 10), and why:
1. Detection is case-insensitive and matches inside longer words and addresses, such as `@codex-bot` or `x@codex.io`. Why: the issue says "in any form", and a false block costs one rewrite.
2. Edits are blocked even when the new body is an allowed body on a pull request (R3). Why: posting a new comment is the documented route, and an edit target needs a second lookup.
3. A pull request write with the allowed body is blocked when the command or tool input contains a second mention (R5, R11). Why: rule 10 permits the mention only as the command.
4. Unknown targets, including GraphQL, are blocked when the mention appears (R6, R10). Why: the hook cannot tell issue from pull request without parsing GraphQL.
5. A Bash GitHub write whose body cannot be read is blocked whether or not it holds the mention (R9). Why: the issue asks how unreadable bodies are handled, and failing closed is the only handling that keeps rule 10.
6. A failed lookup blocks (R6). Why: the same.
7. Issue bodies are covered (`issue_write`, `gh issue create`, `POST .../issues`), though rule 10 names issue comments. Why: the connector's behaviour on issue bodies is not known. This is Q1.

(c) Tests or checks that depend on code, data or behaviour neither on `main` nor in the pull request: the hook depends on Claude Code's hook contract (input fields, exit 2 blocks, stderr as the message), checked against the hooks reference read 2026-11-29; on gh's flag semantics, checked against `gh --help` of gh 2.89.0; and on the GitHub tool parameter names, checked against the tool definitions in this session. The tests stub `gh` and feed JSON directly, so none of them depends on a deployed component. What no test covers is listed as D1 and D2 and is Q2.

## Size estimate

Estimate, made 2026-11-29 from the length of the existing hook files and the test map: 4 files; about 300 added lines in the hook, about 350 in the test script, 12 in `.claude/settings.json`, 4 in `CLAUDE.md`; about 670 changed lines in all. Size is reported, not enforced.

## Sources

- Issue #646 body, read 2026-11-29 (`updated_at` 2026-11-29T09:10:30Z).
- AGENTS.md hard safety rule 10 and "GitHub issues and pull requests", at the base commit.
- Claude Code hooks reference, https://code.claude.com/docs/en/hooks, read 2026-11-29 through a fetch subagent: "PreToolUse hooks receive `tool_name`, `tool_input`, and `tool_use_id`" ("PreToolUse input"); exit code 2: "The message that comes with the block is your hook's stderr" and "Claude receives the hook's stderr as the tool's error" ("Exit code 2"); "Exit code 1 without valid JSON output is a non-blocking error ... If your hook is meant to enforce a policy, use `exit 2`" ("Other exit codes"); "On `PreToolUse`, a timed-out `command`, `http`, or `mcp_tool` hook doesn't block the tool call" ("Timeouts"); matchers that contain other characters are a "JavaScript regular expression, unanchored", "wrap the pattern in `^` and `$`", and "MCP tools follow the naming pattern `mcp__<server>__<tool>`" ("Matcher patterns", "Match MCP tools"); Bash `tool_input` field `command` ("PreToolUse input"). No last-updated date is shown.
- Claude Code hooks guide, https://code.claude.com/docs/en/hooks-guide, read 2026-11-29 through the same subagent: "a hook's `"deny"` holds in every permission mode" and the note that "a mod can approve a call your `PreToolUse` hook blocked" ("Hooks and permission modes"). The plan blocks with exit 2; that the exit-2 block holds in every permission mode as the `deny` decision does is inferred, not stated in the quoted text.
- `gh api --help` and `gh issue|pr <subcommand> --help`, gh 2.89.0, run 2026-11-29.
- GitHub REST, "REST API endpoints for issues", https://docs.github.com/en/rest/issues/issues, read 2026-11-29: "You can identify pull requests by the pull_request key." and `GET /repos/{owner}/{repo}/issues/{issue_number}`.
- GitHub REST, "REST API endpoints for issue comments", https://docs.github.com/en/rest/issues/comments, read 2026-11-29: "Every pull request is an issue, but not every issue is a pull request."; `POST /repos/{owner}/{repo}/issues/{issue_number}/comments`; `PATCH /repos/{owner}/{repo}/issues/comments/{comment_id}`.
- GitHub REST, "REST API endpoints for pull request reviews", https://docs.github.com/en/rest/pulls/reviews, read 2026-11-29: `POST /repos/{owner}/{repo}/pulls/{pull_number}/reviews`.
- GitHub MCP tool definitions as they appeared in this session, 2026-11-29: tool metadata, not official documentation.
- Documentation tools used: a web-fetch subagent for the code.claude.com and docs.github.com pages, and the local `gh` help. No Kafka, librdkafka, Confluent.Kafka or Event Hubs behaviour is relied on.

## Open questions for Hari

Q1. Issue bodies. Rule 10 and the issue name comments, reviews and pull request descriptions. This plan also blocks the mention in new and edited issue bodies (`mcp__github__issue_write`, `gh issue create`, `gh issue edit`, `POST` and `PATCH` on `repos/<o>/<r>/issues`), because whether the connector replies to an issue body is not known. Recommendation: keep them. If you drop them, the revision removes the two `issue_write` rows of R1, the `repos/<o>/<r>/issues` row and the `gh issue create` and `gh issue edit` entries of R10, tests M14, M15 and B32, and changes R16 as noted there.

Q2. Accept by name the risk of D1 and D2, that the hook may not act in a hosted session until L1 passes, so that D1 and D2 move to "Deployment assumptions" with a link to that decision. The alternative is to hold the merge until a session on the pull request's branch shows L1 blocked, which needs a session started on that branch after the settings change.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope: for example a failure name, the settings entry, the matcher, the CLAUDE.md text, the classification tables, the test map's inputs or expected values, or the list of files.
