Revision: 3

# plan-check-semantic: plan checks catch broadened authority and rules moved out of startup files

This plan covers one pull request, `plan-check-semantic`. It widens plan-check question (b) so a check also reports where a plan goes beyond the outcome its authority approves, including a paraphrase that drops a qualifier. It adds question (f), which tests each rule a plan moves out of a file a session reads at startup: can the rule still be obeyed, and what does the move cost the roles that need it. Question (f) lives in a new on-demand file; `docs/agents/factory-planning.md` keeps a one-sentence trigger that links it, and the six startup read budgets these files feed are set to their measured values in the same pull request.

## 1. Goal and authority

Goal. Make the independent plan check of docs/agents/factory-planning.md step 1 catch the two defects that the first check of #826 `claude-md-slim` revision `r2` missed and the second check found ([#826 plan check 7926688033](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7926688033), blocking findings 1 and 2), at the smallest startup read cost.

Authority, in creation order (docs/agents/factory.md "Item lifecycle" step 3):
- The issue body of #966 (author `haripraghash-bot`, `MEMBER`, `updated_at` 2026-12-22T06:45:56Z). It proposes change 1 (widen question (b)) and change 2 (a rule-operability check for relocated rules).
- `ready-for-agent` applied by `haripraghash` at 2026-12-22T06:06:25Z (event 40220928348), with no `unlabeled` event; tool named by `haripraghash` in [comment 7939241054](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/966#issuecomment-7939241054) (`tool: claude code`).
- [Decision 7939666414](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/966#issuecomment-7939666414): point 1, an issue states the outcome and the plan decides which files change; point 2, the edit to `docs/engineering/startup-budgets.md` is in scope; point 3, question (b) measures "broader" against the outcome the authority approves, not the files it names.
- [Decision 7940186220](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/966#issuecomment-7940186220), answering [handoff 7939776045](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/966#issuecomment-7939776045): point 1, question (b) takes the handoff's finding 1 text as written (C2); point 2, question (f) takes the content of the handoff's finding 3 text but is stated in an on-demand file under `docs/agents/`, and `factory-planning.md` keeps one trigger line that links it, file and wording chosen by the planning session (C3, C6); point 3, the plan-check skill makes every check comment answer (f), `none` or in full, and the handoff's finding 4 ordering fix applies so the checker reads the on-demand file and `docs/engineering/startup-budgets.md` before it answers (f) (C4, C5); point 4, this revision is based on the current `main` and sets each budget to the value `measure` reports there with the revision applied (C7).
- [Decision 7940236344](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/966#issuecomment-7940236344), which refines decision 7940186220 and wins where they differ: point 1, the skill has the checker read `docs/engineering/startup-budgets.md` at the base commit first and read the on-demand file and the affected roles' skills only when the plan deletes rule text from a file a cell lists under `reads`, otherwise answering (f) `none` without loading it, replacing the reading order of decision 7940186220 point 3 while every check comment still answers (f) (C4, C5); point 2, the sentence that checks posted before (b) was widened or (f) was added keep counting stays in `factory-planning.md` next to the trigger line (C3); point 3, the link to the new file goes in step 2 of the skill, not its first non-empty body line (C4).
- Control actions [7939274408](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/966#issuecomment-7939274408) and [7940197706](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/966#issuecomment-7940197706) started the planning sessions. They are evidence, not authority, and record no engineering choice.

Choices left to the planning session by decision 7940186220 point 2, and made here:
- File: a new file, `docs/agents/plan-check-moved-rules.md`, rather than a section of `docs/agents/factory-edge-cases.md`. That file's opening sentence limits its reading to the check cap and model evaluations, so adding (f) there would also mean rewording its scope; a file of its own needs no other edit. No cell of `docs/engineering/startup-budgets.md` lists either file under `reads` at the base commit.
- Trigger wording: C3. It states when a check answers (f) in full and that any other check answers `none`, so it agrees with the skill's every-comment rule of C5, and carries the transition sentence that decision 7940236344 point 2 keeps there.
- Content adaptation of the handoff's finding 3 text in C6, and nothing else: the leading `point 1. ` and trailing `A plan check reads every file the plan changes` were anchors of the old in-line insertion and are dropped; the transition sentence moves to C3 (decision 7940236344 point 2); and the basis sentence adds the decisions that placed it there.

Approval route. This plan is reserved to Hari under docs/agents/factory-control.md "Plan approval" reserved item 2: every file in section 2 is under `/docs/agents/`, `/docs/engineering/` or `/.*/` (`.agents/`), patterns of row H2 of the class table in docs/agents/factory-merge-autonomy.md "Merge autonomy". The pull request is a Hari-only merge (AGENTS.md GOVERNANCE "Merge rule").

Cost. `docs/agents/factory-planning.md` is a startup read of the planning and plan-check roles in all three tools. This revision adds 1480 bytes to it (687 for C2, 793 for C3) and 576 bytes to the plan-check skill (465 for C4, 111 for C5), so the three planning cells grow by 1480 bytes and the three plan-check cells by 2056, against 2963 and 3186 for the handoff's in-line texts (measured by `scripts/startup-bytes.py measure` on scratch commits of the base, 2026-12-22). Question (f) itself (2894 bytes, the whole new file) is read only by a check whose plan meets the C3 trigger, after its startup reads, under C4.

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
Enforced checks: none in code. Rule text: plan-check question (b) as widened by C2, and question (f) as added by C3 and C6, with its answer required in every check comment by C5.
Expected outcome file: none
```

## 2. Scope

Files allowed to change (exactly these four):
- `docs/agents/factory-planning.md`: line 7 only (the step 1 paragraph), by C1, C2 and C3.
- `.agents/skills/plan-check/SKILL.md`: steps 2 and 4 only, by C4 and C5.
- `docs/agents/plan-check-moved-rules.md`: new, exactly the content of C6.
- `docs/engineering/startup-budgets.md`: the six `budget` values of C7, nothing else.

Paths that must not change: everything else, in particular `.agents/skills/plan-pr/SKILL.md`, `.claude/agents/plan-checker.md`, `.codex/agents/plan-checker.toml`, `docs/agents/antigravity.md`, `docs/agents/factory.md`, `docs/agents/factory-edge-cases.md`, `scripts/`, `.github/`, `Directory.Packages.props` and every other build file, AGENTS.md and CLAUDE.md, and every `reads` list and `basis` string in `docs/engineering/startup-budgets.md`. AGENTS.md "On-demand documentation map" does not list the new file; it is reached only through the C3 link and the C4 read, and AGENTS.md is a Hari-only path outside this scope.

Size estimate (an estimate, 2026-12-22, from the scratch application in section 6): 4 files, one of them new; 16 inserted and 9 deleted lines by `git diff --stat`; about 4950 bytes added, 2894 of them in the new file. Size is reported, not enforced.

## 3. External contracts

Each OLD string occurs exactly once on `main` at the base commit `c0698b9a03364a6332e59e72a86291dd4e1a763d` (checked by script, 2026-12-22). The implementer replaces each OLD with its NEW byte for byte. All text is ASCII (checked by script).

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

The text of handoff 7939776045 finding 1, as decision 7940186220 point 1 adopts it.

OLD:
```
(b) where the plan is stricter than its parent plan, and why;
```
NEW:
```
(b) where the plan is stricter or broader than the outcome that its parent plan and its authority under [factory.md "Item lifecycle"](factory.md#item-lifecycle) step 3 approve, and why, including where the plan restates that authority in words that drop a qualifier or condition the authority states; file or line references in that authority are pointers to the outcome, not a limit on the files the plan may change; a broadening of the outcome that this authority does not adopt is a blocking finding ([#966](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/966) proposed change 1; [decision 7939666414](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/966#issuecomment-7939666414) points 1 and 3);
```

### C3. Trigger line for question (f) (factory-planning.md line 7, after the basis sentence of question (e))

OLD:
```
point 1. A plan check reads every file the plan changes
```
NEW:
```
point 1. Question (f), on rule text that a plan moves out of a file read at startup, is stated in [plan-check-moved-rules.md](plan-check-moved-rules.md#question-f). A check answers it in full when the plan deletes rule text from a file that a cell of the `json` block in docs/engineering/startup-budgets.md, read on `main` at the plan's base commit, lists under `reads`; a check of any other plan answers it `none` ([decision 7940186220](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/966#issuecomment-7940186220) points 2 and 3). A check posted before question (b) was widened or question (f) was added keeps counting under the rules above ([decision 7940236344](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/966#issuecomment-7940236344) point 2). A plan check reads every file the plan changes
```

### C4. Plan-check skill step 2 (`.agents/skills/plan-check/SKILL.md` line 19)

OLD:
```
Read on `main` the source of each route of question (d) in factory-planning.md step 1. Done when
```
NEW:
```
Read on `main` the source of each route of question (d) in factory-planning.md step 1. For question (f) of factory-planning.md step 1, first read docs/engineering/startup-budgets.md on `main` at the plan's base commit. Only when the plan deletes rule text from a file that a cell there lists under `reads`, also read [docs/agents/plan-check-moved-rules.md](../../../docs/agents/plan-check-moved-rules.md) and, for each rule it finds moved, the skill of each role whose cell the rule moves out of; otherwise answer (f) `none` without reading that file. Done when
```

### C5. Plan-check skill step 4 (`.agents/skills/plan-check/SKILL.md` line 21)

OLD:
```
4. Answer the plan-check questions in factory-planning.md "Item lifecycle step 1: Plan and plan check". Done when each answer cites the plan line and the evidence.
```
NEW:
```
4. Answer the plan-check questions in factory-planning.md "Item lifecycle step 1: Plan and plan check". Answer question (f) in every check comment, in full or as `none` as that step sets, so a skipped answer shows. Done when each answer cites the plan line and the evidence.
```

### C6. New file `docs/agents/plan-check-moved-rules.md`

Exactly this content, 7 lines, ending with one newline (2894 bytes). The heading `## Question (f)` gives the anchor `#question-f` that C3 links.

````
# Plan check: rules moved out of startup files

This file holds question (f) of the plan check. [factory-planning.md "Item lifecycle step 1: Plan and plan check"](factory-planning.md#item-lifecycle-step-1-plan-and-plan-check) sets when a check answers it in full; a check of any other plan answers it `none`. It lives here, not in a file read at startup, because it applies only to plans that move rule text out of such a file.

## Question (f)

Question (f) is: which rule text does the plan move out of a file that a session reads at startup? Take each cell of the `json` block in docs/engineering/startup-budgets.md, read on `main` at the plan's base commit and not as the plan changes it. Rule text moves for a cell when the plan deletes it from a file that the cell lists under `reads` and, after the plan, the rule is stated, in the same or other words, only in files that the cell does not list at the base commit, whether or not a file that the cell lists points to it. For each moved rule, the answer states two things. First, whether a session can still obey the rule when it learns the rule only by reading the new file, at the point its role reads that file. A rule that a session must apply before or while it reads that file, such as a rule on which tool call comes first, is a blocking finding, because that read breaks it. Second, which of the cells the rule moves out of belong to a role that needs the rule, each named by role and tool with the reason, judged from the role's skill and the files its cell lists at the base commit. For each such cell whose `reads` the plan does not extend with a file that states the rule, the answer gives, computed by script, the cell's bytes at the base commit, its bytes after the plan, those bytes plus the whole new file after the plan, and the number of reads the move adds. It states each added read and each net increase over the base commit, which `scripts/startup-bytes.py` does not count. The script takes whole-file sizes, as that block counts them, from the files at the base commit and from the text or sizes the plan pins; where those do not settle a value, the answer says so and names the missing input. Reading file sizes with git and summing them by a script that reads no repository code is a read, not a run of code. A plan that moves no rule text answers `none`. Basis: [#966](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/966) proposed change 2, from [#826 plan check 7926688033](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7926688033) findings 1 and 2, placed in this file by [decision 7940186220](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/966#issuecomment-7940186220) point 2 and [decision 7940236344](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/966#issuecomment-7940236344) point 2.
````

### C7. Startup budgets (`docs/engineering/startup-budgets.md`)

Only the `budget` value of each cell below changes. The literal values are the output of `python3 -I scripts/startup-bytes.py measure --rev HEAD` on a scratch commit that applied C1 to C6 to base `c0698b9a03364a6332e59e72a86291dd4e1a763d` (2026-12-22):

| Cell | Base | Revision 3 |
|---|---|---|
| planning, claude-code | 92270 | 93750 |
| planning, codex | 86800 | 88280 |
| planning, antigravity | 92470 | 93950 |
| plan-check, claude-code | 85010 | 87066 |
| plan-check, codex | 85162 | 87218 |
| plan-check, antigravity | 83963 | 86019 |

The other nine cells keep their budgets: none of them lists `docs/agents/factory-planning.md` or `.agents/skills/plan-check/SKILL.md` under `reads`, and no cell lists `docs/agents/plan-check-moved-rules.md` (`docs/engineering/startup-budgets.md` `json` block at the base commit; the scratch `measure` shows them unchanged).

## 4. Requirements

- R1. WHEN the pull request merges THEN docs/agents/factory-planning.md line 7 contains NEW of C1, C2 and C3 once each, and OLD of C1 and C2 not at all, and the file keeps 33 lines.
- R2. WHEN the pull request merges THEN `.agents/skills/plan-check/SKILL.md` contains NEW of C4 and C5 once each and the rest of the file is unchanged.
- R3. WHEN the pull request merges THEN `docs/agents/plan-check-moved-rules.md` exists with exactly the content of C6.
- R4. WHEN the pull request merges THEN the six budgets of C7 equal its "Revision 3" column, and `python3 -I scripts/startup-bytes.py check --rev HEAD` prints `startup-bytes: PASS 15 cells`.
- R5. WHEN `measure` reports a value other than the C7 column THEN the implementer does not edit the budget to match; it stops (section 14), because the difference means C1 to C6 were not applied byte for byte or `main` moved.
- R6. WHEN the diff against the merge base is listed THEN it names exactly the four files of section 2.
- R7. WHEN the hosted `.NET verification` run on the pull request fails in a job or step that reads none of the four files THEN the implementer does not change any file outside section 2 to clear it; it stops (section 14), naming the failing jobs and their error lines (see section 7, prerequisite P1).

## 5. Invariants and safety rules

- No `reads` entry, `basis` string, role, tool or skill path in `docs/engineering/startup-budgets.md` changes.
- No other plan-check question, check-comment rule or marker (`Blocking findings:`, `Non-blocking plan findings:`, `apply in implementation`, `apply in revision`) changes.
- The read-only rule of a plan check keeps its scope: C6 adds one read-like action (file sizes by git, summed by a script that reads no repository code), the same kind that the plan-check skill step 3 already allows for model-evaluation counts.
- Question (f) is stated once, in the new file; factory-planning.md states only when it applies, and the skill only requires its answer and its reads (docs/agents/factory-planning.md "Contract-grade plans and plan-check subagents", state a rule once; AGENTS.md "Skills", skills cite rules).
- ASCII punctuation only (AGENTS.md "Writing standards").
- Standing fixture rule (plan-pr "Plan rules" rule 2). When an existing test's fixture is rejected by a new check, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it; the cold review and Codex review check each listed change. Basis: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2. No existing test reads the text C1 to C6 change: `scripts/tests/test_review_reading.py` builds its own synthetic `docs/agents/factory-planning.md` content, and `scripts/tests/test_startup_bytes.py` builds its fixtures in a temporary directory; both pass unchanged on the scratch commit (T7).

## 6. Test map

All literal values below were produced on 2026-12-22 by applying C1 to C7 to a scratch worktree of the base commit outside the repository and committing it there.

- T1 (R1, R2, R3). A script counts, in the file at HEAD, each NEW of C1 to C5 and compares the new file with C6. Expected: `1` for each NEW; `0` for OLD of C1 and C2; `docs/agents/factory-planning.md` 33 lines; the new file byte-equal to C6 (2894 bytes). OLD of C3 to C5 are not counted: C3 and C4 keep a prefix of OLD inside NEW.
- T2 (R4, R5). `python3 -I scripts/startup-bytes.py measure --rev HEAD`. Expected: the six rows of C7 equal its "Revision 3" column, and the other nine rows equal the base: implementation 101823, 96353, 102023; cold-review 50791, 49985, 49985; control-session 84647, 79177, 84847.
- T3 (R4). `python3 -I scripts/startup-bytes.py check --rev HEAD`. Expected: `startup-bytes: PASS 15 cells` (`scripts/startup-bytes.py` line 404), exit 0.
- T4 (R6). `git diff --name-only $(git merge-base origin/main HEAD) HEAD`. Expected exactly: `.agents/skills/plan-check/SKILL.md`, `docs/agents/factory-planning.md`, `docs/agents/plan-check-moved-rules.md`, `docs/engineering/startup-budgets.md`.
- T5 (section 5). A script that reports any byte above 127 in the four files' added lines. Expected: none.
- T6 (section 5). `npm ci` then `npm run check:docs`. Expected: `no issues found` for each of the four files, so the C3 link and its `#question-f` anchor and the C6 links resolve (the scratch run printed exactly this; `package.json` line 7).
- T7 (section 5). `python3 -I -m unittest discover -s scripts/tests -p test_startup_bytes.py` and `-p test_review_reading.py`. Expected: `OK` (28 and 14 tests on the scratch commit).

## 7. Deployment assumptions and prerequisites

Deployment assumptions: none. The change is rule text, one new rule file and six budget numbers; nothing runs in a deployed container, image or runtime.

Prerequisite P1, a blocker outside this plan's scope ([Outcome responsibility](../../docs/agents/factory.md#outcome-responsibility)):
- Evidence. `.NET verification` run 50989567540 (push on `main` at the base commit, created 2026-12-22T06:22:12Z, conclusion `failure`) failed in `Worker image smoke` and six `.NET tests` jobs, then in the `.NET verification` job's step "Check every test project passed". The failing jobs' logs (jobs 157416731875 and 157416731575, read 2026-12-22) show `error NU1903: Warning As Error: Package 'YamlDotNet' 18.1.0 has a known high severity vulnerability, https://github.com/advisories/GHSA-r5w3-c3gf-w53h` for each project that references it. The merge-group run 50987387452 at 06:08:39Z, before it, concluded `success`, so the failure comes from the advisory, not from #967. No issue on the repository names YamlDotNet (search read 2026-12-22).
- Effect. `.agents/skills/plan-check/SKILL.md` is not an allowlisted document for the scope gate (`scripts/docs-skip-gate.py` lines 136 to 138), so every `.NET verification` job runs on this pull request, and they fail the same way until `main` no longer references the vulnerable version. This pull request cannot merge before then.
- Required action. A separate change that moves the YamlDotNet reference off the vulnerable version, or otherwise resolves NU1903, under its own issue. It touches build files under class H2 and is unrelated to this plan, so this plan does not bundle it.
- Who. The control session of this issue raises it, or Hari opens the issue. The implementer of this plan stops under R7 if it is still unresolved when the hosted run fails.

## 8. Acceptance commands

- A1. T1. Evidence: the counts and the byte comparison.
- A2. T2 and T3. Evidence: the `measure` table and `startup-bytes: PASS 15 cells`.
- A3. T4. Evidence: the four paths.
- A4. T5 and T6. Evidence: no non-ASCII byte; `no issues found` for the four files.
- A5. T7. Evidence: both test modules `OK`.
- A6. Hosted `.NET verification` on the pull request head. Evidence: success. Its job `dotnet-verification` runs `python3 -I scripts/startup-bytes.py check --rev HEAD` with no docs-only condition (`.github/workflows/dotnet-verification.yml` lines 332 to 333 at the base commit). Needs P1 resolved first.

## 9. Sources

No Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour is relied on, so plan rule 1 has nothing to verify and no documentation tool was used. Repository sources, at base `c0698b9a03364a6332e59e72a86291dd4e1a763d`:
- `docs/agents/factory-planning.md` line 7 (questions (a) to (e), the read-only rule, check-comment rules) and "Contract-grade plans and plan-check subagents" (state a rule once).
- `.agents/skills/plan-check/SKILL.md` lines 19 to 21 (steps 2 to 4).
- `docs/agents/factory-edge-cases.md` opening sentence (why it is not used for question (f)).
- `docs/engineering/startup-budgets.md` `json` block (cells, reads, budgets).
- `scripts/startup-bytes.py` lines 1 to 20 (contract), 295 to 333 (read-sentence check: only the first non-empty body line of a skill, plus the cold-review row, is scanned; C4 and C5 are on lines 19 and 21, so they add no undeclared read) and line 404 (`PASS` line).
- `.github/workflows/dotnet-verification.yml` lines 15 to 34 (scope gate) and 234 to 349 (job `dotnet-verification`, startup check at 332 to 333).
- `scripts/docs-skip-gate.py` lines 136 to 138 (allowlisted documents).
- docs/agents/factory-implementation.md line 18 (Codex review) and line 36 (required status checks: `.NET verification`, `Lifecycle verification`, `Codex review gate`).
- docs/agents/factory-control.md "Plan approval" (reserved item 2); docs/agents/factory-merge-autonomy.md "Merge autonomy" (row H2).
- AGENTS.md "Skills" (repo-owned skills cite, never paraphrase, a gate rule).
- `package.json` line 7 (`check:docs`) and `.github/workflows/docs-advisory.yml` (advisory run of it).
- `.agents/skills/plan-pr/SKILL.md` "Plan rules" rule 2 (standing fixture rule).
- #826 evidence, read through the GitHub REST API: [plan check 7926688033](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7926688033) blocking findings 1 and 2.
- Run records of section 7, read through the GitHub REST API on 2026-12-22.

## 10. Plan-check answers

(a) Effort that scales with a number unknown at planning time: none. The pull request edits three files and adds one, with pinned text.

(b) Stricter or broader than the outcome the authority approves. Broader in files: `docs/engineering/startup-budgets.md` (decision 7939666414 point 2) and the new file `docs/agents/plan-check-moved-rules.md` (decision 7940186220 point 2); the outcome itself is not broadened. Stricter in two places. C6 makes an inoperable moved rule a blocking finding, where the issue says "verify each moved rule can still be obeyed"; the plan reads this from the existing rule that every finding requiring a plan revision is blocking, and the content is the text decision 7940186220 point 2 adopts. C5 requires a `none` answer to (f) from every check, which decision 7940186220 point 3 sets. The byte comparison stays non-blocking, as the issue's word "noting" sets. No paraphrase of the authority drops a qualifier: C2 is the adopted text verbatim, C6 changes the adopted (f) text only as section 1 lists, and C4 states the reading order of decision 7940236344 point 1 with its condition.

(c) Dependencies neither on `main` nor in the pull request: none.

(d) Routes, at `c0698b9a03364a6332e59e72a86291dd4e1a763d`:
1. `.NET verification`, job `dotnet-verification`, step "Check startup read budgets" (`.github/workflows/dotnet-verification.yml` lines 332 to 333): accepts the change only with C7, which the plan sets from `measure` output on the applied text (T2, T3). Its read-sentence check (`scripts/startup-bytes.py` lines 295 to 333) scans only a skill's first body line; C4 and C5 change lines 19 and 21.
2. `.NET verification`, other jobs: the scope gate (`.github/workflows/dotnet-verification.yml` lines 15 to 34) runs `scripts/docs-skip-gate.py`, which counts only root documents and `docs/**/*.md` (lines 136 to 138), so the skill file makes this pull request not docs-only and every job runs. They read none of the four files, but on the base commit they fail on NU1903 for YamlDotNet 18.1.0 (run 50989567540). This route rejects the pull request until prerequisite P1 is resolved; section 7 records the evidence, the action and who takes it, and R7 stops the implementer from fixing it here.
3. `Lifecycle verification` (line 348): the pull request changes nothing under `infra/` or the lifecycle scripts.
4. `Codex review gate`: accepts once no unresolved P0 or P1 finding remains (docs/agents/factory-implementation.md line 18); a judgement route only in what Codex finds.
5. `docs-advisory.yml` (`npm run check:docs`, `package.json` line 7): advisory, not a required status check; T6 shows no issue in the four files.
6. Later step: the next plan check that runs after merge applies the new text, reading the new file through C4 when its plan meets the C3 trigger. No later run or verdict depends on this pull request.

(e) Inputs of each check the plan defines. The plan changes two rule-text checks and one answer requirement.
- Question (b): the plan (the data judged) against the outcome its parent plan and its authority under factory.md "Item lifecycle" step 3 approve. Those are comments and files fixed apart from the plan. The clause that file and line references are pointers stops a plan from treating the authority's file list as the measure, which is the independent reference decision 7939666414 point 3 sets.
- Question (f) trigger (C3): whether the plan deletes rule text from a file that a cell lists under `reads`, with the cells read from `docs/engineering/startup-budgets.md` on `main` at the plan's base commit, so a plan that edits a `reads` list cannot switch the trigger off.
- Question (f) (C6): which files each cell reads, from the same base-commit block "and not as the plan changes it". Whether a rule moved, and so whether the operability test applies, is judged against the cell's `reads` at the base commit only, whether or not a listed file points to the rule; a `reads` entry the plan adds cannot take a rule out of that test. The one plan-sourced input is whether the plan extends a cell's `reads` with a file that states the rule, and it only exempts that cell from the byte comparison, because route (d)1 then counts that file in the cell's budget. File sizes come from git at the base commit; sizes after the plan come from the plan's own pinned text, which is the data measured, not a rule chosen from it. Which roles need a rule is judged from each role's skill and cell reads at the base commit.
- C4's reading condition is the C3 trigger, with the same base-commit input.
- C5: no input; it requires an answer in every check comment.

(f) Applied to this plan in advance: the plan deletes rule text from a startup file in one place, C2, which replaces the old (b) text in the same file with a wider statement of the same rule. After the plan the rule is still stated in `docs/agents/factory-planning.md`, which every cell that read it still lists, so no rule text moves. Question (f) itself is new text, not moved text. `none`.

## 11. Open questions for Hari

None.

## 12. Live facts and reads

Live facts stated: the conclusions of `.NET verification` runs 50989567540 (`failure`) and 50987387452 (`success`) and the NU1903 lines of jobs 157416731875 and 157416731575 (section 7). Reads, 2026-12-22, by the planning session: `GET actions/workflows/dotnet-verification.yml/runs?head_sha=c0698b9a03364a6332e59e72a86291dd4e1a763d` (two runs, as above); `GET actions/runs/50989567540/jobs` (failed jobs and steps); `GET actions/jobs/157416731875/logs` and `.../157416731575/logs` (error lines quoted in section 7); `GET search/issues?q=repo:collaborationwithothers/eventhubs-kafka-dotnet+YamlDotNet` (no issue names it). Authority reads: `python3 scripts/issue-context.py catchup --issue 966 --role planning` (exit 0, complete; issue body, decisions 7939666414 and 7940186220, control action 7940197706, label event 40220928348; refreshed before the push: decision 7940236344 added, issue body unchanged); plan comment 7939452579, check 7939738217 and handoff 7939776045 read in full through the GitHub REST API.

## 13. Deferred work

None. Prerequisite P1 is not work of this plan; section 7 records it.

## 14. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope of this plan. In particular it stops when: an OLD string of C1 to C5 does not occur exactly once on `main`, or `docs/agents/plan-check-moved-rules.md` already exists; `measure` gives a C7 value other than the "Revision 3" column (R5); any test of section 6 gives a value other than its literal expected value; or the hosted `.NET verification` run fails in a way R7 names.

## Changes since revision 2

Applied from [decision 7940186220](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/966#issuecomment-7940186220) and [decision 7940236344](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/966#issuecomment-7940236344), which answer [handoff 7939776045](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/966#issuecomment-7939776045) on [plan check 7939738217](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/966#issuecomment-7939738217):
- Check finding 1 / decision point 1: C2 replaced by the handoff's finding 1 text; options A and B and Q1 removed; section 1 lists decisions 7939666414 and 7940186220; the stop rule drops "names neither option".
- Check finding 3 / decision point 2: question (f) takes the handoff's finding 3 content, with the pointer clause, in the new file `docs/agents/plan-check-moved-rules.md` (C6); C3 is now a trigger line that links it and keeps the transition sentence (decision 7940236344 point 2).
- Check finding 4 / decision point 3, as decision 7940236344 points 1 and 3 refine it: C4 reads `docs/engineering/startup-budgets.md` first and links and reads the new file only when the C3 trigger holds; new C5 requires an answer to (f) in every check comment.
- Check finding 2 / decision point 4: rebased on `c0698b9a03364a6332e59e72a86291dd4e1a763d`; C7 (formerly C5) budgets measured there with this revision applied; T2 updated.
- New: prerequisite P1 and R7 (section 7), from the `.NET verification` failure on the base commit.
- Non-blocking findings of check 7939738217: the reading list adds `scripts/startup-bytes.py` line 404, `.github/workflows/docs-advisory.yml`, `package.json` line 7 and `.agents/skills/plan-pr/SKILL.md` "Plan rules".

## Reading list

```reading-list
base c0698b9a03364a6332e59e72a86291dd4e1a763d
change docs/agents/factory-planning.md
change .agents/skills/plan-check/SKILL.md
change docs/agents/plan-check-moved-rules.md
change docs/engineering/startup-budgets.md
section docs/agents/factory-planning.md heading Item lifecycle step 1: Plan and plan check
section docs/agents/factory-planning.md heading Contract-grade plans and plan-check subagents
section .agents/skills/plan-check/SKILL.md heading Steps
section docs/agents/factory-edge-cases.md lines 1-3
section docs/engineering/startup-budgets.md lines 1-537
section scripts/startup-bytes.py lines 1-20
section scripts/startup-bytes.py lines 295-333
section scripts/startup-bytes.py lines 403-405
section scripts/docs-skip-gate.py lines 130-145
section .github/workflows/dotnet-verification.yml lines 15-34
section .github/workflows/dotnet-verification.yml lines 234-349
section .github/workflows/docs-advisory.yml lines 1-23
section package.json lines 6-9
section docs/agents/factory-implementation.md line 18
section docs/agents/factory-implementation.md line 36
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-merge-autonomy.md heading Merge autonomy
section docs/agents/factory.md heading Outcome responsibility
section AGENTS.md heading Skills
section .agents/skills/plan-pr/SKILL.md heading Plan rules
section scripts/tests/test_review_reading.py lines 60-80
section scripts/tests/test_startup_bytes.py lines 100-110
```
