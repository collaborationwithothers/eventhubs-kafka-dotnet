Revision: 2

# draft-issue-skill: a repo-owned skill for drafting issues as problem, outcome and acceptance criteria

This plan covers one pull request, `draft-issue-skill`. It adds a sixth repo-owned skill, `draft-issue`, that tells an agent drafting an issue for this repository to state the problem with its evidence, the outcome wanted, acceptance criteria and what is out of scope, and to name no file, line or code change as the work to do. AGENTS.md "Skills" gains the skill's name in its list of repo-owned skills, and the fifteen startup read budgets rise by the 14 bytes that edit adds.

## 1. Goal and authority

Goal. Meet the outcome and acceptance criteria of the issue body of #970: an agent asked to draft an issue has one skill to follow; following it produces the four parts; applied to the original text of #966 it produces an issue whose outcome names no file or line; nothing in it applies `ready-for-agent` or any other approval label.

Authority, in creation order (docs/agents/factory.md "Item lifecycle" step 3):
- The issue body of #970 (author `haripraghash-bot`, `MEMBER`, `updated_at` 2026-12-22T06:50:47Z). It cites [#966 decision 7939666414](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/966#issuecomment-7939666414) point 1 as evidence and states that the decision binds only #966; this plan uses it as the basis of the skill's rule through the #970 body, not as authority of its own.
- `ready-for-agent` applied by `haripraghash` at 2026-12-22T06:50:47Z (event 40225116013), with no `unlabeled` event; tool named by `haripraghash` in [comment 7940312478](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/970#issuecomment-7940312478) (`Tool: Claude Code`).
- No `## Decision` or `## Approval` comment exists on #970 (`python3 scripts/decision-log.py --issue 970`, exit 0, "No decision or approval comments", run 2026-12-22).
- [Control action 7940371256](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/970#issuecomment-7940371256) started this planning session. It is evidence, not authority, and records no engineering choice. It states that the choice among the issue's options is for Hari; this plan therefore puts that choice to Hari as Q1.

Approval route. This plan is reserved to Hari under docs/agents/factory-control.md "Plan approval" reserved item 2: every file in section 2 matches row H2 (`/AGENTS.md`, `/docs/engineering/`, `/.*/`) of the class table in docs/agents/factory-merge-autonomy.md "Merge autonomy". AGENTS.md "Skills" also makes adding a skill a governance change for Hari. The pull request is a Hari-only merge (AGENTS.md GOVERNANCE "Merge rule"). Open question Q1 also needs Hari.

Recommendation among the options the issue lists (decided by Hari under Q1, not here). The issue's "Options seen (not decided)" gives three. The issue body itself records why the two pinned third-party skills fail its own criteria: `to-spec` applies `ready-for-agent` itself (fails acceptance criterion 3, and AGENTS.md "Skills" bars editing a pinned skill to remove that), and `github-issue-writing` has a "Proposed Solution" section (fails "names no files, lines or code changes as the work to do"). That leaves a repo-owned rule or skill. This plan is written for a skill, not a rule in a docs/ file, and recommends it for one measured reason: a rule in a file read on demand needs a pointer in AGENTS.md for agents to find it, and AGENTS.md is 14,043 bytes against the 14,085-byte limit of `scripts/docs-rules.mjs` line 7 (set by Hari's decisions cited in docs/engineering/documentation-checks.md line 17). The shortest pointer drafted, the bullet `` - Draft issues with the `draft-issue` skill. ``, is 45 bytes with its newline (counted by script, 2026-12-22), which exceeds the 28 bytes left once the 14-byte list edit of C2 is in. How each tool finds a skill (sources in section 9). Claude Code loads "a listing of skill names and descriptions into context", and "Claude uses [the description] to decide when to apply the skill" (code.claude.com/docs/en/skills, read 2026-12-22); it reads project skills from `.claude/skills/<skill-name>/SKILL.md` and supports a symlinked skill folder there. Codex scans `.agents/skills` up to the repository root, but "Starting in 0.176.0, the default list includes only names and locations"; "By default, the model can select a skill when its `name` matches your task", and a skill can be named explicitly; descriptions return only with `omit_skill_descriptions = false` under `[features]` in the user's `~/.codex/config.toml`, which this repository does not set (learn.chatgpt.com/docs/build-skills, read 2026-12-22). So under Codex defaults, discovery rests on the name `draft-issue`, which names the task. Antigravity loads `.agents/skills/` natively (docs/agents/antigravity.md line 32); whether it lists descriptions is not verified. The cost of option A: no always-loaded rule tells an agent to use the skill. Claude Code matches it by description; Codex by its name only; Antigravity unverified. An agent whose task wording does not match can draft an issue without it. Adding such a rule would need Hari to raise the AGENTS.md limit; Q1 option B covers that.

Outside prerequisite, found while planning. `.NET verification` on `main` at the base commit fails since 2026-12-22T06:22Z for a cause outside this plan: NuGet restore stops on `error NU1903: Warning As Error: Package 'YamlDotNet' 18.1.0 has a known high severity vulnerability` (section 12, reads R3 and R4). This pull request is not docs-only (section 10 (d)2), so its `.NET verification` runs every .NET job and fails the same way until `main` is fixed. Evidence: run 50989567540, job 157416731875, log lines 200 to 206. Required action: a fix to the YamlDotNet version on `main`, a build-file change on a Hari-only path that is outside this plan's scope. It cannot be completed in this pull request. Responsible: the control session of #970 raises it to Hari, who decides the fix and its issue. Gate it blocks: the merge of this pull request (route (d)2), not its implementation or review.

## 1a. Plan template

```
Item: #970, governance change: a skill for drafting issues (no scenario)
Hypothesis: none (no scenario)
Decision rules: none
Configurations: none
Fault injected: none
Measures: none
Repeats: none
Repeat timeline: not applicable (no scenario configuration, load or member window changes)
Harness changes needed: none
Enforced checks: none in code. Rule text: the skill's "Outcome test" (C1), applied by the drafting agent.
Expected outcome file: none
```

## 2. Scope

Files allowed to change (exactly these four):
- `.agents/skills/draft-issue/SKILL.md`: new file, content C1.
- `.claude/skills/draft-issue`: new symbolic link (git mode `120000`) with target `../../.agents/skills/draft-issue`, as every other skill entry of `.claude/skills/` at the base commit (for example `.claude/skills/plan-pr`, mode `120000`).
- `AGENTS.md`: the "Skills" paragraph that starts "Five repo-owned skills" (line 104 at the base commit), by C2 only.
- `docs/engineering/startup-budgets.md`: the fifteen `budget` values of C3, nothing else.

Paths that must not change: everything else, in particular `skills-lock.json` (the skill is repo-owned, so AGENTS.md "Skills" excludes it from the lock), `scripts/`, `.github/`, `CLAUDE.md`, `docs/agents/`, `.codex/`, every other skill, and every `reads` list and `basis` string in `docs/engineering/startup-budgets.md`.

Size estimate (an estimate, 2026-12-22, from the scratch application in section 6): 4 files; 73 added and 16 removed lines (56 in the new skill, 1 symlink, 1 in AGENTS.md, 15 budget lines); about 4,600 bytes added. Size is reported, not enforced.

## 3. External contracts

All text is ASCII (checked by script on the scratch application, 2026-12-22).

### C1. `.agents/skills/draft-issue/SKILL.md` (new file)

The file's content is exactly the text between the outer four-backtick fences below, ending with one newline after the last line, 4,580 bytes in all.

````
---
name: draft-issue
description: Drafts a new issue for this repository as a problem, an outcome and acceptance criteria, leaving the choice of files to the plan. Use when asked to draft, write or open an issue.
---

You draft one issue. It states what is wrong, what must become true, and how a reader checks it. The work to do stays with the contract-grade plan, which decides which files change (docs/agents/factory-planning.md "Contract-grade plans and plan-check subagents"). Basis: [#966 decision 7939666414](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/966#issuecomment-7939666414) point 1 and [#970](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/970).

## Steps

1. Check the work against AGENTS.md GOVERNANCE "Scope". Where docs/agents/factory.md, or a file that counts as part of it, sets what an issue's body holds, as for a child issue of a split (docs/agents/factory.md "Item lifecycle" step 3) or a `Retrospective:` issue (docs/agents/factory-control.md "Plan approval", "Failure review"), that rule wins and this skill fills only what it leaves open. Done when the work is in scope and you know which rule, if any, sets the body.
2. Gather the evidence: the runs, comments, files and lines where the problem shows. Read each one in the same session (AGENTS.md GOVERNANCE "Truth and verification"). Done when every claim in the problem has a source you have read.
3. Write the title and body under "Issue body" below. Done when the body has the four required sections in order and passes the outcome test below.
4. Show the draft, or post it when asked to open the issue, under AGENTS.md "GitHub issues and pull requests". Leave `ready-for-agent` and every other approval label to Hari (AGENTS.md "Skills"). Done when the draft is shown or the issue exists with no label you added.

## Issue body

Title: the problem or the outcome, in plain words.

Required sections, in this order, with these headings:

1. `## Problem`: what is wrong now, with its evidence. Evidence may cite the files, lines, runs and comments where the problem shows.
2. `## Outcome wanted`: what holds once the problem is solved, in terms a reader can check without knowing the solution.
3. `## Acceptance criteria`: a list. Each item is a check an independent reader can carry out and get one answer from.
4. `## Out of scope`: what the issue does not ask for.

Optional sections, after them: `## Options seen (not decided)`, naming approaches and their trade-offs, and `## Related`, with links.

Outcome test: `## Outcome wanted` and `## Acceptance criteria` describe states and checks, and name no file path, line number or code change as the work to do. Write "a plan check reports a broadened scope as blocking", not "edit line 7 of the planning rules". File and line references belong in `## Problem` as evidence; a planning session reads them as pointers, not as a limit on scope.

## Example

The original body of #966 listed "Proposed changes", each naming a file and line to edit. Drafted with this skill:

```markdown
Title: Plan checks miss plans that exceed their authority and rules that break when moved

## Problem

- The first independent check of the #826 `claude-md-slim` plan, revision `r2` (comment 7923691723), reported `Blocking findings: none`. A second check (comment 7926688033) found two blocking defects that the first missed.
- Defect 1: the plan moved `## Task tracking` (lines 50 to 59 of `CLAUDE.md` at commit `4d3da7bf`, the plan's base) to a file read on demand. Its rule 1 (line 54 there) requires `TaskCreate` before any other tool call except the one that loads the task tools, and reading the on-demand file is itself such an earlier tool call.
- Defect 2: the plan restated #826 decision 7612631237 point 6 ("Claude-only rules that only some roles need") as "Claude-only operational rules". The restatement dropped the role test and moved a section that every spawning role needs.

## Outcome wanted

An independent plan check reports as blocking a plan that goes beyond what its authorizing decisions approve, including a restatement that drops a qualifier. It also reports, as blocking, a rule that a plan moves out of a file read at startup when sessions can no longer obey it after the move, and states what the move costs each role that needs the rule.

## Acceptance criteria

- A check that follows the new rules, given the #826 `r2` plan and its authority, reports both defects above as blocking findings.
- A check of a plan that moves no rule and stays within its authority reports neither finding.

## Out of scope

- Revising the #826 plan.
- Changing how plans are approved.
```
````

Contract points the implementer keeps exactly: the frontmatter `name` (`draft-issue`) and `description`; the four required headings `## Problem`, `## Outcome wanted`, `## Acceptance criteria`, `## Out of scope` and their order; the two optional headings; the outcome test; and the example's text, which T3 measures.

### C2. AGENTS.md "Skills" (line 104 at the base commit)

OLD (occurs exactly once at the base commit, checked by script):
```
Five repo-owned skills are excluded from `skills-lock.json` and change only via PR to Hari: `repo-review`, `plan-pr`, `plan-check`, `implement-plan`, and `control-session`.
```
NEW:
```
Six repo-owned skills are excluded from `skills-lock.json` and change only via PR to Hari: `repo-review`, `plan-pr`, `plan-check`, `implement-plan`, `control-session`, and `draft-issue`.
```
The rest of the paragraph is unchanged. AGENTS.md grows from 14,043 to 14,057 bytes, under the 14,085-byte limit of `scripts/docs-rules.mjs` line 7.

### C3. Startup budgets (`docs/engineering/startup-budgets.md`)

AGENTS.md is a read of all fifteen cells, so each cell's measured value rises by exactly 14 bytes. Only the `budget` value of each cell changes. Literal values from `python3 -I scripts/startup-bytes.py measure --rev HEAD` on a scratch commit that applied C1 and C2 to the base commit (2026-12-22):

| Cell | Base | New |
|---|---|---|
| planning, claude-code | 92270 | 92284 |
| planning, codex | 86800 | 86814 |
| planning, antigravity | 92470 | 92484 |
| plan-check, claude-code | 85010 | 85024 |
| plan-check, codex | 85162 | 85176 |
| plan-check, antigravity | 83963 | 83977 |
| implementation, claude-code | 101823 | 101837 |
| implementation, codex | 96353 | 96367 |
| implementation, antigravity | 102023 | 102037 |
| cold-review, claude-code | 50791 | 50805 |
| cold-review, codex | 49985 | 49999 |
| cold-review, antigravity | 49985 | 49999 |
| control-session, claude-code | 84647 | 84661 |
| control-session, codex | 79177 | 79191 |
| control-session, antigravity | 84847 | 84861 |

If `main` has moved and changed a counted file or a budget before this pull request is built (for example the pending #966 `plan-check-semantic` pull request, which raises six of these cells), the "Base" column is the budget at the pull request's merge base and the "New" column is that value plus 14. The invariant is the difference, not the absolute value (R4).

## 4. Requirements

- R1. WHEN the pull request merges THEN `.agents/skills/draft-issue/SKILL.md` exists with content byte-for-byte equal to C1.
- R2. WHEN the pull request merges THEN `.claude/skills/draft-issue` is a git symbolic link (mode `120000`) whose target is `../../.agents/skills/draft-issue`, and reading `.claude/skills/draft-issue/SKILL.md` through it gives C1.
- R3. WHEN the pull request merges THEN AGENTS.md contains NEW of C2 once and OLD of C2 not at all, and the rest of AGENTS.md is unchanged.
- R4. WHEN `python3 -I scripts/startup-bytes.py measure --rev HEAD` runs on the pull request head THEN every one of the fifteen cells reports exactly 14 bytes more than its budget at the merge base, and each `budget` equals that measured value; `check --rev HEAD` prints `startup-bytes: PASS 15 cells`.
- R5. WHEN any cell differs from its merge-base budget by other than 14 THEN the implementer does not set the budget to match; it stops (section 14), because the difference means C2 was not applied byte for byte or another counted file changed.
- R6. WHEN the diff against the merge base is listed THEN it names exactly the four paths of section 2.
- R7. WHEN the outcome test of C1 is applied to the example in C1 THEN `## Outcome wanted` and `## Acceptance criteria` contain no file path, file name or line reference, and `## Problem` does (T3).
- R8. WHEN the skill's text is searched THEN it contains no instruction to apply a label: the only sentence that names `ready-for-agent` leaves it, and every other approval label, to Hari (T4).

## 5. Invariants and safety rules

- No `reads` entry, `basis` string, role, tool or skill path in `docs/engineering/startup-budgets.md` changes; the new skill is not a startup read of any cell, because no role's skill or cell names it.
- The skill restates no stop, cap or gate rule; it cites AGENTS.md GOVERNANCE "Scope", "Truth and verification", AGENTS.md "Skills" and "GitHub issues and pull requests", docs/agents/factory.md "Item lifecycle" step 3 and docs/agents/factory-control.md "Failure review" by file and section, as AGENTS.md "Skills" requires of repo-owned skills.
- Where docs/agents/factory.md or a file that counts as part of it sets an issue body (a child issue's `Parent items:`, `Split entry:` and `Predecessor PRs:`, factory.md "Item lifecycle" step 3; a `Retrospective:` issue, factory-control.md "Plan approval", "Failure review"), that rule wins over the skill, as AGENTS.md "Skills" already states for any conflict; the skill's step 1 says so.
- The skill writes no `@codex` text and gives no posting mechanics of its own; AGENTS.md hard safety rule 10 and "GitHub issues and pull requests" apply unchanged.
- ASCII punctuation only (AGENTS.md "Writing standards").
- Standing fixture rule (plan-pr "Plan rules" rule 2). When an existing test's fixture is rejected by a new check, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it; the cold review and Codex review check each listed change. Basis: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2. This plan adds no check in code, so no fixture is expected to change; `npm run test:docs` passed unchanged on the scratch application.

## 6. Test map

All literal values below were produced on 2026-12-22 by applying C1 to C3 to a scratch worktree of the base commit outside this checkout (`/tmp`), committed there as `9cbad847ac85c399f36034bd501a2c175b37aee2` for revision 2. T9's `npm run check:docs` result is from revision 1's scratch commit `e631fe49b735c50074b471915e42b32fdbec790b`; revision 2 changes only one example line of C1 and was not rescanned.

- T1 (R1). `git show HEAD:.agents/skills/draft-issue/SKILL.md | wc -c` gives `4580`, and a byte comparison with C1 as pinned in this plan file at its commit gives no difference.
- T2 (R2). `git ls-files -s .claude/skills/draft-issue` shows mode `120000`; `git cat-file -p HEAD:.claude/skills/draft-issue` prints `../../.agents/skills/draft-issue`.
- T3 (R7). The script below, run as `python3 -I t_outcome.py .agents/skills/draft-issue/SKILL.md` from a scratch directory outside the repository, prints exactly:
  ```
  ['Problem', 'Outcome wanted', 'Acceptance criteria', 'Out of scope']
  Problem 4
  Outcome wanted 0
  Acceptance criteria 0
  Out of scope 0
  ```
  Script (`t_outcome.py`):
  ```python
  import re,sys
  s=open(sys.argv[1]).read()
  ex=s.split('```markdown\n',1)[1].split('\n```',1)[0]
  secs={}
  cur=None
  for line in ex.splitlines():
      if line.startswith('## '): cur=line[3:]; secs[cur]=[]
      elif cur: secs[cur].append(line)
  pat=re.compile(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+|\b[\w.-]+\.(?:md|py|cs|yml|yaml|json|tf|mjs|csproj|sh)\b|:\d+\b|\bline \d+')
  print(list(secs))
  for k in secs:
      print(k, len(pat.findall('\n'.join(secs[k]))))
  ```
  The boundary: `Problem 4` shows the pattern finds the evidence references (`CLAUDE.md` and `:50` in `CLAUDE.md:50-59`, `CLAUDE.md` and `:54` in `CLAUDE.md:54`), so the zeros in the two outcome sections are not a blind pattern.
- T4 (R8). `grep -n -i "label" .agents/skills/draft-issue/SKILL.md` prints exactly one line, step 4's, which contains "Leave `ready-for-agent` and every other approval label to Hari". `grep -c -i "apply" .agents/skills/draft-issue/SKILL.md` prints `0`.
- T5 (R3). A script counts NEW of C2 in AGENTS.md at HEAD: `1`; OLD of C2: `0`. `git diff <merge base> HEAD -- AGENTS.md` shows one removed and one added line. `wc -c AGENTS.md` gives `14057` when AGENTS.md at the merge base is the base commit's (14,043 bytes); otherwise the merge-base size plus 14.
- T6 (R4, R5). `python3 -I scripts/startup-bytes.py measure --rev HEAD` gives the "New" column of C3 (or merge-base budget plus 14 under C3's last paragraph); `python3 -I scripts/startup-bytes.py check --rev HEAD` prints `startup-bytes: PASS 15 cells` and exits 0.
- T7 (R6). `git diff --name-only $(git merge-base origin/main HEAD) HEAD` prints exactly: `.agents/skills/draft-issue/SKILL.md`, `.claude/skills/draft-issue`, `AGENTS.md`, `docs/engineering/startup-budgets.md`.
- T8 (section 5). A script that reports any byte above 127 in the added lines of the four paths. Expected: none.
- T9 (section 5). `npm run check:docs` prints `no issues found` for `.agents/skills/draft-issue/SKILL.md`, `AGENTS.md` and `docs/engineering/startup-budgets.md` (the scratch run printed exactly this, and no `agents-size` finding). `npm run test:docs` passes (scratch run: `fail 0`).
- T10 (section 5). `python3 -I -m unittest discover -s scripts/tests -p test_startup_bytes.py` passes unchanged.

## 7. Deployment assumptions

None. The change is a skill file, a symlink, one sentence of AGENTS.md and fifteen budget numbers; nothing runs in a deployed container, image or runtime. Whether a given tool picks the skill by its description is tool behaviour, not tested here; section 1 states the cost of relying on it.

## 8. Acceptance commands

- A1. T1 and T2. Evidence: byte count, empty comparison, mode and target.
- A2. T3 and T4. Evidence: the printed counts and grep lines.
- A3. T5, T6 and T7. Evidence: counts, `measure` table, `startup-bytes: PASS 15 cells`, the four paths.
- A4. T8, T9 and T10. Evidence: no non-ASCII byte; `no issues found` for the three Markdown files; `fail 0`; unit tests pass.
- A5. Hosted `.NET verification` on the pull request head. Evidence: success. Its job `dotnet-verification` runs `python3 -I scripts/startup-bytes.py check --rev HEAD` (`.github/workflows/dotnet-verification.yml` lines 332 to 333 at the base commit). This command cannot succeed until the outside prerequisite of section 1 is fixed on `main`; the implementer does not work around it in this pull request (section 14).
- A6. Apply the skill once, as the issue's acceptance criterion 2 asks, by reading C1 and drafting #966 from its original body (read R5 in section 12). Evidence: the example in C1 is that draft, and T3 measures it; the PR description states this.

## 9. Sources

No Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour is relied on, so plan rule 1 has nothing to verify and no documentation tool was used. Repository sources, at base `c0698b9a03364a6332e59e72a86291dd4e1a763d`:
- AGENTS.md "Skills" (lines 96 to 104: skill folders, pinned third-party skills, `ready-for-agent` is Hari's, repo-owned skills list, cite not paraphrase, adding a skill is a governance change), "GitHub issues and pull requests" (lines 106 to 110), GOVERNANCE "Scope", "Truth and verification", hard safety rule 10.
- `scripts/docs-rules.mjs` line 7 (`agentsMaxBytes = 14085`) and line 87 (the `agents-size` report); docs/engineering/documentation-checks.md line 17 (the limit's decisions).
- `scripts/check-docs.mjs` lines 11 to 18 (repo-owned skills are scanned; locked ones are not).
- `docs/engineering/startup-budgets.md` lines 1 to 537 (cells, reads, budgets); `scripts/startup-bytes.py` lines 1 to 20 (contract) and 33 to 37 (role skills).
- `.github/workflows/dotnet-verification.yml` lines 15 to 34 (scope gate) and 325 to 335 (startup check); `scripts/docs-skip-gate.py` lines 136 to 138 (what counts as docs).
- docs/agents/factory.md "Item lifecycle" step 3 (child issue body, line 125); docs/agents/factory-control.md "Plan approval" (reserved item 2; "Failure review", line 41); docs/agents/factory-merge-autonomy.md "Merge autonomy" (row H2, line 29); docs/agents/antigravity.md line 32 (Antigravity loads `.agents/skills/` natively).
- docs/agents/history.md line 90 (`escape` issues; compatible with the skill: the introducing pull request is evidence in `## Problem`).
- `.agents/skills/writing-for-agents/SKILL.md` and `SKILL-MECHANICS.md` (description as the skill's pointer; positive phrasing), applied in C1.
- Tool documentation, read through web-fetch subagents on 2026-12-22: https://code.claude.com/docs/en/skills.md (sections "Troubleshooting", "Control who invokes a skill", "Frontmatter reference", "Choose where skills load") and https://learn.chatgpt.com/docs/build-skills.md (sections "Skill descriptions in Codex CLI", "How ChatGPT and Codex use skills", "Where Codex loads local skills"). Neither is Kafka or Azure behaviour; they support section 1 and Q1 only.
- `CLAUDE.md` at commit `4d3da7bf` (the #826 `r2` plan's base), lines 50 to 59 and 54, for the C1 example; at the base commit `## Task tracking` is lines 37 to 45.
- Issue #966 body and [decision 7939666414](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/966#issuecomment-7939666414) point 1, read through the GitHub API on 2026-12-22 (section 12).

## 10. Plan-check answers

(a) Effort that scales with a number unknown at planning time: none. The pull request adds and edits four paths with pinned text.

(b) Stricter or broader than the authority. Broader in one place: it changes `docs/engineering/startup-budgets.md`, which the issue does not name, because route (d)1 fails without it. Narrower in one place: the outcome test applies to `## Outcome wanted` and `## Acceptance criteria`; `## Problem` may cite files and lines as evidence, which the issue body allows in the words "Evidence may cite the files and lines where the problem shows". The skill adds a title rule and two optional sections (`## Options seen (not decided)`, `## Related`) that the issue does not require; both appear in the #970 body itself and neither asks for a file as work. Step 1's deference to factory.md for child and `Retrospective:` issues restates AGENTS.md "Skills" ("On conflict with a skill, this file or docs/agents/factory.md wins") and is not a new rule.

(c) Dependencies neither on `main` nor in the pull request: none. The example rests on #966's body, read at R5 and pinned in C1.

(d) Routes, at `c0698b9a03364a6332e59e72a86291dd4e1a763d`:
1. `.NET verification`, job `dotnet-verification`, step "Check startup read budgets" (`.github/workflows/dotnet-verification.yml` lines 332 to 333): accepts the change only with C3, set from `measure` output on the applied text (T6). Its read-sentence check (`scripts/startup-bytes.py`, the `check` contract in lines 15 to 16) scans the five role skills named in lines 33 to 37; `draft-issue` is not one of them, and C2 adds no read sentence.
2. `.NET verification`, other jobs: the scope gate (job `scope-gate`, lines 15 to 34) runs `scripts/docs-skip-gate.py`, which counts only root docs and `docs/**/*.md` as documentation (lines 136 to 138), so `.agents/skills/draft-issue/SKILL.md` and the symlink make this pull request not docs-only and every job runs. The planned change touches no file those jobs build. But at the base commit those jobs fail on `main` for an outside cause (section 1, "Outside prerequisite"; reads R3 and R4): this route rejects every non-docs pull request until `main` is fixed, independent of this plan. The merge waits for that fix; implementation and review do not.
3. `Lifecycle verification`: the pull request changes nothing under `infra/` or the lifecycle scripts; it passed in run 50989567540 at the base commit (job 157416731510).
4. `Codex review gate`: accepts once no unresolved P0 or P1 finding remains (docs/agents/factory-merge-autonomy.md row G1); a judgement route only in what Codex finds.
5. `docs-advisory.yml` (`npm run test:docs`, `npm run check:docs`): advisory; T9 shows no issue in the three Markdown files and no `agents-size` finding.
6. Later step: an agent that drafts an issue after merge uses the skill. No run or verdict depends on this pull request.

(e) Inputs of each check the plan defines. The plan defines one rule-text check, the skill's outcome test, applied by the drafting agent to its own draft. Its inputs: the draft's `## Outcome wanted` and `## Acceptance criteria` sections (the data judged) and the rule's fixed criteria "name no file path, line number or code change as the work to do", from the skill text, which the draft cannot change. Which sections the test applies to is fixed by the skill's headings, not chosen by the draft: a draft that moves a file reference into an outcome under a different heading fails step 3's other criterion, "the four required sections in order". T3 is this plan's own acceptance test, not a check under (e).

## 11. Open questions for Hari

- Q1. Which repo-owned form does the issue-drafting guidance take? The issue lists three options and states "Hari has not decided"; the two third-party skills fail the issue's own acceptance criteria (section 1), so the choice is among these:
  - Option A (recommended; this plan as written): the `draft-issue` skill, found by its description, plus the 14-byte list edit of C2. AGENTS.md stays under its 14,085-byte limit. Weakness: no always-loaded rule tells an agent to use the skill. Claude Code picks it by its description; Codex, by default since version 0.176.0, sees only its name `draft-issue` and location; Antigravity's matching is not verified (section 1). An agent whose task wording does not match can draft an issue without it.
  - Option B: option A plus one AGENTS.md bullet under "GitHub issues and pull requests", `` - Draft issues with the `draft-issue` skill. `` (45 bytes with its newline, counted by script on 2026-12-22). AGENTS.md would be 14,102 bytes, so Hari would also raise the limit in `scripts/docs-rules.mjs` line 7 and docs/engineering/documentation-checks.md line 17 to at least 14,102, and every startup budget would rise by 59 bytes instead of 14. A plan revision would pin those values.
  - Option C: the same rule text as a section of a docs/ file instead of a skill, with an AGENTS.md pointer as in option B. It has option B's cost and loses the description-based discovery.
  Recommendation: option A, because it meets every acceptance criterion of the issue within the limit Hari set, and option B can follow later if drafted issues show agents miss the skill. The strongest case for B: the issue's outcome says "every issue an agent drafts", only an always-loaded rule binds every drafting agent, and under Codex defaults the skill's description, which carries its trigger words, is not shown at all.

## 12. Live facts and reads

Reads made on 2026-12-22 by the planning session:
- R1. `python3 scripts/issue-context.py catchup --issue 970 --role planning` (exit 0, complete; issue body and comment 7940312478; event 40225116013).
- R2. `python3 scripts/decision-log.py --issue 970` (exit 0, no decision or approval comments). `git ls-remote origin 'refs/heads/claude/970*'`: no branch for 970 before this plan.
- R3. `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs?head_sha=c0698b9a03364a6332e59e72a86291dd4e1a763d`: run 50987387452 (`.NET verification`, `merge_group`, created 2026-12-22T06:08:39Z) `success`; run 50989567540 (`.NET verification`, `push` to `main`, created 2026-12-22T06:22:12Z) `failure`. Live fact, as of run 50989567540: `main` at the base commit fails `.NET verification`.
- R4. `GET /repos/.../actions/runs/50989567540/jobs`: jobs `Worker image smoke`, six `.NET tests (...)` jobs and the `.NET verification` job `failure`; `GET /repos/.../actions/jobs/157416731875/logs` (job `.NET tests (Parchwell.ArchitectureTests)`), lines 200 to 206: `Locked restore: failed` and `error NU1903: Warning As Error: Package 'YamlDotNet' 18.1.0 has a known high severity vulnerability, https://github.com/advisories/GHSA-r5w3-c3gf-w53h` for `Parchwell.LoadGen`, `Parchwell.Scenarios` and their test projects. The advisory link was not opened (AGENTS.md hard safety rule 12 allows reading it as text; it was not needed).
- R5. `GET /repos/.../issues/966` (body as quoted in C1's example basis; `created_at` 2026-12-21T21:21:36Z) and the GraphQL field `userContentEdits` of issue 966 (`totalCount` 0, `lastEditedAt` null): the body read is the original text, never edited.
- R6. `GET /repos/.../issues/comments/7939666414` (decision on #966, author `haripraghash-bot`, created 2026-12-22T06:23:58Z).

## 13. Deferred work

None in this plan. The YamlDotNet fix of section 1 is a prerequisite outside this plan's scope, not work this plan defers: it is a build-file change on a Hari-only path that no authority of #970 covers. Its owner, action and gate are in section 1.

## 14. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope of this plan. In particular it stops when: OLD of C2 does not occur exactly once on `main`; AGENTS.md after C2 would exceed the limit in `scripts/docs-rules.mjs`; any cell differs from its merge-base budget by other than 14 (R5); any test of section 6 gives a value other than its literal expected value; or `.NET verification` fails for a cause other than the outside prerequisite of section 1. It does not change a package version, a build file or a workflow to clear that prerequisite; it opens the pull request, records the failing run, and hands off with the merge waiting for the fix on `main`.

## Changes since revision 1

Applied from [plan check 7940745534](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/970#issuecomment-7940745534):
- Finding 2: C1's example now cites `CLAUDE.md` lines 50 to 59 and 54 at commit `4d3da7bf`, where they hold, and keeps the qualifier "except the one that loads the task tools". C1's byte count, T1, T3's `Problem` count and the size estimate are remeasured. `CLAUDE.md` added to the reading list and sources.
- Finding 3: section 1's discovery paragraph and Q1 option A's weakness now rest on the Claude Code and Codex skill documentation (section 9), including Codex's names-only default since 0.176.0.
- Finding 4 (`apply in revision`): R4 in section 12 replaced with the check's literal text.
- Findings 1 (Q1) and 5 (the YamlDotNet prerequisite) stay for Hari.

## Reading list

```reading-list
base c0698b9a03364a6332e59e72a86291dd4e1a763d
change .agents/skills/draft-issue/SKILL.md
change .claude/skills/draft-issue
change AGENTS.md
change docs/engineering/startup-budgets.md
section AGENTS.md heading Skills
section AGENTS.md heading GitHub issues and pull requests
section AGENTS.md heading Scope
section AGENTS.md heading Truth and verification
section AGENTS.md heading Hard safety rules
section scripts/docs-rules.mjs lines 1-20
section scripts/docs-rules.mjs lines 80-90
section docs/engineering/documentation-checks.md line 17
section scripts/check-docs.mjs lines 1-20
section docs/engineering/startup-budgets.md lines 1-537
section scripts/startup-bytes.py lines 1-45
section .github/workflows/dotnet-verification.yml lines 15-34
section .github/workflows/dotnet-verification.yml lines 320-340
section scripts/docs-skip-gate.py lines 130-145
section docs/agents/factory.md heading Item lifecycle
section docs/agents/factory-planning.md heading Contract-grade plans and plan-check subagents
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-merge-autonomy.md heading Merge autonomy
section docs/agents/antigravity.md line 32
section CLAUDE.md heading Task tracking
section docs/agents/history.md line 90
section .agents/skills/writing-for-agents/SKILL.md lines 1-20
section .agents/skills/writing-for-agents/SKILL-MECHANICS.md lines 1-15
```
