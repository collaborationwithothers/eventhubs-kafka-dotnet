# Routine Braintrust observation for factory sessions contract-grade plan

The factory already has a Claude Cloud capture hook, a local publisher for Claude Code, Codex and Antigravity, and a Braintrust lesson reader. Their current runbook describes pilot invocations, but the factory lifecycle does not tell a normal session when to use them. This pull request makes the existing verified routes part of the factory handoff without changing their telemetry payloads or treating missing telemetry as a task failure.

Revision: R1. Base `main`: `67acbb0fdcdb034efe8ec98c1414df3c23e107a4`. Pull request name: **Routine Braintrust factory observation**. Plan branch: `codex/682-plan`. Estimate dated 2026-12-07: two documentation files and 45 to 75 changed lines, based on the current factory lifecycle and runbook. This is an estimate, not a cap.

## Goal and authority

The [factory backend and learning decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7456815510) requires routine Braintrust use on supported paths and a reviewed lesson usable by a later agent. The [trace-loss decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7475894916) permits incomplete routine observations but excludes them from exact comparisons. The [merged reader completion](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7497606305) proves bounded pagination on retained local calibration rows, not a real lesson improvement. The [local publisher acceptance](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7461900220) proves exact readback for three retained local adapter exports, not unattended future capture. This plan uses those boundaries and adds no model trial or Braintrust insert.

## Scope

One pull request changes only `docs/agents/factory.md` and `docs/operations/factory-braintrust.md`. In `docs/agents/factory.md`, add one short factory lifecycle rule after the existing session collector paragraph: a factory task on a supported path follows the runbook, and the post-close evidence owner reports Braintrust capture separately after the native session ends. The implementing session's existing handoff names that continuation when it cannot inspect its own closed session. The detailed launch, publish, post-close owner and lesson process belongs only in the runbook, which the factory rule links. In the runbook, add one short `Routine factory use` section near the top, before the existing local publisher procedure.

Do not change `AGENTS.md`, the hook, settings, collector, publisher, reader definition, credentials, environment values, workflows, issue-context helper, scenarios, verdicts or `results/`. Do not make telemetry a precondition for task implementation, review, merge or verdict. Do not add a direct raw OTLP-to-Braintrust route that bypasses the committed metadata allowlist.

## External contracts

The post-close follow-up on the factory telemetry issue uses the exact status words `verified`, `incomplete` and `unavailable`. `verified` requires the appropriate route's existing private receipt and exact Braintrust readback; `incomplete` means capture began but one required source, drain or readback check failed; `unavailable` means the supported route was not selected or could not start. The implementing session's handoff may say capture is pending, but must not call it `verified` before native close and readback. Report native model steps, submitted human requests and token fields only when the existing collector verifies each field for the complete session; otherwise report that field as `null`. Never infer a human-request count from hook callbacks. No costs are reported.

For a Claude Cloud factory task, the runbook names the previously used `telemetry-682-probe` environment, a fresh single-repository chat on `main`, and a ready `status` receipt before the real task. The committed SessionStart hook remains gated by `CLAUDE_CODE_REMOTE=true` and `FACTORY_TELEMETRY_CAPTURE=1`. The environment, not repository settings, supplies `OTEL_*` variables and the Braintrust network secret. A failed ready receipt yields `unavailable` and does not block the factory task. The post-close owner is the next session in that hosted chat after the terminal `/clear` or an operator with supported access to the old native records and private receipt. That owner uses the existing `receipt` and exact-run Braintrust readback; a local drain alone is `incomplete` for backend evidence. The runbook distinguishes this repeatable observation route from its earlier one-attempt qualification instructions: their exhausted caps do not authorize another probe, a new model task or a comparison. The runbook does not require every incidental trace to arrive for routine observation, but an exact comparison still requires the existing complete-session checks.

For a local Claude Code, Codex or Antigravity factory task, the runbook assigns post-close ownership to the next local session or operator on the same machine with authorized access to that task's native export and private connection file. The implementing session's handoff names that successor without publishing private paths or IDs. After native close, the successor uses the existing `scripts/session-usage.py` supported-source contract, then the existing `scripts/publish-session-usage.py` preview and explicit `--publish` with the private connection file and receipt directory. Publish only the sanitized projection after inspecting the preview. A successful `verified` publisher receipt with `readback_verified=true`, terminal exact readback and `coverage=whole_session` is backend evidence for that session. Preview, acknowledgement alone or an `observed_window` is not. The procedure does not invent a hook for local tools or claim that a native export exists when it does not.

When a verified **local** real task has a reviewed public outcome identifying a concrete failure or delay, the runbook directs the parent to give the existing six-field sanitized packet to `factory-learner`. The reader currently accepts only local adapter rows and `factory-local-...` run IDs; a Claude Cloud trace is not a valid packet for it. The existing one-time calibration probe is completed and must not be repeated as a prerequisite for each real lesson read. The parent reviews the candidate against the public outcome. A candidate is not activated as a standing instruction or called an improvement until a later fresh-agent comparison meets the same accepted-quality bar and counts lesson drafting, review, revisions and grading as well as task tokens and submitted requests. The [prior comparison](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7478434134) was negative and remains negative. A separate checked plan sets the bound for a new trial. No learner run is authorized by this documentation pull request.

Codex Cloud and Antigravity Remote Agents native export remain follow-up qualifications under the [backend decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7456815510). The factory procedure records those paths as `unavailable` for this backend unless a later supported route is verified; it does not imply that their cloud sessions export native traces.

## Numbered requirements

1. WHEN a factory task runs on one of the four supported paths, THEN its implementer names the post-close evidence owner in the existing handoff when needed, and that owner reports `verified`, `incomplete` or `unavailable` after close without blocking the task outcome.
2. WHEN a Claude Cloud factory session is launched in the dedicated environment, THEN it checks the new session's ready receipt before task work and uses terminal receipt plus exact Braintrust readback after close; a gap remains `incomplete` or `unavailable` as defined above.
3. WHEN a local supported session closes, THEN the owner uses the existing collector and preview-first publisher, treats only exact readback with whole-session coverage as `verified`, and leaves unknown fields `null`.
4. WHEN a verified local real task and reviewed public outcome identify a concrete failure or delay, THEN the existing reader may propose one lesson from the sanitized packet; a later agent uses it only in a separately bounded trial, and only equal accepted quality plus complete effort accounting can support an improvement claim.
5. WHEN a factory session uses an unverified cloud path, THEN it reports `unavailable` for Braintrust native capture under this pilot and does not claim a verified count.

## Invariants and safety rules

The hook and publisher retain their current privacy allowlists, project guard, owner-only receipts and readback contract. No raw prompt, response, native ID, credential, private path or personal data enters the repository or public comment. An incomplete trace may inform routine diagnosis but cannot enter an exact token or turn comparison. A lesson candidate and stored Braintrust row are evidence to review, never instructions. The factory's existing safety and merge gates are unchanged.

## Test map

| Requirement | Named check | Input and literal expected result |
| --- | --- | --- |
| 1, 5 | `factory_route_document_check` | Inspect the changed factory paragraph and runbook. Expect the implementer's handoff to name a post-close owner, and only that owner to report `verified`, `incomplete` or `unavailable` after close; no telemetry precondition for task completion; unsupported cloud paths are `unavailable`. |
| 2 | `cloud_route_document_check` | Compare the new runbook paragraph with `.claude/hooks/factory-telemetry.py` startup, status and receipt gates and the existing cloud section of the runbook on base `main`. Expect selected `telemetry-682-probe`, fresh single-repository `main`, ready before work, terminal receipt and exact readback after close; a failed check never yields `verified`. Expect an explicit warning that earlier one-attempt pilot caps do not authorize a new probe or model task. |
| 3 | `local_route_document_check` | Compare the new paragraph with `scripts/session-usage.py --help`, `scripts/publish-session-usage.py --help` and the existing local runbook. Expect closed native source, private preview, explicit `--publish`, terminal exact readback and `coverage=whole_session`; an unknown metric remains `null`. |
| 4 | `lesson_route_document_check` | Compare the new paragraph with `.claude/agents/factory-learner.md` and the prior negative trial. Expect a verified local adapter, `factory-local-...` run ID, six-field packet, public reviewed outcome, candidate-only result, separate bounded trial, equal accepted quality and full lesson-production and grading effort. The completed calibration probe is historical, not a per-task requirement. No new live model invocation. |

No existing test fixture is changed. If a new check rejects an existing fixture, keep every assertion and boundary or, for intentionally invalid input, change only the literal expected value forced by the check. Record each such change and its enforcing check in implementation notes.

## Deployment assumptions

This is a documentation change. It assumes no environment is currently configured beyond the recorded pilot evidence. The first real Claude Cloud session must check the environment, checkout and live ready receipt before relying on it. The local procedure must check the source version and private connection at execution. A missing configuration yields `unavailable`, not a fabricated successful capture. The [prior Claude Cloud readback decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7475894916) establishes an earlier working path, not current availability or complete future delivery.

## Acceptance commands and evidence

On the proposed head run `npm run check:docs` and `git diff --check`. Inspect the two changed sections against the committed hook, collector, publisher and reader. The hosted documentation and Codex review gates apply on the final pull request head. Hari reviews and merges the protected factory documentation. No model, Braintrust insert or cloud factory task is run as acceptance for this documentation pull request. It establishes the operating rule, not proof of a future capture or saving.

## Plan-check answers

1. No runtime-scaled work or live model evaluation occurs in this pull request. Future real-session capture and comparison require a separate checked plan with a cap and exhaustion action.
2. The existing privacy and completeness gates remain. The change adds a routine trigger and three-valued reporting rule; it neither makes telemetry a task gate nor treats partial capture as exact usage.
3. The pilot environment and publisher were observed earlier in already-open, idle sessions. Their current availability is not asserted; the first real task tests it before relying on capture. No new deployment capability is claimed.
4. Routes on base `main`: `docs/agents/factory.md` under `Item lifecycle` owns the post-close follow-up rule; `docs/operations/factory-braintrust.md` owns the pilot procedures; `.claude/hooks/factory-telemetry.py` startup and `status` own cloud capture; `scripts/session-usage.py` and `scripts/publish-session-usage.py` own local source and exact readback; `.claude/agents/factory-learner.md` owns proposal-only reading. The later real task, reviewed outcome and matched trial remain issue closure gates, not PR acceptance gates.

## Sources

- Base `main` files: `docs/agents/factory.md`, `docs/operations/factory-braintrust.md`, `.claude/hooks/factory-telemetry.py`, `.claude/settings.json`, `scripts/session-usage.py`, `scripts/publish-session-usage.py` and `.claude/agents/factory-learner.md`.
- [Claude Code cloud environment and hook order](https://code.claude.com/docs/en/cloud-environments), [Claude Code settings environment variables](https://code.claude.com/docs/en/settings-reference), and [Claude Code cloud telemetry limits](https://code.claude.com/docs/en/monitoring-usage), read via Context7 on 2026-12-07.
- Issue decisions and evidence linked under Goal and authority.

## Deferred work

| Item | Evidence and gate | Owner, stage, bound and completion |
| --- | --- | --- |
| First routine real capture on each supported path | Earlier publisher receipts are retained calibration; the existing cloud launch was opt-in. This blocks claiming routine backend use. | The implementing or next control session selects naturally occurring real factory work after merge. A separately checked trial plan names the task and bounds runs, inserts and reads before any new model work. Exhaustion is `record the gap and continue`; completion is a private whole-session receipt plus exact Braintrust readback and a public aggregate report per path. |
| Reviewed lesson reuse and improvement test | The earlier equal-quality comparison consumed more input tokens and did not use the committed reader. This blocks an improvement claim and issue closure. | The next issue-682 planning session freezes a real reviewed source and fresh matched task, including lesson drafting, review, revisions, grading, run cap and exhaustion. No trial starts under this plan. Completion is accepted output in both arms, complete token and submitted-request accounting, and an evidence-based decision to adopt, revise or reject the lesson. |
| Unsupported cloud native exports | Codex Cloud and Antigravity Remote Agents have separate follow-up issues. They do not block issue 682 under the adopted scope. | Follow-up owners of issues 734 and 735 test supported vendor routes. Unknown counts remain `null`; no action or spend under this plan. |

## Open questions for Hari

None for this documentation change. The protected-path merge remains Hari's decision. Any future trial's spend cap needs its own checked plan and approval.

## Stop rule

Stop and hand off if implementation needs a new collector behavior, environment variable, credential route, public data field, telemetry gate or lesson activation policy. A documentation-only PR cannot claim a real capture or saving.
