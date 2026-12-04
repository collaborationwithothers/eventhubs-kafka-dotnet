# Plan: split docs/agents/factory.md by role

Issue: [#689](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/689). Pull request short name: `factory-role-split`. Revision 1.

This plan moves the sections of docs/agents/factory.md that only implementing sessions or the control session apply into two new files, docs/agents/factory-implementation.md and docs/agents/factory-control.md, and leaves every rule that two or more roles share in factory.md. Every moved section keeps its heading in factory.md with a one-line pointer, so each existing citation of factory.md by section still resolves, including those in `results/` and `scenarios/*/expected.yaml`, which no pull request outside a verdict may edit. No rule changes meaning: the pull request is moved text, a pinned list of reference rewrites inside the moved text, and a pinned list of citation updates in the skills, AGENTS.md and docs/agents/pull-requests.md.

All line references are on `main` at `5962de2e648a33c482f1aec5a660c8530612184b` (the base commit).

## 1. Goal and authority

Goal: make the file that planning and plan-check sessions read smaller, without changing any rule. Authority is the issue body only (factory.md "Item lifecycle" step 3, authority bullet): it has no comments as of the catch-up on 2026-12-04. The issue body proposes "a short shared core and one file per role (planning, plan check, implementation, control)" and states "No rule changes meaning; the split is moved text plus updated citations."

Context, not authority on this issue: [decision 7407145612](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7407145612) on tracker #687 lets this item proceed in parallel and notes that #685 rewrites the same file. No decision on #689 links and adopts it, so it binds nothing here (factory.md "Item lifecycle" step 3).

This plan deviates from the issue body in one point, which is open question Q1: it creates two role files, not four. Evidence, read on the base commit:

- Planning and plan-check sessions share their whole protocol: "Item lifecycle" step 1 (line 112, one 5789-byte paragraph that holds both the checking rules and the rules a planner must anticipate), the step 3 bullets on selection, authority, the plan file and the contract-grade definition (lines 117 to 125), "Authority reads", "Decision log" and "Outcome responsibility". The plan-pr skill (`.agents/skills/plan-pr/SKILL.md` lines 10 to 26) and the plan-check skill (`.agents/skills/plan-check/SKILL.md` line 10 and its steps) cite the same sections.
- Text only a planner applies is one paragraph (line 125, 1636 bytes, the plan-checker subagent paragraph), and the standing-approval bullet refers back to it ("as above"). Text only a checker applies cannot be separated without splitting the step 1 paragraph sentence by sentence.
- A planning file and a plan-check file would therefore hold almost nothing, or would need sentence-level splitting with cross-file references inside the most heavily cited paragraph, which is where a meaning change is most likely.

Size, measured by script on the base commit (bytes, `len(line.encode()) + 1` per line): factory.md is 79454 bytes; the twelve units in section 3.2 total 23852 bytes. After the split factory.md holds about 55602 bytes plus the pointer lines and the new paragraph, an estimate of about 57 KB (basis: the measured remainder plus about 1.5 KB of pointer text, 2026-12-04). Who reads less, inferred and not measured: planning and plan-check sessions read about 30 percent less of factory.md, if they read it whole; implementing sessions read factory.md plus factory-implementation.md, which is about what they read today less the control sections; control sessions read factory.md plus factory-control.md, and factory-implementation.md where they handle merges. No token saving is claimed (AGENTS.md hard safety rule 11).

## 2. Scope

Files allowed to change (10):

1. `docs/agents/factory.md`
2. `docs/agents/factory-implementation.md` (new)
3. `docs/agents/factory-control.md` (new)
4. `AGENTS.md`
5. `docs/agents/pull-requests.md`
6. `.agents/skills/plan-pr/SKILL.md`
7. `.agents/skills/plan-check/SKILL.md`
8. `.agents/skills/implement-plan/SKILL.md`
9. `.agents/skills/control-session/SKILL.md`
10. `.agents/skills/repo-review/SKILL.md`

Paths that must not change: everything else, in particular `results/`, `scenarios/`, `src/`, `tests/`, `scripts/`, `.github/` (including `.github/CODEOWNERS`, whose line 2 cites factory.md "Ruleset"), `.claude/`, `.codex/`, `CLAUDE.md`, `docs/blueprint.md`, `docs/engineering/`, `docs/operations/`, `docs/traces/` and `items/`. Their citations of moved sections resolve through the pointer headings (R1). `.claude/skills/*` are symlinks to `.agents/skills/*` (`ls -la .claude/skills`, read 2026-12-04), so they change with files 6 to 10 and are not edited.

Out of scope, owned by #685: the Status paragraphs (lines 5 to 9), "Decisions taken" and "Hard safety rule 8: basis and decision history". They stay in factory.md unchanged. No `Basis:` sentence is moved out of a unit or removed.

Every file in scope is a Hari-only path (factory.md "Modes of work", and the ruleset's `/docs/`, `/.*/` and `/*.md` patterns), so the pull request waits for Hari's merge.

## 3. External contracts

### 3.1 Files and headings

`docs/agents/factory-implementation.md` is, byte for byte, the header below, then for each section in this order: one blank line, the heading line, one blank line, and the unit body from 3.2 after its rewrites in 3.3, then a final newline.

Header (three paragraphs, separated by one blank line):

```
# Factory: implementation rules

This file holds the factory rules that implementing sessions and merges apply: standing approval, the #138 entry, the pull request record, escalation, the ruleset and the start sequence. The rules every role shares stay in [factory.md](factory.md). Each section here keeps its heading in factory.md with a pointer to this file, so a citation of factory.md by section still resolves.

The text was moved from factory.md in the pull request for issue #689, with only its references to factory.md updated; Hari's merge of that pull request is the approval.
```

Sections, in order: `## Standing approval` (unit U1), `## #138 entry` (U2), `## Execution and review record` (U5), `## Escalation` (U6), `## Ruleset` (U7), `## Sequence to start the factory` (U12).

`docs/agents/factory-control.md` follows the same layout.

Header:

```
# Factory: control rules

This file holds the factory rules for the control session and for measuring the gate. The rules every role shares stay in [factory.md](factory.md). Each section here keeps its heading in factory.md with a pointer to this file, so a citation of factory.md by section still resolves.

The text was moved from factory.md in the pull request for issue #689, with only its references to factory.md updated; Hari's merge of that pull request is the approval.
```

Sections, in order: `## Control session` (U3), `### Engineering choices` (U4), `## Measuring the gate` (U8), `### Outcome responsibility pilot` (U9), `### Escapes` (U10), `## Deferred: Jev as the second escalation layer` (U11).

The order keeps every "above" and "below" in the moved text true: "Ruleset" follows "Escalation" (line 196 "see "Ruleset" below"), "Sequence to start the factory" follows "Escalation" (line 274 "the open questions above" means "Verification still tracked by #17", lines 201 to 204), and "Escapes" follows the pilot (line 242 ""Escapes" below").

### 3.2 Units moved out of factory.md

A unit is identified by its heading or its opening words, not by line number, so a rebase onto a `main` where #685 or another pull request changed the text moves the text as it then stands (R7). Line numbers are on the base commit. A unit body is the text between its heading and the next heading, without the blank lines that surround it.

| Unit | Identified by | Base lines | Bytes | Goes to |
|---|---|---|---|---|
| U1 | The step 3 bullet that starts `   - Standing approval (#104).` | 126 | 3435 | factory-implementation.md "Standing approval" |
| U2 | The step 3 paragraph that starts `   **#138 entry.**` | 129 | 1381 | factory-implementation.md "#138 entry" |
| U3 | Body of `## Control session` | 138 | 586 | factory-control.md "Control session" |
| U4 | Body of `### Engineering choices` | 142 | 1626 | factory-control.md "Engineering choices" |
| U5 | Body of `## Execution and review record` | 146-150 | 1392 | factory-implementation.md |
| U6 | Body of `## Escalation` | 192-204 | 3412 | factory-implementation.md |
| U7 | Body of `## Ruleset` | 208-226 | 4908 | factory-implementation.md |
| U8 | Body of `## Measuring the gate`, up to `### Outcome responsibility pilot` | 230-232 | 607 | factory-control.md |
| U9 | Body of `### Outcome responsibility pilot` | 236-243 | 2543 | factory-control.md |
| U10 | Body of `### Escapes` | 247-257 | 2032 | factory-control.md |
| U11 | Body of `## Deferred: Jev as the second escalation layer` | 261-266 | 730 | factory-control.md |
| U12 | Body of `## Sequence to start the factory` | 270-275 | 1200 | factory-implementation.md |

U1 and U2 are list content inside "Item lifecycle" step 3. In the role file each is dedented: the leading `   - ` of U1 and the leading three spaces of U2 are removed; the rest of the line, including `Standing approval (#104). ` and `**#138 entry.** `, is kept.

### 3.3 Reference rewrites inside moved text

Each rewrite replaces exactly one occurrence in its unit (each old string occurs once in the base file, counted by script on 2026-12-04). No other byte of a unit changes.

| # | Unit | Old | New |
|---|---|---|---|
| W1 | U1 | `assignment under step 2 first` | `assignment under docs/agents/factory.md "Item lifecycle" step 2 first` |
| W2 | U1 | `plan revision under step 1, came from` | `plan revision under docs/agents/factory.md "Item lifecycle" step 1, came from` |
| W3 | U1 | `` `apply in revision` under step 1, the plan `` | `` `apply in revision` under docs/agents/factory.md "Item lifecycle" step 1, the plan `` |
| W4 | U1 | `under the planning bullet above` | `under the planning bullet of docs/agents/factory.md "Item lifecycle" step 3` |
| W5 | U1 | `check subagent, as above, whether or not step 1 requires` | `check subagent, as docs/agents/factory.md "Item lifecycle" step 3 describes, whether or not docs/agents/factory.md "Item lifecycle" step 1 requires` |
| W6 | U1 | `` runs `plan-check` under step 1, and selects again `` | `` runs `plan-check` under docs/agents/factory.md "Item lifecycle" step 1, and selects again `` |
| W7 | U3 | `recognized under "Item lifecycle" step 3.` | `recognized under docs/agents/factory.md "Item lifecycle" step 3.` |
| W8 | U4 | `unchanged. "Item lifecycle" step 3 recognizes` | `unchanged. docs/agents/factory.md "Item lifecycle" step 3 recognizes` |
| W9 | U5 | `later decisions from "Item lifecycle" step 3, or` | `later decisions from docs/agents/factory.md "Item lifecycle" step 3, or` |
| W10 | U9 | `opened after this governance PR merges` | `opened after governance PR #477 merged` |
| W11 | U12 | `1. Hari approves this document,` | `1. Hari approves docs/agents/factory.md,` |

W10: in a file created by the #689 pull request, "this governance PR" would read as that pull request. The pilot was added by pull request #477 ("Assign responsibility for the path to a correct verdict", merged 2026-11-14T13:00:39Z): its factory.md patch adds `### Outcome responsibility pilot` and the sentence "Select the first three implementation PRs opened after this governance PR merges" (read with `gh api repos/.../pulls/477/files`, 2026-12-04). W11: "this document" meant factory.md, where the sentence stood.

Every other quoted section name in the units names AGENTS.md, CLAUDE.md, a skill, an ADR, a source title, or a section that moves to the same role file in an order that keeps "above" and "below" true (listed by script on 2026-12-04: lines 126, 138, 142, 148, 196 to 198, 215, 217, 236, 242, 247, 271, 274, 275). "This bullet", "this exception" and "this plan" in U1 refer to U1 itself or to the plan under it and stay true.

### 3.4 Pointer lines in factory.md

Each unit body in factory.md is replaced by one pointer line; the heading, and the blank lines around the body, stay. The pointer texts, exactly:

| Unit | Pointer line |
|---|---|
| U1 | `   - Standing approval (#104). Moved to [factory-implementation.md "Standing approval"](factory-implementation.md#standing-approval).` |
| U2 | `   **#138 entry.** Moved to [factory-implementation.md "#138 entry"](factory-implementation.md#138-entry).` |
| U3 | `Moved to [factory-control.md "Control session"](factory-control.md#control-session).` |
| U4 | `Moved to [factory-control.md "Engineering choices"](factory-control.md#engineering-choices).` |
| U5 | `Moved to [factory-implementation.md "Execution and review record"](factory-implementation.md#execution-and-review-record).` |
| U6 | `Moved to [factory-implementation.md "Escalation"](factory-implementation.md#escalation).` |
| U7 | `Moved to [factory-implementation.md "Ruleset"](factory-implementation.md#ruleset).` |
| U8 | `Moved to [factory-control.md "Measuring the gate"](factory-control.md#measuring-the-gate).` |
| U9 | `Moved to [factory-control.md "Outcome responsibility pilot"](factory-control.md#outcome-responsibility-pilot).` |
| U10 | `Moved to [factory-control.md "Escapes"](factory-control.md#escapes).` |
| U11 | `Moved to [factory-control.md "Deferred: Jev as the second escalation layer"](factory-control.md#deferred-jev-as-the-second-escalation-layer).` |
| U12 | `Moved to [factory-implementation.md "Sequence to start the factory"](factory-implementation.md#sequence-to-start-the-factory).` |

The anchors are checked by `npm run check:docs`, whose `remark-validate-links` plugin reports a missing heading (`.remarkrc.mjs` line 7; base output shows `missing-heading` warnings, for example `items/435/plan-verification-speed.md` 80:122). If the checker reports one of these anchors missing, the implementer uses the anchor the checker accepts for that heading and records it in the implementation notes; the pointer's visible text does not change.

### 3.5 Other edits to factory.md

- F1. After the line `How agents build this repository, and where Hari's judgment stays.` (line 3) and its following blank line, insert this paragraph and one blank line:

  `Two role files hold sections moved out of this file. [factory-implementation.md](factory-implementation.md) holds standing approval, the #138 entry, the pull request record, escalation, the ruleset and the start sequence. [factory-control.md](factory-control.md) holds the control session and measuring the gate. Each moved section keeps its heading here with a pointer to its new place, so a citation of this file by section still resolves. Wherever a rule names docs/agents/factory.md as a whole, the role files count as part of it.`

- F2. Replace `Every step also reads the AGENTS.md and factory.md sections its skill cites.` (line 79) with `Every step also reads the AGENTS.md, factory.md and factory role file sections its skill cites.`

The last sentence of F1 keeps the meaning of every rule that names factory.md as a whole, for example AGENTS.md "Skills" ("Where a skill conflicts with this file or docs/agents/factory.md, this file wins") and the repo-review rubric rows that read "docs/agents/factory.md in full". It follows the precedent of docs/agents/pull-requests.md line 7 ("this file counts as part of AGENTS.md").

No other byte of factory.md changes. References in factory.md to moved sections (for example line 116 ""Standing approval" below", line 127 "under "Escalation"", line 39 ""Ruleset"") stay as they are and resolve through the pointers.

### 3.6 Citation updates outside factory.md

Each row replaces every occurrence of the old string in that file; the count is the number of occurrences on the base commit, counted by script on 2026-12-04.

| # | File | Count | Old | New |
|---|---|---|---|---|
| C1 | `.agents/skills/plan-pr/SKILL.md` | 1 | `docs/agents/factory.md "Item lifecycle" step 3 "Standing approval"` | `docs/agents/factory-implementation.md "Standing approval"` |
| C2 | `.agents/skills/plan-pr/SKILL.md` | 1 | `including those under "Standing approval"` | `including those under docs/agents/factory-implementation.md "Standing approval"` |
| C3 | `.agents/skills/plan-check/SKILL.md` | 1 | `under its "Standing approval"` | `under docs/agents/factory-implementation.md "Standing approval"` |
| C4 | `.agents/skills/implement-plan/SKILL.md` | 1 | `factory.md "Item lifecycle" step 3 "Standing approval"` | `docs/agents/factory-implementation.md "Standing approval"` |
| C5 | `.agents/skills/control-session/SKILL.md` | 4 | `docs/agents/factory.md "Control session"` | `docs/agents/factory-control.md "Control session"` |
| C6 | `.agents/skills/control-session/SKILL.md` | 1 | `except as "Engineering choices" there sets` | `except as docs/agents/factory-control.md "Engineering choices" sets` |
| C7 | `.agents/skills/control-session/SKILL.md` | 1 | `docs/agents/factory.md "Item lifecycle" step 3 "Standing approval"` | `docs/agents/factory-implementation.md "Standing approval"` |
| C8 | `.agents/skills/control-session/SKILL.md` | 1 | `docs/agents/factory.md "Measuring the gate", "Outcome responsibility pilot"` | `docs/agents/factory-control.md "Measuring the gate", "Outcome responsibility pilot"` |
| C9 | `.agents/skills/repo-review/SKILL.md` | 1 | `docs/agents/factory.md "Ruleset"` | `docs/agents/factory-implementation.md "Ruleset"` |
| C10 | `.agents/skills/repo-review/SKILL.md` | 2 | `docs/agents/factory.md in full` | `docs/agents/factory.md, docs/agents/factory-implementation.md and docs/agents/factory-control.md in full` |
| C11 | `AGENTS.md` | 2 | `docs/agents/factory.md "Ruleset"` | `docs/agents/factory-implementation.md "Ruleset"` |
| C12 | `AGENTS.md` | 3 | `docs/agents/factory.md "Escalation"` | `docs/agents/factory-implementation.md "Escalation"` |
| C13 | `AGENTS.md` | 1 | `or one session under its step 3 "Standing approval"` | `or one session under docs/agents/factory-implementation.md "Standing approval"` |
| C14 | `AGENTS.md` | 1 | `docs/agents/factory.md "Control session"` | `docs/agents/factory-control.md "Control session"` |
| C15 | `docs/agents/pull-requests.md` | 1 | `docs/agents/factory.md, "Measuring the gate", "Escapes"` | `docs/agents/factory-control.md, "Measuring the gate", "Escapes"` |

Where these rows sit, on the base commit: C1 plan-pr line 10, C2 plan-pr line 22, C3 plan-check line 10, C4 implement-plan line 18, C5 control-session lines 6, 18, 26 and 30, C6 line 28, C7 line 37, C8 line 52, C9 repo-review line 13, C10 repo-review lines 24 and 25, C11 AGENTS.md lines 49 and 56, C12 lines 51, 54 and 77, C13 line 103, C14 line 104, C15 pull-requests.md line 37. In AGENTS.md line 54 the text after C12 stays `and "Sequence to start the factory"`, which now names the section of factory-implementation.md that the same sentence cites. In repo-review line 13 the citation sits inside a parenthesis after `.github/CODEOWNERS`; only the factory.md citation changes.

C10 keeps the cold review reading what it reads today: "in full" already covered these sections while they were in factory.md.

Each skill then names factory.md for the shared rules and only the role file whose sections it applies: plan-pr and plan-check name factory-implementation.md only for "Standing approval", the mode they run under as subagents; implement-plan names factory-implementation.md; control-session names factory-control.md and, for "Standing approval", factory-implementation.md.

## 4. Requirements

- R1. WHEN a reader follows any citation of factory.md by section that existed on the base commit THEN the heading still exists in factory.md, and for a moved section its body is the pointer line of 3.4.
- R2. WHEN the pull request is merged THEN every `##` and `###` heading line of the base factory.md appears in the head factory.md, in the same order, and the head factory.md has no other heading lines (21 heading lines on the base commit).
- R3. WHEN factory.md is rebuilt from the head files by replacing each pointer line with its unit from the role file, reversing the rewrites of 3.3 and the dedent of 3.2, removing the F1 paragraph and its blank line, and reversing F2 THEN the result equals the base factory.md byte for byte.
- R4. WHEN each role file is compared with the layout of 3.1 THEN it matches byte for byte: header, sections in order, unit bodies after rewrites.
- R5. WHEN each file of 3.6 is rebuilt from its base version by applying its rows THEN it equals the head version byte for byte, and each row replaced exactly the count it states. IF a count differs THEN the implementer stops under section 11.
- R6. WHEN `git diff --name-only --merge-base origin/main` runs on the pull request head THEN it lists exactly the 10 files of section 2.
- R7. WHEN the implementing session starts on a `main` newer than the base commit THEN it applies 3.2 to 3.6 to that `main`, identifying units by 3.2's second column. IF a unit's identifying text is absent, a rewrite's old string of 3.3 is absent from its unit or occurs more than once, or a citation count of 3.6 differs THEN it stops under section 11, because the move would need a choice this plan did not make.
- R8. WHEN `npm run check:docs` runs on the head THEN it reports no warning in docs/agents/factory-implementation.md or docs/agents/factory-control.md, the only warnings in docs/agents/factory.md are the `Undefined identifier: S0` warnings it reports on the base (2 on the base commit, in the Status paragraph and "Evidence pack"), and the total warning count equals the count on the merge base.
- R9. WHEN the 10 files are scanned THEN none contains a non-ASCII byte.
- R10. WHEN the skills, AGENTS.md and docs/agents/pull-requests.md are searched for a citation of a moved section through factory.md THEN none is found (pattern in A6).

## 5. Invariants and safety rules

- No rule text changes, except the reference rewrites W1 to W11, the citation updates C1 to C15, and the two additions F1 and F2. R3, R4 and R5 prove this mechanically.
- Nothing under `results/`, `scenarios/` or any verdict file changes (Verdict integrity; Code Review Rules first bullet). R6 proves it.
- No workflow, CODEOWNERS or ruleset file changes (hard safety rule 8). R6 proves it.
- Every `Basis:` sentence moves with its unit and stays in it.
- This plan changes no gate, cap, policy value, verdict rule, review budget or authority. The F1 equivalence sentence exists so that no rule that names factory.md as a whole loses the moved sections.

## 6. Standing fixture rule

Not applicable: the plan adds and tightens no check. It changes no test and no checker.

## 7. Test map

Docs-only change; each requirement maps to a scripted check run once on the pull request head and recorded in the PR implementation notes. The scripts are written outside the repository (scratchpad) and are not committed: `scripts/` is out of scope (section 2).

| Requirement | Check | Inputs | Literal expected result |
|---|---|---|---|
| R1, R2 | A2 | base and head factory.md | the two lists of heading lines are equal; 21 lines on the base commit, or the count on the merge base if `main` moved |
| R3 | A1 | merge-base factory.md; head factory.md, factory-implementation.md, factory-control.md | prints `factory.md rebuilt: identical` and exits 0 |
| R4 | A3 | merge-base factory.md, head role files | prints `factory-implementation.md: identical` and `factory-control.md: identical` and exits 0 |
| R5 | A4 | merge-base and head versions of the 7 files of 3.6 | prints one line per file `<path>: identical` with each row's replaced count equal to the count column, and exits 0 |
| R6 | A5 | `git diff --name-only --merge-base origin/main` | exactly the 10 paths of section 2, sorted |
| R10 | A6 | the 8 files of 3.6 and section 2 other than the three factory files | no output |
| R8 | A7 | `npm run check:docs` on merge base and head | as R8 |
| R9 | A8 | the 10 files | no output |
| R7 | A1 to A4 run against the merge base, not the base commit | as above | as above |

Boundaries: A1 covers every unit including the first (U1, inside a list) and the last (U12, end of file); A4 covers the files where a row replaces more than one occurrence (C5 with 4, C10 with 2, C11 with 2, C12 with 3) and the one where it replaces one.

## 8. Deployment assumptions

None. The change is documentation read by agent sessions; no container, image, chart or runtime reads it. No live evidence is used, so plan rule 3 (how live evidence was taken) does not arise.

Coordination, not an assumption: #685 rewrites factory.md and AGENTS.md, and #688 and #690 edit the control-session skill and factory.md (tracker [control action 7407327623](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7407327623), which is a status note, not authority). Whichever merges second rebases. If this pull request merges first, a later pull request that edits a moved section must edit it in its role file, because the factory.md heading then holds only a pointer; the control session sequencing those merges carries that. R7 covers the case where another merges first.

## 9. Acceptance commands

Run from the repository root on the pull request head, with `B=$(git merge-base HEAD origin/main)` after `git fetch origin main`.

- A1: `python3 -I <scratch>/rebuild_factory.py "$B"`: implements R3; prints `factory.md rebuilt: identical`, or the first differing byte offset and exits 1.
- A2: `diff <(git show "$B":docs/agents/factory.md | grep -E '^#{2,3} ') <(grep -E '^#{2,3} ' docs/agents/factory.md)`: no output.
- A3: `python3 -I <scratch>/build_role_files.py "$B"`: implements R4.
- A4: `python3 -I <scratch>/check_citations.py "$B"`: implements R5.
- A5: `git diff --name-only --merge-base origin/main | sort`: the 10 paths.
- A6: `grep -nE 'factory\.md[^.;]{0,15}"(Control session|Engineering choices|Escalation|Ruleset|Measuring the gate|Outcome responsibility pilot|Escapes|Deferred: Jev[^"]*|Sequence to start the factory|Execution and review record)"|factory\.md "Item lifecycle" step 3 "Standing approval"|under its "Standing approval"|its step 3 "Standing approval"' AGENTS.md docs/agents/pull-requests.md .agents/skills/{plan-pr,plan-check,implement-plan,control-session,repo-review}/SKILL.md`: no output.
- A7: `npm ci --ignore-scripts && npm run check:docs` on head, and on `$B` in a scratch worktree: the R8 comparison, with the two warning lists recorded.
- A8: `LC_ALL=C grep -nP '[^\x00-\x7F]'` over the 10 files: no output.
- Byte report: `wc -c` of docs/agents/factory.md on `$B` and of the three factory files on head, recorded in the pull request description as measured sizes.

The cold review runs under AGENTS.md "Before opening a pull request" rule 8 and CLAUDE.md "Before opening a pull request" item 2.

## 10. Sources

- docs/agents/factory.md on the base commit: lines 3, 39, 79, 112 to 127, 129, 136 to 150, 190 to 275.
- AGENTS.md lines 49, 51, 54, 56, 77, 103, 104; "Skills" (the conflict rule); GOVERNANCE "Merge rule".
- docs/agents/pull-requests.md lines 7 and 37.
- `.agents/skills/plan-pr/SKILL.md` lines 10 and 22; `.agents/skills/plan-check/SKILL.md` line 10; `.agents/skills/implement-plan/SKILL.md` line 18; `.agents/skills/control-session/SKILL.md` lines 6, 18, 26, 28, 30, 37, 52; `.agents/skills/repo-review/SKILL.md` lines 13, 24, 25.
- `.remarkrc.mjs` line 7 and `scripts/check-docs.mjs`; `npm run check:docs` output on the base commit (5 warnings, 2 of them in factory.md).
- Pull request #477 file patch for docs/agents/factory.md (W10).
- Issue #689 body; issue #685 body (overlap); tracker #687 decisions 7404348154, 7407145612, 7407184281 and control action 7407327623 (context only).

Plan rule 1 (external behaviour): the plan relies on no Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour, so no documentation tool was needed. Plan rule 5: base commit `5962de2e648a33c482f1aec5a660c8530612184b`.

Size estimate (plan rule 4, estimate, basis: the measured unit bytes and the tables above, 2026-12-04): 10 files; factory.md about 30 lines changed (12 pointer lines, 2 edits), the two new files about 70 lines together, and about 20 changed lines across the other 7 files, so about 120 changed lines. Size is reported, not enforced.

## 11. Plan-check questions

- (a) Steps whose effort scales with a number unknown at planning time: none. The units (12), rewrites (11), pointers (12) and citation rows (15) are fixed lists. R7 turns any difference found on a newer `main` into a stop, not more work.
- (b) Where the plan is stricter than its parent: there is no parent plan; the authority is the issue body. The plan is narrower than the issue body in one point, two role files instead of four (Q1). It is stricter than the issue body in requiring byte-level proof (R3 to R5) that only references changed.
- (c) Tests or checks that depend on code, data or behaviour neither on `main` nor in the pull request: none. `npm run check:docs` and its link plugin are on `main` (`package.json` line 7, `.remarkrc.mjs`). The A1 to A4 scripts are written by the implementer from this plan's tables; the cold review and Codex review read them through the recorded output and the pinned tables.

## 12. Open questions for Hari

- Q1. Role files: two, or the four the issue body names? Recommendation: two (factory-implementation.md and factory-control.md), for the evidence in section 1: planning and plan check share their protocol, so a planning file would hold one paragraph and a plan-check file nothing that can be separated without splitting the "Item lifecycle" step 1 paragraph sentence by sentence. Alternative: four files, adding factory-planning.md with the plan-checker paragraph (line 125) and factory-plan-check.md with the check-only sentences of step 1; this needs a revised plan with sentence-level units and new cross-file references, and saves planning and plan-check sessions about 1.6 KB more each (estimate, from the line 125 size). Effect on the verdict route: none either way.

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope: a unit, rewrite, pointer, citation row or file not listed here, or any change to rule text beyond W1 to W11, C1 to C15, F1 and F2. R7's conditions are such a stop.
