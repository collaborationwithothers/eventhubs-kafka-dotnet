# Braintrust factory lesson reader contract-grade plan

The factory already publishes sanitized local session summaries to Braintrust, but no factory agent reads them to propose a lesson. This pull request adds a read-only Claude Code agent for that job and a procedure for reviewing and testing its proposals. A proposal is not an improvement until a later accepted task uses fewer total tokens or turns at equal quality.

Revision: R2. Base `main`: `f302391cf3ee02c61292ab29344d8e6695ab578b`. Pull request name: **Braintrust factory lesson reader**. Plan branch: `codex/682-plan`. Estimate dated 2026-12-06: two files and 90 to 150 changed lines, based on the existing agent definitions and Braintrust runbook. This is an estimate, not a cap. R2 pins the local row and query contract, positive-path checks, cloud tool alias, and actual verification route in response to the [R1 check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7466443077).

## Goal and authority

The [backend and learning decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7456815510) requires routine Braintrust evidence and a reviewed lesson comparison. The [local publisher acceptance](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7461900220) proves exact remote readback for three closed calibration exports, but none is a real factory task or a lesson saving. The [latest Claude Cloud receipt](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7466074886) is incomplete. This plan establishes the read and proposal half of the loop on verified, metadata-only Braintrust rows. It preserves the gates for real-session evidence and the later comparison.

## Scope

One pull request may add `.claude/agents/factory-learner.md` and update `docs/operations/factory-braintrust.md`. It changes no capture hook, exporter setting, credential, workflow, session collector, publisher, verdict, expected outcome or result. The agent definition is a Claude Code pilot, not a claim that the same definition runs in Codex or Antigravity. Existing local Codex and Claude MCP configuration is outside this pull request; hosted Claude connector authorization is a deployment prerequisite.

## External contracts

The project agent is named `factory-learner`. Its frontmatter description calls for proactive use only after a local factory task has a verified Braintrust readback and a reviewed public outcome. Its `tools` allowlist contains exactly `mcp__braintrust__sql_query` for the local registration and `mcp__Braintrust_MCP__sql_query` for the observed Claude Cloud connector. It invokes only the one that resolves in the current host; if neither resolves, it has no usable tool and must fail to launch. It has no shell, file read, GitHub write or Braintrust write tool. Its `maxTurns` is 4. It uses the configured Braintrust MCP server rather than a new query client. It returns a candidate to its parent. It cannot activate a lesson, alter the factory, or declare a saving.

The parent supplies one sanitized packet with exactly `schema`, `project_id`, `pilot_run_id`, `task_id`, `receipt`, and `reviewed_outcome`. `schema` is `factory-braintrust-lesson-source-v1`. `project_id` is the UUID verified for project `factory-telemetry-pilot` by the existing publisher, without a key or connection-file path. `pilot_run_id` matches `factory-local-[0-9a-f]{32}`. `task_id` matches `[a-z0-9][a-z0-9-]{0,63}`. The `receipt` object contains exactly `status=verified`, `readback_verified=true`, `coverage=whole_session`, `complete=true`, `row_count` in `2..9`, and `read_queries` in `1..15`, copied from a private local publisher receipt. `reviewed_outcome` contains a public issue or pull request link, `accepted` as a boolean, one finding sentence, and a list of public repository source paths. The parent verifies the receipt, project guard, task binding and public source before constructing this packet; the agent treats the outcome as supplied evidence, not an independently verified verdict. An absent field, mismatched source, or non-local adapter yields `insufficient_evidence` with zero queries.

For a valid packet the agent makes exactly one `sql_query` call with this literal template, substituting only validated `project_id`, `pilot_run_id` and `task_id` values. The cloud tool schema also requires `telemetry`. The agent sends only the fixed intent `Read verified factory pilot usage for a reviewed lesson candidate` and the literal `workaround_feedback` value `No workaround used`; neither field contains a prompt, user identity, file path or free-form task text. The premerge probe verifies that the discovered schema admits these exact values. If it does not, the agent makes no row query and the plan is revised and checked before use.

```sql
SELECT id, span_id, span_parents, metadata.task_id, metadata.kind,
       metadata.role, metadata.adapter, metadata.coverage, metadata.complete,
       metadata.usage.model_steps, metadata.usage.user_requests,
       metadata.usage.input_tokens, metadata.usage.output_tokens,
       metadata.usage.cached_input_tokens,
       metadata.usage.cache_write_input_tokens,
       metadata.usage.reasoning_output_tokens
FROM project_logs('<project_id>', shape => 'spans')
WHERE metadata.pilot_run_id = '<pilot_run_id>'
  AND metadata.task_id = '<task_id>'
LIMIT 20
```

The query never selects `input`, `output`, attachments, free-text metadata, user fields, raw resource attributes or native source IDs. The agent requires exactly `row_count` returned rows, one `kind=session`, and `row_count - 1` `kind=agent` rows. It rejects duplicate row IDs, missing or extra rows, a non-local adapter, a false `complete` value, an unexpected field or value type, or a result marked truncated. Its one-call cap exhausts as `record the gap and continue`. It returns `insufficient_evidence` for any such result or query failure. A valid result can support one candidate lesson only when the supplied outcome identifies a concrete reviewed failure or delay. The candidate includes the public outcome link, returned Braintrust row IDs, observed usage with nulls preserved, a falsifiable change, an injection point for a later fresh agent, and an equal-quality check. The proposal is review input, not an instruction to change code or governance.

The runbook records the review sequence: verify source completeness and exact Braintrust readback; supply the packet; invoke the reader; independently inspect the cited public repository sources; approve or reject the lesson; freeze one comparable task packet and grading rubric; run a control and a lesson arm with fresh agents on the same source revision and model; count all model input, output, cache and reasoning tokens where native sources provide them, human requests and revisions, and the effort to produce and review the lesson; accept a saving only when both outputs pass the same quality bar and the complete total is lower on the chosen metric. Any incomplete field remains `null`, and a failed or negative comparison leaves the lesson opt-in.

## Numbered requirements

1. WHEN a verified local-publisher run and reviewed public outcome packet are supplied, THEN the agent uses only one of the two named `sql_query` aliases to return one bounded, evidence-linked candidate lesson. The parent session performs any repository file reads and public source checks.
2. WHEN the run lacks a terminal Braintrust readback, a complete source receipt, or unambiguous project scope, THEN the agent returns `insufficient_evidence` and does not infer a lesson or token saving.
3. WHEN a candidate lesson is reviewed, THEN the runbook requires a frozen matched comparison, accepted-quality grading and full-loop token and turn accounting before any improvement claim or routine activation.

## Invariants and safety rules

The Braintrust project, approved privacy boundary and source completeness rules stay unchanged. The agent has no write tool. The runbook sends no prompt text, response text, credential, personal data or private native ID to an issue or model prompt. The agent reads only data from the named pilot project. A project-level OAuth grant can have broader account permissions than this agent's tool allowlist, so a connection is not represented as technically read-only until its effective permissions are verified. No new model comparison is authorized by this source pull request. Each query cap exhausts as `record the gap and continue`; an incomplete source or query stops a lesson claim.

## Test map

| Requirement | Named check | Input and literal expected result |
| --- | --- | --- |
| 1 | `agent_definition_static_check` | Parse frontmatter; `name` is `factory-learner`; `tools` contains exactly the two named `sql_query` aliases and no file, shell or write-capable tool. Inspect the instruction for validated project, run and task filters, the selected metadata fields, fixed telemetry intent, `LIMIT 20`, and one-query maximum. |
| 1 | `reader_verified_local_probe` | On an authenticated connection, supply a sanitized packet for one retained local calibration export whose receipt has exact remote readback and a reviewed public outcome. Require exactly one actual MCP query, the same wrapper and agent row count as the receipt, no prompt or response field, and a candidate with row IDs or `insufficient_evidence` if the reviewed finding cannot support one. The synthetic source cannot establish a real factory saving. |
| 2 | `reader_missing_source_probe` | Supply a packet without a complete receipt in one bounded local agent invocation after MCP authentication; expect `insufficient_evidence` and zero MCP queries. |
| 2 | `reader_invalid_scope_probe` | Supply malformed or mismatched project, run and task fields; expect `insufficient_evidence` and zero MCP queries. Supply a truncated or unexpected result through a controlled test response; expect `insufficient_evidence` and no second query. No Braintrust write occurs in any probe. |
| 3 | `runbook_gate_review` | The runbook names terminal source and remote checks, independent lesson review, a source-frozen task packet, equal accepted-quality grading, full-loop token and turn counts including lesson production and grading, and opt-in status after a negative or incomplete trial. No savings number is asserted in this PR. |

A synthetic positive example fixes the probe's parsing boundary without claiming a stored run. Its packet has `schema=factory-braintrust-lesson-source-v1`, a valid-format synthetic UUID `00000000-0000-4000-8000-000000000000`, `pilot_run_id=factory-local-11111111111111111111111111111111`, `task_id=factory-lesson-smoke`, a synthetic verified whole-session receipt with `row_count=3` and `read_queries=2`, and a reviewed outcome pointing to the [local publisher acceptance](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7461900220) with finding `Zero collected user requests do not establish no human interaction`. The exact query substitutes those three validated identifiers into the template above and returns one `session` row and two `agent` rows, all with `complete=true`, `adapter=claude-local`, unique IDs, and null metrics retained as null. The expected proposal is to require an independent human-request source before claiming a turn saving, with those three row IDs and the reviewed finding as evidence. It does not claim the literal synthetic IDs exist in Braintrust. A controlled response with only two rows, duplicate IDs, an extra field or a truncation marker instead yields `insufficient_evidence` without another query.

Existing fixtures rejected by any new check keep all their assertions and boundary, or, when invalid input is their purpose, retain the input and change only the exact expected result. The implementation notes name each fixture change and its enforcing check; no existing test is expected to change in this agent-definition and runbook pull request.

## Deployment assumptions

Braintrust documents a hosted MCP server with `sql_query`; Claude Code documents project subagent `tools` allowlists. The local Codex and Claude CLIs on this Mac authenticated to the EU MCP URL on 2026-12-06. Hari authorized the existing account in this chat, recorded in [the access decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7466567145). On a fresh idle Claude Cloud connection, the custom connector was active and its tool discovery confirmed `mcp__Braintrust_MCP__sql_query` without reading data. The connector UI lists write tools for the parent account; the child allowlist restricts only the child. The local alias, actual cloud query response shape and `telemetry.workaround_feedback` schema have not been exercised. Before merge, verify one exact query tool on the selected host, inspect its telemetry schema, then run one retained calibration-row probe and the two negative probes. A failed connection or unexpected result is recorded as a gap and authorizes no lesson claim. The source probe is one remote read of an already retained pilot export, with no new factory task or payload access.

## Acceptance commands and evidence

Parse the agent frontmatter and run `npm run check:docs` and `git diff --check` before the cold review. The static check and bounded MCP probes must pass on the reviewed head. The hosted `.NET verification`, `Lifecycle verification`, Codex review gate and Codex security review then apply because `.claude/agents` is not a documentation-only path. `.claude/agents/factory-learner.md` is Hari-only; `docs/operations/factory-braintrust.md` is not. Hari's approval is required for the protected path under AGENTS.md GOVERNANCE "Merge rule". The merged agent is a proposal tool. A separate approved execution plan and complete real task evidence gate any lesson saving claim and issue closure.

## Plan-check answers

1. Runtime-scaled work: the positive probe uses one retained export and one reader query of at most 20 rows; each negative probe uses one invocation and either zero queries or one controlled result, with no repeat. Exhaustion is `record the gap and continue`. This plan runs no matched model evaluation or live workflow.
2. This plan tightens no prior capture predicate. It carries forward the approved completeness and privacy rules and adds a read-only proposal step.
3. The hosted connector was active and tool discovery confirmed `mcp__Braintrust_MCP__sql_query` on a fresh idle Cloud session. The local alias, exact cloud query response and telemetry field shape remain deployment assumptions covered by the premerge probe. Hari chose the existing account in chat on 2026-12-06; [the access decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7466567145) records its broader effective permissions.
4. On base `main`, `scripts/publish-session-usage.py:239-289,519-619` defines the local row shape and verified exact-readback route; `docs/operations/factory-braintrust.md:1-58,93-148` owns the capture and completeness procedure; `.claude/agents/plan-checker.md:1-15` shows the repository's agent-definition location and frontmatter; `.claude/settings.json:4-18` shows Claude project configuration. The new agent reads Braintrust MCP rather than calling those scripts. The hosted checks are defined in docs/agents/pull-requests.md "Verification gates" and `.github/workflows/dotnet-verification.yml`. Real-session capture and accepted comparison are later deployment gates, not established by this PR.

## Sources

- [Braintrust MCP tools](https://docs.braintrust.dev/integrations/developer-tools/mcp), [Braintrust access control](https://docs.braintrust.dev/admin/access-control), [Claude Code subagents](https://code.claude.com/docs/en/sub-agents), [Claude cloud connectors](https://code.claude.com/docs/en/mcp).
- [Local publisher acceptance](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7461900220), [backend and learning decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7456815510), [latest incomplete Claude Cloud capture](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7466074886).

## Deferred work

| Item | Evidence, reason and gate | Owner, stage, bound, exhaustion and completion |
| --- | --- | --- |
| Claude Cloud forwarding repair | The latest receipt has three pending batches and no remote readback. This blocks a Cloud complete-session claim and issue closure, but the local publisher already proves the independent read path. | A separate checked issue-682 plan and implementation diagnose the failed batch without publishing payloads, then one newly authorized bounded postmerge capture proves drain and exact readback. On failure: `record the gap and continue`, accepted totals null. |
| Real factory lesson trial | The three stored local calibration exports are synthetic and cannot prove improvement. The reader definition cannot grade its own proposal. This blocks issue closure, not the read-only agent PR. | A separate checked issue-682 plan freezes a new real task, one source capture and one control/lesson pair with a bounded number of revisions and a blind quality check. On exhaustion: `record the gap and continue`; no improvement claim. Completion is two accepted outputs and full-loop usage accounting or an explicit negative result. |
| Routine capture outside Claude Cloud | The local publisher is manually invoked after close; Codex Cloud and Antigravity Remote Agents remain in follow-up issues under the scope decision. Routine supported local use blocks issue closure. | A later checked plan uses the verified publisher on one real factory session per claimed local route, each with complete receipt and terminal Braintrust readback. On a failed route: `record the gap and continue` and leave that route unverified. Codex Cloud and Antigravity Remote Agents remain with issues 734 and 735. |

## Open questions for Hari

None. The [access decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7466567145) records Hari's existing-account choice. The premerge probe stops on missing tool, unsupported telemetry schema or row mismatch. The hosted connector is active but has not queried a pilot row. The parent account is not read-only. No key goes in the repository.

## Stop rule

Stop and hand off if the MCP tool name, access boundary, query contract, source-completeness gate, file scope or evaluation authority must change. Do not treat a stored row, a proposed lesson or an HTTP acknowledgement as an accepted improvement.
