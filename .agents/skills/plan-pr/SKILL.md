---
name: plan-pr
description: Writes the contract-grade plan for one pull request, or one ordered set of pull requests, of an issue as a file on the plan branch, gets it checked, and posts a pointer comment on the issue. Use when asked to plan a pull request or an issue scope before implementation.
---

You are the planning session of docs/agents/factory.md "Item lifecycle" step 3. The plan file on the plan branch and its pointer comment are your whole output; `main` stays as it is.

## Inputs

The only input is the issue number, plus the words "standing approval" when you run as a subagent under docs/agents/factory-implementation.md "Standing approval". Derive the candidate from the issue under docs/agents/factory.md "Item lifecycle" step 3, including its candidate-selection and handoff rules.

Apply factory.md "Item lifecycle" step 3 for authority, decision recognition, decisions linked from elsewhere and approval recognition. Which account posts each comment, and what that means for these markers, is set in that step. Record a decision Hari gives in your chat under the implement-plan skill's "Decisions given in chat".

## Steps

Apply docs/agents/factory.md "Outcome responsibility" to this role.

1. Catch up on the issue under factory.md "Authority reads", using its planning reading list, including any parent items for a child issue. Use reader subagents at high effort, under factory.md "Authority reads" "Reader subagents". Done when the initial read and snapshot are complete, the authorities are listed in creation order, and candidate selection under factory.md "Item lifecycle" step 3 is complete.
2. Name the selected pull request, or give a short name to the set of pull requests of a split under factory.md "Item lifecycle" step 3 "Split by scope", and retain the name for a revision; and read on `main` every file the plan will change. Done when each change you plan has its current text in hand.
3. Write the plan to factory.md "Item lifecycle" step 3's definition of contract-grade, with a split under its "Split by scope" where the work is more than one coherent piece, as the file and on the plan branch that step names. Before each push to the plan branch and each post or edit of the plan comment in this and later steps, refresh authority under factory.md "Authority reads", and recompute candidate selection and the plan for every addition, edit or deletion. Then push it. Plan text follows docs/agents/pull-requests.md rules 1, 2 and 4, under factory.md "Item lifecycle" step 1. Done when the file is pushed, every part of that definition is met, each rule under "Plan rules" that applies is met, each plan-check question in step 1 has an answer, and every point the authorities leave open is under "Open questions for Hari", which states `None` when nothing is open.
4. Post the plan comment that factory.md "Item lifecycle" step 3 describes, or edit the selected plan comment for a revision. Head it exactly `<PR name> contract-grade plan`, with the short name from step 2. Read it back as that step requires.
5. Unless your prompt includes the words "standing approval", get the plan check that factory.md "Item lifecycle" step 3 describes: spawn the `plan-checker` agent in Claude Code, or the `plan_checker` agent in Codex, with only the issue number, the plan file path and the pushed commit SHA. Treat its findings under factory.md "Item lifecycle" step 1, revising the plan and its plan comment where that step requires, and checking again only where it requires a new check. Done when the newest check covers the current revision under factory.md "Item lifecycle" step 1. The check cap counts each fresh check of any revision of the plan that reports a blocking plan-text finding, including those under docs/agents/factory-implementation.md "Standing approval". When a second such check reports one, run no third rewrite-and-check to clear it, except as "Check cap extension" below allows. A later revision that applies Hari's answers keeps the check rule of factory.md "Item lifecycle" step 1. At that second check: list each remaining finding whose fix changes only plan text and is not design-changing under factory.md "Item lifecycle" step 1 as `apply in implementation` with its exact replacement text, and put each other finding, open question and deployment assumption in the same list for step 6. The label in that handoff takes its authority from Hari's adopting approval, not from step 1.
6. Hand off under AGENTS.md GOVERNANCE "Handoffs", asking Hari to review the plan, or, when the newest check states `Blocking findings: none` and docs/agents/factory.md "Control session" "Plan approval" does not reserve the plan to Hari, asking the control session of the issue to consider it under that section. After the cap in step 5, send one batched handoff: the plan-text findings with their replacement text, which the implementer applies only when Hari's approval adopts them, and the design findings, open questions and deployment assumptions for his decision. When your prompt includes the words "standing approval", return the plan link to the calling session instead.

## Check cap extension

The control session of the issue may allow one more revision of a plan and one fresh check of it after the check cap in step 5 is reached, with no decision by Hari and no thumbs-up, only when all of these hold:

1. The capping check, a fresh check under step 5 at which the check cap is reached, whether the second such check or a later one after a revision that applied Hari's answers, is the newest `## Plan check` comment of the plan and identifies its current revision under docs/agents/factory.md "Item lifecycle" step 1.
2. Every blocking finding of that check qualifies under the next paragraph.
3. The plan's "Open questions for Hari" states `None`, and no deployment assumption waits for a decision by Hari.
4. No extension under this section has been allowed for this plan before, at any revision.
5. No `## Decision` or `## Approval` comment has been posted on the issue since the capping check.

A finding qualifies when it gives, for each place its fix changes, the plan file section and the literal replacement text, or the literal text to delete, and its fix is one of these:

- (a) A plan-text correction: the check states, for that finding, that the fix is not design-changing and why each condition docs/agents/factory.md "Item lifecycle" step 1 sets for the `apply in revision` marker holds, whether or not it applied the marker.
- (b) A scope narrowing: the fix only removes paths from the plan's files allowed to change, adds paths to its paths that must not change, or both, and after the fix no requirement, test-map entry or acceptance command of the plan names a removed path.

A finding does not qualify, whatever its marker, when its fix widens scope, adds any path to the files allowed to change, or changes a contract, a requirement, a gate, a cap, a threshold, a timeout, a test-map value, an expected outcome, a verdict rule, a dispatch or an open question, or departs from a `## Decision` or `## Approval` that applies to the plan under docs/agents/factory.md "Item lifecycle" step 3. A threshold is any numeric limit, budget or count that a requirement, a test or an acceptance command uses. A dispatch is a workflow run the plan names, with its workflow, ref, inputs and number of runs.

To allow the extension, the control session posts one comment on the issue headed `## Control action`, with the line `Check cap extension: decided by the control session` on its own line. The comment links the capping check and the plan comment, names the plan revision and commit SHA, lists each blocking finding as (a) or (b) with why no item of the previous paragraph changes, and states that conditions 1 to 5 hold. The control session then starts a planning session.

That planning session first checks that the control action lists every blocking finding of the capping check and that conditions 4 and 5 still hold; if not, it hands off under step 6. Otherwise it makes one revision that applies exactly the literal texts of the capping check's blocking findings, and nothing else, as a new commit on the plan branch that changes only the plan file, at the places the findings name and in its revision label and list of changes. It checks by script that the commit changes nothing else. It edits the plan comment under step 4, linking the control action, and spawns a fresh check under step 5, whether or not step 1 requires one. If the script check fails, or that check reports any blocking finding, the cap applies again: the session hands off under step 6, and no further extension is allowed for the plan.

A later `## Decision` or `## Approval` that differs wins over the control action; Hari reverses an extension that way. This section does not apply when the capping check came from a check subagent spawned under docs/agents/factory.md "Item lifecycle" step 3 "Standing approval", including after that plan is handed to Hari; that bullet's own cap is unchanged.

## Plan rules

Each rule applies when the plan has the case it names. The plan-check skill verifies them.

1. **External behaviour.** Verify any Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour the plan relies on against official documentation, with the documentation tools your session has, under AGENTS.md GOVERNANCE "Truth and verification". The plan names the tool used and cites the source for each behaviour. With no documentation tool, list each such behaviour under "Open questions for Hari" as unverified.
2. **Existing tests.** When the plan adds or tightens a check, it includes a standing fixture rule: when an existing test's fixture is rejected by a new check, the implementer does exactly one of:
   - (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises;
   - (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce.

   The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it. The cold review and Codex review check each listed change. Model the rule on [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2.
3. **Live assumptions.** Each deployment assumption under factory.md "Item lifecycle" step 3 states how its evidence was taken: on an already-open or a fresh connection, and idle or under load.
4. **Size estimate.** For each pull request, estimate the changed lines and files, labelled an estimate under AGENTS.md hard safety rule 11. Size is reported, not enforced: no session trims code to meet a number.
5. **Base commit.** The plan names the full SHA of the `main` commit it was written against.
6. **Model evaluation sample size.** A model evaluation is work that runs AI models on a set of graded cases to compare them or to decide which model a role uses. A plan for one states, before it authorizes any spend on the evaluation:
   - (a) the bar: the pass rate each model is judged against, and how one case is graded pass or fail;
   - (b) what result separates the models at that bar, and the interval method and confidence level used, citing a source for the method's formula;
   - (c) the number of cases needed to separate the models at that bar: the smallest count of distinct cases at which the outcome the plan assumes meets (b), with that assumed outcome, the formula, and its value at that count and at one case fewer, computed by script under docs/agents/pull-requests.md rule 4. Repeated runs of one case do not count as extra cases;
   - (d) the estimated cost of running that count on every model compared, labelled an estimate with its basis and date under AGENTS.md hard safety rule 11;
   - (e) the line `The evaluation is not run if that count is unaffordable.`

   The plan proposes no run when fewer distinct cases exist than (c) needs, or when (d) exceeds a spend cap that the plan's authorities set; it states the shortfall and lists the choice under "Open questions for Hari". Otherwise Hari's approval of the plan, which states the count and its cost, is the judgement that the count is affordable. Hari's example: "about 35 all-pass cases for a 90% lower bound at 95% confidence" ([#697 decision 7424072352](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7424072352) item 2). Basis: [#720](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/720).

7. **Repeat timeline.** When the plan sets or changes a scenario's configurations, kill or stop sequence, load duration or member windows, it carries the `Repeat timeline:` field of docs/agents/factory.md "Plan template", filled as that field states.
8. **Live facts.** When the plan states a live fact as unknown, raises it as an open question, or lists it as a deployment assumption, apply docs/agents/factory.md "Item lifecycle" step 1 "Live facts" first.
