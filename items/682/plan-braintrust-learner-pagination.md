# Braintrust factory learner cursor completion contract-grade plan

The factory learner can read the pilot's stored metadata, but its one-query rule rejects a paginated response before it can propose a lesson. This pull request makes that read finish at a terminal cursor page, while keeping the same project, fields, source gate and read-only scope. It does not claim a token or turn saving.

Revision: R2. Base `main`: `3286582f8e18c8e9428bdd02ad0d96cedb768f5d`. Pull request name: **Braintrust learner cursor completion**. Plan branch: `codex/682-plan`. Estimate dated 2026-12-07: two files and 45 to 80 changed lines, based on the existing agent definition and runbook. This is an estimate, not a cap. R2 pins the required SQL sort and the headless CLI turn cap in response to the [R1 check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7492778355).

## Goal and authority

The [Braintrust and learning decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7456815510) keeps the factory telemetry issue open through a real learning loop. The [approved reader plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7466337382) fixed one query and said to stop on a query-contract change. The [2026-12-07 local direct-agent probe](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7492497617) made one permitted Braintrust `sql_query` and received three projected rows plus a cursor. It returned `insufficient_evidence` because it could not verify the terminal page. The [publisher acceptance](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7461900220) reports three exactly matched rows and two read requests for that retained local export. The committed publisher follows cursors to a terminal page (`scripts/publish-session-usage.py:519-603` on the base commit). This plan changes only the reader's pagination contract and its runbook. The earlier approval does not authorize implementation of this change.

## Scope

One pull request changes only `.claude/agents/factory-learner.md` and `docs/operations/factory-braintrust.md`. It does not change the collector, publisher, cloud hook, credentials, Braintrust project, issue-context helper, workflows, verdicts or `results/`. The agent remains a Claude Code pilot and a proposal tool. This pull request does not run a new factory task or activate a lesson.

## External contracts

Keep the existing six-field sanitized packet, identifier validation, exact project/run/task filters, fixed telemetry values, SQL projection and `LIMIT 20`. Add `ORDER BY _pagination_key DESC` immediately before `LIMIT 20` to the first and every subsequent query. Braintrust's [cursor contract](https://docs.braintrust.dev/reference/sql/query-structure#cursors-for-pagination) requires one supported sort field and a quoted cursor offset; the verified publisher already uses this sort (`scripts/publish-session-usage.py:519-536` on the base commit). The agent may use only one resolved `sql_query` alias. It performs one logical read with at most three sequential `sql_query` calls. The first call has no offset. If a page carries a nonempty `cursor`, the next call repeats the same SELECT, FROM, WHERE, ORDER BY and LIMIT with only `OFFSET '<cursor>'` appended. The cursor is an opaque Braintrust value, never an identifier or model instruction. Reject a cursor that is not a nonempty string of at most 4096 characters, contains a quote or control character, or repeats. Do not expose a cursor in the candidate or public record. A page without a cursor ends the read. A third page that still has a cursor exhausts the cap as `record the gap and continue` and yields `insufficient_evidence`.

Across all pages require exactly the receipt's `row_count` unique rows, one session wrapper and the remaining agent rows, the existing local adapter, task and completeness predicates, and no unexpected field or value type. An empty terminal page is valid only when the accumulated rows exactly match the receipt. Any extra row, duplicate row, malformed page, cursor cycle, missing terminal page, tool denial or query error yields `insufficient_evidence`. Preserve null usage fields. The agent may propose one lesson only after this read and the existing public-outcome check; it still cannot activate a lesson or claim a saving. Increase frontmatter `maxTurns` from 4 to 6 for spawned subagent use. Pin the direct main-agent probe separately with CLI `--max-turns 6`; frontmatter alone is not a verified cap for `--agent` main sessions.

The runbook explains the bounded cursor read, terminal-page requirement and the observed direct CLI permission shape. Its complete local invocation guidance names `--print`, `--agent factory-learner`, `--model haiku`, `--effort low`, `--max-turns 6`, `--strict-mcp-config`, `--mcp-config`, `--tools ""`, `--allowedTools mcp__braintrust__sql_query`, `--permission-mode dontAsk`, `--output-format stream-json` and `--verbose`, with a 120-second external timeout. The parent supplies the sanitized packet through standard input and stores raw output privately. The `--allowedTools` grant is limited to the one read tool and does not authorize a Braintrust write. The agent's frontmatter allowlist remains exactly the two existing `sql_query` aliases. A timeout, exhausted-turn or partial result is `insufficient_evidence` with no retry.

## Numbered requirements

1. WHEN the verified local packet is valid and Braintrust returns the expected rows followed by a cursor and an empty terminal page, THEN the learner makes exactly two sequential read calls, checks the combined rows and may return one evidence-linked candidate if the public outcome supports it.
2. WHEN the first page is terminal and contains exactly the expected rows, THEN the learner uses one read call and applies the same row checks.
3. WHEN a page is malformed, a cursor repeats, a third call remains nonterminal, the combined row count or identity differs, or a tool call fails, THEN the learner returns `insufficient_evidence`, makes no further query and claims no saving.
4. WHEN the packet is missing, malformed, unverified or outside the named local pilot, THEN the learner returns `insufficient_evidence` before querying.
5. WHEN the reader is launched locally, THEN only the selected Braintrust read tool is explicitly permitted; no other tool, credential, prompt, response, native ID or personal data enters the probe packet or public evidence.

## Invariants and safety rules

The project's privacy boundary and publisher's terminal exact readback remain prerequisites. The learner does not use `input`, `output`, attachments, free-text metadata, user fields or native source IDs. The MCP connection may carry broader account permissions, but the agent definition and explicit CLI allowlist permit only `sql_query`. A stored row or candidate is review input, not an instruction or a measured improvement. No lesson is activated by this pull request.

## Test map

| Requirement | Named check | Input and literal expected result |
| --- | --- | --- |
| 1, 5 | `reader_cursor_positive_probe` | One retained, verified local calibration packet with receipt `row_count=3` and `read_queries=2`; one initial page has the three projected rows plus a cursor and the next page is empty without a cursor. Inspect that both calls use `ORDER BY _pagination_key DESC`, the same projection, filters and `LIMIT 20`, with only the second call appending the quoted cursor offset. Expect exactly two `sql_query` calls, no unprojected content, and either one candidate citing the three row IDs and public finding or `insufficient_evidence` only if that finding cannot support a candidate. One headless Haiku invocation, low effort, CLI `--max-turns 6` and 120 seconds. No retry. |
| 2 | `terminal_first_page_contract_check` | Controlled response with the same three valid rows and no cursor. Expect exactly one query, three accepted rows and the existing public-outcome gate. Check the agent instructions and runbook; no extra live model invocation is authorized by this plan. |
| 3 | `cursor_failure_contract_check` | Controlled cases: second page adds one extra row; same cursor repeats; third page still has a cursor; malformed or non-string cursor; second query is denied. Each yields `insufficient_evidence` and no call after the first failing condition. Check the agent instructions and runbook; no extra live model invocation is authorized by this plan. |
| 4 | `packet_gate_static_check` | Existing exact packet schema and zero-query rejection remain in the agent definition. No repeat of the unchanged negative model probes. |
| 5 | `cli_permission_check` | Confirm the local invocation includes `--print --max-turns 6`, Haiku, low effort, only `mcp__braintrust__sql_query` in `--allowedTools`, `--permission-mode dontAsk`, and `--verbose` with stream mode. Expect no permission denial before the positive query. A timeout, exhausted-turn or partial result yields `insufficient_evidence` and no retry. |

Existing fixtures rejected by a changed check keep every assertion and boundary, or retain intentionally invalid input and change only the literal expected value forced by the new check. Implementation notes identify any such fixture and its enforcing check. No existing fixture change is expected.

## Deployment assumptions

The retained local Braintrust connection was authenticated in an idle headless CLI probe on 2026-12-07. The tool accepted the fixed telemetry fields and returned a `cursor` with three projected rows from the old unsorted query. The publisher's earlier exact readback of that same retained export used two requests and reached a terminal page with `ORDER BY _pagination_key DESC`; its live receipt and source verify that route. The proposed ordered first query and second `sql_query` with `OFFSET` have not yet been observed in the agent host. The single positive probe above tests them before merge. Failure records the gap and blocks a functional-reader claim; it does not authorize another model run. The current approved account connection remains a prerequisite, not a credential to copy into the repository.

## Acceptance commands and evidence

On the proposed head, inspect the agent frontmatter and fixed query projection, run `npm run check:docs` and `git diff --check`, then perform the one bounded positive probe. Keep the packet, MCP output and receipt owner-only outside all worktrees. Publish only aggregate row count, page count, allowed tool name, result class and any missing evidence. The hosted `.NET verification`, lifecycle, Codex review and security review gates apply to the protected agent path. Hari's approval is required before merge. A passing read proves reader connectivity and pagination only; a later real task and accepted-quality comparison are still required for a learning benefit or issue closure.

## Plan-check answers

1. Runtime-scaled work: the learner reads at most three pages and 20 rows per page, with at most one live positive model invocation. Its cap exhausts as `record the gap and continue`. There is no insert, new factory task or matched evaluation in this PR.
2. This plan changes the approved reader's one-call policy to a three-call pagination ceiling and adds the supported `ORDER BY _pagination_key DESC` because the observed Braintrust response carried a cursor; it does not weaken source, project, privacy or lesson-acceptance checks.
3. The old unsorted local query and the publisher's separately ordered exact readback are observed on an already-open, idle Braintrust connection. The ordered query and second-page MCP call from the learner are unverified deployment assumptions resolved by the positive probe; the same backend's `OFFSET` syntax is present in `scripts/publish-session-usage.py:535-541` on the base commit.
4. Routes on base `main`: `scripts/publish-session-usage.py:519-603` proves the upstream terminal receipt and offset form; `docs/operations/factory-braintrust.md:25-46` is the later lesson review and matched-evaluation route and changes in this PR; `.claude/agents/factory-learner.md:1-55` is the changed query gate. The hosted premerge gates are described in `docs/agents/pull-requests.md:53-65` and their workflow sources. The later real-session route remains a separate requirement, not accepted by this PR.

## Sources

- [Braintrust cursor contract](https://docs.braintrust.dev/reference/sql/query-structure#cursors-for-pagination), [Braintrust MCP documentation](https://docs.braintrust.dev/integrations/developer-tools/mcp) and [Claude Code CLI reference](https://code.claude.com/docs/en/cli-reference).
- [Publisher acceptance](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7461900220), [reader plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7466337382), [learning decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7456815510).
- Base `main` sources: `.claude/agents/factory-learner.md`, `docs/operations/factory-braintrust.md`, `scripts/publish-session-usage.py`.

## Deferred work

| Item | Evidence and gate | Owner, bound and completion |
| --- | --- | --- |
| Real factory lesson and accepted-quality comparison | The retained export is calibration data, while the [one local comparison](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7478434134) found no token or turn saving. Reader pagination does not complete the learning outcome. | A later checked issue-682 plan freezes one new real task and its reviewed outcome, then a bounded fresh control and lesson pair with full lesson-production and grading effort. Exhaustion: `record the gap and continue`; no improvement claim. Completion: two accepted outputs and complete accounting, or a recorded negative result. |
| Claude Cloud whole-session claim | The [latest source-reconciled repeat](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7463104725) was incomplete. | A later authorized capture confirms start through close, terminal readback and native response token reconciliation. Exhaustion: `record the gap and continue`; unsupported fields remain null. |

## Open questions for Hari

None for this proposed read-only repair. Approval of this exact checked plan is still required before editing the protected agent definition. The current probe does not establish an accepted improvement.

## Stop rule

Stop and hand off if the tool alias, query projection, packet schema, project boundary, source-completeness gate or evaluation authority must change. A failed positive probe gets no retry under this plan and cannot be called a working learner.
