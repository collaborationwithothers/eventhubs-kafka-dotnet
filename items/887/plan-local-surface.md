# local-surface contract-grade plan (issue 887)

The local Claude Code analyzer counts a session only when its events carry `factory_route = claude-code-local`, which Claude desktop Code tab sessions never get from user settings. This plan makes the analyzer count a session by its session ID and this repository's URL alone, and report which surface it ran on (`terminal` or `desktop`) from the `service.name` that Claude Code documents for each surface. A session whose events carry an unknown surface, or both surfaces, fails the field check instead of being mixed silently.

Revision: 2. Base commit: `a7b7741576eda5dc40ef992b3c50db3b6323481f` (`main`). One pull request, no split.

## Changes in revision 2

From [plan check 7649804100](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/887#issuecomment-7649804100):
- Blocking 1: new contract C10 and requirement R11 with a test row: a row that is not an object, or has non-object `metadata`, is skipped, not `invalid_rows`. This changes an existing check, so the revision needs a new check.
- Blocking 2: D1 states the connection (already open, not fresh) and load (idle); adds a second read of the saved-environment rows.
- Blocking 3: R9 in WHEN/THEN form.
- P2-a, P2-b and P2-c applied as the check states them (R9 placement, missing `context` key subtest, `process.owner` privacy marker).
- Non-blocking: `docs/agents/pull-requests.md` and the hook test added to the reading list; routes list the other required checks and the hook test (acceptance command 4); decision 7649604650 point 2 quoted in full.

## Goal and authority

- Authority: the body of [issue 887](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/887) (author `haripraghash-bot`, `MEMBER`; body unchanged since 2026-12-12T10:02:38Z, the issue's `updated_at` later moved only with new comments). The issue holds only this plan's pointer comment and its plan check, and no decision or approval (`scripts/decision-log.py --issue 887`, exit 0, "No decision or approval comments").
- No item plan or parent plan exists; the issue body's "Proposed scope" items 1 to 4 are the scope, and the issue asks this plan to decide whether `factory_route` stays as an optional filter or is dropped.
- Cited, not adopted on this issue: [decision 7649604650 on issue 873](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7649604650). Its point 2 reads: "The runbook is corrected to match point 1, and to state that item 4's `OTEL_RESOURCE_ATTRIBUTES` line does not reach Code tab sessions, in the pull request that resolves #887, or in the evidence pull request for the measured session if that comes first." Its point 1 adds a `factory_route` line to the measured session's saved environment. With this plan that line has no reader. Open question 1 asks Hari which applies.
- Goal: every local Claude Code session of this repository, terminal or Code tab, is counted by the analyzer, and the packet states its surface.

Decision taken by this plan (the issue delegates it): `factory_route` is dropped. It is neither a server-side filter nor a client-side filter. Reasons: Code tab sessions cannot carry it from user settings (issue body, "What was observed"); terminal sessions are identified by `service.name` anyway; keeping it optional would leave two counting rules for one packet.

## Scope

Files allowed to change:

1. `scripts/analyze-claude-local-usage.py`
2. `scripts/tests/test_analyze_claude_local_usage.py`
3. `docs/operations/factory-braintrust.md`, section "Stream a local Claude Code session" only.

Paths that must not change: everything else, in particular `scripts/analyze-claude-cloud-usage.py` (loaded by the analyzer through `runpy`), `.github/workflows/`, `.claude/`, `results/`, `scenarios/`, and every other section of `docs/operations/factory-braintrust.md`.

## External contracts

C1. **Packet schema.** `schema` becomes `factory-claude-local-usage-v2`. The packet keys are the 14 keys of v1 plus `surface`: `schema`, `status`, `reason`, `recorded_on`, `claude_code_version`, `session_sha256`, `calls`, `tokens`, `agents`, `split_events`, `split_raw`, `startup_split_raw`, `rank_check`, `field_check`, `surface`. No evidence file of v1 exists (`docs/operations/usage/` does not exist at the base commit), so no reader of v1 breaks.

C2. **`surface` values.** Exactly `"terminal"`, `"desktop"` or JSON `null`.

C3. **Surface source.** For each counted row, the surface comes from the row's `context` (an absent `context` key counts as not an object) -> `"otel"` -> `"resource"` -> `"attributes"`, each step a JSON object, then the key `service.name` read flat first and then as the nested path `service` -> `name` (the existing `lookup` rule). Mapping:
   - `"claude-code"` -> `terminal`
   - `"claude-code-desktop"` -> `desktop`
   - anything else, including an absent key, JSON `null`, a non-string value, an empty or other string, or any step that is not a JSON object -> unknown.

C4. **Field-check entries.** Two new entries join the fixed vocabulary of `field_check.missing`:
   - `resource:service.name` when at least one counted row maps to unknown;
   - `resource:service.name:mixed` when the counted rows include at least one `terminal` and at least one `desktop`.
   Each appears at most once. `missing` stays sorted, so it sorts with the existing entries (for example `api_request:cache_read_tokens` < `resource:service.name` < `resource:service.name:mixed` < `tool_result:*`). Either entry makes `field_check.status` `failed`, so the exit code is 5 by the existing rule.

C5. **`surface` value rule.** `surface` is `terminal` or `desktop` when every counted row maps to that one value. Otherwise it is `null`. Every failure packet (exit 2, 3 or 4) has `surface` `null`.

C6. **Query text.** The BTQL query loses its route predicate and becomes exactly, before the existing `OFFSET` suffix:
   `SELECT id,created,span_attributes,input,output,error,context,metadata,metrics FROM project_logs('<project_id>') WHERE created >= '<since>' AND created < '<until>' ORDER BY _pagination_key DESC LIMIT 50`
   The `ROUTE` constant and every read of `factory_route` are removed.

C7. **Counting rule, unchanged.** A row is counted when its metadata `session.id` equals `--session-id` and its metadata `vcs.repository.url.full` equals `https://github.com/collaborationwithothers/eventhubs-kafka-dotnet`. Surface never decides whether a row is counted.

C10. **Rows that cannot be identified.** A returned row that is not a JSON object, or whose `metadata` is not a JSON object, is not counted and does not fail the run. The page-level checks stay: a response body that is not an object, or whose `data` is not an array, is still `invalid_rows` (exit 4), and a page longer than 50 rows is still `pagination_unverified` (exit 3).

C8. **CLI, exit codes, failure names, caps.** Unchanged: same flags, exit 0/2/3/4/5, same `reason` vocabulary, `PAGE_ROWS` 50, `MAX_PAGES` 200, `MAX_WINDOW` 24 hours.

C9. **Runbook wording.** Pinned under requirement R9.

## Requirements

R1. WHEN the analyzer queries Braintrust THEN the query text is exactly C6 and contains no `factory_route`.

R2. WHEN a row of the session and repository carries no `factory_route`, or any `factory_route` value, THEN it is counted exactly as a row without one would be (C7).

R3. WHEN every counted row carries `service.name` `claude-code-desktop` THEN `surface` is `"desktop"` and no `resource:` entry is in `field_check.missing`.

R4. WHEN every counted row carries `service.name` `claude-code` THEN `surface` is `"terminal"` and no `resource:` entry is in `field_check.missing`.

R5. WHEN counted rows carry both `claude-code` and `claude-code-desktop` THEN `surface` is `null`, `field_check.missing` contains `resource:service.name:mixed`, `field_check.status` is `failed`, `status` is `observed`, the exit code is 5, and `calls` and `tokens` still count every counted row.

R6. WHEN any counted row maps to unknown under C3 THEN `surface` is `null`, `field_check.missing` contains `resource:service.name`, `field_check.status` is `failed`, and the exit code is 5. WHEN rows also carry both known values THEN both entries appear.

R7. WHEN a row is not counted (other session, other repository, or no repository URL) THEN its `service.name` affects neither `surface` nor `field_check`.

R8. WHEN the analyzer exits 2, 3 or 4 THEN the packet carries `surface` `null` and `schema` `factory-claude-local-usage-v2`.

R9. **Runbook.** WHEN the pull request merges THEN `docs/operations/factory-braintrust.md`, "Stream a local Claude Code session", reads as follows, and no other text in the file changes:
   - Item 4: delete the line `OTEL_RESOURCE_ATTRIBUTES=factory_route=claude-code-local` from the `env` block. Nothing else in item 4 changes.
   - Item 5: after the sentence that ends "and the analyzer counts only those.", add: "It counts them by session and repository alone, and reports where the session ran from the `service.name` that Claude Code sets: `terminal` for `claude-code`, `desktop` for `claude-code-desktop`, a Code tab session of the Claude desktop app ([Claude Code monitoring: service information](https://code.claude.com/docs/en/monitoring-usage#service-information))."
   - Item 7: as open question 1 decides. Option A (recommended): item 7 keeps its one-line saved environment and gains, after the sentence "Never put that variable in `~/.claude/settings.json`.", the sentence "The measured session needs no route label." Option B: item 7's saved environment holds exactly the two lines of decision 7649604650 point 1.
   - In the paragraph after the analyzer command, immediately after the sentence that ends "and 5 observed with a failed field check or rank check." and before "The evidence file goes under", add: "The packet's `surface` is `terminal` or `desktop`. It is null, and the field check fails, when a counted event carries neither `service.name` value or the session's events carry both."

R11. WHEN a returned page holds a row that is not a JSON object, or a row whose `metadata` is not a JSON object THEN that row is not counted, the run continues, and the packet equals the packet for the same page without that row (C10).

R10. WHEN the analyzer's existing behaviour is not named in R1 to R8 or R11 THEN it is unchanged; every existing test keeps its assertions, under the fixture rule below.

## Invariants and safety

- The packet still carries aggregates only. `service.name` values are not private, but no other resource attribute (for example `process.owner`, which the stored rows carry for Code tab sessions) enters the packet. The existing privacy test keeps its markers and gains one (test map row R-priv).
- The analyzer stays read-only against Braintrust and makes the same number of requests for the same pages.
- No secret, path, session ID or row content enters stdout or stderr (existing `invoke` helper assertion).
- AGENTS.md hard safety rules 3 and 7: no credential, project ID or Azure identifier enters the repository. Test fixtures keep their synthetic values.

## Fixture rule for existing tests

The new surface check rejects every existing test row, because the `row()` helper sets `context` to `None`. When an existing test's fixture is rejected by a new check, the implementer does exactly one of:

- (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises;
- (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce.

The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it. The cold review and Codex review check each listed change. Basis: [issue 404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2.

Expected fixture changes, each under (a): `row()` sets `context` to `{"otel": {"resource": {"attributes": {"service.name": "claude-code-desktop"}}}}` by default and stops setting `factory_route` in metadata (forced by C3 and R2); `query_text()` drops its route predicate (forced by C6); `PACKET_KEYS` gains `surface` (forced by C1). Any further change goes in the implementation notes with its reason.

## Test map

All tests are in `scripts/tests/test_analyze_claude_local_usage.py`, offline, with the existing Braintrust stub. Test names are the implementer's; each listed test must exist with these inputs and literal expected values. "Desktop rows" means rows whose resource `service.name` is `claude-code-desktop`; "base rows" means the existing `base_rows()` (one `user_prompt`, one `tool_result`).

| Req | Test | Input | Expected |
|---|---|---|---|
| R1 | existing `invoke` query assertion, all tests | any | exact query text C6 compared on every request |
| R2, R3 | Code tab session without route | base rows + `api("m0")`, `api("m1")`, `api("m2")`, all desktop, no `factory_route` key | exit 0; `surface` `"desktop"`; `calls` 3; `field_check` `{"status": "passed", "missing": []}`; `schema` `"factory-claude-local-usage-v2"` |
| R2 | route value ignored | same rows with metadata `factory_route` `"other-route"` on every row | packet equal to the previous case's packet |
| R4 | terminal session | base rows + `api("m0")`, all with `service.name` `"claude-code"` | exit 0; `surface` `"terminal"`; `field_check` `{"status": "passed", "missing": []}` |
| R4, C3 | nested attribute form | base rows + `api("m0")`, attributes `{"service": {"name": "claude-code"}}` on every row | exit 0; `surface` `"terminal"` |
| R5 | mixed surface | base rows desktop + `api("m0")` desktop + `api("m1")` with `"claude-code"` | exit 5; `status` `"observed"`; `surface` `null`; `field_check` `{"status": "failed", "missing": ["resource:service.name:mixed"]}`; `calls` 2 |
| R6, C3 | unknown surface, one subtest per value | base rows desktop + `api("m0")` desktop + `api("m1")` whose context is each of: `None`; `"not-an-object"`; `{"otel": {"resource": {}}}`; attributes with `service.name` `None`, `""`, `"claude-code-web"`, `7` | exit 5; `surface` `null`; `field_check` `{"status": "failed", "missing": ["resource:service.name"]}` |
| R6, C3 | row without a `context` key | base rows desktop + `api("m0")` desktop + `api("m1")` with `del row["context"]` | exit 5; `surface` `null`; `field_check` `{"status": "failed", "missing": ["resource:service.name"]}` |
| R6 | unknown and mixed together | base rows desktop + `api("m0")` `"claude-code"` + `api("m1")` with context `None` | exit 5; `field_check.missing` `["resource:service.name", "resource:service.name:mixed"]` |
| R6, C4 | sort with other entries | base rows desktop + `api("m0")` desktop with `cache_read_tokens` deleted + `api("m1")` with context `None` | exit 5; `field_check.missing` `["api_request:cache_read_tokens", "resource:service.name"]` |
| R7 | foreign rows | rows of the Code tab case, plus `api("x1", session="other-session")`, `api("x2", repo="https://github.com/example-org/other")`, `api("x3", repo=None)`, each with `"claude-code"` | packet equal to the Code tab case's packet (exit 0, `surface` `"desktop"`) |
| R11, C10 | unidentifiable foreign rows | rows of the Code tab case plus, on the same page, the string `"not-a-row"`, `{"id": "z1", "metadata": None}` and `{"id": "z2", "metadata": "text"}` | exit 0; packet equal to the Code tab case's packet |
| Invariant | R-priv: `process.owner` stays out | `test_packet_privacy` with every row's context `{"otel": {"resource": {"attributes": {"service.name": "claude-code-desktop", "process.owner": "synthetic-owner"}}}}` and `"synthetic-owner"` added to its `private` tuple | exit 0; packet keys as in C1 |
| R8 | failure packets | `invoke(2, since=SINCE, until=SINCE)`; `invoke(3, [page([])])`; `invoke(4, [], project=Response({**PROJECT, "name": "different"}))` | each packet: `surface` `null`, `schema` `"factory-claude-local-usage-v2"` |
| R10 | every existing test | existing inputs under the fixture rule | existing assertions unchanged |

Boundaries: the surface check is exercised below (one unknown row among known rows), at (every row one known value) and above (two known values) the single-surface boundary; with zero counted rows the existing `no_counted_rows` path (exit 3) applies before any surface is computed.

## Deployment assumptions

D1. **Where `service.name` is stored.** Braintrust stores an OTLP log record's resource in `context.otel.resource` ([Braintrust OTel attributes: log records](https://docs.braintrust.dev/integrations/sdk-integrations/opentelemetry/attributes#log-records), read 2026-12-12). The documentation does not state the shape of that object. A read of the pilot project on 2026-12-12 (Braintrust MCP `sql_query` over the connector's already-open connection in this planning session, not a fresh connection; project `factory-telemetry-pilot`, `user_prompt` rows created 2026-12-12T09:41:16Z to 2026-12-12T10:06:03Z, rows already stored from sessions that had ended or were idle, no load) showed `context.otel.resource` as `{"attributes": {...}}` with a flat `service.name` key: `claude-code` on 2 terminal rows and `claude-code-desktop` on the Code tab rows. A second read the same way showed the two Code tab rows from a saved environment that set `OTEL_RESOURCE_ATTRIBUTES=factory_route=claude-code-local` (created 2026-12-12T10:00:57Z and 10:05:56Z) still carrying `service.name` `claude-code-desktop` under `context.otel.resource.attributes`, so a saved environment that sets that variable does not remove the surface. The first read showed metadata `service.name` absent on the terminal rows and present on the Code tab rows, so metadata cannot carry the surface for terminal sessions. Each count in this paragraph is as returned by that query. This is service behaviour, not a live fact under docs/agents/factory-planning.md "Live facts", so it waits for Hari's acceptance by name (open question 2). If the shape changes, every counted row maps to unknown, the field check fails and the session is `incomplete`; no count is published wrongly.

D2. **Unchanged from issue 873.** The record-level `vcs.repository.url.full` value and the metadata value forms, accepted in [decision 7618689353 on issue 873](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7618689353) point 6. The 873 assumption that "the `factory_route` resource attribute" reaches each event ([decision 7627227897](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7627227897) point 3) is no longer relied on.

Inference, not checked: the issue's terminal session had no repository URL, likely because it did not start in the repository folder. A terminal session started outside the repository is not counted (C7), which the analyzer reports as exit 3 when no row is counted. No requirement depends on this inference.

## Acceptance commands

Run from the repository root.

1. `python3 -I -m unittest discover -s scripts/tests -p test_analyze_claude_local_usage.py -v`. Evidence: every test passes, including each test-map row; the PR implementation notes name the test that covers each row.
2. `git grep -n "factory_route" -- scripts docs/operations`. Evidence: no match in `scripts/`; in `docs/operations/factory-braintrust.md` only Option B's line, if open question 1 picks B.
3. `npm run check:docs`. Evidence: no new warning in `docs/operations/factory-braintrust.md`, or each warning explained in the PR (pull-requests.md rule 8).
4. `python3 -I -m unittest discover -s .claude/hooks/tests -p test_factory_telemetry.py -v`. Evidence: every test passes.

This test file is not run by any required workflow (`git grep -n "test_analyze_claude_local_usage" .github/workflows` returns nothing at the base commit), so command 1 is the only run of it; the PR records its output summary and head SHA.

## Plan-check questions (factory-planning.md step 1)

(a) **Effort that scales with an unknown number.** None in implementation. At runtime the existing caps apply unchanged: at most 200 pages of 50 rows, exhaustion `page_cap`, exit 3. Dropping the route predicate adds rows of other OTel sources in the same project to the scanned pages (for example Cloud pilot rows and publisher rows in the window); the 873 design already scanned every local session on the machine, because the route label was set for all of them. Whether 10,000 rows per 24-hour window suffices is not measured; exhaustion is exit 3 (`incomplete`), never a wrong count.

(b) **Stricter than the parent.** No parent plan. Against the issue body: the plan fixes the `incomplete` route for mixed surfaces as a field-check failure (exit 5), which the runbook already maps to `incomplete`; it bumps the packet schema to v2, which the issue does not mention, because the packet gains a key.

(c) **Tests depending on code, data or behaviour not on `main` or in the PR.** None. Every test uses synthetic rows and the offline stub. The real row shape is D1.

(d) **Routes.**
   1. Required check `.NET verification` (`.github/workflows/dotnet-verification.yml` lines 3 to 9: triggers `pull_request` and `merge_group`; lines 15 to 34: `scope-gate` runs `scripts/docs-skip-gate.py`, and the test jobs run when `docs_only` is not `true`). This PR changes no .NET file. Evidence the route accepts a change to exactly these three files: [pull request 882](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/882) changed `docs/operations/factory-braintrust.md`, `scripts/analyze-claude-local-usage.py` and `scripts/tests/test_analyze_claude_local_usage.py` only, and merged on 2026-12-12T07:58:32Z as `a7b7741576eda5dc40ef992b3c50db3b6323481f`.
   2. Required checks `Lifecycle verification` and `Codex review gate`. Both succeeded on pull request 882's head `8d7c1b70`, which changed the same three files (check runs 150540468819 and 150540405645; `.NET verification` 150543435385, `Docs skip gate` 150540405298). `Codex review gate` also depends on Codex's review of the pull request, which is judgement, not a route.
   3. `.claude/hooks/tests/test_factory_telemetry.py` reads the runbook. The plan check of revision 1 found that the R9 text breaks none of its assertions; no workflow at the base commit runs that file. The implementer runs it once (acceptance command 4).
   4. `scripts/analyze-claude-cloud-usage.py`, loaded by `runpy` at `scripts/analyze-claude-local-usage.py` line 21, supplies `PUBLISHER`, `check_project` and `next_cursor`. The plan changes no call to it.
   5. The later step the goal depends on: a measured or routine local session read back with exit 0 under the runbook's "verified" rule. Its acceptance depends on D1, which is listed as a deployment assumption.
   Merge is Hari's under AGENTS.md GOVERNANCE "Merge rule": `scripts/` and `docs/` are Hari-only paths.

## Size estimate

Estimate, 2026-12-12, by comparison with the current file lengths, not measured: about 30 changed lines in `scripts/analyze-claude-local-usage.py`, about 110 in the test file, about 5 in the runbook; 3 files.

## Deferred work

- **Run the analyzer tests in CI.** Optional, not on any verdict path. Evidence: no required workflow runs `test_analyze_claude_local_usage.py` (acceptance commands). Deferral is permitted because acceptance command 1 runs it before merge. Responsible: a later issue Hari opens, if wanted; it changes `.github/workflows/dotnet-verification.yml`, a Hari-only path. Gate blocked: none.

## Sources

Documentation tool: `curl` of the Markdown form of each page, 2026-12-12, and the Braintrust MCP `sql_query` read in D1.

- [Claude Code monitoring: service information](https://code.claude.com/docs/en/monitoring-usage#service-information): "`service.name`: `claude-code` for terminal sessions, `claude-code-desktop` for local sessions started from the Code tab". The values are documented, not only observed, as the issue asked to verify.
- [Claude Code monitoring](https://code.claude.com/docs/en/monitoring-usage): `OTEL_METRICS_INCLUDE_RESOURCE_ATTRIBUTES` (default `true`) copies keys from `OTEL_RESOURCE_ATTRIBUTES` onto events. Inferred: this is why Code tab rows, whose `service.name` Desktop sets through `OTEL_RESOURCE_ATTRIBUTES` (issue body), also carry it in metadata while terminal rows do not.
- [Claude Code desktop: set environment variables for local sessions](https://code.claude.com/docs/en/desktop): Claude Code ignores a `~/.claude/settings.json` `env` value when the variable is already in the environment Desktop starts the session with.
- [Braintrust OTel attributes: log records](https://docs.braintrust.dev/integrations/sdk-integrations/opentelemetry/attributes#log-records): record attributes go to `metadata`; resource and scope to `context.otel.resource` and `context.otel.scope`.

## Reading list

```reading-list
base a7b7741576eda5dc40ef992b3c50db3b6323481f
change scripts/analyze-claude-local-usage.py
change scripts/tests/test_analyze_claude_local_usage.py
change docs/operations/factory-braintrust.md
section scripts/analyze-claude-local-usage.py lines 21-30
section scripts/analyze-claude-local-usage.py symbol read_rows
section scripts/analyze-claude-local-usage.py symbol field_check
section scripts/analyze-claude-local-usage.py symbol analyze
section scripts/analyze-claude-local-usage.py symbol blank_packet
section scripts/analyze-claude-local-usage.py symbol main
section scripts/tests/test_analyze_claude_local_usage.py lines 22-36
section scripts/tests/test_analyze_claude_local_usage.py symbol row
section scripts/tests/test_analyze_claude_local_usage.py symbol AnalyzerTests.invoke
section scripts/tests/test_analyze_claude_local_usage.py symbol AnalyzerTests.test_foreign_rows_skipped
section docs/operations/factory-braintrust.md heading Stream a local Claude Code session
section .github/workflows/dotnet-verification.yml lines 1-40
section scripts/analyze-claude-cloud-usage.py symbol check_project
section scripts/analyze-claude-cloud-usage.py symbol next_cursor
section scripts/docs-skip-gate.py lines 1-20
section scripts/decision-log.py lines 1-20
section AGENTS.md heading Merge rule
section docs/agents/pull-requests.md heading Rules
section .claude/hooks/tests/test_factory_telemetry.py lines 1-40
section docs/agents/factory-planning.md heading Item lifecycle step 1: Plan and plan check
```

## Open questions for Hari

1. **Item 7 of the runbook and decision 7649604650 on issue 873.** That decision (points 1 and 2) puts `OTEL_RESOURCE_ATTRIBUTES=factory_route=claude-code-local` in the measured session's saved environment, corrected in this pull request. After this plan nothing reads `factory_route`.
   - Option A (recommended): this pull request supersedes points 1 and 2 of that decision; item 7 keeps one line and gains "The measured session needs no route label." Reason: one fewer setup step, and no label that misleads a reader into thinking it is checked.
   - Option B: implement point 1 as written; the line is harmless and unused, and D1's second read shows such a session still reports `service.name` `claude-code-desktop` where the analyzer reads it.
2. **Accept deployment assumption D1 by name**: Braintrust stores Claude Code's resource `service.name` as a flat key under `context.otel.resource.attributes` on each log row. Recommended: accept; its failure is a failed field check (`incomplete`), never a wrong count.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract (C1 to C9), a requirement (R1 to R10) or the scope, including when `docs/operations/factory-braintrust.md` "Stream a local Claude Code session" on `main` has changed since the base commit in a way that the R9 edits no longer fit.
