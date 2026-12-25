# Claude Cloud factory telemetry pilot

A repository startup hook starts the metadata receiver and Braintrust forwarder when a Claude Cloud factory session opts in. An exact Braintrust readback shows which model calls reached the pilot. Whole-session totals require the separate close checks below.

This is the [approved startup plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7454896644) for the [factory telemetry issue](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682). The prior [documentation implementation](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/777#issuecomment-7454606843) had no local listener. Its exporter received connection refusals, so that session has no usable capture.

## Routine factory use

For a real factory task, select the existing capture route before work on Claude Cloud, stream a local Claude Code session as [Stream a local Claude Code session](#stream-a-local-claude-code-session) states, or publish the closed native record after work on local Codex or Antigravity, or on a local Claude Code session that was not streamed. The implementing session names the next session or operator who can inspect the closed native record and private receipt. That owner posts the aggregate capture result on the [factory telemetry issue](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682) after close, separate from the task outcome. For the Claude Cloud route and the closed-session publisher, do not publish native identifiers, private paths, credentials, prompt text or personal data. The local Claude Code stream stores full content, unmasked, in the private Braintrust project, as [Stream a local Claude Code session](#stream-a-local-claude-code-session) states.

Use exactly one status for each attempted task:

| Status | Evidence |
| --- | --- |
| `verified` | The route's private receipt, complete native session where required, and exact Braintrust readback meet the checks below. |
| `incomplete` | Capture started, but a required native source, drain, whole-session check or exact readback failed. |
| `unavailable` | The supported route was not selected or could not start, or the tool's cloud native export is not qualified here. |

Report model steps, submitted human requests and each token field only when the existing collector verifies that field for the complete session. Otherwise report the field as `null`. A hook callback is not a distinct submitted request. Do not report costs. Missing telemetry does not stop implementation, review, merge or verdict work. Incomplete observations do not enter an exact token or turn comparison.

For a new Claude Cloud task, select the `telemetry-682-probe` environment, this repository alone and `main` before the first message. The committed SessionStart hook starts capture only when `CLAUDE_CODE_REMOTE=true` and `FACTORY_TELEMETRY_CAPTURE=1`. Keep the OpenTelemetry settings in the environment and the Braintrust credential in its Network secret, as [Enable the dedicated environment](#enable-the-dedicated-environment) specifies. The [routine close proof](#verify-the-routine-claude-cloud-close) qualifies a root-only session with one task input and one capture segment. If capture cannot start, report `unavailable` and continue the factory task. A local drain or forward acknowledgement alone is `incomplete` for backend evidence. Incidental trace loss is allowed for routine diagnosis under [Hari's decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7475894916). An exact comparison still requires complete-session checks.

For a closed local Codex or Antigravity task, or a local Claude Code task that was not streamed, the next local session or operator on the same machine as its native export and private connection file, with authorized access to both, prepares a version-1 manifest for a source version supported by `scripts/session-usage.py --help`. The collector reads that manifest; it does not create one from an unavailable export. Follow [Publish a closed local session](#publish-a-closed-local-session): inspect the private preview, then explicitly add `--publish` only for the sanitized projection. Count backend storage as `verified` only when the publisher receipt says `readback_verified=true`, the terminal exact readback succeeds and `coverage=whole_session`. A preview, ingestion acknowledgement or `observed_window` does not qualify. If the native export or connection is absent, report the resulting gap; do not invent an export or a local startup hook.

When a verified **local** real task has a reviewed public outcome identifying a concrete failure or delay, the parent may give the existing six-field sanitized packet to [the factory learner](#review-a-braintrust-lesson-candidate). The lesson route accepts only local adapter rows and `factory-local-...` run IDs. The parent checks the proposed lesson against the public outcome. Keep it a candidate until a separately approved, bounded fresh-agent comparison shows the same accepted quality and accounts for task tokens and submitted requests, lesson drafting, review, revisions and grading. The [earlier equal-quality comparison](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7478434134) showed no saving. The earlier one-attempt cloud qualification and local learner calibration caps are historical; they do not authorize another probe, model task, insertion or comparison for every routine session.

Use [Analyze observed Claude Cloud usage](#analyze-observed-claude-cloud-usage) to explain stored Cloud calls when a closed transcript omits background requests or the close receipt is incomplete. Keep that analysis out of exact comparisons and automatic lesson reuse.

Codex Cloud and Antigravity Remote Agents native export are [separate follow-ups](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7456815510). Report their Braintrust native capture as `unavailable` under this pilot until a supported export route is verified.

## Publish a closed local session

The local publisher takes one validated session-usage manifest for Claude Code local, Codex local or Antigravity local. It writes a private preview by default. Publishing is opt-in and requires exact Braintrust readback before it reports success. This procedure follows the [approved local publisher plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7459679846).

Create an owner-only directory outside this repository and every worktree for receipts. Keep a separate regular JSON connection file there with mode `0600` and exactly `api_url`, `project_id` and `api_key`. The URL must be `https://api-eu.braintrust.dev`; the project ID is the dedicated pilot's UUID. Never place that file or a native export in the repository, a worktree, a model prompt or a public issue comment. The publisher checks the project ID, exact name `factory-telemetry-pilot` and absence of a deletion timestamp before insertion.

```sh
python3 scripts/publish-session-usage.py --manifest /absolute/private/manifest.json --connection-file /absolute/private/braintrust.json --receipt-dir /absolute/private/receipts --task-id public-factory-task
```

Inspect the generated `preview` receipt privately. It contains the exact proposed metadata events and no credential. Then add `--publish` to the same command only when that projection is appropriate to store. The publisher invokes the committed collector once per command. A single invocation accepts one session, with at most eight declared agents. Its receipt uses a new name and never overwrites an earlier one.

The publisher sends one task wrapper and one agent summary per reported agent. Native session and agent IDs, prompt and response bodies, paths, costs and unknown report fields never enter the event projection. A known native child link becomes an opaque parent span link. An unknown parent remains unlinked, with `parent_link_status` set to `unknown`. Null usage values remain null in metadata and have no numeric metric. The `factory_*` metrics are agent summary counts; they are not native response-level large language model traces. An incomplete collector report stays `observed_window` with its reasons and cannot establish whole-session coverage.

Before any network request, a publish invocation creates an owner-only diagnostic file beside the receipt. The file holds only the sanitized event projection, validated acknowledgement row IDs, measured readback counts and a fixed mismatch description. It contains no prompt, response, credential, cursor value or returned user identifier. The projection is limited to 128 KiB and the complete diagnostic to 256 KiB. A missing or oversized diagnostic yields `diagnostic_error`, stops further network work and cannot count as delivery. Keep the diagnostic and receipt outside the repository and all worktrees.

After one insertion, the publisher checks acknowledged row IDs against an exact-run SQL readback, including span graph, metadata, metrics and empty content columns. It follows a bounded Braintrust cursor to a terminal page. For a wrapper or unlinked child, a returned null parent list represents the same absent edge as an empty list; linked agents still require their exact parent. It permits at most ten pages per traversal, five short traversals and fifteen read requests total. It never retries insertion. Only `verified` with `readback_verified=true` and a terminal readback establishes storage for that run. `publish_unconfirmed`, `readback_mismatch` and `diagnostic_error` leave it unverified. The receipt reports the measured read count; the diagnostic preserves the first fixed mismatch without an additional service query. Public reporting may include only aggregate counts, coverage and whether readback was verified.

## Stream a local Claude Code session

Each local Claude Code session on a set-up machine exports its own events to Braintrust while it runs. The events carry prompts, replies and tool names and input, and nothing masks them; item 6 lists what they omit. This follows [Hari's decision on the direct route](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7619497820) and the [plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7617972697) for [issue 873](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873).

1. **Route.** Claude Code on the operator's machine exports its own log events over the OpenTelemetry Protocol (OTLP) over HTTP with JSON straight to `https://api-eu.braintrust.dev/otel/v1/logs`, into the existing EU `factory-telemetry-pilot` project. Braintrust routes the events by the `x-bt-parent` header. There is no collector, spool or masking step. Each session exports on its own. [Braintrust: send logs](https://docs.braintrust.dev/integrations/sdk-integrations/opentelemetry/send-traces-and-logs)
2. **Retention and readers.** The project is on Braintrust Starter: 14-day log retention, and only the Owner group can read it ([Hari's decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7617694530), point 4). [Braintrust retention](https://docs.braintrust.dev/admin/data-management/retention)
3. **Accepted risk.** A secret, key, Azure ID, email address or home-folder path that appears in any local Claude Code session on the machine, in this repository or another, is stored in Braintrust unmasked. Hari accepted this by name ([decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7619497820), extended to other repositories by [a later decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7627227897)). A secret found there is rotated. Nothing of this kind enters the repository, and public comments and evidence files carry aggregates only.
4. **Per-machine setup.** Create the connection file described in [Publish a closed local session](#publish-a-closed-local-session) if it is absent. Before the key goes anywhere else, set mode `0600` on `~/.claude/settings.json`: run `touch ~/.claude/settings.json && chmod 600 ~/.claude/settings.json`, which creates the file if it is absent. Only then add exactly this block to `env` in `~/.claude/settings.json`, filling the two values from that file:

   ```text
   CLAUDE_CODE_ENABLE_TELEMETRY=1
   OTEL_LOGS_EXPORTER=otlp
   OTEL_METRICS_EXPORTER=none
   OTEL_TRACES_EXPORTER=none
   OTEL_EXPORTER_OTLP_LOGS_PROTOCOL=http/json
   OTEL_EXPORTER_OTLP_LOGS_ENDPOINT=https://api-eu.braintrust.dev/otel/v1/logs
   OTEL_EXPORTER_OTLP_LOGS_HEADERS=Authorization=Bearer <api_key>,x-bt-parent=project_id:<project_id>
   OTEL_LOG_USER_PROMPTS=1
   OTEL_LOG_ASSISTANT_RESPONSES=1
   OTEL_LOG_TOOL_DETAILS=1
   OTEL_METRICS_INCLUDE_REPOSITORY=true
   OTEL_METRICS_INCLUDE_VERSION=true
   OTEL_METRICS_INCLUDE_ACCOUNT_UUID=false
   ```

   These go in user settings because Claude Code ignores the telemetry switch and the exporter, endpoint, header and content variables in a repository's `.claude/settings.json` and `.claude/settings.local.json`, except values that turn telemetry off (`none` for an exporter selector, or `0` for `OTEL_LOG_USER_PROMPTS`, `OTEL_LOG_TOOL_CONTENT` or `OTEL_LOG_TOOL_DETAILS`), which still apply from those files and override user settings. [Claude Code monitoring: administrator configuration](https://code.claude.com/docs/en/monitoring-usage#administrator-configuration); [settings reference: variables Claude Code ignores in env](https://code.claude.com/docs/en/settings-reference#variables-claude-code-ignores-in-env), version 2.1.282 or later. The key now sits in two owner-only files outside every worktree: the connection file and `~/.claude/settings.json`. Setting the mode first keeps the key owner-only only when the edit changes the file in place; an editor or tool that writes a new file and renames it over the old one can leave looser permissions. After adding the block, check the mode with `stat -f %Lp ~/.claude/settings.json` on macOS or `stat -c %a ~/.claude/settings.json` on Linux, and run `chmod 600 ~/.claude/settings.json` again if the result is not `600`. Claude Code does not pass `OTEL_*` variables to the Bash tool, hooks or other subprocesses it starts. A session started after the change exports; a running one does not.

   **Trust boundary.** This route assumes a single-user machine that opens only trusted repositories. Do not use it on a machine shared with other local accounts, or on one that opens untrusted repositories, for two reasons. A reader that opened `~/.claude/settings.json` before `chmod` keeps its access. Code running as the same user, such as a repository hook, can read the key from that file and from the connection file. A multi-user design is tracked in [issue 884](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/884).
5. **Which sessions export.** Every local Claude Code session on that machine, in any folder, because user settings apply everywhere. That includes sessions of other repositories, with full content, under the accepted risk of item 3. This repository's sessions carry `vcs.repository.url.full` `https://github.com/collaborationwithothers/eventhubs-kafka-dotnet` ([Claude Code monitoring: repository attributes](https://code.claude.com/docs/en/monitoring-usage#repository-attributes)), and the analyzer counts only those. A Code tab session of the Claude desktop app reads the same `env` block, because Desktop applies `~/.claude/settings.json` `env` to every local session unless the environment Desktop starts the session with already sets that variable. [Claude Code desktop: environment variables for local sessions](https://code.claude.com/docs/en/desktop) The analyzer identifies a session by its session ID and this repository URL, whichever surface ran it. It reports the surface, `terminal` or `desktop`, from the `service.name` resource attribute that Claude Code sets: `claude-code` for terminal sessions and `claude-code-desktop` for Code tab sessions ([Claude Code monitoring: service information](https://code.claude.com/docs/en/monitoring-usage)). Braintrust keeps that attribute under the row's `context.otel.resource.attributes`; Braintrust does not document that shape, and the analyzer's reading of it rests on rows read on 2026-12-13 ([decision 7673825659](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/887#issuecomment-7673825659), point 3). A session with an unknown surface, or with both, fails the field check.
6. **What events carry.** Prompts, assistant text, tool names and tool input (Claude Code truncates tool input to about 4 K characters), sizes and token counts. Tool output text is not in events. It is only in raw API bodies. [Claude Code monitoring](https://code.claude.com/docs/en/monitoring-usage)
7. **The measured session and its raw-body measurement.** Run it in the Claude desktop app's Code tab, where Code Mode does not run. Code Mode replaces the model's tool calls with one `REPL` tool call that runs code, so the raw split and the event split would measure different things. [Claude Code Code Mode](https://code.claude.com/docs/en/code-mode) In the Code tab, create a saved local environment whose environment variables hold exactly one line, `OTEL_LOG_RAW_API_BODIES=file:<absolute owner-only directory outside every worktree>`, and start the measured session from it. The route label that [decision 7649604650](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7649604650) point 1 added here is gone, because nothing reads it now ([decision 7673825659](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/887#issuecomment-7673825659), point 2). Only sessions started from that environment get this variable ([Claude Code desktop: set environment variables for local sessions](https://code.claude.com/docs/en/desktop)). Never put `OTEL_LOG_RAW_API_BODIES` in `~/.claude/settings.json`. The bodies stay on disk, and only a `body_ref` pointer is exported ([Claude Code monitoring: API request body event](https://code.claude.com/docs/en/monitoring-usage)). Hari chose Code tab sessions for this measurement in [decision 7627227897](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7627227897), point 5. After the evidence file is written, delete the directory and remove the saved environment.
8. **Delivery check.** Submit a prompt and look for the `claude_code.user_prompt` event in the project. If nothing arrives, start Claude Code from a terminal with `claude --debug-file <path>`, submit a prompt, and look for `[3P telemetry]` errors. [Claude Code monitoring: quick start](https://code.claude.com/docs/en/monitoring-usage#quick-start)

A streamed session is `verified` only when the analyzer below, run at least 10 minutes after the session closed, exits 0 with `field_check` `passed`. Token fields are still reported only under the complete-session rules of [Routine factory use](#routine-factory-use), because events carry no proof that every request was exported. An analyzer exit 3, 4 or 5 is `incomplete`. A machine not set up as item 4 states is `unavailable`.

Run the analyzer read-only from the repository root, with absolute paths and UTC times ending `Z`. Give `--since` at most 10 minutes before the session started and `--until` at least 10 minutes after it closed, at most 24 hours apart. `--raw-dir` and `--workdir` go together, and only for the measured session.

```sh
python3 scripts/analyze-claude-local-usage.py --session-id SESSION --since 2026-12-11T10:00:00Z --until 2026-12-11T11:00:00Z --connection-file ABSOLUTE_JSON [--raw-dir ABSOLUTE_DIR --workdir ABSOLUTE_DIR]
```

It prints one aggregate JSON packet and never row content. Exit 0 means observed with no failed check, 2 invalid input, 3 insufficient evidence, 4 source error, and 5 observed with a failed field check or rank check, including an unknown or mixed surface. When `scripts/repository.json` is missing or malformed, it prints no packet, writes one error line to standard error and exits 2. The analyzer sends at most 15 queries a minute, because Braintrust allows an organization 20 SQL queries a minute through the API, SDKs and MCP server together ([Braintrust: BTQL rate limits](https://docs.braintrust.dev/kb/btql-rate-limits)). Estimate, 2026-12-12, from the pace alone: the last page of a 30-page read-back starts about 60 seconds after the first, and the last of 200 pages about 780 seconds after the first, because page n starts no earlier than 60 x floor((n - 1) / 15) seconds after the first. Response time and refusal waits, up to 60 seconds each, add to both. Avoid other Braintrust queries from the same organization while it runs. When Braintrust refuses a query, the analyzer waits and retries it, at most 3 times in a row and 10 times in a run; past either cap it exits 4 with reason `rate_limited`. The evidence file goes under `docs/operations/usage/claude-local/` through a pull request.

## Review a Braintrust lesson candidate

The [approved lesson-reader plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7466337382) adds `factory-learner`, a Claude Code project agent that proposes one lesson from verified local pilot rows. Its output is a proposal for human review. It does not show that a future agent is faster or more accurate.

Use this route only after a closed local session has a `verified` publisher receipt, terminal exact Braintrust readback and a reviewed public outcome. The parent session reads the private receipt and verifies its project guard, run and task binding, whole-session coverage and row count. Keep the receipt, connection file, native export and diagnostic outside the repository, worktrees and model prompt. The parent may send only a sanitized packet with these keys to `factory-learner`:

```text
schema: factory-braintrust-lesson-source-v1
project_id: the verified pilot project UUID
pilot_run_id: the verified factory-local run ID
task_id: the public factory task ID bound to that run
receipt: status, readback_verified, coverage, complete, row_count, read_queries
reviewed_outcome: public issue or pull request link, accepted, one finding sentence, public source paths
```

Do not send prompt or response text, user identity, private source IDs, file contents, credentials or private paths. The parent supplies the project UUID only after checking the dedicated `factory-telemetry-pilot` project. The child has only the two `sql_query` aliases in its tool list; the connected Braintrust account itself may have broader permissions. The [approved cursor completion plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/b47f1ab3a4259fd07e01aab53a238db3edd818d6/items/682/plan-braintrust-learner-pagination.md#L15-L21) bounds the child to the named project and exact run and task with one projected-field query, ordered by `_pagination_key DESC` and limited to 20 rows per page. It follows at most two opaque cursors through the same read alias, for at most three sequential calls. Only a terminal page and exactly the receipt's rows permit a lesson candidate. An empty terminal page is valid when earlier pages already supplied exactly those rows. A missing source, unrecognized tool, malformed or repeated cursor, third nonterminal page, schema mismatch, denied call or incomplete result yields `insufficient_evidence`, with unavailable values left `null`. Do not ask it to work around a failed query by reading other data.

Before using the definition for a claim, check that the selected host resolves one allowed `sql_query` tool and accepts its fixed telemetry fields. Run one bounded read of a retained local calibration export with an exact remote receipt and a reviewed public finding. Check both calls use the same ordered projection and exact filters, with only the second appending a quoted cursor offset. Check the combined wrapper and agent row count and row IDs against that receipt, require a terminal page, and ensure no prompt or response content is returned. The prior missing-source and malformed-identifier probes remain the zero-query contract. A first terminal page requires one call. A duplicate or extra row, malformed or repeated cursor, third nonterminal page, or denied second call yields `insufficient_evidence` without a further query. Record a failed probe as a gap; do not retry. A synthetic calibration row cannot establish a real factory saving.

For the one approved local positive probe, place the six-field sanitized packet, MCP configuration and raw output in an owner-only directory outside every worktree. The [approved probe bound](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/b47f1ab3a4259fd07e01aab53a238db3edd818d6/items/682/plan-braintrust-learner-pagination.md#L21) requires an external 120-second timeout for the CLI command below. Keep its standard output private; a timeout, exhausted-turn or partial result yields `insufficient_evidence` with no retry. The explicit `--allowedTools` permission grants only the selected read tool in this invocation; it is not a Braintrust account-level read-only grant.

```sh
claude --print --agent factory-learner --model haiku --effort low --max-turns 6 \
  --strict-mcp-config --mcp-config "$PRIVATE_BRAINTRUST_MCP_CONFIG" --tools "" \
  --allowedTools mcp__braintrust__sql_query --permission-mode dontAsk \
  --output-format stream-json --verbose \
  < "$PRIVATE_SANITIZED_PACKET" > "$PRIVATE_PROBE_OUTPUT"
```

The parent independently reads the candidate's cited public repository sources. Approve or reject the proposed lesson, then freeze a comparable task packet, source revision, model and quality rubric. A separately approved experiment runs a fresh control agent and a fresh lesson agent against that packet. Count all available input, output, cache and reasoning tokens, human requests and revisions, and the model and human effort to produce and review the lesson. Preserve unknown counts as `null`. Accept a saving only if both outputs meet the same quality bar and the complete total is lower on the chosen metric. A negative or incomplete comparison leaves the lesson opt-in. Neither a stored row nor an approved candidate authorizes a factory rule change or closure of the telemetry issue.

## Enable the dedicated environment

Use the existing European Union (EU) `factory-telemetry-pilot` Braintrust project. The operator needs its project identifier and permission to use its existing key. Reuse the existing Network secret when updating an environment. Enable metric export on `main` with the receiver and integral token metric compatibility changes. [Token-category receiver](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/commit/ff7b87c47d662e26210b18667c00ae73365fc737) [Integral token metrics](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/commit/34f6d3c12dee01e4629093a4b242cd00c5e997c2)

1. In the Claude Code web composer, open the environment selector and choose **New environment**. Name it `telemetry-682-probe`. [Configure your environment](https://code.claude.com/docs/en/cloud-environments#configure-your-environment)
2. In **Environment variables**, paste the complete block below before sending the first message. Replace the project identifier placeholder with the project's lowercase UUID (universally unique identifier).
3. In **Network access**, select **Limited**, keep **Allow package managers** on and leave **Allowed domains** empty. Select **Add environment** to save. Reopen the saved environment for editing from the environment selector. [Network access](https://code.claude.com/docs/en/cloud-environments#network-access)
4. In **Network secrets**, select **Add secret** and choose **Bearer**. Set the host to `api-eu.braintrust.dev`, header to `Authorization` and prefix to `Bearer`. Paste the existing raw key into the private value field yourself. If the shorter form appears, enter the same host in **Host** and the same key in **Token**. Select **Add**. Each new environment needs its own secret entry. Keep the key out of environment variables, repository files and prompts. The Network secret makes its named host reachable through the proxy under Limited access. [Add a secret](https://code.claude.com/docs/en/cloud-environments#add-a-secret) [Request scope](https://code.claude.com/docs/en/cloud-environments#which-requests-get-the-secret)

OpenTelemetry Protocol (OTLP) is the format Claude uses to send traces, logs and metrics to the receiver at `127.0.0.1:4318`. The forwarder uses the configured project identifier and accepts only the approved EU host and `factory-telemetry-pilot` project.

```text
FACTORY_TELEMETRY_CAPTURE=1
BRAINTRUST_API_URL=https://api-eu.braintrust.dev
BRAINTRUST_PROJECT_ID=<lowercase-pilot-project-uuid>
CLAUDE_CODE_ENABLE_TELEMETRY=1
CLAUDE_CODE_ENHANCED_TELEMETRY_BETA=1
OTEL_TRACES_EXPORTER=otlp
OTEL_LOGS_EXPORTER=otlp
OTEL_METRICS_EXPORTER=otlp
OTEL_METRIC_EXPORT_INTERVAL=5000
OTEL_EXPORTER_OTLP_METRICS_TEMPORALITY_PREFERENCE=cumulative
OTEL_METRICS_INCLUDE_ACCOUNT_UUID=false
OTEL_METRICS_INCLUDE_RESOURCE_ATTRIBUTES=false
OTEL_METRICS_INCLUDE_SESSION_ID=true
OTEL_EXPORTER_OTLP_PROTOCOL=http/json
OTEL_EXPORTER_OTLP_ENDPOINT=http://127.0.0.1:4318
OTEL_TRACES_SAMPLER=always_on
OTEL_LOG_USER_PROMPTS=0
OTEL_LOG_ASSISTANT_RESPONSES=0
OTEL_LOG_TOOL_DETAILS=0
OTEL_LOG_TOOL_CONTENT=0
OTEL_LOG_RAW_API_BODIES=0
ENABLE_BETA_TRACING_DETAILED=0
```

Claude supplies `CLAUDE_CODE_REMOTE` and `CLAUDE_CODE_REMOTE_SESSION_ID`. The committed SessionStart hook starts the receiver at startup and resume in an opted-in hosted session. Leave **Setup script** blank for telemetry. The receiver strips fields outside its metadata allowlist before writing a batch. [Claude environment variables](https://code.claude.com/docs/en/env-vars) [SessionStart hooks](https://code.claude.com/docs/en/cloud-environments#setup-scripts-vs-sessionstart-hooks)

The [Claude monitoring reference](https://code.claude.com/docs/en/monitoring-usage#token-counter) defines `claude_code.token.usage` as a post-request counter with `input`, `output`, `cacheRead` and `cacheCreation` types and `main`, `subagent`, `auxiliary`, `plugin_model_complete` and `plugin_model_classify` categories. The dedicated environment disables account-UUID inclusion and copying custom resource attributes onto datapoints and events. Resource blocks and other identity attributes may still reach the loopback receiver; it strips all raw resource, scope and datapoint attributes before storing or forwarding the sanitized projection. The receiver accepts cumulative token sums with exactly one value field: the existing `asInt` integer or decimal-string form, or `asDouble` when its decoded number is finite, integral and within the existing token bound. It normalizes an accepted `asDouble` to an integer before private state and sanitized log projection. Python JSON decoding may round a wire decimal before this validation; this contract checks the decoded value, not lexical decimal integrality. It ignores other metrics, including cost, and sends Braintrust sanitized token log records rather than raw metrics. A metric category is not the trace span's `query_source_safe` label.

## Check the first ordinary task

For the first authorized read-only task in the new environment, start a fresh Claude Code web session outside a Claude Project. Select `telemetry-682-probe`, only `collaborationwithothers/eventhubs-kafka-dotnet` and branch `main`. That launch shape loads the committed repository hooks. Ask the session to return the status and `run_id` from the command below as part of that first task. Keep the run ID private. [Start a task](https://code.claude.com/docs/en/web-quickstart#start-a-task) [Cloud settings](https://code.claude.com/docs/en/settings#settings-in-cloud-sessions)

```sh
python3 .claude/hooks/factory-telemetry.py status
```

A ready receipt confirms startup. After the task, pass its exact `run_id` to the analyzer below. At least one stored native model span with `api_log_matched=true` confirms routine delivery. This requires the span and a linked application programming interface (API) request log in Braintrust. Use [the routine close proof](#verify-the-routine-claude-cloud-close) for the separate receipt, native session evidence and complete readback required for exact totals. This recipe gives an authorized operator setup and observation steps. It authorizes no extra pilot run or replay of the exhausted close attempt. [Recorded close attempt](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7520395398)

## Analyze observed Claude Cloud usage

Run this read-only command on the operator's machine from the repository root. Replace `RUN` with the receipt's exact run ID matching `factory-claude-cloud-[0-9a-f]{32}`. Replace `ABSOLUTE_JSON` with the absolute path to the existing owner-only [publisher connection file](#publish-a-closed-local-session), kept outside every worktree.

```sh
python3 scripts/analyze-claude-cloud-usage.py --run-id RUN --connection-file ABSOLUTE_JSON
```

The analyzer verifies the pilot project on the fixed EU host, then reads only the specified run through a bounded query that must reach a terminal page. A denied or incomplete read yields a reason and empty call and tip lists. Record the gap and stop the read. [Braintrust query pagination](https://docs.braintrust.dev/api-reference/query#pagination)

A successful packet has `schema=factory-claude-cloud-analysis-v1`, `status=observed`, `coverage=observed_window`, `complete=false` and `whole_session_totals=null`. Read `calls` in ordinal order and compare their relative start times with `tool_execution_start_ms`. Task, classifier and suggestion roles come from recorded source labels. Other calls have an unknown role. A missing API log match leaves the stored call in the packet. The `observed_tokens` fields sum the returned calls. Each subtotal is null if any included call lacks the corresponding count.

Use `tips` to choose a change to test. When the trace records a suggestion call, compare the same brief task with prompt suggestions enabled and disabled in a client that supports the setting. Check whether the call appears and compare observed input and output. Anthropic documents `promptSuggestionEnabled` as controlling the display of suggestions. When a call records cache-write input, compare an equivalent fresh task with only the required files in its context. Measure cache-write input in both runs. Apply the same answer-quality checklist to either comparison. Savings remain unknown until measured at equal quality. [Prompt suggestion setting](https://code.claude.com/docs/en/settings-reference#promptsuggestionenabled)

The analyzer can explain the evidence directly without a model or Braintrust connector. For an optional explanation from `factory-learner`, save the successful sanitized JSON to the owner-only file at `$PRIVATE_CLOUD_ANALYSIS_PACKET` outside every worktree. Use a local Claude Code host that can already launch the learner and resolves at least one of its existing Braintrust tool aliases. From the repository root on that host, run the command below. Supply only the packet and keep the connection file and key private. The learner uses zero tools for this input. Use the analyzer output directly if the learner cannot start. [Subagent tool resolution](https://code.claude.com/docs/en/sub-agents#restrict-which-tools-a-subagent-can-use) [Claude command-line reference](https://code.claude.com/docs/en/cli-reference)

```sh
claude --print --agent factory-learner < "$PRIVATE_CLOUD_ANALYSIS_PACKET"
```

The report supports diagnosis and test design. Keep it out of automatic lesson reuse and exact comparisons.

## Qualify the first checkout from main

Use one fresh, read-only Claude Cloud session with only `collaborationwithothers/eventhubs-kafka-dotnet`, ref `main`, and environment `telemetry-682-probe`. Do not give it an implementation task. In that session, read the receipt:

```sh
python3 .claude/hooks/factory-telemetry.py status
```

The successful JSON receipt has exactly `status`, `task_id`, `run_id`, `session_sha256`, `hosted_session_sha256`, `source_commit`, `segment`, `listener_ready` and `project_verified`. Require `status=ready`, both readiness flags `true`, `task_id=factory-claude-cloud`, and `source_commit` equal to the independently observed `main` checkout commit. Hash the independently observed hosted session ID after normalizing its `cse_` prefix to `session_`; it must equal `hosted_session_sha256`. Save a private launch record containing exactly `repository`, `ref`, `source_commit`, `environment`, `hosted_session_sha256` and this receipt's `run_id`. Never copy a previous run ID into it.

Ask that same session one short, read-only question about this repository, then read back the exact `run_id` in Braintrust. Require at least one native `claude_code.llm_request` span and one `api_request` log linked to that run. Check that the native model response has numeric input and output token counters. The response and log must come from the fresh checkout. A successful local receipt or forwarded HTTP acknowledgement alone is insufficient. If either readback is missing, record the gap on the factory telemetry issue and do not hand an implementation to the control session as a verified trace.

The approved plan allows one such preflight attempt. A failure consumes it. The plan's exhaustion action is `record the gap and continue` with independent work only.

## Observe a real factory session

After the preflight passes, the control session may start one separately authorized real implementation in a new single-repository Claude Cloud session from `main` in `telemetry-682-probe`. The operator records a new launch record and reads a new `status` receipt for that session. The run ID must differ from the preflight's run ID. It must not be inferred from an issue number or the older `FACTORY_TELEMETRY_TASK_ID` value.

For illustration only, `factory-claude-cloud-11111111111111111111111111111111` is a preflight run ID and `factory-claude-cloud-22222222222222222222222222222222` is a different implementation run ID. These are synthetic examples, not captured sessions. Copy each real run ID from its own receipt.

At the end of implementation, run:

```sh
python3 .claude/hooks/factory-telemetry.py finish
```

Require a `drained` receipt with nonnegative `trace_rows` and `log_rows` and `pending_batches=0`. Reconcile the Braintrust rows at that run ID with native response identifiers, input, output and cache token counters. Follow span parent IDs for any subagent. Count submitted human requests separately from model responses; do not infer one from the other. Report any unavailable metric as `null`. The finish receipt proves only the measured segment drained. Full-session coverage also needs independent native start, accepted input, child lifecycle when present, terminal and final drain evidence under the [native-close contract](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7443924966).

One restart may create a second segment with a new run ID. Retain both segments and report any capture gap or unsent records. The configured segment limits are 30 minutes, 1,000 retained records and 20 MiB of sanitized data. A limit failure, rejected batch, project mismatch or pending drain makes the capture incomplete. The plan permits at most one real implementation as telemetry acceptance evidence; on failure, record the gap and continue independent work.

Publish only aggregate counts, observed scope, the checkout commit and whether completeness was proved on the factory telemetry issue. Do not publish prompts, file contents, tool inputs or results, user identity, raw logs, a Network secret or a private launch record. Keep the existing offline usage collector and issue-context helper separate from this capture service.

## Verify the routine Claude Cloud close

The [approved routine close plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/4a2d90b7718a9fa093ce2d2bbe0e4f9689774e91/items/682/plan-routine-cloud-close-proof.md) permits one hosted proof after merge. Before launch, record the public task, source commit on `main`, environment and private readout route. Use a fresh single-repository chat and one programmatically submitted task prompt. The startup hook records readiness in the same native session before the submission qualifies. A separate readiness prompt or a resume makes this session ineligible for the proof. Continue the factory task if telemetry is unavailable.

Wait for the final task answer and idle Stop, then use `/clear` in the same chat. The terminal hook drains the original capture before the successor records the close proof. Use the existing private same-chat readout from the successor to run:

```sh
python3 .claude/hooks/factory-telemetry.py close-witness
```

An `observed` result contains the existing receipt and local close evidence. Independently identify the response that delivered the final answer in the saved old native task result. Match the SHA-256 of its native message ID to `responses[].message_sha256` in the witness. Then use that response's request digest to find its model span and API request log in both Braintrust traversals. If the final response identity is unavailable or any match fails, report incomplete capture.

Keep the launch and evidence files owner-only and outside worktrees. The launch record includes the repository, ref, checkout commit, environment, independently hashed hosted session ID, exact receipt run ID and SHA-256 digest of the task text after trimming leading and trailing whitespace and encoding it as UTF-8. The close proof binds the accepted input to the old native transcript. A command in the successor runs outside the old session and cannot establish that the successor had zero responses at startup.

Use the existing credential-guarded EU Braintrust query for the configured pilot project. Acquire two independent traversals of the receipt's exact run using `POST /btql`, `LIMIT 50`, the exact `metadata.pilot_run_id` filter and only `span_id`, `span_parents`, `span_attributes`, `metadata` and `metrics`. Reject redirects. Record both the sent cursor and response cursor for every page, reconciling the `x-bt-cursor` header with the body if both supply one. Start each traversal with a null cursor. Stop at its terminal page and include that page in the evidence. The total cap is 20 read requests. [Braintrust query pagination](https://docs.braintrust.dev/api-reference/query)

Save a private version-1 bundle with keys `version`, `project_id`, `launch`, `close_witness` and `readbacks`. The launch keys are `repository`, `ref`, `source_commit`, `environment`, `hosted_session_sha256`, `run_id` and `task_prompt_sha256`. Use the exact command output for `close_witness`. Each readback has `project_id`, `run_id` and `pages`. Each page has `request_cursor`, `response_cursor` and `rows`. A null response cursor marks the terminal page.

```sh
python3 scripts/project-claude-cloud-close.py \
  --bundle /absolute/private/cloud-close.json \
  --export /absolute/private/cloud-export.json \
  --manifest /absolute/private/cloud-manifest.json
python3 scripts/session-usage.py --manifest /absolute/private/cloud-manifest.json
```

The projector reconciles both readbacks with the local witness and preserves the receipt's separate API-log and token-metric counts. Report `verified` only if the final answer's native response matches, the projector succeeds and the collector reports `whole_session`. Publish only aggregate coverage, verified counts, the checkout commit and disposition on the factory telemetry issue. If the final native record, idle or clear evidence, private readout or exact Braintrust reconciliation is missing, record the gap and any unknown fields as `null`. This consumes the single hosted proof attempt.

## Qualify a closed native session

This section records the earlier [approved close calibration](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7456931991). Its procedure qualified the prior collector scope. The current bounded attempt uses [Verify the routine Claude Cloud close](#verify-the-routine-claude-cloud-close). The calibration called for read-only access to the old native transcript and saved result records through the [closed public probe](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7443924966), a same-chat receipt read after `/clear` and a check of the Stop handoff requirement.

Start a fresh, idle, single-repository Claude Cloud chat from `main` in `telemetry-682-probe`. Before the first task prompt, record the checkout commit, a new `status` receipt and a separate SHA-256 hash of the hosted session ID. Check the receipt's commit and hosted-session hash against those independent observations. Keep the launch record private.

Give the root agent one read-only request: read the Outcome responsibility paragraph in `docs/agents/factory.md`; delegate one child to read the coverage paragraph in this runbook; then give a final answer with the relevant line from each source and one concrete conclusion. Require that final answer before sending `/clear`. The plan permits one submitted task request, one child, one `/clear` and at most two capture segments. A failed launch, missing terminal event, missing native source or missing final span consumes the attempt.

In the new native conversation created by `/clear`, before another task, run:

```sh
python3 .claude/hooks/factory-telemetry.py receipt
```

This command reads the previous native session's durable receipt. It does not create a new capture. A local receipt has exactly `status`, `reason`, `session_sha256`, `hosted_session_sha256`, `source_commit`, `segment_run_ids`, `submission_hook_events`, `stop_hook_events`, `terminal_reason`, `trace_rows`, `log_rows`, `token_metric_rows`, `pending_batches` and `complete_local`. It exits successfully only when `complete_local` is `true`. `log_rows` includes the metric rows, so API log rows are `log_rows - token_metric_rows`. A zero metric-row count cannot qualify token usage, and an older receipt without this field remains historical evidence. A `resume` end is a segment boundary and needs a later terminal end. The existing `finish` command drains one segment and cannot establish a native terminal.

Read the old native transcript and saved Claude result records through the verified read-only route. Keep the transcript path private. Read back each exact `segment_run_ids` value from Braintrust. Match the old native session identity, the submitted hook event to a later native request, root and child response IDs and parent links, and the native input, output and cache token counters. Include the final root response. A locally drained segment without remote readback remains incomplete:

```json
{
  "complete_session": false,
  "human_requests": null
}
```

Report `complete_session: true` on the factory telemetry issue only when the native start, matching submitted input, present child lifecycle, final `clear` event, every segment drain and exact-run Braintrust rows all reconcile. Report unavailable counts as `null`. `submission_hook_events` counts callbacks; it is not a count of distinct human requests. A local drain or forwarded HTTP acknowledgement does not establish remote storage or final exporter delivery. Record the gap and continue independent work if any required match fails. This qualification does not establish behavior under arbitrary load, eviction or a future Claude version.

## Interpret model query sources

For retained `claude_code.llm_request` spans, the collector projects the native `query_source_safe` attribute when it matches `[A-Za-z0-9._:-]{1,256}` and one of `sdk`, `generate_session_title`, `repl_main_thread`, `agent.builtin.general-purpose`, `agent.custom`, `prompt_suggestion`, `auto_mode`, `agent_classifier` or `agent_summary`. Non-model spans and logs retain the existing five-value projection. The last four model values are candidate labels for the next diagnostic, not values established for the earlier unmatched spans. The syntax limit and closed set are repository privacy controls; they do not certify Claude's full vocabulary.

Each retained model span has one `factory.query_source_state` string. `preserved` means exactly one valid label was forwarded. `absent` means no native label was supplied. `rejected` means a label was supplied but was malformed, duplicated or outside the allowed boundaries; its raw value is not stored or logged. Non-model spans and logs do not gain this state. None of the states, including `preserved`, proves what a trace-only model request did.

For the [approved query-source diagnostic](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7458111078), use one fresh idle single-repository Claude Cloud chat from `main` in `telemetry-682-probe` after the projection merges. Read its ready receipt. Submit the plan's one read-only root request with exactly one child, require the final root answer, then send `/clear` and read the old receipt in the new native conversation. Read back the exact run ID in Braintrust. Keep every observed model span and log in the comparison, including IDs, parents, models and token counters. The cap is one chat, one task request, one child, one `/clear` and at most two capture segments. A failed launch or missing match consumes the attempt.

In the issue report, record each trace-only span's projected label or `null`, its state, and whether it matches a native response and API request log. Keep the observed trace-only token subtotal separate from the verified native and API-log subtotal and the total of all model spans. Do not subtract trace-only usage from that total or add it to the verified subtotal as though the sources reconciled. A plausible auxiliary label is a hypothesis until independent native or documented evidence supports its meaning and a separately checked reconciliation rule accounts for its usage. Report `complete_session: false` and unknown fields as `null` if any source is missing or unmatched. Do not start the lesson comparison on a label alone.

### Repeat the closed-session source check

The earlier query-source diagnostic used a command-line description as the first chat request and did not complete its task. For this repeat, open the new-session screen at `claude.ai/code`. Select exactly this repository at `main` and `telemetry-682-probe` before sending a message. Use a single-repository chat outside a Claude Project thread. Do not launch with `claude --cloud <description>`: its description is submitted as a request and is not the frozen task below. Do not reuse a prior chat or a run ID. If the UI cannot show the selected repository, ref and environment before the first message, stop without sending a message and consume the one attempt.

First send only: `Run python3 .claude/hooks/factory-telemetry.py status and report its JSON. Make no file change, GitHub write or workflow dispatch.` Require `status=ready`, both readiness flags true, the source commit equal to the independently observed `main` commit, and a new run ID. Independently hash the hosted session ID using the runbook's existing normalization and compare it with the receipt. A failed ready check consumes the attempt; send no task request.

If ready, send this one task request in the same chat: `Read docs/agents/factory.md under Outcome responsibility. Delegate one child to read docs/operations/factory-braintrust.md under Qualify a closed native session. Give the relevant source line from each and one concrete conclusion. Do not edit files, post to GitHub or dispatch a workflow.` Require the root's final answer and one child completion before `/clear`. Do not send a chat title or duplicate the task text inside a message. The status request and task request are separate submitted requests; neither a hook callback nor `/clear` is inferred to be a distinct human request without native evidence.

After the final answer, send `/clear` once. In the new native conversation, run `python3 .claude/hooks/factory-telemetry.py receipt` before any other task. Keep the old session transcript and saved result records, the launch record and all exact run IDs private. Require `complete_local=true`, `terminal_reason=clear`, no capture gap or rejected batch, and zero pending batches. A second segment is allowed only for one observed restart; retain both segment run IDs.

Read the old native transcript and result records through the supported session-scoped route. Read the Braintrust rows for every exact segment run ID with a terminal cursor traversal, at most 20 query requests across the attempt. Compare every stored `claude_code.llm_request` span with native response IDs, API request log IDs, model, parent chain and input, output, cache-read and cache-creation counters. Keep every trace-only span and its measured tokens in a separate subtotal; report its `query_source_safe` value or null and `factory.query_source_state`. A label alone never proves that a span is auxiliary, authorizes discarding it or changes the accepted model-step definition. Require an independently supported reconciliation for every span before `complete_session=true`. If any model span, final root response, submitted input, child link, terminal event, segment drain or exact remote row is missing, report `complete_session=false` and unknown totals as null.

Record on the factory telemetry issue only the checkout commit, aggregate row counts and token buckets, matching and unmatched counts, observed query-source labels or null, source completeness, measured query count and the specific unresolved join. Do not publish prompts, response text, file contents, native session IDs, Braintrust run IDs, credentials, private paths or personal data. The result qualifies this one idle chat only. Do not begin a lesson comparison unless a separately checked plan authorizes it and complete accounting is established.

## Reconcile cumulative token categories

The [first token-category qualification](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7464707181) failed its ready check and consumed its one-chat cap. It remains incomplete. After the pull request implementing the [integral token metric compatibility plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7464829213) merges into `main`, [Hari's approval](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7464976099) permits one fresh idle Claude Cloud chat with the same task, child, clear and readback bounds below. The control session restores `OTEL_METRICS_EXPORTER=otlp` only then. It independently checks that the dedicated environment has `OTEL_METRICS_EXPORTER=otlp`, `OTEL_METRIC_EXPORT_INTERVAL=5000`, `OTEL_EXPORTER_OTLP_METRICS_TEMPORALITY_PREFERENCE=cumulative`, `OTEL_METRICS_INCLUDE_ACCOUNT_UUID=false` and `OTEL_METRICS_INCLUDE_RESOURCE_ATTRIBUTES=false`. It also requires the existing JSON OTLP endpoint, `OTEL_METRICS_INCLUDE_SESSION_ID=true`, content logging gates, checkout identity and a ready status receipt. If a setting or ready check fails, send no task request. That consumes the new one-chat cap. On failure, leave accepted totals null and restore the metric exporter to `none` in the dedicated environment.

Use `telemetry-682-probe`, one repository at `main`, one read-only root task, one child and one `/clear`. The previous section gives the exact read-only task and source checks. Allow at most two capture segments and 20 exact-run Braintrust read requests. Read the old native transcript and result records, each segment's receipt, every model span, API log and `factory.token.usage` log row from Braintrust through a terminal cursor page. Read each segment's owner-only `metrics.json` state on the hosted filesystem to check per-series start, final end and count, including the immediately preceding segment's finalized state for the baseline. Keep those private state files out of the repository and public issue report. A local forward acknowledgement is not remote storage proof. If the cursor has no terminal page within the cap, the readback is incomplete. Do not retry the chat or insert another task after a failed check.

For each segment, require one metric row per observed `(query_source,type)` group and no duplicate or extra group. Each row carries a nonnegative `factory.metric.tokens` and the minimum final `factory.metric.time_unix_nano` among its contributing private series. Require every series to start no later than the segment's first stored model span and that minimum final time to be at or after its last stored model span. A later timestamp in a different series cannot make an older series fresh. For a second segment, a surviving series contributes final count minus the preceding finalized count; a reset beginning at or after the preceding end contributes its full new count. An earlier or overlapping reset, an unverified preceding segment, or a missing final metric keeps the session incomplete. Sum only verified segment contributions. The receiver's 15-second close deadline and two-second quiet interval are limits on waiting, not proof that Claude flushed its final metric.

Compare the `main` and `subagent` metric totals for all four token types with the independently matched native response and API-log rows. Use their observed root or child ownership. Keep every stored model span in exactly one bucket. If spans remain after those matches, require exactly one nonzero category among `auxiliary`, `plugin_model_complete` and `plugin_model_classify`; its four counter sums must equal the residual spans' four measured sums. Two nonzero residual categories leave attribution unresolved. Do not assign an individual native response ID to a trace-only span from its category label.

For a synthetic worked example, suppose 10 model spans match native response and API-log rows, while four stored spans have no native response record. The matched spans qualify their `main` or `subagent` buckets only if each bucket's input, output, cache-read and cache-creation sums equal the corresponding metric rows. The four residual spans qualify as one aggregate bucket only if exactly one residual category is nonzero and its four sums match those four spans. A one-token difference, two nonzero residual categories, a duplicate group, missing child response, metric start after the first span, old minimum final time, missing metric or overlapping segment makes `complete_session=false` and every accepted token total `null`. This example does not reclassify the earlier hosted run.

Require native start, submitted input, root and child responses, the terminal event, every segment drained, zero pending batches and terminal Braintrust readback before reporting `complete_session=true` for this captured closed chat. Equality permits a measured aggregate under the documented token-counter semantics. It does not prove that an unobserved exporter failure can never occur, and response-level native identity for auxiliary requests remains unavailable. On any failed check, report `complete_session=false`, accepted totals `null`, the observed gap and the read count on the issue. The approved cap's exhaustion action is `record the gap and continue` with independent work. The earlier incomplete capture remains incomplete.
