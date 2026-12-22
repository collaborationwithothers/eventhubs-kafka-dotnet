Revision: 4

# draft-issue-skill: read only an issue's Outcome and Acceptance criteria as binding, and give issues one shape

This plan covers one pull request, `draft-issue-skill`, for the rewritten body of #970. It changes the factory's authority rule so that a planner treats only an issue's `Outcome` and `Acceptance criteria` sections as binding and the rest as context, and makes the plan state the outcome it read when an issue has neither. It also adds a GitHub issue template with the three parts `Why`, `Outcome` and `Acceptance criteria`, and a `draft-issue` skill that points agents at that same template.

The plan keeps the short name `draft-issue-skill` of revisions 1 and 2, as docs/agents/factory.md "Item lifecycle" step 3 requires for a revision; the scope is new, and section "Changes since revision 2" says how.

## 1. Goal and authority

Goal. The issue body of #970 has an `Outcome` and an `Acceptance criteria` section. Quoted from the body (author `haripraghash-bot`, `MEMBER`, `updated_at` 2026-12-22T10:25:17Z, read R1):

Outcome:
1. A planner treats only an issue's Outcome and Acceptance criteria as binding. Everything else in the issue is context the planner may use or set aside, including file references, option lists, examples and evidence.
2. An issue without a labelled Outcome and Acceptance criteria is read entirely as context. The plan states the outcome the planner read into it, and approval of the plan confirms that reading.
3. Agents and humans who write issues share one shape: Why (context, binds nothing); Outcome; Acceptance criteria (unwanted outcomes are written here, in the negative). An issue names no changes as the work to do. The plan decides what changes.
4. Hari's `## Decision` and `## Approval` comments bind as they do today.

Acceptance criteria:
- AC1. Given the original text of #966, a planning session treats its file and line references as context and does not raise the needed edit as a scope question.
- AC2. Given an issue whose Why lists options, a planning session may propose an option outside that list.
- AC3. Given an issue with no labelled sections, the plan states the outcome it read and asks for that reading to be confirmed at approval.
- AC4. A human opening an issue in GitHub's web page is offered the three-part shape. An agent drafting an issue follows the same shape from the same source.
- AC5. Existing issues are not rewritten.
- AC6. Nothing lets an agent apply `ready-for-agent` or any other approval label.

The issue's `Why` section is context under its own outcome 1. This plan uses two points from it: #966 decision 7939666414 bound only #966, and the factory starts authority with the issue body (docs/agents/factory.md "Item lifecycle" step 3).

Authority, in creation order (docs/agents/factory.md "Item lifecycle" step 3; `python3 scripts/decision-log.py --issue 970`, exit 0, read R2):
- The issue body of #970, as above.
- `ready-for-agent` applied by `haripraghash` at 2026-12-22T06:50:47Z (event 40225116013), with no `unlabeled` event; tool named by `haripraghash` in [comment 7940312478](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/970#issuecomment-7940312478) (`Tool: Claude Code`).
- [Approval 7944438277](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/970#issuecomment-7944438277) of revision 2, withdrawn by [decision 7946739244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/970#issuecomment-7946739244) point 1, which also closed PR 973 unmerged as superseded by the rewritten body (point 2). Nothing in approval 7944438277 binds this revision, including its answer to revision 2's Q1.
- [Decision 7947093641](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/970#issuecomment-7947093641): the `ready-for-agent` label approves the rewritten body, and planning starts.
- [Control action 7947101227](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/970#issuecomment-7947101227) started this planning session. It carries no marker line, so it is evidence, not authority.

Approval route. This plan is reserved to Hari under docs/agents/factory-control.md "Plan approval" reserved item 2: every file in section 2 matches row H2 (`/AGENTS.md`, `/docs/agents/`, `/docs/engineering/`, `/.*/`) of the class table in docs/agents/factory-merge-autonomy.md "Merge autonomy". AGENTS.md "Skills" also makes adding a skill a governance change for Hari. The pull request is a Hari-only merge (AGENTS.md GOVERNANCE "Merge rule").

Design, in short.
- Reading side (outcomes 1, 2 and 4). The rule lives where authority is defined: docs/agents/factory.md "Item lifecycle" step 3, the bullet that starts "Authority starts with the issue body." C1 adds the reading rule to that bullet. Planning, plan-check, implementation and control sessions all read that step, so one rule serves every role. C2 makes plan-check question (b) compare a plan with the outcome it read when the body has no headings, so the reading itself is checked before approval confirms it. C3 makes the plan's goal quote the binding sections, or state its reading after a fixed line, so a checker and Hari can find it. `## Decision` and `## Approval` recognition in the same bullet is not changed (outcome 4).
- Writing side (outcome 3, AC4). The one source is a Markdown issue template, `.github/ISSUE_TEMPLATE/issue.md` (C4). GitHub offers it on the new-issue page (section 9, GitHub docs). A Markdown template, not a YAML issue form, because an agent reads the same file and writes its headings as they stand; an issue form exists only as YAML, and its rendered headings come from field labels. The `draft-issue` skill (C5) tells an agent to read that file and fill it. AGENTS.md lists the skill as repo-owned (C6, 14 bytes).
- Why a skill and not an always-loaded pointer. AGENTS.md is 14,043 bytes against the 14,085-byte limit of `scripts/docs-rules.mjs` line 7 (counted by `wc -c` on `main` at the base, 2026-12-22). C6 leaves 28 bytes. A pointer such as `` - Draft issues with the `draft-issue` skill. `` is 45 bytes with its newline (counted by script in revision 2's planning, 2026-12-22), so it does not fit. How each tool finds a skill: Claude Code loads "a listing of skill names and descriptions into context" and uses the description "to decide when to apply the skill" (code.claude.com/docs/en/skills, read 2026-12-22 by revision 2's planning session and its checks); Codex, from version 0.176.0, lists "only names and locations" by default and selects a skill "when its `name` matches your task" (learn.chatgpt.com/docs/build-skills, same reads); Antigravity loads `.agents/skills/` natively (docs/agents/antigravity.md line 32) and its matching is not verified. So an agent whose task wording does not match can draft an issue without the skill. The reading side does not depend on it: C1 handles any issue body, including one written without the template. Q2 puts the always-loaded alternative to Hari.

Downstream effect (docs/agents/factory.md "Outcome responsibility"). Every later plan of every issue is read under C1. An open issue planned before this merges keeps its approved plan; C1 changes no approval already given (section 5). An issue body with no `Outcome` or `Acceptance criteria` heading, which is every issue opened before this pull request (AC5 keeps them as they are), is read as all context, so its next plan states its reading under C3. No run or verdict depends on this pull request.

Worked example (AC1). The original body of #966 (read R5: created 2026-12-21T21:21:36Z, never edited) has the headings `Evidence from #826`, `Proposed changes` and `Related`, and no `Outcome` or `Acceptance criteria` heading. Under C1 it is all context. The plan would state, after `Outcome read from the issue:`, for example: "An independent plan check reports as blocking a plan that goes beyond what its authorizing decisions approve, including a restatement that drops a qualifier, and a rule that a plan moves out of a file read at startup when sessions can no longer obey it after the move." The body's file and line references (`docs/agents/factory-planning.md:7`, `.agents/skills/plan-check/SKILL.md:19-21`) are context, so a plan that also needs an edit to another file makes that edit without raising it as a scope question. Plan-check question (b) under C2 then compares that reading with the body. Hari's approval of the plan confirms the reading.

## 1a. Plan template

```
Item: #970, governance change: read only an issue's Outcome and Acceptance criteria as binding; one issue shape (no scenario)
Hypothesis: none (no scenario)
Decision rules: none
Configurations: none
Fault injected: none
Measures: none
Repeats: none
Repeat timeline: not applicable (no scenario configuration, load or member window changes)
Harness changes needed: none
Enforced checks: none in code. Rule text: C1 (which parts of an issue body bind), C2 (plan-check question (b) for a read outcome).
Expected outcome file: none
```

## 2. Scope

Files allowed to change (exactly these seven):
- `docs/agents/factory.md`: "Item lifecycle" step 3, the bullet that starts "Authority starts with the issue body.", by C1 only.
- `docs/agents/factory-planning.md`: "Item lifecycle step 1: Plan and plan check", question (b), by C2 only; "Contract-grade plans and plan-check subagents", the section list, by C3 only.
- `.github/ISSUE_TEMPLATE/issue.md`: new file, content C4.
- `.agents/skills/draft-issue/SKILL.md`: new file, content C5.
- `.claude/skills/draft-issue`: new symbolic link (git mode `120000`) with target `../../.agents/skills/draft-issue`, as every other entry of `.claude/skills/` (for example `.claude/skills/plan-pr`, mode `120000` at the base).
- `AGENTS.md`: the "Skills" paragraph that starts "Five repo-owned skills", by C6 only.
- `docs/engineering/startup-budgets.md`: the fifteen `budget` values of C7, nothing else.

Paths that must not change: everything else, in particular `.github/workflows/`, `.github/ISSUE_TEMPLATE/config.yml` (not created: the blank issue option stays as GitHub sets it), `CLAUDE.md`, `skills-lock.json`, `scripts/` (including `scripts/issue-context.py` and `scripts/decision-log.py`, which recognize decisions and approvals by heading and are unchanged by outcome 4), docs/agents/factory-control.md, every other skill, and every `reads` list and `basis` string in `docs/engineering/startup-budgets.md`. No issue on GitHub is edited (AC5).

Size estimate (an estimate, 2026-12-22, from the scratch application in section 6): 7 paths; 48 added and 19 removed lines (`git diff --stat`: 12 in the skill, 1 symlink, 16 in the template, 1 in AGENTS.md, 2 in factory-planning.md, 1 in factory.md, 15 budget lines); about 4,250 bytes added. Size is reported, not enforced.

## 3. External contracts

All text is ASCII (checked by script on the scratch application, 2026-12-22). Each OLD string occurs exactly once in its file at the base commit (checked by script, `assert count == 1`, 2026-12-22). Each OLD and NEW below is the exact text between the outer four-backtick fences, with no newline at its end; a trailing space at the end of an OLD or NEW is part of it and is written here as the last character before the closing fence line.

### C1. docs/agents/factory.md "Item lifecycle" step 3, authority bullet

OLD:
````
Authority starts with the issue body. 
````
NEW:
````
Authority starts with the issue body. Of the body, only the sections headed `Outcome` or `Acceptance criteria` bind, with case ignored, each running to the next heading of its level or higher. The rest, including file and line references, option lists, examples and evidence, is context that a plan may use or set aside, and a plan may propose an approach that the body does not list. A body with neither heading is all context: the plan states the outcome it reads from the body, and approval of the plan confirms that reading. The lines this step sets in a child issue's body keep the role this step gives them. Basis: [#970](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/970). 
````
The rest of the bullet, from "An issue body or comment whose author is outside the trusted set" on, is unchanged.

### C2. docs/agents/factory-planning.md, question (b)

OLD (inside question (b), right after "file or line references in that authority are pointers to the outcome, "):
````
not a limit on the files the plan may change; 
````
NEW:
````
not a limit on the files the plan may change; where the issue body has neither an `Outcome` nor an `Acceptance criteria` heading, the check compares the plan with the outcome the plan states it read, and a reading that the body does not support, or that drops what the body asks for, is a blocking finding ([#970](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/970)); 
````

### C3. docs/agents/factory-planning.md "Contract-grade plans and plan-check subagents", section list

OLD (in "It has these sections, ... : goal and authority; scope, ..."):
````
goal and authority; 
````
NEW:
````
goal and authority, where the goal quotes the issue body's `Outcome` and `Acceptance criteria` sections or, for a body with neither ([factory.md "Item lifecycle"](factory.md#item-lifecycle) step 3), states the outcome the plan reads after the line `Outcome read from the issue:`, for approval to confirm; 
````

### C4. `.github/ISSUE_TEMPLATE/issue.md` (new file)

Content exactly as below, ending with one newline after the last line, 723 bytes. The front matter has `name` (more than 3 characters) and `about`, and no `labels`, `assignees`, `type` or `title` key.

````
---
name: Issue
about: State why, the outcome and the acceptance criteria. The plan decides what changes.
---

## Why

<!-- Context: the problem, its evidence, and any options seen. It binds nothing. A planner may use it or set it aside, and reads file and line references here as pointers, not as the work. -->

## Outcome

<!-- What is true once this issue is done, in terms a reader can check without knowing the solution. Name no file, line or code change as the work: the plan decides what changes. -->

## Acceptance criteria

<!-- A list of checks an independent reader can carry out, each with one answer. Write each unwanted outcome here too, in the negative, for example: "Existing issues are not rewritten." -->
````

### C5. `.agents/skills/draft-issue/SKILL.md` (new file)

Content exactly as below, ending with one newline after the last line, 1861 bytes.

````
---
name: draft-issue
description: Drafts a new issue for this repository in the shape of .github/ISSUE_TEMPLATE/issue.md (Why, Outcome, Acceptance criteria). Use when drafting, writing or opening an issue.
---

You draft one issue in the shape that `.github/ISSUE_TEMPLATE/issue.md` sets, the template GitHub offers a human who opens an issue, so agents and humans write the same three parts. A planner treats only the `Outcome` and `Acceptance criteria` sections as binding and the rest as context (docs/agents/factory.md "Item lifecycle" step 3); the plan, not the issue, decides what changes.

## Steps

1. Check the work against AGENTS.md GOVERNANCE "Scope". Where docs/agents/factory.md, or a file that counts as part of it, sets lines an issue body holds, as for a child issue of a split (docs/agents/factory.md "Item lifecycle" step 3) or a `Retrospective:` issue (docs/agents/factory-control.md "Plan approval", "Failure review"), that rule wins and this skill fills what it leaves open. Done when the work is in scope and you know which rule, if any, sets lines of the body.
2. Read `.github/ISSUE_TEMPLATE/issue.md` on `main`. Write the body under its three headings, in its order, replacing each comment with text. Put the problem and its evidence, with any files, lines, runs and options, under `Why`, each read in this session (AGENTS.md GOVERNANCE "Truth and verification"). Done when `Outcome` and `Acceptance criteria` name no file, line or code change as the work, and every claim under `Why` has a source you have read.
3. Show the draft, or post it when asked to open the issue, under AGENTS.md "GitHub issues and pull requests". Leave `ready-for-agent` and every other approval label to Hari (AGENTS.md "Skills"). Rewrite no existing issue into this shape. Done when the draft is shown or the issue exists with no approval label you added.
````

Contract points the implementer keeps exactly: the frontmatter `name` and `description`; the three steps; the template path.

### C6. AGENTS.md "Skills"

Two replacements in the paragraph that starts "Five repo-owned skills":

OLD 1:
````
Five repo-owned skills
````
NEW 1:
````
Six repo-owned skills
````
OLD 2:
````
`implement-plan`, and `control-session`.
````
NEW 2:
````
`implement-plan`, `control-session`, and `draft-issue`.
````
AGENTS.md grows from 14,043 to 14,057 bytes, under the 14,085-byte limit of `scripts/docs-rules.mjs` line 7.

### C7. Startup budgets (`docs/engineering/startup-budgets.md`)

Only the `budget` value of each cell changes, in the order the file holds them (the order of `measure`). C1 adds 669 bytes to docs/agents/factory.md, C2 and C3 add 633 bytes to docs/agents/factory-planning.md, and C6 adds 14 bytes to AGENTS.md. Literal values from `python3 -I scripts/startup-bytes.py measure --rev HEAD` on a scratch commit that applied C1 to C6 to the base commit (2026-12-22):

| Cell | Base | New | Delta |
|---|---|---|---|
| planning, claude-code | 93750 | 95066 | 1316 |
| planning, codex | 88280 | 89596 | 1316 |
| planning, antigravity | 93950 | 95266 | 1316 |
| plan-check, claude-code | 87066 | 88382 | 1316 |
| plan-check, codex | 87218 | 88534 | 1316 |
| plan-check, antigravity | 86019 | 87335 | 1316 |
| implementation, claude-code | 101823 | 102506 | 683 |
| implementation, codex | 96353 | 97036 | 683 |
| implementation, antigravity | 102023 | 102706 | 683 |
| cold-review, claude-code | 50906 | 50920 | 14 |
| cold-review, codex | 50100 | 50114 | 14 |
| cold-review, antigravity | 50100 | 50114 | 14 |
| control-session, claude-code | 84647 | 85330 | 683 |
| control-session, codex | 79177 | 79860 | 683 |
| control-session, antigravity | 84847 | 85530 | 683 |

If `main` has moved and changed a counted file or a budget before this pull request is built, "Base" is the budget at the pull request's merge base and "New" is that value plus the "Delta" here. The invariant is the delta, not the absolute value (R7).

## 4. Requirements

- R1. WHEN the pull request merges THEN docs/agents/factory.md contains NEW of C1 once and OLD of C1 only as its prefix, and the rest of the file is unchanged.
- R2. WHEN the pull request merges THEN docs/agents/factory-planning.md contains NEW of C2 and NEW of C3 once each, and the rest of the file is unchanged.
- R3. WHEN the pull request merges THEN `.github/ISSUE_TEMPLATE/issue.md` exists with content byte-for-byte equal to C4, and no other file exists under `.github/ISSUE_TEMPLATE/`.
- R4. WHEN the pull request merges THEN `.agents/skills/draft-issue/SKILL.md` exists with content byte-for-byte equal to C5, and `.claude/skills/draft-issue` is a git symbolic link (mode `120000`) whose target is `../../.agents/skills/draft-issue`.
- R5. WHEN the pull request merges THEN AGENTS.md contains NEW 1 and NEW 2 of C6 once each and neither OLD, and the rest of AGENTS.md is unchanged.
- R6. WHEN `python3 -I scripts/startup-bytes.py check --rev HEAD` runs on the pull request head THEN it prints `startup-bytes: PASS 15 cells`, and each `budget` equals the measured value.
- R7. WHEN any cell's measured value differs from its merge-base budget by other than the C7 delta THEN the implementer does not set the budget to match; it stops (section 14), because the difference means a contract was not applied byte for byte or another counted file changed.
- R8. WHEN the diff against the merge base is listed THEN it names exactly the seven paths of section 2.
- R9. WHEN C4 and C5 are searched THEN neither sets or applies a label: C4's front matter has no `labels` key, and the only sentence of C5 that names a label leaves `ready-for-agent` and every other approval label to Hari (AC6).
- R10. WHEN the headings of C4 are listed THEN they are exactly `## Why`, `## Outcome`, `## Acceptance criteria`, in that order, so that a body written from it has both headings C1 recognizes.

## 5. Invariants and safety rules

- Outcome 4: the recognition of `## Decision`, `## Approval` and `## Control action` comments in "Item lifecycle" step 3 is unchanged; C1 is inserted before it and changes none of its words.
- C1 changes no approval given before the merge, and no approved item plan: an item plan approved with `ready-for-agent` (step 2) and a contract-grade plan approved under step 3 keep their approval. C1 applies to plans written or revised after the merge.
- The lines that docs/agents/factory.md "Item lifecycle" step 3 sets in a child issue's body (`Parent items:`, `Split entry:`, `Predecessor PRs:`) keep their role; C1 says so.
- AGENTS.md GOVERNANCE rules bind whatever an issue says; C1 makes no part of an issue outrank them. An issue whose author is outside the trusted set of AGENTS.md hard safety rule 12 is still never authority.
- AC5: the pull request and the skill edit no existing issue; C5 step 3 says "Rewrite no existing issue into this shape."
- AC6: no file in the pull request applies a label; `ready-for-agent` stays Hari's (AGENTS.md "Skills").
- The skill restates no stop, cap or gate rule; it cites by file and section, as AGENTS.md "Skills" requires of repo-owned skills.
- No `reads` entry, `basis` string, role, tool or skill path in `docs/engineering/startup-budgets.md` changes; the new skill and template are not startup reads of any cell.
- No rule text is deleted from a file that a cell of `docs/engineering/startup-budgets.md` lists under `reads`: C1 to C3 and C6 only add words or replace one list word, so plan-check question (f) has nothing to judge.
- ASCII punctuation only (AGENTS.md "Writing standards").
- Standing fixture rule (plan-pr "Plan rules" rule 2). When an existing test's fixture is rejected by a new check, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it; the cold review and Codex review check each listed change. Basis: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2. This plan adds no check in code, so no fixture is expected to change; `npm run test:docs` passed unchanged on the scratch application.

## 6. Test map

All literal values below were produced on 2026-12-22 by applying C1 to C7 to a scratch worktree of the base commit outside this checkout (`/tmp`), committed there as `4cc87876084a0e67ed0cfe0c5006f860d68d6ae0`.

- T1 (R1, R2, R5). A script counts, at HEAD: NEW of C1 in docs/agents/factory.md `1`; NEW of C2 and NEW of C3 in docs/agents/factory-planning.md `1` each; NEW 1 and NEW 2 of C6 in AGENTS.md `1` each, OLD 1 and OLD 2 `0`. `git diff <merge base> HEAD -- docs/agents/factory.md docs/agents/factory-planning.md AGENTS.md` shows exactly 4 removed and 4 added lines (factory.md 1 and 1, factory-planning.md 2 and 2, AGENTS.md 1 and 1). `wc -c AGENTS.md` gives `14057` when AGENTS.md at the merge base is 14,043 bytes; otherwise the merge-base size plus 14.
- T2 (R3, R10). `git show HEAD:.github/ISSUE_TEMPLATE/issue.md | wc -c` gives `723`, and a byte comparison with C4 as pinned in this plan file at its commit gives no difference. `git ls-tree --name-only HEAD .github/ISSUE_TEMPLATE/` prints only `.github/ISSUE_TEMPLATE/issue.md`. `grep '^#' .github/ISSUE_TEMPLATE/issue.md` prints exactly `## Why`, `## Outcome`, `## Acceptance criteria`.
- T3 (R4). `git show HEAD:.agents/skills/draft-issue/SKILL.md | wc -c` gives `1861`, and a byte comparison with C5 gives no difference. `git ls-files -s .claude/skills/draft-issue` shows mode `120000`; `git cat-file -p HEAD:.claude/skills/draft-issue` prints `../../.agents/skills/draft-issue`.
- T4 (R9). `grep -c -i '^labels' .github/ISSUE_TEMPLATE/issue.md` prints `0`. `grep -n -i 'label' .agents/skills/draft-issue/SKILL.md` prints exactly one line, step 3's, which contains "Leave `ready-for-agent` and every other approval label to Hari". The boundary: `grep -c -i 'apply' .agents/skills/draft-issue/SKILL.md` prints `0`.
- T5 (R6, R7). `python3 -I scripts/startup-bytes.py measure --rev HEAD` gives the "New" column of C7 (or merge-base budget plus delta under C7's last paragraph); `python3 -I scripts/startup-bytes.py check --rev HEAD` prints `startup-bytes: PASS 15 cells` and exits 0.
- T6 (R8). `git diff --name-only $(git merge-base origin/main HEAD) HEAD` prints exactly the seven paths of section 2.
- T7 (section 5). A script that reports any byte above 127 in the added lines of the seven paths. Expected: none.
- T8 (section 5). `npm run check:docs` prints `no issues found` for `.agents/skills/draft-issue/SKILL.md`, `.github/ISSUE_TEMPLATE/issue.md`, `AGENTS.md`, `docs/agents/factory.md`, `docs/agents/factory-planning.md` and `docs/engineering/startup-budgets.md` (the scratch run printed exactly this; its 5 warnings are in other files, unchanged from the base). `npm run test:docs` passes (scratch run: `pass 38`, `fail 0`).
- T9 (section 5). `python3 -I -m unittest discover -s scripts/tests -p test_startup_bytes.py` passes unchanged (scratch run: `OK`).
- T10 (AC1 to AC3, walk-through). The implementer applies C1 to C3 by reading them to three bodies and records the result in the PR description: (i) the original #966 body (read R5): all context, an `Outcome read from the issue:` line as in section 1's worked example, and the file references treated as context; (ii) the #970 body: `Outcome` and `Acceptance criteria` bind, its `Why` (which lists earlier options) is context, so an approach outside that list is allowed; (iii) a body with no headings, for example "Plan checks are slow.": all context, and the plan states its reading for approval to confirm. This is rule text applied by a reader, not a test that runs code; the cold review checks the walk-through against C1 to C3.

## 7. Deployment assumptions

- D1. GitHub offers `.github/ISSUE_TEMPLATE/issue.md` in the template chooser of the new-issue page once it is on the default branch. Source: GitHub Docs, "About issue and pull request templates" ("Issue templates are stored on the repository's default branch, in a hidden `.github/ISSUE_TEMPLATE` directory"; templates "need a *.md* extension"; "valid `name:` and `about:` keys in the YAML frontmatter") and "Configuring issue templates for your repository" ("The template name must be more than 3 characters"; "Once these changes are merged into the default branch, the template will be available for contributors to use when they open new issues"), read 2026-12-22 with the fetch tool. How the evidence was taken: documentation only; no live run, on no connection, idle. This is a GitHub service behaviour, not an assumption about a deployed container, image, chart or runtime of this repository, and C4 follows each documented requirement. After merge, `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/community/profile` is expected to report a non-null `files.issue_template`; the implementer's completion comment records that read. A null there is a finding for Hari, not a reason to change C4 in this pull request.

No other deployment assumption: the rest is rule text, a skill file, a symlink and budget numbers.

## 8. Acceptance commands

- A1. T1, T2, T3 and T4. Evidence: counts, byte sizes, empty comparisons, mode and target, headings, grep lines.
- A2. T5 and T6. Evidence: `measure` table, `startup-bytes: PASS 15 cells`, the seven paths.
- A3. T7, T8 and T9. Evidence: no non-ASCII byte; `no issues found` for the six Markdown files; `fail 0`; unit tests pass.
- A4. T10. Evidence: the three walk-throughs in the PR description.
- A5. Hosted `.NET verification` on the pull request head. Evidence: success. Its job `dotnet-verification` runs `python3 -I scripts/startup-bytes.py check --rev HEAD` (`.github/workflows/dotnet-verification.yml` lines 332 to 333 at the base).
- A6. After merge, the D1 read. Evidence: the `files.issue_template` value, recorded in the completion comment.

## 9. Sources

No Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour is relied on, so plan rule 1 has nothing to verify. GitHub's issue-template behaviour (D1) was read with the fetch tool:
- https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/configuring-issue-templates-for-your-repository (sections "Creating issue templates", "Creating issue forms", "Configuring the template chooser"), read 2026-12-22.
- https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/manually-creating-a-single-issue-template-for-your-repository (served as "About issue and pull request templates", section "Issue templates"), read 2026-12-22.
- Skill discovery (section 1): https://code.claude.com/docs/en/skills and https://learn.chatgpt.com/docs/build-skills, as quoted in revision 2 and its plan checks [7940745534](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/970#issuecomment-7940745534) and [7940981564](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/970#issuecomment-7940981564), read 2026-12-22. Not re-read in this revision; they support section 1 and Q2 only, and no contract depends on them.

Repository sources, at base `3705a8f2ab8dc0f434364c31af5f1abb55d736d1`:
- docs/agents/factory.md "Item lifecycle" step 3 (the authority bullet; child issue lines; plan selection), "Authority reads" (the issue body is read in full), "Outcome responsibility".
- docs/agents/factory-planning.md "Item lifecycle step 1: Plan and plan check" (questions (b) and (f)) and "Contract-grade plans and plan-check subagents" (section list).
- docs/agents/factory-control.md "Plan approval" (reserved item 2; approval conditions 1 and 2; "Failure review").
- docs/agents/factory-merge-autonomy.md "Merge autonomy" (rows G1 and H2).
- AGENTS.md "Skills", "GitHub issues and pull requests", GOVERNANCE "Scope", "Truth and verification", hard safety rule 12.
- `scripts/docs-rules.mjs` line 7 (`agentsMaxBytes = 14085`); `scripts/check-docs.mjs` lines 11 to 18 (every tracked `.md` outside locked skills is scanned, so C4 and C5 are).
- `docs/engineering/startup-budgets.md` (cells, reads, budgets); `scripts/startup-bytes.py` (`measure`, `check`).
- `.github/workflows/dotnet-verification.yml` jobs `scope-gate` (lines 15 to 34), `dotnet-verification` step "Check startup read budgets" (lines 332 to 333), `codex-review-gate` (line 423); `scripts/docs-skip-gate.py` lines 136 to 138 (only root docs and `docs/**/*.md` count as docs).
- docs/agents/antigravity.md line 32 (Antigravity loads `.agents/skills/`).
- `.claude/skills/plan-pr` (symlink mode `120000`, the pattern C5's link follows).
- Issue #966 body (read R5) and issue #970 body (read R1).

## 10. Plan-check answers

(a) Effort that scales with a number unknown at planning time: none. The pull request edits and adds seven paths with pinned text.

(b) Stricter or broader than the authority. The binding authority is the #970 `Outcome` and `Acceptance criteria` (section 1).
- Broader in one place: `docs/engineering/startup-budgets.md` changes, which no outcome names, because route (d)1 fails without it.
- C2 (plan-check question (b) checks a read outcome) is not named by the outcome. It serves outcome 2: "approval of the plan confirms that reading" needs a reading an approver can trust, and the plan check is the existing independent step before approval. It adds a blocking finding only for a plan with a read outcome. If Hari reads it as a broadening, it can be dropped without touching the rest; Q3 asks.
- C1's heading recognition (case ignored; a section runs to the next heading of its level or higher) and the child-issue sentence are precision the outcome leaves open, not new scope. One choice in it: a body with only one of the two headings has that section bind and the rest as context, and is not read as all context; the plan then quotes that one section and states no read outcome. Outcome 2 covers a body "without a labelled Outcome and Acceptance criteria", which can also be read as a body missing either one; this plan reads it as missing both, because a section the author labelled should bind. Hari can choose the other reading at approval, which would change C1's sentence "A body with neither heading is all context". The child-issue sentence keeps step 3's existing rules working.
- The skill (C5) and its AGENTS.md list entry (C6) are the agent half of AC4's "same source"; the template (C4) is that source.
- Narrower: none. Outcome 2's "approval of the plan confirms that reading" is applied to every approval route as written; whether a control-session approval may confirm a reading is Q1.

(c) Dependencies neither on `main` nor in the pull request: D1 (GitHub's template chooser), covered by documentation and a post-merge read (section 7).

(d) Routes, at `3705a8f2ab8dc0f434364c31af5f1abb55d736d1`:
1. `.NET verification`, job `dotnet-verification`, step "Check startup read budgets" (`.github/workflows/dotnet-verification.yml` lines 332 to 333): accepts the change only with C7, set from `measure` output on the applied text (T5; scratch `check` passed).
2. `.NET verification`, other jobs: the scope gate (job `scope-gate`, lines 15 to 34) runs `scripts/docs-skip-gate.py`, which counts only root docs and `docs/**/*.md` as documentation (lines 136 to 138); `.agents/skills/...`, `.claude/skills/...` and `.github/ISSUE_TEMPLATE/...` make this pull request not docs-only, so every job runs. The change touches no file those jobs build. Live fact (read R3): `.NET verification` run 51029517323 (`merge_group`) on the base commit concluded `success`; push run 51031971040 on the same commit was `in_progress` at the read.
3. `Codex review gate` (job `codex-review-gate`, line 423; docs/agents/factory-merge-autonomy.md row G1): accepts once no unresolved P0 or P1 finding remains; a judgement in what Codex finds, so not a route beyond the job running.
4. `docs-advisory.yml` (`npm run test:docs`, `npm run check:docs`): advisory; T8 shows no issue in the six Markdown files.
5. Later steps: every later planning, plan-check, implementation and control session reads step 3 with C1, and every plan check answers (b) with C2. Both are rule text read by sessions; no script parses them. `scripts/issue-context.py` and `scripts/decision-log.py` select decision and approval comments by heading and are unaffected (outcome 4). GitHub's new-issue page is D1.

(e) Inputs of each check the plan defines.
- C1 (which parts of a body bind). Inputs: the body's headings and sections (the data judged) and the fixed heading texts `Outcome` and `Acceptance criteria` from the rule text. The rule's expected headings come from the rule, not from the body. A body cannot make other text binding by its own words: only those two headings bind, and a body that claims elsewhere that its other text binds is context under C1. T10 (ii) and (iii) show the two cases.
- C2 (plan-check question (b) for a read outcome). Inputs: the plan's `Outcome read from the issue:` text (the data judged) and the issue body read by the checker from GitHub, an independent source. The checker does not take the body from the plan.

(f) The plan deletes no rule text from a file that a cell of `docs/engineering/startup-budgets.md` lists under `reads` at the base: C1 to C3 add text and C6 replaces the word "Five" and the list's last item. Answer: none.

## 11. Open questions for Hari

- Q1. May an approval other than Hari's confirm an outcome a plan read from an issue with no `Outcome` or `Acceptance criteria` heading? Outcome 2 says "approval of the plan confirms that reading" without naming who approves. Today two approvals other than Hari's exist for a plan that docs/agents/factory-control.md "Plan approval" does not reserve to Hari: the control session's, under that section, and standing approval under docs/agents/factory-implementation.md "Standing approval", where a check subagent's `Blocking findings: none` approves the plan with no `## Approval` comment.
  - Option A (recommended; this plan as written): yes, unchanged. Any approval that the existing rules allow confirms the reading. C2 makes the independent plan check compare the reading with the body first, and the control session and standing approval both approve only with `Blocking findings: none`; under standing approval that check is the only reader of the reading before implementation.
  - Option B: reserve to Hari every plan revision that carries `Outcome read from the issue:`. This adds a reserved item to docs/agents/factory-control.md "Plan approval" (a new file in scope, and one more Hari touchpoint per such plan). Standing approval never approves a reserved plan (docs/agents/factory-implementation.md "Standing approval"), so B closes both routes. Its case: #970 exists because a planning session misread an issue; under option A an agent (the control session, or the plan check under standing approval) confirms another agent's reading of what Hari meant, and every issue opened before this change has no headings.
  Recommendation: option A, because C2 puts an independent check on every reading, and existing issues are mostly planned already. B is the safer choice if Hari wants every inferred outcome in front of him.
- Q2. How do agents find the shared shape? AC4 needs "the same source"; the authorities leave the route open.
  - Option A (recommended; this plan as written): the `draft-issue` skill pointing at the template, plus the 14-byte list edit C6, inside the AGENTS.md limit. Weakness (section 1): no always-loaded rule names the skill; under Codex defaults only its name is listed, and Antigravity's matching is not verified. The reading side does not depend on it.
  - Option B: option A plus an always-loaded AGENTS.md line such as `` - Draft issues with the `draft-issue` skill. `` (45 bytes with its newline). AGENTS.md would be 14,102 bytes, so Hari would raise the limit in `scripts/docs-rules.mjs` line 7 and docs/engineering/documentation-checks.md, and every budget would rise by 45 more bytes. A revision would pin the values.
  Recommendation: option A. It meets AC4 within the limit Hari set; B can follow if drafted issues show agents miss the skill.
- Q3. Keep C2 (plan-check question (b) compares a read outcome with the body, blocking when unsupported)? Section 10 (b) explains why the plan includes it; it is the one rule change no outcome names directly. Recommendation: keep it, because without it the reading that approval confirms has no independent check.

## 12. Live facts and reads

Reads made on 2026-12-22 by the planning session:
- R1. `python3 scripts/issue-context.py catchup --issue 970 --role planning` (exit 0, complete): issue body `updated_at` 2026-12-22T10:25:17Z; 13 comments on #970 and linked comment 7863985122 on #854; event 40225116013.
- R2. `python3 scripts/decision-log.py --issue 970` (exit 0): approval 7944438277 and decisions 7946739244 and 7947093641, none carrying `Confirmation: thumbs-up required`.
- R3. `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs?head_sha=3705a8f2ab8dc0f434364c31af5f1abb55d736d1`: run 51029517323 (`.NET verification`, `merge_group`, created 2026-12-22T10:04:58Z) `completed`/`success`; run 51031971040 (`.NET verification`, `push`, created 2026-12-22T10:17:15Z) `in_progress`. Live fact, as of run 51029517323: the base commit passes `.NET verification`. The YamlDotNet failure of revisions 1 and 2 no longer applies.
- R4. `git ls-remote origin 'refs/heads/claude/970*'`: `claude/970-plan` at `95cbba85` (revision 2) and `claude/970-draft-issue-skill-5e4c31` (PR 973's branch, closed unmerged).
- R5. `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/issues/966` and the GraphQL fields `lastEditedAt` (null) and `userContentEdits.totalCount` (0) of issue 966, created 2026-12-21T21:21:36Z: the body read is the original text. Its headings are `Evidence from #826`, `Proposed changes` and `Related`; a case-insensitive search for an `Outcome` or `Acceptance` heading finds `0`.

## 13. Deferred work

None.

## 14. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope of this plan. In particular it stops when: an OLD string of C1, C2, C3 or C6 does not occur exactly once on `main`; AGENTS.md after C6 would exceed the limit in `scripts/docs-rules.mjs`; any cell differs from its merge-base budget by other than its C7 delta (R7); any test of section 6 gives a value other than its literal expected value; or a required check fails for a cause the plan does not cover.

## Changes since revision 3

Applied from [plan check 7947586065](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/970#issuecomment-7947586065); none is design-changing under docs/agents/factory-planning.md step 1, so that check still covers this revision:
- Finding 4 (`apply in revision`): Q1 in section 11 now names standing approval as well as the control session, with the check's four literal replacements. Q1 keeps its options and recommendation; no gate, contract, requirement, scope or policy value changes.
- Non-blocking finding: the reading list adds `.agents/skills/plan-pr/SKILL.md` "Plan rules" and `.github/workflows/docs-advisory.yml`. `.claude/skills/plan-pr` is a symlink that `scripts/doc-section.py` cannot print; its mode and target are cited in section 2.
- Question (b) note: section 10 (b) now names the one-heading choice of C1 as a choice for Hari to see. C1's text is unchanged.

## Changes since revision 2

Revision 2 planned the previous body of #970: a writing-side skill only. Decision 7946739244 withdrew its approval and closed PR 973, and the body was rewritten. This revision plans the new body:
- New: C1 (factory.md authority bullet: only `Outcome` and `Acceptance criteria` bind; a body without them is context and the plan states its reading), C2 (plan-check question (b) checks a read outcome), C3 (the goal quotes the binding sections or states `Outcome read from the issue:`), C4 (the GitHub issue template, the one source of the shape).
- Changed: the `draft-issue` skill (C5) is now a short pointer to the template with three steps, replacing revision 2's own four-section shape and example. C6 is revision 2's C2, unchanged in text. C7 has new values.
- Removed: revision 2's outside prerequisite (YamlDotNet), resolved on `main` (R3), and revision 2's Q1, replaced by Q2 in the new context.
- Base commit moved from `c0698b9a` to `3705a8f2ab8dc0f434364c31af5f1abb55d736d1`.

## Reading list

```reading-list
base 3705a8f2ab8dc0f434364c31af5f1abb55d736d1
change docs/agents/factory.md
change docs/agents/factory-planning.md
change .github/ISSUE_TEMPLATE/issue.md
change .agents/skills/draft-issue/SKILL.md
change .claude/skills/draft-issue
change AGENTS.md
change docs/engineering/startup-budgets.md
section docs/agents/factory.md heading Item lifecycle
section docs/agents/factory.md heading Authority reads
section docs/agents/factory.md heading Outcome responsibility
section docs/agents/factory-planning.md heading Item lifecycle step 1: Plan and plan check
section docs/agents/factory-planning.md heading Contract-grade plans and plan-check subagents
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-merge-autonomy.md heading Merge autonomy
section AGENTS.md heading Skills
section AGENTS.md heading GitHub issues and pull requests
section AGENTS.md heading Scope
section AGENTS.md heading Truth and verification
section AGENTS.md heading Hard safety rules
section scripts/docs-rules.mjs lines 1-12
section scripts/check-docs.mjs lines 1-20
section docs/engineering/startup-budgets.md lines 1-80
section .github/workflows/dotnet-verification.yml lines 15-34
section .github/workflows/dotnet-verification.yml lines 330-335
section .github/workflows/dotnet-verification.yml lines 423-430
section scripts/docs-skip-gate.py lines 130-140
section docs/agents/antigravity.md line 32
section .agents/skills/plan-pr/SKILL.md heading Plan rules
section .github/workflows/docs-advisory.yml lines 1-40
section scripts/startup-bytes.py lines 1-20
section docs/engineering/documentation-checks.md heading Contract
section scripts/decision-log.py lines 1-30
section scripts/issue-context.py lines 1-30
```
