# Issue 996: desktop-session-reuse contract-grade plan

This plan lets a control session in the Claude desktop app reuse the planning session for a plan revision, by naming a desktop way to read each of the seven existing conditions. It adds that text to one governance file, and one small script that reads the local transcript for the two conditions the desktop tools cannot show. The cloud conditions keep their exact text, and Hari approves the plan and merges the pull request.

Revision: r2
Base commit: `f66bb9bc98d3b1e7d2a99db47b2bb874db758db2` (`main`, 2026-12-23)
Plan branch: `claude/996-plan`
Pull request name: `desktop-session-reuse` (one pull request, no split)
Planning model: `claude-opus-5-6` (CLAUDE.md "Model bindings", Plan drafting row)

Terms. A transcript is the JSONL file (one JSON record per line) that Claude Code keeps for a session on the local disk. Compaction is when Claude Code replaces older conversation with a summary, after which the session no longer holds the text it read. A main record is a transcript record that has a `uuid` and whose `isSidechain` is `false`. The text of a record is its `message.content` when that is a string, or the `text` of its blocks of type `text`, one per line, when that is a list.

## Goal and authority

Authorities, in creation order:

1. The body of [issue 996](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/996), sections `Outcome` and `Acceptance criteria`. The rest of the body is context.
2. Tool: Claude Code, [comment 8008012366](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/996#issuecomment-8008012366).
3. Item approval: `ready-for-agent` applied by `haripraghash` at 2026-12-23T20:38:50Z (event 40483790177).
4. [Decision 8008167113](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/996#issuecomment-8008167113), which chooses option A of [comment 8008105690](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/996#issuecomment-8008105690): allow reuse, keep all seven conditions, read conditions 4 and 7 from the local transcript, make a renamed or missing compaction record fail, and leave the cloud conditions and the fresh-context plan check unchanged.

Quoted from the issue body:

> ## Outcome
>
> For a plan revision, a control session in the desktop app can tell from the written rule whether to reuse the planning session or start a new one, and the answer follows from a deliberate choice rather than from field names that the desktop app does not have.
>
> ## Acceptance criteria
>
> - For each condition, the rule says how a desktop control session establishes it, or says that desktop sessions are not reused.
> - If desktop reuse is allowed, one recorded desktop case shows every condition read, with its value.
> - If desktop reuse is allowed, a condition that the desktop app cannot show is named, with the reason why reuse is still safe without it or why its absence prevents reuse.
> - A value that cannot be read still counts as a failed condition.
> - The conditions for cloud sessions are not loosened.
> - The plan check still runs in a fresh context.

## Scope

Files allowed to change:

| File | Change |
|---|---|
| `docs/agents/factory-control.md` | The block of C1 inserted in "Plan revisions". Nothing else. |
| `scripts/planning-session-transcript.py` | New script (C2). |
| `scripts/tests/test_planning_session_transcript.py` | New tests (test map). |
| `.github/workflows/dotnet-verification.yml` | One step added to the job `dotnet-verification` (C3). Nothing else. |
| `infra/scripts/phase/tests/test_workflow.py` | In `B10AbruptWorkflowTests`, the `BASE_WORKFLOWS` value for that workflow and the comment above the dictionary (C4). Nothing else. |
| `docs/engineering/startup-budgets.md` | The three `control-session` budgets (C5). Nothing else. |

Paths that must not change: `.agents/skills/control-session/SKILL.md` (its "Plan revisions" cites the rule and stays correct), `AGENTS.md`, `CLAUDE.md`, `results/`, `scenarios/`, every other workflow, and every file not in the table.

This plan defers nothing, so it has no `Deferred work` section. The recorded desktop case (R10) is made before merge.

## External contracts

### C1. The rule text

Inserted in `docs/agents/factory-control.md` "Plan revisions", between the paragraph that starts "A value that cannot be read counts as a failed condition." and the paragraph that starts "The reused session runs the `plan-pr` skill again.":

```text
**Desktop readings.** A planning session whose ID starts with `local_` runs in the Claude desktop app, where the tools and fields above do not exist. For that session the control session reads the same seven conditions as follows; for every other session it reads them as written above. Basis: [#996](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/996), [decision 8008167113](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/996#issuecomment-8008167113) and Hari's approval of its plan.

1. The control session started that session itself, for the `plan-pr` skill on this issue, and the `parentSessionId` that `get_session` reports for it equals the `sessionId` that `get_session` reports for `self`.
2. The last message that `list_events` returns for it is an `[assistant]` message that names the commit SHA that the current plan comment names, in full or as a prefix of at least 7 characters.
3. `get_session` reports for it `isRunning` `false`, a `state` of `idle`, `unread` or `needs_input`, and the same `permissionMode` as for `self`; and `ListAgents` shows its title in exactly one `interactive` row, marked `idle`. `get_session` reports `permissionMode` only to the session that started the other one, which condition 1 requires; when the field is absent, this condition fails.
4. The `model` that `get_session` reports for it is the plan-drafting model in CLAUDE.md "Model bindings", and the `last-model` row of the script below is `pass`.
5. `get_usage` reports for it `context.status` `ok` and a `context.tokensUsed` below 50 percent of `context.contextWindow`.
6. Condition 6 above holds, with the same command.
7. The `compaction` row of the script below is `pass`.

The script is `git show origin/main:scripts/planning-session-transcript.py | python3 -I - --issue <issue> --plan-commit <SHA> --model <plan-drafting model>`, run after the `git fetch` of condition 6, with the full SHA that the current plan comment names. Conditions 4 and 7 both fail unless its `transcript` row is `pass`. It reads the session's local transcript file, whose format "is internal to Claude Code and changes between versions" ([Manage sessions](https://code.claude.com/docs/en/sessions), read 2026-12-23). So it never reads the absence of a compaction record as proof: it passes only when the file also shows an unbroken conversation, and a renamed or missing record fails. When the script fails after a Claude Code update, start new planning sessions; do not work around it.

No desktop field states that a session accepts messages. The equal `permissionMode` covers the hold that the `SendMessage` description names, and the send result covers the rest. The control session sends with `SendMessage` to the `local_` ID, straight after these readings. `delivery: delivered` means the turn started. After an error or `delivery: undelivered`, it starts a new planning session. After any other result it neither sends again nor starts another planning session, because two sessions must not revise one plan; it reads the session with `list_events`, and when the turn has not started it asks Hari. The `## Control action` comment gives the value read for each of the seven conditions.
```

The paragraph before the block already says that a value that cannot be read counts as a failed condition, and it governs the desktop readings too. So do the fallback for a turn that ends without a new plan commit or handoff, and the sentence that the plan check is a new fresh-context subagent.

### C2. The script

`scripts/planning-session-transcript.py`, Python 3.12 standard library only, read-only, no network.

Arguments, all required except the last:

| Argument | Value |
|---|---|
| `--issue` | issue number, digits only |
| `--plan-commit` | 40 lowercase hexadecimal characters |
| `--model` | the expected model ID, not empty |
| `--projects-dir` | directory that holds the project folders. Default: `projects` under `CLAUDE_CONFIG_DIR` when that variable is set and not empty, else under `~/.claude` |

Selection. A candidate is a file `<projects-dir>/*/*.jsonl` whose first record of type `user` has a text line that contains `plan-pr` and the issue number as a whole number. A file whose first `user` record cannot be read is not a candidate. A candidate is selected when its last main record of type `assistant` holds text that names the plan commit: a run of 7 to 40 lowercase hexadecimal characters, with no letter or digit directly before or after it, that is a prefix of the SHA.

Output: always these three rows on standard output, in this order, each `NAME<tab>pass|fail<tab>DETAIL`. The script prints no conversation text and no directory path.

| Row | `pass` when | DETAIL |
|---|---|---|
| `transcript` | every candidate can be read and exactly one is selected | the file name on `pass`; on `fail`, `unreadable` when a candidate cannot be read as UTF-8 JSON records, else `none` or `ambiguous` |
| `last-model` | `message.model` of the last main `assistant` record equals `--model` | that model; `unread` when the `transcript` row fails or the value is not a string |
| `compaction` | no check below fails | `none` on `pass`; `unread` when the `transcript` row fails; else the name of the first failing check |

The compaction checks, in order:

1. `known-record`: a record has `subtype` `compact_boundary`, a true `isCompactSummary`, or a `compactMetadata` key.
2. `broken-chain`: following `parentUuid` from the last main record does not end at the first main record with a `parentUuid` that is present and null. A missing key, a parent that is not in the file, and a loop all fail.
3. `no-tokens`: a main `assistant` record lacks a non-negative integer in any of `input_tokens`, `cache_creation_input_tokens` and `cache_read_input_tokens` of `message.usage`, or their sum is 0.
4. `token-drop`: that sum is lower for a main `assistant` record than for an earlier one, in file order.
5. `later-user-record`: a main record of type `user` follows the last main `assistant` record.

Exit codes: 0 when all three rows are `pass`; 1 when any row is `fail`; 2 for a usage error, with standard output empty.

### C3. The workflow step

Inserted in the job `dotnet-verification` (check name `.NET verification`), directly before the step `Test the cold review reading wrapper`, with no `if`, `env` or `continue-on-error` key:

```yaml
      - name: Test the planning session transcript reader
        run: python3 -I -m unittest discover -s scripts/tests -p test_planning_session_transcript.py -v
```

### C4. The pinned workflow hash

The `BASE_WORKFLOWS` value becomes the SHA-256 of the final workflow bytes. With C3 applied to the base commit it is:

```text
05dd2f99dfe6db14aaba6014cd2a575e4e61e29710034bdd27002901288efd4c
```

In the comment above the dictionary, the ending `, and the hook guard tests of issue #994.` becomes `, and the hook guard tests of issue #994, and the planning session transcript reader tests of issue #996.`

### C5. The startup budgets

The `control-session` budgets become the values `python3 -I scripts/startup-bytes.py measure --rev HEAD` reports. With C1 applied to the base commit they are `claude-code` 81391 (from 78165), `codex` 75795 (from 72569) and `antigravity` 81620 (from 78394).

## Requirements

- R1. WHEN a planning session's ID starts with `local_`, THEN the rule names one desktop reading for each of the seven conditions.
- R2. WHEN the planning session's ID does not start with `local_`, THEN the existing conditions apply with their text byte for byte unchanged.
- R3. WHEN a transcript holds a compaction record under a name this plan knows, THEN the `compaction` row fails with `known-record`.
- R4. WHEN that record is renamed or absent, THEN the `compaction` row fails with `broken-chain`, or with `token-drop` where the parent links were also repaired.
- R5. WHEN a field that the script needs is renamed or missing, THEN a row fails. No row passes on a missing field.
- R6. WHEN no transcript matches, more than one matches, or any candidate cannot be parsed even when another is selected, THEN all three rows fail.
- R7. WHEN the last reply came from a model other than `--model`, THEN the `last-model` row fails and names that model.
- R8. WHEN an argument is missing or malformed, THEN the script exits 2 with empty standard output.
- R9. WHEN `.NET verification` runs, THEN it runs the script's tests, and a failing test fails the required check.
- R10. WHEN the pull request's head is final and before Hari merges it, THEN the control session of issue 996 reads all seven desktop conditions for a planning session it started, running the script from the pull request's head commit. It posts one `## Control action` comment on the issue with the value of each condition, and the pull request description links it. A value that fails its condition is recorded as it is: the criterion asks for a recorded case, not for a reuse. IF a value cannot be read, for example because `get_usage` reports the context as unavailable or the session was archived, THEN the comment says so and that condition fails, and the control session records a further case, with another planning session it started where needed, until one case holds a value for every condition. The implementer's handoff asks for this step, and until the comment exists the pull request is not ready for Hari to merge.
- R11. WHEN `main` has moved and the workflow, the comment of C4 or a counted file of C5 differs from the base commit, THEN the implementer makes the same insertions in the new text, recomputes the hash and the budgets by script, and records each new value and its reason in the PR implementation notes. IF the paragraphs that C1 names, or the step that C3 names, no longer exist, THEN it stops and hands off.

## Invariants and safety rules

- Existing workflow triggers do not change (AGENTS.md hard safety rule 8). The new step has no Azure identity, secret or network use.
- Transcripts hold private conversation text. The script prints only the three rows. No transcript, excerpt or local path is committed or posted. Test fixtures are synthetic and written by the test.
- The script writes nothing. It never changes a session.
- Standing fixture rule: if an existing test's fixture is rejected by a new check, the implementer either (a) changes the fixture so that it passes, keeping every assertion and the boundary the test exercises, or (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what this plan's checks produce. It never removes a case, loosens an assertion or changes a check. The PR implementation notes list each change with the check that forces it. The C4 hash and the C5 budgets are the only expected values known to change, and both are case (b).
- ASCII punctuation only in every added line.

## Test map

Tests are in `scripts/tests/test_planning_session_transcript.py`. Each runs the script as a subprocess with `python3 -I` and a temporary `--projects-dir`, with `--issue 996`, `--plan-commit 0123456789abcdef0123456789abcdef01234567` and `--model claude-opus-5-6` unless stated.

The base fixture is one file, `p/s.jsonl`, with these records, each with `isSidechain` false:

| `uuid` | `parentUuid` | Record | Tokens (input, cache creation, cache read) |
|---|---|---|---|
| `u1` | null | `user`, text lines `Task:` and `Use the plan-pr skill on issue 996.` | |
| `a1` | `u1` | `assistant`, model `claude-opus-5-6`, text `working` | 10, 90, 900 |
| `u2` | `a1` | `user`, text `go on` | |
| `a2` | `u2` | `assistant`, model `claude-opus-5-6`, text ``Plan at `01234567`.`` | 10, 90, 1900 |
| `s1` | `a2` | `system`, `subtype` `stop_hook_summary` | |

The compacted fixture adds a `system` record `c1` with `subtype` `compact_boundary`, `parentUuid` null and `logicalParentUuid` `a1` between `a1` and `u2`, sets `u2`'s parent to `c1`, and sets `a2`'s tokens to 10, 90, 200.

Expected rows are given as `transcript` / `last-model` / `compaction`. "ok" for the first two means `pass s.jsonl` and `pass claude-opus-5-6`.

| Req | Test | Input | Expected |
|---|---|---|---|
| R3 | `test_clean_session_passes` | Base fixture; and, separately, with `u1`'s content as a list of one `text` block | exit 0; ok / ok / `pass none` |
| R3 | `test_known_compaction_record_fails` | Compacted fixture; and, separately, the base fixture with `isCompactSummary` true on `u2`, and with a `compactMetadata` key on `s1` | exit 1; ok / ok / `fail known-record` |
| R4 | `test_renamed_record_fails` | Compacted fixture, `c1` `subtype` `history_folded` | exit 1; ok / ok / `fail broken-chain` |
| R4 | `test_removed_record_fails` | Compacted fixture without `c1` | exit 1; ok / ok / `fail broken-chain` |
| R4 | `test_renamed_and_relinked_record_fails` | As renamed, and `c1` `parentUuid` `a1` | exit 1; ok / ok / `fail token-drop` |
| R4 | `test_token_boundary` | Base fixture, `a2` tokens 10, 90, 900 (equal to `a1`); then 9, 90, 900 | exit 0, `pass none`; then exit 1, `fail token-drop` |
| R4 | `test_later_user_record_fails` | Base fixture plus a `user` record `u3` with parent `s1` | exit 1; ok / ok / `fail later-user-record` |
| R5 | `test_renamed_parent_field_fails` | Base fixture, `parentUuid` renamed on every record | exit 1; ok / ok / `fail broken-chain` |
| R5 | `test_renamed_token_field_fails` | Base fixture, `cache_read_input_tokens` removed from `a2` | exit 1; ok / ok / `fail no-tokens` |
| R5 | `test_renamed_uuid_field_fails` | Base fixture, `uuid` removed from every record | exit 1; `fail none` / `fail unread` / `fail unread` |
| R5 | `test_missing_sidechain_field_fails` | Base fixture, `isSidechain` removed from every record | exit 1; `fail none` / `fail unread` / `fail unread` |
| R5 | `test_missing_model_fails` | Base fixture, `model` removed from `a2` | exit 1; ok / `fail unread` / `pass none` |
| R6 | `test_no_transcript_fails` | Empty directory; and the base fixture with `--issue 99` | exit 1; `fail none` / `fail unread` / `fail unread` |
| R6 | `test_two_transcripts_fail` | Base fixture in `s.jsonl` and `t.jsonl` | exit 1; `fail ambiguous` / `fail unread` / `fail unread` |
| R6 | `test_bad_line_fails` | Base fixture plus a line `{`; and, separately, that file as `t.jsonl` beside the base fixture in `s.jsonl` | exit 1; `fail unreadable` / `fail unread` / `fail unread` |
| R6 | `test_commit_prefix_boundary` | `a2` text `Plan at 0123456.`; then `Plan at 012345.` | exit 0; then exit 1 with `fail none` / `fail unread` / `fail unread` |
| R7 | `test_other_model_fails` | Base fixture, `--model claude-opus-5-5` | exit 1; ok / `fail claude-opus-5-6` / `pass none` |
| R8 | `test_usage_errors` | No arguments; `--plan-commit 01234567`; `--issue x`; `--model` with an empty value | exit 2, empty standard output |
| C2 | `test_default_directory` | No `--projects-dir`, `CLAUDE_CONFIG_DIR` set to a temporary directory whose `projects` holds the base fixture | exit 0 |
| R1, R2 | `git diff --numstat f66bb9bc -- docs/agents/factory-control.md`, and a script that compares the inserted text with C1 | Final head | No removed line; inserted text equals C1 |
| R9 | Hosted log of the pull request's `.NET verification` job | Final head | The C3 step name, a `Ran 19 tests` line, job success |
| R9 | `test_workflow.B10AbruptWorkflowTests` | Final workflow | `OK`; before the C4 edit the same class fails on the hash |
| R10 | The control session's comment | Final head | Seven conditions, each with its value |

A scratch prototype of the script produced the expected rows and exit codes of every script test above on 2026-12-23.

## Deployment assumptions

Reads of 2026-12-23 on Hari's Mac, by the planning session. Transcripts were read by script for record types, links, model names and token counts. All were of finished or running local sessions, not under load.

- A1. The chain and token checks separate compacted from other sessions. Shown by a read of the 106 transcripts of this repository's sessions, written by Claude Code 2.1.335 to 2.1.355: 29 hold a `compact_boundary` record and 77 do not. In all 77 the chain is whole and the token sum never drops. In all 29 the chain is cut and the token sum drops. With the record deleted, the chain is broken in all 29. With it renamed and relinked to its `logicalParentUuid`, the chain check alone passes 17 of the 29, which is why the token check exists.
- A2. The prototype reads real planning sessions as intended. The planning session of issue 978 (plan commit `b8922d25`) passes all three rows. The one of issue 1001 (`0559c8a6`) fails with `known-record`. Three others, of issues 966, 970 and 978, fail `last-model` with `claude-opus-5-5`. One run over 150 transcripts took 0.13 s.
- A3. The desktop tools return the fields that C1 names. Shown by one call each: `get_session` on this planning session (`parentSessionId`, `model`, `isRunning`, `state`, `permissionMode`) and on the one of issue 1001 (`state` `needs_input` with `isRunning` false, after a finished handoff); `get_usage` on the latter (`context.status` `ok`, `tokensUsed` 178879, `contextWindow` 1000000); `list_events` (last message `[assistant]`, naming the commit by 8 characters); `ListAgents` (row marked `interactive` and `idle`). The result for issue 1001 has no `permissionMode`, because the caller was not the session that started it: the tool description says that the field is "reported for this session and sessions this session started only". The stored `get_session` results in the local transcripts agree. All 20 results that a session read for one it started hold the field, with `state` `idle`, `unread` and `working`. The 2 results read by another session, both for issue 1001, do not. No stored result shows a parent reading a session in state `needs_input`. If the field were absent there too, condition 3 would fail and a new planning session would start. A field that is later renamed cannot be read, so its condition fails.
- A4. `SendMessage` to a `local_` ID reports `delivery: delivered` with "its turn has started on it", `queued`, or, once, `undelivered` with `success` false. Shown by results stored in local transcripts. `unconfirmed` is stated only by the description of the older `send_message` tool. C1 treats every result other than `delivered`, `undelivered` and an error the same way.
- A5. A compaction that leaves no sign that the script checks would pass. See question 1.

## Plan-check questions

- (a) The script reads the first `user` record of every local transcript, and whole files only for candidates. The number of files is not known in advance. It needs no cap: 150 files took 0.13 s (A2), and the script starts no other work. No other step scales.
- (b) Stricter than option A in three places, each to meet an acceptance criterion or point 3 of the decision. Condition 3 also asks for equal `permissionMode`, because the `SendMessage` description says that a session in a different permission mode holds messages for its user. `ListAgents` must show exactly one matching row, because titles are not unique. The script checks three signs besides the record name, because the decision requires a renamed or missing record to fail. Condition 2 accepts a commit prefix of 7 or more characters for desktop sessions only, because their final messages abbreviate it (A3). This plan adds a script although option A does not name one: a rule that a reader applies by hand to a file of several megabytes could not be tested for the renamed case.
- (c) The tests use synthetic fixtures. Their shape was checked against real transcripts (A1, A2). The tool fields are A3 and A4.
- (d) Routes, at the base commit:
  - `.NET verification`: `.github/workflows/dotnet-verification.yml` lines 234 to 347, `if: always()` at line 237. The new step sits among the test steps at lines 298 to 321, which have no `if`. The job's `timeout-minutes` is 20 (line 239); in run 51415384030 on 2026-12-23 job 158877182053 took 113 seconds.
  - Startup read budgets: `scripts/startup-bytes.py check` in the same job. It fails unless C5 is applied; `test_startup_bytes.py` passed with C1 applied in a scratch clone.
  - Tests that read this workflow: `test_docs_skip_gate.py` lines 251 to 310, `test_gate_route.py` lines 391 to 484, `test_azure_trigger_gate.py` lines 488 to 502, `test_check_verifier_tests.py` lines 667 to 684, `test_mutation_gate_inputs.py` lines 618 to 640, `test_run_mutation_tests.py` lines 232 to 242 and `test_codex_review_gate.py` lines 1287 to 1310. None pins the pair of steps that C3 separates. All seven were run on macOS with C1, C3 and C4 applied to a scratch clone. Five passed. `test_check_verifier_tests.py` (`test_t68_unsupported_path_names`) and `test_mutation_gate_inputs.py` (`test_t14b_merge_group_uses_first_parent`, `test_t16_working_tree_is_ignored`) failed, and the same three tests failed on the unchanged base commit. The hosted job that runs them passed in run 51415384030.
  - `Lifecycle verification`: it reaches the hash test through `infra/scripts/tests/test_phase_bridge.py`. `B10AbruptWorkflowTests` passed with C4 applied. `infra/scripts/lifecycle/check-offline.sh` line 89 pins the triggers, which do not change. `actionlint` accepted the changed workflow.
  - `infra/scripts/tests/test_tools_offline.py` lines 78 and 146 read this workflow's triggers and the installer steps of two other jobs, which do not change. It has the same 5 local failures on macOS with the change and on the base commit; the hosted `Lifecycle verification` job passed in run 51415384030. `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py` lines 78 to 91 read the job `mutation-qualification` and the aggregate's `name` and `needs`, which do not change; its `RequiredCheckIntegrationTests` passed.
  - Gates G2, G3 and G4 judge the verifier tests, the mutation inputs and the build files. The plan changes none of them.
  - `Codex review gate`: its job text does not change.
  - Merge queue: `GET /repos/{owner}/{repo}/rules/branches/main`, read 2026-12-23, lists `.NET verification`, `Lifecycle verification` and `Codex review gate` as required checks. The workflow runs on `merge_group`.
- (e) Inputs of the checks this plan adds:
  - The script's rows judge the transcript. `--issue`, `--plan-commit` and `--model` come from the control session, the plan comment on GitHub and CLAUDE.md, not from the transcript. Field names, `compact_boundary` and the prefix length are constants in the script. The chain's start and end and the earlier token sums are read from the transcript itself. That cannot accept a compacted session with one or two signs hidden, because each check fails alone: `test_renamed_record_fails`, `test_removed_record_fails` and `test_renamed_and_relinked_record_fails` show it. All signs hidden at once is question 1.
  - The desktop conditions 1 to 3 and 5 compare tool output about the planning session with the control session's own ID and permission mode, the plan comment, and constants in the rule. Condition 5 compares two fields of one tool result, as the cloud condition does.
  - The C3 step reads the script and its test file; expected values are literals in the test file. The C4 hash and the C5 budgets are literals compared with file bytes.
- (f) none. The plan deletes no rule text from a file that docs/engineering/startup-budgets.md lists.

## Acceptance commands

Run on the pull request head. Put the output of 1 to 6 in the pull request description.

1. `python3 -I -m unittest discover -s scripts/tests -p test_planning_session_transcript.py -v`. Expected: `Ran 19 tests`, `OK`.
2. `python3 -I scripts/startup-bytes.py check --rev HEAD`. Expected: exit 0.
3. `cd infra/scripts/phase/tests && python3 -m unittest test_workflow.B10AbruptWorkflowTests` with PyYAML installed. Expected: `OK`.
4. `git diff --numstat origin/main...HEAD`. Expected on an unmoved base: `2 0` for the workflow, `2 2` for `test_workflow.py`, `3 3` for `startup-budgets.md`, and 0 removed lines for `factory-control.md`.
5. The C1 comparison script of the test map. Expected: equal.
6. `npm run check:docs`. Expected: no warning on a changed line.
7. After the push, link the hosted `.NET verification` job and its `Ran 19 tests` line.
8. Link the control session's comment of R10.

## Size estimate

Estimate, 2026-12-23, from the scratch prototype (48 dense lines) and the fixture count: about 6 files and 400 changed lines, of which about 120 are the script and 250 its tests.

## Sources

- Transcript location, `CLAUDE_CONFIG_DIR`, and the statement that the entry format "is internal to Claude Code and changes between versions" and that scripts that parse it "can break on any release": https://code.claude.com/docs/en/sessions, section "Where transcripts are stored", read 2026-12-23 with WebFetch.
- Retention of transcripts: https://code.claude.com/docs/en/claude-directory, "Cleaned up automatically", read the same day. A deleted transcript gives `none`, so it fails.
- Those pages do not state what compaction does to the file, or that desktop sessions write to the same path. Both rest on the reads A1 and A2.
- Tool names, fields and hold behaviour: the desktop app's own tool descriptions and results, read 2026-12-23. This is tool output, not official documentation.
- The rule and its basis: `docs/agents/factory-control.md` "Plan revisions"; [issue 690 decision and approval](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/690).

This plan relies on no Kafka, Confluent.Kafka or Azure behaviour.

## Reading list

```reading-list
base f66bb9bc98d3b1e7d2a99db47b2bb874db758db2
change docs/agents/factory-control.md
change scripts/planning-session-transcript.py
change scripts/tests/test_planning_session_transcript.py
change .github/workflows/dotnet-verification.yml
change infra/scripts/phase/tests/test_workflow.py
change docs/engineering/startup-budgets.md
section docs/agents/factory-control.md heading Plan revisions
section .github/workflows/dotnet-verification.yml lines 1-14
section .github/workflows/dotnet-verification.yml lines 234-347
section infra/scripts/phase/tests/test_workflow.py lines 862-877
section docs/engineering/startup-budgets.md lines 432-535
section docs/engineering/documentation-checks.md heading Startup read budgets
section .agents/skills/control-session/SKILL.md heading Plan revisions
section CLAUDE.md heading Model bindings
section scripts/tests/test_docs_skip_gate.py lines 251-310
section scripts/tests/test_gate_route.py lines 385-484
section scripts/tests/test_azure_trigger_gate.py lines 486-502
section scripts/tests/test_check_verifier_tests.py lines 667-684
section scripts/tests/test_mutation_gate_inputs.py lines 618-640
section scripts/tests/test_run_mutation_tests.py lines 232-242
section scripts/tests/test_codex_review_gate.py lines 1286-1312
section infra/scripts/tests/test_phase_bridge.py lines 1-9
section infra/scripts/tests/test_tools_offline.py lines 74-84
section infra/scripts/tests/test_tools_offline.py lines 145-160
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py lines 77-91
section scripts/startup-bytes.py lines 1-40
section infra/scripts/lifecycle/check-offline.sh lines 80-95
section docs/agents/factory-implementation.md heading Ruleset
section AGENTS.md heading Hard safety rules
```

## Open questions for Hari

1. Do you accept, by name, the risk of a compaction that no check sees? A future Claude Code version would have to rename the compaction record, keep the parent links whole, and hide the drop in prompt tokens, all at once; or compact after the last reply, with a renamed record that is not a `user` record and whole links. Then a compacted session would pass condition 7. The records of this repository cannot show how a future version writes the file; the reads of A1 found no such case in 29 compacted sessions. Recommendation: accept it. The harm is bounded, because the reused session re-reads the files when its context no longer holds them (existing rule text), the revision still gets a fresh-context plan check, and you still approve or merge as before.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope, and in the case R11 names.
