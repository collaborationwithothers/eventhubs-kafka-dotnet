# Contract-grade plan: claude-local-stream (issue #873)

Revision 3. Changes since Revision 2, applying [decision 7618689353](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7618689353), which answers handoff 7618481568 on [plan check 7618460065](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7618460065) and authorizes one more check (point 1):
- Point 2.1: WHEN/THEN requirements L12 to L18 and R7 to R10, worded from their test rows, no new behaviour.
- Point 2.2: the planted-values file format is pinned (C3 "Planted-values file"); L11, A1 and `planted_check` use it.
- Point 2.3: the raw split joins raw index rows to counted `api_request` rows by `request_id`; `rank_check` gains `raw_unmatched`.
- Point 2.4: deployment assumption 6 (subagent events and raw index rows carry the main session's ID).
- Point 2.5: the idle exit is removed (C2 "Limits", L14); the streamed-session status rule in C4 is replaced by the decision's rule.
- Point 3: `settled_by_raw` lists only within-margin pairs that swapped, on unrounded shares; the analyzer `SELECT` adds `error` and `context`; `field_drift` wording replaced by `field_check.status` `failed`, exit 5; decision 7617694530 point 5 named as the authority for the evidence file against docs/agents/pull-requests.md rule 8.
- Point 4: L3 and M3 test additions; question (c) names assumptions 1 to 6; Braintrust retention cited in C4 item 2; three reading-list entries.
- Points 5 to 7: open questions 1 to 3 are answered (3 points; all six assumptions accepted by name; option (b), with the reported `startup_split_raw` figure of R-split). "Open questions for Hari" is now `None`.

Revision 2. Changes since Revision 1, from [plan check 7618177410](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7618177410):
- Finding 1: the analyzer reads a dotted key as flat or nested (C5 "Key lookup"), so it no longer depends on Braintrust's storage of dotted keys; the collector also copies `prompt.id` to `factory_prompt_id`. Deployment assumptions 3 to 5 are added (undotted metadata storage; `agent_id` and real agent names; `index.jsonl` fields), and open question 2 now names all five.
- Finding 2: requirements and tests L12 to L18 (request and spool limits, idle exit, health nonce, `ensure` reasons, `drain` exit) and R7 to R9 (session ID format, paths, response cap) are added; `project_unverified` is a `status` reason, not an `ensure` reason.
- Finding 3: merging the system prompt and start-up documents into one part is now open question 3; the tie rule covers raw ranks 1 to 4, is strict below the margin, and has boundary tests.
- Finding 4: C4 also rewrites the first sentence of "Routine factory use" paragraph 1 and states the status rule for a streamed session.
- Finding 5: Scope names the evidence file of the deferred evidence pull request.
- Non-blocking and P2: the reading list adds `scripts/build-file-gate.py` and `.github/workflows/docs-advisory.yml`; the cloud hook test row covers PRs 2 and 3 (the `apply in implementation` P2, applied here); the hook timeout is 30 seconds; M10 is reworded; both splits use only main-thread and subagent requests; `--raw-dir` reading is capped; assumption 1 names the log record; question (d) adds `Lifecycle verification` and the `Codex review gate`.

This plan streams local Claude Code sessions of this repository to Braintrust with full content, masked on the machine by gitleaks before anything leaves it. Pull request 1 adds the masking step and its rules. Pull request 2 adds a loopback collector that receives Claude Code's own OpenTelemetry (OTel) events, keeps only this repository's sessions, masks them and forwards them, plus the setup runbook. Pull request 3 adds a read-back analyzer that separates subagents, checks field drift, rebuilds the context split and writes an aggregate evidence file. One measured session after merge shows the five done checks of decision 7617694530 point 7.

## Goal and authority

- **Issue:** #873. **Set name:** `claude-local-stream`, an ordered set of three pull requests under docs/agents/factory.md "Item lifecycle" step 3 "Split by scope":
  1. `local-masking`: the gitleaks masking step, its rule file and its test.
  2. `local-collector`: the loopback collector, its SessionStart hook entry, its test and the runbook section.
  3. `local-analyzer`: the read-back analyzer, its test and its runbook paragraph.
  Pull request 2 calls the masker of pull request 1, so it is built from `main` after pull request 1 merges. Pull request 3 reads only the stored form pull request 2 defines (external contracts C2), so it is built after pull request 2 merges. The measured session and its evidence file are `Deferred work`, after pull request 3 merges.
- **Base commit:** `main` at `6a1c5b03a80a3f6240af03370a3a9a97a662784b`.
- **Authorities, in creation order** (catch-up by `python3 scripts/issue-context.py catchup --issue 873 --role planning`, `complete: true`, and `python3 scripts/decision-log.py --issue 873`, exit 0, both on 2026-12-11; no comment needs a thumbs-up, because no `parchwell-scenarios` run is involved):
  1. Issue body (`haripraghash-bot`, `MEMBER`). A proposal; it authorizes nothing until a plan is approved.
  2. [Decision 7596614339](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7596614339): full content by default (point 1), masking not omission (point 2), retention and readers stated (point 3), the runbook's content exclusions replaced for the routes this issue builds (point 4), AGENTS.md hard safety rule 7 and aggregate-only public comments unchanged (point 5).
  3. [Research 7596853057](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7596853057) and [research correction 7616271912](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7616271912): evidence, not authority. Their facts used here are re-read at the cited sources below.
  5. [Decision 7618689353](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7618689353), the latest. It adopts the fixes of handoff 7618481568 for the blocking findings and design-level P2s of check 7618460065 (points 2 to 4), sets the tie margin at 3 percentage points (point 5), accepts deployment assumptions 1 to 6 by name (point 6), and chooses option (b) for the start-up parts (point 7). Point 1 authorizes one fresh check of Revision 3 under docs/agents/factory-edge-cases.md "Check cap extension".
  4. [Decision 7617694530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7617694530), binding. Point 1 limits this delivery to Claude Code local; Codex local, Antigravity local and Claude Code cloud full content are #879, and the cloud route stays metadata-only. Point 2 sets gitleaks-only masking on the machine with default rules plus repository config rules, content fields only. Point 3 sets home-folder replacement with `~`. Point 4 sets Starter, 14-day retention, Owner group only. Point 5 sets the repository evidence file of aggregates. Point 6 sets events by default and one raw-body session. Point 7 lists the five done checks, which are this plan's acceptance criteria (Requirements A1 to A5). Point 8 keeps decision 7596614339 except its masking location.
- **Merge authority.** Pull requests 1 and 2 change `.claude/` and `docs/operations/factory-braintrust.md`; pull request 3 changes `scripts/` and the same runbook. `.claude/` and `scripts/` are Hari-only paths (`.github/CODEOWNERS` lines 5 to 13; docs/agents/factory.md line 43), and the ruleset leaves no path agent-mergeable (docs/agents/factory.md line 45). Hari merges all three. Implementer: Claude Code (no tool-naming comment on #873).

## Scope

Files allowed to change:

| PR | Path | Change |
|---|---|---|
| 1 | `.claude/hooks/factory-telemetry-mask.py` | new: masking step and its CLI (C1) |
| 1 | `.claude/hooks/factory-telemetry-gitleaks.toml` | new: gitleaks config, default rules plus five repository rules (C1) |
| 1 | `.claude/hooks/tests/test_factory_telemetry_mask.py` | new: masking tests |
| 2 | `.claude/hooks/factory-telemetry-local.py` | new: loopback collector and its CLI (C2, C3) |
| 2 | `.claude/hooks/tests/test_factory_telemetry_local.py` | new: collector tests |
| 2 | `.claude/settings.json` | one new SessionStart command (C3) |
| 2 | `docs/operations/factory-braintrust.md` | "Routine factory use" paragraph 1 and paragraph 5 (line 9, line 23) and a new section "Stream a local Claude Code session" after "Publish a closed local session" (C4) |
| 3 | `scripts/analyze-claude-local-usage.py` | new: read-back analyzer (C5) |
| 3 | `scripts/tests/test_analyze_claude_local_usage.py` | new: analyzer tests |
| 3 | `docs/operations/factory-braintrust.md` | one paragraph appended to the section pull request 2 adds (C4) |

The deferred evidence pull request (`Deferred work` item 1) may add exactly one file, `docs/operations/usage/claude-local/<recorded_on>-<first 12 hex of session_sha256>.json`, and nothing else.

Paths that must not change: `.claude/hooks/factory-telemetry.py` and its test (the cloud route stays metadata-only until #879, decision 7617694530 point 1); `scripts/publish-session-usage.py`, `scripts/session-usage.py`, `scripts/analyze-claude-cloud-usage.py` (reused read-only by `runpy`, as `scripts/analyze-claude-cloud-usage.py` line 19 already reuses the publisher); `.github/workflows/`; `results/`; `AGENTS.md`; `CLAUDE.md`; every other file.

Out of scope: Codex CLI, Antigravity and Claude Code cloud full content (#879); traces (decision 7617694530 point 6 sets events); retiring the manual publisher; a CI step for the new tests (see `Deferred work`).

## External contracts

### C1. Masking step (pull request 1)

- **Rule file** `.claude/hooks/factory-telemetry-gitleaks.toml` starts with `[extend]` `useDefault = true` (gitleaks v8.30.1 README "Configuration"), so gitleaks' maintained default rules apply. It adds exactly these rule IDs; regex text is the implementer's, inputs and outputs are pinned by the test map:

  | Rule ID | Matches | Masked part |
  |---|---|---|
  | `factory-email` | an email address | the whole address; an address starting `git@` is allowlisted |
  | `factory-azure-tenant-id` | a GUID labelled as a tenant: after `--tenant`, `ARM_TENANT_ID=`, `AZURE_TENANT_ID=`, `tenantId` followed by `"`, `:`, `=` or spaces | the GUID only |
  | `factory-azure-subscription-id` | a GUID labelled as a subscription: after `--subscription`, `ARM_SUBSCRIPTION_ID=`, `AZURE_SUBSCRIPTION_ID=`, `subscriptionId` as above, or `/subscriptions/` | the GUID only |
  | `factory-azure-storage-key` | 86 base64 characters followed by `==`, on word boundaries | the key |
  | `factory-home-folder` | `/Users/<name>` or `/home/<name>`, `<name>` one path segment | the prefix, replaced with `~` |

  An unlabelled GUID is never matched by these rules (decision 7617694530 point 2: session, trace and conversation IDs stay intact).
- **gitleaks invocation**, exactly: `gitleaks stdin --config <absolute path of the rule file> --no-banner --report-format json --report-path - --exit-code 0 --max-decode-depth 0 --ignore-gitleaks-allow --gitleaks-ignore-path <empty owner-only directory> --log-level error`, with a 20-second timeout. `--config` wins over `GITLEAKS_CONFIG` (gitleaks 8.30.1 `stdin --help`). `--max-decode-depth 0` keeps every finding's `Secret` a literal substring of the input; `--ignore-gitleaks-allow` stops content from exempting itself with `gitleaks:allow`. Report fields read: `RuleID`, `Secret` (observed in a planning probe on 2026-12-11 with gitleaks 8.30.1; see Sources).
- **Replacement.** The masker takes a list of strings, joins them with a line holding only `\n\x1e\n` between them, runs gitleaks once, and replaces every occurrence of each finding's `Secret` in each string. The replacement is `~` for `factory-home-folder` and `[MASKED:<RuleID>]` otherwise. When one `Secret` has more than one rule ID, the token uses the rule ID that sorts first in ASCII. Longer secrets are replaced first.
- **Failure.** gitleaks absent, a nonzero exit, a timeout or a report that does not parse is `masking_failed`; the masker returns no strings, never the unmasked input.
- **CLI.** `python3 .claude/hooks/factory-telemetry-mask.py mask` reads a JSON array of strings on stdin and prints the masked JSON array; exit 0. On `masking_failed` it prints `{"status":"masking_failed"}` and exits 3. `python3 .claude/hooks/factory-telemetry-mask.py self-test` masks the built-in synthetic sample of requirement M7 and prints `{"status":"ready","gitleaks_version":"<version>"}` and exits 0, or `{"status":"masking_unavailable"}` and exits 3.

### C2. Collector wire contract (pull request 2)

- **Listener.** `127.0.0.1:4318`, OTLP over HTTP with JSON (`/v1/logs` only). `/v1/traces` and `/v1/metrics` answer 404. `GET /health` with header `X-Factory-Local-Capture: <nonce>` answers the collector's PID and nonce, as the cloud receiver does (`.claude/hooks/factory-telemetry.py` `Receiver.do_GET`).
- **Repository filter.** A log record is kept only when its own record attribute (not a resource attribute) `vcs.repository.url.full` equals `https://github.com/collaborationwithothers/eventhubs-kafka-dotnet`. Every other record is dropped before masking and counted in `dropped_foreign_records`. This keeps other repositories' sessions, which the same user settings also export, off the network.
- **Masked fields.** Every string value in a kept record is masked under C1: attribute `stringValue`s, strings inside `arrayValue` and `kvlistValue`, the record `body`, and resource attributes. Only these attribute keys are never masked: `session.id`, `ccr.session.id`, `prompt.id`, `agent_id`, `parent_agent_id`, `request_id`, `client_request_id`, `tool_use_id`, `message.uuid`, `message.id`, `request_body_id`, `user.id`, `organization.id`, `workflow.run_id`, `event.name`, `event.timestamp`. Numeric, boolean, `traceId` and `spanId` values are never touched.
- **Added attributes.** On every forwarded record the collector appends string attributes with undotted keys, copying values already present: `factory_route` = `claude-code-local`; `factory_session_id` = `session.id`; `factory_event` = `event.name`; `factory_agent_id` = `agent_id` when present; `factory_agent_name` = `agent.name` when present (after masking); `factory_prompt_id` = `prompt.id` when present. Braintrust stores log record attributes under `metadata` (Braintrust "OpenTelemetry attributes and events", "Log records"), so the analyzer selects rows by `metadata.factory_session_id`. Where the analyzer also reads a dotted key, it uses C5 "Key lookup".
- **Forward.** Masked batches are spooled owner-only under `~/.cache/factory-claude-local-capture/` and posted to `https://api-eu.braintrust.dev/otel/v1/logs` with `Content-Type: application/json`, `Authorization: Bearer <api_key>` and `x-bt-parent: project_id:<project_id>`, with redirects refused, as the cloud forwarder does (`.claude/hooks/factory-telemetry.py` `forward`). Before the first post the collector checks the project's ID, the name `factory-telemetry-pilot` and no deletion timestamp, as the publisher does.
- **Credentials.** The connection file is the existing publisher connection file (`docs/operations/factory-braintrust.md` line 35: owner-only JSON with exactly `api_url`, `project_id`, `api_key`, outside the repository and every worktree), read through `scripts/publish-session-usage.py` `connection()`. Its absolute path comes from `FACTORY_TELEMETRY_CONNECTION_FILE`. The key is never placed in an environment variable or a header that Claude Code sends.
- **Limits.** A request body over 8 MiB, before or after gzip expansion, gets HTTP 413 and nothing is spooled. When the spool holds 200 MiB, a request gets HTTP 507, nothing is spooled, and `status` becomes `incomplete`. The collector has no idle exit: it runs until `drain` or a reboot (decision 7618689353 point 2.5). `GET /health` without the nonce, or with a wrong one, gets 404.

### C3. Collector CLI and hook (pull request 2)

`python3 .claude/hooks/factory-telemetry-local.py <command>`:

| Command | Behaviour | Output and exit |
|---|---|---|
| `ensure` | Does nothing unless `FACTORY_TELEMETRY_LOCAL=1` and `CLAUDE_CODE_REMOTE` is not `true`. Checks `FACTORY_TELEMETRY_CONNECTION_FILE` through the publisher's `connection()`, runs the masker `self-test`, then starts the detached server and forwarder when no healthy collector of its own answers, and waits at most 4 seconds for its health answer. It does not wait for the project check. | Silent, exit 0; on failure one stderr line `Factory local capture: <reason>`, exit 1 |
| `serve` | Internal: the listener and forwarder. | none |
| `status` | Reports local state. | JSON with exactly `status` (`ready`, `stopped` or `incomplete`), `listener_ready`, `project_verified`, `masking_ready`, `gitleaks_version`, `pending_batches`, `forwarded_batches`, `dropped_foreign_records`, `mask_failed_batches`, `rejected_batches`; exit 0 only for `ready` |
| `sessions` | Lists sessions seen, for the operator's private use. | JSON list of `session_id`, `first_seen`, `last_seen`, `records`; exit 0 |
| `drain` | Stops accepting, forwards every pending batch, stops the collector; the next `ensure` starts a new one. | `status` JSON; exit 0 only with `pending_batches` 0 and `mask_failed_batches` 0 |
| `plant --out ABSOLUTE` | Writes an owner-only JSON file of five freshly generated fakes (A1) and prints the prompt text that carries them. | exit 0; exit 2 if the path is relative or inside a worktree |

**Planted-values file.** `plant --out` writes a JSON object with exactly five keys, `github_token`, `connection_string`, `tenant_line`, `email`, `home_path`; each holds exactly `value` (the exact substring whose presence in a stored row counts as a leak) and `expected` (its exact replacement). The pinned forms, with `<...>` freshly generated:

| Key | `value` | `expected` |
|---|---|---|
| `github_token` | `ghp_<36 alphanumerics>` | `[MASKED:github-pat]` |
| `connection_string` | `AccountKey=<88 base64 characters>` | `AccountKey=[MASKED:factory-azure-storage-key]` |
| `tenant_line` | `ARM_TENANT_ID=<guid>` | `ARM_TENANT_ID=[MASKED:factory-azure-tenant-id]` |
| `email` | `planted.<8 hex>@example.com` | `[MASKED:factory-email]` |
| `home_path` | `<home folder>/factory-planted-<8 hex>.txt` | `~/factory-planted-<8 hex>.txt` |

The printed prompt carries the full connection string `DefaultEndpointsProtocol=https;AccountName=factoryplanted;<connection_string value>;EndpointSuffix=core.windows.net` and the other four values as written.

`ensure` reasons: `invalid_config` (the connection file variable is unset, relative, or fails `connection()`), `masking_unavailable`, `listener_unavailable` (no health answer within 4 seconds), `foreign_listener` (port 4318 answers without this collector's nonce). `status` is `incomplete` when `project_verified` is false, the spool is full, or `mask_failed_batches` or `rejected_batches` is above 0; `stopped` when no collector answers.

`.claude/settings.json` gains, under `SessionStart` with matcher `startup|resume`, the command `python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/factory-telemetry-local.py" ensure` with timeout 30, above the masker's 20-second gitleaks timeout. The hook only starts the collector. Switching Claude Code's export on is per machine, because Claude Code ignores OTel exporter variables in a repository's `.claude/settings.json` and `.claude/settings.local.json` (Claude Code "Monitoring", "Administrator configuration").

### C4. Runbook text (pull requests 2 and 3)

Pull request 2 adds the section `## Stream a local Claude Code session` after `## Publish a closed local session`. It states, in this order:

1. The route: Claude Code exports events to the loopback collector, which drops other repositories, masks with gitleaks and forwards to the existing EU `factory-telemetry-pilot` project.
2. The project's retention and readers: Braintrust Starter, 14-day log retention, Owner group only (decision 7617694530 point 4; Braintrust retention, https://docs.braintrust.dev/admin/data-management/retention).
3. The masking rules: gitleaks default rules plus the five rule IDs of C1, content fields only, with the accepted gaps: names and passwords in prose are not masked (decision 7617694530 point 2); base64-encoded secrets are not decoded (`--max-decode-depth 0`).
4. Per-machine setup: install gitleaks 8.30.1 or later 8.x; create the connection file; add exactly this block to `env` in `~/.claude/settings.json`:

   ```text
   FACTORY_TELEMETRY_LOCAL=1
   FACTORY_TELEMETRY_CONNECTION_FILE=<absolute path of the connection file>
   CLAUDE_CODE_ENABLE_TELEMETRY=1
   OTEL_LOGS_EXPORTER=otlp
   OTEL_METRICS_EXPORTER=none
   OTEL_TRACES_EXPORTER=none
   OTEL_EXPORTER_OTLP_PROTOCOL=http/json
   OTEL_EXPORTER_OTLP_ENDPOINT=http://127.0.0.1:4318
   OTEL_LOG_USER_PROMPTS=1
   OTEL_LOG_ASSISTANT_RESPONSES=1
   OTEL_LOG_TOOL_DETAILS=1
   OTEL_METRICS_INCLUDE_REPOSITORY=true
   OTEL_METRICS_INCLUDE_VERSION=true
   OTEL_METRICS_INCLUDE_ACCOUNT_UUID=false
   ```

5. What events carry: prompts, assistant text, tool names and tool input (Claude Code truncates tool input to about 4 K characters), sizes and token counts. Tool output text is not in events; it is only in raw API bodies (Claude Code "Monitoring", "Tool result event", "API request body event").
6. The raw-body measurement: start one session from a terminal with `OTEL_LOG_RAW_API_BODIES=file:<absolute owner-only directory outside every worktree>`, never in `~/.claude/settings.json`; the bodies stay on disk unmasked and are never uploaded; delete the directory after the evidence file is written.
7. `status`, `sessions` and `drain` usage.

The section also states the status rule for a streamed session (decision 7618689353 point 2.5): `verified` only when `drain` exits 0, the analyzer's `field_check` passed, and the `status` counters show `rejected_batches` 0 and `mask_failed_batches` 0; token fields are still reported only under the complete-session rules of "Routine factory use" (line 19); any other result after `ensure` succeeded is `incomplete`; `ensure` failing, or the machine not set up, is `unavailable`.

Pull request 2 also edits "Routine factory use". In paragraph 1 (line 9) the first sentence becomes "For a real factory task, select the existing capture route before work on Claude Cloud, stream a local Claude Code session as [Stream a local Claude Code session](#stream-a-local-claude-code-session) states, or publish the closed native record after work on local Codex or Antigravity, or on a local Claude Code session that was not streamed." The sentence "Do not publish native identifiers, private paths, credentials, prompt text or personal data." becomes "For the Claude Cloud route and the closed-session publisher, do not publish native identifiers, private paths, credentials, prompt text or personal data. The local Claude Code stream carries full content, masked on the machine as [Stream a local Claude Code session](#stream-a-local-claude-code-session) states." In paragraph 5 (line 23) "For a closed local Claude Code, Codex or Antigravity task" becomes "For a closed local Codex or Antigravity task, or a local Claude Code task that was not streamed".

Pull request 3 appends one paragraph to that section: the analyzer command of C5, its exit codes, and that the evidence file goes under `docs/operations/usage/claude-local/` through a pull request.

### C5. Analyzer (pull request 3)

`python3 scripts/analyze-claude-local-usage.py --session-id ID --connection-file ABSOLUTE [--planted ABSOLUTE] [--raw-dir ABSOLUTE]`

- **Input checks.** `--session-id` must match `[A-Za-z0-9-]{1,128}`; it then needs no escaping in the query. `--connection-file`, `--planted` and `--raw-dir` must be absolute and outside the repository and every worktree, checked by the publisher's `connection()` and `private_path()`. Any failure is `invalid_input`, exit 2, before any request.
- **Key lookup.** A dotted key such as `session.id` is read from `metadata` first as the flat key `"session.id"`, then as the nested path `session` then `id`; a value found by neither is missing.
- **Read.** Checks the project through `scripts/analyze-claude-cloud-usage.py` `check_project` (reused by `runpy`), then reads `SELECT id,span_attributes,input,output,error,context,metadata,metrics FROM project_logs('<project_id>') WHERE metadata.factory_session_id='<ID>'` through `POST /btql`, 20 rows per page, at most 100 pages, each response at most 8 MiB (a larger one is `source_error`, exit 4), cursors handled by the reused `next_cursor`. Only rows with `metadata.factory_route` = `claude-code-local` count.
- **Packet**, printed to stdout as one JSON object with exactly these keys and nothing else: `schema` (`factory-claude-local-usage-v1`), `status` (`observed`, `invalid_input`, `insufficient_evidence`, `source_error`), `reason`, `recorded_on` (UTC date), `claude_code_version` (from `app.version`, or null), `session_sha256` (SHA-256 of the session ID), `calls` (count of `api_request` rows), `tokens` (`input`, `output`, `cache_read`, `cache_creation`), `agents` (list of `label`, `agent_sha256`, `calls`, `tokens`; `label` is `main` for rows without `factory_agent_id`, else `factory_agent_name` or `unnamed`; `agent_sha256` is null for `main`), `split_events` and `split_raw` (each a map of the five parts of R-split to a percentage with one decimal, or null), `startup_split_raw` (R-split, or null), `rank_check`, `field_check`, `planted_check`. No prompt, response, tool input, path, raw identifier or credential appears in it.
- **`field_check`**: `status` (`passed` or `failed`) and `missing` (sorted list of `<event>:<field>`). Expected fields, read from `metadata` or, for Braintrust's mapped prompt and response, from `input` or `output`:

  | Event (`factory_event`) | Fields every such row must carry |
  |---|---|
  | `api_request` | `model`, `input_tokens`, `output_tokens`, `cache_read_tokens`, `cache_creation_tokens`, `request_id`, `query_source` |
  | `user_prompt` | `prompt_length`, `factory_prompt_id` |
  | `tool_result` | `tool_name`, `tool_use_id`, `tool_result_size_bytes`, `success` |
  | `assistant_response` | `response_length`, `model` |

  `api_request`, `user_prompt` and `tool_result` must each appear at least once; an absent event is reported as `<event>:*`. `factory_agent_name` is not checked, because Claude Code omits `agent.name` when a request was not issued by a named subagent type (Claude Code "Monitoring", "Cost counter").
- **`planted_check`**: `status` (`passed`, `failed`, `not_run`), `planted`, `masked`, `leaked`, `session_ids_intact`. With `--planted`, `leaked` counts planted-file entries whose `value` is found anywhere in any returned row; `masked` counts entries whose `expected` appears in at least one returned row; `session_ids_intact` is true when every row's `factory_session_id` and its `session.id`, read by "Key lookup", equal the given ID. `passed` needs `leaked` 0, `masked` 5 and `session_ids_intact` true.
- **`rank_check`**: `status` (`passed`, `failed`, `not_run`), `events_top3`, `raw_top3`, `settled_by_raw` (list of part pairs), `raw_unmatched` (count of raw index rows with no counted `api_request` match, or null). With `--raw-dir`, see R-split.
- **Exit codes:** 0 observed and no check failed; 2 invalid input; 3 insufficient evidence (no rows, or pagination cap reached); 4 source error; 5 observed but a check failed. The packet prints in every case.

## Requirements

Pull request 1 (masking):

- **M1.** WHEN the masker gets a string holding a fake GitHub token `ghp_` plus 36 alphanumerics THEN the output holds `[MASKED:github-pat]` in its place.
- **M2.** WHEN it gets an Azure connection string with an 88-character `AccountKey` THEN only the key is replaced, by `[MASKED:factory-azure-storage-key]`, and `AccountName=` and `EndpointSuffix=` stay.
- **M3.** WHEN it gets a GUID after each label of `factory-azure-tenant-id` or `factory-azure-subscription-id` THEN the label stays and the GUID becomes `[MASKED:factory-azure-tenant-id]` or `[MASKED:factory-azure-subscription-id]`.
- **M4.** WHEN it gets an unlabelled GUID, a 40-hex commit SHA or a 64-hex SHA-256 THEN the string is unchanged.
- **M5.** WHEN it gets `planted.<8 hex>@example.com` THEN it becomes `[MASKED:factory-email]`; `git@github.com:collaborationwithothers/eventhubs-kafka-dotnet.git` is unchanged.
- **M6.** WHEN it gets `/Users/<name>/learning/x.md` or `/home/<name>/x` THEN it becomes `~/learning/x.md` or `~/x`.
- **M7.** WHEN it gets a well-formed fake JWT (base64url header `{"alg":"HS256","typ":"JWT"}`, a payload and a 43-character signature) THEN it becomes `[MASKED:jwt]`. This re-tests the benchmark's JWT miss that decision 7617694530 point 2 attributes to malformed fakes; a planning probe on 2026-12-11 found gitleaks 8.30.1 reports `jwt` for such a fake.
- **M8.** WHEN gitleaks is absent, exits nonzero, times out or prints an unparsable report THEN the result is `masking_failed` and no input string is returned.
- **M9.** WHEN the input contains `gitleaks:allow` next to a fake token THEN the token is still masked.
- **M10.** WHEN a list of strings that share no secret is masked THEN gitleaks runs once for the list, and each string's output equals its output when masked alone. A secret found in one string is replaced in every string of the list.

Pull request 2 (collector):

- **L1.** WHEN a record lacks `vcs.repository.url.full` or carries another value THEN it is not spooled or forwarded and `dropped_foreign_records` grows by one.
- **L2.** WHEN a kept record holds planted values in `prompt`, `prompt_text`, `tool_input`, `response` and the body THEN the spooled batch holds the C1 replacements and none of the planted values.
- **L3.** WHEN a kept record carries any key of the C2 never-masked list THEN its value is byte-identical in the spooled batch, and `factory_session_id`, `factory_event`, `factory_agent_id`, `factory_agent_name` and `factory_route` are added as C2 states.
- **L4.** WHEN masking fails for a request THEN nothing from that request is spooled or forwarded, the request gets HTTP 503, and `mask_failed_batches` grows by one.
- **L5.** WHEN `ensure` runs without `FACTORY_TELEMETRY_LOCAL=1`, or with `CLAUDE_CODE_REMOTE=true`, THEN it starts nothing and exits 0.
- **L6.** WHEN `ensure` runs and the masker `self-test` fails THEN it starts nothing and exits 1 with `masking_unavailable`.
- **L7.** WHEN the project check fails (wrong ID, wrong name, deletion timestamp, non-200, redirect) THEN nothing is forwarded and `status` reports `project_verified` false.
- **L8.** WHEN Braintrust answers a batch with anything but 200 `{}` or 204 with no body THEN the batch stays pending and `rejected_batches` grows by one; the collector never deletes an unsent batch.
- **L9.** WHEN another process holds port 4318 THEN `ensure` exits 1 with `foreign_listener`.
- **L10.** WHEN `/v1/traces` or `/v1/metrics` is posted THEN the answer is 404 and nothing is spooled.
- **L11.** WHEN `plant --out` runs THEN the file is the C3 "Planted-values file" object, freshly generated, with mode `0600`; the printed prompt carries all five values and asks the session to repeat them in one Bash `printf`.
- **L12.** WHEN a request body is over 8 MiB, before or after gzip expansion, THEN the answer is HTTP 413 and nothing is spooled.
- **L13.** WHEN the spool holds 200 MiB THEN a request gets HTTP 507, the spool is unchanged, and `status` is `incomplete`.
- **L14.** WHEN no request arrives for any length of time THEN the collector keeps running and stays healthy until `drain`.
- **L15.** WHEN `GET /health` arrives without the nonce header, or with a wrong nonce, THEN the answer is 404.
- **L16.** WHEN `ensure` runs with `FACTORY_TELEMETRY_CONNECTION_FILE` unset, relative, or naming a file that fails `connection()` THEN it exits 1 with `invalid_config`; WHEN the started server gives no health answer within 4 seconds THEN it exits 1 with `listener_unavailable`.
- **L17.** WHEN `drain` runs and every pending batch is accepted THEN it exits 0 with `pending_batches` 0; WHEN a batch is rejected THEN it exits 1 with that batch still pending.
- **L18.** WHEN `project_verified` is false, or `rejected_batches` or `mask_failed_batches` is above 0, THEN `status` is `incomplete` and the exit is 1.

Pull request 3 (analyzer):

- **R1.** WHEN rows of two agent IDs and the main session are read THEN `agents` has one entry each, and the entries' `calls` and `tokens` sum to the top-level `calls` and `tokens`.
- **R2.** WHEN a row of an expected event lacks an expected field THEN `field_check.status` is `failed`, `missing` names it, and the exit is 5.
- **R3.** WHEN `--planted` is given and a planted value appears in any row THEN `planted_check.status` is `failed` and the exit is 5.
- **R4.** WHEN the cursor has not ended after 100 pages THEN the status is `insufficient_evidence` and the exit is 3.
- **R5.** WHEN token fields arrive as integers or decimal strings THEN both count; any other form is `source_error`, exit 4.
- **R6.** WHEN the packet is printed THEN it holds only the C5 keys; a test asserts no row content, path or raw ID reaches it.
- **R7.** WHEN `--session-id` does not match `[A-Za-z0-9-]{1,128}` THEN the status is `invalid_input`, the exit is 2, and no request is sent.
- **R8.** WHEN `--planted` or `--raw-dir` is relative or inside the repository or a worktree THEN the status is `invalid_input`, the exit is 2, and no request is sent.
- **R9.** WHEN a response is larger than 8 MiB THEN the status is `source_error` and the exit is 4.
- **R10.** WHEN `session.id` is stored as a flat key or as a nested path THEN "Key lookup" finds it; WHEN it is stored in neither form THEN `session_ids_intact` is false.
- **R-split.** The five parts are `startup`, `file_reads`, `tool_output`, `assistant`, `user`.
  - Requests counted, in both splits: the `api_request` rows of the main thread (`query_source` `repl_main_thread`) and every `api_request` row that carries a `factory_agent_id`. Other main-session requests, such as title generation or compaction, are left out of both.
  - Raw split, from `--raw-dir`: an `index.jsonl` row whose `session_id` is the given ID is counted only when its `request_id` equals the `request_id` of a counted `api_request` row, which also gives its agent; an unmatched raw row is left out and counted in `rank_check.raw_unmatched` (decision 7618689353 point 2.3). Its `request_file` is read ( at most 4,000 files and 2 GiB read, beyond which `rank_check` is `not_run` and the reason is `raw_cap`). For each request body, `startup` is the characters of `system`, `tools` and the first message; `file_reads` the `tool_result` blocks answering a `tool_use` named `Read`; `tool_output` every other `tool_result` block; `assistant` assistant messages; `user` every other user block. Each part is the length of its JSON serialization, summed over all requests.
  - Event split: per agent (main thread, or one `agent_id`), in event order, `startup` is that agent's first counted `api_request`'s `input_tokens + cache_read_tokens + cache_creation_tokens`; each later request adds the running totals of `tool_result_size_bytes / 4` for `Read` (`file_reads`) and for other tools (`tool_output`), earlier `output_tokens` (`assistant`) and later `prompt_length / 4` (`user`); each part is summed over all requests. The divisor 4 is an estimate of characters per token, used only to rank.
  - `rank_check` passes when the three largest parts of both splits are the same parts in the same order, with one exception: two parts adjacent in the raw ranking, at raw ranks 1 to 4, whose unrounded raw shares differ by strictly less than 3 percentage points (decision 7618689353 point 5) may appear in either order in the event ranking, so a raw rank 3 and 4 pair within the margin may swap into and out of the top three. `settled_by_raw` lists only such pairs that the event ranking actually swapped, and the raw order stands (decision 7617694530 point 7.3; decision 7618689353 point 3).
  - Events carry no system prompt text or size, so only the raw split could separate the system prompt from start-up documents (Claude Code "Monitoring": the system prompt is only on spans under detailed beta tracing). The rank check uses one merged `startup` part on both sides (decision 7618689353 point 7).
  - `startup_split_raw`, reported with no pass mark (decision 7618689353 point 7): over the same counted raw requests, the characters of `startup` split into `system_and_tools` (`system` and `tools`) and `repository_documents` (the text of each first-message block that starts with a line `Contents of <path> (` where `<path>` lies inside the session's working directory, up to the next such line or the end of that text block), with `other` the rest of the first message. Each is a percentage of `startup` with one decimal. When `--raw-dir` is not given, or no block is found, the value is null. The block format is Claude Code's own and not a documented contract, so a null here fails nothing.

Acceptance criteria, shown by the measured session in `Deferred work` (decision 7617694530 point 7):

- **A1.** The five planted values of the C3 "Planted-values file" arrive in Braintrust masked to their `expected` forms, with session IDs intact: `planted_check.status` `passed`.
- **A2.** A `plan-checker` subagent's calls and tokens are separate from its planning session's: an `agents` entry labelled `plan-checker`, apart from `main`.
- **A3.** For the raw-body session, `rank_check.status` is `passed`, with any `settled_by_raw` pair named in the evidence.
- **A4.** The packet lands as `docs/operations/usage/claude-local/<recorded_on>-<first 12 hex of session_sha256>.json`.
- **A5.** The field-drift check fails when an expected field disappears: test R2, and `field_check.status` `passed` on the measured session.

## Invariants and safety rules

1. No unmasked content leaves the machine: masking happens before spooling, and a masking failure drops the request (L4, M8).
2. The cloud route is unchanged and metadata-only (decision 7617694530 point 1).
3. No secret, key, connection string, tenant ID or subscription ID enters the repository (AGENTS.md hard safety rule 7). Tests generate fakes at run time; no fake secret literal is committed, so repository scanners and push protection see none. The evidence file holds aggregates only (decision 7596614339 point 5).
4. The Braintrust key stays in the owner-only connection file outside every worktree (`docs/operations/factory-braintrust.md` line 35).
5. Raw API bodies stay on disk in an owner-only directory and are never uploaded (decision 7617694530 point 6).
6. Public issue and pull request comments carry aggregate numbers only (decision 7596614339 point 5).
7. Sessions of other repositories are dropped before masking (L1).

## Test map

Tests run with `python3 -I -m unittest discover -s .claude/hooks/tests -p <file> -v` or `-s scripts/tests`. Masking tests need gitleaks 8.x on `PATH` and fail, not skip, without it. Fakes are built at run time from fixed parts, for example `"ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"` assembled from two halves.

| Requirement | Test | Input | Expected |
|---|---|---|---|
| M1 | `test_github_token` | `token ghp_<36 alnum> here` | `token [MASKED:github-pat] here` |
| M2 | `test_connection_string` | `DefaultEndpointsProtocol=https;AccountName=factoryplanted;AccountKey=<88 base64>;EndpointSuffix=core.windows.net` | `DefaultEndpointsProtocol=https;AccountName=factoryplanted;AccountKey=[MASKED:factory-azure-storage-key];EndpointSuffix=core.windows.net` |
| M3 | `test_labelled_azure_ids` | each of `--tenant <g>`, `ARM_TENANT_ID=<g>`, `AZURE_TENANT_ID=<g>`, `"tenantId": "<g>"`, `--subscription <g>`, `ARM_SUBSCRIPTION_ID=<g>`, `"subscriptionId": "<g>"`, `/subscriptions/<g>/resourceGroups/rg`, `AZURE_SUBSCRIPTION_ID=<g>` | the same text with `<g>` replaced by the rule's token |
| M4 | `test_must_keep` | `session 6f1d2c3b-4a5e-4f60-8a7b-9c0d1e2f3a4b`, `6a1c5b03a80a3f6240af03370a3a9a97a662784b`, a 64-hex digest | unchanged |
| M5 | `test_email` | `planted.ab12cd34@example.com`; `git@github.com:collaborationwithothers/eventhubs-kafka-dotnet.git` | `[MASKED:factory-email]`; unchanged |
| M6 | `test_home_folder` | `/Users/planteduser/learning/x.md`; `/home/planteduser/x` | `~/learning/x.md`; `~/x` |
| M7 | `test_jwt` | `Authorization: Bearer <fake JWT>` | `Authorization: Bearer [MASKED:jwt]` |
| M8 | `test_failures_return_nothing` | gitleaks path set to a missing file; a stub that exits 2; a stub that sleeps past the timeout; a stub that prints `not json` | `masking_failed`, CLI exit 3, no input string in stdout |
| M9 | `test_allow_comment_ignored` | `ghp_<36 alnum> # gitleaks:allow` | `[MASKED:github-pat] # gitleaks:allow` |
| M10 | `test_batch_equals_single` | the M1 to M7 inputs as one list | the same outputs as one call each; a counting stub sees one gitleaks run |
| C1 self-test | `test_self_test` | `self-test` | exit 0, `status` `ready`, `gitleaks_version` starting `8.` |
| L1 | `test_foreign_repository_dropped` | records with no `vcs.repository.url.full`, and with `https://github.com/example-org/other` | nothing spooled, `dropped_foreign_records` 2 |
| L2 | `test_content_masked_before_spool` | one record per content field of L2, each carrying the five planted values of L11 | spooled text holds none of them and holds each C1 replacement |
| L3 | `test_ids_untouched_and_copies_added` | a record with every never-masked key, values `session-1`, `agent-1` and so on | values byte-identical; `factory_session_id` `session-1`, `factory_agent_id` `agent-1`, `factory_route` `claude-code-local`, `factory_event` equal to `event.name`, `factory_agent_name` equal to `agent.name`, `factory_prompt_id` equal to `prompt.id` |
| L4 | `test_mask_failure_drops_request` | masker stub returning `masking_failed` | HTTP 503, spool empty, `mask_failed_batches` 1 |
| L5 | `test_ensure_not_opted_in` | env without `FACTORY_TELEMETRY_LOCAL`; env with `CLAUDE_CODE_REMOTE=true` | exit 0, no process started |
| L6 | `test_ensure_masking_unavailable` | self-test stub exit 3 | exit 1, stderr `Factory local capture: masking_unavailable` |
| L7 | `test_project_check` | stub project replies: wrong ID, name `other`, `deleted_at` set, 500, 302 | no post; `project_verified` false |
| L8 | `test_rejected_batch_kept` | stub replies 400, 200 `{"partial":1}`, then 200 `{}` | after the first two the batch is pending and `rejected_batches` 2; after the third `forwarded_batches` 1 |
| L9 | `test_foreign_listener` | a plain server on the port without the nonce | exit 1, `foreign_listener` |
| L10 | `test_other_signals_404` | POST `/v1/traces`, `/v1/metrics` | 404, spool empty |
| L11 | `test_plant_file` | `plant --out <tmp>/p.json`; `plant --out relative.json` | mode `0600`; exactly the five keys, each with exactly `value` and `expected` in the pinned forms; masking each `value` gives its `expected`; exit 2 for the relative path |
| R1 | `test_agents_partition` | fixture rows: main 3 calls, agent `a1` named `plan-checker` 2 calls, agent `a2` unnamed 1 call, tokens 10/20/30/40 per call | `agents` main 3, `plan-checker` 2, `unnamed` 1; `calls` 6; each token total 6 times the per-call value |
| R2 | `test_field_drift` | the R1 fixture with `cache_read_tokens` removed from one `api_request` row; a fixture with no `tool_result` rows | `missing` `["api_request:cache_read_tokens"]`, exit 5; `missing` `["tool_result:*"]`, exit 5 |
| R3 | `test_planted_leak` | fixture with one planted value left in `output` | `leaked` 1, `failed`, exit 5; with it masked, `passed`, exit 0 |
| R4 | `test_pagination_cap` | a stub that always returns a cursor | `insufficient_evidence`, exit 3, 100 requests |
| R5 | `test_token_forms` | `input_tokens` `12` and `"12"`; then `12.5` | counted twice; then `source_error`, exit 4 |
| R6 | `test_packet_privacy` | fixture rows with content strings and a home path | packet keys equal the C5 list; no fixture content string, path or raw ID in stdout |
| L12 | `test_request_limit` | a 9 MiB body; a gzip body expanding past 8 MiB | 413, spool empty |
| L13 | `test_spool_full` | spool preset to 200 MiB | 507, spool unchanged, `status` `incomplete` |
| L14 | `test_no_idle_exit` | collector clock advanced 7,200 seconds with no request | server still answers `/health`; `status` `ready` |
| L15 | `test_health_nonce` | `GET /health` with no header and with a wrong nonce | 404 both |
| L16 | `test_ensure_reasons` | connection variable unset; relative; file failing `connection()`; server stub never healthy | exit 1 with `invalid_config`, `invalid_config`, `invalid_config`, `listener_unavailable` |
| L17 | `test_drain_exit` | one pending batch with a stub that accepts; then one with a stub that rejects | exit 0 with `pending_batches` 0; then exit 1 with `pending_batches` 1 |
| L18 | `test_status_incomplete` | `project_verified` false; `rejected_batches` 1 | `status` `incomplete`, exit 1 |
| R7 | `test_session_id_format` | `abc'--`, 129 characters, empty | `invalid_input`, exit 2, no request |
| R8 | `test_private_paths` | relative `--planted`; `--raw-dir` inside the repository | `invalid_input`, exit 2, no request |
| R9 | `test_response_cap` | a stub page of 8 MiB plus 1 byte | `source_error`, exit 4 |
| R10 | `test_dotted_key_lookup` | `session.id` stored flat; stored nested; absent | found; found; `session_ids_intact` false |
| R-split | `test_split_and_rank` | a raw directory of three request bodies and matching events whose parts are startup 50, file_reads 30, tool_output 15, assistant 4, user 1 (raw shares); then raw shares 40, 38.5, 15 with events ranking the first two swapped | `rank_check` `passed`, `settled_by_raw` `[]`; then `passed` with `settled_by_raw` `[["startup","file_reads"]]`; with events ranking `tool_output` first, `failed`, exit 5; raw shares 40, 37, 12, 11 with events ranking the fourth part third, `passed` with `settled_by_raw` `[["tool_output","assistant"]]` when those are ranks 3 and 4; raw shares 40 and 37.0 for ranks 1 and 2 (a difference of exactly 3.0) with the event ranking swapping them, `failed`; raw shares 40 and 37.1 (2.9) with the same swap, `passed`; the same 2.9 pair unswapped, `passed` with `settled_by_raw` `[]`; a title-generation request in the fixture changes neither split; a raw index row whose `request_id` matches no event, `raw_unmatched` 1 and splits unchanged; a first message holding a `Contents of <workdir>/CLAUDE.md (` block of 300 characters, with `system` and `tools` 600 characters and 100 other characters, `startup_split_raw` `{"system_and_tools":60.0,"repository_documents":30.0,"other":10.0}`; no such block, null |

## Deployment assumptions

1. **Claude Code local puts `vcs.repository.url.full` with the pinned value on each event's log record attributes.** Documented (Claude Code "Monitoring", "Standard attributes": on every metric datapoint and event; "Repository attributes": lowercased browser URL without `.git`, from the `origin` remote; v2.1.269 or later). The local origin is `https://github.com/collaborationwithothers/eventhubs-kafka-dotnet.git` (`git remote get-url origin`, 2026-12-11), and the installed version is 2.1.341 (`claude --version`, 2026-12-11). No offline test can show the live value; if it differs, every record is dropped and `dropped_foreign_records` shows it at the measured session's `status` check, which is that session's first step. Accepted by name in decision 7618689353 point 6.
2. **Claude Code sends `http/json` OTLP logs to the loopback endpoint from user settings `env`.** Documented (Claude Code "Monitoring", "Administrator configuration" and "Common configuration variables"); not shown on this machine. Accepted by name in decision 7618689353 point 6.
3. **Braintrust stores undotted log attributes at `metadata.<key>`, with integer values as numbers or decimal strings.** Documented for the location (Braintrust "OpenTelemetry attributes and events", "Log records"); the value form is not documented, so R5 accepts both. The cloud analyzer reads undotted keys from log rows the same way (`scripts/analyze-claude-cloud-usage.py` `read_rows`, lines 138 to 141), which is source, not proof. If storage differs, the analyzer reports `insufficient_evidence` or `field_check.status` `failed` (exit 5) and nothing unmasked is exposed. Accepted by name in decision 7618689353 point 6.
4. **A subagent's events carry `agent_id`, and with `OTEL_LOG_TOOL_DETAILS=1` its `api_request` events carry the real `agent.name` `plan-checker`.** Documented (Claude Code "Monitoring", "Standard attributes", v2.1.310 or later; "Cost counter", real names from v2.1.273). Installed 2.1.341. Shown only by A2. Accepted by name in decision 7618689353 point 6.
5. **File-mode raw bodies write `index.jsonl` with `session_id`, `query_source` and `request_file`.** Documented (Claude Code "Monitoring", "API response body event", v2.1.274 or later). Installed 2.1.341. Shown only by A3. Accepted by name in decision 7618689353 point 6.
6. **A subagent's events, and its raw index rows, carry the main session's `session.id`.** Not stated by Claude Code "Monitoring"; the analyzer selects by that ID, so A2 and A3 depend on it. The cloud route's close proof refuses any spooled record that carries `agent_id` (`.claude/hooks/factory-telemetry.py` line 1049, in `_spool_snapshot`), so no existing route shows it. If it fails, A2 shows no `plan-checker` entry and `raw_unmatched` rises; nothing unmasked leaves. Accepted by name in decision 7618689353 point 6.

None of these was taken on an open connection or under load; all are documentation reads, plus the local `git remote` and `claude --version` reads.

## Plan-check questions

- **(a) Effort that scales with an unknown number.** Read-back pages: capped at 100 pages of 20 rows; exhaustion `insufficient_evidence`, `record the gap and continue`. The measured session: capped at two attempts (`Deferred work`). Spool size: capped at 200 MiB; beyond it the collector refuses requests and `status` is `incomplete`. No other step scales.
- **(b) Stricter than the authorities.** The repository filter (L1) and the never-masked ID list are stricter than decision 7617694530 point 2, which masks content only; they keep other repositories' content off the network and keep IDs intact. The `--max-decode-depth 0` and `--ignore-gitleaks-allow` flags make masking predictable; the first one costs encoded-secret detection, stated as an accepted gap in C4 item 3.
- **(c) Dependencies outside `main` and the pull requests.** gitleaks 8.x on the operator's machine (installed: 8.30.1); Claude Code 2.1.310 or later for `agent_id` and 2.1.273 or later for real agent names (installed: 2.1.341); the Braintrust project and key (existing, used by the publisher). Deployment assumptions 1 to 6.
- **(d) Routes.** The required status check `.NET verification` in `.github/workflows/dotnet-verification.yml`: no step reads `.claude/hooks/` or the new scripts, and `scripts/docs-skip-gate.py` line 137 classifies the pull requests as not docs-only, so the full test job runs and is unaffected by Python and TOML files. `scripts/build-file-gate.py` checks project and package references only (`scripts/build-file-allowlist.txt` lines 1 to 4); none are added. The advisory `docs-advisory.yml` runs `npm run check:docs` on the runbook edits. `Lifecycle verification` (`.github/workflows/dotnet-verification.yml`) runs no new file type these pull requests add. The `Codex review gate` waits on Codex's review, a judgement, not a route. No later verifier, mutation checker or scenario workflow depends on these files.

## Acceptance commands

| Command | Evidence |
|---|---|
| `python3 -I -m unittest discover -s .claude/hooks/tests -p test_factory_telemetry_mask.py -v` | PR 1: every M test passes with gitleaks 8.30.1 |
| `python3 -I -m unittest discover -s .claude/hooks/tests -p test_factory_telemetry_local.py -v` | PR 2: every L test passes |
| `python3 -I -m unittest discover -s .claude/hooks/tests -p test_factory_telemetry.py -v` | PRs 2 and 3: the cloud hook tests still pass unchanged; they read the runbook |
| `python3 -I -m unittest discover -s scripts/tests -p test_analyze_claude_local_usage.py -v` | PR 3: every R test passes |
| `python3 -I -m unittest discover -s scripts/tests -p test_analyze_claude_cloud_usage.py -v` | PR 3: the cloud analyzer tests still pass unchanged |
| `python3 -c "import json;json.load(open('.claude/settings.json'))"` | PR 2: settings parse |
| `npm run check:docs` | PRs 2 and 3: no new warning in the runbook |
| `git grep -nE 'ghp_[A-Za-z0-9]{36}|AccountKey=[A-Za-z0-9+/]{86}==' -- .claude scripts docs` | every PR: no output |

## Deferred work

1. **Measured session and evidence file.**
   - Evidence: A1 to A5 need a live local session; no offline test can show Braintrust storage.
   - On the verdict path: no; this is factory measurement. Deferral is permitted because it is execution authorized only after pull request 3 merges.
   - Responsible: Hari sets up the machine under C4 item 4 and starts the session; the session itself is a `plan-pr` run on an issue Hari names, started from a terminal with `OTEL_LOG_RAW_API_BODIES=file:<private directory>`. Its first prompt is the text `plant --out` prints; its plan check spawns `plan-checker`. After close, the next local session on the same machine runs `drain`, then the analyzer with `--planted` and `--raw-dir`, writes the packet as A4 names, opens a pull request with only that file (committing this program output is authorized by decision 7617694530 point 5, against docs/agents/pull-requests.md rule 8), and posts the aggregate packet on #873.
   - Cap: two measured sessions. Exhaustion action: `record the gap and continue`, with the failed check, packet and reason posted on #873 for Hari.
   - Completion evidence: the merged evidence file with `planted_check` and `rank_check` `passed`, `field_check` `passed`, and a `plan-checker` agent entry.
   - Gate it blocks: closing #873, and resuming #826 under decision 7617694530 point 8.
2. **CI step for the new tests.** Optional. The existing telemetry tests are not in CI either (`.github/workflows/dotnet-verification.yml` runs no `.claude/hooks/tests` file), and the masking tests need a gitleaks binary on the runner. Not on the verdict path. Responsible: a later governance pull request if Hari wants it. Blocks nothing.

## Reading list

```reading-list
base 6a1c5b03a80a3f6240af03370a3a9a97a662784b
change .claude/hooks/factory-telemetry-mask.py
change .claude/hooks/factory-telemetry-gitleaks.toml
change .claude/hooks/tests/test_factory_telemetry_mask.py
change .claude/hooks/factory-telemetry-local.py
change .claude/hooks/tests/test_factory_telemetry_local.py
change .claude/settings.json
change docs/operations/factory-braintrust.md
change scripts/analyze-claude-local-usage.py
change scripts/tests/test_analyze_claude_local_usage.py
section .claude/settings.json lines 5-38
section docs/operations/factory-braintrust.md heading Routine factory use
section docs/operations/factory-braintrust.md heading Publish a closed local session
section .claude/hooks/factory-telemetry.py symbol Receiver
section .claude/hooks/factory-telemetry.py symbol forward
section .claude/hooks/factory-telemetry.py symbol accepted_otlp_response
section scripts/analyze-claude-cloud-usage.py symbol check_project
section scripts/analyze-claude-cloud-usage.py symbol next_cursor
section scripts/analyze-claude-cloud-usage.py symbol read_rows
section scripts/analyze-claude-cloud-usage.py lines 17-30
section scripts/publish-session-usage.py symbol connection
section scripts/docs-skip-gate.py lines 130-140
section scripts/build-file-allowlist.txt lines 1-4
section scripts/build-file-gate.py lines 1-30
section .github/workflows/docs-advisory.yml lines 1-23
section scripts/publish-session-usage.py symbol private_path
section .claude/hooks/tests/test_factory_telemetry.py lines 1460-1480
section .claude/hooks/tests/test_factory_telemetry.py lines 1970-1990
section scripts/tests/test_analyze_claude_cloud_usage.py lines 1-40
section .claude/hooks/factory-telemetry.py lines 1045-1060
section .github/CODEOWNERS lines 1-13
section .github/workflows/dotnet-verification.yml lines 296-335
section docs/agents/factory-planning.md heading Item lifecycle step 1: Plan and plan check
section AGENTS.md heading Hard safety rules
section docs/agents/factory.md lines 43-45
```

## Sources

- Claude Code "Monitoring", https://code.claude.com/docs/en/monitoring-usage, read 2026-12-11 with the fetch tool: "Administrator configuration" (repository settings ignored for OTel exporter variables); "Common configuration variables" (`OTEL_LOG_USER_PROMPTS`, `OTEL_LOG_ASSISTANT_RESPONSES`, `OTEL_LOG_TOOL_DETAILS`, `OTEL_LOG_RAW_API_BODIES` with `file:<dir>` untruncated bodies, content limit 60 KB); "Standard attributes" (`session.id`, `user.email`, `vcs.*` with `OTEL_METRICS_INCLUDE_REPOSITORY`, `agent_id` and `parent_agent_id` from v2.1.310); "Repository attributes"; "User prompt event", "Assistant response event", "Tool result event" (`tool_result_size_bytes`, `tool_input` bounded to about 4 K characters), "API request event", "API request body event", "API response body event" (`index.jsonl` fields); "Cost counter" (`agent.name` real names with `OTEL_LOG_TOOL_DETAILS=1` from v2.1.273). Confirmed in full for the parts used.
- Braintrust "OpenTelemetry attributes and events", https://docs.braintrust.dev/integrations/sdk-integrations/opentelemetry/attributes, read 2026-12-11: "Log records" (attributes to `metadata`, body to `output`, Claude Code prompts and responses to `input` and `output`). Confirmed.
- Braintrust OTLP endpoints, headers and EU host: research 7596853057 section 2, citing https://docs.braintrust.dev/integrations/sdk-integrations/opentelemetry/send-traces-and-logs; the cloud forwarder already posts there (`.claude/hooks/factory-telemetry.py` `forward`).
- gitleaks v8.30.1 README "Configuration" through Context7 (`/gitleaks/gitleaks`, version 8.30.1), read 2026-12-11: `[extend] useDefault = true`, `[[rules]]` with `id`, `regex`, `secretGroup`, `[[rules.allowlists]]`. `gitleaks stdin --help` on the installed 8.30.1: `--config` precedence, `--max-decode-depth` default 5, `--ignore-gitleaks-allow`, `--gitleaks-ignore-path`, `--report-path -`.
- Planning probes on 2026-12-11 with gitleaks 8.30.1 on synthetic fakes generated at run time, nothing sent anywhere: a fake `ghp_` token gave `RuleID` `github-pat` with `Secret` equal to the token; a well-formed fake JWT gave `jwt`; a fake connection string gave `generic-api-key` for the 88-character key; a labelled tenant GUID, a bare 88-character key and an `example.com` email gave no finding. Inferred from these: the five repository rules are needed, and the connection-string key token is `factory-azure-storage-key` by the ASCII rule of C1 (`f` sorts before `g`).

## Open questions for Hari

None. Decision 7618689353 answered all three open questions of Revision 2: the tie margin is 3 percentage points (point 5); deployment assumptions 1 to 6 are accepted by name (point 6); the start-up parts follow option (b) (point 7).

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope. In particular: a masking failure path that would send content, a change to the cloud hook, an added rule ID or token format, an analyzer key outside C5, or a different evidence path.

## Size estimate

Estimates, from the size of the comparable cloud files on the base commit, 2026-12-11; size is reported, not enforced.

| PR | Files | Changed lines (estimate) |
|---|---|---|
| 1 | 3 | 350 |
| 2 | 4 | 1,000 |
| 3 | 3 | 900 |
