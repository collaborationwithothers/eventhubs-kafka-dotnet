# Contract-grade plan: thread-chain (issue #873)

Revision 2. It applies plan check 7651909136: blocking finding 1 (two more raw-log counts, in deployment assumption 3) and blocking finding 2 (the `--workdir` prerequisite), and the non-blocking reading-list finding. It also records a third count taken for finding 1: messages with role `system` inside `messages` (deployment assumption 5, open question 2). The check's P2 findings are adopted into the test map.

The local usage analyzer could not read the 2026-12-12 measured session correctly: it exited 5 with both its field check and its rank check failed (gap comment 7651733771). The cause is the analyzer, not the session. This plan adds one pull request, `thread-chain`, with the three fixes Hari named in decision 7651735669: count the Code tab main thread (`query_source` `sdk`), require the tool result size only on a successful tool call, and rebuild each request's full context by following its message-thread chain. After it merges, the same session is read back again.

## Goal and authority

- **Issue:** #873. **Pull request name:** `thread-chain`, one pull request: the analyzer and its test.
- **Base commit:** `main` at `e7cfa7ba3f466ae352645b396a01eaaf82642757` (pull request #889 merged).
- **Authorities, in creation order** (catch-up by `python3 scripts/issue-context.py catchup --issue 873 --role planning`, `complete: true`, refreshed before this plan with no unread change; `python3 scripts/decision-log.py --issue 873`, exit 0; no comment needs a thumbs-up, because no `parchwell-scenarios` run is involved):
  1. Issue body and decisions 7596614339, 7617694530, 7618689353, 7619497820, 7627227897 and 7628397078: the route and the analyzer's design. Decision 7628397078 point 2 sets the main-thread count `main_raw_requests` and the rule that a 0 is not completion.
  2. Approval 7629162798 of `claude-local-stream` Revision 6 (`items/873/plan-claude-local-stream.md` at `fa49d0a9d8698f1cca84784e444775e28d4f7cfb`). Its "Not adopted" paragraph sends an amendment for the observed `query_source` value to Hari before the second attempt.
  3. Decisions 7632140326, 7645373120, 7645914354, 7646977043 and 7649604650: review dispositions of #882 and the measured session's saved environment. Decision 7632140326 point 1 sets raw coverage: a counted request with no raw index row fails `rank_check`, exit 5. Point 2 makes a duplicated counted request ID `raw_invalid`.
  4. Decisions 7650312407 and 7650445846, approval 7650464781, decisions 7650664438 and 7650667106: the `btql-pacing` pull request (#889, merged), whose paging and pacing this plan keeps unchanged.
  5. [Decision 7651735669](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7651735669), the newest: this fix with its three changes (point 1); a re-read of the same session after it merges (point 2); that session does not count as a measured attempt (point 3); this fix merges before the #887 `local-surface` plan is revised (point 4).
- **Evidence:** [gap comment 7651733771](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7651733771), with the packet and the diagnosis. Reads behind it are listed under "Deployment assumptions".
- **Merge authority.** The pull request changes `scripts/`, a Hari-only path (`.github/CODEOWNERS` line 13). Hari merges it. Implementer: Claude Code (no tool-naming comment on #873).

## Scope

Files allowed to change:

| Path | Change |
|---|---|
| `scripts/analyze-claude-local-usage.py` | the main-thread rule (C1), the field-check rule (C2), the raw chain rebuild (C3, C4) |
| `scripts/tests/test_analyze_claude_local_usage.py` | new tests and helpers (test map) |

Paths that must not change: `docs/operations/factory-braintrust.md` (no runbook sentence names `repl_main_thread`, the size field or the raw body shape for this analyzer; its line 285 is about the cloud collector); `scripts/analyze-claude-cloud-usage.py`; `scripts/publish-session-usage.py`; `items/887/`; `.claude/`; `.github/workflows/`; `results/`; `AGENTS.md`; `CLAUDE.md`; every other file.

Out of scope: the query, paging and pacing of #889; the packet keys, `schema` value, exit codes and `reason` vocabulary; the event split; the 3-point tie margin; `web_fetch_apply`, `prompt_suggestion` and `generate_session_title` requests, which keep today's treatment; counting sessions by surface (#887).

## External contracts

C1. **Main thread.** An `api_request` row is a main-thread request when it has no `agent_id` and its `query_source` is `repl_main_thread` or `sdk`. Every other rule that reads "main thread" today uses this one: the split selection (`split_counted`) and `rank_check.main_raw_requests`. A row with no `agent_id` and any other `query_source` is not a main-thread request, as today.

C2. **Field check for `tool_result`.** `tool_name`, `tool_use_id` and `success` stay required on every `tool_result`. `tool_result_size_bytes` is required only when `success` is true. `success` is true when its value is the JSON boolean `true` or the string `"true"`. Every other field rule is unchanged.

C3. **Raw chain.** In the raw split, a request file continues an earlier response when it carries either a top-level string `previous_message_id`, or a `thread` object whose `type` is `"continue"` and whose `previous_message_id` is a string. A `diagnostics.previous_message_id` alone is not a link: it asks the API for a cache comparison and does not shorten the body. The analyzer measures each counted request on its rebuilt body:
- Follow the links back through this session's `index.jsonl` rows, matching `previous_message_id` to a row's `message_id`, until a request file with no link. That request is the root.
- The rebuilt `messages` are the root's `messages`, then, for each later request in the chain in order: one message `{"role": "assistant", "content": <the previous response file's "content">}`, then that request's own `messages`.
- The rebuilt `system` and `tools` are the root's. A continuing request's own `system` or `tools`, if present, are not used.
- The rebuilt body is then measured as today (`startup`, `file_reads`, `tool_output`, `assistant`, `user`, the `startup` sub-split, the `REPL` check). A request with no link is measured exactly as on the base commit.
- As on the base commit, a message after the first whose `role` is neither `user` nor `assistant` (for example `system`) adds to no part.

C4. **Chain failures and caps.** Each of these ends the run with `status` `source_error`, `reason` `raw_invalid`, exit 4: a link to a `message_id` that no row of this session's index holds; two index rows of this session with the same `message_id`; a chain that returns to a request already in it; a linked row whose `response_file` is missing, not a string or not a readable JSON object whose `content` is a list; a link that is neither form of C3 (for example a `thread` object with type `"continue"` and no string `previous_message_id`). Every request file and response file read for chains counts toward the existing caps of 4,000 files and 2 GiB, and each file is read at most once per run. Reaching a cap stays `rank_check` `not_run` with reason `raw_cap`, as today.

## Requirements

- **R1.** WHEN a counted `api_request` has no `agent_id` and `query_source` `sdk` THEN it is a main-thread request: it is in the split and adds 1 to `main_raw_requests` when its raw row is measured (C1).
- **R2.** WHEN a counted `api_request` has no `agent_id` and `query_source` `repl_main_thread` THEN it is treated exactly as on the base commit (C1).
- **R3.** WHEN a counted `api_request` has no `agent_id` and `query_source` `prompt_suggestion` THEN it is not in the split and does not count in `main_raw_requests` (C1).
- **R4.** WHEN a `tool_result` has `success` `false` or `"false"` and no `tool_result_size_bytes` THEN the field check does not list `tool_result:tool_result_size_bytes` (C2).
- **R5.** WHEN a `tool_result` has `success` `true` or `"true"` and no `tool_result_size_bytes` THEN the field check fails with `tool_result:tool_result_size_bytes` in `missing` (C2).
- **R6.** WHEN a counted request continues a chain THEN its raw parts, `startup_split_raw` and `REPL` result equal those of one request file holding the rebuilt body of C3 with no link (C3).
- **R7.** WHEN a chain link uses the `thread` form (`{"type": "continue", "previous_message_id": ...}`) THEN it is followed exactly as the top-level form (C3).
- **R8.** WHEN a continuing request carries its own `system` and `tools` THEN the rebuilt body uses the root's `system` and `tools` (C3).
- **R9.** WHEN a link names a `message_id` absent from this session's index, or a chain loops, or a linked response file is missing or its `content` is not a list, or two rows share a `message_id` THEN `status` is `source_error`, `reason` `raw_invalid`, exit 4 (C4).
- **R10.** WHEN the files a chain needs, together with the counted request files, exceed 4,000 files THEN `rank_check` is `not_run` with reason `raw_cap`, exit as today for that case (C4).
- **R11.** WHEN no raw request file carries a link THEN the packet equals the base commit's packet for the same input (C3).

## Invariants and safety rules

- The analyzer stays read-only against Braintrust and the raw directory. It sends exactly the requests of the base commit.
- No packet, standard error or failure name carries the key, a path, the project ID, the session ID or any request, response or row content.
- Each raw file is read at most once per run; rebuilding is linear in the number of chain links.
- `main_raw_requests` counts only counted main-thread requests, never the chain predecessors read to rebuild them.

## Test map

New helpers in the test file, internal names left to the implementer: one writes a response file and returns its path; `index_row` gains optional `message_id` and `response_file` arguments, kept off by default so every existing fixture stays as it is.

| Requirement | Test | Input | Expected |
|---|---|---|---|
| R1, R2 | `test_main_thread_sources` | two counted main requests, one `api(..., source="sdk")` and one with `source=MAIN`, each with a raw body of the same `make_body` shares and an index row | exit 0; `rank_check.main_raw_requests` 2 |
| R3 | `test_side_request_not_main` | the R1 input plus `api("p1", source="prompt_suggestion")` with an index row | exit 0; `main_raw_requests` 2; `calls` 3 |
| R4 | `test_failed_tool_result_size` | subtests: `result()` replaced by a `tool_result` with `success` `False`, and with `"false"`, and no size | each: `field_check.status` `passed` |
| R5 | `test_successful_tool_result_size` | subtests: `success` `True`, and `"true"`, with no size | each: `field_check.status` `failed`, `missing` `["tool_result:tool_result_size_bytes"]`, exit 5 |
| R6 | `test_chain_equals_full_body` | three requests of one main thread: root `c1` (system, tools, one user message), `c2` linking to `c1`'s response (a `tool_result` for a `Read` `tool_use` in that response), `c3` linking to `c2`'s response (one user message); a second run on one unlinked file holding the rebuilt body of `c3` with `c1` and `c2` also full | the two packets' `split_raw`, `startup_split_raw` and `rank_check` are equal |
| R7 | `test_chain_thread_form` | the R6 chain with each link written as `"thread": {"type": "continue", "previous_message_id": ...}` | packet equal to R6's chained packet |
| R8 | `test_chain_ignores_continue_system` | the R6 chain where `c2` and `c3` also carry a different `system` of 10,000 characters and `tools` | packet equal to R6's chained packet |
| R9 | `test_chain_failures` | subtests: link to an absent `message_id`; `c1` linking to `c3` (loop); `c1`'s response file deleted; `c1`'s response `content` a string; two rows with one `message_id` | each: exit 4, `reason` `raw_invalid` |
| R10 | `test_chain_raw_cap` | the R6 chain (3 request files and 2 response files) with only `c3` counted; subtests: file cap patched to 4, and to 5 | cap 4: `rank_check.status` `not_run`, reason `raw_cap`; cap 5: no `rank_check` reason and `main_raw_requests` 1 |
| R7, C4 | `test_chain_malformed_thread_link` | `c2` carries `"thread": {"type": "continue"}` with no `previous_message_id` | exit 4, `reason` `raw_invalid` |
| C3 | `test_diagnostics_link_not_followed` | `c2` as a full body (system, tools, all messages) carrying only `diagnostics.previous_message_id` naming `c1`'s response | packet equal to the same input without the `diagnostics` key |
| R6 | `test_chain_repl` | the R6 chain where `c1`'s response holds a `tool_use` named `REPL` | the same `REPL` result as the unlinked rebuilt body |
| C2 | `test_success_boundary` | subtests: `success` `1` and `"True"`, no size | each: `field_check.status` `passed` |
| R11 | every existing test | unchanged fixtures | unchanged results |

**Existing tests.** When an existing test's fixture is rejected by a new check, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it. The cold review and Codex review check each listed change. Expected: none, because C2 only relaxes a check and C3 applies only to linked files, which no existing fixture has.

## Deployment assumptions

Each was read on 2026-12-12 from the measured session's data: Braintrust EU `POST /btql` over a fresh connection, idle (no other load from this session), returning aggregates and key names only; and local reads of the owner-only raw directory, printing counts only. They describe Claude Code 2.1.345 in the Claude desktop Code tab. None is a live fact of this repository's records, so each waits for Hari's acceptance by name (open question 1).

1. **The Code tab main thread reports `query_source` `sdk`.** Events: 53 `api_request` rows with no `agent_id` and `query_source` `sdk`; raw index: 53 rows with `sdk`. Claude Code's monitoring page gives `repl_main_thread` as the example value and does not list `sdk` ([Claude Code monitoring](https://code.claude.com/docs/en/monitoring-usage), `api_request` event, read 2026-12-12). If a later version uses another value, `main_raw_requests` is 0 again, which is not completion; no count is published wrongly.
2. **A failed tool call carries no size.** Of 131 `tool_result` events, the 130 with `success` `"true"` carry `tool_result_size_bytes`; the one with `success` `"false"` (`error_type` `ShellError`) does not. The monitoring page defines the field as "Size of the tool result in bytes" with no condition. If a successful call ever lacks it, R5 still fails the check.
3. **The raw request files of a thread link to the previous response, and the thread keeps the root's `system` and `tools`.**
   - Read: of 136 request files, 121 carry a top-level `previous_message_id` and a `diagnostics.previous_message_id` with the same value, and no `tools`; 5 carry `"thread": {"type": "create"}` with `tools`; 3 `prompt_suggestion` files carry only `diagnostics.previous_message_id`, with `tools` and no top-level link; every link names a `message_id` in the same index, every index `message_id` equals its response file's `id`, and each link stays within one `query_source`. The 136 index rows have 136 distinct `message_id` values. In all 121 continue files the first message has role `user`, none holds an `assistant` message and none starts with the previous response's `content`; so the rebuild adds each response once. If a later version repeats the previous response, `assistant` is counted twice and nothing flags it; open question 1 asks Hari to accept this.
   - Documented: Anthropic's [Message threads](https://platform.claude.com/docs/en/build-with-claude/message-threads) (read 2026-12-12): a create request sends the full conversation, `system` and `tools`; a continue request sends "only the messages since the previous response" with `"thread": {"type": "continue", "previous_message_id": ...}`; "The thread keeps the values from the create request"; the thread "holds the conversation that the API sends to the model", including Claude's reply. A continue request that sends `system` or `tools` gets a 400 error.
   - Not documented, and in tension with that page: the logged continue files carry `previous_message_id` at the top level, not inside `thread`, and all 121 carry a `system` that differs from the previous request's. Inference: Claude Code's file log records its own form of the request, not the wire body. C3 therefore takes `system` and `tools` from the root and accepts both link forms. If the logged `system` is what the model receives, `startup` is undercounted by the difference; the analyzer cannot tell.
4. **A response file is a JSON object with a `content` list.** All 136 response files parse as JSON objects with `content`. If a later version streams them, C4 makes the run `raw_invalid`, exit 4, never a wrong split.
5. **Mid-conversation `system` messages.** 12 continue files hold a second message with role `system`. Across all 136 request files these messages are 714,075 of 4,057,834 serialized message characters (17.6%; computed, compact JSON). The Messages API documents `SystemMessageParam` (`role: "system"`) as a `messages` entry ([Messages API](https://platform.claude.com/docs/en/api/messages), read 2026-12-12). The analyzer adds them to no part, as on the base commit (C3). The event split cannot see them either, so leaving them out keeps the two splits comparable; the raw split's parts then describe 82.4% of message characters (estimate of the effect: the share above, 2026-12-12). Open question 2.

## Plan-check questions

- **(a) Effort that scales with an unknown number.** Raw files: capped at 4,000 files and 2 GiB, request and response files together; exhaustion `raw_cap` (`rank_check` `not_run`), `record the gap and continue`. Chain length is bounded by the file cap. Pages and pacing: unchanged from #889. No other step scales.
- **(b) Stricter than the authorities.** C4 fails a broken chain as `raw_invalid` rather than measuring a partial context. C1 keeps `prompt_suggestion` and `generate_session_title` out of the main thread; decision 7651735669 names only `sdk`.
- **(c) Dependencies outside `main` and the pull request.** Claude Code's event and raw-file shapes (deployment assumptions 1 to 4). No new package.
- **(d) Routes.** The required check `.NET verification` (`.github/workflows/dotnet-verification.yml` at the base commit) runs no `scripts/tests` analyzer file: each of its `scripts/tests` steps names one test file, none of them `test_analyze_claude_local_usage.py`, and its only wildcard discovery is over `infra/scripts/tests`. `scripts/docs-skip-gate.py` classifies a `.py` change as not docs-only, so the .NET jobs run, unaffected by Python files. `Build-file gate` checks project and package references only. `Lifecycle verification` reads none of the Scope paths. The `Codex review gate` is a judgement. Later step: the re-read of the 2026-12-12 session under `Deferred work` item 1, which this plan's goal is that it completes.

## Acceptance commands

| Command | Evidence |
|---|---|
| `python3 -I -m unittest discover -s scripts/tests -p test_analyze_claude_local_usage.py -v` | every test passes, the new ones included |
| `python3 -I -m unittest discover -s scripts/tests -p test_analyze_claude_cloud_usage.py -v` | the cloud analyzer tests pass unchanged |
| `git diff --name-only origin/main...HEAD` | exactly the two Scope paths |

## Deferred work

1. **Re-read the 2026-12-12 measured session.**
   - Evidence: only the live data and the raw directory show the session's split.
   - On the verdict path: no; factory measurement. Deferred because it runs only after this pull request merges.
   - Responsible: a later local session on the operator's machine runs the analyzer from `main` with the arguments of gap comment 7651733771, then continues `claude-local-stream` `Deferred work` item 1 (evidence file, packet on #873).
   - Prerequisites: this pull request merged; the session's events retained (Braintrust Starter keeps logs 14 days, decision 7617694530 point 4; events created 2026-12-12 expire from about 2026-12-26, an estimate: 2026-12-12 plus 14 days, computed); the raw directory `~/.factory-private/raw-bodies` kept until then; the measured session's worktree path, as passed to `--workdir` in gap comment 7651733771, exists as a directory when the analyzer runs (the analyzer exits 2 with `invalid_workdir` otherwise); if that worktree was removed, recreate the same absolute path as an empty directory, because the analyzer uses only the path to match start-up document headers (`repository_document_chars`).
   - This session does not count against the two-session cap (decision 7651735669 point 3).
   - Completion evidence and gate: as `claude-local-stream` `Deferred work` item 1 states. If the re-read still fails a check, its packet and reason go on #873 as a gap for Hari, with no further analyzer change in this plan.
2. **Revise the #887 `local-surface` plan after this merges** (decision 7651735669 point 4). Its C8 and invariant cite #889's pacing and this pull request's C1 and C3. Responsible: the #887 planning session. Not on this plan's path.

## Reading list

```reading-list
base e7cfa7ba3f466ae352645b396a01eaaf82642757
change scripts/analyze-claude-local-usage.py
change scripts/tests/test_analyze_claude_local_usage.py
section scripts/analyze-claude-local-usage.py lines 1-60
section scripts/analyze-claude-local-usage.py symbol field_check
section scripts/analyze-claude-local-usage.py symbol split_counted
section scripts/analyze-claude-local-usage.py symbol event_split
section scripts/analyze-claude-local-usage.py symbol measure
section scripts/analyze-claude-local-usage.py symbol read_index
section scripts/analyze-claude-local-usage.py symbol read_request
section scripts/analyze-claude-local-usage.py symbol raw_split
section scripts/analyze-claude-local-usage.py symbol analyze
section scripts/tests/test_analyze_claude_local_usage.py symbol api
section scripts/tests/test_analyze_claude_local_usage.py symbol result
section scripts/tests/test_analyze_claude_local_usage.py symbol make_body
section scripts/tests/test_analyze_claude_local_usage.py symbol AnalyzerTests.index_row
section scripts/tests/test_analyze_claude_local_usage.py symbol AnalyzerTests.test_field_drift
section scripts/tests/test_analyze_claude_local_usage.py symbol AnalyzerTests.test_raw_cap
section scripts/tests/test_analyze_claude_local_usage.py symbol AnalyzerTests.test_raw_coverage
section scripts/tests/test_analyze_claude_local_usage.py symbol AnalyzerTests.test_main_thread_count
section docs/operations/factory-braintrust.md heading Stream a local Claude Code session
section docs/operations/factory-braintrust.md lines 283-290
section .github/workflows/dotnet-verification.yml lines 1-507
section .github/CODEOWNERS lines 1-15
section scripts/docs-skip-gate.py lines 1-40
section docs/agents/factory-planning.md heading Item lifecycle step 1: Plan and plan check
```

## Sources

Documentation tool: `curl` of the Markdown form of each page, 2026-12-12.

- Anthropic, "Message threads", https://platform.claude.com/docs/en/build-with-claude/message-threads: "How message threads work" (create, continue, replay), "What to send on each request" (create-only `system` and `tools`; a continue request that sends either gets a 400 error), "Data retention" (what a thread holds).
- Anthropic, Messages API reference, https://platform.claude.com/docs/en/api/messages: `diagnostics.previous_message_id` ("The `id` (`msg_...`) from this client's previous /v1/messages response"); `thread_already_continued` and `thread_not_found` errors.
- Claude Code, "Monitoring", https://code.claude.com/docs/en/monitoring-usage: `api_request` `query_source` ("such as `repl_main_thread`, `compact`, or a subagent name"); `tool_result` `tool_result_size_bytes`; file-mode `index.jsonl` fields (`message_id`, `request_file`, `response_file`).
- Gap comment 7651733771 and the reads in "Deployment assumptions".

## Open questions for Hari

1. **Accept deployment assumptions 1 to 4 by name**: the `sdk` main thread, no size on a failed tool call, the logged thread link with `system` and `tools` taken from the root, distinct `message_id` values and continue files that do not repeat the previous response, and JSON response files. Recommended: accept; each failure gives a gap (exit 3, 4 or 5), an undercounted `startup` or a doubled `assistant` that assumption 3 names, never a silent wrong `main` count.
2. **Mid-conversation `system` messages (assumption 5).** Options: (a) leave them out of every part, as on the base commit; (b) count them in `startup`; (c) count them in `user`. Recommended: (a). The event split, which the rank check compares against, has no field for them, so (b) or (c) would make the raw split disagree with the events by design. The packet then says nothing about 17.6% of this session's message characters; a later plan can add a part for them if Hari wants it measured.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract (C1 to C4), a requirement (R1 to R11) or the scope; in particular a packet key, the query, the runbook, or a rule for requests with no chain link.

## Size estimate

Estimates, from the size of `raw_split` and the raw-split tests on the base commit, 2026-12-12; size is reported, not enforced.

| PR | Files | Changed lines (estimate) |
|---|---|---|
| `thread-chain` | 2 | 320 |
