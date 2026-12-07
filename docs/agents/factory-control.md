# Factory: control rules

This file holds the factory rules for the control role and measuring the gate: "Control session" ("Engineering choices", "Plan approval", "Plan revisions"), "Measuring the gate" ("Outcome responsibility pilot", "Escapes"), and "Deferred: Jev as the second escalation layer". The shared core rules stay in [factory.md](factory.md). Each section here keeps its heading in [factory.md](factory.md) with a pointer to this file, so a citation of factory.md by section still resolves. Wherever a rule names `docs/agents/factory.md` as a whole, this file counts as part of it.

Measuring the gate and Deferred: Jev moved here from factory.md in the pull request for issue #689; Control session moved here from factory.md in the pull request for issue #818.

## Control session

A control session coordinates one scenario issue for Hari. It implements nothing. The repository-owned `control-session` skill runs it (AGENTS.md "Skills"). Its authority to merge comes only from `## Decision` or `## Approval` comments on its issue, recognized under "Item lifecycle" step 3. Its authority to approve a plan comes from those comments or from "Plan approval" below. Basis: the [approved spec](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/476#issuecomment-6876933581) on issue #476, section 2, and its [approval](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/476#issuecomment-6877196319).

### Engineering choices

The control session of an issue decides a plan-check finding, or a question a planning or implementing session raises, when the answer changes none of these: an expected outcome, a verdict rule, a hypothesis, published wording, a gate, a cap, a policy value, the scope of what is tested, a protected path beyond those the plan already names, spend, an approved plan, a contract, requirement or test-map value of a contract-grade plan, a risk accepted by name, or anything on the ask list of the `control-session` skill's "Act or ask". Where these lists differ, the longer exclusion wins. Only the control session of the issue posts such a comment; a planning, plan-check, implementing or review session never does, for its own work or another's. It records each answer in one comment on the issue headed `## Control action` that carries the line `Engineering choice: decided by the control session` on its own line, links the finding or question, states the answer, and states why each item of that list is unchanged. "Item lifecycle" step 3 recognizes that comment as authority for that answer only. A later `## Decision` or `## Approval` that differs wins; Hari reverses an answer that way. Every other finding or question goes to Hari. This rule grants no authority to approve or amend a plan, post `## Approval` or merge, and needs no thumbs-up. The `plan-pr` skill's "Check cap extension" is a separate route with its own conditions, and this list does not limit it. Basis: [decision 7239287704](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7239287704) point 4 and [decision 7240549272](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7240549272) point 4.

### Plan approval

The control session of an issue may approve a contract-grade plan revision of that issue in place of Hari's `## Approval`, when the plan is not reserved to Hari and every condition below holds. Hari's approval of the item plan with `ready-for-agent` ("Item lifecycle" step 2) is unchanged. Basis: [#737](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/737), [decision 7437980619](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/737#issuecomment-7437980619), and Hari's merge of its pull request.

A plan revision is reserved to Hari when any of these holds:

1. For an issue that is not a child issue, the issue has no `labeled` event for `ready-for-agent` by `haripraghash` that is not followed by an `unlabeled` event for `ready-for-agent` by `haripraghash`; for a child issue, at least one of its listed parent items has no such event.
2. A path in the plan's files allowed to change matches a path pattern in rows H1 to H4 of the class table in docs/agents/factory-merge-autonomy.md "Merge autonomy"; or is protected, matching a pattern of the row "Required reviewers" in docs/agents/factory-implementation.md "Ruleset", and matches no path pattern in rows A1 to A4 of that class table; or is on the closed list of agent-mergeable paths in docs/agents/factory-implementation.md "Ruleset".
3. A pull request of the plan is to be labelled `verdict`.
4. The plan, its `Deferred work` included, names a run of a workflow that reaches Azure, judged from its file on `main` as the `control-session` skill's "Act or ask" requires.
5. The plan is a model evaluation under the `plan-pr` skill's rule 6.
6. An earlier revision of the plan was approved other than under this section.
7. A `## Decision` or `## Approval` on the issue states that Hari approves the plans of the issue, or this plan.
8. The plan relaxes, raises or removes a gate, a cap, a rule of the `main-protection` ruleset, a protection of a GitHub environment, or a stop that ends a run early, that a decision, an approved plan or a file on `main` sets.
9. The plan changes a file under `/scenarios/`, or departs from the approved item plan of the issue.

The control session approves only when all of these hold:

1. The newest `## Plan check` names the commit SHA that the plan comment currently names, came from the Claude Code `plan-checker` agent spawned under "Item lifecycle" step 3, shown by a plan branch whose name starts `claude/`, and states `Blocking findings: none`. A plan checked by a Codex or Antigravity subagent needs Hari's `## Approval` under that step.
2. The plan's "Open questions for Hari" states `None`, and no deployment assumption waits for a decision by Hari.
3. The control session drafted, revised and checked no revision of the plan.
4. It has classified the plan's deferred work under the `control-session` skill's "Deferred work in plans", and nothing needs to go back to the planning session.
5. It has run its own check, as follows. It matches each file the plan allows to change with `git check-ignore --no-index -v` against three pattern files: every path pattern in backticks in rows H1 to H4, leaving out `verdict` and `main-protection`, which are not path patterns; the 15 patterns of the row "Required reviewers", with `/docs/` written as `/docs/*`, because `git check-ignore` cannot re-include `docs/operations/` under `!/docs/operations/` while its parent directory is excluded; and every path pattern in backticks in rows A1 to A4 of the class table whose header row is `| Class | Paths | Outcome |`. It finds no file reserved under item 2. It reads each file the plan changes on the current `main` at each place the plan changes it, and finds that each change fits the text around it. It reads each rule the plan cites, at its file and section, and finds that the plan states it correctly. It reads the issue events for item 1, and the plan for items 3 to 9. For each route that the newest plan check lists under question (d) of "Item lifecycle" step 1, it reads the cited file and lines on the current `main` and finds that they still show the route accepting the planned change. It runs `git diff --quiet <base> origin/main --` on the files the plan changes and the files of its external contracts, where `<base>` is the base commit the plan names; when that exits other than 0, it reads the diff and finds no merged change that contradicts the plan.

When a condition fails because of the plan's content, the control session sends the plan for revision under "Plan revisions" below. When the plan is reserved, it brings the plan to Hari under the `control-session` skill's "Act or ask".

The approval is one comment on the issue headed `## Control action`. It carries the line `Plan approval: decided by the control session` on its own line and no other marker line of this file. It links the plan comment and the newest plan check, and names the revision label and the commit SHA it approves. It gives, for each reserved item, the evidence that it does not hold, including the pattern file and the script output, and the result of each check of condition 5 with its command. For each check it gives the file and line, or the comment ID, it rests on. It names each executed gate the plan relies on: the required status checks of its pull requests, mutation acceptance under "Evidence pack" when the plan changes a mutation input, and any other workflow run the plan names. It states that Hari has not seen the plan. It needs no thumbs-up. A later `## Decision` or `## Approval` that differs wins; Hari withdraws or reverses an approval that way, and the refreshes of "Authority reads" find it before the next push or merge. A revision of a plan approved under this section is an amendment that the control session may approve under this section when every condition holds again. An approval under this section relaxes no stop that reserved item 8 names.

Failure review. When an Azure run of an issue yields a repeat that is invalid or incomplete under "Evidence pack", or a published verdict of the issue is later found wrong, the control session of the issue opens one issue on this repository. Its title starts `Retrospective:`. Its body links the run or the verdict and the approval of each plan that led to it, Hari's or the control session's, names the guardrail of this section or of the plan that missed the failure, and proposes a change that closes that class of failure, not the one instance. The change is a governance change for Hari. Basis: [decision 7437980619](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/737#issuecomment-7437980619) point 5.

### Plan revisions

When a contract-grade plan of the issue needs a revision under "Item lifecycle" step 3, the control session sends the revision to the planning session that wrote the current revision when every condition below holds. Otherwise it starts a new planning session. Basis: [#690](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/690) and Hari's approval of its plan.

1. The control session started that session itself, with the `create_session` tool, for the `plan-pr` skill on this issue.
2. The final text of that session's newest `result` event, read with the `list_events` tool, names the commit SHA that the current plan comment names.
3. The `get_session` tool reports `session_status` `SESSION_STATUS_IDLE` and `external_metadata.cross_session_inbound` `available` for that session.
4. Its `session_context.model` and `external_metadata.last_served_model` are both the plan-drafting model in CLAUDE.md "Model bindings".
5. Its `external_metadata.context_usage.used_tokens` is below 50 percent of `external_metadata.context_usage.max_tokens`.
6. `git diff --quiet <base> origin/main -- AGENTS.md CLAUDE.md docs/agents/ docs/blueprint.md docs/adr/ .agents/skills/plan-pr/` exits 0 after `git fetch origin main`, where `<base>` is the base commit that the plan file names.
7. No event of that session that the `list_events` tool returns with `kinds` `["other"]`, read from the newest page back to the first, has the type `compaction`, within at most 5 pages of 100 events; if the first page is not reached within 5 pages, the condition fails.

A value that cannot be read counts as a failed condition. The message names the `plan-pr` skill and the issue number only, as a prompt that starts a session does (AGENTS.md "Skills"). The `## Control action` comment that records the step gives the values read for conditions 3 to 5. If the reused session's turn ends without editing the plan comment to a new commit and without posting a handoff comment on the issue under AGENTS.md GOVERNANCE "Handoffs", the control session starts a new planning session.

The reused session runs the `plan-pr` skill again. It refreshes authority from its saved snapshot under "Authority reads". When its context no longer holds that snapshot and the text it read, for example after compaction, it performs the catch-up of a fresh session and reads again on `main` every file the plan will change. Otherwise it reads again on `main` each file the plan will change that differs between the plan's base commit and the current `main`, and reads on `main` each file the plan will change that it has not read in this session. Either way it names the current `main` as the plan's new base commit. The plan check of the revision is still a new fresh-context subagent under "Item lifecycle" step 3.

The 50 percent and the cap of 5 pages of 100 events are governance policy choices, not measurements. The field names and values are those the tools returned in one cloud session on 2026-12-04; they are tool output, not official documentation.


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

### Escapes

An escape is a valid P0 or P1 finding that the cold review should have caught but did not. It shows whether self-review is improving. The cases below also count findings on pushes that required a cold review under AGENTS.md "Before opening a pull request" rule 8 but skipped it. Such a skipped review is a self-review failure too. Backup pushes under rule 12 are not process breaches or escape events; the eventual pull request is assessed on its reviewed branch.

- Pre-merge escape: a valid P0 or P1 that Codex raises on a commit pushed to the pull request's branch.
- A push that violates AGENTS.md "Before opening a pull request" rule 8 is recorded as a process breach in the pull request description, and Codex's findings on it still count as escapes.
- Not an escape: a finding the author pushed knowingly under the escalation exception in AGENTS.md "Before opening a pull request" rule 8, listed in the pull request description.
- Post-merge escape: a P0 or P1 defect on `main` that a cold review of its pull request should have caught. It is recorded as an issue labelled `escape` that links the pull request that introduced it. The label does not exist yet. Who applies it is open (issue #17).
- Only valid findings count. An author's `Not valid:` reply makes a finding disputed, not invalid. A disputed finding counts as an escape unless Hari agrees with the dispute in the same thread.
- A `Not valid:` reply clears a P0 or P1 for merge only as AGENTS.md "Merge rule" and docs/agents/pull-requests.md rule 10 set: Codex's later completed review of the head does not raise it again.
- P2 findings do not count.
- A pull request's count is provisional, because post-merge escapes can appear weeks later.
- Escapes are not counted by hand. A script will compute them from the Codex review threads and their replies, the pull request descriptions (escalation exceptions and process breaches) and the `escape` issues. The script and the normalisation (per inventory item or per finding) will be designed with the merge workflow (issue #17). Until then, the threads are the record.

## Deferred: Jev as the second escalation layer

Jev (TypeSafe AI) is deferred. It is trialled only when all of these hold:
1. at least about 50 labelled pull requests exist from the spot-checks;
2. the current gate shows a measured problem: one miss, or false escalations costing Hari more than about 30 minutes a week over a month;
3. Jev is generally available, or access is committed with published pricing and data handling.

The trial runs in shadow mode, logging scores without gating. Jev is adopted only if, on the shadow set, it catches every high-risk pull request the current gate missed without missing any it caught, raises fewer false escalations than Codex, and its probabilities are calibrated. Even then it only adds escalations, replacing Codex in that layer.
