# Check cap extension contract-grade plan

Revision: 5. Base commit: `main` at `5962de2e648a33c482f1aec5a660c8530612184b`.

This plan covers an ordered set of three pull requests, named together `check-cap-extension`. Each pull request adds one rule. The first lets the control session allow one more plan revision past the `plan-pr` check cap when every blocking finding only corrects plan text or narrows scope. The second lets the control session adopt a plan change that a decision by Hari already requires, with a clean fresh plan check as the gate. The third has a planning session put its open questions to Hari before it writes a plan. The three merge in order.

## 1. What changed

Revision 5. Changes since revision 4 (commit `1e1ba9e995a191512fecfcadb6368143f7ccf00a`), applying [decision 7408644057](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/688#issuecomment-7408644057) and [check 7408568454](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/688#issuecomment-7408568454):
- Decision point 1 (check finding 1): D1 defines a gate as any condition that AGENTS.md, docs/agents/, a decision or approval by Hari, or a plan sets before a merge, a dispatch, a publication or an approval. Section 11 (b) no longer calls the definition stricter.
- Decision point 2 (check P2-1): C2 condition 1 lets the extension apply at any capping check, still once per plan.
- Decision point 3 (check P2-2): the D12 reason for #651 finding 4 is the spend reason; T12 matches.
- Check P2-3: D14 and R16 consider every consequence-change control action, not only the newest, and say that a control action no longer naming the current revision is spent and must be posted again if still needed.
- Decision point 4 is recorded in section 3.

The revision changes gate text, so it needs a new check (docs/agents/factory.md "Item lifecycle" step 1).

Revision 4. Changes since revision 3 (commit `0cf45894d22c2e1826d81fccbf2b71cd23293ec0`), applying [decision 7408372134](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/688#issuecomment-7408372134) and [check 7408250272](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/688#issuecomment-7408250272):
- Decision point 3 adopts check finding 1: the T1 "Expected" cell, with the literal text of the check.
- Decision point 3 adopts check finding 2: the D12 "with" text, with the literal text of the check.
- Decision point 1 (check finding 4): D1 excludes any change to spend, including the workflow, ref or inputs of a named run, a larger SKU, a longer duration and a new resource. R10, section 8 and section 11 (b) change to match.
- Decision point 2 (check finding 3): the control action names the plan revision and commit SHA it changes (D1); new D14 lets `plan-pr` select a plan, approved or not, with an unapplied consequence-change control action; D7 second place identifies the changed revision by its fresh check, which names the SHA, with the control action, which names the revision before it. New R16 and T8 coverage.
- Check P2-1: section 2 cites `plan-pr` steps 1, 5 and 6 at lines 18, 22 and 23.
- Check P2-2: pull request 3 now follows pull request 2, so the three merge in order and no rebase of neighbouring lines is needed (section 3).
- Check P2-3: D1 states that the planning session also applies the texts of listed "Check cap extension" findings, and that the listing does not use up that rule's condition 4.
- Check P2-4: new E3 in factory.md "Standing approval" carries returned questions into the handoff; section 7.1, R21 and T14 to T15 change to match.
- Check P2-5: section 11 (b) discloses "with options and a recommendation" in E2.
- Check P2-6: new D15 cites "Consequence changes" in "Engineering choices".

The revision changes gate text, a protocol step and scope, so it needs a new check (docs/agents/factory.md "Item lifecycle" step 1; `plan-pr` step 5: a revision that applies Hari's answers keeps the check rule of step 1).

Revision 3. Changes since revision 2 (commit `9da83722b17dc92351a0713d9023f112c549b632`):
- [Decision 7407648687](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/688#issuecomment-7407648687) points 1 and 2, as shaped by [decision 7407962773](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/688#issuecomment-7407962773), add two rules. The plan is now a set under docs/agents/factory.md "Item lifecycle" step 3 "Split by scope": pull request 1 `cap-extension` (sections 5.1 to 5.6, the revision 2 content), pull request 2 `consequence-changes` (section 6), pull request 3 `questions-first` (section 7). This answers blocking finding 3 of [check 7407660744](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/688#issuecomment-7407660744).
- Decision 7407962773 point 4 adopts the literal text of that check's finding 2 as change C11 (section 5.2), with the section 3 row, T1 and T3 updated.
- That check's finding 1 (`apply in revision`): the T1 "Expected" cell, with the check's literal text, now also counting C11.
- That check's P2-1: the C6 row's action cell no longer restates condition 2 of "Check cap extension". P2-2: new change C12 cites "Check cap extension" in factory.md "Engineering choices". P2-3: section 2 records that #687 decision 7407145612 describes this item more narrowly than the issue body. P2-4: C2 (a) now requires the check's own statements explicitly.
- Sections 2, 8, 9, 11, 12, 13 and 16 change to match.

The revision changes scope, contracts and gate text, so it needs a new check (docs/agents/factory.md "Item lifecycle" step 1; `plan-pr` step 5: a revision that applies Hari's answers keeps the check rule of step 1).

Revision 2, commit `9da83722b17dc92351a0713d9023f112c549b632`: applied check 7407519098 (test map mapping; overlap attribution; a fix that departs from a decision does not qualify; standing-approval capping checks excluded). Revision 1, commit `ce30a0d0d6e77bcaf060a0ff892b84631746630b`: first revision.

## 2. Goal and authority

Goal: cut decision rounds with Hari at the plan stage where the outcome is already fixed by his earlier decisions or by plan text alone, and keep every hypothesis, decision rule, gate, cap, expected outcome and published claim with him. Hari stated that he relies on a clean independent plan check, not on reading the plan (decision 7407648687 point 3), so each new rule uses a fresh plan check as its gate.

Authority, in creation order:

1. [Issue body](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/688), author `haripraghash-bot` (`MEMBER`), `updated_at` 2026-12-04T09:18:27Z when read. It proposes that "the control session may allow one extra revision and one fresh check past the cap, with no thumbs-up, when every blocking finding of the capping check has literal fix text and the fix only narrows scope or corrects plan text", and that any finding that "widens scope, adds a protected path, changes a contract, gate, cap, threshold, test map value, expected outcome or dispatch still goes to Hari". Paths: `.agents/skills/plan-pr/SKILL.md`, `.agents/skills/control-session/SKILL.md`, docs/agents/factory.md; Hari merges.
2. [Decision 7407648687](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/688#issuecomment-7407648687), 2026-12-04T09:39:56Z, records Hari's decision; no thumbs-up line, because it widens an unapproved proposal and relaxes nothing now. Point 1, "Consequence changes": "The control session may approve a plan change that is strictly required to deliver something Hari already approved, when it changes no hypothesis, decision rule, gate, cap, expected outcome or published claim. Its record cites the Hari decision that makes the change necessary." Point 2, "Questions before the plan": "The planning session settles every open question with Hari before writing the full plan". Point 3: questions to Hari "should be short, standalone and decidable without reading the plan".
3. [Decision 7407962773](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/688#issuecomment-7407962773), 2026-12-04T09:53:48Z, records Hari's answers in chat; no thumbs-up line, for the same reason. Point 1: a consequence change "excludes only: hypotheses, decision rules, gates, caps, expected outcomes and published claims. Contract values, test-map values, new files and protected paths are not excluded"; it overrides the #687 body's rejection for this item. Point 2: "The gate for a consequence change is a fresh independent plan check of the changed revision that reports no blocking finding. It applies on every path, Hari-only or agent-mergeable. This replaces "Hari's pull request merge stays the gate"". Point 3: questions first, option (a). Point 4: adopt finding 2 of check 7407660744.
4. [Decision 7408372134](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/688#issuecomment-7408372134), 2026-12-04T10:11:58Z, records Hari's answers in chat; no thumbs-up line, for the same reason. Point 1: "Consequence changes also exclude any change to spend, including the workflow, ref or inputs of a run the plan names, a larger SKU, a longer duration and a new resource." Point 2: consequence changes "apply to approved plans too: planning sessions also select a plan, approved or not, that has an unapplied consequence-change control action, and the changed revision counts as approved by its fresh check, which names the commit SHA, together with the control action, which names the revision it changes." Point 3: adopt findings 1 and 2 of check 7408250272.
5. [Decision 7408644057](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/688#issuecomment-7408644057), 2026-12-04T10:23:33Z, records Hari's answers in chat; no thumbs-up line, for the same reason. Point 1: the gate definition that D1 now carries. Point 2: "The check cap extension may be used at any capping check, still once per plan." Point 3: the spend reason for #651 finding 4. Point 4: if the fresh check of revision 5 reports a blocking finding, the control session directs the planning session to narrow the plan to the check cap extension alone, and opens the other two rules as separate issues tracked by #687.

`scripts/decision-log.py --issue 688` lists these four decisions (exit 0).

Context, not authority here (docs/agents/factory.md "Item lifecycle" step 3: a decision posted elsewhere binds only when a decision on the issue adopts it): #687 [decision 7407145612](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7407145612) lets this item proceed in parallel. It describes the item as "only narrows scope"; the issue body also allows plan-text corrections, and this plan follows the issue body. It notes that #688 and #690 both edit the control-session skill, and that #689 and #685 both rewrite docs/agents/factory.md. The tracker's [control action 7407327623](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7407327623) adds that #689 rewrites docs/agents/factory.md, which #688 also edits, and that these pull requests merge one after another (section 12).

Candidate selection: #688 has one plan comment, [7407442060](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/688#issuecomment-7407442060), not approved, so `plan-pr` revises it. The work is three rules, so it is a set of three pull requests ("Split by scope").

Implementing tool: no comment names one, so Claude Code (AGENTS.md "Implementer and reviewer"). Planning on `claude-opus-5-5`; implementation on `claude-sonnet-5-5` (CLAUDE.md "Model bindings").

Design authority read on `main` at the base commit: `.agents/skills/plan-pr/SKILL.md` steps 1, 5 and 6 (lines 18, 22, 23); `.agents/skills/control-session/SKILL.md` "Act or ask" (lines 12 to 40); docs/agents/factory.md "Authority reads" (lines 68 to 101), "Decision log" (line 104), "Item lifecycle" steps 1 and 3 (lines 112 and 116 to 127, including candidate selection at line 121 and "Standing approval" at line 126), "Control session" and "Engineering choices" (lines 136 to 142), "Ruleset" (line 215); `scripts/decision-log.py` lines 21 to 22 and 64 to 65; AGENTS.md hard safety rule 8.

## 3. The set

| Order | Pull request | Rule | Predecessor |
|---|---|---|---|
| 1 | `cap-extension` | `plan-pr` "Check cap extension" | none |
| 2 | `consequence-changes` | docs/agents/factory.md "Control session" "Consequence changes" | `cap-extension` merged |
| 3 | `questions-first` | `plan-pr` step 1 and step 6 | `consequence-changes` merged |

Each pull request has its own files, contracts, requirements and tests, and merges green on its own. Pull request 2 edits text that pull request 1 adds, so its "current" texts are those on `main` after pull request 1 merges; its implementer starts only after that merge. Pull request 3 edits line 23 of the `plan-pr` skill, next to line 22, which pull requests 1 and 2 edit, and the "Standing approval" line of factory.md, which pull request 2 edits; it follows pull request 2 so that no rebase of neighbouring lines is needed.

If the fresh check of this revision reports a blocking finding, decision 7408644057 point 4 applies: on the control session's direction, the next revision keeps only pull request 1, and pull requests 2 and 3 leave this item.

All three change only Hari-only paths (docs/agents/factory.md line 215: `/docs/` and `/.*/`), so each waits for Hari's merge.

Paths that must not change, for every pull request of the set: AGENTS.md, CLAUDE.md, `scripts/` (including `scripts/decision-log.py`), `.agents/skills/` except `plan-pr/SKILL.md` and `control-session/SKILL.md`, `.claude/`, `.codex/`, `.github/`, docs/blueprint.md, docs/agents/pull-requests.md, `items/`, `results/`, `scenarios/`, `src/`, `tests/`, `infra/`, `charts/`, and every line of the three files that the pull request's own changes do not name. In particular these stay as they are: the step 5 cap count and its counting rule, the "Standing approval" cap, the `apply in revision` and `apply in implementation` rules of factory.md step 1, and the quoted #404 ask list. `.claude/skills/plan-pr` and `.claude/skills/control-session` are symlinks to the `.agents/skills/` folders, so they change with them and are not edited.

## 4. External contracts

Comment markers that other sessions read. Each is a `## Control action` comment, heading as its first non-empty line, with the marker on its own line:

- `Check cap extension: decided by the control session` (pull request 1)
- `Consequence change: decided by the control session` (pull request 2)

Section names cited across files: the `plan-pr` skill's "Check cap extension"; docs/agents/factory.md "Control session" "Consequence changes".

No Kafka, librdkafka, Confluent.Kafka or Azure behaviour is relied on, so `plan-pr` "Plan rules" rule 1 has nothing to verify. No documentation tool was needed. The plan adds no code check, so rule 2 does not apply. No deployment assumption exists (section 10), so rule 3 does not apply.

## 5. Pull request 1: `cap-extension`

### 5.1 Scope

| Path | Change |
|---|---|
| `.agents/skills/plan-pr/SKILL.md` | step 5, one sentence (C1); new section "Check cap extension" (C2) |
| `.agents/skills/control-session/SKILL.md` | "Act or ask": condition 1 (C3), the ask-list paragraph (C4), the `## Control action` paragraph (C11), the worked-cases heading (C5) and one new table row (C6) |
| `docs/agents/factory.md` | "Authority reads" catch-up bullet 2 (C7); "Decision log" (C8); "Item lifecycle" step 3 authority bullet (C9) and approval bullet (C10); "Engineering choices" (C12) |

Size (counted by script from the literal texts below, 2026-12-04, not an estimate): 23 added lines and 1 changed line in `plan-pr/SKILL.md`; 4 changed lines and 1 added line in `control-session/SKILL.md`; 5 changed lines in factory.md, whose paragraphs are one line each. Three files.

Each "current" text below occurs exactly once in its file at the base commit (counted by script, 2026-12-04).

### 5.2 Changes, with literal text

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

### 5.3 Requirements

R1. WHEN a plan's capping check exists under `plan-pr` step 5 AND conditions 1 to 5 of "Check cap extension" hold AND every blocking finding qualifies as (a) or (b), THEN the control session of the issue may post the extension control action and start a planning session, with no `## Decision` and no thumbs-up.

R2. WHEN any blocking finding of the capping check does not qualify, including a finding marked `apply in revision` whose fix changes a dispatch, a threshold or a timeout, or a fix that departs from a `## Decision` or `## Approval` that applies to the plan, THEN no extension is allowed under this rule and the plan waits for Hari under step 6.

R3. WHEN the plan's "Open questions for Hari" is not `None`, OR a deployment assumption waits for Hari's decision, OR a `## Decision` or `## Approval` was posted on the issue after the capping check, OR an extension was allowed for the plan before, THEN no extension is allowed.

R4. WHEN the extension control action is posted, THEN a planning session verifies it, applies exactly the literal texts of the capping check's blocking findings as one commit that changes only the plan file, checks that by script, edits the plan comment with a link to the control action, and spawns one fresh check.

R5. WHEN the extension revision's script check fails, OR its fresh check reports any blocking finding, THEN the planning session hands off under step 6 and no further extension is allowed for that plan.

R6. WHEN any session performs the catch-up, THEN it reads the full body of each `## Control action` comment that carries the `Check cap extension` marker, and recognizes it as authority for that extension only.

R7. WHEN a `## Decision` or `## Approval` that differs from an extension is posted later, THEN it wins.

R8. WHEN the capping check came from a check subagent spawned under "Standing approval", including after that plan is handed to Hari, THEN "Check cap extension" does not apply, and that bullet's cap is unchanged.

### 5.4 Test map

The change is governance text with no program, so each test is an acceptance check run by script on the pull request head, or a review check.

| Test | Covers | Input | Expected |
|---|---|---|---|
| T1 literal texts | C1 to C12; R1 to R8 through their literal text: R1 in C2, C3, C4 and C10; R2 to R5, R7 and R8 in C2; R6 in C7 and C9 | a script that counts, in each file, each "with" or "insert" text of section 5.2 and each replaced "current" text | each new text: count 1; each replaced text in C1, C3, C5, C7, C11, C12: count 0; the replaced text of C4: count 1, as the first sentence of the C4 new text |
| T2 file scope | section 5.1 | `git diff --name-only origin/main...HEAD` | exactly `.agents/skills/control-session/SKILL.md`, `.agents/skills/plan-pr/SKILL.md`, `docs/agents/factory.md` |
| T3 no other lines | section 3 | `git diff --unified=0 origin/main...HEAD` hunks | only the hunks that C1 to C12 produce; any other changed line fails |
| T4 ASCII | writing standards | `LC_ALL=C grep -nP '[^\x00-\x7F]'` on the three files | no output |
| T5 docs check | docs/agents/pull-requests.md rule 8 | `npm run check:docs` | each warning in a changed file fixed or explained in the pull request |
| T6 boundary, review | R1 to R3 | the C6 row against #651 check 7406833029 | findings 1 (adds files, changes a contract), 2 (adds a protected path) and 4 (sets a dispatch input) do not qualify; finding 3 qualifies as (b); outcome Ask |
| T7 citation, review | section 8, last bullet | the three files | conditions 1 to 5 appear only in `plan-pr`; the other two files cite "Check cap extension" by name and restate none of them |

## 6. Pull request 2: `consequence-changes`

### 6.1 Scope

| Path | Change |
|---|---|
| docs/agents/factory.md | new subsection "Consequence changes" (D1); "Control session" first paragraph (D2); catch-up bullet 2 (D3); "Decision log" (D4); step 3 candidate selection (D14), authority bullet (D5), "Standing approval" bullet (D6) and approval bullet (D7); "Engineering choices" (D15) |
| `.agents/skills/control-session/SKILL.md` | condition 1 (D8), ask-list paragraph (D9), the `## Approval` paragraph (D10), the `## Control action` paragraph (D11), the C6 row (D12) |
| `.agents/skills/plan-pr/SKILL.md` | step 5, one sentence (D13) |

"Current" texts marked "(after pull request 1)" are the texts that section 5.2 adds; the others are on `main` at the base commit, each counted once by script on 2026-12-04. The implementer counts every current text again on the `main` it branches from.

Size (counted by script from the literal texts below, 2026-12-04, not an estimate): 10 added lines (the D1 block and one blank line) and 8 changed lines in factory.md; 5 changed lines in `control-session/SKILL.md`; 1 changed line in `plan-pr/SKILL.md`. Three files.

### 6.2 Changes, with literal text

D1. docs/agents/factory.md: insert this subsection immediately before the line `## Execution and review record`, followed by one blank line:

```
### Consequence changes

The control session of an issue may adopt a consequence change: a change to a plan of the issue, approved or not, that a plan-check finding or a planning or implementing session shows is strictly required to deliver something that a `## Decision` or `## Approval` by Hari on the issue already approved. The change may add files, protected paths included, and may change contract and test-map values. It does not qualify when it changes a hypothesis, a decision rule, a gate, a cap, an expected outcome or a published claim. Here a gate is any condition that AGENTS.md, a file under docs/agents/, a `## Decision` or `## Approval` by Hari, or a plan sets before a merge, a dispatch, a publication or an approval; a test-map value, test input, expected value or contract value that sets no such condition is not a gate. A cap includes a plan's cap on runs (AGENTS.md hard safety rule 8), so adding a dispatch or a run changes a cap. Any change to spend does not qualify either, including a change to the workflow, ref or inputs of a run the plan names, a larger SKU, a longer duration or a new resource. An expected outcome is the content of a `scenarios/<ID>/expected.yaml`. A published claim is text under `results/`, or results or verdict wording that a plan pins for publication. No consequence change relaxes an AGENTS.md hard safety rule.

To adopt one, the control session posts one comment on the issue headed `## Control action`, with the line `Consequence change: decided by the control session` on its own line. The comment names the plan revision and the commit SHA it changes, links the finding or the session's report, links the Hari decision or approval that makes the change necessary and quotes the part it delivers, states why that part cannot be delivered without the change, gives the plan file section and the literal plan text of the change at each place, and states why none of the excluded items changes. It may also list findings of the same check that qualify under the `plan-pr` skill's "Check cap extension", as (a) or (b) there; the planning session applies their literal texts too, and the listing is not an extension under that section and does not use up its condition 4. Each such comment links a Hari decision or approval that no earlier consequence change for the same plan linked. The control session then starts a planning session.

That planning session first checks that the control action gives literal text at each place and links a `## Decision` or `## Approval` on the issue; if not, it hands off under the `plan-pr` skill's step 6. Otherwise it makes one revision that applies exactly the texts the control action gives or lists and nothing else, as a new commit on the plan branch that changes only the plan file, checks by script that the commit changes nothing else, edits the plan comment linking the control action, and spawns a fresh check under the `plan-pr` skill's step 5. This revision may run past that step's check cap. The gate is that fresh independent check: the changed revision stands only when the check names its commit SHA and states `Blocking findings: none`, and the plan's "Open questions for Hari" states `None`. For a plan Hari had already approved, that check, which names the changed revision's commit SHA, and the control action, which names the revision it changes, together approve the changed revision, with no new `## Approval` and no thumbs-up. Any other plan still needs approval under "Item lifecycle" step 3. If the script check fails or the fresh check reports any blocking finding, the planning session hands off to Hari under the `plan-pr` skill's step 6.

A later `## Decision` or `## Approval` that differs wins. This rule grants no authority to merge; AGENTS.md GOVERNANCE "Merge rule" applies unchanged. Basis: [decision 7407648687](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/688#issuecomment-7407648687) point 1, as shaped by [decision 7407962773](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/688#issuecomment-7407962773) points 1 and 2 and [decision 7408372134](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/688#issuecomment-7408372134) points 1 and 2.
```

D2. docs/agents/factory.md, "Control session": replace

> Its authority to approve plans or merge comes only from `## Decision` or `## Approval` comments on its issue, recognized under "Item lifecycle" step 3.

with

> Its authority to approve plans or merge comes only from `## Decision` or `## Approval` comments on its issue, recognized under "Item lifecycle" step 3, except that "Consequence changes" below lets it approve a changed revision as that rule sets.

D3. docs/agents/factory.md, catch-up bullet 2: replace (after pull request 1)

> `Engineering choice: decided by the control session` or the line `Check cap extension: decided by the control session`, and every decision

with

> `Engineering choice: decided by the control session`, the line `Check cap extension: decided by the control session` or the line `Consequence change: decided by the control session`, and every decision

D4. docs/agents/factory.md, "Decision log": replace (after pull request 1)

> It does not print a `## Control action` comment that carries the line `Check cap extension: decided by the control session`; the catch-up in "Authority reads" selects those.

with

> It does not print a `## Control action` comment that carries the line `Check cap extension: decided by the control session` or the line `Consequence change: decided by the control session`; the catch-up in "Authority reads" selects those.

D5. docs/agents/factory.md, step 3 authority bullet: after the sentence (after pull request 1)

> So does a `## Control action` comment that carries the line `Check cap extension: decided by the control session`, under the `plan-pr` skill's "Check cap extension", for that extension only.

insert, after one space:

> So does one that carries the line `Consequence change: decided by the control session`, under "Control session" "Consequence changes", for that change only.

D6. docs/agents/factory.md, "Standing approval" bullet: replace

> A plan revised after it is approved is an amendment and needs Hari's approval.

with

> A plan revised after it is approved is an amendment and needs Hari's approval, except as "Control session" "Consequence changes" provides.

D7. docs/agents/factory.md, approval bullet, three places:
- after the sentence (after pull request 1) "An extension under the `plan-pr` skill's "Check cap extension" is not such a decision and needs no thumbs-up." insert, after one space: "Nor is a consequence change under "Control session" "Consequence changes"."
- replace "Before implementation, the session verifies that the approval, or for standing approval the plan check, identifies the current plan revision" with "Before implementation, the session verifies that the approval, or for standing approval the plan check, or for a consequence change under "Control session" "Consequence changes" its fresh check, which names the commit SHA, with the control action that names the revision before it, identifies the current plan revision".
- replace "Amendments also need Hari's approval." with "Amendments also need Hari's approval, except a consequence change under "Control session" "Consequence changes"."

D8. `.agents/skills/control-session/SKILL.md`, condition 1: replace (after pull request 1)

> or allows an extension under the `plan-pr` skill's "Check cap extension".

with

> allows an extension under the `plan-pr` skill's "Check cap extension", or adopts a consequence change under docs/agents/factory.md "Control session" "Consequence changes".

D9. Same file, ask-list paragraph: after the sentence (after pull request 1) that ends "every other item stays on it." insert, after one space:

> A consequence change that docs/agents/factory.md "Control session" "Consequence changes" allows is not on the ask list; every item that rule excludes stays on it.

D10. Same file: replace

> This skill grants no authority to post `## Approval` or to merge; that still comes only from a decision on the issue (docs/agents/factory.md "Control session").

with

> This skill grants no authority to post `## Approval` or to merge; that still comes only from a decision on the issue (docs/agents/factory.md "Control session"), except that a consequence change approves a changed revision as docs/agents/factory.md "Control session" "Consequence changes" sets.

D11. Same file: replace (after pull request 1)

> except as "Engineering choices" there sets and as the `plan-pr` skill's "Check cap extension" sets.

with

> except as "Engineering choices" and "Consequence changes" there set and as the `plan-pr` skill's "Check cap extension" sets.

D12. Same file, the C6 row's action cell: replace (after pull request 1)

> Ask: under the `plan-pr` skill's "Check cap extension", only finding 3, which narrows scope, qualifies. |

with

> Ask: under the `plan-pr` skill's "Check cap extension", only finding 3, which narrows scope, qualifies. Findings 1 and 2 may go under docs/agents/factory.md "Control session" "Consequence changes" where that rule allows them; finding 4 changes an input of a named run, which that rule excludes as spend, so the check still goes to Hari. |

D13. `.agents/skills/plan-pr/SKILL.md`, step 5: replace (after pull request 1)

> except as "Check cap extension" below allows.

with

> except as "Check cap extension" below or docs/agents/factory.md "Control session" "Consequence changes" allows.

D14. docs/agents/factory.md, "Item lifecycle" step 3, candidate selection: replace

> `plan-pr` selects the earliest eligible unmerged pull request in the split approved on the issue whose current contract-grade plan is missing or not approved, or the whole issue under the same criterion when no split exists.

with

> `plan-pr` selects the earliest eligible unmerged pull request in the split approved on the issue whose current contract-grade plan is missing or not approved, or the whole issue under the same criterion when no split exists. When a `## Control action` on the issue that carries the line `Consequence change: decided by the control session` names the current revision of a plan, that change is unapplied, and `plan-pr` selects that plan instead, approved or not; when more than one plan has one, it hands off naming them ("Control session" "Consequence changes").

D15. docs/agents/factory.md, "Engineering choices": after the sentence (after pull request 1)

> The `plan-pr` skill's "Check cap extension" is a separate route with its own conditions, and this list does not limit it.

insert, after one space:

> Nor does it limit "Consequence changes" below, which has its own conditions.

### 6.3 Requirements

R9. WHEN a plan change is strictly required to deliver something a `## Decision` or `## Approval` by Hari on the issue approved AND it changes no hypothesis, decision rule, gate, cap, expected outcome or published claim as D1 defines them, THEN the control session may post the consequence-change control action and start a planning session, with no thumbs-up.

R10. WHEN the change adds a dispatch or a run, changes spend (the workflow, ref or inputs of a named run, a larger SKU, a longer duration or a new resource), or changes any excluded item, OR the control action links no Hari decision or approval on the issue, OR it links one that an earlier consequence change for the same plan linked, THEN it is not a consequence change and goes to Hari.

R11. WHEN the control action is posted, THEN a planning session verifies it, applies exactly its literal texts as one commit that changes only the plan file, checks that by script, edits the plan comment with a link to the control action, and spawns one fresh check, past the step 5 cap if needed.

R12. WHEN that fresh check names the changed revision's SHA, states `Blocking findings: none`, and "Open questions for Hari" states `None`, THEN the changed revision stands; for a plan Hari had approved, it is approved by that check and the control action, with no `## Approval` and no thumbs-up.

R13. WHEN the script check fails OR the fresh check reports any blocking finding, THEN the planning session hands off to Hari under step 6.

R14. WHEN any session performs the catch-up, THEN it reads each `## Control action` comment that carries the `Consequence change` marker and recognizes it as authority for that change only; an implementing session accepts the changed revision only as D7 sets.

R15. WHEN a later `## Decision` or `## Approval` differs, THEN it wins. The merge rule is unchanged on every path.

R16. WHEN a consequence-change control action on the issue names the current revision of a plan, approved or not, THEN `plan-pr` selects that plan instead of any other candidate, and hands off when more than one plan has one. A control action that no longer names the current revision is spent, whether or not its texts were applied; the control session posts a new one if the change is still needed.

### 6.4 Test map

| Test | Covers | Input | Expected |
|---|---|---|---|
| T8 literal texts | D1 to D15; R9 to R16 through their literal text: R9, R10, R11, R12, R13 and R15 in D1; R10 also in D9; R11 in D13; R12 in D2, D6, D7 and D10; R14 in D3, D5 and D7; R16 in D14; D15 by T13 | a script that counts each "with" or "insert" text of section 6.2 and each replaced text | each new text: count 1; each replaced text of D2, D3, D4, D6, D8, D10, D11, D12, D13, D14 and the second and third places of D7: count 0 where the new text does not contain it, otherwise count 1 inside the new text |
| T9 file scope | section 6.1 | `git diff --name-only origin/main...HEAD` | exactly the three files of section 6.1 |
| T10 no other lines | section 3 | `git diff --unified=0 origin/main...HEAD` hunks | only the hunks that D1 to D15 produce |
| T11 ASCII and docs | writing standards; pull-requests.md rule 8 | T4 and T5 commands | as T4 and T5 |
| T12 boundary, review | R9, R10 | D12 against #651 check 7406833029 and [decision 7406390957](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406390957) | finding 1 is the case decision 7407648687 point 1 cites; finding 4 is excluded because changing an input of a named run is a spend change; outcome Ask while any finding is outside both rules |
| T13 citation, review | section 8, last bullet | the three files | the conditions of "Consequence changes" appear only in factory.md; the skills cite it by name |

## 7. Pull request 3: `questions-first`

### 7.1 Scope

| Path | Change |
|---|---|
| `.agents/skills/plan-pr/SKILL.md` | step 1 (E1); step 6 (E2) |
| docs/agents/factory.md | "Standing approval" bullet (E3) |

Size (counted by script from the literal texts below, 2026-12-04, not an estimate): 2 changed lines in `plan-pr/SKILL.md`, 1 changed line in factory.md. Two files.

### 7.2 Changes, with literal text

E1. `.agents/skills/plan-pr/SKILL.md`, step 1: replace

> Done when the initial read and snapshot are complete, the authorities are listed in creation order, and candidate selection under factory.md "Item lifecycle" step 3 is complete.

with

> Then list every point the authorities leave open for the plan. If there is any, post only those questions as one comment on the issue that starts with `**Decision needed:**`, and hand off under AGENTS.md GOVERNANCE "Handoffs"; write the plan after the answers are recorded as decisions on the issue, in this session if they arrive in it. When your prompt includes the words "standing approval", return the questions to the calling session instead of posting them. Done when the initial read and snapshot are complete, the authorities are listed in creation order, candidate selection under factory.md "Item lifecycle" step 3 is complete, and either no point is open or the open points are answered by decisions on the issue.

E2. `.agents/skills/plan-pr/SKILL.md`, step 6: replace

> asking Hari to review the plan.

with

> asking Hari to review the plan. Write each question to Hari, here and in step 1, short and standalone, decidable without reading the plan, with options and a recommendation.

E3. docs/agents/factory.md, "Standing approval" bullet: after the sentence

> Any other outcome is a handoff under AGENTS.md GOVERNANCE "Handoffs".

insert, after one space:

> When the planning subagent returns questions under the `plan-pr` skill's step 1, that handoff carries them.

### 7.3 Requirements

R17. WHEN a planning session, after its catch-up, finds any point the authorities leave open, THEN it posts only those questions, in one `**Decision needed:**` comment, and writes no plan until decisions on the issue answer them.

R18. WHEN no point is open, THEN it writes the plan at once.

R19. WHEN its prompt includes "standing approval", THEN it returns the questions to the calling session and posts nothing.

R20. WHEN a planning session writes any question to Hari, THEN each question is short, standalone and decidable without reading the plan, with options and a recommendation.

R21. WHEN an `implement-plan` session under "Standing approval" receives questions from its planning subagent, THEN its handoff carries them.

### 7.4 Test map

| Test | Covers | Input | Expected |
|---|---|---|---|
| T14 literal texts | E1 to E3; R17 to R19 in E1; R20 in E2; R21 in E3 | the T1 script on E1 to E3 | each new text: count 1; the replaced text of E1: count 0; the replaced text of E2: count 1, as the first sentence of the E2 new text |
| T15 file scope and lines | section 7.1 | `git diff --name-only origin/main...HEAD` and `--unified=0` hunks | only `.agents/skills/plan-pr/SKILL.md` and `docs/agents/factory.md`; only the E1 to E3 hunks |
| T16 ASCII and docs | as T11 | as T11 | as T4 and T5 |

## 8. Invariants and safety rules

- No AGENTS.md hard safety rule, GOVERNANCE "Merge rule" condition or "Verdict integrity" rule changes. AGENTS.md is not edited.
- Neither control-session rule touches a hypothesis, a decision rule, an expected outcome or a published claim, adds a dispatch or a run, or changes spend.
- The step 5 cap stays the default. Pull request 1 adds at most one revision and one check per plan; pull request 2 adds at most one revision and one check per Hari decision or approval it links.
- Each new rule is stated once, in the file that owns it, and the other files cite it (docs/agents/factory.md "Item lifecycle" step 3, contract-grade definition; AGENTS.md "Skills", last paragraph): "Check cap extension" in `plan-pr`, "Consequence changes" in factory.md, questions first in `plan-pr` step 1.

## 9. Effect on the cited cases

The #651 capping check [7406833029](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406833029) is the evidence of both the issue body and decision 7407648687 point 1.

- Under pull request 1 alone it does not qualify: finding 1 adds files and changes a contract, finding 2 adds docs/blueprint.md, a protected path, and finding 4 sets the `suite` input of a named dispatch. Only finding 3 narrows scope.
- Under pull request 2, finding 1 is the case point 1 cites as a consequence of [decision 7406390957](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406390957) Q9. Finding 2 qualifies only if the control session shows it is strictly required by a Hari decision; the check said Hari's Q5 (e) "approves the setting as a scope addition but does not amend the blueprint". Finding 4 is not a consequence change: it changes the inputs of a named run, which D1 excludes as a spend change, and the #651 planner's [handoff 7406854356](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406854356) says "no decision names this dispatch". So with both rules the check would still have gone to Hari, because of finding 4.

How often a capping check qualifies under either rule is not measured.

## 10. Deployment assumptions

None. The change is text that sessions read; nothing is deployed.

## 11. Plan-check questions

(a) Effort scaled by a runtime count: none in the implementation. Each rule caps its own effort: pull request 1 at one revision and one check per plan; pull request 2 at one revision and one check per Hari decision or approval linked; pull request 3 at one question comment per plan before writing.

(b) Stricter than the authorities, and why. There is no parent plan. Pull request 1 against the issue body: once per plan, at any capping check (decision 7408644057 point 2); condition 5; an exclusion list that adds a requirement, a timeout, a verdict rule, an open question and departing from a decision; the planning session verifies the control action; capping checks under "Standing approval" are left out. Pull request 2 against decisions 7407648687, 7407962773 and 7408372134: a cap includes a plan's cap on runs, because AGENTS.md hard safety rule 8 calls it "the plan's cap on runs", so adding a dispatch is excluded; the definition of "gate" is the one decision 7408644057 point 1 sets, not a choice of this plan; one consequence change per Hari decision or approval linked; the fresh check also needs "Open questions for Hari" to state `None`; the merge rule stays as it is on every path. When a consequence-change control action names the current revision of a plan, D14 has `plan-pr` select that plan in place of any other candidate, so the change is not blocked by an unrelated missing plan. Pull request 3 is as decision 7407962773 point 3 states, plus the standing-approval return path and E3, because a standing-approval subagent cannot hand off, and E2 adds "with options and a recommendation", which neither decision states; the earlier handoffs on this issue used that form.

(c) Checks depending on code, data or behaviour neither on `main` nor in the pull request: pull request 2's "current" texts marked "(after pull request 1)" depend on pull request 1 merging as planned, and pull request 3 follows pull request 2; the implementer recounts them (section 12) and stops otherwise (section 16). T6 and T12 read #651 comments that exist. C8 and D4 state a fact about `scripts/decision-log.py` on `main` (lines 21 to 22 and 64 to 65 match only the `Engineering choice` marker).

## 12. Acceptance commands

For each pull request:
1. Its literal-text, file-scope, hunk, ASCII and docs tests (T1 to T5, T8 to T11, or T14 to T16), run on the pull request head; evidence: output in the pull request implementation notes.
2. The cold review under CLAUDE.md "Before opening a pull request" item 2, and Codex review; evidence: the last round and the head SHA in the pull request description.

Before writing, each implementer checks that every "current" text of its pull request occurs exactly once on the `main` it branches from. #689 rewrites docs/agents/factory.md and #690 edits the control-session skill; if either merges first and moves or changes a current text, that is a stop (section 16).

## 13. Deferred work

- `scripts/decision-log.py` printing the two new markers. Evidence: lines 21 to 22 and 64 to 65 match only `Engineering choice: decided by the control session`. Not on any verdict path: the catch-up rule (C7, D3) is the binding read and the log is a reading aid (docs/agents/factory.md "Authority reads", first paragraph), and C8 and D4 record the gap. Deferral is permitted because `scripts/` is outside the paths the issue names and is a Hari-only path. Responsible: Hari, by a new issue if he wants it. Completion evidence: the log prints such comments, with a test in `scripts/tests/test_decision_log.py`. Gate it blocks: none.

## 14. Sources

- Issue #688 body and decisions 7407648687 and 7407962773 (section 2).
- `.agents/skills/plan-pr/SKILL.md`, `.agents/skills/control-session/SKILL.md`, docs/agents/factory.md, AGENTS.md and `scripts/decision-log.py`, at `5962de2e648a33c482f1aec5a660c8530612184b`.
- #651 [check 7406833029](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406833029), [handoff 7406854356](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406854356), [decision 7406982569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406982569), read 2026-12-04.
- #687 [decision 7407145612](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7407145612) and [control action 7407327623](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7407327623), context only.

## 15. Open questions for Hari

None.

## 16. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope, or any literal text of sections 5.2, 6.2 or 7.2, or when a "current" text of its pull request does not occur exactly once on `main`.
