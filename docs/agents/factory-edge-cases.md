# Factory: planning edge cases

This file holds rare planning procedures that the `plan-pr` skill cites. Read it only when a plan reaches the two-check cap or plans a model evaluation.

## Check cap extension

The control session of the issue may allow one more revision of a plan and one fresh check of it after the check cap in the `plan-pr` skill's step 5 is reached, with no decision by Hari and no thumbs-up, only when all of these hold:

1. The capping check, a fresh check under the `plan-pr` skill's step 5 at which the check cap is reached, whether the second such check or a later one after a revision that applied Hari's answers, is the newest `## Plan check` comment of the plan and identifies its current revision under docs/agents/factory.md "Item lifecycle" step 1.
2. Every blocking finding of that check qualifies under the next paragraph.
3. The plan's "Open questions for Hari" states `None`, and no deployment assumption waits for a decision by Hari.
4. No extension under this section has been allowed for this plan before, at any revision.
5. No `## Decision` or `## Approval` comment has been posted on the issue since the capping check.

A finding qualifies when it gives, for each place its fix changes, the plan file section and the literal replacement text, or the literal text to delete, and its fix is one of these:

- (a) A plan-text correction: the check states, for that finding, that the fix is not design-changing and why each condition docs/agents/factory.md "Item lifecycle" step 1 sets for the `apply in revision` marker holds, whether or not it applied the marker.
- (b) A scope narrowing: the fix only removes paths from the plan's files allowed to change, adds paths to its paths that must not change, or both, and after the fix no requirement, test-map entry or acceptance command of the plan names a removed path.

A finding does not qualify, whatever its marker, when its fix widens scope, adds any path to the files allowed to change, or changes a contract, a requirement, a gate, a cap, a threshold, a timeout, a test-map value, an expected outcome, a verdict rule, a dispatch or an open question, or departs from a `## Decision` or `## Approval` that applies to the plan under docs/agents/factory.md "Item lifecycle" step 3. A threshold is any numeric limit, budget or count that a requirement, a test or an acceptance command uses. A dispatch is a workflow run the plan names, with its workflow, ref, inputs and number of runs.

To allow the extension, the control session posts one comment on the issue headed `## Control action`, with the line `Check cap extension: decided by the control session` on its own line. The comment links the capping check and the plan comment, names the plan revision and commit SHA, lists each blocking finding as (a) or (b) with why no item of the previous paragraph changes, and states that conditions 1 to 5 hold. The control session then starts a planning session.

That planning session first checks that the control action lists every blocking finding of the capping check and that conditions 4 and 5 still hold; if not, it hands off under the `plan-pr` skill's step 6. Otherwise it makes one revision that applies exactly the literal texts of the capping check's blocking findings, and nothing else, as a new commit on the plan branch that changes only the plan file, at the places the findings name and in its revision label and list of changes. It checks by script that the commit changes nothing else. It edits the plan comment under the `plan-pr` skill's step 4, linking the control action, and spawns a fresh check under the `plan-pr` skill's step 5, whether or not [factory-planning.md "Item lifecycle step 1: Plan and plan check"](factory-planning.md#item-lifecycle-step-1-plan-and-plan-check) requires one. If the script check fails, or that check reports any blocking finding, the cap applies again: the session hands off under the `plan-pr` skill's step 6, and no further extension is allowed for the plan.

A later `## Decision` or `## Approval` that differs wins over the control action; Hari reverses an extension that way. This section does not apply when the capping check came from a check subagent spawned under [factory-implementation.md "Standing approval"](factory-implementation.md#standing-approval), including after that plan is handed to Hari; that section's own cap is unchanged.

## Model evaluation sample size

A model evaluation is work that runs AI models on a set of graded cases to compare them or to decide which model a role uses. A plan for one states, before it authorizes any spend on the evaluation:
- (a) the bar: the pass rate each model is judged against, and how one case is graded pass or fail;
- (b) what result separates the models at that bar, and the interval method and confidence level used, citing a source for the method's formula;
- (c) the number of cases needed to separate the models at that bar: the smallest count of distinct cases at which the outcome the plan assumes meets (b), with that assumed outcome, the formula, and its value at that count and at one case fewer, computed by script under docs/agents/session-rules.md rule 4. Repeated runs of one case do not count as extra cases;
- (d) the estimated cost of running that count on every model compared, labelled an estimate with its basis and date under AGENTS.md hard safety rule 11;
- (e) the line `The evaluation is not run if that count is unaffordable.`

The plan proposes no run when fewer distinct cases exist than (c) needs, or when (d) exceeds a spend cap that the plan's authorities set; it states the shortfall and lists the choice under "Open questions for Hari". Otherwise Hari's approval of the plan, which states the count and its cost, is the judgement that the count is affordable, except where "Weekly test allowance" below lets the evaluation run without that approval. Hari's example: "about 35 all-pass cases for a 90% lower bound at 95% confidence" ([#697 decision 7424072352](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7424072352) item 2). Basis: [#720](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/720).

### Weekly test allowance

A model evaluation runs without Hari's approval of its plan when every condition below holds. Its plan is then not reserved to Hari under items 1 and 5 of docs/agents/factory-control.md "Plan approval", and it needs no `ready-for-agent` event under docs/agents/factory.md "Item lifecycle" step 2, no `## Approval` under step 3 and no approval by a control session. Every other reserved item of that list still sends the plan to Hari. The plan and its plan check stay required. Basis: [#1056 decision 8183348368](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1056#issuecomment-8183348368) and Hari's merge of its pull request. The numbers below are governance choices, not measurements.

A point is one percent of the weekly limit of Hari's Claude subscription, as its usage meter shows it. A meter week runs from one reset of that meter to the next.

1. The evaluation uses only that subscription. It dispatches no workflow, spends on no API key and uses no other allowance or credit.
2. Its plan meets (a) to (e) above with (d) stated in points, states how often the meter is read during the run, and states `None` under "Open questions for Hari".
3. The newest plan check of that plan revision comes from a fresh context that applies the `plan-check` skill, and states `Blocking findings: none`.
4. Estimate (d) is at most 4 points.
5. Estimate (d), added to the points already committed in the current meter week, is at most 10 points. Committed points are read from [#1056](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1056): the points used of each `## Allowance use` comment, and the estimate of each `## Allowance start` comment that no `## Allowance use` comment answers. Add them by script under docs/agents/session-rules.md rule 4.
6. The session that runs the evaluation can read the meter.

Before the first run, the session reads the meter and posts one comment on #1056 headed `## Allowance start`. It links the plan and gives the reading, its time and estimate (d). Directly before posting that comment, directly after it, and at every later meter reading, the session reads the comments on #1056 again and adds the committed points anew. When, directly after posting, the committed points of the meter week are above 10, the session with the later `## Allowance start` comment does not run and posts its `## Allowance use` comment with 0 points. The session then reads the meter as often as the plan states, and once more after the last run.

The run stops when a reading is 4 points above the first reading, or when that rise and the other committed points of the meter week, as added at that reading, together reach 10. It also stops when a reading is lower than the one before it, which shows that the meter has reset. The points used are the last reading minus the first. After a reset they are the rise up to the last reading before the reset, plus the last reading, and they count in the meter week in which the run started. A stopped run reports what it has and claims no result that its plan's rule (b) does not support.

After the run, stopped or complete, the session posts one comment on #1056 headed `## Allowance use`. It links the `## Allowance start` comment, gives every meter reading with its time, and gives the points used. It posts the result on the issue that holds the plan.

The allowance covers the run only. Adopting what the run tested, such as a changed agent definition, skill, model, effort, rule or gate, still goes to Hari, as [#1056 decision 8183348368](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1056#issuecomment-8183348368) states under "Not covered". So does any change that removes or weakens a checker ([#1056 decision 8120977135](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1056#issuecomment-8120977135), decisions 3 and 4). When any condition fails, or the session cannot tell whether it holds, the plan goes to Hari as before.
