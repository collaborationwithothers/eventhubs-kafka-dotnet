# route-evidence contract-grade plan

This plan adds a fourth question to every independent plan check: which routes on `main` the plan depends on, and the source lines that show each one accepts the planned change. A route with no such evidence is a blocking finding. One pull request changes docs/agents/factory.md, which owns the plan-check questions, and the `plan-check` skill, which cites them.

Revision: 3
Issue: [#691](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/691)
Base commit: `51af6c28b497a3250365f72c9887fb8380fc3dff` (`main`).
Pull request: one, named route-evidence. No split: the question and the skill steps that apply it are one coherent piece (docs/agents/factory.md "Item lifecycle" step 3 "Split by scope").

## Changes in revision 3

Applies Hari's answers to the three points of [handoff 7436067944](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/691#issuecomment-7436067944), recorded in [decision 7436091204](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/691#issuecomment-7436091204) and [decision 7436093639](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/691#issuecomment-7436093639). The second check, [7436057931](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/691#issuecomment-7436057931), proposed both texts.

1. Block `new-C5`: "and each later step that its goal, requirements or `Deferred work` names," becomes "and each later step that its goal depends on, whether or not its goal, requirements or `Deferred work` names it,". A step the plan depends on is a route even when the plan is silent about it. Section 13 (b) "looser in none" is now true as written.
2. Block `new-C5`: the sentence "A check posted before this question was added keeps counting under the rules above." is added before "Basis:". Section 2's transition paragraph now cites it.
3. Section 10: open question 1 is answered by decision 7436093639, option (a), confirmed by Hari's thumbs-up as `scripts/decision-log.py` reports. Section 10 states `None`.
4. Section 1 lists both decisions.

Changes 1 and 2 change pinned contract text, so this revision gets a fresh check (decision 7436091204, point 3).

## Changes in revision 2

1. Applies blocking finding 2 of [plan check 7435977943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/691#issuecomment-7435977943): new-C5 no longer counts the merge gate as a route. Routes are now the required status checks, the scripts the acceptance commands run, and the later steps the plan names; a review or approval whose outcome is a judgement is not a route. Without this, every plan would carry a blocking deployment assumption for its merge gate. Section 13's answer to (d) is revised to match. This changes pinned contract text, so it needs a new check.
2. Applies the P2 of that check: R1 and R2 compare against the merge base of the head with `origin/main`, as A1 does, so a change to another part of factory.md by #685 does not force a stop.
3. Open question 1 now states that a decision posted on #687 binds this issue only once a decision or approval on #691 links and adopts it (factory.md "Item lifecycle" step 3), as finding 1 of that check notes.
4. Section 1 and S1 no longer pin the issue's `updated_at`, which moves with each new comment; they record the body as read at 2026-12-05T09:40:38Z.

## 1. Goal and authority

Goal: a plan check finds, before approval, a checker, workflow, gate or script on `main` that would reject the planned work. On #651 the first plan check ([7406150015](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406150015)) missed that the mutation checker on `main` could not accept receipts for changed consumer targets. The second check ([7406833029](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406833029), finding 1) found it at `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` lines 2574 to 2578 and 3143 to 3148. That cost one planning round and a cap stop (issue #691 body). Hari relies on the plan check passing and does not read plans (comment [7407648972](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/691#issuecomment-7407648972), relaying his statement recorded on #688), so a gap the check misses reaches implementation unread.

Authority, in creation order:

1. The issue body of #691, author `haripraghash-bot`, `author_association` `MEMBER`, body as read at 2026-12-05T09:40:38Z and unchanged since. The issue's `updated_at` has since moved with each new comment (09:50:22Z when this revision was written, the time of plan check 7435977943); that a comment, not a body edit, moves it is inferred. It states the proposal: the `plan-check` skill adds a required question naming, for each later step the plan depends on, the source lines that show it accepts the planned change, or reports a blocking finding, and the check comment lists each route with its evidence. Paths: `.agents/skills/plan-check/SKILL.md`, possibly docs/agents/factory.md "Item lifecycle" step 1; Hari merges.
2. [Control action 7435836324](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/691#issuecomment-7435836324), which started this planning session at Hari's chat request "start 691 and 696". It is not a decision.
3. [Decision 7436091204](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/691#issuecomment-7436091204), given by Hari in this session's chat: adopts the two `new-C5` texts of handoff 7436067944 points 2 and 3, and orders this revision with one fresh check.
4. [Decision 7436093639](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/691#issuecomment-7436093639), given by Hari in this session's chat, with `Confirmation: thumbs-up required`: option (a), this item is implemented now, ahead of the order of #687 decision 7407184281, for this item only.

`scripts/decision-log.py --issue 691` reports decisions 7436091204 and 7436093639, and the thumbs-up on the second (exit 0). #691 is not a child issue: its body has no `Parent items:` line. [#687](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687) tracks it. [#687 decision 7407184281](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7407184281) opened #691 and states that its timing is not decided and that, until Hari decides, it follows the tracker order after #682 to #686 and #17. Decision 7436093639 on #691 links it and corrects its order for this item: this item is implemented now.

Why the rule lives in docs/agents/factory.md: the plan-check questions (a) to (c) are stated in "Item lifecycle" step 1, and step 3 requires a contract-grade plan to answer them. A question that makes a finding blocking gates work, so AGENTS.md "Skills" requires the skill to cite it by file and section, not restate it. The rule is stated once, in step 1. The skill and step 3 cite it.

## 2. Scope

Files allowed to change:

- `docs/agents/factory.md`: changes C1 to C6 of section 3.
- `.agents/skills/plan-check/SKILL.md`: changes K1 to K4 of section 3.

Paths that must not change: everything else, including `.claude/skills/` (symlinks), `.agents/skills/plan-pr/SKILL.md`, `.claude/agents/plan-checker.md`, `.codex/agents/plan-checker.toml`, docs/agents/antigravity.md, docs/agents/factory-implementation.md, docs/agents/factory-control.md, docs/agents/pull-requests.md, AGENTS.md, CLAUDE.md and `skills-lock.json`.

The three checker bindings stay unchanged because each defers to the skill: `.claude/agents/plan-checker.md` line 8 ("Follow `.agents/skills/plan-check/SKILL.md` exactly"), `.codex/agents/plan-checker.toml` line 11 (same words) and docs/agents/antigravity.md line 31 ("instructed to follow `.agents/skills/plan-check/SKILL.md` exactly"). The `plan-pr` skill stays unchanged because its step 3 already requires that "each plan-check question in step 1 has an answer", with no count (`.agents/skills/plan-pr/SKILL.md` line 20).

Transition: the question applies to checks posted after the pull request merges. New-C5 states that a check posted before keeps counting under the existing rules of step 1. No approved plan is re-checked because of this change.

## 3. External contracts

The pinned text is the contract. Each change replaces the text in its `old-` block with the text in its `new-` block, exactly once, as Markdown. Each `old-` block occurs exactly once in its file at the base commit (checked by script on 2026-12-05). No other edit is made to either file.

### 3.1 `docs/agents/factory.md`

C1, the "Status" paragraph (line 7), appends the amendment record:

```old-C1
Amended in the pull request for issue #707: "Item lifecycle" step 3, stacked handoffs; Hari's merge of that pull request is the approval.
```

```new-C1
Amended in the pull request for issue #707: "Item lifecycle" step 3, stacked handoffs; Hari's merge of that pull request is the approval. Amended in the pull request for issue #691: "Authority reads" and "Item lifecycle" steps 1 and 3, route evidence in the plan check; Hari's merge of that pull request is the approval.
```

C2, "Authority reads", row "Planning (`plan-pr`)" (line 76):

```old-C2
the docs/blueprint.md sections the plan depends on, and on `main` every file the plan will change.
```

```new-C2
the docs/blueprint.md sections the plan depends on, and on `main` every file the plan will change and the source of each route of question (d) in "Item lifecycle" step 1.
```

C3, "Authority reads", row "Plan check (`plan-check`)" (line 77):

```old-C3
every file the plan changes and every source the plan cites. Not the rest of the thread
```

```new-C3
every file the plan changes, every source the plan cites, and on `main` the source of each route of question (d) in "Item lifecycle" step 1. Not the rest of the thread
```

C4, "Item lifecycle" step 1 (line 114):

```old-C4
answers three questions in its comment
```

```new-C4
answers four questions in its comment
```

C5, "Item lifecycle" step 1 (line 114), adds question (d) after the citation that closes question (c):

```old-C5
where neither settles it (#85 decision 2, as amended by [#412 decision 6740819145](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/412#issuecomment-6740819145)).
```

```new-C5
where neither settles it (#85 decision 2, as amended by [#412 decision 6740819145](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/412#issuecomment-6740819145)). Question (d) is: which routes does the plan depend on? A route is a checker, workflow, gate or script on `main`, outside the plan's own changes, that must accept the planned change for the plan's goal to be reached: the required status checks of its pull requests, the scripts its acceptance commands run, and each later step that its goal depends on, whether or not its goal, requirements or `Deferred work` names it, such as a verifier, a mutation checker or a scenario workflow. A review or approval whose outcome is a judgement, such as the cold review, Codex review or Hari's approval, is not a route. For each route, the answer names the file and lines on `main`, at a commit it names, that show the route accepts the planned change, or the plan's requirement and test that change the route so that it does. A route whose source shows that it rejects the planned change, or whose acceptance neither kind of evidence shows, is a blocking finding. Where a route's acceptance depends on deployed or runtime behaviour that its source does not settle, the route is listed as a deployment assumption under step 3 instead. The check names each route it finds, including any that the plan's answer omits; it is not a whole-repository audit ([Outcome responsibility](#outcome-responsibility)). The check comment lists each route with its evidence or its finding. A check posted before this question was added keeps counting under the rules above. Basis: [#691](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/691), from the [#651 plan check 7406833029](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406833029), finding 1.
```

C6, "Item lifecycle" step 3, the contract-grade definition (line 135):

```old-C6
It answers the three plan-check questions in step 1.
```

```new-C6
It answers the four plan-check questions in step 1.
```

### 3.2 `.agents/skills/plan-check/SKILL.md`

K1, step 2 (line 19):

```old-K1
Done when each one is read and each change is checked against the text around it.
```

```new-K1
Read on `main` the source of each route of question (d) in factory.md "Item lifecycle" step 1. Done when each one is read, each change is checked against the text around it, and each route's source is read.
```

K2, step 4 (line 21):

```old-K2
4. Answer the three plan-check questions in factory.md
```

```new-K2
4. Answer the four plan-check questions in factory.md
```

K3, step 6 (line 23):

```old-K3
Post the findings and the three answers as one comment
```

```new-K3
Post the findings and the four answers as one comment
```

K4, step 7 (line 24):

```old-K4
in light of the findings and the three answers.
```

```new-K4
in light of the findings and the four answers.
```

## 4. Requirements

- R1. WHEN the pull request merges, THEN `docs/agents/factory.md` equals its text at the merge base of the head with `origin/main`, with C1 to C6 applied in order, byte for byte.
- R2. WHEN the pull request merges, THEN `.agents/skills/plan-check/SKILL.md` equals its text at the merge base of the head with `origin/main`, with K1 to K4 applied in order, byte for byte.
- R3. WHEN the pull request merges, THEN no file outside section 2's list changes.
- R4. WHEN an `old-` block of section 3 does not occur exactly once in its file on the `main` the implementer builds on, THEN the implementer stops under section 11.
- R5. WHEN a plan check is posted after the merge, THEN factory.md "Item lifecycle" step 1 requires it to answer question (d), and a route without accepting evidence is a blocking finding (text of C5).
- R6. WHEN the repository's text outside `items/` is searched after the merge, THEN no file says "three plan-check questions", "answers three questions" or "three answers".
- R7. WHEN `npm run check:docs` runs on the head, THEN it reports no warning in either changed file.
- R8. WHEN the ASCII scan of section 8 runs on either changed file, THEN it finds no non-ASCII character.

## 5. Invariants and safety rules

- Questions (a) to (c), the deployment-assumption rule, the `apply in revision` and `apply in implementation` rules and every other sentence of step 1 stay byte for byte. No cap, threshold, timeout or approval rule changes.
- The pull request touches Hari-only paths (`/docs/` and `/.*/`, docs/agents/factory-implementation.md "Ruleset", row "Required reviewers", line 48), so Hari merges it. Auto-merge may be enabled only under AGENTS.md GOVERNANCE "Merge rule".
- No AGENTS.md hard safety rule is engaged: no infrastructure, workflow, Azure credential or `results/` change.
- Rule 11 of AGENTS.md "Before opening a pull request": the reads question (d) adds are reads needed to write or independently check a plan, which that rule exempts. The new rows of C2 and C3 make them part of "Authority reads".

## 6. Test map

There is no executable test: both files are prose instructions. No test or script reads the plan-check questions: on the base commit, `git grep -n 'Plan check' -- scripts .claude/hooks .github` returns nothing, and `git grep -l -E 'plan-check|Item lifecycle' -- scripts tests .github package.json .claude/hooks` returns only `scripts/decision-log.py` and `scripts/tests/test_decision_log.py`, which print decision comments and do not parse check comments. The standing fixture rule of "Plan rules" rule 2 does not apply, because the plan adds no code check. Each requirement maps to an acceptance command in section 8:

| Requirement | Check | Input | Literal expected result |
|---|---|---|---|
| R1, R2, R4 | A1 | base and head files, section 3 of this plan at the approved commit | `C1 ok` to `C6 ok`, `K1 ok` to `K4 ok`, `R1 ok`, `R2 ok` |
| R3 | A2 | `git diff --name-only` against the merge base | exactly `.agents/skills/plan-check/SKILL.md` and `docs/agents/factory.md`, sorted |
| R5 | A1 | as above | covered by `C5 ok` and `R1 ok` |
| R6 | A3 | repository outside `items/` | no output, exit 1 |
| R7 | A4 | `npm run check:docs` | no warning line naming either changed path |
| R8 | A5 | both changed files | no output, exit 1 |

## 7. Deployment assumptions

None. The change runs nowhere; it instructs future planning and check sessions.

## 8. Acceptance commands

`$PLAN` is the plan commit SHA that Hari's approval names. `$BASE` is `git merge-base origin/main HEAD`.

- A1, run from the repository root:

  ```sh
  python3 - "$PLAN" "$BASE" <<'EOF'
  import re, subprocess, sys
  plan_sha, base = sys.argv[1], sys.argv[2]
  show = lambda ref: subprocess.run(['git', 'show', ref], check=True, capture_output=True, text=True).stdout
  plan = show(f'{plan_sha}:items/691/plan-route-evidence.md')
  blocks = dict(re.findall(r'^```((?:old|new)-[CK]\d)\n(.*?)\n```$', plan, re.M | re.S))
  for path, ids, req in (('docs/agents/factory.md', ['C1', 'C2', 'C3', 'C4', 'C5', 'C6'], 'R1'),
                         ('.agents/skills/plan-check/SKILL.md', ['K1', 'K2', 'K3', 'K4'], 'R2')):
      text = show(f'{base}:{path}')
      for i in ids:
          old, new = blocks['old-' + i], blocks['new-' + i]
          assert text.count(old) == 1, i + ' fail'
          text = text.replace(old, new)
          print(i, 'ok')
      assert open(path).read() == text, req + ' fail'
      print(req, 'ok')
  EOF
  ```

  Evidence: prints `C1 ok` to `C6 ok`, `R1 ok`, `K1 ok` to `K4 ok`, `R2 ok`, exit 0.
- A2: `git diff --name-only --merge-base origin/main HEAD | sort`. Evidence: exactly `.agents/skills/plan-check/SKILL.md` and `docs/agents/factory.md`.
- A3: `git grep -n -E 'three plan-check questions|answers three questions|three answers' -- ':!items'`. Evidence: no output (exit 1).
- A4: `npm ci --ignore-scripts && npm run check:docs`. Evidence: exit 0 and no warning naming either changed path; dispositions follow docs/agents/pull-requests.md rule 8.
- A5: `grep -nP '[^\x00-\x7F]' docs/agents/factory.md .agents/skills/plan-check/SKILL.md`. Evidence: no output (exit 1).

The cold review of docs/agents/pull-requests.md rule 8 and the hosted checks run as that file's "Verification gates" sets. Step 1 focused tests do not apply, because no path that step lists changes.

## 9. Sources

- S1: Issue #691 body as read at 2026-12-05T09:40:38Z, and comment [7407648972](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/691#issuecomment-7407648972).
- S2: [#651 plan check 7406833029](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406833029), finding 1, read 2026-12-05.
- S3: docs/agents/factory.md at the base commit: line 7 ("Status"), lines 76 and 77 ("Authority reads"), line 114 ("Item lifecycle" step 1), line 135 (step 3, contract-grade definition), line 43 (heading "Outcome responsibility").
- S4: `.agents/skills/plan-check/SKILL.md` lines 19 to 24 at the base commit.
- S5: AGENTS.md "Skills" ("A repository-owned skill, and any prompt that starts a session, cites a rule by file and section and never paraphrases a rule that stops, caps or gates work"), at the base commit.
- S6: docs/agents/factory-implementation.md "Ruleset", rows "Required reviewers" (line 48) and "Required status checks" (line 51), at the base commit.
- S7: `.github/workflows/dotnet-verification.yml` lines 3 to 9 (triggers), 121 (job `.NET verification`) and 168 (job `Lifecycle verification`), and `.github/workflows/docs-advisory.yml` lines 3 to 5 and 21 to 23, at the base commit.
- S8: [#687 decision 7407184281](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7407184281) (timing of #691) and [#687 decision 7407145612](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7407145612) (overlap note), read 2026-12-05.

Plan rule 1 (external behaviour) does not apply: the plan relies on no Kafka, librdkafka, Confluent.Kafka or Event Hubs behaviour.

## 10. Open questions for Hari

None. Open question 1 of revisions 1 and 2, the timing of this item, is answered by [decision 7436093639](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/691#issuecomment-7436093639), option (a) (section 1, item 4).

## 11. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract (section 3), a requirement (section 4) or the scope (section 2), or when R4 applies. Overlap: #685 proposes moving basis and amendment history out of docs/agents/factory.md (#687 decision 7407145612 notes the same kind of overlap for #689). If #685 merges first and an `old-` block no longer matches, R4 applies.

## 12. Size estimate

Estimate, by the planning session on 2026-12-05, from the pinned text applied by script to the base files: 2 files, 9 changed lines (5 in factory.md, because C4 and C5 edit the same line, and 4 in the skill), no added or deleted lines, because each change edits a line in place. Basis: section 3. Size is reported, not enforced.

## 13. Plan-check questions (docs/agents/factory.md "Item lifecycle" step 1)

- (a) Steps whose effort scales with a number unknown at planning time: none in this pull request. The pinned text and five acceptance commands are fixed. After merge, each future check reads a number of route sources known only when it runs; those are reads needed to check a plan, exempt under AGENTS.md "Before opening a pull request" rule 11, and the question bounds them to the plan's own routes ("not a whole-repository audit").
- (b) Where this plan is stricter than its parent: there is no parent plan. Against the issue body, the plan is stricter in one place: C2 also names route sources in the planning reads, so the planner can answer (d) in the plan, as step 3 requires for every plan-check question. It is looser in none. The issue's "possibly docs/agents/factory.md" is resolved to "yes", for the reason in section 1.
- (c) Tests or checks that depend on code, data or behaviour neither on `main` nor in the pull request: none. A1 reads this plan file at the approved commit, which is on the plan branch, not `main`; it reads it as data, and its content is the approved contract.

Question (d) applied to this plan, as the new rule would require (evidence at the base commit):

- Required status checks `.NET verification` and `Lifecycle verification` (S6 line 51): both jobs are in `.github/workflows/dotnet-verification.yml` (lines 121 and 168), which triggers on every `pull_request` and on `merge_group` with no path filter (lines 3 to 9), so both report on a documentation-only pull request. The pull request changes no file they build or test.
- `docs-advisory` (`.github/workflows/docs-advisory.yml` lines 3 to 5, 21 to 23) runs `npm run test:docs` and `npm run check:docs`; it is advisory. The one new link target, `#outcome-responsibility`, is the heading at docs/agents/factory.md line 43 and is already linked at line 13.
- Not routes under new-C5: the cold review, Codex review and security review, and Hari's approval under the required reviewers rule (S6 line 48). Their outcomes are judgements, so no source can show they accept the change.
- Acceptance-command scripts: A1 and A3 to A5 use `git`, `grep` and Python from the standard library; A4 runs `scripts/check-docs.mjs` through `package.json` line 7, the same check `docs-advisory` runs.
- Later steps: the three checker bindings follow the skill (section 2), so they apply the new question without change. No script parses check comments (section 6).
