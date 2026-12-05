# Control plan approval contract-grade plan

Revision: 3. Base commit: `main` at `d9eb130adbf77bfe148db44f2c90eabf465e0871`.

This plan covers one pull request, `control-plan-approval`. It lets the control session of an issue approve a contract-grade plan in place of Hari's `## Approval`, after a clean plan check and a recorded check of its own, and keeps with Hari every plan that touches spend, published content, governance, Azure identity or network, or the verifier source. It carries the six guardrails of Hari's decision 7437980619, and applies his decision 7438690935, which answered every open question.

## 1. What changed

Revision 3. Changes since revision 2 (commit `6da6536291b6bec43b011799b2596df9e77b9b7e`), applying [decision 7438690935](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/737#issuecomment-7438690935), which adopts every recommendation of [handoff 7438243990](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/737#issuecomment-7438243990) on [check 7438232544](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/737#issuecomment-7438232544):
- Finding 1: C9 gains reserved item 9 (changes under `/scenarios/`, or a departure from the approved item plan). C12 is narrowed: it lifts from the ask list only timeouts, failure names and policy values that a clean plan pins in code outside `/scenarios/`, and protected paths in classes A1 to A4; a scope change, a protocol sequence and every other ask-list item stay on it. R8 and R13 follow.
- Finding 2, option (b): the narrow reading of guardrail 1 is stated in section 5a, section 10 (b) and section 14 (Q1).
- Finding 3: C9 condition 5 names the class table by its header row; section 7 counts 6 A patterns.
- Finding 4: C11 also lets the control session open a retrospective issue under "Failure review". R14 follows.
- Finding 5 and Q7: the approval stays a `## Control action` comment; section 10 (b) records the departure from the body's `## Approval`.
- Non-blocking fixes adopted by the decision, point 3: condition 5 reads the plan for reserved items 3 to 9, item 8 included; reserved item 1 ignores a label that a later `unlabeled` event by `haripraghash` removed.
- Section 14 states `None` and records the answers to Q1 to Q7.
- Section 3's size estimate is recounted by script for the added reserved item.

This revision changes the reserved list, the conditions of C9 and the ask-list text, which are gates, so it gets a new check (docs/agents/factory.md "Item lifecycle" step 1).

## 2. Goal and authority

Goal: remove Hari's per-plan approval click for plans that only decide how to build something, while every decision about what to test, what to spend and what to publish stays with Hari. Hari has said he does not read plans, so his click on such a plan adds an enforced stop but no content check (issue body, paragraph 1).

Authority, in creation order:

1. [Issue #737 body](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/737), author `haripraghash-bot` (`MEMBER`), `updated_at` 2026-12-05T12:28:26Z. Title: "Governance: the control session approves item plans; Hari decides scope, spend, expected outcomes and verdicts". Proposal points 1 to 4 and three open points: a closed list of "what" (Hari) versus "how" (control session) plans; whether a control approval needs Hari's thumbs-up; the interaction with `ready-for-agent`. "Governance change: AGENTS.md and docs/agents/factory.md are Hari-only paths, so Hari's merge of the pull request is the decision."

2. [Decision 7437980619](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/737#issuecomment-7437980619), 2026-12-05T12:28:56Z, author `haripraghash-bot` (`MEMBER`, `user.id` 303996504), not edited. It records Hari's decision given in the issue 651 control session chat. It carries no `Confirmation: thumbs-up required` line; it relaxes no gate or cap, accepts no risk by name and amends no approved plan, so it needs none (docs/agents/factory.md "Item lifecycle" step 3). "The plan for this issue includes each of these, or states why one cannot be had": six guardrails, mapped in section 5a.

3. [Decision 7438690935](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/737#issuecomment-7438690935), 2026-12-05T13:23:03Z, author `haripraghash-bot` (`MEMBER`), not edited. It records Hari's answer, given in the issue 651 control session chat, to handoff 7438243990 on revision 2: point 1 adopts the recommendations on findings 1, 3, 4 and 5 and option (b) on finding 2; point 2 answers Q1 to Q7 as recommended; point 3 adopts the two non-blocking fixes. It relaxes no gate or cap, accepts no risk by name and amends no approved plan, so it needs no thumbs-up (docs/agents/factory.md "Item lifecycle" step 3).

The other comments on the issue at the catch-up of 2026-12-05T13:24Z are this plan's pointer comment, its two checks (7438144720, 7438232544) and the handoff (7438243990), none of which is authority.

Reading of the body taken by this plan:

- The body says "item plans". In docs/agents/factory.md "Item lifecycle", an item plan (step 1, approved by `ready-for-agent` in step 2) holds the hypotheses, decision rules and expected outcome file; those are "what" decisions under proposal point 2. The per-pull-request approval that costs Hari a click per plan is the contract-grade plan `## Approval` of step 3. This plan moves only the step 3 approval and leaves step 2 unchanged. Open question Q3.
- Proposal point 2, and decision 7437980619 point 6, keep "spend beyond a cap" with Hari, so a control-approved plan may in principle name Azure runs within its cap. Decision point 1 allows "No Azure dispatch under a control-session approval until the #736 local rehearsal shows every configuration producing a counted repeat." That rehearsal is not on `main` (issue #736 is open, read 2026-12-05), so no plan can show it yet. This plan therefore reserves to Hari every plan that names an Azure run (C9 reserved item 4) until #736 merges, and defers to a later governance pull request the rule that replaces item 4 with the rehearsal condition (section 12, D2). Q1, answered by decision 7438690935.

Context, not authority, because no decision on #737 links and adopts it (docs/agents/factory.md "Item lifecycle" step 3):

- [#404 decision 6752430614](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6752430614), author `haripraghash` (`MEMBER`), 2026-11-09. Point 2, "Standing plan approval", let the control session post `## Approval` for four named pull requests when a fresh reproduction check session reported a pass, a fresh check stated `Blocking findings: none`, and "Open questions for Hari" stated `None`. This plan has no reproduction check; C9 condition 5's own check by the control session takes its place. Point 1 holds the list the `control-session` skill copies as its ask list. This plan generalizes point 2 and keeps point 1's list for open questions only (Q5).
- docs/agents/factory-implementation.md "Merge autonomy" (line 63) records Hari's statement that he reads neither plans nor diffs (issue #696) and the classes H1 to H4 of paths that stay with Hari.

## 3. Scope

One pull request, `control-plan-approval`, from a branch `claude/737-<name>`.

Files allowed to change:

- `docs/agents/factory.md`
- `docs/agents/factory-implementation.md`
- `.agents/skills/control-session/SKILL.md` (`.claude/skills/control-session` is a symlink to it; `ls -la` on the base commit)
- `.agents/skills/plan-pr/SKILL.md` (`.claude/skills/plan-pr` is a symlink to it)
- `scripts/tests/test_decision_log.py`

Paths that must not change: `AGENTS.md`, `CLAUDE.md`, `docs/blueprint.md`, `scripts/decision-log.py`, `.github/`, `.claude/agents/`, `.codex/`, `docs/operations/`, `results/`, `scenarios/`, `src/`, `tests/`, `infra/`, and every other path not listed above.

AGENTS.md needs no change: GOVERNANCE "Merge rule" bullet 3 names "Hari's `## Approval`" and stays true because R2 reserves every path on the closed agent-mergeable list; hard safety rule 8 lets the control session dispatch "a run that an approved plan of that issue names", and R2 reserves every plan that names an Azure run, so no control-approved plan names one; "Skills" keeps `ready-for-agent` as Hari's item approval.

Size estimate (AGENTS.md hard safety rule 11; basis: a script over the literal texts in section 5, run 2026-12-05, counting each replaced line as one removed and one added line, the C9 block with one blank line before and after it, and an estimated 7 lines for the C16 test method modelled on test_control_marker_must_be_its_own_line): 5 files, about 52 added and 14 removed lines. Several changed lines are long single-line paragraphs. Size is reported, not enforced.

## 4. External contracts

These strings are read by other sessions and must be exact:

- K1. The marker line `Plan approval: decided by the control session`, alone on its own line, in a comment whose first non-empty line starts `## Control action`.
- K2. The section heading `### Plan approval` under `## Control session` in docs/agents/factory.md, cited as docs/agents/factory.md "Control session" "Plan approval".
- K3. `scripts/decision-log.py` does not print a `## Control action` comment that carries K1 and not the line `Engineering choice: decided by the control session` (base commit, `scripts/decision-log.py` lines 21 to 22 and 64 to 65). The catch-up selects it instead (C3).

## 5. Changes, with literal text

Each change gives the place on the base commit, the old text where it replaces text, and the new text.

### C1. docs/agents/factory.md, line 7 (status paragraph)

Append to the end of the paragraph, after "route evidence in the plan check; Hari's merge of that pull request is the approval.", after one space:

```text
Amended in the pull request for issue #737: the "Decisions taken" row "Hari's touchpoints per item", "Authority reads", "Decision log", "Item lifecycle" step 3 and "Control session", plan approval by the control session; Hari's merge of that pull request is the approval.
```

### C2. docs/agents/factory.md, line 20 ("Decisions taken" table)

Old:

```text
| Hari's touchpoints per item | Approve the plan; approve the verdict from the evidence pack |
```

New:

```text
| Hari's touchpoints per item | Approve the item plan with `ready-for-agent`; approve each contract-grade plan that "Control session" "Plan approval" reserves to him; approve the verdict from the evidence pack |
```


### C3. docs/agents/factory.md, line 85 ("Authority reads", catch-up, second bullet)

Old:

```text
each `## Control action` comment that carries the line `Engineering choice: decided by the control session` or the line `Check cap extension: decided by the control session`,
```

New:

```text
each `## Control action` comment that carries the line `Engineering choice: decided by the control session`, the line `Check cap extension: decided by the control session` or the line `Plan approval: decided by the control session`,
```

### C4. docs/agents/factory.md, line 78 ("Authority reads" table, row "Implementation")

Old:

```text
the `## Approval` comment that approves it if any,
```

New:

```text
the `## Approval` comment, or the `## Control action` comment under "Control session" "Plan approval", that approves it if any,
```

### C5. docs/agents/factory.md, line 106 ("Decision log")

Old:

```text
It does not print a `## Control action` comment that carries the line `Check cap extension: decided by the control session`; the catch-up in "Authority reads" selects those.
```

New:

```text
It does not print a `## Control action` comment that carries the line `Check cap extension: decided by the control session` or the line `Plan approval: decided by the control session`; the catch-up in "Authority reads" selects those.
```

### C6. docs/agents/factory.md, line 133 ("Item lifecycle" step 3, authority bullet)

After the sentence "So does a `## Control action` comment that carries the line `Check cap extension: decided by the control session`, under the `plan-pr` skill's "Check cap extension", for that extension only." insert, after one space:

```text
So does a `## Control action` comment that carries the line `Plan approval: decided by the control session`, under "Control session" "Plan approval", for the approval of the plan revision it names only.
```

### C7. docs/agents/factory.md, line 138 ("Item lifecycle" step 3, approval paragraph)

Four replacements in that paragraph:

1. Old: `After Hari approves the plan in a comment on the issue, or the plan is approved under "Standing approval", a session implements that plan`
   New:

   ```text
   After Hari approves the plan in a comment on the issue, the control session approves it under "Control session" "Plan approval", or the plan is approved under "Standing approval", a session implements that plan
   ```
2. Old: `Under Hari's approval it is a fresh session;`
   New:

   ```text
   Under Hari's approval or the control session's it is a fresh session;
   ```
3. Old: `for a contract-grade plan it also names the commit SHA it approves.`
   New:

   ```text
   for a contract-grade plan it also names the commit SHA it approves. The control session's approval is the comment that "Control session" "Plan approval" sets, and it also names the commit SHA it approves.
   ```
4. Old: `Amendments also need Hari's approval.`
   New:

   ```text
   Amendments also need Hari's approval, except as "Control session" "Plan approval" allows.
   ```

### C8. docs/agents/factory.md, line 149 ("Control session", first paragraph)

Old:

```text
Its authority to approve plans or merge comes only from `## Decision` or `## Approval` comments on its issue, recognized under "Item lifecycle" step 3.
```

New:

```text
Its authority to merge comes only from `## Decision` or `## Approval` comments on its issue, recognized under "Item lifecycle" step 3. Its authority to approve a plan comes from those comments or from "Plan approval" below.
```

### C9. docs/agents/factory.md, new subsection after "### Engineering choices" and before "### Plan revisions"

Insert, with one blank line before and after:

```
### Plan approval

The control session of an issue may approve a contract-grade plan revision of that issue in place of Hari's `## Approval`, when the plan is not reserved to Hari and every condition below holds. Hari's approval of the item plan with `ready-for-agent` ("Item lifecycle" step 2) is unchanged. Basis: [#737](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/737), [decision 7437980619](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/737#issuecomment-7437980619), and Hari's merge of its pull request.

A plan revision is reserved to Hari when any of these holds:

1. For an issue that is not a child issue, the issue has no `labeled` event for `ready-for-agent` by `haripraghash` that is not followed by an `unlabeled` event for `ready-for-agent` by `haripraghash`; for a child issue, at least one of its listed parent items has no such event.
2. A path in the plan's files allowed to change matches a path pattern in rows H1 to H4 of the class table in docs/agents/factory-implementation.md "Merge autonomy"; or is protected, matching a pattern of the row "Required reviewers" in docs/agents/factory-implementation.md "Ruleset", and matches no path pattern in rows A1 to A4 of that class table; or is on the closed list of agent-mergeable paths in docs/agents/factory-implementation.md "Ruleset".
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
```

### C10. docs/agents/factory-implementation.md, line 9 ("Standing approval")

After the sentence "Only a check from that subagent can approve a plan under this section." insert, after one space:

```text
A plan revision reserved to Hari under docs/agents/factory.md "Control session" "Plan approval" is never approved under this section; the session hands off to Hari under AGENTS.md GOVERNANCE "Handoffs".
```

(Q4, answered by decision 7438690935.)

### C11. .agents/skills/control-session/SKILL.md, line 18 ("Act or ask", condition 1)

Old:

```text
decides an engineering choice under docs/agents/factory.md "Control session" "Engineering choices",
```

New:

```text
decides an engineering choice under docs/agents/factory.md "Control session" "Engineering choices", approves a plan under docs/agents/factory.md "Control session" "Plan approval", opens a retrospective issue under its "Failure review",
```

### C12. .agents/skills/control-session/SKILL.md, line 24 (ask list)

Append to the end of the paragraph, after "so dispatching it is not on the ask list (AGENTS.md hard safety rule 8).", after one space:

```text
A plan approval that docs/agents/factory.md "Control session" "Plan approval" allows is not on the ask list as a pass of the plan approval gate, for a timeout, failure name or policy value that the approved plan pins in code outside `/scenarios/`, or as a protected path not already decided when the path is in classes A1 to A4 of the class table in docs/agents/factory-implementation.md "Merge autonomy"; a scope change, a protocol sequence, every other item of the ask list, an open question in a plan, and every plan that section reserves to Hari, stay on it.
```

(Q5, answered by decision 7438690935.)

### C13. .agents/skills/control-session/SKILL.md, line 26

Old:

```text
This skill grants no authority to post `## Approval` or to merge; that still comes only from a decision on the issue (docs/agents/factory.md "Control session").
```

New:

```text
This skill grants no authority to post `## Approval` or to merge; that still comes only from a decision on the issue (docs/agents/factory.md "Control session"). You approve a plan only as docs/agents/factory.md "Control session" "Plan approval" sets, never under a `## Approval` heading.
```

### C14. .agents/skills/control-session/SKILL.md, line 28

Old:

```text
except as "Engineering choices" there sets and as the `plan-pr` skill's "Check cap extension" sets.
```

New:

```text
except as "Engineering choices" and "Plan approval" there set and as the `plan-pr` skill's "Check cap extension" sets.
```

### C15. .agents/skills/plan-pr/SKILL.md, line 23 (step 6)

Old:

```text
6. Hand off under AGENTS.md GOVERNANCE "Handoffs", asking Hari to review the plan.
```

New:

```text
6. Hand off under AGENTS.md GOVERNANCE "Handoffs", asking Hari to review the plan, or, when the newest check states `Blocking findings: none` and docs/agents/factory.md "Control session" "Plan approval" does not reserve the plan to Hari, asking the control session of the issue to consider it under that section.
```

### C16. scripts/tests/test_decision_log.py, after `test_control_marker_must_be_its_own_line`

Add one test method to the same class, `test_plan_approval_control_action_is_not_printed`: a comment with ID 1, created `CREATED`, login `haripraghash-bot`, body `"## Control action\n\nPlan approval: decided by the control session\n\nApproved."`, written as `7.json`; `self.offline("--issue", "7")` output contains `"\nNo decision or approval comments.\n"` and `self.entry_headings(out)` equals `[]`. The test pins K3; it passes against the unchanged `scripts/decision-log.py`.

## 5a. Guardrails of decision 7437980619

| Point | Where this plan carries it |
|---|---|
| 1. Executed gates carry the weight; no Azure dispatch under a control approval until the #736 rehearsal shows every configuration with a counted repeat | Cannot be had yet: the rehearsal is not on `main`. C9 reserved item 4 reserves every plan that names an Azure run, so no dispatch happens under a control approval at all. D2 replaces item 4 with the rehearsal condition once #736 merges. CI and mutation acceptance stay required as they are; the approval record names them (point 4). Read narrowly, as decision 7438690935 adopts: a control-approved plan that changes harness code but names no run can merge, and a later run under a plan Hari approved executes that code (section 10 (b)). |
| 2. Separation: never approves a plan it drafted or revised; only after a fresh-context check with no blocking findings | C9 conditions 3 and 1 |
| 3. Machine-enforced stops stay outside agent judgement | C9 reserved item 8, and the sentence "An approval under this section relaxes no stop that reserved item 8 names." No ruleset, environment or workflow file changes (section 3). |
| 4. A written approval record with file and line, and the executed gates relied on | C9, approval comment paragraph |
| 5. Failure review by retrospective issue | C9, "Failure review" paragraph; C11 lets the control session open the issue. Read literally, it applies to every Azure run and every verdict of the issue, whoever approved the plan. |
| 6. Hari's reserved decisions | C9 reserved items 1 to 5 and 8; section 8 |

## 6. Requirements

- R1. WHEN a control session meets every condition of C9 for a plan revision that no item of C9's reserved list covers, THEN it may post the C9 comment, and an implementing session recognizes that comment as the approval of that revision (C4, C6, C7).
- R2. WHEN any reserved item of C9 holds, THEN no control session approves the plan and no session treats a `## Control action` as its approval; the plan waits for Hari's `## Approval` (C9).
- R3. WHEN the newest plan check does not name the current commit SHA, or does not state `Blocking findings: none`, or the plan's open questions are not `None`, THEN the control session does not approve (C9 conditions 1 and 2).
- R4. WHEN a path the plan allows to change matches an H1 to H4 pattern, THEN `git check-ignore --no-index -v` prints a line for it and R2 applies (C9 reserved item 2).
- R5. WHEN a later `## Decision` or `## Approval` differs from a control approval, THEN the later comment wins under "Item lifecycle" step 3, and an implementing session finds it at its next refresh (C9, last paragraph; factory.md "Authority reads").
- R6. WHEN `scripts/decision-log.py` reads a `## Control action` comment that carries K1 and not the engineering-choice line, THEN it prints no entry for it (C5, C16).
- R7. WHEN an `implement-plan` session's standing-approval route meets a plan that C9 reserves to Hari, THEN it does not approve the plan and hands off (C10).
- R8. WHEN the control session approves a plan under C9, THEN the ask list does not stop it for a timeout, failure name or policy value that the plan pins in code outside `/scenarios/`, or for a path in classes A1 to A4; it still stops it for a scope change, a protocol sequence and every other ask-list item, and the approval decides no open question (C12).
- R9. WHEN a planning session ends with a clean check on a plan C9 does not reserve, THEN its handoff names the control session as the next step (C15).
- R10. WHEN a plan relaxes, raises or removes a gate, cap, ruleset rule, environment protection or early-stop rule, THEN it is reserved to Hari (C9 reserved item 8).
- R11. WHEN the control session approves, THEN its comment gives the file and line or comment ID of each check and names each executed gate the plan relies on (C9).
- R12. WHEN an Azure run of an issue yields an invalid or incomplete repeat, or a published verdict is found wrong, THEN the control session opens one issue whose title starts `Retrospective:` with the content C9 "Failure review" lists (C9).
- R13. WHEN a plan changes a file under `/scenarios/`, or departs from the approved item plan of the issue, THEN it is reserved to Hari (C9 reserved item 9).
- R14. WHEN "Failure review" applies, THEN the control session opens the retrospective issue without asking Hari first (C11).

## 7. Test map

Governance text has no runtime; the tests are scripted checks on the pull request's head, plus one unit test.

| Requirement | Test | Input | Expected |
|---|---|---|---|
| R1, R2, R3, R5, R8, R10, R11, R12, R13, R14 | T1 literal-text check | each non-empty line of each New or inserted text of C1 to C15 | `grep -cF -- <line> <file>` prints `1` for each |
| R1 | T2 marker count | `git grep -nF 'Plan approval: decided by the control session' -- docs/agents .agents/skills` | 4 lines: factory.md lines from C3, C5, C6 and C9 (C9 holds it once) |
| R4 | T3 reserved-path match | the three pattern files of C9 condition 5, built from the head; paths `docs/agents/new.md`, `scenarios/X9/expected.yaml`, `results/A/b.json`, `.claude/skills/x/SKILL.md`, `src/Parchwell.Verifier/New/A.cs`, `infra/ephemeral/identity_new.tf`, `src/a/packages.lock.json`, `docs/newarea/x.md`, `src/Parchwell.Harness/A.cs`, `docs/operations/x.md`, `tests/Parchwell.Verifier.Tests/A.cs`, `docs/networking/x.md` | reserved under item 2: the first eight (seven by the H file; `docs/newarea/x.md` by the required-reviewers file with no A match); not reserved: the last four (`tests/Parchwell.Verifier.Tests/A.cs` and `docs/networking/x.md` match the required-reviewers file and the A file) |
| R6 | T4 `test_plan_approval_control_action_is_not_printed` (C16) | as C16 | as C16 |
| R7 | T1 on C10 | | |
| R9 | T1 on C15 | | |
| all | T5 scope check | `git diff --name-only origin/main...HEAD` | exactly the five files of section 3 |
| all | T6 ASCII scan | each changed file | `grep -nP '[^\x00-\x7F]'` prints nothing |

T3 was dry-run on the base commit with git 2.43.0 and pattern files built by script from docs/agents/factory-implementation.md (21 H patterns, 6 A patterns, 15 required-reviewers patterns). With `/docs/` written as given, `docs/operations/x.md` matched the required-reviewers file; with `/docs/*`, it did not, and the twelve paths gave the expected result. `git check-ignore --no-index` matched paths that do not exist in the tree. gitignore(5) states: "It is not possible to re-include a file if a parent directory of that file is excluded."

## 8. Invariants and safety rules

- No AGENTS.md hard safety rule changes. Azure runs stay gated by hard safety rule 8 and ADR-023; C9 reserved item 4 keeps every plan that names one with Hari.
- GOVERNANCE "Verdict integrity" is unchanged: `expected.yaml`, `results/` and verdict pull requests are reserved (items 2 and 3).
- No merge authority changes. The `main-protection` ruleset still holds every Hari-only path for Hari's merge.
- A control approval never answers an open question; Hari or "Engineering choices" does that first, and the plan must be revised to state `None`.
- The rule of docs/agents/factory.md "Item lifecycle" step 1 that a plan changing live infrastructure is not approvable before a live smoke run of its design still binds a control approval.
- The rule is stated once, in docs/agents/factory.md "Control session" "Plan approval"; the other files cite it.

## 9. Deployment assumptions

None. The change is text and one unit test; no container, image or runtime behaviour is involved.

## 10. Plan-check questions

- (a) Effort scaled by a number unknown at planning time: none in the pull request; its edits are fixed. Each later control approval reads a number of routes and files fixed by the plan it approves, so it needs no cap.
- (b) Where the plan is stricter than its authority: there is no parent plan. Against the issue body, C9 reserves every plan that names an Azure run until #736 merges (decision 7437980619 point 1 allows no dispatch under a control approval before the rehearsal; item 4 also keeps the approval of such a plan, not only its dispatch, with Hari), reserves H2 to H4 paths, and protected paths no class covers, beyond "governance" (gate definitions, Azure identity and network, the verifier source, which the body does not mention), and C10 applies the same list to standing approval, which the body does not mention. Q1 and Q4. Against the body's "checked the plan against the code and the rules it cites", C9 condition 5 reads the code only at the places the plan changes and at the route sources, not the whole code the plan touches; that is the same reading a plan check makes under "Item lifecycle" step 1. Guardrail 1 of decision 7437980619 is read narrowly, as decision 7438690935 point 1 adopts (option (b) of handoff 7438243990 finding 2): a control-approved plan that changes harness code but names no run can merge, and a later run under a plan Hari approved then executes that code, because `.github/workflows/scenario.yml` line 99 checks out `${{ github.sha }}`. The approval record uses `## Control action`, not the body's `## Approval`, because AGENTS.md GOVERNANCE "Merge rule" bullet 3 and `scripts/decision-log.py` treat `## Approval` as Hari's; decision 7438690935 point 2 adopts that (Q7).
- (c) Dependencies neither on `main` nor in the pull request: none. Issue #736's rehearsal gate is not relied on.
- (d) Routes:
  - Required status checks `.NET verification` and `Lifecycle verification` (ruleset `main-protection`, id 24907776, read 2026-12-05). `.github/workflows/dotnet-verification.yml` lines 3 to 9 trigger on every `pull_request` with no path filter, and line 136 runs `python3 -m unittest discover -s scripts/tests -p test_decision_log.py -v`, which runs T4. A search of `scripts/*.sh`, `scripts/*.py`, `scripts/verification`, `src`, `tests` and that workflow for `docs/agents`, `AGENTS.md` and `.agents/skills` on the base commit found only comments and `scripts/decision-log.py`, so no required check reads the changed text. T4 passes on the unchanged script by K3.
  - `scripts/decision-log.py` lines 21 to 22 and 64 to 65: prints a `## Control action` only with the engineering-choice line, which C5 states.
  - `docs-advisory.yml` is not a required check.
  - The later step the goal depends on: an `implement-plan` session recognizing a control approval. It applies docs/agents/factory.md "Item lifecycle" step 3 and "Authority reads", which C3, C4, C6 and C7 change.

## 11. Acceptance commands

Run on the pull request head after `git fetch origin main`:

1. T1: for each non-empty line of each New or inserted text, `grep -cF -- '<line>' <file>` prints `1`. Evidence: the command list and outputs in the PR implementation notes.
2. T2: `git grep -nF 'Plan approval: decided by the control session' -- docs/agents .agents/skills`. Evidence: the 4 lines.
3. T3: build the three pattern files from the head, then run `git -c core.excludesFile=<file> check-ignore --no-index -v <twelve paths>` once per file. Evidence: the outputs and the reserved set of eight paths.
4. T4: `python3 -m unittest discover -s scripts/tests -p test_decision_log.py -v`. Evidence: all tests pass, including the new one.
5. T5 and T6 as in the test map. Evidence: the five file names; no ASCII-scan output.
6. The cold review under AGENTS.md "Before opening a pull request" rule 8 and the gates of docs/agents/pull-requests.md "Verification gates".

## 12. Deferred work

- D1. `docs/operations/factory-overview/generate-diagrams.py` line 158 and the generated `02-lifecycle-today.svg` say "Hari approves the plan". After this change that is true only for reserved plans. Not on the verdict path: these are operator diagrams, not rules. Responsible: any session, after merge, as an agent-owned `docs/operations/` change. Completion evidence: the regenerated diagram. It blocks no gate. `docs/operations/factory-overview/receipt.md` line 82 ("Hari applies `ready-for-agent`, which approves the plan") stays true for the item plan.
- D2. Replace C9 reserved item 4 with the condition of decision 7437980619 point 1: a control-approved plan may name Azure runs within its cap, and the control session dispatches none until the #736 rehearsal record shows every configuration of that run producing a counted repeat. Evidence for deferral: the rehearsal does not exist on `main`, so the condition cannot be written against a real artifact now. Not on any verdict path today: until then every plan that names an Azure run goes to Hari, as now. Responsible: the planning session of a governance issue that the control session of #736 opens after #736's rehearsal pull request merges. Prerequisite: that merge. Completion evidence: Hari's merge of that pull request. It blocks no current gate; until it merges, plans that name Azure runs keep costing Hari a click.

## 13. Sources

- Issue #737 body, read 2026-12-05.
- docs/agents/factory.md, docs/agents/factory-implementation.md, `.agents/skills/control-session/SKILL.md`, `.agents/skills/plan-pr/SKILL.md`, `scripts/decision-log.py`, `scripts/tests/test_decision_log.py`, `.github/workflows/dotnet-verification.yml`, all at the base commit.
- [#404 decision 6752430614](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6752430614), points 1 and 2 (context).
- `git check-ignore` behaviour: observed with git 2.43.0 in this session (T3 dry run); gitignore(5) at git v2.43.0, https://github.com/git/git/blob/v2.43.0/Documentation/gitignore.txt lines 84 to 85, "It is not possible to re-include a file if a parent directory of that file is excluded." The plan relies on no Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour, so plan rule 1 does not apply.

## 14. Open questions for Hari

None. Decision 7438690935 point 2 answered every earlier question as recommended:

- Q1, reserved list: C9 items 1 to 9 as written. Guardrail 1 is read narrowly (section 10 (b)); item 4 keeps every plan that names an Azure run with Hari until D2.
- Q2, thumbs-up: none on a control approval. Hari reverses one only by a later `## Decision`, before merge.
- Q3, `ready-for-agent`: unchanged, once per issue, and a precondition of every control approval (item 1).
- Q4, standing approval: the same reserved list applies (C10).
- Q5, ask list: as narrowed in C12.
- Q6, amendments: the control session may approve a revision of a plan it approved; a plan Hari approved, or one approved under standing approval, returns to him (item 6).
- Q7, heading: `## Control action` with the marker line.

## 15. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract in section 4, a requirement, the reserved list, the conditions of C9, or the scope in section 3.
