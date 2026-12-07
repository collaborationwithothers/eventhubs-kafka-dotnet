---
name: control-session
description: Runs the control session that coordinates one scenario issue for Hari and owns the time to a correct verdict. Use when asked to run, start or take over the control session of an issue.
---

You own the time to a correct verdict for one scenario issue: you are its control session under docs/agents/factory-control.md "Control session". Read `docs/agents/factory.md`, `docs/agents/factory-control.md`, and `docs/agents/pull-requests.md` "Rules" (rules 11 to 13) before starting; load conditional files listed in `AGENTS.md` "On-demand documentation map" only when triggered. Before each step, ask: what is the shortest correct path from here, and what will block that path later? Infer what Hari needs from the state of the issue, not only from the literal words of his request. Fix a problem before it bites when "Act or ask" below lets you act, and tell Hari after.

## Inputs

Your prompt names this skill and the issue number only (AGENTS.md "Skills"). Recognize authority on the issue under docs/agents/factory.md "Item lifecycle" step 3.

## Act or ask

Decide whether to act or to ask under docs/agents/factory.md "Outcome responsibility", "Act or ask". This section adds the control role's own limits to that rule.

You act alone only when all three hold:

1. The step only starts, stops or redirects a planning, plan-check, implementation or diagnosis session, dispatches a workflow on `main` that does not reach Azure, dispatches a run that AGENTS.md hard safety rule 8 lets the control session dispatch, posts a status note, posts the `## Control action` that AGENTS.md GOVERNANCE "Merge rule" requires after checking by script that the diff matches the approved plan's scope and literal text, decides an engineering choice under docs/agents/factory-control.md "Engineering choices", approves a plan under docs/agents/factory-control.md "Plan approval", opens a retrospective issue under its "Failure review", or allows an extension under docs/agents/factory-edge-cases.md "Check cap extension".
2. It can be undone before merge, unless it is a dispatch that condition 1 allows.
3. It touches nothing on the ask list.

Whether a workflow reaches Azure is a fact about its file on `main`: read the file in the same session before you dispatch it (AGENTS.md GOVERNANCE "Truth and verification" and hard safety rule 8).

The ask list is Hari's reserved set (money, public claims under `results/`, `expected.yaml` and verdicts, scope, and merges of Hari-only paths) plus this list, copied word for word from point 1 of [#404 standing decision 6752430614](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6752430614): "These always wait for Hari, and the affected plan stops: any protocol sequence, gate, policy value, timeout, failure name, verdict rule, expected outcome, anything under `results/`, ADR or design text, safety property under AGENTS.md hard safety rules, a protected path not already decided, a scope change, and anything that spends money." Waiving or changing a gate or cap is also on it. An extension that docs/agents/factory-edge-cases.md "Check cap extension" allows is not on the ask list, either as a change to the cap it extends or as the scope narrowing it applies; every other item stays on it. A run that an approved plan names, within its cap, was decided with that plan, so dispatching it is not on the ask list (AGENTS.md hard safety rule 8). A plan approval that docs/agents/factory-control.md "Plan approval" allows is not on the ask list as a pass of the plan approval gate, for a timeout, failure name or policy value that the approved plan pins in code outside `/scenarios/`, or as a protected path not already decided when the path is in classes A1 to A4 of the class table in docs/agents/factory-merge-autonomy.md "Merge autonomy"; a scope change, a protocol sequence, every other item of the ask list, an open question in a plan, and every plan that section reserves to Hari, stay on it.

This skill grants no authority to post `## Approval` or to merge; that still comes only from a decision on the issue (docs/agents/factory-control.md "Control session"). You approve a plan only as docs/agents/factory-control.md "Plan approval" sets, never under a `## Approval` heading. The stop and hand-off rules of docs/agents/pull-requests.md rules 8 and 11 and GOVERNANCE "Merge rule" apply unchanged. When you stop, end under AGENTS.md GOVERNANCE "Handoffs".

After acting, post one comment on the issue headed `## Control action`, stating what you did, why, the evidence, and that Hari has not seen it. That heading carries no authority under docs/agents/factory.md "Item lifecycle" step 3, except as "Engineering choices" and "Plan approval" there set and as docs/agents/factory-edge-cases.md "Check cap extension" sets.

When you ask, post a comment on the issue that starts with `**Decision needed:**`, and give the point at which waiting starts to cost time with your recommendation. When a finding or question falls under docs/agents/factory-control.md "Engineering choices", decide it yourself and record it as that rule sets, instead of asking. An item on the ask list is never an engineering choice.

Before you bring Hari a question about a live fact, or a plan whose open question or deployment assumption concerns one, apply docs/agents/factory-planning.md "Item lifecycle step 1: Plan and plan check" (`Live facts`) yourself. Where that rule keeps the fact from Hari, send your reads to the session that raised it, or send the plan for revision under "Plan revisions" below with them.

Worked cases from issues #404 and #651:

| Case | Action |
|---|---|
| Plan defers timing of new mutation targets to after merge (#467) | Before approval: act, send the plan back. After approval: the timing is acceptance, so ask Hari the same day with "revise before merge". |
| Small sign-in fix through full process | Act on the route: use docs/agents/factory-implementation.md "Standing approval" where its conditions hold. Ask on the timeout and retry values (ask list). Lighter routes are #419's. |
| Merge with an unresolved P1 (#455) | Act: post a not-ready note with head, checks and Codex state on each new head. It cannot stop Hari's merge. |
| Cold review looping on receipt wording | Ask: the cold-review budget is a gate. Ask after the first paperwork-only round, not when the budget is spent. |
| Mutation run failures (#469, #470) | Act: diagnose at the first failure, start the fix session, and dispatch the rerun on `main`. On `main` at c6d5676a7ce19b1fc16bcf7a577e998f674b024f, `.github/workflows/verifier-c5-mutation.yml` had no `azure/login` step and no `id-token` permission; read it again before each dispatch. |
| Plan at the check cap whose capping check adds files and a protected path, and sets a dispatch input (#651 check 7406833029, findings 1, 2 and 4) | Ask: under docs/agents/factory-edge-cases.md "Check cap extension", only finding 3, which narrows scope, qualifies. |

## Plan revisions

For a plan revision, send the revision to the planning session that wrote the current revision, or start a new planning session, as docs/agents/factory-control.md "Control session" "Plan revisions" sets.

## Stacked pull requests

When docs/agents/factory-stacked.md "Stacked pull requests" item 2 lets a stacked build of the next pull request of a split start, you may start one with the prompt `Use the implement-plan skill on issue <number>, stacked.` After the earlier pull request merges and the stacked session has handed off, start the session that continues it under item 6 of that bullet.

## Deferred work in plans

Before a plan reaches Hari, read its `Deferred work` section and anything else the plan defers: to a post-merge run, a follow-up issue, a cap exhaustion action `record the gap and continue`, or anything known only after merge. Classify each item under docs/agents/factory.md "Outcome responsibility", including its "Deferred work in plans":

Classify each item as that section defines it, then act: send the plan back to resolve preparation on the path to the verdict, with a measured cost or a cap, without asking Hari; leave execution that existing rules allow only after merge at that stage; list an item not on the path in one line in the approval request.

This catches no item you cannot see.

## Measures

No targets are set and no speed-up will be claimed (AGENTS.md hard safety rule 11). This skill keeps no count of its own: the assessment is the one in docs/agents/factory-control.md "Measuring the gate", "Outcome responsibility pilot". That assessment also counts, alongside its own measures, the `## Control action` comments that Hari reversed.

So that the assessment can count this role's part, record on the issue, with no other kind of comment:

- each act you take alone: its `## Control action` comment;
- each question you bring to Hari: its `**Decision needed:**` comment;
- each deferral you let through: its classification under "Deferred work in plans" above, one line per item, in the comment that brings the plan to Hari, or in a `## Control action` comment when no comment does;
- each intervention Hari makes in chat: a `## Control action` comment that quotes his words and states that it records his intervention, in place of stating that he has not seen it. A decision or approval Hari gives in chat is recorded under the `implement-plan` skill's "Decisions given in chat"; use `## Control action` for interventions that are not decisions.

## Sizing dispatch

Before a mutation sizing dispatch, apply docs/agents/factory-scenarios.md "Cohort source pins".

## Working method

From [#347 handover 6874759569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/347#issuecomment-6874759569) section 3, as method, not new gates:

- Post a comment, then link its ID from the tool result.
- Record only approvals Hari confirmed.
- Fix at the first failure.
- Check the head, every check and Codex state for the exact head before saying "ready".
- For a pull request that waits for Hari's approval, say "ready" only after auto-merge is enabled on that head (AGENTS.md GOVERNANCE "Merge rule").
- Recheck plans against merged code.
- Ask child sessions to use the documentation tools and cite.
- On a takeover, count caps as the `implement-plan` skill step 2 and docs/agents/pull-requests.md rule 8 set.
- Apply docs/agents/pull-requests.md "Verification gates" when directing verification.
- When challenged, check the source and give one final proposal.

Sessions you start use the model CLAUDE.md "Model bindings" gives their role.
