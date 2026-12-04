# Check cap extension contract-grade plan

Revision: 7. Base commit: `main` at `5962de2e648a33c482f1aec5a660c8530612184b`.

This plan covers one pull request, `cap-extension`. It lets the control session of an issue allow one more plan revision and one fresh plan check at any `plan-pr` check cap, once per plan and with no thumbs-up, when every blocking finding of the capping check has literal fix text and only corrects plan text or narrows scope. The two other rules that revisions 3 to 5 carried, consequence changes and questions before the plan, left this item under decision 7408644057 point 4, as #700 and #701 (section 13).

## 1. What changed

Revision 7. Changes since revision 6 (commit `56bbf0b6737d07ef3ff6faec976e7f6123b54244`):
- Section 13 no longer says #700 and #701 each carry all four decisions; the check P2-1 found that #701 does not link 7408372134. This changes only plan text outside section 5 and no requirement, test, contract, gate or scope, so it is not design-changing and that check stays current (docs/agents/factory.md "Item lifecycle" step 1).

Revision 6. Changes since revision 5 (commit `131348725c81ab358e801ea9bbd9bd79140c4ba4`):
- [Check 7408823995](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/688#issuecomment-7408823995) of revision 5 reported a blocking finding, in pull request 2 only. Under [decision 7408644057](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/688#issuecomment-7408644057) point 4, on the control session's direction ([control action 7408851389](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/688#issuecomment-7408851389)), the plan is narrowed to pull request 1 alone. Pull requests 2 (`consequence-changes`) and 3 (`questions-first`), with their changes D1 to D15 and E1 to E3, requirements R9 to R21 and tests T8 to T16, are removed. Section 13 records where they went.
- The literal texts C1 to C12, requirements R1 to R8 and tests T1 to T7 are unchanged from revision 5.
- That check's P2-1: section 14 lists every decision on the issue.
- Sections 2, 3, 8, 9, 11, 12, 13, 14 and 16 are rewritten for one pull request.

The revision narrows scope, so it needs a new check (docs/agents/factory.md "Item lifecycle" step 1).

Earlier revisions: revision 5 at `131348725c81ab358e801ea9bbd9bd79140c4ba4`, revision 4 at `1e1ba9e995a191512fecfcadb6368143f7ccf00a`, revision 3 at `0cf45894d22c2e1826d81fccbf2b71cd23293ec0`, revision 2 at `9da83722b17dc92351a0713d9023f112c549b632`, revision 1 at `ce30a0d0d6e77bcaf060a0ff892b84631746630b`. Their change lists are in those commits.

## 2. Goal and authority

Goal: remove one Hari interruption at the `plan-pr` check cap when the capping check leaves nothing for Hari to judge, and keep every other cap case with Hari.

Authority, in creation order:

1. [Issue body](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/688), author `haripraghash-bot` (`MEMBER`), `updated_at` 2026-12-04T09:18:27Z when read. It proposes that "the control session may allow one extra revision and one fresh check past the cap, with no thumbs-up, when every blocking finding of the capping check has literal fix text and the fix only narrows scope or corrects plan text", and that any finding that "widens scope, adds a protected path, changes a contract, gate, cap, threshold, test map value, expected outcome or dispatch still goes to Hari". Paths: `.agents/skills/plan-pr/SKILL.md`, `.agents/skills/control-session/SKILL.md`, docs/agents/factory.md; Hari merges.
2. [Decision 7407648687](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/688#issuecomment-7407648687), 2026-12-04T09:39:56Z: added consequence changes and questions before the plan to this item. Point 3, a fact Hari stated, still applies here: a clean independent plan check, not his reading of the plan, is the working approval gate.
3. [Decision 7407962773](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/688#issuecomment-7407962773), 2026-12-04T09:53:48Z. Point 4 adopts the literal text of finding 2 of check 7407660744, carried here as C11. Points 1 to 3 concern the rules that left this item.
4. [Decision 7408372134](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/688#issuecomment-7408372134), 2026-12-04T10:11:58Z. It concerns consequence changes only; nothing in it changes this pull request.
5. [Decision 7408644057](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/688#issuecomment-7408644057), 2026-12-04T10:23:33Z. Point 2: "The check cap extension may be used at any capping check, still once per plan", carried in C2 condition 1. Point 4: if the fresh check of revision 5 reports a blocking finding, the control session directs the planning session to narrow this plan to the check cap extension alone, and opens the other two rules as separate issues tracked by #687. That check reported one, and the control session gave the direction and opened #700 (consequence changes) and #701 (questions before the plan), recorded in [control action 7408851389](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/688#issuecomment-7408851389).

Each decision records Hari's words given in chat and carries no thumbs-up line, because each shapes an unapproved proposal and relaxes nothing now. `scripts/decision-log.py --issue 688` lists all four (exit 0).

Context, not authority here (docs/agents/factory.md "Item lifecycle" step 3): #687 [decision 7407145612](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7407145612) lets this item proceed in parallel. It describes the item as "only narrows scope"; the issue body also allows plan-text corrections, and this plan follows the issue body. It notes that #688 and #690 both edit the control-session skill. The tracker's [control action 7407327623](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7407327623) adds that #689 rewrites docs/agents/factory.md, which #688 also edits, and that these pull requests merge one after another (section 12).

Candidate selection: #688 has one plan comment, [7407442060](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/688#issuecomment-7407442060), not approved, so `plan-pr` revises it. One coherent piece remains, so no split.

Implementing tool: no comment names one, so Claude Code (AGENTS.md "Implementer and reviewer"). Planning on `claude-opus-5-5`; implementation on `claude-sonnet-5-5` (CLAUDE.md "Model bindings").

Design authority read on `main` at the base commit: `.agents/skills/plan-pr/SKILL.md` steps 5 and 6 (lines 22, 23); `.agents/skills/control-session/SKILL.md` "Act or ask" (lines 12 to 40); docs/agents/factory.md "Authority reads" (lines 68 to 101), "Decision log" (line 104), "Item lifecycle" steps 1 and 3 (lines 112 and 116 to 127), "Control session" and "Engineering choices" (lines 136 to 142), "Ruleset" (line 215); `scripts/decision-log.py` lines 21 to 22 and 64 to 65.

## 3. Scope

| Path | Change |
|---|---|
| `.agents/skills/plan-pr/SKILL.md` | step 5, one sentence (C1); new section "Check cap extension" (C2) |
| `.agents/skills/control-session/SKILL.md` | "Act or ask": condition 1 (C3), the ask-list paragraph (C4), the `## Control action` paragraph (C11), the worked-cases heading (C5) and one new table row (C6) |
| `docs/agents/factory.md` | "Authority reads" catch-up bullet 2 (C7); "Decision log" (C8); "Item lifecycle" step 3 authority bullet (C9) and approval bullet (C10); "Engineering choices" (C12) |

Size (counted by script from the literal texts below, 2026-12-04, not an estimate): 23 added lines and 1 changed line in `plan-pr/SKILL.md`; 4 changed lines and 1 added line in `control-session/SKILL.md`; 5 changed lines in factory.md, whose paragraphs are one line each. Three files.

Paths that must not change: AGENTS.md, CLAUDE.md, `scripts/` (including `scripts/decision-log.py`), `.agents/skills/` except `plan-pr/SKILL.md` and `control-session/SKILL.md`, `.claude/`, `.codex/`, `.github/`, docs/blueprint.md, docs/agents/pull-requests.md, `items/`, `results/`, `scenarios/`, `src/`, `tests/`, `infra/`, `charts/`, and every line of the three files that section 5 does not name. In particular these stay as they are: the step 5 cap count and its counting rule, the "Standing approval" cap, the `apply in revision` and `apply in implementation` rules of factory.md step 1, and the quoted #404 ask list. `.claude/skills/plan-pr` and `.claude/skills/control-session` are symlinks to the `.agents/skills/` folders, so they change with them and are not edited. All three files are Hari-only paths (docs/agents/factory.md line 215: `/docs/` and `/.*/`), so the pull request waits for Hari's merge.

## 4. External contracts

The comment marker that other sessions read: a `## Control action` comment, heading as its first non-empty line, with the line `Check cap extension: decided by the control session` on its own line. The section name the other files cite: the `plan-pr` skill's "Check cap extension".

No Kafka, librdkafka, Confluent.Kafka or Azure behaviour is relied on, so `plan-pr` "Plan rules" rule 1 has nothing to verify, and no documentation tool was needed. The plan adds no code check, so rule 2 does not apply. No deployment assumption exists (section 10), so rule 3 does not apply.

## 5. Changes, with literal text

Each "current" text below occurs exactly once in its file at the base commit (counted by script, 2026-12-04).

C1. `.agents/skills/plan-pr/SKILL.md`, step 5: replace

> When a second such check reports one, run no third rewrite-and-check to clear it.

with

> When a second such check reports one, run no third rewrite-and-check to clear it, except as "Check cap extension" below allows.

C2. `.agents/skills/plan-pr/SKILL.md`: insert this section immediately before the line `## Plan rules`, followed by one blank line:

```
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
```

C3. `.agents/skills/control-session/SKILL.md`, "Act or ask" condition 1: replace

> or decides an engineering choice under docs/agents/factory.md "Control session" "Engineering choices".

with

> decides an engineering choice under docs/agents/factory.md "Control session" "Engineering choices", or allows an extension under the `plan-pr` skill's "Check cap extension".

C4. Same file, the ask-list paragraph: replace

> Waiving or changing a gate or cap is also on it.

with

> Waiving or changing a gate or cap is also on it. An extension that the `plan-pr` skill's "Check cap extension" allows is not on the ask list, either as a change to the cap it extends or as the scope narrowing it applies; every other item stays on it.

C11. Same file, the paragraph that starts "After acting, post one comment": replace

> except as "Engineering choices" there sets.

with

> except as "Engineering choices" there sets and as the `plan-pr` skill's "Check cap extension" sets.

C5. Same file: replace the line

> Worked cases from issue #404:

with

> Worked cases from issues #404 and #651:

C6. Same file: append one row to that table, immediately after the row that starts `| Mutation run failures (#469, #470) |`:

```
| Plan at the check cap whose capping check adds files and a protected path, and sets a dispatch input (#651 check 7406833029, findings 1, 2 and 4) | Ask: under the `plan-pr` skill's "Check cap extension", only finding 3, which narrows scope, qualifies. |
```

C7. docs/agents/factory.md, "Authority reads", catch-up bullet 2: replace

> each `## Control action` comment that carries the line `Engineering choice: decided by the control session`, and every decision such a comment links and adopts;

with

> each `## Control action` comment that carries the line `Engineering choice: decided by the control session` or the line `Check cap extension: decided by the control session`, and every decision such a comment links and adopts;

C8. docs/agents/factory.md, "Decision log": after the sentence

> It also prints, as `Control decision`, a comment from those logins whose first non-empty line starts with "## Control action" and that has the line `Engineering choice: decided by the control session` on its own line.

insert, after one space:

> It does not print a `## Control action` comment that carries the line `Check cap extension: decided by the control session`; the catch-up in "Authority reads" selects those.

C9. docs/agents/factory.md, "Item lifecycle" step 3, the bullet that starts "Authority starts with the issue body.": after the sentence

> A `## Control action` comment under "Control session" "Engineering choices" also changes it, for its answer only.

insert, after one space:

> So does a `## Control action` comment that carries the line `Check cap extension: decided by the control session`, under the `plan-pr` skill's "Check cap extension", for that extension only.

C10. docs/agents/factory.md, "Item lifecycle" step 3, the bullet that starts "After Hari approves the plan": after the sentence that ends

> on the comment that records it, which carries the line `Confirmation: thumbs-up required`.

insert, after one space:

> An extension under the `plan-pr` skill's "Check cap extension" is not such a decision and needs no thumbs-up.

C12. docs/agents/factory.md, "Control session" "Engineering choices": replace

> needs no thumbs-up. Basis: [decision 7239287704]

with

> needs no thumbs-up. The `plan-pr` skill's "Check cap extension" is a separate route with its own conditions, and this list does not limit it. Basis: [decision 7239287704]

## 6. Requirements

R1. WHEN a plan's capping check exists under `plan-pr` step 5 AND conditions 1 to 5 of "Check cap extension" hold AND every blocking finding qualifies as (a) or (b), THEN the control session of the issue may post the extension control action and start a planning session, with no `## Decision` and no thumbs-up.

R2. WHEN any blocking finding of the capping check does not qualify, including a finding marked `apply in revision` whose fix changes a dispatch, a threshold or a timeout, or a fix that departs from a `## Decision` or `## Approval` that applies to the plan, THEN no extension is allowed under this rule and the plan waits for Hari under step 6.

R3. WHEN the plan's "Open questions for Hari" is not `None`, OR a deployment assumption waits for Hari's decision, OR a `## Decision` or `## Approval` was posted on the issue after the capping check, OR an extension was allowed for the plan before, THEN no extension is allowed.

R4. WHEN the extension control action is posted, THEN a planning session verifies it, applies exactly the literal texts of the capping check's blocking findings as one commit that changes only the plan file, checks that by script, edits the plan comment with a link to the control action, and spawns one fresh check.

R5. WHEN the extension revision's script check fails, OR its fresh check reports any blocking finding, THEN the planning session hands off under step 6 and no further extension is allowed for that plan.

R6. WHEN any session performs the catch-up, THEN it reads the full body of each `## Control action` comment that carries the `Check cap extension` marker, and recognizes it as authority for that extension only.

R7. WHEN a `## Decision` or `## Approval` that differs from an extension is posted later, THEN it wins.

R8. WHEN the capping check came from a check subagent spawned under "Standing approval", including after that plan is handed to Hari, THEN "Check cap extension" does not apply, and that bullet's cap is unchanged.

## 7. Test map

The change is governance text with no program, so each test is an acceptance check run by script on the pull request head, or a review check.

| Test | Covers | Input | Expected |
|---|---|---|---|
| T1 literal texts | C1 to C12; R1 to R8 through their literal text: R1 in C2, C3, C4 and C10; R2 to R5, R7 and R8 in C2; R6 in C7 and C9 | a script that counts, in each file, each "with" or "insert" text of section 5 and each replaced "current" text | each new text: count 1; each replaced text in C1, C3, C5, C7, C11, C12: count 0; the replaced text of C4: count 1, as the first sentence of the C4 new text |
| T2 file scope | section 3 | `git diff --name-only origin/main...HEAD` | exactly `.agents/skills/control-session/SKILL.md`, `.agents/skills/plan-pr/SKILL.md`, `docs/agents/factory.md` |
| T3 no other lines | section 3 | `git diff --unified=0 origin/main...HEAD` hunks | only the hunks that C1 to C12 produce; any other changed line fails |
| T4 ASCII | writing standards | `LC_ALL=C grep -nP '[^\x00-\x7F]'` on the three files | no output |
| T5 docs check | docs/agents/pull-requests.md rule 8 | `npm run check:docs` | each warning in a changed file fixed or explained in the pull request |
| T6 boundary, review | R1 to R3 | the C6 row against #651 check 7406833029 | findings 1 (adds files, changes a contract), 2 (adds a protected path) and 4 (sets a dispatch input) do not qualify; finding 3 qualifies as (b); outcome Ask |
| T7 citation, review | section 8, last bullet | the three files | conditions 1 to 5 appear only in `plan-pr`; the other two files cite "Check cap extension" by name and restate none of them |

## 8. Invariants and safety rules

- No AGENTS.md hard safety rule, GOVERNANCE "Merge rule" condition or "Verdict integrity" rule changes. AGENTS.md is not edited. The extension approves nothing: a plan still needs Hari's `## Approval` or "Standing approval".
- The step 5 cap stays the default; the extension adds at most one revision and one check per plan.
- The extension never adds a path, a protected path or a dispatch, and never changes an expected outcome or a verdict rule.
- The rule is stated once, in `plan-pr` "Check cap extension"; the control-session skill and factory.md cite it (docs/agents/factory.md "Item lifecycle" step 3, contract-grade definition; AGENTS.md "Skills", last paragraph).

## 9. Effect on the cited case

Under R2, the #651 capping check [7406833029](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406833029) would not have qualified. Finding 1 adds `c5_runtime.py` and `test_c5_runtime.py` to the scope and changes a contract; the check says so. Finding 2 adds docs/blueprint.md, a protected path. Finding 4, marked `apply in revision`, sets the companion workflow's `suite` input of a named dispatch, which the issue body excludes. Only finding 3 narrows scope. So the cited interruption, [handoff 7406854356](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406854356) and [decision 7406982569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406982569), would still have gone to Hari. How often a capping check qualifies is not measured.

## 10. Deployment assumptions

None. The change is text that sessions read; nothing is deployed.

## 11. Plan-check questions

(a) Effort scaled by a runtime count: none in the implementation. The rule caps its own effort at one revision and one check per plan.

(b) Stricter than the authorities, and why. There is no parent plan. Against the issue body: once per plan, at any capping check (decision 7408644057 point 2); condition 5 sends the plan to Hari once he has posted any decision or approval since the capping check, so the control session never races his answer; the exclusion list adds a requirement, a timeout, a verdict rule, an open question and departing from a decision or approval, because step 1's `apply in revision` conditions and the "Engineering choices" exclusions already name them, and so that a narrowing cannot undo scope Hari added; the planning session verifies the control action before revising; and a plan capped by a "Standing approval" check is left out, even after it reaches Hari, because the body names only the `plan-pr` step 5 cap and the control session.

(c) Checks depending on code, data or behaviour neither on `main` nor in the pull request: none. T6 reads #651 check 7406833029, a comment that exists. C8 states a fact about `scripts/decision-log.py` on `main` (lines 21 to 22 and 64 to 65 match only the `Engineering choice` marker).

## 12. Acceptance commands

1. T1 to T4, run on the pull request head; evidence: their output in the pull request implementation notes.
2. `npm run check:docs` (T5); evidence: dispositions in the pull request.
3. The cold review under CLAUDE.md "Before opening a pull request" item 2, and Codex review; evidence: the last round and the head SHA in the pull request description.

Before writing, the implementer checks that every "current" text of section 5 still occurs exactly once on the `main` it branches from. #689 rewrites docs/agents/factory.md and #690 edits the control-session skill; if either merges first and moves or changes a current text, that is a stop (section 16).

## 13. Deferred work

- Consequence changes and questions before the plan. Evidence: revisions 3 to 5 of this plan carried them as pull requests 2 and 3; check 7408823995 found a blocking gap in pull request 2. Decision 7408644057 point 4 moves both out of this item: the control session opened them as #700 (consequence changes) and #701 (questions before the plan), each tracked by #687 and linking the #688 decisions that apply to it, as the control session chose in opening them. Not on any verdict path; they are factory-process rules. Responsible: the control session of #687, then a planning session on #700 and on #701. Their timing follows #687. Completion evidence: an approved plan on each new issue. Gate it blocks: none for this pull request. Revision 5 at `131348725c81ab358e801ea9bbd9bd79140c4ba4` holds their last literal texts and check 7408823995 their open finding, as input for those plans.
- `scripts/decision-log.py` printing the new marker. Evidence: lines 21 to 22 and 64 to 65 match only `Engineering choice: decided by the control session`. Not on any verdict path: the catch-up rule (C7) is the binding read and the log is a reading aid (docs/agents/factory.md "Authority reads", first paragraph), and C8 records the gap. Deferral is permitted because `scripts/` is outside the paths the issue names and is a Hari-only path. Responsible: Hari, by a new issue if he wants it. Completion evidence: the log prints such a comment, with a test in `scripts/tests/test_decision_log.py`. Gate it blocks: none.

## 14. Sources

- Issue #688 body and decisions 7407648687, 7407962773, 7408372134 and 7408644057 (section 2).
- Checks on #688: 7407519098, 7407660744, 7408250272, 7408568454 and 7408823995.
- `.agents/skills/plan-pr/SKILL.md`, `.agents/skills/control-session/SKILL.md`, docs/agents/factory.md and `scripts/decision-log.py`, at `5962de2e648a33c482f1aec5a660c8530612184b`.
- #651 [check 7406833029](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406833029), [handoff 7406854356](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406854356), [decision 7406982569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406982569), read 2026-12-04.
- #687 [decision 7407145612](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7407145612) and [control action 7407327623](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7407327623), context only.

## 15. Open questions for Hari

None.

## 16. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope, or any literal text of section 5, or when a "current" text of section 5 does not occur exactly once on `main`.
