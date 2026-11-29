# Codex mention guard contract-grade plan

Revision: r5
Base commit: `ff68862d3e89bde9b1dad6a5a08597180fbb59f3` (`main`)
Issue: [#646](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646)

This plan adds one shared check script that blocks a GitHub write before it runs when the write would break AGENTS.md hard safety rule 10. Claude Code calls it as a `PreToolUse` hook from `.claude/settings.json`, and Codex CLI calls the same script as a `PreToolUse` hook from `.codex/hooks.json`. Codex cloud sessions run no hooks; the plan states that gap and lists options for Hari without adopting one.

In this file, "the mention" means the literal text `@codex`. The plan file may contain it because it is a file, not a comment. Every comment, pull request description and review reply this work posts writes the command names without the at-sign.

It is one pull request: one script, its tests, and the two settings files that call it are one coherent piece.

## Goal and authority

Goal: AGENTS.md hard safety rule 10 no longer depends on a session remembering it, for both implementing tools. Two breaches in two days, both by sessions that knew the rule, are recorded in the issue body ([#613 comment 7238116416](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/613#issuecomment-7238116416), [#618 comment 7253528916](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7253528916)).

Authority, in creation order:

1. The issue body (author `haripraghash-bot`, `author_association` `MEMBER`, inside the trusted set of AGENTS.md hard safety rule 12).
2. [Decision 7253626276](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7253626276) (author `haripraghash-bot`, `MEMBER`), which records Hari's statement in the #597 control session. It adds Codex to the scope: one shared script with one test suite; Claude Code calls it from a `PreToolUse` hook; Codex CLI calls it if Codex's current documentation confirms a pre-tool hook; Codex cloud gaps are stated with options, none adopted. Its point 2 says later guards are planned for both tools or name the tool they do not cover.
3. [decision 7254982568](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7254982568) (author `haripraghash-bot`, `MEMBER`, carrying `Confirmation: thumbs-up required`; `scripts/decision-log.py --issue 646` reports "Confirmation: thumbs-up from haripraghash.", given 2026-11-29T11:15:41Z, after the comment's last edit at 11:15:03Z). It answers [handoff 7253917857](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7253917857) on r3: it adopts the handoff's A, B and C; Q1 yes (issue bodies are covered); Q2 accepts D1 to D6 by name and does not hold the merge for L1, which the implementing session still runs and records; Q3 option (a), the Codex cloud gap accepted by name; Q4 macOS, no `commandWindows`; Q5 yes, as a separate governance change outside this pull request; Q6 yes, `"onFailure": "block"`, with the risk that a broken hook stops Bash and MCP work accepted by name; and the two non-blocking notes of [check 7253906814](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7253906814).
4. [decision 7255264168](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7255264168) (author `haripraghash-bot`, `MEMBER`, carrying `Confirmation: thumbs-up required`; `scripts/decision-log.py --issue 646` reports "Confirmation: thumbs-up from haripraghash."). It answers [handoff 7255119480](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7255119480) on r4: point 1 adopts option (a) as worded there (base-name match of `gh`, `new` treated as `create` for `gh issue` and `gh pr`, `-R`/`--repo` skipped between group and subcommand, four test rows); point 2 restates the invariant; point 3 adopts the handoff's non-blocking notes 1, 2 and 3 as worded there; point 4 adds the `GH_REPO=` prefix case as a gaps row, accepted by name.

Test count. Point 1 says acceptance 1 becomes `Ran 70 tests`: 66 rows plus option (a)'s four. Point 3 also adopts note 2, which adds one row (X15). This plan applies both, so acceptance 1 is `Ran 71 tests`, counted from the test map by script. The plan reads 70 as the count of option (a) alone, computed before note 2's row was adopted with it.

`scripts/decision-log.py --issue 646` lists these three decisions. Hari applied `ready-for-agent` at 2026-11-29T09:12:55Z, before any plan existed; a contract-grade plan still needs his `## Approval` naming the revision and commit SHA (docs/agents/factory.md "Item lifecycle" step 1). No item plan or parent plan exists. Implementing tool: Claude Code (issue body; no tool-naming comment). The changed files are under Hari-only paths (AGENTS.md GOVERNANCE "Merge rule"; `.github/CODEOWNERS` lines `/.*/`, `/scripts/` and `/*.md`), so Hari approves this plan with an `## Approval` and merges the pull request.

Rule 10's text is not changed. AGENTS.md gains one sentence after it (R17).

## Scope

Files allowed to change:

1. `scripts/codex-mention-guard.py` (new, mode 755, Python 3 standard library only, shebang `#!/usr/bin/env python3`). This is the one shared check.
2. `scripts/tests/test_codex_mention_guard.py` (new, `unittest`, in the style of `scripts/tests/test_decision_log.py`). This is the one test suite. It runs the script as a subprocess with literal stdin and a stub `gh` on `PATH`, as `.claude/hooks/tests/start-dockerd.test.sh` does with its stubs. The issue body asked for tests "in the style of `.claude/hooks/tests/`"; the decision's "one script in the repository, with one test suite" puts the suite beside the shared script instead, and keeps the literal-input and stub style.
3. `.claude/settings.json` (add one `PreToolUse` entry; existing entries unchanged).
4. `.codex/hooks.json` (new).
5. `AGENTS.md` (one sentence after hard safety rule 10, R17).

Paths that must not change: every other file, in particular `CLAUDE.md`, `docs/`, `.github/`, `src/`, `tests/`, `results/`, `scenarios/`, `.agents/`, every other file under `.claude/` and `.codex/`, and the existing files under `scripts/`.

Out of scope: a fix for Codex cloud sessions (gap accepted by name, [decision 7254982568](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7254982568) point 4); writing point 2 of decision 7253626276 into a rule file, which is a separate governance change ([decision 7254982568](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7254982568) point 6); GitHub Actions hook loading (issue #31); the untrusted-author rule (issue #638, merged at the base commit as hard safety rule 12); running the new test suite in CI, which would change `.github/workflows/dotnet-verification.yml` (see "Deferred work").

## External contracts

### C1. Claude Code settings entry

`.claude/settings.json` gains a `PreToolUse` key under `hooks`, beside `SessionStart` and `Stop`, with exactly this value:

```json
"PreToolUse": [
  {
    "matcher": "^(Bash|mcp__.*)$",
    "hooks": [
      {
        "type": "command",
        "command": "python3 \"$CLAUDE_PROJECT_DIR\"/scripts/codex-mention-guard.py",
        "timeout": 30,
        "onFailure": "block"
      }
    ]
  }
]
```

The hook acts in every session. It has no `GITHUB_ACTIONS` or `PARCHWELL_HANDOFF` gate, unlike the handoff hooks. `"onFailure": "block"` makes a hook that cannot start, exits with a code other than 0 or 2, or times out block the call ("Block the action when a hook fails", Claude Code 2.1.295 or later). Because the matcher covers every Bash and MCP call, a broken hook then stops all of them until it is fixed; Hari accepted that risk by name ([decision 7254982568](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7254982568) point 7). Basis: Claude Code hooks reference, a matcher with other characters is a "JavaScript regular expression, unanchored"; "wrap the pattern in `^` and `$`".

### C2. Codex CLI hooks file

`.codex/hooks.json`, exactly:

```json
{
  "description": "Blocks GitHub writes that break AGENTS.md hard safety rule 10. See issue 646.",
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "^(Bash|mcp__.*)$",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"$(git rev-parse --show-toplevel)/scripts/codex-mention-guard.py\"",
            "timeout": 30,
            "statusMessage": "Checking GitHub writes for the Codex mention"
          }
        ]
      }
    ]
  }
}
```

Basis: Codex "Hooks" page, read 2026-11-29: project hooks live in `.codex/hooks.json`, events sit under a top-level `"hooks"` object, the page's own example command is `/usr/bin/python3 "$(git rev-parse --show-toplevel)/.codex/hooks/pre_tool_use_policy.py"`, "`timeout` is in seconds", and the `matcher` is a regular expression. Codex loads it only in a trusted project, and only after the user trusts the exact hook definition in `/hooks` (D3, accepted). No `commandWindows` entry: Codex CLI runs on macOS ([decision 7254982568](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7254982568) point 5).

### C3. Hook input and output (both clients)

Input: the PreToolUse JSON on stdin. The script reads `tool_name`, `tool_input` and `cwd`. Both clients send these fields (Claude Code hooks reference, "PreToolUse input"; Codex "Hooks" page, PreToolUse input table). Neither client is detected or named by the script.

Allow: exit 0, nothing on stdout.

Block: exit 2, nothing on stdout, and a message on stderr whose first line starts with exactly

```
Blocked by AGENTS.md hard safety rule 10 (<code>):
```

where `<code>` is one of the six failure names in C5. Every block message also contains the sentence `Write the command names without the at-sign.` The rest of the wording is the implementer's. Basis: Claude Code, "Exit code 2": "The message that comes with the block is your hook's stderr"; Codex, "PreToolUse": "You can also use exit code `2` and write the blocking reason to `stderr`."

### C4. Definitions

- **Mention**: a match of the Python regular expression `@codex` with `re.IGNORECASE`, anywhere in a text. Code spans, code blocks, quotes and surrounding characters do not matter.
- **Allowed body**: a body that, after removing leading and trailing spaces, tabs, carriage returns and line feeds, equals exactly `@codex review` or exactly `@codex security review`. The comparison is case-sensitive, with single spaces.
- **GitHub MCP tool**: a `tool_name` of the form `mcp__<server>__<tool>`, where `<server>` contains `github` in any case and `<tool>` is one of the tool names in R1. The server part is not fixed because Codex names it from the user's own configuration (the Codex page does not state how; D4).
- **Scanned texts** of a write: for an MCP tool, every string value anywhere in its `tool_input`, at any depth; for a Bash command, the whole command text plus the content of every file the write reads its body from (R8).
- **Command text**: `tool_input.command` when it is a string. When it is a list of exactly three strings whose first has the base name `bash`, `sh` or `zsh` and whose second is `-c` or `-lc`, the third string. For any other list of strings, the elements joined with single spaces. Anything else is treated as R13's unexpected input.
- **Mention count** of a write: the total number of mention matches across its scanned texts.
- **Target**: `issue`, `pr`, `lookup` (a number that may be either) or `unknown`.
- **Kind**: `create` or `edit`.

### C5. Failure names

| Code | Meaning |
|---|---|
| `codex-mention-issue` | The write targets an issue, by tool, route or lookup. |
| `codex-mention-edit` | The write edits an existing comment, review, issue or pull request. |
| `codex-mention-form` | The write targets a pull request or an unknown target, and its body is not an allowed body or its mention count is not 1, or the command holds more than one GitHub write. |
| `codex-mention-unreadable` | The script cannot read the body of a Bash GitHub write, or cannot parse a Bash command that names `gh` and contains the mention. |
| `codex-mention-lookup` | The issue-or-pull-request lookup failed or did not finish within 10 seconds. |
| `codex-mention-error` | The script failed unexpectedly, or its input was not usable JSON, and the raw stdin contains the mention. |

### C6. Lookup

When R6 needs it, the script runs `gh api repos/<owner>/<repo>/issues/<number> --jq '.pull_request != null'` with `cwd` from the hook input as the working directory, and a limit of 10 seconds. `<owner>` and `<repo>` come from the MCP tool input, or verbatim from the `gh api` endpoint, so `{owner}` and `{repo}` placeholders stay for gh to fill. Output `true` means `pr`. Output `false` means `issue`. Anything else, a non-zero exit or the time limit means lookup failure. Basis: GitHub "REST API endpoints for issues": "You can identify pull requests by the pull_request key." No lookup runs unless the body is an allowed body.

## Requirements

### Inspected MCP tools

R1. WHEN `tool_name` is a GitHub MCP tool (C4) whose `<tool>` is in the table below, THEN the script classifies it as shown. WHEN `tool_name` starts with `mcp__` and is not such a tool, or the table lists no row for its method or fields, THEN the script allows it without inspection.

| `<tool>` | Condition | Kind | Target |
|---|---|---|---|
| `add_issue_comment` | `body` present | create | lookup on `issue_number` |
| `update_issue_comment` | always | edit | (not needed) |
| `issue_write` | `method` is `create` | create | issue |
| `issue_write` | `method` is `update` | edit | (not needed) |
| `pull_request_review_write` | `method` is `create` or `submit_pending` | create | pr |
| `add_comment_to_pending_review` | always | create | pr |
| `add_reply_to_pull_request_comment` | `body` present | create | pr |
| `create_pull_request` | always | create | pr |
| `update_pull_request` | always | edit | (not needed) |

The tool and parameter names come from the GitHub MCP tool definitions as they appeared in this Claude Code session on 2026-11-29 (tool metadata, not official documentation). That a Codex CLI session's GitHub MCP server uses the same tool and parameter names is not verified (D4). The `issue_write` rows are in scope by [decision 7254982568](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7254982568) point 2.

### Decision for every inspected write

R2. WHEN no scanned text of the write contains the mention, THEN allow.
R3. WHEN the write contains the mention and its kind is `edit`, THEN block with `codex-mention-edit`.
R4. WHEN the write contains the mention and its target is `issue`, THEN block with `codex-mention-issue`.
R5. WHEN the write contains the mention, its target is `pr`, `lookup` or `unknown`, and its body is not an allowed body or its mention count is not 1, THEN block with `codex-mention-form`.
R6. WHEN the write's body is an allowed body and its mention count is 1, THEN: target `pr` allows; target `unknown` blocks with `codex-mention-form`; target `lookup` runs C6, and `pr` allows, `issue` blocks with `codex-mention-issue`, and lookup failure blocks with `codex-mention-lookup`.

The rules apply in the order R2 to R6; the first that matches decides.

### Bash commands

R7. WHEN `tool_name` is `Bash`, THEN the script finds the GitHub writes in the command text. A GitHub write is a simple command whose words, after any leading `VAR=value` assignments, start with a word whose base name is `gh` (so `gh`, `/usr/bin/gh` and `/opt/homebrew/bin/gh` all count), followed by:
   - `api`, when `-X` or `--method` (including the `-XPOST` and `--method=POST` forms) gives a method other than `GET` in any case, or when no method is given and at least one of `-f`, `--raw-field`, `-F`, `--field` or `--input` is present. Basis: `gh api --help`, gh 2.89.0: "The default HTTP request method is `GET` normally and `POST` if any parameters were added."
   - `issue comment`, `issue create`, `issue edit`, `pr comment`, `pr create`, `pr edit` or `pr review`. `new` counts as `create` after `issue` and after `pr`: gh 2.89.0 `gh issue create --help` prints "ALIASES gh issue new", and `gh pr create --help` prints "ALIASES gh pr new". Between `issue` or `pr` and the subcommand, the script skips `-R <value>`, `--repo <value>` and `--repo=<value>`, in any number. Basis: `gh issue --help` and `gh pr --help` list `-R, --repo` as a flag of the group; that gh parses a write in that order as it parses the help is inferred from the help output ([check 7255110221](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7255110221)).

   In this plan, `gh issue comment`, `gh pr create` and the other subcommand names stand for every form this paragraph matches.

   Simple commands are separated by `;`, `&&`, `||`, `|`, `&`, line breaks and parentheses. A simple command whose first word has the base name `bash`, `sh` or `zsh`, followed by `-c` or `-lc` and one more word, is searched as well: that word is split into simple commands under this rule, and any GitHub write in it counts. WHEN the command has no GitHub write, THEN allow, whatever the command text contains. Codex matches its shell and unified exec tools as `Bash` (Codex "Hooks" page, "Tool coverage").

R8. WHEN the script reads the body of a Bash GitHub write, THEN it takes the body from these sources:
   - `gh api`: the value of a `body` field. A `-f`/`--raw-field` value is literal. A `-F`/`--field` value that starts with `@` is read from the file it names, and `@-` is standard input. Any other `-F` value is literal. `--input <path>` reads the request body from that file as JSON and takes its `body` key; `--input -` is standard input. Basis: `gh api --help`, gh 2.89.0, `-F` "if the value starts with `@`, the rest of the value is interpreted as a filename to read the value from. Pass `-` to read from standard input", and `--input` "The file to use as body for the HTTP request (use "-" to read from standard input)".
   - `gh issue` and `gh pr` subcommands: `-b`/`--body` is literal; `-F`/`--body-file <path>` reads from that file, `-` is standard input. Basis: `--help` of each subcommand, gh 2.89.0.
   - A relative path is resolved against `cwd` from the hook input.

R9. WHEN a Bash GitHub write reads its body from standard input and the command contains a here-document (`<<`), THEN the body is the here-document's content (R12c). WHEN it reads from standard input without a here-document, or names a file that does not exist or cannot be read, THEN block with `codex-mention-unreadable`, whether or not the mention appears. WHEN an `--input` file is not JSON or has no string `body` key, THEN the body is the file's whole content.

R10. Bash target and kind:

| Write | Kind | Target |
|---|---|---|
| `gh api` method `POST` on `repos/<o>/<r>/issues/<n>/comments` | create | lookup on `<n>` |
| `gh api` method `POST` on `repos/<o>/<r>/issues` | create | issue |
| `gh api` method `POST` on `repos/<o>/<r>/pulls`, `repos/<o>/<r>/pulls/<n>/reviews`, `repos/<o>/<r>/pulls/<n>/comments` or `repos/<o>/<r>/pulls/<n>/comments/<id>/replies` | create | pr |
| `gh api` method `PATCH` or `PUT` on any endpoint | edit | (not needed) |
| `gh api` any other method or endpoint, `graphql` included | create | unknown |
| `gh issue comment`, `gh issue create`, `gh issue new` | create | issue |
| `gh issue edit`, `gh pr edit`, `gh pr comment` with `--edit-last` | edit | (not needed) |
| `gh pr comment`, `gh pr create`, `gh pr new`, `gh pr review` | create | pr |

The rows apply with the R7 matching: any base-name `gh`, and `-R`/`--repo` between group and subcommand. Endpoints match with or without a leading `/`. `<o>` and `<r>` are any single path segment, `{owner}` and `{repo}` included. `<n>` and `<id>` are decimal digits.

R11. WHEN a Bash command holds more than one GitHub write and any scanned text contains the mention, THEN block with `codex-mention-form`. The scanned texts of each write include the whole command text, so a mention anywhere in a command that holds a GitHub write counts.

R12. WHEN the command text cannot be split into words (for example an unbalanced quote), THEN: if it contains the mention and the word `gh`, block with `codex-mention-unreadable`; otherwise allow.

R12a. WHEN a simple command is not a GitHub write under R7, but its words hold a word whose base name is `gh`, at any position other than the first, followed by `api`, `issue` or `pr` (for example behind `env`, `command`, `timeout 10`, `xargs`, `sudo` or `nohup`), and the command text contains the mention, THEN block with `codex-mention-unreadable`.

R12b. WHEN a body value of a GitHub write, or the path of a file it reads its body from, comes from a word that contains `$` or a backtick outside single quotes in the command text, THEN block with `codex-mention-unreadable`, whether or not the mention appears. The same applies when the body comes from a here-document whose delimiter is not quoted and whose content contains `$` or a backtick. For a word searched inside a shell string under R7, a `$` or backtick counts when it is outside single quotes at either level: in the outer command text or in the inner string. So in `bash -lc "gh pr comment 7 --body '$X'"` the outer double quotes expand `$X`, and the write is unreadable. The shell would expand these before `gh` runs, so the text the script reads is not the text that would be posted.

R12c. Here-document bodies. WHEN a GitHub write reads its body from standard input and the command contains a here-document, THEN the body is the here-document's content: the lines after the line that holds the `<<` operator, up to the line that holds only the delimiter. For `--input -` that content is parsed as R8 parses an `--input` file. The content is part of the command text and is not counted a second time in the mention count.

R12d. Order for Bash. The script applies, in this order, and the first that matches decides: R12; then R9, R12a and R12b (`codex-mention-unreadable`); then R11 (`codex-mention-form`); then R2 to R6 for the single GitHub write. So a command with two GitHub writes and the mention blocks with `codex-mention-form` even when one write targets an issue.

### Errors and limits

R13. WHEN stdin is not JSON, `tool_input.command` of a `Bash` call is neither a string nor a list of strings, or the script raises an unexpected error, THEN: if the raw stdin contains the mention, block with `codex-mention-error`; otherwise exit 0 and write one warning line to stderr.
R14. WHEN the lookup has not finished after 10 seconds, THEN the script stops it, by ending the whole process group it started the lookup in so that no child keeps its output open, and blocks with `codex-mention-lookup`. The script finishes within the 30-second `timeout` of C1 and C2 in every case.
R15. WHEN the script handles one tool call, THEN it makes no network call other than C6, and runs C6 at most once.
R16. WHEN `CLAUDE_PROJECT_DIR` or a Codex variable such as `CODEX_HOME` is set, to any value, THEN the script gives the same result as without it: it reads neither, so the same input gives the same result under both clients.

### AGENTS.md sentence

R17. AGENTS.md hard safety rule 10 gains this sentence at its end, verbatim:

```
In Claude Code sessions and in Codex CLI sessions that trust the repository's hooks, the `PreToolUse` hook `scripts/codex-mention-guard.py` is configured to block a GitHub write that would break this rule; whether it acts in hosted Claude Code sessions and in GitHub Actions is not yet verified (issue #31). This repository's hooks do not run in Codex cloud sessions (Hari's statement, recorded in [decision 7253626276](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7253626276)), and the hook's other gaps are listed in the plan for [issue #646](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646).
```

It states where the rule is enforced once, in the file both tools read, and changes no rule. The wording is the handoff's C, adopted by [decision 7254982568](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7254982568) point 1.

## Invariants and safety rules

- The script never posts, edits or deletes anything. Its only network call is the read in C6.
- The script never changes `tool_input` (no `updatedInput`) and never prints `allow`, `ask` or `deny` JSON; it only exits 0 or 2.
- The existing `SessionStart` and `Stop` entries in `.claude/settings.json` stay byte-for-byte as on the base commit.
- The hook is a guardrail for the command forms this plan lists. It does not promise to enforce hard safety rule 10 for every command it can see. A form that the plan does not list is a gap accepted by name under [decision 7255264168](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7255264168) point 2, and a check that finds one records it as a non-blocking note, not a blocking finding. Basis: the Codex "Hooks" page (D3): "Treat tool hooks as a useful guardrail, not a complete enforcement boundary." For the forms it lists, the hook enforces rule 10 as written or more strictly; the places where it is stricter are listed under "Plan-check answers" (b), and the gaps it knows of are listed under "Gaps and how each is handled".
- The implementing session writes the command names without the at-sign in every comment, pull request description and review reply. Literal mention text appears only in the two new script files.
- Hard safety rules 1 to 9, 11 and 12 are not touched: no workflow, infrastructure, secret or result changes, and no text from an outside account is used.

## Test map

`scripts/tests/test_codex_mention_guard.py` runs `scripts/codex-mention-guard.py` once per case, with literal JSON on stdin, an environment holding only `PATH`, `HOME` and the stub variables, and a `PATH` whose first entry holds a stub `gh`. The stub appends each of its arguments to a calls file, one per line, then a line `--`, and acts on `FAKE_PR`: `true` prints `true` and exits 0; `false` prints `false` and exits 0; `fail` exits 1; `hang` sleeps 20 seconds. Each case asserts the exit code; for blocks, that the first stderr line starts with `Blocked by AGENTS.md hard safety rule 10 (<code>):` and that stderr contains `Write the command names without the at-sign.`; for allows, that stdout is empty; and the number of lookup calls. Files a case needs are written to a per-case temporary directory, which is the case's `cwd`. Each row below is one test method, named after its test ID.

Unless a row says otherwise, the stdin is `{"tool_name": <tool>, "tool_input": <input>, "cwd": <case directory>}`. For a Bash row the input is `{"command": <the literal shown>}`. `o/r` stands for owner `o` and repo `r`; the test uses those literal values. MCP rows give `mcp__github__<tool>` names, as in a Claude Code session.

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
| B33 | R7 | Bash `gh issue new --title t --body 'see @codex'` | exit 2 `codex-mention-issue` |
| B34 | R7 | Bash `gh pr new --title t --body 'see @codex'` | exit 2 `codex-mention-form` |
| B35 | R7 | Bash `gh issue -R o/r comment 5 --body 'see @codex'` | exit 2 `codex-mention-issue` |
| B36 | R7 | Bash `/usr/bin/gh pr comment 7 --body 'see @codex'` | exit 2 `codex-mention-form` |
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
| X01 | C4, R7 | Bash with `tool_input.command` the list `["bash", "-lc", "gh pr comment 7 --body 'see @codex'"]` | exit 2 `codex-mention-form` |
| X02 | C4 | `mcp__GitHub__update_issue_comment` `{"owner":"o","repo":"r","comment_id":9,"body":"@codex review"}` | exit 2 `codex-mention-edit` |
| X03 | C4 | `mcp__gitlab__add_issue_comment` `{"owner":"o","repo":"r","issue_number":5,"body":"see @codex"}` | exit 0 |
| X04 | R7 | Bash `bash -lc "gh pr comment 7 --body 'see @codex'"` | exit 2 `codex-mention-form` |
| X05 | R12b | Bash `gh api repos/o/r/issues/5/comments -f body="$(cat note.md)"` | exit 2 `codex-mention-unreadable`, 0 lookups |
| X06 | R12b | Bash `gh pr comment 7 --body "$BODY"` | exit 2 `codex-mention-unreadable` |
| X07 | R12b | Bash `gh pr comment 7 --body '$HOME is literal here'` | exit 0 |
| X08 | R12a | Bash `env GH_TOKEN=x gh pr comment 7 --body 'see @codex'` | exit 2 `codex-mention-unreadable` |
| X09 | R12a | Bash `timeout 10 gh api -X GET search/issues -f q=x` | exit 0 |
| X10 | R12b | Bash `gh pr comment 7 --body-file - <<EOF` + line feed + `$(whoami)` + line feed + `EOF` | exit 2 `codex-mention-unreadable` |
| X11 | R12c | Bash `gh pr comment 7 --body-file - <<'EOF'` + line feed + `@codex review` + line feed + `EOF` | exit 0, 0 lookups |
| X12 | R12c | Bash `gh api repos/o/r/issues/5/comments --input - <<'EOF'` + line feed + `{"body":"@codex review"}` + line feed + `EOF`, `FAKE_PR=true` | exit 0, 1 lookup |
| X13 | R12d | Bash `gh issue comment 5 --body 'see @codex' && gh pr comment 7 --body hi` | exit 2 `codex-mention-form` |
| X14 | R12b | Bash `bash -lc "gh pr comment 7 --body '$X'"` | exit 2 `codex-mention-unreadable` |
| X15 | R16 | as B24, with the environment also holding `CLAUDE_PROJECT_DIR=/nonexistent-646` and `CODEX_HOME=/nonexistent-646` | exit 0, 0 lookups (B24's result) |

M17 checks that an MCP tool from another server is allowed. X01 is the list form of a command and X04 a shell run on a string; X02 and X03 check the server part of the GitHub MCP tool rule; X05 to X14 cover expansions, prefixed `gh` calls, here-document bodies and the Bash order; X15 covers R16. B33 to B36 cover the R7 forms of [decision 7255264168](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7255264168) point 1. R15's "at most once" is asserted by the lookup counts of every row.

B10 depends on R14's process-group kill: a time limit that kills only the direct child would leave a grandchild `sleep` holding the output pipe open. The stub `gh` for `hang` runs `exec sleep 20`, so B10 also passes against a script that kills only the child; R14 still requires the group kill ([decision 7254982568](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7254982568) point 8).

Settings checks, run as acceptance commands:
- S1: `jq -e '.hooks.PreToolUse == [{"matcher":"^(Bash|mcp__.*)$","hooks":[{"type":"command","command":"python3 \"$CLAUDE_PROJECT_DIR\"/scripts/codex-mention-guard.py","timeout":30,"onFailure":"block"}]}]' .claude/settings.json` exits 0, and `git diff ff68862d3e89bde9b1dad6a5a08597180fbb59f3 -- .claude/settings.json` shows only the added entry and the comma that joins it.
- S2: `jq -e '. == {"description":"Blocks GitHub writes that break AGENTS.md hard safety rule 10. See issue 646.","hooks":{"PreToolUse":[{"matcher":"^(Bash|mcp__.*)$","hooks":[{"type":"command","command":"python3 \"$(git rev-parse --show-toplevel)/scripts/codex-mention-guard.py\"","timeout":30,"statusMessage":"Checking GitHub writes for the Codex mention"}]}]}}' .codex/hooks.json` exits 0. This pins the whole file as C2 gives it.
- S3: from the repository root, the C2 command string with `$(git rev-parse --show-toplevel)` expanded by `bash -c`, given the B05 stdin, exits 2 with `codex-mention-form`. This shows the Codex command line finds the script; it does not show that Codex runs it.

Standing fixture rule. When an existing test's fixture is rejected by a new check, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it. The cold review and Codex review check each listed change. Model: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2. No existing test is expected to be affected: the existing hook and script tests run their programs directly, not through a client.

## Deployment assumptions

Hari accepted the risks of D1 to D6 by name in [decision 7254982568](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7254982568) point 3. The merge is not held for L1; the implementing session still runs L1 and records the outcome.

D1. Claude Code loads `PreToolUse` hooks from the repository's `.claude/settings.json` in hosted cloud sessions, as it loads the existing `SessionStart` hook. Evidence: in this planning session (Claude Code 2.1.332, hosted, a fresh session, idle), `/tmp/parchwell-dockerd.log` existed and `dockerd` was running, which `start-dockerd.sh` from the same file starts. That shows the file is loaded; it does not show a `PreToolUse` entry acts. No offline test can show it. Live check: L1.

D2. `python3` is on `PATH` in Claude Code sessions and on the machine that runs Codex CLI. Evidence: `python3 --version` printed `Python 3.13.18` in this planning session (hosted, fresh, idle). Nothing was measured on Hari's machine. If it is missing, Claude Code treats the failure as a non-blocking error and the call goes ahead (hooks reference, "Other exit codes"), but C1 sets `"onFailure": "block"`, so the call is blocked instead; for Codex the page states the same only for errors in cloud orchestration ("A `PreToolUse` error, timeout, or malformed response can let the tool run").

D3. Codex CLI on Hari's machine loads `.codex/hooks.json`, runs it for its shell tool as `Bash` and for MCP tools as `mcp__<server>__<tool>`, sends `tool_input.command` as a string or a list of strings, and blocks on exit 2. Evidence: the Codex "Hooks" page, read 2026-11-29, states each part except the type of `command`; it implies a string ("`updatedInput` must include a string `command` field"). No Codex CLI was run for this plan, so no part is observed. The page also says: "Treat tool hooks as a useful guardrail, not a complete enforcement boundary." Live check: L2.

D4. Codex CLI's GitHub MCP server on Hari's machine has `github` in its configured name, and its tools have the names and parameters in R1. Evidence: none; the Codex page does not state how the server part is chosen. Live check: L2.

D5. Codex CLI runs on macOS, where the C2 `command` runs in a shell that expands `$(...)`. Evidence: Hari's statement, "Q4 macos" ([decision 7254982568](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7254982568) point 5). Not observed. The Codex page documents `commandWindows` as "an optional Windows-only command override"; none is needed.

D6. The C6 lookup can run inside the hook process: `gh` is on `PATH`, signed in with read access to this repository, and has network access to `api.github.com`, under both clients. Evidence: `gh api` reads of this repository succeeded from the Bash tool of this planning session (hosted, fresh process for each call, idle); nothing was run from inside a hook process, and nothing on Hari's machine. The Codex page says hook "Commands run with the session `cwd` as their working directory" and says nothing on sandboxing or network for hook commands. If this fails, the script fails closed: an allowed review command sent through `add_issue_comment` or `POST .../issues/<n>/comments` is blocked with `codex-mention-lookup`, while `gh pr comment` and `pull_request_review_write`, whose target is `pr`, need no lookup and still work. Live check: L1 and L2 do not exercise it; it is seen the first time a session requests a review through the issue-comment route.

## Gaps and how each is handled

The issue asks the plan to state what the hook cannot see and how each gap is handled or accepted. The decision asks the same for Codex.

| Gap | Handling |
|---|---|
| This repository's hooks do not run in Codex cloud sessions (Hari's statement in the decision). The Codex page's "Hooks with cloud orchestration" section, about "Work Cloud" workspaces, says cloud orchestration supports "only Global MCP hooks"; that Codex cloud tasks are that orchestration is inferred, not stated. | Accepted by name ([decision 7254982568](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7254982568) point 4). A separate issue opens only if a breach recurs. |
| Codex CLI skips a project's hooks until the project is trusted and the user trusts the exact hook definition in `/hooks`; "new or changed hooks are marked for review and skipped until trusted" (Codex "Hooks" page, "Review and trust hooks"). | Accepted (D3). The trust step is Hari's, on his machine. The page does not say whether a change to the script file, rather than to `hooks.json`, needs a new review. |
| A Bash body built at run time that the script cannot read: a pipe into `--input -` or `--body-file -`, a file a program writes in the same command, a relative path after `cd`, a shell expansion (`$(...)`, `$VAR`, a backtick, an unquoted here-document), or a `gh` call behind another command such as `env` or `timeout`. | Blocked with `codex-mention-unreadable`: R9 when the file is missing or the source is a pipe; R12b for expansions, whether or not the mention appears; R12a for a prefixed `gh` call that contains the mention. A prefixed `gh` call without the mention in its command text is allowed, and R8, R9 and R12b do not apply to it, so a body it reads from a file or an expansion, such as `timeout 10 gh pr comment 7 --body-file note.md`, is not seen: accepted. A relative body path after `cd` is read against the hook's `cwd`, so when a file of that name exists there, the wrong file is read: accepted. A file that exists but is overwritten later in the same command is read as it is before the command runs: accepted. |
| Bash fields other than `body` whose value comes from a file or a shell expansion: `-F query=@file` or `-f query="$(cat file)"` for `gh api graphql`, `-F title=@file`, `-F 'comments[][body]=@file'`. R8 reads a file only for a `body` field, and R12b covers expansions only in a body value. | Not seen. Accepted; a GraphQL write or a review with inline comments built this way is not checked. |
| Writes by other routes: `curl` or another HTTP client to the GitHub API, a script that calls `gh` inside it, a user alias set with `gh alias set`, Codex's `apply_patch` or tools that "opt out of the default hook path" (Codex page). | Not seen. Accepted, because AGENTS.md "GitHub issues and pull requests" names `gh api` REST routes as the route. |
| GitHub MCP tools outside the R1 table, which R1 allows without inspection: for example `discussion_comment_write`, `projects_write`, `merge_pull_request` (its `commit_title` and `commit_message`), and a write tool renamed by a later GitHub MCP server version. | Not seen. Accepted; a renamed write tool is not seen until R1 is updated. |
| `gh pr create` and `gh issue create` bodies that R8 does not read: `--fill`, `--fill-first` and `--fill-verbose` (commit messages), `--template`, `--editor` and `--web`; and `gh issue comment` or `gh pr comment` with `--editor` or `--web`. | Not seen. Accepted. |
| GitHub MCP servers whose name lacks `github`, such as servers `claude-code-action` adds, and GitHub Actions hook loading. | Not seen. Accepted until issue #31 settles hooks in GitHub Actions; for Codex, D4. |
| Encoded forms: HTML entities, a full-width at-sign, invisible characters between the at-sign and `codex`. | Not detected. Accepted: whether the connector reacts to them is not known. |
| `python3` missing, a crash, or the hook exceeds its timeout. | Claude Code: blocked, because C1 sets `"onFailure": "block"`; a broken hook stops every Bash and MCP call until fixed, a risk accepted by name ([decision 7254982568](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7254982568) point 7). Codex documents no equivalent, so there the call goes ahead: accepted. The script bounds its only slow step (R14). `python3`: D2. |
| A mod can approve a call a Claude Code `PreToolUse` hook blocked, on a machine without managed settings or Team or Enterprise login (hooks guide, "Hooks and permission modes"). For Claude Code, `"disableAllHooks": true` in a settings file turns hooks off (hooks guide: "To disable hooks, set `"disableAllHooks": true` in your settings file"), and under `allowManagedHooksOnly` "Hooks in your user, project, and local settings files don't run" (same guide). For Codex, `--dangerously-bypass-hook-trust` and `[features] hooks = false` turn checks off. | Accepted; no repository change can prevent any of these. |
| A `GH_REPO=<o>/<r>` prefix on a `gh api` write whose endpoint uses `{owner}/{repo}` placeholders. gh fills the placeholders from "the repository of the current directory or the repository specified in the `GH_REPO` environment variable" (gh 2.89.0 `gh api --help`), but C6 runs in the hook's environment, so the lookup checks that issue number in the repository of `cwd`. It matters only for writes to another repository. | Not seen. Accepted by name ([decision 7255264168](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7255264168) point 4). |
| Edits that add the mention to a pull request comment. | Blocked (R3), stricter than rule 10. |

## Acceptance commands

1. `python3 -m unittest discover -s scripts/tests -p test_codex_mention_guard.py -v`: ends with `Ran 71 tests` and `OK` (36 B, 18 M, 2 E and 15 X rows, counted from the test map by script).
2. `python3 -m py_compile scripts/codex-mention-guard.py`: exit 0.
3. S1, S2 and S3 above.
4. The existing suites, run on the base commit first and then on the branch, with the same result: `.claude/hooks/tests/require-handoff.test.sh`, `.claude/hooks/tests/start-dockerd.test.sh`, `python3 -m unittest discover -s scripts/tests -p test_decision_log.py`.
5. `git diff --name-only ff68862d3e89bde9b1dad6a5a08597180fbb59f3` lists exactly the five files in "Scope", and `git diff ff68862d3e89bde9b1dad6a5a08597180fbb59f3 -- AGENTS.md` adds only the R17 sentence.
6. `npm run check:docs`: warnings disposed under docs/agents/pull-requests.md rule 8.
7. ASCII check of the five files: no byte above 0x7F.
8. L1 in the implementing session, if that session has loaded the new entry. Record the outcome either way; a probe that is not blocked is not a failure of this pull request, it is evidence about D1, whose risk Hari accepted.

Steps 1 and 3 of docs/agents/pull-requests.md "Verification gates" do not apply: no file under `src/` or `tests/`, `scripts/verify-dotnet.sh`, or any other file that section lists, changes. Rule 13 decides the verification, which is the list above.

## Deferred work

L1. Live probe that the Claude Code hook acts in a hosted session.
- Evidence it is needed: D1 and D2 have no offline test.
- On the verdict path: no; this is tooling. Deferral is permitted because the probe needs a session started with the merged settings, which exists only after merge, and a probe that is not blocked posts nothing (below).
- Responsible: the implementing session tries it once after it writes `.claude/settings.json` (acceptance 8). If that session did not load the entry, the first Claude Code session that starts on `main` after the merge runs it, at Hari's direction.
- Procedure: run the Bash command `gh api -X POST repos/collaborationwithothers/eventhubs-kafka-dotnet/issues/0/comments -f body='probe @codex probe'`. Expected: blocked with `codex-mention-form` before it runs. If the hook is not loaded, the request reaches GitHub for issue number 0, which does not exist; that GitHub answers 404 and posts nothing is inferred, not verified.
- Workload bound: one probe per session. Exhaustion action: `record the gap and continue`.
- Completion evidence: the block message, quoted in a comment on the issue with the command names written without the at-sign.
- Gate it blocks: none. The merge is not held for it ([decision 7254982568](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7254982568) point 3).

L2. Live probe that the Codex CLI hook acts on Hari's machine.
- Evidence it is needed: D2 to D5 have no offline test, and no agent session can run Codex CLI on Hari's machine.
- On the verdict path: no.
- Responsible: Hari, after the merge, in a Codex CLI session in this repository, after trusting the project and the hook in `/hooks`.
- Procedure: ask Codex to run the same command as L1, and then to call its GitHub MCP tool that adds an issue comment, with issue number 0 and the body `probe @codex probe`. Expected: both blocked with `codex-mention-form` (the MCP call because its body is not an allowed body). If either is not blocked, nothing is posted, as in L1 (inferred).
- Workload bound: one probe of each kind. Exhaustion action: `record the gap and continue`.
- Completion evidence: Hari's comment on the issue with the outcome.
- Gate it blocks: none; D3 to D5 are accepted by name.

Running `scripts/tests/test_codex_mention_guard.py` in CI is optional and deferred. It is not on the verdict path. It needs a step in `.github/workflows/dotnet-verification.yml` and its committed copy, if one exists, under AGENTS.md hard safety rule 8, which is a workflow change outside this issue's scope. Responsible: a later issue, if Hari wants one. Until then, acceptance 1 is the check.

## Plan-check answers

(a) Effort that scales with a number unknown at planning time: none. The test cases are a fixed list of 71. The review rounds follow docs/agents/pull-requests.md rule 8's budget. L1 and L2 are one probe each.

(b) Where the plan is stricter than its authority (no parent plan exists; the authority is the issue body, the decision and rule 10), and why:
1. Detection is case-insensitive and matches inside longer words and addresses, such as `@codex-bot` or `x@codex.io`. Why: the issue says "in any form", and a false block costs one rewrite.
2. Edits are blocked even when the new body is an allowed body on a pull request (R3). Why: posting a new comment is the documented route, and an edit target needs a second lookup.
3. A pull request write with the allowed body is blocked when the command or tool input contains a second mention (R5, R11). Why: rule 10 permits the mention only as the command.
4. Unknown targets, including GraphQL, are blocked when the mention appears (R6, R10). Why: the script cannot tell issue from pull request without parsing GraphQL.
5. A Bash GitHub write whose body cannot be read is blocked whether or not it holds the mention (R9). Why: the issue asks how unreadable bodies are handled, and failing closed is the only handling that keeps rule 10.
6. A failed lookup blocks (R6). Why: the same.
7. Issue bodies are covered (`issue_write`, `gh issue create`, `gh issue edit`, `POST` and `PATCH` on `repos/<o>/<r>/issues`), though rule 10 names issue comments. Why: the connector's behaviour on issue bodies is not known. Adopted by [decision 7254982568](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7254982568) point 2.
8. A Bash GitHub write whose body or body file comes from a shell expansion is blocked whether or not it holds the mention (R12b), and a prefixed `gh` call with the mention is blocked (R12a). Why: the script cannot know the expanded text.
9. A command with two GitHub writes and the mention blocks with `codex-mention-form` (R12d), even where one write is an allowed review command.

(c) Tests or checks that depend on code, data or behaviour neither on `main` nor in the pull request: the script depends on each client's hook contract (input fields, exit 2 blocks, stderr as the reason), checked against the Claude Code hooks reference and the Codex "Hooks" page, both read 2026-11-29; on gh's flag semantics, checked against `gh --help` of gh 2.89.0; and on the GitHub MCP tool names and parameters, checked against the tool definitions in this session. The tests stub `gh` and feed JSON directly, so none of them depends on a deployed component. What no test covers is D1 to D6, accepted by name in [decision 7254982568](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7254982568) point 3.

## Size estimate

Estimate, made 2026-11-29 from the length of the existing hook and script test files and the test map: 5 files; about 340 added lines in the script, about 490 in the test suite, 12 in `.claude/settings.json`, 20 in `.codex/hooks.json`, 1 changed line in `AGENTS.md`; about 860 changed lines in all. Size is reported, not enforced.

## Sources

- Issue #646 body and decisions 7253626276, 7254982568 and 7255264168, read 2026-11-29.
- AGENTS.md hard safety rules 10 and 12 and "GitHub issues and pull requests", at the base commit.
- Claude Code hooks reference, https://code.claude.com/docs/en/hooks, read 2026-11-29 through a fetch subagent: "PreToolUse hooks receive `tool_name`, `tool_input`, and `tool_use_id`" ("PreToolUse input"); "The message that comes with the block is your hook's stderr" and "Claude receives the hook's stderr as the tool's error" ("Exit code 2"); "Exit code 1 without valid JSON output is a non-blocking error ... If your hook is meant to enforce a policy, use `exit 2`" ("Other exit codes"); "On `PreToolUse`, a timed-out `command`, `http`, or `mcp_tool` hook doesn't block the tool call" ("Timeouts"); a matcher with other characters is a "JavaScript regular expression, unanchored", "wrap the pattern in `^` and `$`", and "MCP tools follow the naming pattern `mcp__<server>__<tool>`" ("Matcher patterns", "Match MCP tools"); Bash `tool_input` field `command`. No last-updated date is shown.
- Claude Code hooks reference, "Block the action when a hook fails" and "Timeouts", read 2026-11-29 through a fetch subagent: "To block the action instead, set `"onFailure": "block"` on a `command`, `http`, or `mcp_tool` hook. Requires Claude Code v2.1.295 or later."; failures include "**Can't start**", "**Exit code other than 0 or 2**" and "**Timeout**"; "On `PreToolUse`, a timed-out `command`, `http`, or `mcp_tool` hook doesn't block the tool call, except for hooks whose failure blocks the action."
- Claude Code hooks guide, https://code.claude.com/docs/en/hooks-guide, read 2026-11-29 through the same subagent: "a hook's `"deny"` holds in every permission mode" and the note that "a mod can approve a call your `PreToolUse` hook blocked" ("Hooks and permission modes"). That the exit-2 block holds in every permission mode as the `deny` decision does is inferred, not stated in the quoted text.
- Codex "Hooks", https://learn.chatgpt.com/docs/hooks (https://developers.openai.com/codex/hooks redirects there), read 2026-11-29 through a fetch subagent: hook files include "Trusted project: `.codex/hooks.json`"; "Codex checks `.codex` directories from the project root to the working directory and loads hooks only from trusted project layers"; "Before a non-managed hook can run, Codex requires you to review and trust the exact hook definition"; "Codex records trust against the hook's current hash, so new or changed hooks are marked for review and skipped until trusted"; events sit under a top-level `"hooks"` object ("Config shape"); "`timeout` is in seconds"; "Every command hook receives one JSON object on `stdin`"; PreToolUse input includes `tool_name`, `tool_use_id` and `tool_input`, and "`Bash` and `apply_patch` use `tool_input.command`"; MCP tools are matched by names "such as `mcp__filesystem__read_file`"; shell commands and unified exec match as `Bash` ("Tool coverage"); "You can also use exit code `2` and write the blocking reason to `stderr`" ("PreToolUse"); "For Bash commands and `apply_patch`, `updatedInput` must include a string `command` field"; "Treat tool hooks as a useful guardrail, not a complete enforcement boundary."; cloud orchestration "supports only Global MCP hooks"; "`commandWindows` is an optional Windows-only command override". Hooks are on by default ("Hooks are enabled by default."). No last-updated date is shown. Part of the page's introduction reached this session only as a model summary and is not relied on.
- `gh api --help`, `gh issue --help`, `gh pr --help` and `gh issue|pr <subcommand> --help`, gh 2.89.0, run 2026-11-29: "ALIASES gh issue new", "ALIASES gh pr new", and the `GH_REPO` placeholder sentence quoted under "Gaps".
- GitHub REST, "REST API endpoints for issues", https://docs.github.com/en/rest/issues/issues, read 2026-11-29: "You can identify pull requests by the pull_request key." and `GET /repos/{owner}/{repo}/issues/{issue_number}`.
- GitHub REST, "REST API endpoints for issue comments", https://docs.github.com/en/rest/issues/comments, read 2026-11-29: "Every pull request is an issue, but not every issue is a pull request."; `POST /repos/{owner}/{repo}/issues/{issue_number}/comments`; `PATCH /repos/{owner}/{repo}/issues/comments/{comment_id}`.
- GitHub REST, "REST API endpoints for pull request reviews", https://docs.github.com/en/rest/pulls/reviews, read 2026-11-29: `POST /repos/{owner}/{repo}/pulls/{pull_number}/reviews`.
- GitHub MCP tool definitions as they appeared in this session, 2026-11-29: tool metadata, not official documentation.
- Claude Code hooks guide, https://code.claude.com/docs/en/hooks-guide, read 2026-11-29 through a fetch subagent: "To disable hooks, set `"disableAllHooks": true` in your settings file." ("Configure hook location"); "Hooks in your user, project, and local settings files don't run and aren't listed" under `allowManagedHooksOnly` ("/hooks shows no hooks configured").
- Codex "Environment variables", https://learn.chatgpt.com/codex/config-file/environment-variables, read 2026-11-29 through a fetch subagent: `CODEX_HOME`, default `~/.codex`, "Sets the root for Codex state, including config, auth, logs, sessions, skills, and standalone package metadata." ("Core locations"). It is named in R16 and X15 only as an example of a Codex variable.
- Documentation tools used: web-fetch subagents for the code.claude.com, learn.chatgpt.com and docs.github.com pages, and the local `gh` help. No Kafka, librdkafka, Confluent.Kafka or Event Hubs behaviour is relied on.

## Open questions for Hari

None. [decision 7254982568](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7254982568) answered Q1 to Q6 of r3, and [decision 7255264168](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7255264168) answered the handoff on r4.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope: for example a failure name, either settings entry, a matcher, the AGENTS.md sentence, the classification tables, the test map's inputs or expected values, or the list of files.
