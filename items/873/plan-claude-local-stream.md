# Contract-grade plan: claude-local-stream (issue #873)

Revision 5. Applies [decision 7627227897](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7627227897), which answers handoff 7619925381 on [plan check 7619902500](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7619902500) of Revision 4 and authorizes one fresh check of this revision (point 8):
- Point 1 (open question 1, option (a)): every local Claude Code session on the machine exports; the analyzer counts only this repository's sessions; nothing under `.claude/` is added. The accepted risk extends to other repositories' sessions (C1 items 3 and 5). Option (b) and its `otelHeadersHelper` text are removed.
- Point 2 (check finding 2): the C2 "Read" query ends `ORDER BY _pagination_key DESC LIMIT 50` and each later page appends `OFFSET '<cursor>'`, as `read_rows` in the cloud analyzer does; `test_query_text` asserts both page forms.
- Point 3 (check finding 3): deployment assumptions 1 (the `factory_route` part), 7 and 8 are marked accepted by name.
- Point 4 (check finding 4): deployment assumption 9 lists the `Contents of <path> (` block format; a block ends at the next line starting `Contents of ` or at the end of its text block; the measured session completes only with `repository_documents` above 0.0, and a 0.0 is recorded as a gap on #873 instead of feeding #826 (R-split, `Deferred work` item 1).
- Point 5 (check finding 5, with Hari's correction): the measured session runs in the Claude desktop app's Code tab, where Code Mode does not run. Verified on 2026-12-11 against Claude Code "Code Mode", "Requirements", "Surface": "an interactive `claude` session in a terminal. Code Mode doesn't work with the VS Code panel, the Desktop app, or cloud sessions." The raw-body variable reaches that one session through a saved local environment (C1 item 7; Claude Code "Desktop application", "Set environment variables for local sessions"). The analyzer backstop: `rank_check` is `not_run` with reason `code_mode` when a counted raw body holds a `tool_use` named `REPL` (R14). One correction to the decision's premise, stated for the record and changing nothing in this plan: Claude Code ignores `CLAUDE_CODE_EXPERIMENTAL_CODE_MODE` in a project's settings files (Claude Code "Code Mode", "Try Code Mode"; settings reference, "Variables Claude Code ignores in `env`": "You can turn on Code Mode ... from your shell, user settings, or a `--settings` file, and not from managed, project, or local settings"), so `.claude/settings.json` line 3 alone does not turn Code Mode on. The Code tab rule still guards against Code Mode turned on in the shell or user settings.
- Point 6: the five `apply in implementation` P2s of check 7619902500 are applied in the plan text: event order (C2 "Event order", `test_agents_partition`); `raw_unmatched` (R-split, `test_split_and_rank`); the `chmod 600` check (C1 item 4); `test_raw_cap`; and the 200 `POST /btql` requests after one project `GET` (`test_pagination_cap`).
- New in this revision, from running measured sessions in the Code tab: deployment assumption 10 (user-settings `env` and a saved local environment's variables reach a Code tab session's Claude Code) is under "Open questions for Hari" for acceptance by name.

Revisions 1 to 3 planned a masked loopback collector; Revision 4 switched to the direct route under [decision 7619497820](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7619497820). Their change notes are in the plan file's history on `claude/873-plan` (commits `097c302f`, `fa8c76bb`, `7fa59f98`, `87db80e3`).

This plan sends every local Claude Code session of this repository to Braintrust with full content, unmasked, straight from Claude Code's own OpenTelemetry (OTel) export, set up once per machine in user settings. One pull request adds the setup runbook and a read-back analyzer that separates subagents, checks field drift, rebuilds the context split and writes an aggregate evidence file. One measured session after merge shows done checks 7.2 to 7.5 of decision 7617694530.

## Goal and authority

- **Issue:** #873. **Set name:** `claude-local-stream`, now one pull request, `local-direct`: the runbook section, the analyzer and its test. The measured session and its evidence file are `Deferred work`, after it merges.
- **Base commit:** `main` at `6a1c5b03a80a3f6240af03370a3a9a97a662784b`.
- **Authorities, in creation order** (catch-up by `python3 scripts/issue-context.py catchup --issue 873 --role planning`, `complete: true`, refreshed on 2026-12-11 with no unread change, and `python3 scripts/decision-log.py --issue 873`, exit 0; no comment needs a thumbs-up, because no `parchwell-scenarios` run is involved):
  1. Issue body (`haripraghash-bot`, `MEMBER`). A proposal; it authorizes nothing until a plan is approved.
  2. [Decision 7596614339](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7596614339): full content by default (point 1); point 2 (protection by masking) is replaced for this route by decision 7619497820 point 2; retention and readers stated (point 3); the runbook's content exclusions replaced for the routes this issue builds (point 4); AGENTS.md hard safety rule 7 and aggregate-only public comments unchanged (point 5).
  3. [Research 7596853057](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7596853057) and [research correction 7616271912](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7616271912): evidence, not authority. Their facts used here are re-read at the cited sources below.
  4. [Decision 7617694530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7617694530). Point 1 limits this delivery to Claude Code local, with full content; Codex local, Antigravity local and Claude Code cloud full content are #879, and the cloud route stays metadata-only. Points 2 and 3 (gitleaks masking, home folder as `~`) are replaced for this route by decision 7619497820 point 2. Point 4 sets Starter, 14-day retention, Owner group only. Point 5 sets the repository evidence file of aggregates. Point 6 sets events by default and one raw-body session. Point 7 lists the five done checks; 7.1 is replaced, and 7.2 to 7.5 are this plan's acceptance criteria A2 to A5. Point 8 keeps decision 7596614339 except its masking location.
  5. [Decision 7618689353](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7618689353). Kept by decision 7619497820 point 5: the 3-point tie margin (point 5), the deployment assumptions as they still apply (point 6), and the `startup` split recorded from the raw-body session (point 7, option (b)). Its collector, spool and masking points have no object any more.
  6. [Decision 7619497820](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7619497820): direct export with no masking (points 1 and 2), the accepted risk by name (point 3), the answers to check 7618874618 (point 4), what stays in force (point 5), and Revision 4 with one check (point 6). Points 1, 3, 4 and 5 stay in force (decision 7627227897 point 7).
  7. [Decision 7627227897](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7627227897), the latest: other repositories' sessions upload, option (a) (point 1); the paging fix (point 2); deployment assumptions 1, 7 and 8 accepted by name (point 3); deployment assumption 9 and the 0.0 gap rule (point 4); measured sessions in the Code tab plus the `REPL` backstop (point 5); the five `apply in implementation` P2s of check 7619902500 (point 6); Revision 5 with one check (point 8).
- **Merge authority.** The pull request changes `scripts/`, a Hari-only path (`.github/CODEOWNERS` lines 5 to 13; docs/agents/factory.md line 43), and the ruleset leaves no path agent-mergeable (docs/agents/factory.md line 45). Hari merges it. Implementer: Claude Code (no tool-naming comment on #873).

## Scope

Files allowed to change:

| Path | Change |
|---|---|
| `docs/operations/factory-braintrust.md` | "Routine factory use" paragraph 1 and paragraph 5 (line 9, line 23) and a new section "Stream a local Claude Code session" after "Publish a closed local session" (C1) |
| `scripts/analyze-claude-local-usage.py` | new: read-back analyzer (C2) |
| `scripts/tests/test_analyze_claude_local_usage.py` | new: analyzer tests |

The deferred evidence pull request (`Deferred work` item 1) may add exactly one file, `docs/operations/usage/claude-local/<recorded_on>-<first 12 hex of session_sha256>.json`, and nothing else.

Paths that must not change: `.claude/` in full, including `.claude/settings.json` and the cloud hook `.claude/hooks/factory-telemetry.py` and its test (the cloud route stays metadata-only until #879, decision 7617694530 point 1); `scripts/publish-session-usage.py`, `scripts/session-usage.py`, `scripts/analyze-claude-cloud-usage.py` (reused read-only by `runpy`, as `scripts/analyze-claude-cloud-usage.py` line 19 already reuses the publisher); `.github/workflows/`; `results/`; `AGENTS.md`; `CLAUDE.md`; every other file. No file under `.claude/` is added for scope (decision 7627227897 point 1).

Out of scope: Codex CLI, Antigravity and Claude Code cloud full content (#879); traces and metrics (decision 7617694530 point 6 sets events); masking of any kind (decision 7619497820 point 1); retiring the manual publisher; a CI step for the new test (see `Deferred work`).

## External contracts

### C1. Runbook text

The pull request adds the section `## Stream a local Claude Code session` after `## Publish a closed local session`. It states, in this order:

1. The route: Claude Code on the operator's machine exports its own log events over OTLP HTTP with JSON straight to `https://api-eu.braintrust.dev/otel/v1/logs`, into the existing EU `factory-telemetry-pilot` project (Braintrust "Send OpenTelemetry traces and logs to Braintrust", "Send logs": EU logs endpoint; `x-bt-parent` routing). There is no collector, spool or masking step; each session exports on its own.
2. The project's retention and readers: Braintrust Starter, 14-day log retention, Owner group only (decision 7617694530 point 4; Braintrust retention, https://docs.braintrust.dev/admin/data-management/retention).
3. The accepted risk, by name (decision 7619497820 point 3, extended to other repositories' sessions by decision 7627227897 point 1): a secret, key, Azure ID, email address or home-folder path that appears in any local Claude Code session on the machine, in this repository or another, is stored in Braintrust unmasked. A secret found there is rotated. Nothing of this kind enters the repository (AGENTS.md hard safety rule 7), and public comments and evidence files carry aggregates only (decision 7596614339 point 5).
4. Per-machine setup: create the existing publisher connection file if it is absent (line 35), then add exactly this block to `env` in `~/.claude/settings.json`, filling the two values from that file:

   ```text
   CLAUDE_CODE_ENABLE_TELEMETRY=1
   OTEL_LOGS_EXPORTER=otlp
   OTEL_METRICS_EXPORTER=none
   OTEL_TRACES_EXPORTER=none
   OTEL_EXPORTER_OTLP_LOGS_PROTOCOL=http/json
   OTEL_EXPORTER_OTLP_LOGS_ENDPOINT=https://api-eu.braintrust.dev/otel/v1/logs
   OTEL_EXPORTER_OTLP_LOGS_HEADERS=Authorization=Bearer <api_key>,x-bt-parent=project_id:<project_id>
   OTEL_RESOURCE_ATTRIBUTES=factory_route=claude-code-local
   OTEL_LOG_USER_PROMPTS=1
   OTEL_LOG_ASSISTANT_RESPONSES=1
   OTEL_LOG_TOOL_DETAILS=1
   OTEL_METRICS_INCLUDE_REPOSITORY=true
   OTEL_METRICS_INCLUDE_VERSION=true
   OTEL_METRICS_INCLUDE_ACCOUNT_UUID=false
   ```

   These go in user settings because Claude Code ignores them in a repository's `.claude/settings.json` and `.claude/settings.local.json` (Claude Code "Monitoring", "Administrator configuration"; settings reference, "Variables Claude Code ignores in `env`", v2.1.282 or later). The key now sits in two owner-only files outside every worktree: the connection file and `~/.claude/settings.json`. Check that `~/.claude/settings.json` has mode `0600`; if it does not, run `chmod 600 ~/.claude/settings.json`. Claude Code does not pass `OTEL_*` variables to the Bash tool, hooks or other subprocesses it starts (Claude Code "Monitoring", "Administrator configuration"). A session started after the change exports; a running one does not.
5. Which sessions export: every local Claude Code session on that machine, in any folder, because user settings apply everywhere. This includes sessions of other repositories, with full content, under the accepted risk of item 3 (decision 7627227897 point 1). This repository's sessions carry `vcs.repository.url.full` `https://github.com/collaborationwithothers/eventhubs-kafka-dotnet`; the analyzer counts only those. A Code tab session of the Claude desktop app reads the same `env` block, because Desktop applies `~/.claude/settings.json` `env` to every local session unless the environment Desktop starts the session with already sets that variable (Claude Code "Desktop application", "Set environment variables for local sessions").
6. What events carry: prompts, assistant text, tool names and tool input (Claude Code truncates tool input to about 4 K characters), sizes and token counts. Tool output text is not in events; it is only in raw API bodies (Claude Code "Monitoring", "Tool result event", "API request body event").
7. The measured session, and the raw-body measurement in it: run it in the Claude desktop app's Code tab, where Code Mode does not run (Claude Code "Code Mode", "Requirements", "Surface"; decision 7627227897 point 5). Code Mode replaces the model's tool calls with one `REPL` tool call that runs code, so the raw split and the event split would measure different things. In the Code tab, create a saved local environment whose environment variables hold exactly one line, `OTEL_LOG_RAW_API_BODIES=file:<absolute owner-only directory outside every worktree>`, and start the measured session from it; only sessions started from that environment get the variable (Claude Code "Desktop application", "Set environment variables for local sessions"). Never put that variable in `~/.claude/settings.json`. The bodies stay on disk, and only a `body_ref` pointer is exported. After the evidence file is written, delete the directory and remove the saved environment.
8. How to check delivery: submit a prompt and look for the `claude_code.user_prompt` event; if nothing arrives, start Claude Code from a terminal with `claude --debug-file <path>`, submit a prompt, and look for `[3P telemetry]` errors (Claude Code "Monitoring", "Quick start").

The section also states the status rule for a streamed session: `verified` only when the analyzer of C2, run at least 10 minutes after the session closed, exits 0 with `field_check` `passed`; token fields are still reported only under the complete-session rules of "Routine factory use" (line 19), because events carry no proof that every request was exported; an analyzer exit 3, 4 or 5 is `incomplete`; a machine not set up as item 4 states is `unavailable`.

The pull request also edits "Routine factory use". In paragraph 1 (line 9) the first sentence becomes "For a real factory task, select the existing capture route before work on Claude Cloud, stream a local Claude Code session as [Stream a local Claude Code session](#stream-a-local-claude-code-session) states, or publish the closed native record after work on local Codex or Antigravity, or on a local Claude Code session that was not streamed." The sentence "Do not publish native identifiers, private paths, credentials, prompt text or personal data." becomes "For the Claude Cloud route and the closed-session publisher, do not publish native identifiers, private paths, credentials, prompt text or personal data. The local Claude Code stream stores full content, unmasked, in the private Braintrust project, as [Stream a local Claude Code session](#stream-a-local-claude-code-session) states." In paragraph 5 (line 23) "For a closed local Claude Code, Codex or Antigravity task" becomes "For a closed local Codex or Antigravity task, or a local Claude Code task that was not streamed".

The section ends with one paragraph: the analyzer command of C2, its exit codes, and that the evidence file goes under `docs/operations/usage/claude-local/` through a pull request.

### C2. Analyzer

`python3 scripts/analyze-claude-local-usage.py --session-id ID --since UTC --until UTC --connection-file ABSOLUTE [--raw-dir ABSOLUTE --workdir ABSOLUTE]`

- **Input checks**, all before any request; any failure is `invalid_input`, exit 2:
  - `--session-id` must match `[A-Za-z0-9-]{1,128}`; it then needs no escaping.
  - `--since` and `--until` must be RFC 3339 date-times in UTC ending `Z`, with `--since` before `--until` and at most 24 hours apart.
  - `--connection-file` and `--raw-dir` must be absolute and outside the repository and every worktree, checked by the publisher's `connection()` and `private_path()`.
  - `--workdir` must be an absolute path to an existing directory (decision 7619497820 point 4). It may lie inside a worktree: it names the measured session's working directory.
  - `--raw-dir` without `--workdir`, or `--workdir` without `--raw-dir`, is `invalid_input`.
- **Key lookup.** A dotted key such as `session.id` is read from `metadata` first as the flat key `"session.id"`, then as the nested path `session` then `id`; a value found by neither is missing.
- **Read.** Checks the project through `scripts/analyze-claude-cloud-usage.py` `check_project` (reused by `runpy`), then reads `SELECT id,created,span_attributes,input,output,error,context,metadata,metrics FROM project_logs('<project_id>') WHERE created >= '<since>' AND created < '<until>' AND metadata.factory_route = 'claude-code-local' ORDER BY _pagination_key DESC LIMIT 50` through `POST /btql` (Braintrust SQL reference, "Datetime comparisons"; "Query structure": cursor paging sorts by `_pagination_key` and passes the cursor as `OFFSET '<CURSOR_TOKEN>'`). Each later page is the same text followed by ` OFFSET '<cursor>'`, with each `'` in the cursor doubled, exactly as `read_rows` in `scripts/analyze-claude-cloud-usage.py` builds it (lines 139 to 147); the cursor comes from the reused `next_cursor` (decision 7627227897 point 2). At most 200 pages; each response at most 8 MiB (a larger one is `source_error`, exit 4). A row counts only when its `session.id` equals `--session-id` and its `vcs.repository.url.full` equals `https://github.com/collaborationwithothers/eventhubs-kafka-dotnet`, both by "Key lookup"; other rows in the window are skipped and not counted anywhere. The event of a row is its `event.name` by "Key lookup".
- **Event order.** Rows are ordered by ascending `event.timestamp`, parsed as an ISO 8601 date-time, then ascending `event.sequence` as an integer, both by "Key lookup"; rows equal on both keep the order Braintrust returned them (Claude Code "Monitoring", "Event correlation attributes": "To order a session's events, sort by `event.timestamp` and use `event.sequence` to order events that share a timestamp"; check 7619902500 P2-1, applied by decision 7627227897 point 6). Every "event order" in this plan means this order.
- **Packet**, printed to stdout as one JSON object with exactly these keys and nothing else: `schema` (`factory-claude-local-usage-v1`), `status` (`observed`, `invalid_input`, `insufficient_evidence`, `source_error`), `reason`, `recorded_on` (UTC date), `claude_code_version` (from `app.version`, or null), `session_sha256` (SHA-256 of the session ID), `calls` (count of `api_request` rows), `tokens` (`input`, `output`, `cache_read`, `cache_creation`), `agents` (list of `label`, `agent_sha256`, `calls`, `tokens`), `split_events` and `split_raw` (each a map of the five parts of R-split to a percentage with one decimal, or null), `startup_split_raw` (R-split, or null), `rank_check`, `field_check`. No prompt, response, tool input, path, raw identifier or credential appears in it.
- **`agents`.** One entry for the main session (rows without `agent_id`, `label` `main`, `agent_sha256` null) and one per distinct `agent_id`. A subagent's `label` is the first non-empty `agent.name`, by "Key lookup", on that agent's `api_request` rows in event order, else `unnamed`; `agent_sha256` is the SHA-256 of its `agent_id` (decision 7619497820 point 4, applying the `apply in implementation` P2 of check 7618874618).
- **`field_check`**: `status` (`passed` or `failed`) and `missing` (sorted list of `<event>:<field>`). Expected fields, read by "Key lookup" from `metadata` or, for Braintrust's mapped prompt and response, from `input` or `output`:

  | Event (`event.name`) | Fields every such row must carry |
  |---|---|
  | `api_request` | `model`, `input_tokens`, `output_tokens`, `cache_read_tokens`, `cache_creation_tokens`, `request_id`, `query_source` |
  | `user_prompt` | `prompt_length`, `prompt.id` |
  | `tool_result` | `tool_name`, `tool_use_id`, `tool_result_size_bytes`, `success` |
  | `assistant_response` | `response_length`, `model` |

  `api_request`, `user_prompt` and `tool_result` must each appear at least once; an absent event is reported as `<event>:*`. `agent.name` is not checked, because Claude Code omits it when a request was not issued by a named subagent type (Claude Code "Monitoring", "Cost counter").
- **`rank_check`**: `status` (`passed`, `failed`, `not_run`), `events_top3`, `raw_top3`, `settled_by_raw` (list of part pairs), `raw_unmatched` (count of raw index rows of the given session whose `request_id` matches no `api_request` row counted under "Read", or null). `not_run` without `--raw-dir` (packet `reason` null), when the raw cap is reached (packet `reason` `raw_cap`), or when Code Mode is detected (packet `reason` `code_mode`, R14). `not_run` is not a failed check, so its exit is 0, but it does not meet the completion evidence of `Deferred work` item 1. See R-split.
- **Exit codes:** 0 observed and no check failed; 2 invalid input; 3 insufficient evidence (no counted rows, or the page cap reached); 4 source error; 5 observed but a check failed. The packet prints in every case.

## Requirements

- **R1.** WHEN rows of two agent IDs and the main session are read THEN `agents` has one entry each, the entries' `calls` and `tokens` sum to the top-level `calls` and `tokens`, and each subagent's `label` is the first non-empty `agent.name` on its `api_request` rows, or `unnamed` when none carries one.
- **R2.** WHEN a row of an expected event lacks an expected field THEN `field_check.status` is `failed`, `missing` names it, and the exit is 5.
- **R3.** WHEN `--since` or `--until` is not a UTC RFC 3339 date-time ending `Z`, or `--since` is not before `--until`, or they are more than 24 hours apart THEN the status is `invalid_input`, the exit is 2, and no request is sent.
- **R4.** WHEN the cursor has not ended after 200 pages THEN the status is `insufficient_evidence` and the exit is 3.
- **R5.** WHEN token fields arrive as integers or decimal strings THEN both count; any other form is `source_error`, exit 4.
- **R6.** WHEN the packet is printed THEN it holds only the C2 keys; a test asserts no row content, path, working directory or raw ID reaches it.
- **R7.** WHEN `--session-id` does not match `[A-Za-z0-9-]{1,128}` THEN the status is `invalid_input`, the exit is 2, and no request is sent.
- **R8.** WHEN `--connection-file` or `--raw-dir` is relative or inside the repository or a worktree THEN the status is `invalid_input`, the exit is 2, and no request is sent.
- **R9.** WHEN a response is larger than 8 MiB THEN the status is `source_error` and the exit is 4.
- **R10.** WHEN `session.id` is stored as a flat key or as a nested path THEN "Key lookup" finds it and the row counts; WHEN it is stored in neither form THEN the row does not count.
- **R11.** WHEN the window holds rows of another session ID, or of the same session ID with another or no `vcs.repository.url.full` THEN those rows are not counted in `calls`, `tokens`, `agents`, `field_check` or either split.
- **R12.** WHEN `--raw-dir` is given without `--workdir`, or `--workdir` without `--raw-dir` THEN the status is `invalid_input`, the exit is 2, and no request is sent.
- **R13.** WHEN `--workdir` is relative or names no existing directory THEN the status is `invalid_input`, the exit is 2, and no request is sent.
- **R14.** WHEN any counted raw request body holds a `tool_use` block named `REPL` THEN `rank_check.status` is `not_run`, the packet `reason` is `code_mode`, `split_raw` and `startup_split_raw` are still reported, and the exit is 0 unless another check failed (decision 7627227897 point 5). Basis: Claude Code "Code Mode": the tool that runs Claude's code is `REPL`, while the backend still receives `tool_result` events under each called tool's usual name.
- **R-split.** The five parts are `startup`, `file_reads`, `tool_output`, `assistant`, `user`.
  - Requests counted, in both splits: the `api_request` rows of the main thread (`query_source` `repl_main_thread`) and every `api_request` row that carries an `agent_id`. Other main-session requests, such as title generation or compaction, are left out of both.
  - Unit: every raw quantity below is a count of characters of the JSON serialization `json.dumps(value, ensure_ascii=False, separators=(",", ":"))`; for a substring of a text block, it is that serialization of the substring as a JSON string, minus its two quote characters.
  - Raw split, from `--raw-dir`: an `index.jsonl` row whose `session_id` is the given ID is counted only when its `request_id` equals the `request_id` of a counted `api_request` row, which also gives its agent; an index row whose `request_id` equals that of an `api_request` row counted under C2 "Read" but left out by this rule (such as title generation) is left out of the raw split and not counted in `raw_unmatched`; an index row whose `request_id` matches no `api_request` row counted under C2 "Read" is left out and counted in `rank_check.raw_unmatched` (decision 7618689353 point 2.3; check 7619902500 P2-2, applied by decision 7627227897 point 6). Its `request_file` is read (at most 4,000 files and 2 GiB read, beyond which `rank_check` is `not_run` and the reason is `raw_cap`). For each request body, `startup` is `system`, `tools` and the first message; `file_reads` the `tool_result` blocks answering a `tool_use` named `Read`; `tool_output` every other `tool_result` block; `assistant` assistant messages; `user` every other user block. Each part is summed over all counted requests.
  - Event split: per agent (main thread, or one `agent_id`), in event order, `startup` is that agent's first counted `api_request`'s `input_tokens + cache_read_tokens + cache_creation_tokens`; each later request adds the running totals of `tool_result_size_bytes / 4` for `Read` (`file_reads`) and for other tools (`tool_output`), earlier `output_tokens` (`assistant`) and later `prompt_length / 4` (`user`); each part is summed over all requests. The divisor 4 is an estimate of characters per token, used only to rank.
  - `rank_check` passes when the three largest parts of both splits are the same parts in the same order, with one exception: two parts adjacent in the raw ranking, at raw ranks 1 to 4, whose unrounded raw shares differ by strictly less than 3 percentage points (decision 7618689353 point 5) may appear in either order in the event ranking, so a raw rank 3 and 4 pair within the margin may swap into and out of the top three. `settled_by_raw` lists only such pairs that the event ranking actually swapped, and the raw order stands (decision 7617694530 point 7.3).
  - Events carry no system prompt text or size, so only the raw split could separate the system prompt from start-up documents (Claude Code "Monitoring": the system prompt is only on spans under detailed beta tracing). The rank check uses one merged `startup` part on both sides (decision 7618689353 point 7).
  - `startup_split_raw`, reported with no pass mark (decision 7618689353 point 7, kept by decision 7619497820 point 5): over the same counted raw requests, `startup` splits into `system_and_tools` (`system` and `tools`), `repository_documents` (in the first message's text blocks, each substring that starts with a line `Contents of <path> (` where `<path>` is `--workdir` or lies under it, up to the next line that starts with `Contents of `, whatever its path, or the end of that text block) and `other` (`startup` minus the other two). Each is a percentage of `startup` with one decimal. When `--raw-dir` is not given, the value is null. When it is given and no block is found, `repository_documents` is 0.0, so a missed block shows as a number, not a silent null. The block format is Claude Code's own and not a documented contract (deployment assumption 9); a 0.0 on the measured session is a gap recorded on #873, not a result for #826 (decision 7627227897 point 4).

Acceptance criteria, shown by the measured session in `Deferred work` (decision 7617694530 point 7; 7.1 replaced by decision 7619497820 point 2):

- **A2.** A `plan-checker` subagent's calls and tokens are separate from its planning session's: an `agents` entry labelled `plan-checker`, apart from `main`.
- **A3.** For the raw-body session, `rank_check.status` is `passed`, with any `settled_by_raw` pair named in the evidence, and `startup_split_raw` recorded.
- **A4.** The packet lands as `docs/operations/usage/claude-local/<recorded_on>-<first 12 hex of session_sha256>.json`.
- **A5.** The field-drift check fails when an expected field disappears: test R2, and `field_check.status` `passed` on the measured session.

## Invariants and safety rules

1. Full session content is stored unmasked in the private Braintrust project; that is the accepted risk of decision 7619497820 point 3, stated in the runbook (C1 item 3).
2. The cloud route is unchanged and metadata-only (decision 7617694530 point 1).
3. No secret, key, connection string, tenant ID or subscription ID enters the repository (AGENTS.md hard safety rule 7). The tests use synthetic fixtures with no secret-shaped literal. The evidence file holds aggregates only (decision 7596614339 point 5).
4. The Braintrust key stays in owner-only files outside every worktree: the connection file (`docs/operations/factory-braintrust.md` line 35) and `~/.claude/settings.json`.
5. Raw API bodies stay on disk in an owner-only directory; only their `body_ref` pointer is exported (decision 7617694530 point 6).
6. Public issue and pull request comments carry aggregate numbers only (decision 7596614339 point 5).
7. The analyzer sends only reads to Braintrust and prints only the C2 packet.

## Test map

Tests run with `python3 -I -m unittest discover -s scripts/tests -p test_analyze_claude_local_usage.py -v`. Braintrust is a local stub; no test reaches the network.

| Requirement | Test | Input | Expected |
|---|---|---|---|
| R1 | `test_agents_partition` | rows: main 3 calls; agent `a1` 2 calls whose first `api_request` lacks `agent.name` and second carries `plan-checker`; agent `a2` 1 call with no `agent.name`; tokens 10/20/30/40 per call; then a case where agent `a1`'s `api_request` rows carry `agent.name` `first-name` at `event.timestamp` `2026-12-11T10:00:01Z` and `plan-checker` at `2026-12-11T10:00:00Z`, returned by the stub in that order | `agents` main 3, `plan-checker` 2, `unnamed` 1; `calls` 6; each token total 6 times the per-call value; then `a1` `label` `plan-checker` |
| R2 | `test_field_drift` | the R1 rows with `cache_read_tokens` removed from one `api_request` row; rows with no `tool_result` | `missing` `["api_request:cache_read_tokens"]`, exit 5; `missing` `["tool_result:*"]`, exit 5 |
| R3 | `test_window_checks` | `--since` without `Z`; `--since` equal to `--until`; 24 hours and 1 second apart | `invalid_input`, exit 2, no request each |
| R4 | `test_pagination_cap` | a stub that always returns a cursor | `insufficient_evidence`, exit 3; exactly 200 `POST /btql` requests after one `GET /v1/project/<project_id>` |
| R5 | `test_token_forms` | `input_tokens` `12` and `"12"`; then `12.5` | counted twice; then `source_error`, exit 4 |
| R6 | `test_packet_privacy` | rows with content strings and a home path; `--workdir` set | packet keys equal the C2 list; no row content string, path, the working directory or raw ID in stdout |
| R7 | `test_session_id_format` | `abc'--`, 129 characters, empty | `invalid_input`, exit 2, no request |
| R8 | `test_private_paths` | relative `--connection-file`; `--raw-dir` inside the repository | `invalid_input`, exit 2, no request |
| R9 | `test_response_cap` | a stub page of 8 MiB plus 1 byte | `source_error`, exit 4 |
| R10 | `test_dotted_key_lookup` | `session.id` stored flat; stored nested; absent | counted; counted; not counted |
| R11 | `test_foreign_rows_skipped` | the R1 rows plus rows of another session ID, rows of the same ID with `vcs.repository.url.full` `https://github.com/example-org/other`, and rows of the same ID with none | packet identical to the R1 rows alone |
| R12 | `test_workdir_pairing` | `--raw-dir` without `--workdir`; `--workdir` without `--raw-dir` | `invalid_input`, exit 2, no request |
| R13 | `test_workdir_checks` | `--workdir` relative; absolute but missing | `invalid_input`, exit 2, no request |
| R-split | `test_split_and_rank` | a raw directory of three request bodies and matching events whose parts are startup 50, file_reads 30, tool_output 15, assistant 4, user 1 (raw shares); then raw shares 40, 38.5, 15 with events ranking the first two swapped | `rank_check` `passed`, `settled_by_raw` `[]`; then `passed` with `settled_by_raw` `[["startup","file_reads"]]`; with events ranking `tool_output` first, `failed`, exit 5; raw shares 40, 37, 12, 11 with events ranking the fourth part third, `passed` with `settled_by_raw` `[["tool_output","assistant"]]` when those are ranks 3 and 4; raw shares 40 and 37.0 for ranks 1 and 2 (a difference of exactly 3.0) with the event ranking swapping them, `failed`; raw shares 40 and 37.1 (2.9) with the same swap, `passed`; the same 2.9 pair unswapped, `passed` with `settled_by_raw` `[]`; a title-generation request with its own `index.jsonl` row changes neither split and is not counted in `raw_unmatched`; with that row and one raw index row whose `request_id` matches no `api_request` row, `raw_unmatched` 1 and splits unchanged |
| R-split | `test_startup_split` | ASCII-only fixtures with no character JSON escapes: a first message holding a `Contents of <workdir>/CLAUDE.md (` block of 300 characters, with `system` and `tools` serializing to 600 characters and the rest of `startup` 100; the same with the block's path outside `--workdir`; the first fixture with a following `Contents of /elsewhere/CLAUDE.md (` block of 50 characters, taken from the 100 of the rest of `startup`; no `--raw-dir` | `startup_split_raw` `{"system_and_tools":60.0,"repository_documents":30.0,"other":10.0}`; `{"system_and_tools":60.0,"repository_documents":0.0,"other":40.0}`; `{"system_and_tools":60.0,"repository_documents":30.0,"other":10.0}` (the second block ends the first and is not counted); null |
| R-split | `test_raw_cap` | a raw index of 4,001 rows, each matched to a counted `api_request` row and naming a request file holding `{}`, with `user_prompt` and `tool_result` rows present so `field_check` passes | `rank_check.status` `not_run`, packet `reason` `raw_cap`, exit 0 |
| R14 | `test_code_mode` | the first `test_split_and_rank` fixture with one counted request body holding a `tool_use` named `REPL`; then the same `REPL` block in a request left out by R-split (title generation) | `rank_check.status` `not_run`, packet `reason` `code_mode`, `split_raw` not null, exit 0; then `passed` with packet `reason` null |
| query | `test_query_text` | a valid call against a stub that returns one cursor `a'b` and then none | two request bodies: the first `query` equals the C2 "Read" text with the given project ID, `--since` and `--until`; the second equals that text followed by ` OFFSET 'a''b'` |

## Deployment assumptions

Each is a documentation read or a local command on 2026-12-11; none was taken on an open connection or under load. Assumptions 1 to 9 are accepted by name (decisions 7618689353 point 6 and 7627227897 points 3 and 4); assumption 10 is under "Open questions for Hari".

1. **Claude Code local puts `vcs.repository.url.full` with the pinned value, `session.id`, `event.name` and the `OTEL_RESOURCE_ATTRIBUTES` key `factory_route` on each event's log record attributes.** Documented (Claude Code "Monitoring", "Standard attributes"; "Repository attributes": lowercased browser URL without `.git`, from the `origin` remote, v2.1.269 or later; "Metrics cardinality control": `OTEL_METRICS_INCLUDE_RESOURCE_ATTRIBUTES` defaults to `true`, adding `OTEL_RESOURCE_ATTRIBUTES` keys to events). The local origin is `https://github.com/collaborationwithothers/eventhubs-kafka-dotnet.git` (`git remote get-url origin`) and the installed version is 2.1.341 (`claude --version`). If one is missing, the analyzer exits 3 with no counted rows. Accepted in decision 7618689353 point 6 for the repository attribute and in decision 7627227897 point 3 for `factory_route`.
2. **Claude Code sends `http/json` OTLP logs from user settings `env` to the Braintrust EU logs endpoint with the two static headers.** Documented (Claude Code "Monitoring", "Common configuration variables"; Braintrust "Send logs": the endpoint, `application/json`, `Authorization` and `x-bt-parent`); not yet shown on this machine. Shown by the measured session's first check (C1 item 8).
3. **Braintrust stores log record attributes under `metadata`, with integer values as numbers or decimal strings, and dotted keys flat or nested.** Documented for the location (Braintrust "OpenTelemetry attributes and events", "Log records"); the value form and dotted-key form are not documented, so R5 and "Key lookup" accept both. If storage differs, the analyzer exits 3 or 5. Accepted in decision 7618689353 point 6.
4. **A subagent's events carry `agent_id`, and with `OTEL_LOG_TOOL_DETAILS=1` its `api_request` events carry the real `agent.name` `plan-checker`.** Documented (Claude Code "Monitoring", "Standard attributes", v2.1.310 or later; "Cost counter", real names from v2.1.273). Shown only by A2. Accepted in decision 7618689353 point 6.
5. **A subagent's events, and its raw index rows, carry the main session's `session.id`.** Not stated by Claude Code "Monitoring"; the analyzer selects by that ID, so A2 and A3 depend on it. If a subagent's events carry another session ID, they are not counted and A2 shows no `plan-checker` entry. If its raw index rows carry another session ID, they are not read at all, so they do not raise `raw_unmatched`; the raw split then lacks that agent's requests while the event split has them, which can fail `rank_check`. `raw_unmatched` counts only rows of the given session ID that match no counted event. Accepted in decision 7618689353 point 6.
6. **File-mode raw bodies write `index.jsonl` with `session_id`, `request_id` and `request_file`, and the export carries only a `body_ref` pointer.** Documented (Claude Code "Monitoring", "Common configuration variables" and "API response body event", v2.1.274 or later). Shown only by A3. Accepted in decision 7618689353 point 6.
7. **Braintrust's `created` for an exported row falls within minutes of the event.** Not documented. The status rule waits 10 minutes after close and the operator sets `--until` at least 10 minutes after close; a late row is missed and can show as `field_check` `failed` or a low `calls`. Accepted in decision 7627227897 point 3.
8. **Export failures are not visible to the analyzer.** Claude Code "Monitoring" documents debug-log errors but not whether failed exports are retried. A lost batch lowers `calls` silently; this is why the status rule never reports token fields from events alone. Accepted in decision 7627227897 point 3.
9. **Claude Code puts each start-up document into the first message as a text block that starts with a line `Contents of <path> (`.** Not documented. Observed in check 7619902500's own context on Claude Code 2.1.341: `Contents of <worktree>/CLAUDE.md (project instructions, checked into the codebase):`, the same for `AGENTS.md`, after a `Contents of <home>/.claude/CLAUDE.md (...)` line for the user-level file. If the format changes, `repository_documents` is 0.0, which `Deferred work` item 1 records as a gap on #873 instead of completing. Adopted in decision 7627227897 point 4.
10. **A Code tab session's Claude Code receives the `env` block of `~/.claude/settings.json` and the variable of the saved local environment it was started from, and Desktop's own start environment sets none of the C1 item 4 variables.** Documented in part: Claude Code "Desktop application", "Set environment variables for local sessions" (a saved local environment's variables reach the sessions started from it; `~/.claude/settings.json` `env` reaches every local session, "Claude Code ignores the value if that variable is already in the environment Desktop starts the session with"); Claude Code "Monitoring", "How managed settings lock the OTLP destination" (the desktop app pins an OTLP endpoint only when it names one in the environment it provides, which the page describes for third-party Desktop deployments). Not documented: which variables the first-party desktop app sets itself. Shown live by C1 item 8 in the measured session (events arrive with `factory_route`) and by A3 (`index.jsonl` written to the given directory). If either fails, the measured session is an attempt that counts against the cap in `Deferred work` item 1. Not yet accepted: open question 1.

## Plan-check questions

- **(a) Effort that scales with an unknown number.** Read-back pages: capped at 200 pages of 50 rows; exhaustion `insufficient_evidence`, `record the gap and continue`. The time window: capped at 24 hours. Raw files: capped at 4,000 files and 2 GiB. The measured session: capped at two attempts (`Deferred work`). No other step scales.
- **(b) Stricter than the authorities.** The analyzer's repository check (R11) and session check keep other sessions' rows out of the counts, not off the network, as decision 7627227897 point 1 sets. The `code_mode` backstop (R14) is the one decision 7627227897 point 5 adopts. The 24-hour window cap is a cost limit.
- **(c) Dependencies outside `main` and the pull request.** Claude Code 2.1.269 or later for `vcs.repository.url.full`, 2.1.273 or later for real agent names, 2.1.274 or later for file-mode `index.jsonl`, 2.1.282 or later for the repository-settings exclusion C1 item 4 relies on, and 2.1.310 or later for `agent_id` (installed: 2.1.341); the Claude desktop app's Code tab with saved local environments for the measured session; the Braintrust project and key (existing, used by the publisher). Deployment assumptions 1 to 10.
- **(d) Routes.** The required status check `.NET verification` in `.github/workflows/dotnet-verification.yml`: no step reads the new script, and `scripts/docs-skip-gate.py` line 137 classifies the pull request as not docs-only, so the full test job runs and is unaffected by Python files. `scripts/build-file-gate.py` checks project and package references only (`scripts/build-file-allowlist.txt` lines 1 to 4); none are added. The advisory `docs-advisory.yml` runs `npm run check:docs` on the runbook edit. `Lifecycle verification` (`.github/workflows/dotnet-verification.yml`) runs no file type this pull request adds. The `Codex review gate` waits on Codex's review, a judgement, not a route. The cloud hook tests read the runbook and must still pass. No later verifier, mutation checker or scenario workflow depends on these files.

## Acceptance commands

| Command | Evidence |
|---|---|
| `python3 -I -m unittest discover -s scripts/tests -p test_analyze_claude_local_usage.py -v` | every R test passes |
| `python3 -I -m unittest discover -s scripts/tests -p test_analyze_claude_cloud_usage.py -v` | the cloud analyzer tests still pass unchanged |
| `python3 -I -m unittest discover -s .claude/hooks/tests -p test_factory_telemetry.py -v` | the cloud hook tests still pass unchanged; they read the runbook |
| `npm run check:docs` | no new warning in the runbook |
| `git diff --name-only origin/main...HEAD` | exactly the three Scope paths |

## Deferred work

1. **Measured session and evidence file.**
   - Evidence: A2, A3 and A5 need a live local session; no offline test can show Braintrust storage.
   - On the verdict path: no; this is factory measurement. Deferral is permitted because it is execution authorized only after the pull request merges.
   - Responsible: Hari sets up the machine under C1 item 4. The session is a `plan-pr` run on an issue Hari names, started in the Claude desktop app's Code tab, in a worktree of this repository, from the saved local environment of C1 item 7; its plan check spawns `plan-checker`. Its first step is the delivery check of C1 item 8. At least 10 minutes after it closes, a later local session runs the analyzer with the session ID from the raw directory's `index.jsonl`, `--since` at most 10 minutes before the session started, `--until` at least 10 minutes after it closed, `--raw-dir` and `--workdir` set to the measured session's worktree, writes the packet as A4 names, opens a pull request with only that file (committing this program output is authorized by decision 7617694530 point 5, against docs/agents/pull-requests.md rule 8), and posts the aggregate packet on #873.
   - Cap: two measured sessions. Exhaustion action: `record the gap and continue`, with the failed check, packet and reason posted on #873 for Hari.
   - Completion evidence: the merged evidence file with `rank_check` `passed`, `field_check` `passed`, a `plan-checker` agent entry and a `startup_split_raw` whose `repository_documents` is above 0.0. A `repository_documents` of 0.0, or a `rank_check` `not_run` with reason `code_mode` or `raw_cap`, is not completion: the packet and reason are posted on #873 as a gap, the share is not passed to #826, and the attempt counts against the cap (decision 7627227897 points 4 and 5).
   - Gate it blocks: closing #873, and resuming #826 under decision 7617694530 point 8.
2. **CI step for the new test.** Optional. The existing telemetry tests are not in CI either (`.github/workflows/dotnet-verification.yml` runs no `.claude/hooks/tests` or `scripts/tests` analyzer file). Not on the verdict path. Responsible: a later governance pull request if Hari wants it. Blocks nothing.

## Reading list

```reading-list
base 6a1c5b03a80a3f6240af03370a3a9a97a662784b
change docs/operations/factory-braintrust.md
change scripts/analyze-claude-local-usage.py
change scripts/tests/test_analyze_claude_local_usage.py
section docs/operations/factory-braintrust.md heading Routine factory use
section docs/operations/factory-braintrust.md heading Publish a closed local session
section scripts/analyze-claude-cloud-usage.py symbol check_project
section scripts/analyze-claude-cloud-usage.py symbol next_cursor
section scripts/analyze-claude-cloud-usage.py symbol read_rows
section scripts/analyze-claude-cloud-usage.py lines 17-30
section scripts/publish-session-usage.py symbol connection
section scripts/publish-session-usage.py symbol private_path
section .claude/settings.json lines 1-38
section scripts/docs-skip-gate.py lines 130-140
section scripts/build-file-allowlist.txt lines 1-4
section scripts/build-file-gate.py lines 1-30
section .github/workflows/docs-advisory.yml lines 1-23
section .claude/hooks/tests/test_factory_telemetry.py lines 1460-1480
section .claude/hooks/tests/test_factory_telemetry.py lines 1970-1990
section scripts/tests/test_analyze_claude_cloud_usage.py lines 1-40
section .github/CODEOWNERS lines 1-13
section .github/workflows/dotnet-verification.yml lines 296-335
section docs/agents/factory-planning.md heading Item lifecycle step 1: Plan and plan check
section docs/agents/pull-requests.md heading Rules
section docs/agents/factory-edge-cases.md heading Check cap extension
section AGENTS.md heading Hard safety rules
section docs/agents/factory.md lines 43-45
```

## Sources

- Claude Code "Monitoring", https://code.claude.com/docs/en/monitoring-usage, read 2026-12-11 with the fetch tool and as markdown with `curl`: "Quick start" (delivery check, `--debug-file`, `[3P telemetry]`); "Administrator configuration" (repository settings ignored for exporter variables; `OTEL_*` not passed to subprocesses); "Common configuration variables" (`OTEL_EXPORTER_OTLP_LOGS_ENDPOINT`, `_LOGS_PROTOCOL`, `_LOGS_HEADERS`, the content variables, `OTEL_LOG_RAW_API_BODIES` with `file:<dir>` and `body_ref`); "Metrics cardinality control" (`OTEL_METRICS_INCLUDE_RESOURCE_ATTRIBUTES` default `true`, `OTEL_METRICS_INCLUDE_REPOSITORY` from v2.1.269); "Standard attributes" (`agent_id` from v2.1.310); "Repository attributes"; the event sections; "API response body event" (`index.jsonl`, v2.1.274); "Cost counter" (`agent.name` real names from v2.1.273).
- Claude Code "Monitoring", same page, read again 2026-12-11 with `curl`: "Event correlation attributes" (order by `event.timestamp`, then `event.sequence`); "How managed settings lock the OTLP destination" (a launcher's OTLP endpoint).
- Claude Code settings reference, https://code.claude.com/docs/en/settings-reference.md, read 2026-12-11 with `curl`: "Variables Claude Code ignores in `env`" (the exporter, content and resource-host variables are ignored in project and local settings from v2.1.282; `OTEL_RESOURCE_ATTRIBUTES` is not in that list; `CLAUDE_CODE_EXPERIMENTAL_CODE_MODE` counts only from the shell, user settings or a `--settings` file); "How `env` values interact with your shell" (the Desktop start environment takes precedence for variables it already sets).
- Claude Code "Run tool calls from code with Code Mode", https://code.claude.com/docs/en/code-mode.md, read 2026-12-11 with `curl`: "Requirements", "Surface" (terminal only; not the Desktop app); "Try Code Mode" (ignored in a project's settings files); the `REPL` tool that runs the code, and `tool_result` events under each called tool's usual name.
- Claude Code "Desktop application", https://code.claude.com/docs/en/desktop.md, read 2026-12-11 with `curl`: "Environment variables in local sessions" and "Set environment variables for local sessions" (saved local environments; `~/.claude/settings.json` `env` for every local session).
- Braintrust "Send OpenTelemetry traces and logs to Braintrust", https://docs.braintrust.dev/integrations/sdk-integrations/opentelemetry/send-traces-and-logs, read 2026-12-11 with `curl`: "Send logs" (EU logs endpoint `https://api-eu.braintrust.dev/otel/v1/logs`, OTLP HTTP with `application/json`, `OTEL_EXPORTER_OTLP_LOGS_HEADERS` with `Authorization=Bearer ...,x-bt-parent=project_id:...`).
- Braintrust "OpenTelemetry attributes and events", https://docs.braintrust.dev/integrations/sdk-integrations/opentelemetry/attributes, read 2026-12-11: "Log records" (attributes to `metadata`, body to `output`, Claude Code prompts and responses to `input` and `output`).
- Braintrust SQL reference, "Datetime comparisons" (`created >= '<RFC 3339>' AND created < '<RFC 3339>'`), read 2026-12-11 through the Braintrust documentation search tool, https://docs.braintrust.dev/reference/sql/query-structure#datetime-comparisons; the same page's cursor paging (`_pagination_key` sort, `OFFSET '<CURSOR_TOKEN>'`), as quoted in check 7619902500 finding 2.

## Open questions for Hari

1. **Accept deployment assumption 10 by name?** Running measured sessions in the Code tab (decision 7627227897 point 5) relies on Claude Code in a Code tab session getting the C1 item 4 `env` block from `~/.claude/settings.json` and the raw-body variable from a saved local environment. The Desktop documentation says both reach local sessions, except a variable Desktop's own start environment already sets; it does not list which variables the first-party app sets. Example: if the app set `OTEL_LOGS_EXPORTER` itself, the measured session would export nothing, the delivery check of C1 item 8 would show no `claude_code.user_prompt` event, and the attempt would count against the cap of two.
   - (a) Accept it by name. The measured session shows it live at its first step (C1 item 8) and in A3; a failure there costs one of the two attempts.
   - (b) Do not accept it: before the measured session, Hari runs one short Code tab session after setup and confirms the delivery check, outside the cap.

   Recommendation: (a). The first step of the measured session is already that same delivery check, so (b) adds a session and shows nothing (a) does not.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope. In particular: a change under `.claude/`, an analyzer key outside C2, a query other than the C2 "Read" text, or a different evidence path.

## Size estimate

Estimates, from the size of `scripts/analyze-claude-cloud-usage.py` and its test on the base commit, 2026-12-11; size is reported, not enforced.

| PR | Files | Changed lines (estimate) |
|---|---|---|
| `local-direct` | 3 | 1,400 |
