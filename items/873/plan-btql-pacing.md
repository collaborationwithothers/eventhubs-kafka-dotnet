# Contract-grade plan: btql-pacing (issue #873)

Revision 2. Applies [decision 7650445846](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7650445846), which answers handoff 7650422143 on [plan check 7650410322](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7650410322) of Revision 1:
- Point 1: deployment assumptions 1 to 5 are accepted by name (check findings 2 and 3).
- Point 2: the failed 2026-12-12 read-back does not count against the two-session cap (check finding 4); `Deferred work` item 1 says so.
- Point 3: the pace stays at 15 (check finding 5); C1 is unchanged.
- Check finding 1 (`apply in revision`): question (d) carries the check's replacement text.
- The check's two non-blocking findings: the reading list adds `.claude/hooks/tests/test_factory_telemetry.py` and `.github/workflows/dotnet-verification.yml` lines 187 to 440.
- P2-1 to P2-3 of that check stay `apply in implementation`, as the check states them.

The local usage analyzer cannot read back the measured session of this issue. Braintrust allows an organization 20 SQL queries a minute, and the analyzer sends its 50-row pages back to back with no wait, so a 30-page session always fails with exit 4 `query_failed`. This plan adds one pull request, `btql-pacing`, that paces the analyzer's queries under the limit, retries a refused query within fixed caps, and names a refusal `rate_limited`. Nothing else in the analyzer's contract changes.

## Goal and authority

- **Issue:** #873. **Pull request name:** `btql-pacing`, one pull request: the analyzer, its test and one runbook paragraph.
- **Base commit:** `main` at `a7b7741576eda5dc40ef992b3c50db3b6323481f`.
- **Why now.** `Deferred work` item 1 of the approved `claude-local-stream` plan (Revision 6, `items/873/plan-claude-local-stream.md` at `fa49d0a9d8698f1cca84784e444775e28d4f7cfb`, approval [7629162798](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7629162798)) needs the analyzer to read back a measured session. The first measured session ran on 2026-12-12 (session window `2026-12-12T09:55:00Z` to `2026-12-12T10:45:00Z`). Its read-back failed:
  - The analyzer exited 4 with `status` `source_error`, `reason` `query_failed`.
  - The same `POST /btql` query, sent once by hand from the same machine with the same key, returned HTTP 429 with code `TooManyRequestsError`, source `checkBtqlOrgRateLimit`, "Rate limit: 20 requests per 60 seconds".
  - One count query over the same window and route returned 1,453 rows; the same with the session ID added returned 1,316 rows. At 50 rows a page, that is 30 pages for the analyzer's query (computed: `ceil(1453 / 50)`).
  - All three reads: Braintrust EU `POST /btql`, fresh connection each, no other load from this session; other clients of the organization unknown.
- **Authorities, in creation order** (catch-up by `python3 scripts/issue-context.py catchup --issue 873 --role planning`, `complete: true`, 28 comments after the refresh, and `python3 scripts/decision-log.py --issue 873`, exit 0; no comment needs a thumbs-up, because no `parchwell-scenarios` run is involved):
  1. Issue body. A proposal.
  2. Decisions [7596614339](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7596614339), [7617694530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7617694530), [7618689353](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7618689353), [7619497820](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7619497820), [7627227897](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7627227897), [7628397078](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7628397078): the design of the route and the analyzer. Decision 7627227897 point 2 adopts the paging design (cursor paging, 50 rows, 200 pages) that this plan keeps.
  3. Approval [7629162798](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7629162798) of `claude-local-stream` Revision 6.
  4. Decisions [7632140326](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7632140326), [7645373120](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7645373120), [7645914354](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7645914354), [7646977043](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7646977043): review dispositions of #882, which merged the analyzer. None touches paging or HTTP handling.
  5. Decision [7649604650](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7649604650), the latest: the measured session's saved environment and the #887 follow-up. Unchanged by this plan.
  6. [Decision 7650312407](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7650312407): a pacing fix rather than a higher Braintrust limit (point 1); this pull request on its own, before the #887 `local-surface` plan (point 2); this plan pushed, posted and checked once, with approval left to Hari (point 3).
  7. [Decision 7650445846](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7650445846), the newest: deployment assumptions 1 to 5 accepted by name (point 1); the failed read-back does not count against the two-session cap (point 2); the pace stays at 15 (point 3).
- **Merge authority.** The pull request changes `scripts/`, a Hari-only path (`.github/CODEOWNERS` line 13). Hari merges it. Implementer: Claude Code (no tool-naming comment on #873).

## Scope

Files allowed to change:

| Path | Change |
|---|---|
| `scripts/analyze-claude-local-usage.py` | pacing, retry and the `rate_limited` reason for `POST /btql` (C1 to C4) |
| `scripts/tests/test_analyze_claude_local_usage.py` | the harness fakes the clock and sleep; new tests (test map) |
| `docs/operations/factory-braintrust.md` | "Stream a local Claude Code session", the paragraph that starts "It prints one aggregate JSON packet" (C5) |

Paths that must not change: `scripts/analyze-claude-cloud-usage.py` and `scripts/publish-session-usage.py` (reused read-only by `runpy`); `items/887/`; `.claude/`; `.github/workflows/`; `results/`; `AGENTS.md`; `CLAUDE.md`; every other file.

Out of scope: the query text, the 50-row page, the 200-page cap, the 8 MiB response cap, the 30-second request timeout, the packet keys and `schema` value, and every other `reason` value; the cloud analyzer's own paging; Braintrust async queries (Enterprise only, Braintrust "Async queries"); asking Braintrust for a higher limit.

## External contracts

C1. **Pacing.** Before it sends each `POST /btql` request, first sends and resends alike, the analyzer waits until fewer than 15 of its own `POST /btql` requests in this run started in the 60 seconds before now. It measures time with a monotonic clock. The `GET /v1/project/<id>` project check is not paced and does not count.

C2. **Refused query.** A `POST /btql` response with HTTP status 429 is a refusal. On a refusal the analyzer waits, then sends the identical request again (same query text, same cursor):
- The wait is the response's `Retry-After` header value when that value is a decimal number of seconds greater than 0 and at most 60 (for example `2`, `0.255`); otherwise, header absent, empty, not a number, an HTTP date, 0 or below, or above 60, the wait is 60 seconds.
- The resend is also paced under C1.
- At most 3 refusals in a row for one page. The 4th refusal of the same page ends the run.
- At most 10 refusals in one run, over all pages. The 11th refusal ends the run.
- A run ended by a refusal cap prints the packet with `status` `source_error`, `reason` `rate_limited` and exit 4.

C3. **Other failures unchanged.** Any other non-200 status or HTTP error from `POST /btql`, a transport error, a timeout or a body that is not JSON stays `query_failed`, exit 4, with no retry. The project check keeps its own failure `project_mismatch` for every failure, a 429 included, with no retry.

C4. **Output unchanged.** Standard output is the packet only. Nothing is written to standard error. The packet keys, `schema` `factory-claude-local-usage-v1`, exit codes and the rest of the `reason` vocabulary do not change. `rate_limited` is added to the reasons that map to `source_error`, exit 4.

C5. **Runbook.** In `docs/operations/factory-braintrust.md`, "Stream a local Claude Code session", after the sentence that ends "and 5 observed with a failed field check or rank check.", add exactly:

> The analyzer sends at most 15 queries a minute, because Braintrust allows an organization 20 SQL queries a minute through the API, SDKs and MCP server together ([Braintrust: BTQL rate limits](https://docs.braintrust.dev/kb/btql-rate-limits)). A 30-page session therefore takes about one minute and the 200-page cap about thirteen; avoid other Braintrust queries from the same organization while it runs. When Braintrust refuses a query, the analyzer waits and retries it, at most 3 times in a row and 10 times in a run; past either cap it exits 4 with reason `rate_limited`.

## Requirements

- **R1.** WHEN the analyzer sends `POST /btql` requests THEN no request starts while 15 or more of its `POST /btql` requests started in the previous 60 seconds (C1).
- **R2.** WHEN 31 pages return 200 with no delay THEN the request start times, measured from the first, are 0 seconds for requests 1 to 15, 60 seconds for requests 16 to 30, and 120 seconds for request 31 (C1).
- **R3.** WHEN a `POST /btql` response is 429 with `Retry-After` `2` and the resend returns 200 THEN the analyzer waits 2 seconds, resends the identical request, and the run exits as it would without the refusal (C2).
- **R4.** WHEN a 429 carries no `Retry-After`, or one of `""`, `"abc"`, `"0"`, `"-1"`, `"61"`, `"Wed, 21 Oct 2026 07:28:00 GMT"` THEN the wait before the resend is 60 seconds (C2).
- **R5.** WHEN a 429 carries `Retry-After` `0.255` or `60` THEN the wait is that number of seconds (C2).
- **R6.** WHEN one page is refused 4 times in a row THEN the run ends after the 4th refusal with `status` `source_error`, `reason` `rate_limited`, exit 4, and no 5th `POST /btql` for that page (C2).
- **R7.** WHEN 11 pages are each refused once and then succeed THEN the run ends at the 11th refusal with `reason` `rate_limited`, exit 4 (C2).
- **R8.** WHEN a `POST /btql` response is 500 THEN the run ends with `reason` `query_failed`, exit 4, with no resend and no wait (C3).
- **R9.** WHEN the project check returns 429 THEN the run ends with `reason` `project_mismatch`, exit 4, with no resend (C3).
- **R10.** WHEN the run ends for any reason THEN standard error is empty and standard output is one packet with the existing keys (C4).

## Invariants and safety rules

- The analyzer stays read-only against Braintrust. It sends no request but `GET /v1/project/<id>` and `POST /btql`.
- Every `POST /btql` sends exactly the query text and cursor the base commit sends; only timing and resends change.
- No packet, standard error or failure name carries the key, the connection path, the project ID, the session ID or row content (the existing `invoke` harness checks stay).
- The longest run is bounded: 200 pages and 10 refusals give at most 210 `POST /btql` requests, the last starting at most 780 seconds after the first under pacing alone, plus at most 600 seconds of refusal waits (computed: request 210 starts at `60 x floor(209 / 15) = 780` seconds; `10 x 60 = 600`).

## Test map

The `invoke` harness of `scripts/tests/test_analyze_claude_local_usage.py` patches the analyzer's monotonic clock and its sleep with one fake clock that starts at 0, advances only by each sleep, and records each sleep and the clock value at each `POST /btql`. A response may be a 429: the stub raises `urllib.error.HTTPError` with code 429 and the given headers. The harness's request-count check counts every request, resends included.

| Requirement | Test | Input | Expected |
|---|---|---|---|
| R1, R2 | `test_pacing` | `self.paged` over 31 pages of rows of the base fixture, the last with no cursor | exit 0; `POST /btql` start times `[0]*15 + [60]*15 + [120]`; sum of sleeps 120 |
| R3 | `test_refusal_retry_after` | first `POST /btql` is 429 with `Retry-After: 2`, then the `test_query_text` pages | sleeps `[2]`; the two first-page requests carry identical query text; exit 0; `calls` 1 |
| R4 | `test_refusal_default_wait` | subtests: 429 with no header, and with each value in R4, then a 200 page | each: sleeps `[60]`, exit as without the refusal |
| R5 | `test_refusal_header_bounds` | subtests: `0.255`, `60` | sleeps `[0.255]`, `[60]` |
| R6 | `test_refusal_cap_per_page` | four 429s for the first page | exit 4; `reason` `rate_limited`; `status` `source_error`; 5 requests in all (project plus 4) |
| R7 | `test_refusal_cap_per_run` | 11 pages with cursors, each preceded by one 429 | exit 4; `reason` `rate_limited`; requests: project, then 10 pairs of refusal and page, then the 11th refusal (22 in all) |
| R8 | `test_server_error_no_retry` | first `POST /btql` is `HTTPError` 500 | exit 4; `reason` `query_failed`; no sleep; 2 requests |
| R9 | `test_project_refusal` | project check `HTTPError` 429 with `Retry-After: 1` | exit 4; `reason` `project_mismatch`; no sleep; 1 request |
| R10 | every test above | through `invoke` | the existing stderr, key and packet-key checks |

**Existing tests.** When an existing test's fixture is rejected by a new check, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it. The cold review and Codex review check each listed change. Expected: `test_pagination_cap` (200 pages) keeps its exit 3 and runs with the fake clock, so it does not wait in real time.

## Deployment assumptions

1. **A refused `/btql` query is HTTP status 429.** Shown by the 2026-12-12 read in "Goal and authority" (fresh connection, no load from this session). Braintrust documents the 429 for its API rate limits ([Braintrust API: rate limits](https://docs.braintrust.dev/api-reference/index#rate-limits)).
2. **A 60-second wait clears the limit when no other client of the organization is querying.** Braintrust documents 20 requests a minute, counted per organization and per project over a fixed time window ([Braintrust: BTQL rate limits](https://docs.braintrust.dev/kb/btql-rate-limits), "Rate limit behavior"); the 2026-12-12 response said "20 requests per 60 seconds". The window length is not documented beyond that. If the window is longer, refusal caps end the run with `rate_limited`, exit 4, never a wrong count.
3. **`Retry-After` on `/btql`.** Not documented for `/btql`; Braintrust documents it for function invocation only (same page). The 2026-12-12 read printed the body, not the headers. C2 does not depend on it: without a usable header the wait is 60 seconds.
4. **The project check does not count against the `/btql` limit.** Inferred from Braintrust "Rate limits are applied per endpoint" (API reference, same section) and the source name `checkBtqlOrgRateLimit`; not documented for `/v1/project`. If it does count, a run sends one more counted request than C1 allows for, which at 15 of 20 stays under the limit.
5. **Other clients of the organization share the limit.** Documented ("Queries from the API, SDKs, and MCP server count toward these limits"). The analyzer cannot see them; C1 leaves 5 a minute for them, and C2 absorbs short overlaps. Who else queried at 2026-12-12T10:5x is unknown.

Assumptions 1 to 5 rest on Braintrust's behaviour, not on a read of this repository's records. Hari accepted all five by name in [decision 7650445846](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7650445846) point 1.

## Plan-check questions

- **(a) Effort that scales with an unknown number.** Pages: capped at 200, exhaustion `page_cap`, exit 3 (`record the gap and continue`), unchanged. Refusals: capped at 3 in a row and 10 a run, exhaustion `rate_limited`, exit 4 (`record the gap and continue`). Run time: bounded by the invariant above. No other step scales.
- **(b) Stricter than the authorities.** Pacing at 15, not 20, leaves room for other organization clients. The refusal caps bound run time. Neither authority sets a number.
- **(c) Dependencies outside `main` and the pull request.** Braintrust's limit behaviour (deployment assumptions 1 to 5). No new package: `time` is in Python's standard library.
- **(d) Routes.** The required check `.NET verification` (`.github/workflows/dotnet-verification.yml` at the base commit) runs no `scripts/tests` analyzer file: each of its `scripts/tests` steps (lines 186, 297 to 333 and 412) names one test file, none of them `test_analyze_claude_local_usage.py`, and its only wildcard discovery (line 408) is over `infra/scripts/tests`. The required check `Lifecycle verification` (lines 346 to 420) reads none of the three Scope paths. `scripts/docs-skip-gate.py` (line 34 of that workflow) classifies the pull request; with a `.py` change it is not docs-only, so the .NET jobs run, unaffected by Python files. `Build-file gate` (lines 148 to 186) checks project and package references only; none change. The advisory `npm run check:docs` (`package.json` line 7) reads the runbook edit. The `Codex review gate` is a judgement, not a route. Later step: the measured session's read-back under `Deferred work` item 1 of `claude-local-stream`, run with this analyzer; this plan's goal is that it completes.

## Acceptance commands

| Command | Evidence |
|---|---|
| `python3 -I -m unittest discover -s scripts/tests -p test_analyze_claude_local_usage.py -v` | every test passes, the new ones included, in under 60 seconds of real time |
| `python3 -I -m unittest discover -s scripts/tests -p test_analyze_claude_cloud_usage.py -v` | the cloud analyzer tests pass unchanged |
| `python3 -I -m unittest discover -s .claude/hooks/tests -p test_factory_telemetry.py -v` | the cloud hook tests pass unchanged; they read the runbook |
| `npm run check:docs` | no new warning in the runbook |
| `git diff --name-only origin/main...HEAD` | exactly the three Scope paths |

## Deferred work

1. **Read back the 2026-12-12 measured session.**
   - Evidence: only a live read shows the session's counts.
   - On the verdict path: no; factory measurement. Deferred because it can run only after this pull request merges.
   - Responsible: a later local session on the operator's machine runs the command of `claude-local-stream` `Deferred work` item 1 with the same arguments as the failed run, then continues that item.
   - Prerequisites: this pull request merged; the session's events still retained. Braintrust Starter keeps logs 14 days (decision 7617694530 point 4), so events created 2026-12-12 expire from about 2026-12-26 (estimate: 2026-12-12 plus 14 days, computed; the exact expiry time is not documented to the hour). The raw-body directory stays in place until then.
   - Completion evidence and gate: as `claude-local-stream` `Deferred work` item 1 states.
   - The failed 2026-12-12 read-back does not count against that item's cap of two measured sessions ([decision 7650445846](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7650445846) point 2).
2. **Revise the #887 `local-surface` plan after this merges.** Its C8 pins the caps, and its invariant says the analyzer "makes the same number of requests for the same pages". Both stay true for the request text, but its planning session cites this pull request's pacing and `rate_limited` in its next revision. Its drop of the route filter adds rows from other sources to each page, so more pages are paced. Responsible: the #887 planning session. Not on this plan's path; blocks nothing here.

## Reading list

```reading-list
base a7b7741576eda5dc40ef992b3c50db3b6323481f
change scripts/analyze-claude-local-usage.py
change scripts/tests/test_analyze_claude_local_usage.py
change docs/operations/factory-braintrust.md
section scripts/analyze-claude-local-usage.py lines 1-35
section scripts/analyze-claude-local-usage.py symbol request_json
section scripts/analyze-claude-local-usage.py symbol read_rows
section scripts/analyze-claude-local-usage.py symbol main
section scripts/analyze-claude-cloud-usage.py symbol check_project
section scripts/analyze-claude-cloud-usage.py symbol request_json
section scripts/analyze-claude-cloud-usage.py symbol next_cursor
section scripts/tests/test_analyze_claude_local_usage.py lines 1-57
section scripts/tests/test_analyze_claude_local_usage.py symbol AnalyzerTests.invoke
section scripts/tests/test_analyze_claude_local_usage.py symbol AnalyzerTests.test_pagination_cap
section scripts/tests/test_analyze_claude_local_usage.py symbol AnalyzerTests.paged
section scripts/tests/test_analyze_claude_local_usage.py symbol AnalyzerTests.test_query_text
section docs/operations/factory-braintrust.md heading Stream a local Claude Code session
section .github/workflows/dotnet-verification.yml lines 1-40
section .github/workflows/dotnet-verification.yml lines 148-186
section .github/workflows/dotnet-verification.yml lines 187-440
section .claude/hooks/tests/test_factory_telemetry.py lines 1465-1474
section .claude/hooks/tests/test_factory_telemetry.py lines 1974-1987
section .github/CODEOWNERS lines 1-15
section package.json lines 1-12
section scripts/docs-skip-gate.py lines 1-40
section docs/agents/factory-planning.md heading Item lifecycle step 1: Plan and plan check
```

## Sources

Documentation tool: `curl` of the Markdown form of each Braintrust page, and the Braintrust MCP `search_docs` tool, both on 2026-12-12.

- Braintrust, "BTQL rate limits", https://docs.braintrust.dev/kb/btql-rate-limits: 20 requests per minute; per organization and per project; fixed time window; API, SDK and MCP queries count, UI queries do not; `Retry-After` documented for function invocation.
- Braintrust, API reference, "Rate limits", https://docs.braintrust.dev/api-reference/index#rate-limits: 429 response; limits per endpoint, scoped to organization, project or both.
- Braintrust, "Query by SQL", "Limits", https://docs.braintrust.dev/api-reference/query#limits, and "Async queries", https://docs.braintrust.dev/reference/cli/sql#async-queries: async queries are Enterprise only.
- The 2026-12-12 reads in "Goal and authority": local runs from the operator's machine, results reported in the session; not stored in the repository.

## Open questions for Hari

None. Revision 1's three questions are answered by [decision 7650445846](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/873#issuecomment-7650445846).

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract (C1 to C5), a requirement (R1 to R10) or the scope; in particular a change to the query text, page size, page cap, packet keys or any `reason` other than adding `rate_limited`.

## Size estimate

Estimates, from the size of `read_rows` and the `invoke` harness on the base commit, 2026-12-12; size is reported, not enforced.

| PR | Files | Changed lines (estimate) |
|---|---|---|
| `btql-pacing` | 3 | 220 |
