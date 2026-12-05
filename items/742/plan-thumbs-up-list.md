# Plan: thumbs-up-list (issue #742)

Revision: r3
Base commit: `7005e9aa15fa6da83caeade5ecd34364484c0f9b` (`main`)

This plan narrows the decisions that need Hari's thumbs-up to five subjects: money and Azure runs, publication, scope, the hard safety rules, and merge gates. Every other decision that relaxes a gate or cap, accepts a risk by name or amends an approved plan is recorded without the confirmation line. The change is one pull request that edits two lines of docs/agents/factory.md; no script, skill or AGENTS.md text changes.

## Changes since r2

r2 was commit `538762e37177967a4b189bb31094ea12e947ed11`, checked in [plan check 7440852134](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/742#issuecomment-7440852134). This revision applies [decision 7440885261](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/742#issuecomment-7440885261):

- Point 1: subject 2 in change 1 adds "or a path of class H4", "a validity rule or mutation acceptance under 'Evidence pack'", with the text r2 offered.
- Point 3: subject 2 adds "a file under `/scenarios/`".
- Point 4: change 1 adds, verbatim, `A reading session that cannot tell whether a decision recorded without that line touches one of the five treats it as unconfirmed.`; R3 and question (b) state it.
- Point 2: "Goal and authority" records the read-back decision; "Open questions for Hari" states None.
- The size estimate is recounted by script.

## Changes since r1

r1 was commit `f989ee934209b0c3d242f767ee6b80cb2d323bd5`, checked in [plan check 7440781301](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/742#issuecomment-7440781301).

- Blocking finding 1: change 1 now says "A decision of that kind that touches none of the five" and ends with a sentence that defines "such a decision" for the rest of line 138, so the three later uses mean only decisions that need the thumbs-up.
- P2: the size estimate is recounted by script: about 290 words.
- P2: the "Goal and authority" claim that every plan touching the five subjects is reserved to Hari is narrowed, naming `/infra/scripts/` as an exception.
- P2: R4 to R6 are written in WHEN/THEN form.
- The `npm run check:docs` route is added to question (d).

Blocking findings 2 and 3 are the two open questions; they wait for Hari.

## Goal and authority

Goal: cut the thumbs-up reactions Hari gives for decisions that touch none of the five subjects, while keeping the signature for decisions where a forged or wrong record would cost money, publish something wrong, widen scope, weaken a hard safety rule or weaken a merge gate.

Authority, in creation order:

1. The issue body of #742 (author `haripraghash-bot`, `author_association` `MEMBER`, `updated_at` read 2026-12-05). Its "Proposal" gives the direction: items 1 to 4.
2. [Decision 7440616129](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/742#issuecomment-7440616129): plan this issue now, planning only. `scripts/decision-log.py --issue 742` reported "Confirmation: thumbs-up from haripraghash." on 2026-12-05.
3. [decision 7440885261](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/742#issuecomment-7440885261): Hari answered the plan's open questions and the r2 check's two P2s in chat, recorded by the #687 control session. Points 1, 3 and 4 widen subject 2 and add the reading-session doubt rule; point 2 keeps the chat read-back as the only catch; point 5 allows one fresh check of this revision, then a return to Hari, and no further revision without his answer. The comment carries no confirmation line and states why: no point relaxes a gate or cap or accepts a risk by name.

The [Control action 7440625207](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/742#issuecomment-7440625207) records the start of this session and carries no authority marker.

What the thumbs-up does today (issue body, "What the thumbs-up does today"): it is a signature, not a review. `scripts/decision-log.py` lines 127 to 146 report whether `haripraghash` reacted `+1` at or after the comment's last edit. It is the only evidence that an agent-recorded decision's words are Hari's.

Strongest counterargument, stated for Hari. A decision outside the five subjects, recorded by `haripraghash-bot`, will have no proof of origin. An agent could record a plan amendment Hari never gave. Two facts limit that cost. First, the control session already approves plan amendments without a thumbs-up, for plans that "Control session" "Plan approval" does not reserve (docs/agents/factory.md line 181, "A revision of a plan approved under this section is an amendment that the control session may approve"). Second, most plans that touch the five subjects are reserved to Hari by that section's items 2, 3, 4, 8 and 9 (lines 161 to 169). Not all: no reserved path pattern covers `/infra/scripts/`, which holds `infra/scripts/lifecycle/lifecycle.sh` (hard safety rule 6; docs/agents/factory-implementation.md lines 48 and 84 to 87). A decision on such a plan still keeps the thumbs-up under subject 4. The residual is therefore an agent-recorded amendment, reorder or named risk inside work that touches none of the five subjects.

How a wrong record is caught (issue item 3). The recording session shows Hari each recorded point, with the comment link, before it acts (`.agents/skills/implement-plan/SKILL.md` line 25, "Decisions given in chat"). Hari corrects a wrong record with a later `## Decision` (docs/agents/factory.md line 138, "A correction is a later `## Decision` comment"). Hari's later merge of a pull request is not a catch: Hari has stated that he reads neither plans nor diffs (issue body; docs/agents/factory-implementation.md "Merge autonomy" line 63). A record that no chat read-back showed Hari is checked by nothing. The plan states that residual in the rule text (R3). Hari decided that the read-back is the only catch for now, and that a digest issue is opened only if a wrong record without the line is ever found ([decision 7440885261](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/742#issuecomment-7440885261) point 2).

Relation to the overlapping items (issue item 4):

- [#688](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/688), one revision past the check cap, merged in pull request #703 as the `plan-pr` skill's "Check cap extension". The sentence "An extension under the `plan-pr` skill's "Check cap extension" is not such a decision and needs no thumbs-up." stays unchanged. After this change, a further relaxation of the plan check cap by Hari is a cap on planning work and also needs no thumbs-up, unless it touches one of the five subjects.
- [#737](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/737), control-session plan approval, merged in pull request #739 as "Control session" "Plan approval". That approval already "needs no thumbs-up" (line 181). This change leaves that section unchanged. Its reserved items keep every plan that touches the five subjects with Hari; this change only removes the signature from Hari's own decisions on the rest.

## Scope

One pull request.

Files allowed to change:

- `docs/agents/factory.md`: line 7 (the "Status:" paragraph) and line 138 (the "After Hari approves the plan" bullet of "Item lifecycle" step 3) only.

Paths that must not change: every other path, including `AGENTS.md`, `CLAUDE.md`, `.agents/skills/`, `.claude/`, `scripts/decision-log.py`, `scripts/tests/test_decision_log.py`, docs/agents/factory-implementation.md and docs/agents/factory-control.md.

Why the other paths the issue lists do not change:

- AGENTS.md hard safety rule 8 says "when the decision relaxes a cap, it carries `Confirmation: thumbs-up required`" (AGENTS.md line 33). Each such decision names a workflow of the `parchwell-scenarios` environment, which reaches Azure, so subject 1 below keeps it. The sentence stays true.
- `.agents/skills/control-session/SKILL.md` does not mention the thumbs-up rule (`git grep -n -i thumbs .agents/skills/control-session/` on the base commit prints nothing).
- `.agents/skills/plan-pr/SKILL.md` line 27 says the check cap extension needs "no decision by Hari and no thumbs-up". It stays true.
- `.agents/skills/implement-plan/SKILL.md` line 25 says "When docs/agents/factory.md "Item lifecycle" step 3 requires his thumbs-up". It cites the rule and stays true.
- `scripts/decision-log.py` decides only whether a comment carries the marker line (lines 69 to 70) and whether the reaction exists (lines 127 to 146). The marker text and its meaning do not change, so the script does not change.

The rule is stated once, in docs/agents/factory.md, which owns it; the files above cite it.

## External contracts

1. The marker line `Confirmation: thumbs-up required`, unchanged in text. `scripts/decision-log.py` line 18 reads it.
2. The set of decisions that must carry the marker, changed by R1 and R2.
3. The heading `## Decision`, unchanged.

## Requirements

R1. WHEN a decision relaxes a gate or cap, accepts a risk by name, or amends an approved plan, AND it touches at least one of the five subjects of the new text, THEN the comment that records it carries `Confirmation: thumbs-up required`, and no session acts on it until `scripts/decision-log.py` reports Hari's thumbs-up given at or after the comment's last edit. This is today's rule, kept for those decisions.

R2. WHEN such a decision touches none of the five subjects, THEN it is recorded without the line and needs no thumbs-up.

R3. WHEN a recording session cannot tell whether a decision touches one of the five subjects, THEN it adds the line. WHEN a comment carries the line, THEN it needs the thumbs-up whatever it touches. WHEN a reading session finds a decision that touches one of the five subjects without the line, THEN it treats it as unconfirmed (unchanged sentence). WHEN a reading session cannot tell whether a decision recorded without the line touches one of the five, THEN it treats it as unconfirmed.

R4. WHEN a decision is recorded without the line, THEN the rule text states the residual: a decision recorded without the line rests on the recording session's record alone, the chat read-back is its only check, and a record no read-back showed Hari is checked by nothing.

R5. WHEN the pull request changes "Item lifecycle" step 3, THEN the "Status:" paragraph records the amendment.

R6. WHEN the pull request is opened, THEN no other text of docs/agents/factory.md changes and no other file changes.

Failure path: WHEN the old sentence in "Literal changes" does not occur exactly once in docs/agents/factory.md at the implementer's base, THEN the implementer stops under the stop rule.

## Literal changes

Change 1, docs/agents/factory.md line 138. Replace exactly this text:

```text
A decision that relaxes a gate or cap, accepts a risk by name, or amends an approved plan also needs a thumbs-up reaction from `haripraghash` on the comment that records it, which carries the line `Confirmation: thumbs-up required`.
```

with exactly this text:

```text
A decision that relaxes a gate or cap, accepts a risk by name, or amends an approved plan also needs a thumbs-up reaction from `haripraghash` on the comment that records it, which carries the line `Confirmation: thumbs-up required`, when it touches one of these five subjects: (1) money, or a run of a workflow that reaches Azure, judged from the workflow's file on `main`, which includes each such decision under AGENTS.md hard safety rule 8; (2) publication: a path or label of class H1 or a path of class H4 in docs/agents/factory-implementation.md "Merge autonomy", a file under `/scenarios/`, a verdict, AGENTS.md GOVERNANCE "Verdict integrity", or a validity rule or mutation acceptance under "Evidence pack"; (3) scope beyond the frozen inventory of docs/blueprint.md section 12, its deferred list included; (4) an AGENTS.md hard safety rule; (5) AGENTS.md GOVERNANCE "Merge rule", a gate or class of docs/agents/factory-implementation.md "Merge autonomy", or the closed list of agent-mergeable paths or a rule of the `main-protection` ruleset in its "Ruleset". A decision of that kind that touches none of the five, for example one that reorders tracked items, amends a plan, accepts a named risk inside a plan, or relaxes a cap on planning or review work, is recorded without that line and needs no thumbs-up. A recording session that cannot tell whether a decision touches one of the five adds the line, and a comment that carries the line needs the thumbs-up whatever it touches. A reading session that cannot tell whether a decision recorded without that line touches one of the five treats it as unconfirmed. Below, "such a decision" means a decision that needs that thumbs-up under this rule.
```

Change 2, docs/agents/factory.md line 138. Replace exactly this text:

```text
A reading session that finds such a decision without that line treats it as unconfirmed. Basis: [#270 decision 7236098244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/270#issuecomment-7236098244).
```

with exactly this text:

```text
A reading session that finds such a decision without that line treats it as unconfirmed. A decision recorded without that line rests on the recording session's record of Hari's words alone: its only check is the read-back of the `implement-plan` skill's "Decisions given in chat", which shows Hari each recorded point before the recording session acts, and a record that no read-back showed Hari is checked by nothing. Basis: [#270 decision 7236098244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/270#issuecomment-7236098244), narrowed by [#742](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/742) and Hari's merge of its pull request.
```

Change 3, docs/agents/factory.md line 7. Append exactly this text to the end of the line, after a single space:

```text
Amended in the pull request for issue #742: "Item lifecycle" step 3, the shorter list of decisions that need a thumbs-up; Hari's merge of that pull request is the approval.
```

## Invariants and safety rules

- The marker text, the reaction check and the "at or after the comment's last edit" rule are unchanged.
- Every decision that touches money, an Azure run, publication, scope, a hard safety rule or a merge gate keeps the thumbs-up.
- No AGENTS.md hard safety rule changes. Hard safety rule 8's dispatch rule keeps its confirmation line.
- The change only removes a requirement from decisions; it adds no new kind of decision and no new authority. "Control session" "Engineering choices" and "Plan approval" keep their exclusions unchanged.
- ASCII punctuation only.

## Test map

The pull request changes prose only, so each requirement maps to a scripted check run by the implementer, with a literal expected value.

| Req | Test | Input | Expected |
|---|---|---|---|
| R1, R2, R3 | T1 new text present | `python3 -c` script that reads docs/agents/factory.md and counts occurrences of the full "with exactly this text" of change 1 | `1` |
| R1 | T2 old sentence gone | same script, counting the full old text of change 1 followed directly by ` An extension under` (one space) | `0`; on the base commit it is `1` |
| R4 | T3 residual present | same script, counting the full "with exactly this text" of change 2 | `1` |
| R5 | T4 status amended | same script: line 7 ends with the text of change 3 | `True` |
| R6 | T5 only planned edits | `git diff --name-only origin/main...HEAD` | exactly `docs/agents/factory.md` |
| R6 | T6 only planned lines | `git diff -U0 origin/main...HEAD -- docs/agents/factory.md \| grep -c '^@@'` | `2` (hunks at lines 7 and 138) |
| R6 | T7 rest unchanged | script: the file with changes 1 to 3 reverted by exact string replacement equals the base commit's file byte for byte | `True` |
| route | T8 decision log unchanged | `python3 -m unittest discover -s scripts/tests -p 'test_decision_log.py'` | `OK`, 28 tests, as on the base commit (run 2026-12-05) |
| invariant | T9 ASCII | `LC_ALL=C grep -c -P '[^\x00-\x7F]' docs/agents/factory.md` | the same count as on the base commit |

Existing tests: the plan adds and tightens no check, so the standing fixture rule (plan-pr "Plan rules" rule 2) does not apply.

## Deployment assumptions

None. The change is prose; nothing deployed reads it.

## Acceptance commands

1. T1 to T9 above, each producing its expected value, recorded in the PR implementation notes with the command.
2. `npm run check:docs`: no warning on lines 7 or 138 of docs/agents/factory.md. Warnings elsewhere take one blanket line under docs/agents/pull-requests.md rule 8.
3. The required status checks `.NET verification` and `Lifecycle verification` pass on the final head.

## Plan-check questions

(a) Steps whose effort scales with a number unknown at planning time: none. The change is three fixed text edits.

(b) Where the plan is stricter than its authority: the issue body's "Proposal" is the parent direction; there is no item plan. The plan adds two rules the issue does not state: a recording session that cannot tell adds the line, and a comment that carries the line needs the thumbs-up whatever it touches. A third, added by [decision 7440885261](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/742#issuecomment-7440885261) point 4, makes a reading session that cannot tell treat an unlined decision as unconfirmed. Together they keep today's behaviour wherever either session is in doubt; a decision misclassified with confidence by both is not caught, and is the residual of R4. Subject 2 names AGENTS.md GOVERNANCE "Verdict integrity" beside "verdicts", because that section holds the rules that guard verdicts. Subject 5 names AGENTS.md GOVERNANCE "Merge rule" beside "Merge autonomy" and "Ruleset", because the merge rule is the text those sections implement. Subject 2 cites class H1 of "Merge autonomy" instead of restating its paths, so the list stays closed and owned in one place; H1 is `/results/`, `expected.yaml`, `/README.md`, `/docs/traces/`, `/docs/research/` and the `verdict` label (docs/agents/factory-implementation.md line 84), which adds `/docs/traces/` and `/docs/research/` to the issue's list.

(c) Tests or checks that depend on code, data or behaviour neither on `main` nor in the pull request: none.

(d) Routes, on `main` at `7005e9aa15fa6da83caeade5ecd34364484c0f9b`:

- Required status checks `.NET verification` and `Lifecycle verification` (docs/agents/factory-implementation.md line 51). Both are jobs of `.github/workflows/dotnet-verification.yml`, which triggers on `pull_request` and `merge_group` with no `paths` filter (lines 3 to 9), and whose lifecycle job runs `infra/scripts/lifecycle/check-offline.sh` (line 264). No test reads "Item lifecycle" step 3: `git grep -l -E 'factory\.md|thumbs-up required' -- tests scripts/tests src infra/scripts` lists only `scripts/tests/test_decision_log.py`, `src/Parchwell.Scenarios/` files and `tests/Parchwell.Scenarios.Tests/ScenarioLoaderTests.cs`; the `src/` and `tests/` files cite the plan template's repeat minimum, and the first checks the marker line and the script's own output text, which this plan does not change.
- `scripts/decision-log.py`, which every session runs to read decisions: it reads the marker at line 18 and lines 69 to 70 and the reaction at lines 127 to 146. The plan keeps the marker text, so it accepts the change; T8 shows it.
- The merge queue, which runs the same required checks on the merge-group commit (AGENTS.md "GitHub issues and pull requests").
- `npm run check:docs` (`scripts/check-docs.mjs`), run before the cold review under docs/agents/pull-requests.md rule 8 and by the advisory `docs-advisory.yml`. It is advisory, not a required check; acceptance command 2 requires no warning on the changed lines.

## Size estimate

Estimate, made 2026-12-05 from the literal changes above: 1 file, 2 lines changed (lines 7 and 138), about 330 words added, counted by script over the literal blocks. Size is reported, not enforced.

## Sources

- docs/agents/factory.md at the base commit: line 7 ("Status:"), line 138 ("Item lifecycle" step 3, thumbs-up rule), lines 155 to 183 ("Control session" "Plan approval", the approval paragraph at line 181).
- docs/agents/factory-implementation.md at the base commit: line 51 ("Ruleset" required status checks), lines 61 to 100 ("Merge autonomy", class H1 at line 84).
- AGENTS.md at the base commit: line 33 (hard safety rule 8).
- `.agents/skills/implement-plan/SKILL.md` line 25, `.agents/skills/plan-pr/SKILL.md` line 27, `.agents/skills/control-session/SKILL.md`.
- `scripts/decision-log.py` lines 18, 69 to 70, 127 to 146; `scripts/tests/test_decision_log.py`.
- `.github/workflows/dotnet-verification.yml` lines 3 to 9 and 264.
- Issues #688 and #737 (bodies read 2026-12-05); pull requests #703 and #739 merge commits `e5801b6` and `50a0f31` on `main`.

External behaviour (plan-pr "Plan rules" rule 1): the plan relies on no Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour. It relies on GitHub reaction timestamps only as `scripts/decision-log.py` already does, unchanged.

## Open questions for Hari

None. [decision 7440885261](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/742#issuecomment-7440885261) answered both questions of r2: point 1 (subject 2 covers class H4, "Evidence pack" validity rules and mutation acceptance, applied in change 1) and point 2 (read-back only, no digest).

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope, including when any old text in "Literal changes" does not occur exactly once at its base.
