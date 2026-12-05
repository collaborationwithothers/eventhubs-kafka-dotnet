# Plan: thumbs-up-azure (issue #753)

Revision: r2
Base commit: `30c9137e7d81138f1f89b19c014b0d7454f9898e` (`main`, after pull request #746 merged)

This plan removes Hari's thumbs-up from every decision, approval and plan amendment except those that authorize a run of a workflow that uses the `parchwell-scenarios` environment: a decision or approval that AGENTS.md hard safety rule 8 requires, an `## Approval` of a plan that names such a run, and an amendment that adds or changes such a run or raises its cap. Every other decision binds as soon as it is recorded, and Hari's merge click stays the stop for Hari-only paths. The change is one pull request: two places in docs/agents/factory.md, one sentence of AGENTS.md hard safety rule 8, and one code comment in `scripts/decision-log.py`, whose behaviour does not change.

## Changes since r1

r1 was commit `5539e1da33a2d7e870bf97dc67a20e8bb05977db`, checked in [plan check 7442415293](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/753#issuecomment-7442415293). This revision applies [decision 7442457123](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/753#issuecomment-7442457123):

- Point 1 (the r1 open question, answered "yes"): change 1 adds that an `## Approval` of a plan revision that names a `parchwell-scenarios` run needs the thumbs-up. R2 is rewritten; R11 is added; changes 3 and 5 are reworded to match.
- Point 2 (check note N2, adopted): change 1 and R2 add ", or changes the workflow or inputs of such a run" after "did not name".
- Point 3: N1 is stated under "Goal and authority"; the correction to the issue body stands.
- A new open question: whether point 1 applies to approvals posted before the pull request merges (see "Open questions for Hari").
- The size estimate is recounted by script.

## Goal and authority

Goal: Hari gives a thumbs-up only where a forged or misread record would authorize money spent on Azure scenario runs. Everywhere else, the cost of a wrong record is agent work, and Hari's merge click on a Hari-only path stops it before `main` (issue body, "Direction" items 1, 2 and 4, "Risk accepted by name"; [decision 7442457123](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/753#issuecomment-7442457123) point 1).

Authority, in creation order:

1. The issue body of #753 (author `haripraghash-bot`, `author_association` `MEMBER`, `updated_at` 2026-12-05T17:28:30Z as read). Its "Direction" items 1 to 5 set the change; "Risk accepted by name" names the risk; "Coordination" says the plan starts from `main` after pull request #746 merges.
2. [Decision 7442193354](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/753#issuecomment-7442193354): Hari's "yes" in the #687 control session, recorded with `Confirmation: thumbs-up required`. Point 1: the issue is planned with the direction in its body. Point 2: the risk in the body is accepted by name. Point 3: planning starts now; the plan is reserved to Hari. `python3 scripts/decision-log.py --issue 753` reported "Confirmation: thumbs-up from haripraghash." on 2026-12-05.

3. [decision 7442457123](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/753#issuecomment-7442457123): Hari's "yes" in the #687 control session to the r1 handoff. Point 1: a recorded `## Approval` (or decision) that authorizes a `parchwell-scenarios` run carries `Confirmation: thumbs-up required`. Point 2: the N2 wording of check 7442415293 is adopted. Point 3: N1 and the correction to the issue body stand. Point 4: r2 gets one fresh check, then returns to Hari for approval. It carries no confirmation line: it tightens the plan and relaxes nothing.

[Control action 7442200646](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/753#issuecomment-7442200646) records the start of this session and carries no authority marker.

Strongest counterargument, stated for Hari. Today the thumbs-up is the only proof that an agent-recorded decision's words are Hari's (docs/agents/factory.md "Item lifecycle" step 3). After this change, a fabricated or misread `## Decision` posted as `haripraghash-bot` binds at once. Its cost is bounded only where a Hari-only path or an Azure run is involved. A decision whose effect lands entirely on paths outside the required reviewers patterns of docs/agents/factory-implementation.md "Ruleset" (for example `src/Parchwell.Kafka/`, `tests/Parchwell.Kafka.Tests/` or `docs/operations/`) reaches `main` through an agent's merge with no Hari click. That is the same exposure those paths have today for work that needs no decision at all, so the issue's accepted risk covers it, but the issue body's sentence "Nothing reaches `main` on a Hari-only path ... without Hari's own click" is true only for Hari-only paths.

Spend that is not Azure (check 7442415293 note N1, kept by [decision 7442457123](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/753#issuecomment-7442457123) point 3). The rule after pull request #746 also kept the thumbs-up on decisions about money that is not Azure, for example a spend cap on a model evaluation under the `plan-pr` skill's "Plan rules" rule 6. After this change such a decision needs no thumbs-up. That matches the issue's "Direction" item 1. A model evaluation plan stays reserved to Hari by "Control session" "Plan approval" item 5.

What stays with Hari, unchanged by this plan:

- His merge click on classes H1 to H4 of docs/agents/factory-implementation.md "Merge autonomy" (issue "Direction" item 2), enforced by the required reviewers rule of "Ruleset".
- "Control session" "Plan approval" reserved items 2, 4 and 8 (docs/agents/factory.md), which keep with Hari every plan that touches a Hari-only path, names an Azure run, or relaxes a gate.
- "Control session" "Engineering choices" exclusions, which keep gates, caps, spend and accepted risks with Hari.

Out of scope: issue "Direction" item 3 (agent merge as gates come online) is the work of #752 and of docs/agents/factory-implementation.md "Merge autonomy"; this plan changes neither.

## Scope

One pull request.

Files allowed to change:

- `docs/agents/factory.md`: line 7 (the "Status:" paragraph) and line 138 (the "After Hari approves the plan" bullet of "Item lifecycle" step 3) only.
- `AGENTS.md`: line 33 (hard safety rule 8) only.
- `scripts/decision-log.py`: line 17 (the comment above `CONFIRMATION_MARKER`) only.

Paths that must not change: every other path, including `CLAUDE.md`, `.agents/skills/`, `.claude/`, `.codex/`, `scripts/tests/test_decision_log.py`, docs/agents/factory-implementation.md, docs/agents/factory-control.md and docs/blueprint.md.

Why the other places that mention the thumbs-up do not change (`git grep -n -i -E 'thumbs|Confirmation' -- AGENTS.md CLAUDE.md docs/agents .agents .claude .codex scripts/decision-log.py docs/blueprint.md` on the base commit):

- docs/agents/factory.md line 106 ("Decision log") describes what the script reports for a comment that carries the line. The script's behaviour does not change, so the text stays true.
- docs/agents/factory.md line 153 ("Engineering choices": "needs no thumbs-up") and line 181 ("Plan approval": "It needs no thumbs-up") stay true.
- `.agents/skills/plan-pr/SKILL.md` line 27 ("no decision by Hari and no thumbs-up") stays true.
- `.agents/skills/implement-plan/SKILL.md` line 25 ("When docs/agents/factory.md "Item lifecycle" step 3 requires his thumbs-up") cites the rule and stays true.
- docs/agents/factory-implementation.md line 37 and docs/blueprint.md line 585 are about Codex's reaction on a pull request, not this rule.

The rule is stated once, in docs/agents/factory.md "Item lifecycle" step 3, which owns it. AGENTS.md hard safety rule 8 cites it.

## External contracts

1. The marker line `Confirmation: thumbs-up required`, unchanged in text. `scripts/decision-log.py` line 18 reads it.
2. What `scripts/decision-log.py` prints for a comment, unchanged: for a comment that carries the line, one of the four `Confirmation:` lines of lines 131, 141, 144 to 145 and 146; for any other comment, no `Confirmation:` line.
3. The set of decisions that must carry the line, changed by R1 to R3.
4. The headings `## Decision` and `## Approval`, unchanged.

## Requirements

R1. WHEN a `## Decision` or `## Approval` is the comment that AGENTS.md hard safety rule 8 requires for a run of a workflow with a job that uses the `parchwell-scenarios` environment (a run no approved plan names, a run beyond a plan's cap, a re-run of any job, or a second attempt after a failed run), THEN it carries `Confirmation: thumbs-up required`, and no session acts on it until `scripts/decision-log.py` reports Hari's thumbs-up given at or after the comment's last edit.

R2. WHEN an `## Approval` approves a plan revision that names such a run, its `Deferred work` included, OR a decision or approval amends an approved plan so that the plan names such a run it did not name, or changes the workflow or inputs of such a run, or raises the plan's cap on such runs, THEN R1's line and thumbs-up apply to it. This holds for a comment posted as `haripraghash` too, as the unchanged sentence of line 138 states for every such decision.

R3. WHEN any other decision, approval or plan amendment is recorded, including one that relaxes a gate or cap or accepts a risk by name, THEN it is recorded without the line, needs no thumbs-up, and binds as soon as it is recorded.

R4. WHEN a comment carries the line, THEN it needs the thumbs-up whatever it records. (This keeps `scripts/decision-log.py`'s "Do not act on this decision." output true for every comment it applies to, including comments recorded before this change.)

R5. WHEN a reading session finds a decision or approval of R1 or R2 without the line, THEN it treats it as unconfirmed (the existing sentence "A reading session that finds such a decision without that line treats it as unconfirmed." stays).

R6. WHEN the rule text states the consequence of R3, THEN it states that Hari's merge of each pull request that touches a Hari-only path (AGENTS.md GOVERNANCE "Merge rule") is still the stop before `main`, and keeps the existing residual sentence on the chat read-back.

R7. WHEN AGENTS.md hard safety rule 8 lists the runs that need a decision, THEN it cites docs/agents/factory.md "Item lifecycle" step 3 for the thumbs-up instead of stating its own narrower condition ("when the decision relaxes a cap").

R8. WHEN `scripts/decision-log.py` is changed, THEN only the comment on line 17 changes, and `python3 -m unittest discover -s scripts/tests -p test_decision_log.py` passes with the same 28 tests as on the base commit.

R11. WHEN an `## Approval` of a plan that names such a run was posted before the pull request for issue #753 merged, THEN R2 does not apply to it, and it keeps the authority it had (see "Open questions for Hari" 1).

R9. WHEN the pull request changes "Item lifecycle" step 3, THEN the "Status:" paragraph of docs/agents/factory.md records the amendment.

R10. WHEN the pull request is opened, THEN no other text of the three files changes and no other file changes.

Failure path: WHEN any old text in "Literal changes" does not occur exactly once in its file at the implementer's base, THEN the implementer stops under the stop rule.

## Literal changes

Change 1, docs/agents/factory.md line 138. Replace exactly this text:

```text
A decision that relaxes a gate or cap, accepts a risk by name, or amends an approved plan also needs a thumbs-up reaction from `haripraghash` on the comment that records it, which carries the line `Confirmation: thumbs-up required`, when it touches one of these five subjects: (1) money, or a run of a workflow that reaches Azure, judged from the workflow's file on `main`, which includes each such decision under AGENTS.md hard safety rule 8; (2) publication: a path or label of class H1 or a path of class H4 in docs/agents/factory-implementation.md "Merge autonomy", a file under `/scenarios/`, a verdict, AGENTS.md GOVERNANCE "Verdict integrity", or a validity rule or mutation acceptance under "Evidence pack"; (3) scope beyond the frozen inventory of docs/blueprint.md section 12, its deferred list included; (4) an AGENTS.md hard safety rule; (5) AGENTS.md GOVERNANCE "Merge rule", a gate or class of docs/agents/factory-implementation.md "Merge autonomy", or the closed list of agent-mergeable paths or a rule of the `main-protection` ruleset in its "Ruleset". A decision of that kind that touches none of the five, for example one that reorders tracked items, amends a plan, accepts a named risk inside a plan, or relaxes a cap on planning or review work, is recorded without that line and needs no thumbs-up. A recording session that cannot tell whether a decision touches one of the five adds the line, and a comment that carries the line needs the thumbs-up whatever it touches. A reading session that cannot tell whether a decision recorded without that line touches one of the five treats it as unconfirmed. Below, "such a decision" means a decision that needs that thumbs-up under this rule.
```

with exactly this text:

```text
A `## Decision` or `## Approval` that AGENTS.md hard safety rule 8 requires for a run of a workflow with a job that uses the `parchwell-scenarios` environment, judged from the workflow's file on `main`, also needs a thumbs-up reaction from `haripraghash` on the comment that records it, which carries the line `Confirmation: thumbs-up required`. So does an `## Approval` of a plan revision that names such a run, its `Deferred work` included, posted after the pull request for issue #753 merged, and a decision or approval that amends an approved plan so that it names such a run it did not name, or changes the workflow or inputs of such a run, or raises the plan's cap on such runs. No other decision, approval or plan amendment needs a thumbs-up, including one that relaxes a gate or cap or accepts a risk by name, and a recording session adds that line to no other comment. A comment that carries the line needs the thumbs-up whatever it records. Below, "such a decision" means a decision or approval that needs that thumbs-up under this rule.
```

Change 2, docs/agents/factory.md line 138. Replace exactly this text:

```text
and a record that no read-back showed Hari is checked by nothing. Basis: [#270 decision 7236098244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/270#issuecomment-7236098244), narrowed by [#742](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/742) and Hari's merge of its pull request.
```

with exactly this text:

```text
and a record that no read-back showed Hari is checked by nothing. A decision that needs no thumbs-up binds as soon as it is recorded; if it is wrong or fabricated, Hari's merge of each pull request that touches a Hari-only path (AGENTS.md GOVERNANCE "Merge rule") is still the stop before `main`. Basis: [#270 decision 7236098244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/270#issuecomment-7236098244), narrowed by [#742](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/742) and Hari's merge of its pull request, and by [#753](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/753) and Hari's merge of its pull request.
```

Change 3, docs/agents/factory.md line 7. Append exactly this text to the end of the line, after a single space:

```text
Amended in the pull request for issue #753: "Item lifecycle" step 3, the thumbs-up kept only for decisions and approvals that authorize a `parchwell-scenarios` run; Hari's merge of that pull request is the approval.
```

Change 4, AGENTS.md line 33. Replace exactly this text:

```text
That covers a run no approved plan names, a run beyond a plan's cap, a re-run of any job, and a second attempt after a failed run; when the decision relaxes a cap, it carries `Confirmation: thumbs-up required`.
```

with exactly this text:

```text
That covers a run no approved plan names, a run beyond a plan's cap, a re-run of any job, and a second attempt after a failed run. That decision or approval also needs Hari's thumbs-up under docs/agents/factory.md "Item lifecycle" step 3.
```

Change 5, `scripts/decision-log.py` line 17. Replace exactly this line:

```text
# A recording comment carries this line when its decision loosens a safeguard.
```

with exactly these two lines:

```text
# A recording comment carries this line when its decision or approval authorizes a
# parchwell-scenarios run; docs/agents/factory.md "Item lifecycle" step 3.
```

## Invariants and safety rules

- The marker text, the reaction check, the "at or after the comment's last edit" rule and every output line of `scripts/decision-log.py` are unchanged.
- Every decision that AGENTS.md hard safety rule 8 requires for a `parchwell-scenarios` run keeps the thumbs-up. No hard safety rule is weakened: rule 8's change widens the thumbs-up from cap-relaxing decisions to every such decision, which matches the rule in docs/agents/factory.md after pull request #746 (subject 1, "which includes each such decision under AGENTS.md hard safety rule 8").
- The ruleset, CODEOWNERS, "Merge autonomy" classes and "Control session" sections are unchanged, so every stop that a merge click or a reserved plan gives Hari today stays.
- The change removes a requirement and adds no new kind of decision and no new authority.
- ASCII punctuation only.

## Test map

The pull request changes prose and one code comment, so each requirement maps to a scripted check the implementer runs, with a literal expected value. "Count" means a `python3 -c` script that reads the file as UTF-8 and prints `str.count(text)`.

| Req | Test | Input | Expected |
|---|---|---|---|
| R1 to R4, R11 | T1 new rule present | count, in docs/agents/factory.md, of the full replacement text of change 1 | `1` |
| R3 | T2 five-subject text gone | count, in docs/agents/factory.md, of `when it touches one of these five subjects` | `0`; on the base commit `1` |
| R5 | T3 unconfirmed sentence kept | count, in docs/agents/factory.md, of `A reading session that finds such a decision without that line treats it as unconfirmed.` | `1`, as on the base commit |
| R6 | T4 merge-click sentence present | count, in docs/agents/factory.md, of the full replacement text of change 2 | `1` |
| R9 | T5 status amended | line 7 of docs/agents/factory.md ends with the text of change 3 | `True` |
| R7 | T6 rule 8 cites | count, in AGENTS.md, of the full replacement text of change 4; and of `when the decision relaxes a cap` | `1`; `0` |
| R8 | T7 script comment | count, in `scripts/decision-log.py`, of the two replacement lines of change 5 joined by a newline | `1` |
| R8 | T8 script behaviour | `python3 -m unittest discover -s scripts/tests -p test_decision_log.py` | `OK`, `Ran 28 tests`, as on the base commit (run 2026-12-05 at the base commit) |
| R8 | T9 script code unchanged | script: `scripts/decision-log.py` with change 5 reverted by exact string replacement equals the base commit's file byte for byte | `True` |
| R10 | T10 only planned files | `git diff --name-only origin/main...HEAD` | exactly `AGENTS.md`, `docs/agents/factory.md`, `scripts/decision-log.py` |
| R10 | T11 rest unchanged | script: each of the three files with its changes reverted by exact string replacement equals the base commit's file byte for byte | `True` for each |
| invariant | T12 ASCII | `LC_ALL=C grep -c -P '[^\x00-\x7F]'` on each of the three files | the same count as on the base commit |

Existing tests: the plan adds and tightens no check, so the standing fixture rule (plan-pr "Plan rules" rule 2) does not apply. No existing test changes.

## Deployment assumptions

None. The change is prose and a code comment; nothing deployed reads it.

## Acceptance commands

1. T1 to T12 above, each producing its expected value, recorded in the PR implementation notes with the command.
2. `npm run check:docs`: no warning on the changed lines. Warnings elsewhere take one blanket line under docs/agents/pull-requests.md rule 8.
3. The required status checks `.NET verification` and `Lifecycle verification` pass on the final head.

## Plan-check questions

(a) Steps whose effort scales with a number unknown at planning time: none. The change is five fixed text edits.

(b) Where the plan is stricter than its authority: the issue body is the parent direction; there is no item plan.

- R2 keeps the thumbs-up on an `## Approval` of a plan that names a `parchwell-scenarios` run, and on a plan amendment that adds such a run, changes its workflow or inputs, or raises a plan's run cap. The issue's item 1 names only a dispatch "that no approved plan names or that exceeds a plan's cap". [Decision 7442457123](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/753#issuecomment-7442457123) points 1 and 2 add the approval and the inputs wording. Without the amendment part, an amendment recorded without a thumbs-up would make the run one an approved plan names, so the exception of item 1 could be passed by amending the plan first; under the rule after pull request #746 such an amendment already needs the thumbs-up (subject 1).
- R11 limits R2's approval part to approvals posted after the pull request merges, so that plans approved today keep their authority. This is a planning choice the authorities leave open; it is open question 1.
- R1 keeps the thumbs-up on every decision that rule 8 requires, including a re-run of any job and a second attempt after a failed run, which the issue's item 1 does not name. Those are runs that no approved plan authorizes under rule 8, and the rule after pull request #746 already keeps them (subject 1), so "That one keeps it" keeps all four.
- R4 keeps the thumbs-up on any comment that carries the line, so the script's output stays true and old comments keep their meaning.

(c) Tests or checks that depend on code, data or behaviour neither on `main` nor in the pull request: none. Pull request #746 is merged before the base commit.

(d) Routes, on `main` at `30c9137e7d81138f1f89b19c014b0d7454f9898e`:

- Required status checks `.NET verification` and `Lifecycle verification` (docs/agents/factory-implementation.md line 51, "Ruleset"). Both are jobs of `.github/workflows/dotnet-verification.yml`, which triggers on `pull_request`, `push` to `main`, `merge_group` and `workflow_dispatch` with no `paths` filter (lines 3 to 9). The `.NET verification` job (line 120) runs `test_decision_log.py` at line 136, which T8 runs first. No test reads the prose this plan changes: `git grep -l -E 'thumbs-up required|five subjects' -- tests scripts/tests src infra/scripts` lists only `scripts/tests/test_decision_log.py`, which checks the marker line and the script's output, both unchanged.
- `scripts/decision-log.py`, which every session runs to read decisions: it reads the marker at line 18 and lines 69 to 70, and the reaction at lines 124 to 146. Only its comment changes, so it accepts the change; T8 and T9 show it.
- The `Codex review gate` job (`.github/workflows/dotnet-verification.yml` lines 223 to 241) runs on the pull request and merge group. It is not a required status check (docs/agents/factory-implementation.md line 73, G1), and it judges Codex's review of the head, not the diff.
- The merge queue, which runs the required checks on the merge-group commit (docs/agents/factory-implementation.md line 52; AGENTS.md "GitHub issues and pull requests").
- `npm run check:docs` (`package.json` line 7, `scripts/check-docs.mjs`), run before the cold review under docs/agents/pull-requests.md rule 8 and by the advisory `docs-advisory.yml`. It is advisory; acceptance command 2 requires no warning on the changed lines.

## Size estimate

Estimate, made 2026-12-05 from the literal changes above: 3 files, 4 lines changed and 1 line added. Counted by script over the literal blocks: 353 words removed and 356 words added. Size is reported, not enforced.

## Sources

- docs/agents/factory.md at the base commit: line 7 ("Status:"), line 106 ("Decision log"), line 138 ("Item lifecycle" step 3, thumbs-up rule as left by pull request #746), line 153 ("Engineering choices"), lines 155 to 183 ("Plan approval").
- docs/agents/factory-implementation.md at the base commit: lines 39 to 58 ("Ruleset", required status checks at line 51, merge queue at line 52), lines 61 to 104 ("Merge autonomy", gate G1 at line 73, classes H1 to H4).
- AGENTS.md at the base commit: line 33 (hard safety rule 8), GOVERNANCE "Merge rule".
- `.agents/skills/implement-plan/SKILL.md` line 25, `.agents/skills/plan-pr/SKILL.md` line 27.
- `scripts/decision-log.py` lines 17 to 18, 69 to 70, 124 to 146; `scripts/tests/test_decision_log.py`.
- `.github/workflows/dotnet-verification.yml` lines 3 to 9, 120 to 136, 223 to 241.
- Pull request #746 (issue #742), merged as merge commit `30c9137e7d81138f1f89b19c014b0d7454f9898e`.

External behaviour (plan-pr "Plan rules" rule 1): the plan relies on no Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour. It relies on GitHub reaction timestamps only as `scripts/decision-log.py` already does, unchanged.

## Open questions for Hari

1. Does the thumbs-up on an `## Approval` of a plan that names a `parchwell-scenarios` run ([decision 7442457123](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/753#issuecomment-7442457123) point 1) apply only to approvals posted after this pull request merges? Change 1 as written says yes ("posted after the pull request for issue #753 merged"; R11). Without that clause, the unchanged sentence "A reading session that finds such a decision without that line treats it as unconfirmed." would make every earlier approval of such a plan unconfirmed, and a control session could not dispatch a run that a plan approved today names until Hari reacted to that old approval. A "no" deletes the clause and R11; Hari would then add a thumbs-up to each earlier approval that still authorizes a run. The decision answers the r1 question but does not address approvals already posted.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope, including when any old text in "Literal changes" does not occur exactly once at its base.
