# Claude Cloud integral token metric compatibility contract-grade plan

The first hosted qualification stopped at the ready check with an incomplete receiver. A fresh idle local Claude Code probe then emitted whole-number token counters in `asDouble`, which the merged receiver rejects. This pull request accepts that native shape without changing the whole-session evidence gate.

Revision: R1. Date: 2026-12-06. Base `main`: `a272a2cfca1d3eb15642b61135850336eff62290`. Pull request name: **Claude Cloud integral token metric compatibility**. Plan branch: `codex/682-plan`.

## Goal and authority

The [backend and learning decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7456815510) requires routine Braintrust evidence and an accepted-quality reviewed lesson comparison before closing the factory telemetry issue. The [failed hosted qualification and local diagnosis](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7464707181) establish a local format mismatch, not the exact cause of the hosted failure. The [approved token-category plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7463539105) rejected `asDouble` and spent its one-chat cap. This plan changes that one contract and seeks a separately approved bounded repeat. It does not reclassify the failed capture.

## Scope

One pull request may change only `.claude/hooks/factory-telemetry.py`, `.claude/hooks/tests/test_factory_telemetry.py`, and `docs/operations/factory-braintrust.md`. No other hook, setting, workflow, publisher, source collector, result, verdict, lesson or secret changes. Estimate dated 2026-12-06: 35 to 80 changed lines in three files, based on the existing metric parser, boundary test and runbook. This is an estimate, not a cap.

## External contracts

For a `claude_code.token.usage` cumulative point, the receiver accepts exactly one numeric value member: the existing `asInt` contract, or `asDouble` as a decoded JSON number that is finite, not a boolean, integral in its decoded value and in the inclusive range `0..10**12`. It converts an accepted double to an integer before updating private state. It rejects both members present, neither member present, a fractional decoded double, negative value, nonfinite value, value above `10**12`, string double, boolean double, or malformed value. The existing integer bound remains `0..10**12`. A wire decimal rounded to a whole float by Python JSON decoding follows that decoded-value rule; this contract does not claim lexical decimal integrality. Unknown metrics remain ignored, including cost metrics. Metric dimensions, session hash, cumulative temporality, monotonicity, times, series identity, freshness, receipt, privacy and Braintrust projection remain as on base `main`.

The existing `/v1/metrics` route returns HTTP 200 with `{}` for a valid envelope and HTTP 400 plus `counts.incomplete=true` for a rejected token point. No raw OTLP payload, prompt, response, path, user identity, credential or metric attributes are retained or forwarded. The safe integer value alone enters private state and, on successful close, the existing sanitized token log projection. The runbook states this two-representation rule and makes clear that the [earlier failed capture](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7464707181) remains incomplete.

## Numbered requirements

1. WHEN a cumulative token point contains an eligible `asDouble`, THEN the receiver normalizes it to the same integer count as an equal eligible `asInt`, with the same series and segment contribution.
2. WHEN a token point has no single eligible value member, THEN the receiver rejects the request, marks its segment incomplete, and makes no verified token claim.
3. WHEN the compatibility change merges, THEN the control session may run only the bounded fresh hosted qualification described below after a decision approving its cap and named delivery risk. A failure keeps `complete_session=false` and accepted totals `null`; it never qualifies the earlier attempt.

## Invariants and safety rules

The existing 2 MiB request, 400 metrics-request, 128 series, 1,000 row, 20 MiB spool, 30-minute segment and 15-second close bounds remain. Each bound exhausts as `record the gap and continue` with independent work. The 20 final token rows bound remains. Trace, API-log, native response, submitted-input, parent-child, cross-segment, terminal and Braintrust readback checks stay required. No model request, live service insertion or environment change occurs before merge and explicit approval of the new hosted check. The existing privacy boundary is unchanged. A changed fixture keeps every assertion and boundary it exercises; an invalid-input fixture keeps its invalid input and exact expected failure. The implementation notes list each fixture adjustment and the enforcing check for cold and Codex review.

## Test map

| Requirement | Named test | Input and literal expected result |
| --- | --- | --- |
| 1 | `test_cumulative_series_and_caps` | Native-shaped point with only `asDouble=2.0`, followed by same key/start `asInt="4"`, yields a final contribution of integer `4`, not `6`. `asDouble=0.0` and `asDouble=1000000000000.0` each pass at their boundary. Existing asInt series and reset assertions remain. |
| 2 | `test_metric_shape_boundaries` | Points with both `asInt` and `asDouble`, neither, `asDouble=2.5`, `-1.0`, `1000000000001.0`, `true`, `"2"`, NaN and positive infinity each fail `ValueError`; the route returns HTTP 400 and `counts.incomplete=true` for a rejected request. Wire decimal `2.0000000000000001`, decoded by Python to float `2.0`, follows the decoded-value rule and passes as integer 2. Existing missing/duplicate dimension, session, time and request-size boundaries remain. |
| 1, 2 | `test_token_metric_allowlist_and_privacy` | A valid `asDouble=2.0` token point and unrelated cost metric produce only integer `2` in private token state and its sanitized final log. Existing private sentinels do not appear in any persisted or forwarded projection. |
| 3 | `docs_runbook_reconciliation_review` | The runbook names the integral-double rule, existing completeness checks and the bounded post-merge repeat; an incomplete first attempt stays incomplete. |

## Deployment assumptions

Two local native-format probes used fresh idle Claude Code v2.1.337 calls and an in-memory loopback receiver. Four observed `claude_code.token.usage` points had `asDouble` present, `asInt` absent and integral values. The merged parser rejected that shape. The local probes do not establish what request failed in the hosted attempt, whether hosted token metrics arrive after the correction, whether the final metric arrives before close, or whether Braintrust stores its sanitized rows. These hosted behaviors are the named risk under Open questions for Hari.

After an approval naming this plan revision and the risk, and after the pull request merges, the control session may restore `OTEL_METRICS_EXPORTER=otlp` in the existing dedicated `telemetry-682-probe` environment and independently verify the other metric settings and the ready receipt. It uses one fresh idle, single-repository Claude Cloud chat from `main`. It makes one short read-only factory request with one child, obtains the native terminal result, sends one `/clear`, and checks at most two segments and 20 exact-run Braintrust reads. The existing runbook's native submitted input, root and child response, trace/API-log, metric group, cross-segment, terminal and readback predicates all apply. The cap's exhaustion action is `record the gap and continue`: no second chat or task, no Braintrust insert retry and no lesson comparison on failure. The control session records only aggregate counts, read count and `complete_session` status on the issue. On failure it leaves accepted token totals null and restores the metric exporter to `none` in the dedicated environment. A passed fresh idle check does not establish behavior under arbitrary load or later Claude versions.

## Acceptance commands and evidence

Before a pull request, run `python3 -m unittest discover -s .claude/hooks/tests -p test_factory_telemetry.py`, `npm run check:docs` and `git diff --check`. The tests use synthetic OTLP and mocked Braintrust transport. They must pass all old assertions and the added boundary cases. Apply docs/agents/pull-requests.md rule 8 cold review before the non-backup push. Then require the repository's hosted final-head checks, Codex review and security review, and Hari's protected-path merge gate. A post-merge live check is required before a complete Cloud capture claim or any lesson trial, not to merge the source fix.

## Plan-check answers

1. Runtime-scaled work: the existing receiver limits above stay capped. The new hosted check is one chat, one task, one child, one `/clear`, two segments and 20 reads, all exhausting as `record the gap and continue`; it needs a new approval because the earlier one-chat cap was spent.
2. This plan widens only the token value representation. It leaves all earlier completeness and privacy checks as strict as the approved parent plan.
3. The local fresh idle probe establishes the `asDouble` field shape and parser rejection. Hosted delivery, close timing and readback are deployment assumptions; the new live risk is open until Hari accepts it by name.
4. On base `a272a2cfca1d3eb15642b61135850336eff62290`, `.claude/hooks/factory-telemetry.py:412-440` owns the token parser and `:1067-1129` routes metric failures to incomplete status; this PR changes the former and retains the latter. `.claude/hooks/tests/test_factory_telemetry.py:82-102,225-326` owns the affected fixtures and boundaries; this PR changes them. `docs/operations/factory-braintrust.md:25-65,115-170` owns environment setup and live reconciliation; this PR amends it. The unchanged route to hosted checks is docs/agents/pull-requests.md "Verification gates" and `.github/workflows/dotnet-verification.yml` on base `main`. The post-merge Braintrust readback is a deployment assumption, not established by unit tests.

## Sources

- [Failed hosted qualification and independent local probe](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7464707181).
- [Merged hook](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/a272a2cfca1d3eb15642b61135850336eff62290/.claude/hooks/factory-telemetry.py), [merged tests](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/a272a2cfca1d3eb15642b61135850336eff62290/.claude/hooks/tests/test_factory_telemetry.py), [merged runbook](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/a272a2cfca1d3eb15642b61135850336eff62290/docs/operations/factory-braintrust.md).
- [Backend and learning decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7456815510), [approved previous metric plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7463539105).

## Deferred work

The reviewed lesson trial, routine real-session local publication and after-helper paired comparison remain issue-closure gates under the [previous plan's Deferred work](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/1c65c88c11cc71eaac6b24930424925f1c38d314/items/682/plan-claude-cloud-token-metrics.md). The prior plan gives their evidence, responsible successor, stage, cap, exhaustion and completion. This compatibility PR does not execute or waive them. The unsupported Codex Cloud and Antigravity Remote Agent paths remain with their follow-up issues under the [scope decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7437715356).

## Open questions for Hari

Approve or reject one new hosted qualification after this PR merges, accepting by name that the corrected fresh idle Cloud environment may still reject a different metric shape, omit final metrics, close before a final metric, or fail Braintrust readback. The earlier approval accepted the same class of delivery risk for one chat but its cap was consumed. This new plan cannot reuse that approval. Failure stays incomplete with null accepted totals and no repeat or lesson trial.

## Stop rule

If implementation needs a different metric shape, category, privacy boundary, receipt field, cap, live run or file scope, stop and hand off under AGENTS.md GOVERNANCE "Handoffs". Do not infer the hosted rejection's exact cause from the local probe.
