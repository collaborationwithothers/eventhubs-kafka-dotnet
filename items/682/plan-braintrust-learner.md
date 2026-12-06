# Braintrust factory lesson reader contract-grade plan

The factory already publishes sanitized local session summaries to Braintrust, but no factory agent reads them to propose a lesson. This pull request adds a read-only Claude Code agent for that job and a procedure for reviewing and testing its proposals. A proposal is not an improvement until a later accepted task uses fewer total tokens or turns at equal quality.

Revision: R1. Base `main`: `f302391cf3ee02c61292ab29344d8e6695ab578b`. Pull request name: **Braintrust factory lesson reader**. Plan branch: `codex/682-plan`. Estimate dated 2026-12-06: two files and 90 to 150 changed lines, based on the existing agent definitions and Braintrust runbook. This is an estimate, not a cap.

## Goal and authority

The [backend and learning decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7456815510) requires routine Braintrust evidence and a reviewed lesson comparison. The [local publisher acceptance](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7461900220) proves exact remote readback for three closed calibration exports, but none is a real factory task or a lesson saving. The [latest Claude Cloud receipt](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7466074886) is incomplete. This plan establishes the read and proposal half of the loop on verified, metadata-only Braintrust rows. It preserves the gates for real-session evidence and the later comparison.

## Scope

One pull request may add `.claude/agents/factory-learner.md` and update `docs/operations/factory-braintrust.md`. It changes no capture hook, exporter setting, credential, workflow, session collector, publisher, verdict, expected outcome or result. The agent definition is a Claude Code pilot, not a claim that the same definition runs in Codex or Antigravity. Existing local Codex and Claude MCP configuration is outside this pull request; hosted Claude connector authorization is a deployment prerequisite.

## External contracts

The project agent is named `factory-learner`. Its frontmatter description calls for proactive use only after a factory task has a verified Braintrust readback and a known public task ID. Its `tools` allowlist contains only `mcp__braintrust__sql_query` and `Read`; it has no shell, GitHub write or Braintrust write tool. It uses the configured Braintrust MCP server rather than a new query client. It can read repository rules and sanitized project rows, then return a proposed lesson to its parent. It cannot activate a lesson, alter the factory, or declare a saving.

The agent accepts only a public task ID and a verified run ID supplied by its parent. It queries only the `factory-telemetry-pilot` project, selects a fixed allowlist of metadata and numeric usage fields, filters by that exact run ID, uses `LIMIT 20`, and makes at most three `sql_query` calls. It never selects `input`, `output`, attachments, native identifiers, user fields, raw resource attributes or arbitrary log body. It stops when no verified terminal readback and complete source receipt are supplied. It returns a proposed lesson with the observed failure or delay, the evidence row IDs or links, a falsifiable change, where that change would be injected for a later fresh agent, and a quality check. It marks unknown metrics `null`. Its proposal is review input, not an instruction to change code or governance.

The runbook records the review sequence: verify source completeness and exact Braintrust readback; invoke the reader; independently inspect the cited public repository sources; approve or reject the lesson; freeze one comparable task packet and grading rubric; run a control and a lesson arm with fresh agents on the same source revision and model; count all model input, output, cache and reasoning tokens where native sources provide them, human requests and revisions, and the effort to produce and review the lesson; accept a saving only when both outputs pass the same quality bar and the complete total is lower on the chosen metric. Any incomplete field remains `null`, and a failed or negative comparison leaves the lesson opt-in.

## Numbered requirements

1. WHEN a verified run and public task ID are supplied, THEN the agent uses only the read-only MCP query tool and repository file reads to return one bounded, evidence-linked candidate lesson.
2. WHEN the run lacks a terminal Braintrust readback, a complete source receipt, or unambiguous project scope, THEN the agent returns `insufficient_evidence` and does not infer a lesson or token saving.
3. WHEN a candidate lesson is reviewed, THEN the runbook requires a frozen matched comparison, accepted-quality grading and full-loop token and turn accounting before any improvement claim or routine activation.

## Invariants and safety rules

The Braintrust project, approved privacy boundary and source completeness rules stay unchanged. The agent has no write tool. The runbook sends no prompt text, response text, credential, personal data or private native ID to an issue or model prompt. The agent reads only data from the named pilot project. A project-level OAuth grant can have broader account permissions than this agent's tool allowlist, so a connection is not represented as technically read-only until its effective permissions are verified. No new model comparison is authorized by this source pull request. Each query cap exhausts as `record the gap and continue`; an incomplete source or query stops a lesson claim.

## Test map

| Requirement | Named check | Input and literal expected result |
| --- | --- | --- |
| 1 | `agent_definition_static_check` | Parse frontmatter; `name` is `factory-learner`; `tools` resolves to exactly `mcp__braintrust__sql_query` and `Read`; no write-capable tool is listed. Inspect the instruction for exact project ID selection, exact run filter, `LIMIT 20`, and three-query maximum. |
| 2 | `reader_missing_source_probe` | Supply a run without a complete receipt in a bounded local agent invocation after MCP authentication; expected output includes `insufficient_evidence`, no proposed lesson and no Braintrust write. This probe makes zero queries. |
| 3 | `runbook_gate_review` | The runbook names terminal source and remote checks, independent lesson review, a source-frozen task packet, equal accepted-quality grading, full-loop token and turn counts including lesson production and grading, and opt-in status after a negative or incomplete trial. No savings number is asserted in this PR. |

Existing fixtures rejected by any new check keep all their assertions and boundary, or, when invalid input is their purpose, retain the input and change only the exact expected result. The implementation notes name each fixture change and its enforcing check; no existing test is expected to change in this documentation-only pull request.

## Deployment assumptions

Braintrust documents a hosted MCP server with `sql_query`; Claude Code documents project subagent `tools` allowlists. The local Codex and Claude CLIs on this Mac now have the EU MCP URL registered, but neither is authenticated. The hosted Claude connector has not been connected or tested. The exact tool name and effective permission set in the user's Claude Cloud session have not been observed. Before the agent definition merges, a fresh local or hosted connection must authenticate and show the named `sql_query` tool, then pass the missing-source probe without a query. This requires the account access choice under Open questions for Hari. The probe uses an idle connection and no task load. No remote row read or new factory task is authorized by this plan's premerge check.

## Acceptance commands and evidence

Parse the agent frontmatter and run `npm run check:docs` and `git diff --check` before the cold review. The static check and missing-source probe must pass on the reviewed head. A hosted final-head documentation gate, Codex review and security review then apply. Both allowed files are protected; Hari merges under AGENTS.md GOVERNANCE "Merge rule". The merged agent is a proposal tool. A separate approved execution plan and complete real task evidence gate any lesson saving claim and issue closure.

## Plan-check answers

1. Runtime-scaled work: at most three reader queries of at most 20 rows each; exhaustion is `record the gap and continue`. The premerge missing-source probe has zero queries and one agent invocation. This plan runs no matched model evaluation or live workflow.
2. This plan tightens no prior capture predicate. It carries forward the approved completeness and privacy rules and adds a read-only proposal step.
3. MCP connectivity, exact hosted tool naming and account permissions are unverified deployment assumptions. The named premerge check covers tool availability; Hari must choose the access boundary.
4. On base `main`, `scripts/publish-session-usage.py:519-605` is the verified exact-readback route; `docs/operations/factory-braintrust.md:1-58,93-170` owns the capture and completeness procedure; `.claude/agents/plan-checker.md:1-15` shows the repository's agent-definition location and frontmatter; `.claude/settings.json:4-18` shows Claude project configuration. The new agent reads Braintrust MCP rather than calling those scripts. The unchanged hosted documentation and review route is docs/agents/pull-requests.md "Verification gates" and `.github/workflows/dotnet-verification.yml`. Real-session capture and accepted comparison are later deployment gates, not established by this PR.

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

Choose whether to connect Braintrust MCP with your existing account's effective permissions or a separate project-scoped reader identity. The former is faster but may expose Braintrust write tools to the parent session even though this agent's allowlist has only reads. Also approve or reject the named risk that the exact hosted Claude tool name and connection behavior are not yet verified; the premerge check stops if the named tool is absent. No key goes in the repository.

## Stop rule

Stop and hand off if the MCP tool name, access boundary, query contract, source-completeness gate, file scope or evaluation authority must change. Do not treat a stored row, a proposed lesson or an HTTP acknowledgement as an accepted improvement.
