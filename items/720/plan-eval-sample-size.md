# eval-sample-size contract-grade plan

This plan adds one plan rule: a plan for a model evaluation states, before any spend, how many cases it needs to separate the models at its bar, what that count costs, and that the evaluation is not run if the count is unaffordable. The plan check then recomputes that count. One pull request changes two repository-owned skill files and nothing else.

Revision: 2
Issue: [#720](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/720)
Base commit: `78331c632831c50b7c81aadfe7529499f8082367` (`main`). Revision 1 was written against `f055865cd10b2e1318d5679af2690188e37aba34`; between the two, only `.github/workflows/verifier-c5-sizing.yml`, its copy under `docs/operations/workflows/` and `docs/operations/verifier-c5-sizing.md` changed, none of them a file this plan changes or cites.
Pull request: one, named eval-sample-size. No split: the rule and its check are one coherent piece (docs/agents/factory.md "Item lifecycle" step 3 "Split by scope").

## Changes in revision 2

1. Applies [decision 7425061831](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/720#issuecomment-7425061831) (thumbs-up confirmed by `scripts/decision-log.py`): question 1 option (a), questions 2 and 3 adopted. Section 3 is unchanged, because the pinned text already carried the adopted answers. Section 10 now states `None`, and each answer is recorded in section 1 with the decision.
2. Applies the three non-blocking P2s of [plan check 7424319022](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/720#issuecomment-7424319022): R4 cites section 11, the stop rule; section 6 lists `items/461/plan-apply-in-revision.md` as a further search match; section 1 records the #687 measurement step and why it is not authority here.
3. Base commit moved to the current `main`; the insertion points in both skill files are unchanged.
4. The issue body was corrected at 2026-12-04T21:43:51Z to give 36 cases for Clopper-Pearson; the note under section 10 now says so.

## 1. Goal and authority

Goal: no future model evaluation spends on a case count that cannot separate the models at its bar. The routing evaluation of [#697](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697) ran 4 to 12 cases per task and could not separate the models (issue #720 body, "Why").

Authority, in creation order:

1. The issue body of #720, author `haripraghash-bot`, `author_association` `MEMBER`, `updated_at` 2026-12-04T21:43:51Z (its arithmetic note corrected; scope unchanged). It quotes Hari's decision and sets scope.
2. [Decision 7424072352](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7424072352) on #697, item 2, which the issue body links and quotes verbatim: "New 687 item, a rule for any future model evaluation: before spending, the plan states the number of cases needed to separate the models at its bar (for example, about 35 all-pass cases for a 90% lower bound at 95% confidence), and the evaluation is not run if that count is unaffordable." The comment carries `Confirmation: thumbs-up required`; this plan relies only on its item 2, which the issue body adopts.
3. `ready-for-agent`, applied by `haripraghash` at 2026-12-04T21:01:21Z, with no tool-naming comment, so Claude Code implements (AGENTS.md "Implementer and reviewer").
4. [Control action 7424144678](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/720#issuecomment-7424144678), which started the revision 1 planning session. It is not a decision.
5. [decision 7425061831](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/720#issuecomment-7425061831), Hari's answers to the open questions of revision 1, given in the #687 control session chat and recorded with `Confirmation: thumbs-up required`; `scripts/decision-log.py --issue 720` reports the thumbs-up from `haripraghash`. Question 1: option (a), the 3.2 clause as written, inside the plan-check skill. Question 2: a spend cap set by the plan's authorities binds; otherwise Hari's approval of the plan, with its stated count and cost, is the judgement of affordability. Question 3: repeated runs of one case are not extra cases.

`scripts/decision-log.py --issue 720` printed only [decision 7425061831](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/720#issuecomment-7425061831) (exit 0). #720 is not a child issue: its body has no `Parent items:` line. [#687](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687) tracks it; its "Delivery" section asks that each item land in its own pull request and that Hari merge each one, which this plan keeps. The same section also says the next real item is measured with the #682 collector before the next item starts; no decision on #720 adopts that step, so it is not authority for this plan, and it binds the order of work, not this pull request's content.

## 2. Scope

Files allowed to change:

- `.agents/skills/plan-pr/SKILL.md`: add rule 6 under "Plan rules".
- `.agents/skills/plan-check/SKILL.md`: extend step 3.

Paths that must not change: everything else, including `.claude/skills/` (symlinks to the two folders above), AGENTS.md, CLAUDE.md, docs/agents/, `skills-lock.json`, `items/697/`, and every comment on #697.

Where the rule lives, and why: model evaluations are planned as contract-grade plans by the `plan-pr` skill, as the #697 routing evaluation was (its plan file `items/697/plan-routing-eval.md` on branch `claude/697-plan`, head `b2cef8aef7dc51ed815e03662ed91f03b614654b`). The `plan-pr` skill's "Plan rules" section owns the rules a contract-grade plan must meet, and the `plan-check` skill step 3 already makes "an applicable rule that is missing or not met" a blocking finding (`.agents/skills/plan-check/SKILL.md` line 20). Rule 6 is stated once, in `plan-pr`; `plan-check` cites it by number and name. An item plan written as an issue comment under factory.md "Item lifecycle" step 1 does not pass through `plan-pr`; the `plan-check` change makes the check apply rule 6 to such a plan too, so the rule is enforced wherever a model evaluation is checked.

Not in scope (issue body): re-running #697 or changing its report.

## 3. External contracts

The pinned text below is the contract. The implementer inserts it exactly, as Markdown, with no other edit to either file.

### 3.1 `.agents/skills/plan-pr/SKILL.md`

Insert after line 60 (rule 5, "**Base commit.** ..."), as the last item of the numbered list under "Plan rules":

```markdown
6. **Model evaluation sample size.** A model evaluation is work that runs AI models on a set of graded cases to compare them or to decide which model a role uses. A plan for one states, before it authorizes any spend on the evaluation:
   - (a) the bar: the pass rate each model is judged against, and how one case is graded pass or fail;
   - (b) what result separates the models at that bar, and the interval method and confidence level used, citing a source for the method's formula;
   - (c) the number of cases needed to separate the models at that bar: the smallest count of distinct cases at which the outcome the plan assumes meets (b), with that assumed outcome, the formula, and its value at that count and at one case fewer, computed by script under docs/agents/pull-requests.md rule 4. Repeated runs of one case do not count as extra cases;
   - (d) the estimated cost of running that count on every model compared, labelled an estimate with its basis and date under AGENTS.md hard safety rule 11;
   - (e) the line `The evaluation is not run if that count is unaffordable.`

   The plan proposes no run when fewer distinct cases exist than (c) needs, or when (d) exceeds a spend cap that the plan's authorities set; it states the shortfall and lists the choice under "Open questions for Hari". Otherwise Hari's approval of the plan, which states the count and its cost, is the judgement that the count is affordable. Hari's example: "about 35 all-pass cases for a 90% lower bound at 95% confidence" ([#697 decision 7424072352](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7424072352) item 2). Basis: [#720](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/720).
```

### 3.2 `.agents/skills/plan-check/SKILL.md`

In step 3 (line 20), replace this sentence:

```markdown
For a contract-grade plan, check also that each rule under the plan-pr skill's "Plan rules" is met where the plan has the case it names.
```

with:

```markdown
For a contract-grade plan, check also that each rule under the plan-pr skill's "Plan rules" is met where the plan has the case it names. For a plan of a model evaluation, an item plan included, check that skill's rule 6 ("Model evaluation sample size"), and recompute its case count and cost estimate with a script from the inputs the plan states, under docs/agents/pull-requests.md rule 4; such a script reads no repository code and is not a run of code under factory.md "Item lifecycle" step 1. A count or estimate that differs from your recomputation is a blocking finding.
```

The rest of step 3 is unchanged.

## 4. Requirements

- R1. WHEN the pull request merges, THEN `.agents/skills/plan-pr/SKILL.md` contains the text of 3.1 byte for byte, as item 6 of the "Plan rules" list, after rule 5.
- R2. WHEN the pull request merges, THEN `.agents/skills/plan-check/SKILL.md` step 3 contains the replacement of 3.2 byte for byte, and the old sentence appears once, only as the first sentence of that replacement.
- R3. WHEN the pull request merges, THEN no file outside section 2's list changes.
- R4. WHEN either file's surrounding text on `main` no longer matches the base commit at the insertion points, THEN the implementer stops under section 11.
- R5. WHEN `npm run check:docs` runs on the head, THEN it reports no warning in either changed file.
- R6. WHEN the ASCII scan of section 8 runs on either changed file, THEN it finds no non-ASCII character.

## 5. Invariants and safety rules

- Rules 1 to 5 of "Plan rules", and every other line of both skill files, stay byte for byte.
- The pull request touches Hari-only paths (`/.*/` covers `.agents`; docs/agents/factory-implementation.md "Ruleset", row "Required reviewers"), so Hari merges it. Auto-merge may be enabled only under AGENTS.md GOVERNANCE "Merge rule".
- No AGENTS.md hard safety rule is engaged: no infrastructure, workflow, Azure credential or `results/` change.

## 6. Test map

There is no executable test: both files are prose instructions, and no test in the repository reads them (searched on the base commit for `plan-pr/SKILL` and `Plan rules`; the two skill files themselves match, and so does `items/461/plan-apply-in-revision.md` at lines 37, 41 and 191, which is a plan, not a test). The standing fixture rule of "Plan rules" rule 2 does not apply, because the plan adds no code check. Each requirement maps to an acceptance command in section 8:

| Requirement | Check | Input | Literal expected result |
|---|---|---|---|
| R1 | A1 | head file and the 3.1 block | `R1 ok` |
| R2 | A2 | head file and the 3.2 block | `R2 ok` |
| R3 | A3 | `git diff --name-only` against the merge base | exactly the two paths of section 2, sorted |
| R5 | A4 | `npm run check:docs` | no warning line naming either changed path |
| R6 | A5 | both changed files | no output, exit 0 |

## 7. Deployment assumptions

None. The change runs nowhere; it instructs future planning and check sessions.

## 8. Acceptance commands

The implementer writes the 3.1 block to `$SCRATCH/r1.txt` and the 3.2 replacement to `$SCRATCH/r2.txt`, each exactly as in this file between the fences, with a trailing newline, where `$SCRATCH` is a directory outside the repository.

- A1: `python3 -c "import sys; t=open('.agents/skills/plan-pr/SKILL.md').read(); b=open(sys.argv[1]).read(); r5=t.index('5. **Base commit.**'); i=t.index(b); assert t.count(b)==1 and i>r5 and t[r5:i].count(chr(10))==1, 'R1 fail'; print('R1 ok')" $SCRATCH/r1.txt`. Evidence: prints `R1 ok`.
- A2: `python3 -c "import sys; t=open('.agents/skills/plan-check/SKILL.md').read(); b=open(sys.argv[1]).read().strip(); old='For a contract-grade plan, check also that each rule under the plan-pr skill' + chr(39) + 's \"Plan rules\" is met where the plan has the case it names.'; step3=[l for l in t.splitlines() if l.startswith('3. ')][0]; assert b in step3 and t.count(old)==1, 'R2 fail'; print('R2 ok')" $SCRATCH/r2.txt`. Evidence: prints `R2 ok`.
- A3: `git diff --name-only --merge-base origin/main HEAD | sort`. Evidence: exactly `.agents/skills/plan-check/SKILL.md` and `.agents/skills/plan-pr/SKILL.md`.
- A4: `npm ci --ignore-scripts && npm run check:docs`. Evidence: exit 0 and no warning naming either changed path; dispositions follow docs/agents/pull-requests.md rule 8.
- A5: `grep -nP '[^\x00-\x7F]' .agents/skills/plan-pr/SKILL.md .agents/skills/plan-check/SKILL.md`. Evidence: no output (grep exit 1).

The cold review of docs/agents/pull-requests.md rule 8 and the hosted checks run as that file's "Verification gates" sets; step 1 focused tests do not apply, because no listed path changes.

## 9. Sources

- S1: Issue #720 body, `updated_at` 2026-12-04T21:43:51Z.
- S2: [#697 decision 7424072352](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7424072352), item 2.
- S3: `.agents/skills/plan-pr/SKILL.md` lines 48 to 60, and `.agents/skills/plan-check/SKILL.md` line 20, at the base commit.
- S4: docs/agents/factory.md "Item lifecycle" step 1 ("A plan check is read-only: it builds, runs and tests no code") and step 3, at the base commit.
- S5: docs/agents/pull-requests.md rule 4 ("Compute counts, totals, cross-references and time differences with a script, never by hand"), at the base commit.
- S6: docs/agents/factory-implementation.md "Ruleset", row "Required reviewers", at the base commit.
- S7: [#720 decision 7425061831](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/720#issuecomment-7425061831), points 1 to 3.

Plan rule 1 (external behaviour) does not apply: the plan relies on no Kafka, librdkafka, Confluent.Kafka or Event Hubs behaviour. The pinned text states no statistical formula; it quotes Hari's example verbatim and requires each future plan to cite the source of its own formula.

## 10. Open questions for Hari

None. The three questions of revision 1 are answered by [decision 7425061831](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/720#issuecomment-7425061831) (section 1, item 5).

Note, not a question: the #720 issue body first stated that the exact Clopper-Pearson bound 0.025^(1/n) "also reaches 0.9 at n = 35". A script on 2026-12-04 gives 0.025^(1/35) = 0.89997, below 0.9, and 0.025^(1/36) = 0.90261; the Wilson all-pass figure n / (n + 1.96^2) gives 0.8985 at 34 and 0.9011 at 35. So under that method the count is 36, not 35. The issue body was corrected at 2026-12-04T21:43:51Z, and [decision 7425061831](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/720#issuecomment-7425061831) carries the correction. The pinned text does not repeat either computation; it quotes Hari's "about 35".

## 11. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract (section 3), a requirement (section 4) or the scope (section 2), or when the text at either insertion point on `main` differs from the base commit.

## 12. Size estimate

Estimate, by the planning session on 2026-12-04, from the pinned text: 2 files, about 10 added lines and 1 changed line. Basis: section 3. Size is reported, not enforced.

## 13. Plan-check questions (docs/agents/factory.md "Item lifecycle" step 1)

- (a) Steps whose effort scales with a number unknown at planning time: none. The pinned text and the five acceptance commands are fixed; the documentation check scans a fixed file set.
- (b) Where the plan is stricter than its parent plan: #720 has no parent plan. Against its issue body, the plan is stricter in two places: it applies rule 6 to item plans at check time, and it requires the check to recompute the cost estimate as well as the count. Reason: the issue scopes the rule to "where plans for model evaluations are written and checked", and an unchecked cost makes the affordability line in (e) unverifiable. Both are open to Hari through his approval; [decision 7425061831](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/720#issuecomment-7425061831) answered the questions that touched them without changing either.
- (c) Tests or checks that depend on code, data or behaviour neither on `main` nor in the pull request: none. The acceptance commands read only the head files and the locked documentation-check dependencies.
