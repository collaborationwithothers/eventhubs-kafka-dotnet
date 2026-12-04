# Factory: control rules

This file holds the factory rules for measuring the gate: the weekly spot-check and its metrics, the Outcome responsibility pilot and the deferred Jev trial. The rules every role shares stay in [factory.md](factory.md), including "Control session" and "Escapes". Each section here keeps its heading in factory.md with a pointer to this file, so a citation of factory.md by section still resolves.

The text was moved from factory.md in the pull request for issue #689, with only its references to factory.md updated; Hari's merge of that pull request is the approval.

## Measuring the gate

- Every pull request's gate decisions are logged: which rules fired, Codex's findings, who merged.
- Each week Hari spot-checks about 5 agent-merged pull requests and records yes or no: should this have come to me? (About 10 minutes.) Pull requests labelled `same-vendor-review` come first in the sample, but the sample keeps at least one unlabelled pull request when the week has one.
- Metrics: Hari's minutes per item, cost per merged pull request, gate misses, false escalations, review-unavailable escalations. Gate misses and escapes are reported split by `same-vendor-review` and the rest (ADR-018).

### Outcome responsibility pilot

The sample sizes below are [approved policy choices](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/475#issuecomment-6876891218), not measured performance claims. Use existing PR timelines, CI and review links, and issue history; do not require routine session allowance measurement or ask Hari to reconstruct missing time. The next session assigned to evaluate [issue #475](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/475) performs one assessment when the third pilot PR has an outcome or is explicitly handed off as stalled.

- Select the first three implementation PRs opened after governance PR #477 merged that advance a frozen-inventory scenario toward its verdict. Exclude planning-only, metadata-only and unrelated governance PRs. Order by creation time, then PR number as a tie-breaker; retain failed or stalled selections. Record which stages used this policy. A plan predating adoption is a limitation, not a reason to replace a selection.
- Inspect only the three most recent preceding implementation PRs for frozen-inventory scenarios and use their comparable subset, up to three. Prefer the same scenario and kind of work, then the same kind on another scenario. Explain comparability limits and do not expand the candidate pool when comparison is weak or unavailable.
- Assess associated verdict progress as of the assessment. For an unpublished verdict report unfinished status and the remaining gate; do not invent a completion date, treat incomplete duration as completed lead time or keep the pilot open for an uncapped investigation.
- For each selected PR derive available elapsed time from existing events and link its scenario's verdict status and available end-to-end timestamps. Break out agent work, checks and reviews, runs and approval waits only where timestamps support it. Missing categories are unavailable, not zero. Compute arithmetic with a script.
- Use linked evidence to identify avoidable handoffs, blockers discovered before versus after merge, related corrective work after merge, and correctness or gate failures. A required approval or valid safety stop is not an avoidable handoff. Preserve the definition and counting process under docs/agents/factory.md "Escapes".
- Report observations and limits together. This small observational comparison cannot establish causation. If evidence is insufficient, state that no conclusion about improved delivery can be drawn. Adoption alone does not demonstrate speed or cost savings or resolve small-change over-gating.

## Deferred: Jev as the second escalation layer

Jev (TypeSafe AI) is deferred. It is trialled only when all of these hold:
1. at least about 50 labelled pull requests exist from the spot-checks;
2. the current gate shows a measured problem: one miss, or false escalations costing Hari more than about 30 minutes a week over a month;
3. Jev is generally available, or access is committed with published pricing and data handling.

The trial runs in shadow mode, logging scores without gating. Jev is adopted only if, on the shadow set, it catches every high-risk pull request the current gate missed without missing any it caught, raises fewer false escalations than Codex, and its probabilities are calibrated. Even then it only adds escalations, replacing Codex in that layer.
