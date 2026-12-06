# Claude Cloud source reconciliation repeat contract-grade plan

The first closed Claude Cloud factory trace reached Braintrust but left model requests unmatched. A later diagnostic launched the chat title as its first request and never reached a final answer. This pull request adds a precise UI launch and close procedure, then qualifies one fresh read-only factory session without excluding unexplained usage.

Revision: R2. Date: 2026-12-06. Base main commit: `6a91cbc0b90bfba64cf01cd45ea0c0c1a18694d3`.

## Goal and authority

The [factory backend and learning goal](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7456815510) requires real supported factory capture and an accepted-quality lesson comparison with complete accounting before this issue closes. The [hosted scope decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7437715356) moved Codex Cloud and Antigravity Remote Agents to separate issues. The [closed Claude Cloud result](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7458017606) matched ten native responses but left four model spans unmatched, including two logless interaction spans with measured tokens. The [later diagnostic result](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7459554273) used a CLI description as the first request, produced no required one-child final answer, and consumed its one-attempt cap. The [merged local publisher](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/795) establishes exact Braintrust readback for retained local calibrations; it does not reconcile Claude Cloud.

This plan authorizes a new, separately bounded attempt. It changes no earlier result or cap. Its purpose is to learn whether the current query-source projection and native record route can account for every response. A failed attempt remains evidence, not a saving.

## Scope

One pull request changes only `docs/operations/factory-braintrust.md`, appending the subsection below after `## Interpret model query sources`. It changes no hook, collector, publisher, workflow, source adapter, authority rule, expected outcome, verdict, result or secret. It opens no new service or agent integration. The post-merge attempt is read-only and uses one fresh Claude Cloud chat in the existing `telemetry-682-probe` environment, one status request, one task request, one child, one `/clear`, and at most two capture segments. No scenario workflow or Azure run is authorized.

Estimate dated 2026-12-06: 35 to 65 changed lines in one Markdown file, based on the literal procedure and its bounded evidence table below. This is an estimate, not a cap.

## External contract and literal runbook text

Append this subsection to `docs/operations/factory-braintrust.md` after its current query-source section. Keep the existing historical instructions and failed-attempt record intact.

### Repeat the closed-session source check

> The earlier query-source diagnostic used a command-line description as the first chat request and did not complete its task. For this repeat, open the new-session screen at `claude.ai/code`. Select exactly this repository at `main` and `telemetry-682-probe` before sending a message. Use a single-repository chat outside a Claude Project thread. Do not launch with `claude --cloud <description>`: its description is submitted as a request and is not the frozen task below. Do not reuse a prior chat or a run ID. If the UI cannot show the selected repository, ref and environment before the first message, stop without sending a message and consume the one attempt.
>
> First send only: `Run python3 .claude/hooks/factory-telemetry.py status and report its JSON. Make no file change, GitHub write or workflow dispatch.` Require `status=ready`, both readiness flags true, the source commit equal to the independently observed `main` commit, and a new run ID. Independently hash the hosted session ID using the runbook's existing normalization and compare it with the receipt. A failed ready check consumes the attempt; send no task request.
>
> If ready, send this one task request in the same chat: `Read docs/agents/factory.md under Outcome responsibility. Delegate one child to read docs/operations/factory-braintrust.md under Qualify a closed native session. Give the relevant source line from each and one concrete conclusion. Do not edit files, post to GitHub or dispatch a workflow.` Require the root's final answer and one child completion before `/clear`. Do not send a chat title or duplicate the task text inside a message. The status request and task request are separate submitted requests; neither a hook callback nor `/clear` is inferred to be a distinct human request without native evidence.
>
> After the final answer, send `/clear` once. In the new native conversation, run `python3 .claude/hooks/factory-telemetry.py receipt` before any other task. Keep the old session transcript and saved result records, the launch record and all exact run IDs private. Require `complete_local=true`, `terminal_reason=clear`, no capture gap or rejected batch, and zero pending batches. A second segment is allowed only for one observed restart; retain both segment run IDs.
>
> Read the old native transcript and result records through the supported session-scoped route. Read the Braintrust rows for every exact segment run ID with a terminal cursor traversal, at most 20 query requests across the attempt. Compare every stored `claude_code.llm_request` span with native response IDs, API request log IDs, model, parent chain and input, output, cache-read and cache-creation counters. Keep every trace-only span and its measured tokens in a separate subtotal; report its `query_source_safe` value or null and `factory.query_source_state`. A label alone never proves that a span is auxiliary, authorizes discarding it or changes the accepted model-step definition. Require an independently supported reconciliation for every span before `complete_session=true`. If any model span, final root response, submitted input, child link, terminal event, segment drain or exact remote row is missing, report `complete_session=false` and unknown totals as null.
>
> Record on the factory telemetry issue only the checkout commit, aggregate row counts and token buckets, matching and unmatched counts, observed query-source labels or null, source completeness, measured query count and the specific unresolved join. Do not publish prompts, response text, file contents, native session IDs, Braintrust run IDs, credentials, private paths or personal data. The result qualifies this one idle chat only. Do not begin a lesson comparison unless a separately checked plan authorizes it and complete accounting is established.

The official [Claude Cloud environment guide](https://code.claude.com/docs/en/cloud-environments) says the environment selector is available before a new chat's first message and describes the supported cloud surfaces. The existing [hook settings](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/6a91cbc0b90bfba64cf01cd45ea0c0c1a18694d3/.claude/settings.json#L6-L71) cover startup, prompt submission, stop and end. The [runbook on main](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/6a91cbc0b90bfba64cf01cd45ea0c0c1a18694d3/docs/operations/factory-braintrust.md#L78-L113) defines the ready and closed receipts and the previous source check. The new text is a procedure, not a claim that this repeat succeeded.

## Numbered requirements

1. WHEN the runbook changes, THEN it pins the UI launch, exact repository/ref/environment and the two literal submitted requests before the live attempt. WHEN the selector is unavailable or ready evidence fails, THEN the single attempt is consumed and no task is submitted.
2. WHEN the task completes, THEN require the root final answer, one child, the old native terminal, both source and Braintrust records and exact remote readback for at most two segments. WHEN any is absent, THEN report the session incomplete and retain measured partial evidence without replacing unknowns.
3. WHEN model spans and usage are reconciled, THEN include every stored model span in the inventory and compare response, log, parent and token identities. WHEN a trace-only span has a plausible query-source label, THEN keep it separate until an independent source explains its role. Never subtract its tokens to make totals match.
4. WHEN reporting the result, THEN publish only the bounded aggregate evidence and no private content, identifiers, credential or cost. A failed attempt records the gap and continues with independent work; it grants no retry.

## Invariants and safety rules

The telemetry issue remains open. The prior failed attempt and the first closed run remain unchanged. No workflow dispatch, Azure credentials, prompt or response content, personal data or monetary measurement is added. Native submitted requests, model responses and hook callbacks remain separate measures. A readback HTTP acknowledgement is not remote storage proof. The operator cannot infer source completeness from a query-source label alone.

If the documentation check rejects an existing fixture, retain its assertions and boundary while correcting only the fixture, or retain intentionally invalid input and update only its exact expected result. Record any such change in the pull request notes. No test is loosened or removed.

## Test map

| Requirement | Check | Literal result and boundary |
| --- | --- | --- |
| 1 | `runbook_launch_review` | The new subsection contains the exact two request texts, the UI selector precondition, no CLI description launch, and failure consumes the one attempt. One repo, one ref, one environment, one status request and one task request are explicit. |
| 2 | `runbook_close_review` | It names one final root answer, one child, one `/clear`, at most two segments, `complete_local=true`, terminal `clear`, zero pending batches and exact terminal Braintrust cursor traversal. Missing any gives `complete_session=false`. |
| 3 | `runbook_reconciliation_review` | It retains all model spans and separate trace-only token subtotal; response IDs, API request IDs, model, parent chain and four token buckets are checked. A preserved, absent or rejected query-source state alone never changes completeness. |
| 4 | `runbook_privacy_review` | Public evidence contains aggregate counts and source commit only. The text excludes prompt/response bodies, file contents, native/session/run IDs, credentials, paths, personal data and cost. |
| 1-4 | `npm run check:docs` and `git diff --check` | Both exit zero. Changed runbook has no new advisory warning; warnings in unchanged files are dispositioned in the pull request. |
| 2-4 | `one_postmerge_qualification` | One fresh idle chat, one status request, at most one task request, one child, one `/clear`, at most two segments and 20 exact-run read queries. Record `complete_session=true` only after every required join; otherwise `false` with unknowns null. No second attempt is authorized. |

## Deployment assumptions

The existing hook's prior closed qualification was observed in a fresh idle single-repository hosted chat, not under load. It proved local drain and Braintrust storage but not complete model-source reconciliation. The failed later diagnostic was started through the CLI and did not finish; it does not test the new UI route. On 2026-12-06, a read-only preflight in this account's authenticated Claude Code new-session screen selected `telemetry-682-probe` and observed the environment, `collaborationwithothers/eventhubs-kafka-dotnet` repository and `main` branch displayed together before any prompt. No message was sent and no session was launched. This settles selector availability at preflight time only. The live attempt rechecks selection and capture readiness; a missing selector or native source consumes that attempt and makes no success claim. The response inventory remains a runtime diagnostic with an explicit incomplete result if any join fails. No new deployed code or package is assumed by this documentation pull request.

## Acceptance commands and evidence

Before opening the pull request run `npm run check:docs` and `git diff --check`; inspect the rendered changed runbook for the literal text above. Complete the required cold review and then the hosted documentation and `.NET verification` checks, Codex review and merge rule on the final head. The post-merge qualification posts only the aggregate result to issue #682 with a link to the merged runbook and records the one-attempt cap and measured query count. A failed attempt does not authorize repeating it.

## Plan-check answers

1. Runtime work is capped at one UI chat, one status request, one task request, one child, one `/clear`, two segments and 20 exact-run Braintrust queries. Exhaustion action is `record the gap and continue` with independent work only. The plan authorizes no model evaluation or lesson trial.
2. This new plan repeats the exhausted source diagnostic with a different launch path and explicit post-close joins. It changes no earlier contract or collector source semantics. It is stricter than the earlier runbook only by requiring the documented UI selector and terminal cursor traversal to prevent the observed failure.
3. The actual UI selection and source rows are runtime facts not established on main or by this documentation edit. The first message checks readiness before the task. Failure is an incomplete result under the one-attempt cap, not an assumed successful deployment. No new runtime code is part of the pull request.
4. On base `6a91cbc0b90bfba64cf01cd45ea0c0c1a18694d3`, `docs/operations/factory-braintrust.md` lines 78-113 owns the old close and query-source procedure; `.claude/settings.json` lines 6-71 invokes the hooks; `package.json` lines 6-8 supplies the documentation command; `.github/workflows/docs-advisory.yml` and `.github/workflows/dotnet-verification.yml` accept documentation changes with their existing pull request triggers; `scripts/session-usage.py` lines 855-916 consumes a versioned source but this plan does not make one. The new text changes only the runbook route. The post-merge Claude Cloud and Braintrust routes remain runtime acceptance checks, with failure preserved as incomplete evidence.

## Sources

- [Factory goal](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7456815510), [hosted scope](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7437715356), [first closed result](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7458017606), [failed later diagnostic](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7459554273), [merged publisher](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/795).
- [Claude Cloud environment guide](https://code.claude.com/docs/en/cloud-environments), read 2026-12-06; [current runbook](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/6a91cbc0b90bfba64cf01cd45ea0c0c1a18694d3/docs/operations/factory-braintrust.md); [current hook settings](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/6a91cbc0b90bfba64cf01cd45ea0c0c1a18694d3/.claude/settings.json); [Braintrust SQL query and pagination](https://docs.braintrust.dev/api-reference/query), read 2026-12-06.

## Deferred work

| Item | Evidence, reason and gate | Owner, stage, bound, exhaustion and completion |
| --- | --- | --- |
| Routine local source production | The [publisher plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7459679846) verifies retained local calibration exports but ordinary local sessions do not produce a whole-session export or assemble its manifest. This blocks routine Braintrust backend use on local paths and issue closure, not this hosted diagnostic. | A subsequent checked plan of issue #682 owns native source production and explicit close for each retained local tool, after this publisher merge. That plan sets its own bounded live tests. Exhaustion: `record the gap and continue` with independent work. Completion: one fresh real factory session per supported local tool closes with a verified Braintrust receipt without operator manifest assembly. |
| Reviewed lesson reuse | The [failed first trial](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7456720747) and [two accepted-quality comparisons](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7454226584) show no saving; the existing exact lesson pilot is not routine. This blocks issue closure but not the diagnostic. | The next checked lesson-delivery plan uses source-hashed independently reviewed text and exact Braintrust fetch. It selects a real task and frozen acceptance rubric before any live pair, counts lesson production, review, grading, both arms and revisions, and activates a lesson only after equal-quality full-loop benefit. This plan authorizes zero lesson trials. Exhaustion: `record the gap and continue` with independent work. Completion: accepted-quality reuse with complete comparative tokens/turns or an honest no-improvement decision. |
| Paired after-helper measurement | The [approved frozen procedure](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/1dbfbe1ff7d9e15ab8377e71bff7703f0dd78abf/items/682/plan-authority-and-usage.md#L313-L329) remains outstanding. It blocks the next efficiency tracker change and issue closure, not this diagnostic. | A separate issue #682 measurement session owns its existing frozen inputs and cap. Exhaustion: `record the gap and continue` with independent work. Completion: paired accepted-quality evidence or a recorded decision changing the gate. |
| Native hosted follow-ups | The [scope decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7437715356) moved Codex Cloud and Antigravity Remote Agents source qualification out of this issue. | [Codex Cloud](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/734) and [Antigravity Remote Agents](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/735) own those paths. They do not block this pull request or issue #682 closure. |

## Open questions for Hari

None. This plan makes no claim that the live source will reconcile. The one bounded attempt produces a result or records the gap without a retry.

## Stop rule

Stop and hand off under AGENTS.md GOVERNANCE "Handoffs" if implementation needs to change a contract, requirement, live cap, privacy boundary or path scope. A failed live attempt leaves `complete_session=false` and does not authorize a second attempt or a lesson trial.
