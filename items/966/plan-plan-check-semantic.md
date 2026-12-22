Revision: 2

# plan-check-semantic: plan checks catch broadened authority and rules moved out of startup files

This plan covers one pull request, `plan-check-semantic`. It widens plan-check question (b) so a check also reports where a plan goes beyond its authority, including a paraphrase that drops a qualifier. It adds question (f), which makes a check test each rule a plan moves out of a file a session reads at startup: can the rule still be obeyed, and what does the move cost the roles that need it. The six startup read budgets that these two files feed are raised in the same pull request, because `.NET verification` fails otherwise.

## 1. Goal and authority

Goal. Make the independent plan check of docs/agents/factory-planning.md step 1 catch the two defects that the first check of #826 `claude-md-slim` revision `r2` missed and the second check found ([#826 plan check 7926688033](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7926688033), blocking findings 1 and 2).

Authority, in creation order (docs/agents/factory.md "Item lifecycle" step 3):
- The issue body of #966 (author `haripraghash-bot`, `MEMBER`, `updated_at` 2026-12-22T06:07:45Z). It proposes change 1 (widen question (b)) and change 2 (a rule-operability check for relocated rules), at `docs/agents/factory-planning.md:7` and `.agents/skills/plan-check/SKILL.md:19-21`.
- `ready-for-agent` applied by `haripraghash` at 2026-12-22T06:06:25Z (event 40220928348), with no `unlabeled` event; tool named by `haripraghash` in [comment 7939241054](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/966#issuecomment-7939241054) (`tool: claude code`).
- No `## Decision` or `## Approval` comment exists on #966 (`python3 scripts/decision-log.py --issue 966`, exit 0, "No decision or approval comments", run 2026-12-22).
- [Control action 7939274408](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/966#issuecomment-7939274408) started this planning session. It is evidence, not authority, and records no engineering choice.

Approval route. This plan is reserved to Hari under docs/agents/factory-control.md "Plan approval" reserved item 2: every file in section 2 is under `/docs/` or `/.agents/`, protected paths that the control action above matched to row H2 of the class table in docs/agents/factory-merge-autonomy.md "Merge autonomy". The pull request is a Hari-only merge (AGENTS.md GOVERNANCE "Merge rule"). Open question Q1 also needs Hari.

Where the rule text goes. The issue names both `docs/agents/factory-planning.md:7` and `.agents/skills/plan-check/SKILL.md:19-21`. docs/agents/factory-planning.md "Contract-grade plans and plan-check subagents" requires a changed rule to be stated once, in the file that owns it, with other files citing it, and AGENTS.md "Skills" bars repo-owned skills from paraphrasing a gate rule. Questions (a) to (e) are owned by factory-planning.md step 1. So both changes are stated there (C1 to C3), and the skill gains only the reads that question (f) needs (C4). Step 4 of the skill already answers every question of step 1 without naming a count (`.agents/skills/plan-check/SKILL.md:21`), so it needs no change.

Cost, stated so Hari can weigh it. factory-planning.md is a startup read of the planning and plan-check roles in all three tools, so this pull request adds 2,760 bytes (option A of Q1) or 2,629 bytes (option B) to each of those six cells, and 220 more bytes to the three plan-check cells (section 3, C5; measured by `scripts/startup-bytes.py measure` on a scratch commit, 2026-12-22). Putting question (f) in an on-demand file instead would save most of that, but the issue names factory-planning.md, and this plan follows it.

## 1a. Plan template

```
Item: #966, governance change to the plan check (no scenario)
Hypothesis: none (no scenario)
Decision rules: none
Configurations: none
Fault injected: none
Measures: none
Repeats: none
Repeat timeline: not applicable (no scenario configuration, load or member window changes)
Harness changes needed: none
Enforced checks: none in code. Rule text: plan-check question (b) as widened by C2, and question (f) as added by C3.
Expected outcome file: none
```

## 2. Scope

Files allowed to change (exactly these three):
- `docs/agents/factory-planning.md`: line 7 only (the step 1 paragraph), by C1, C2 and C3.
- `.agents/skills/plan-check/SKILL.md`: step 2 only, by C4.
- `docs/engineering/startup-budgets.md`: the six `budget` values of C5, nothing else.

Paths that must not change: everything else, in particular `.agents/skills/plan-pr/SKILL.md`, `.claude/agents/plan-checker.md`, `.codex/agents/plan-checker.toml`, `docs/agents/antigravity.md`, `docs/agents/factory.md`, `scripts/`, `.github/`, AGENTS.md and CLAUDE.md, and every `reads` list and `basis` string in `docs/engineering/startup-budgets.md`.

Size estimate (an estimate, 2026-12-22, from the scratch application in section 6): 3 files; 8 changed lines (1 in factory-planning.md, 1 in the skill, 6 budget lines); about 2,980 bytes added. Size is reported, not enforced.

## 3. External contracts

Each OLD string occurs exactly once on `main` at the base commit (checked by script, 2026-12-22). The implementer replaces each OLD with its NEW byte for byte. All text is ASCII (checked by script).

### C1. Question count (factory-planning.md line 7)

OLD:
```
questions (a) to (e) in its comment
```
NEW:
```
questions (a) to (f) in its comment
```

### C2. Question (b) (factory-planning.md line 7)

OLD:
```
(b) where the plan is stricter than its parent plan, and why;
```
NEW, option A (recommended under Q1):
```
(b) where the plan is stricter or broader than its parent plan or than its authority under [factory.md "Item lifecycle"](factory.md#item-lifecycle) step 3, and why, including where the plan restates that authority in words that drop a qualifier or condition the authority states; a broadening that this authority does not adopt, and that no route of question (d) and no prerequisite under [Outcome responsibility](factory.md#outcome-responsibility) requires, is a blocking finding ([#966](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/966) proposed change 1);
```
NEW, option B (the issue's words "an unapproved broadening is a blocking finding", with no exception):
```
(b) where the plan is stricter or broader than its parent plan or than its authority under [factory.md "Item lifecycle"](factory.md#item-lifecycle) step 3, and why, including where the plan restates that authority in words that drop a qualifier or condition the authority states; a broadening that this authority does not adopt is a blocking finding ([#966](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/966) proposed change 1);
```
The implementer applies the option that Hari's `## Approval` names. An approval that names neither is a stop (section 14).

### C3. Question (f) (factory-planning.md line 7, inserted after the basis sentence of question (e) and before "A plan check reads every file the plan changes")

OLD:
```
point 1. A plan check reads every file the plan changes
```
NEW:
```
point 1. Question (f) is: which rule text does the plan move out of a file that a session reads at startup? Take each cell of the `json` block in docs/engineering/startup-budgets.md, read on `main` at the plan's base commit and not as the plan changes it. Rule text moves for a cell when the plan deletes it from a file that the cell lists under `reads` and, after the plan, the rule is stated, in the same or other words, or pointed to, only in files that the cell does not list at the base commit. For each moved rule, the answer states two things. First, whether a session can still obey the rule when it learns the rule only by reading the new file, at the point its role reads that file. A rule that a session must apply before or while it reads that file, such as a rule on which tool call comes first, is a blocking finding, because that read breaks it. Second, which of the cells the rule moves out of belong to a role that needs the rule, each named by role and tool with the reason, judged from the role's skill and the files its cell lists at the base commit. For each such cell whose `reads` the plan does not extend with a file that states the rule, the answer gives, computed by script, the cell's bytes at the base commit, its bytes after the plan, those bytes plus the whole new file after the plan, and the number of reads the move adds. It states each added read and each net increase over the base commit, which `scripts/startup-bytes.py` does not count. The script takes whole-file sizes, as that block counts them, from the files at the base commit and from the text or sizes the plan pins; where those do not settle a value, the answer says so and names the missing input. Reading file sizes with git and summing them by a script that reads no repository code is a read, not a run of code. A plan that moves no rule text answers `none`. A check posted before question (f) was added, or before question (b) was widened, keeps counting under the rules above. Basis: [#966](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/966) proposed change 2, from [#826 plan check 7926688033](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7926688033) findings 1 and 2. A plan check reads every file the plan changes
```

### C4. Plan-check skill step 2 (`.agents/skills/plan-check/SKILL.md` line 19)

OLD:
```
Read on `main` the source of each route of question (d) in factory-planning.md step 1. Done when
```
NEW:
```
Read on `main` the source of each route of question (d) in factory-planning.md step 1. For each rule that question (f) in factory-planning.md step 1 finds moved, also read, on `main` at the plan's base commit, docs/engineering/startup-budgets.md and the skill of each role whose cell the rule moves out of. Done when
```

### C5. Startup budgets (`docs/engineering/startup-budgets.md`)

Only the `budget` value of each cell below changes. The literal values are the output of `python3 -I scripts/startup-bytes.py measure --rev HEAD` on a scratch commit that applied C1 to C4 to base `e4be250988e60da288126555f4ea6423b6d3fadc` (2026-12-22):

| Cell | Base | Option A | Option B |
|---|---|---|---|
| planning, claude-code | 95556 | 98316 | 98185 |
| planning, codex | 86800 | 89560 | 89429 |
| planning, antigravity | 92429 | 95189 | 95058 |
| plan-check, claude-code | 85010 | 87990 | 87859 |
| plan-check, codex | 85162 | 88142 | 88011 |
| plan-check, antigravity | 83963 | 86943 | 86812 |

The other nine cells keep their budgets: none of them lists `docs/agents/factory-planning.md` or `.agents/skills/plan-check/SKILL.md` under `reads` (`docs/engineering/startup-budgets.md` lines 7 to 537 at the base commit).

## 4. Requirements

- R1. WHEN the pull request merges THEN docs/agents/factory-planning.md line 7 contains NEW of C1, C2 (the approved option) and C3 once each, and OLD of C1 and C2 not at all.
- R2. WHEN the pull request merges THEN `.agents/skills/plan-check/SKILL.md` contains NEW of C4 once and the rest of the file is unchanged.
- R3. WHEN the pull request merges THEN the six budgets of C5 equal the column of the approved option, and `python3 -I scripts/startup-bytes.py check --rev HEAD` prints `startup-bytes: PASS 15 cells`.
- R4. WHEN `measure` reports a value other than the C5 column for the approved option THEN the implementer does not edit the budget to match; it stops (section 14), because the difference means C1 to C4 were not applied byte for byte.
- R5. WHEN the diff against the merge base is listed THEN it names exactly the three files of section 2.

## 5. Invariants and safety rules

- No `reads` entry, `basis` string, role, tool or skill path in `docs/engineering/startup-budgets.md` changes.
- No other plan-check question, check-comment rule or marker (`Blocking findings:`, `Non-blocking plan findings:`, `apply in implementation`, `apply in revision`) changes.
- The read-only rule of a plan check keeps its scope: C3 adds one read-like action (file sizes by git, summed by a script that reads no repository code), the same kind that the plan-check skill step 3 already allows for model-evaluation counts.
- ASCII punctuation only (AGENTS.md "Writing standards").
- Standing fixture rule (plan-pr "Plan rules" rule 2). When an existing test's fixture is rejected by a new check, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it; the cold review and Codex review check each listed change. Basis: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2. No existing test reads the text C1 to C4 change: `scripts/tests/test_review_reading.py` builds its own synthetic `docs/agents/factory-planning.md` content (lines 71, 344 and 392 at the base commit), and `scripts/tests/test_startup_bytes.py` builds its fixtures in a temporary directory (line 106 at the base commit).

## 6. Test map

All literal values below were produced on 2026-12-22 by applying C1 to C4 (each option) to a scratch worktree of the base commit outside the repository and committing it there.

- T1 (R1, R2). For each NEW of C1, the approved C2 option, C3 and C4: a script counts its occurrences in the file at HEAD. Expected: `1` each. For OLD of C1 and C2: expected `0`. OLD of C3 and C4 are prefixes kept inside their NEW, so they are not counted.
- T2 (R3, R4). `python3 -I scripts/startup-bytes.py measure --rev HEAD`. Expected: the six rows of C5 equal the approved option's column, and the other nine rows equal the base values (planning, plan-check rows aside: implementation 105086, 96330, 101959; cold-review 50791, 49985, 49985; control-session 87933, 79177, 84806).
- T3 (R3). `python3 -I scripts/startup-bytes.py check --rev HEAD`. Expected: `startup-bytes: PASS 15 cells`, exit 0.
- T4 (R5). `git diff --name-only $(git merge-base origin/main HEAD) HEAD`. Expected exactly: `.agents/skills/plan-check/SKILL.md`, `docs/agents/factory-planning.md`, `docs/engineering/startup-budgets.md`.
- T5 (section 5). A script that reports any byte above 127 in the three files' added lines. Expected: none.
- T6 (section 5). `npm run check:docs`. Expected: `no issues found` for each of the three files (the scratch run printed exactly this for both options).
- T7 (section 5). `python3 -I -m unittest discover -s scripts/tests -p test_startup_bytes.py` and `-p test_review_reading.py`. Expected: pass, unchanged.

## 7. Deployment assumptions

None. The change is rule text and three budget numbers; nothing runs in a deployed container, image or runtime.

## 8. Acceptance commands

- A1. T1. Evidence: the counts.
- A2. T2 and T3. Evidence: the `measure` table and `startup-bytes: PASS 15 cells`.
- A3. T4. Evidence: the three paths.
- A4. T5 and T6. Evidence: no non-ASCII byte; `no issues found` for the three files.
- A5. T7. Evidence: both test modules pass.
- A6. Hosted `.NET verification` on the pull request head. Evidence: success. Its job `dotnet-verification` runs `python3 -I scripts/startup-bytes.py check --rev HEAD` with no docs-only condition (`.github/workflows/dotnet-verification.yml` lines 332 to 333 at the base commit).

## 9. Sources

No Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour is relied on, so plan rule 1 has nothing to verify and no documentation tool was used. Repository sources, at base `e4be250988e60da288126555f4ea6423b6d3fadc`:
- `docs/agents/factory-planning.md` line 7 (questions (a) to (e), the read-only rule, check-comment rules) and "Contract-grade plans and plan-check subagents" (state a rule once).
- `.agents/skills/plan-check/SKILL.md` lines 19 to 21 (steps 2 to 4).
- `docs/engineering/startup-budgets.md` lines 1 to 537 (cells, reads, budgets).
- `scripts/startup-bytes.py` lines 1 to 20 (contract) and 295 to 333 (read-sentence check: only the first body line of a skill is scanned, and only for AGENTS.md, CLAUDE.md or `docs/agents/*.md`; C4 is on line 19 and names `docs/engineering/startup-budgets.md`, so it adds no undeclared read).
- `.github/workflows/dotnet-verification.yml` lines 15 to 34 (scope gate) and 234 to 345 (job `dotnet-verification`, startup check at 332 to 333).
- docs/agents/factory-implementation.md line 36 (required status checks: `.NET verification`, `Lifecycle verification`, `Codex review gate`).
- docs/agents/factory-control.md "Plan approval" (reserved item 2).
- AGENTS.md "Skills" (repo-owned skills cite, never paraphrase, a gate rule).
- #826 evidence, read through the GitHub REST API on 2026-12-22: [plan check 7926688033](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7926688033) blocking findings 1 (moved `## Task tracking` cannot be obeyed once read on demand) and 2 (paraphrase of decision 7612631237 point 6 drops "only some roles need"; 9,855 bytes against 8,756 plus one request), and [decision 7612631237](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7612631237) points 6 and 8.

## 10. Plan-check answers

(a) Effort that scales with a number unknown at planning time: none. The pull request edits three files with pinned text.

(b) Stricter or broader than the authority. Broader in one place: it changes `docs/engineering/startup-budgets.md`, which the issue does not name. Route (d)1 requires it: without it, `.NET verification` fails. Stricter in one place: C3 makes an inoperable moved rule a blocking finding, where the issue says "verify each moved rule can still be obeyed". The plan reads this from the existing rule that every finding requiring a plan revision is blocking (factory-planning.md step 1, "Every check comment states `Blocking findings: none`..."); an inoperable moved rule needs a revision. The byte comparison stays non-blocking, as the issue's word "noting" sets. Option A of C2 narrows the issue's "an unapproved broadening is a blocking finding"; that is Q1, not decided here.

(c) Dependencies neither on `main` nor in the pull request: none.

(d) Routes, at `e4be250988e60da288126555f4ea6423b6d3fadc`:
1. `.NET verification`, job `dotnet-verification`, step "Check startup read budgets" (`.github/workflows/dotnet-verification.yml` lines 332 to 333): accepts the change only with C5, which the plan sets from `measure` output on the applied text (T2, T3). Its read-sentence check (`scripts/startup-bytes.py` lines 295 to 333) scans only a skill's first body line; C4 changes line 19.
2. `.NET verification`, other steps: the scope gate (job `scope-gate`, `.github/workflows/dotnet-verification.yml` lines 15 to 34) runs `scripts/docs-skip-gate.py`, which counts only root docs and `docs/**/*.md` as documentation (lines 137 to 138), so `.agents/skills/plan-check/SKILL.md` makes this pull request not docs-only and every job runs. The pull request changes no file those jobs read besides the startup check of route 1, and run 50982816529 on base `e4be250988e60da288126555f4ea6423b6d3fadc` concluded `success`.
3. `Lifecycle verification` (line 349): the pull request changes nothing under `infra/` or the lifecycle scripts.
4. `Codex review gate`: accepts once no unresolved P0 or P1 finding remains (docs/agents/factory-implementation.md line 18); a judgement route only in what Codex finds.
5. `docs-advisory.yml` (`npm run check:docs`): advisory; T6 shows no issue in the three files.
6. Later step: the next plan check that runs after merge applies the new text. No later run or verdict depends on this pull request.

(e) Inputs of each check the plan defines. The plan changes two rule-text checks.
- Question (b): the plan (the data judged) against its parent plan and the authority of factory.md "Item lifecycle" step 3, and under option A the routes of question (d) and the Outcome responsibility rule. All of those are comments and files fixed apart from the plan.
- Question (f): which files each cell reads, from `docs/engineering/startup-budgets.md` on `main` at the plan's base commit and "not as the plan changes it", so a plan that edits a `reads` list cannot select the cells it is judged against. Whether a rule moved, and so whether the operability test applies, is judged against the cell's `reads` at the base commit only; a `reads` entry the plan adds cannot take a rule out of that test. The one plan-sourced input is whether the plan extends a cell's `reads` with a file that states the rule, and it only exempts that cell from the byte comparison, because route (d)1 then counts that file in the cell's budget. File sizes come from git at the base commit; sizes after the plan come from the plan's own pinned text, which is the data measured, not a rule chosen from it. Which roles need a rule is judged from each role's skill and cell reads at the base commit.

(f) (applied to this plan in advance): the plan moves no rule text out of a startup file. `none`.

## 11. Open questions for Hari

- Q1. What counts as an "unapproved broadening" in question (b)? The issue says "an unapproved broadening is a blocking finding". Read literally (option B), every change a plan makes that its issue or decisions do not name is blocking, including changes that a route forces. This plan is an example: it must raise six budgets in `docs/engineering/startup-budgets.md`, which #966 does not name, or `.NET verification` fails. Under option B its own plan check after merge would have to block it until a decision adopts that. Option A exempts a broadening that a route of question (d) or a prerequisite under factory.md "Outcome responsibility" requires; the check still reports it under (b), but it is not blocking. Recommendation: option A, because it keeps (b) aimed at the #826 defect (scope the authority did not give) without making every forced budget or pointer edit a decision for Hari. The strongest case for option B: a planner could call an unwanted broadening "required by a route", and option A then lets it through without Hari; the check still has to show the route requires it, which limits that.

## 12. Live facts and reads

No live fact is stated, raised or assumed. Reads made on 2026-12-22 by the planning session: `python3 scripts/issue-context.py catchup --issue 966 --role planning` (exit 0, complete; issue body and comments 7939241054, 7939274408); `python3 scripts/decision-log.py --issue 966` (exit 0); `git ls-remote origin` (no branch for 966 before this plan); `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/issues/comments/7612631237` and `.../7926688033`.

## 13. Deferred work

None.

## 14. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope of this plan. In particular it stops when: an OLD string of C1 to C4 does not occur exactly once on `main`; Hari's approval names neither option of C2; `measure` gives a C5 value other than the approved column (R4); or any test of section 6 gives a value other than its literal expected value.

## Changes since revision 1

Applied from [plan check 7939559378](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/966#issuecomment-7939559378):
- Finding 2: C3 gains the sentence "A check posted before question (f) was added, or before question (b) was widened, keeps counting under the rules above.", matching questions (d) and (e).
- Finding 3: C3's test for a move no longer requires the plan itself to restate the rule; a rule moves when, after the plan, it is stated or pointed to only in files the cell does not list at the base commit.
- Finding 4: a `reads` entry the plan adds no longer takes a rule out of the operability test; it only exempts that cell from the byte comparison. Section 10 (e) updated.
- Finding 5 (`apply in revision`): section 10 (d)2 replaced with the check's literal text.
- C5 and the cost and size figures remeasured on a scratch application of the revised C1 to C4 (2026-12-22).
- Finding 1 (Q1) stays open for Hari.

## Reading list

```reading-list
base e4be250988e60da288126555f4ea6423b6d3fadc
change docs/agents/factory-planning.md
change .agents/skills/plan-check/SKILL.md
change docs/engineering/startup-budgets.md
section docs/agents/factory-planning.md heading Item lifecycle step 1: Plan and plan check
section docs/agents/factory-planning.md heading Contract-grade plans and plan-check subagents
section .agents/skills/plan-check/SKILL.md heading Steps
section docs/engineering/startup-budgets.md lines 1-537
section scripts/startup-bytes.py lines 1-20
section scripts/startup-bytes.py lines 295-333
section .github/workflows/dotnet-verification.yml lines 15-34
section .github/workflows/dotnet-verification.yml lines 234-349
section docs/agents/factory-implementation.md line 18
section docs/agents/factory-implementation.md line 36
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory.md heading Outcome responsibility
section AGENTS.md heading Skills
section scripts/tests/test_review_reading.py lines 60-80
section scripts/tests/test_startup_bytes.py lines 100-110
section scripts/docs-skip-gate.py lines 130-145
section docs/agents/factory-merge-autonomy.md heading Merge autonomy
```
