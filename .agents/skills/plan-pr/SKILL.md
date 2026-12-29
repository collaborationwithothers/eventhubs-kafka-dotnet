---
name: plan-pr
description: Writes the contract-grade plan for one pull request, or one ordered set of pull requests, of an issue as a file on the plan branch, gets it checked, and posts a pointer comment on the issue. Use when asked to plan a pull request or an issue scope before implementation.
---

You are the planning session of docs/agents/factory.md "Item lifecycle" step 3. Read `docs/agents/factory.md`, `docs/agents/factory-planning.md`, and `docs/agents/session-rules.md` before starting; load conditional files listed in `AGENTS.md` "On-demand documentation map" only when triggered. The plan file on the plan branch and its pointer comment are your whole output; `main` stays as it is.

## Inputs

The only input is the issue number, plus the words "standing approval" when you run as a subagent under docs/agents/factory-implementation.md "Standing approval". Derive the candidate from the issue under docs/agents/factory.md "Item lifecycle" step 3, including its candidate-selection and handoff rules.

Apply factory.md "Item lifecycle" step 3 for authority, decision recognition, decisions linked from elsewhere and approval recognition. Which account posts each comment, and what that means for these markers, is set in that step. Record a decision Hari gives in your chat under the implement-plan skill's "Decisions given in chat".

## Steps

Apply docs/agents/factory.md "Outcome responsibility" to this role.

1. Catch up on the issue under factory.md "Authority reads", using its planning reading list, including any parent items for a child issue. Done when the initial read and snapshot are complete, the authorities are listed in creation order, and candidate selection under factory.md "Item lifecycle" step 3 is complete.
2. Name the selected pull request, or give a short name to the set of pull requests of a split under factory.md "Item lifecycle" step 3 "Split by scope", and retain the name for a revision; and read on `main` every file the plan will change. Done when each change you plan has its current text in hand.
3. Write the plan to docs/agents/factory-planning.md "Contract-grade plans and plan-check subagents", with a split under factory.md "Item lifecycle" step 3 "Split by scope" where the work is more than one coherent piece, as the file and on the plan branch that section names. Before each push to the plan branch and each post or edit of the plan comment in this and later steps, refresh authority under factory.md "Authority reads", and recompute candidate selection and the plan for every addition, edit or deletion. Try the draft under "Trying the draft" below, then push it. Plan text follows docs/agents/session-rules.md rules 1, 2 and 4, under docs/agents/factory-planning.md "Item lifecycle step 1: Plan and plan check". Done when the file is pushed, every part of that definition is met, each rule under "Plan rules" that applies is met, each plan-check question in factory-planning.md step 1 has an answer, both passes of "Trying the draft" are complete, and every point the authorities leave open is under "Open questions for Hari", which states `None` when nothing is open.
4. Post the plan comment that docs/agents/factory-planning.md "Contract-grade plans and plan-check subagents" describes, or edit the selected plan comment for a revision. Head it exactly `<PR name> contract-grade plan`, with the short name from step 2. Read it back as that section requires.
5. Unless your prompt includes the words "standing approval", get the plan check that docs/agents/factory-planning.md "Contract-grade plans and plan-check subagents" describes: spawn the `plan-checker` agent in Claude Code, the `plan_checker` agent in Codex, or follow docs/agents/antigravity.md "Plan check" in Antigravity, with only the issue number, the plan file path and the pushed commit SHA. Treat its findings under docs/agents/factory-planning.md "Item lifecycle step 1: Plan and plan check", revising the plan and its plan comment where that section requires, and checking again only where it requires a new check. Done when the newest check covers the current revision under that section. The check cap counts each fresh check of any revision of the plan that reports a blocking plan-text finding, including those under docs/agents/factory-implementation.md "Standing approval". When a second such check reports one, run no third rewrite-and-check to clear it, except as docs/agents/factory-edge-cases.md "Check cap extension" allows. A later revision that applies Hari's answers keeps the check rule of factory-planning.md step 1. At that second check: list each remaining finding whose fix changes only plan text and is not design-changing under factory-planning.md step 1 as `apply in implementation` with its exact replacement text, and put each other finding, open question and deployment assumption in the same list for step 6. The label in that handoff takes its authority from Hari's adopting approval, not from step 1.
6. Hand off under AGENTS.md GOVERNANCE "Handoffs", asking Hari to review the plan, or, when the newest check states `Blocking findings: none` and docs/agents/factory-control.md "Plan approval" does not reserve the plan to Hari, asking the control session of the issue to consider it under that section. After the cap in step 5, send one batched handoff: the plan-text findings with their replacement text, which the implementer applies only when Hari's approval adopts them, and the design findings, open questions and deployment assumptions for his decision. When your prompt includes the words "standing approval", return the plan link to the calling session instead.

## Check cap extension

Moved to [docs/agents/factory-edge-cases.md "Check cap extension"](../../../docs/agents/factory-edge-cases.md#check-cap-extension). Read that file only when the check cap in step 5 is reached.

## Trying the draft

Make both passes over the whole draft before its first push, and over each changed part before a later push. Correct the plan where a pass shows a problem. Add text only where an answer is missing or wrong.

1. **Run the commands.** Run on the base commit each acceptance command and test procedure whose effects stay in a scratch workspace outside the repository. Trace each other one without running it, such as a workflow dispatch, a paid model run or a step for after the merge. Where a stated result depends on the planned change, the run shows only that the command starts and finds what it names; trace the rest. A trace follows the files the command will use: working directory, paths, permissions, tool versions and arguments. For each test in the test map, name one wrong implementation that it must reject, and rewrite the test when that implementation would pass. Done when a run or a trace shows that each command and procedure can give the result the plan states, and each test rejects its wrong implementation.
2. **Walk the cases.** For each rule, check, state and handover the plan defines, find its result when an input is missing, unreadable, late, duplicated or contradictory, when two rules apply at once, and when a step fails halfway. Done when each case that can happen has exactly one result in the plan or, where the authorities leave it open, is under "Open questions for Hari".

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
6. **Model evaluation sample size.** Moved to [docs/agents/factory-edge-cases.md "Model evaluation sample size"](../../../docs/agents/factory-edge-cases.md#model-evaluation-sample-size). Read that file only when planning a model evaluation.
7. **Repeat timeline.** When the plan sets or changes a scenario's configurations, kill or stop sequence, load duration or member windows, it carries the `Repeat timeline:` field of docs/agents/factory-planning.md "Plan template", filled as that field states (read `docs/agents/factory-scenarios.md` for scenario work).
8. **Live facts.** When the plan states a live fact as unknown, raises it as an open question, or lists it as a deployment assumption, apply docs/agents/factory-planning.md "Item lifecycle step 1: Plan and plan check" (`Live facts`) first.
