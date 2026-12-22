---
name: draft-issue
description: Drafts a new issue for this repository as a problem, an outcome and acceptance criteria, leaving the choice of files to the plan. Use when drafting, writing or opening an issue.
---

You draft one issue. It states what is wrong, what must become true, and how a reader checks it. The work to do stays with the contract-grade plan, which decides which files change (docs/agents/factory-planning.md "Contract-grade plans and plan-check subagents"). Basis: [#966 decision 7939666414](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/966#issuecomment-7939666414) point 1 and [#970](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/970).

## Steps

1. Check the work against AGENTS.md GOVERNANCE "Scope". Where docs/agents/factory.md, or a file that counts as part of it, sets what an issue's body holds, as for a child issue of a split (docs/agents/factory.md "Item lifecycle" step 3) or a `Retrospective:` issue (docs/agents/factory-control.md "Plan approval", "Failure review"), that rule wins and this skill fills only what it leaves open. Done when the work is in scope and you know which rule, if any, sets the body.
2. Gather the evidence: the runs, comments, files and lines where the problem shows. Read each one in the same session (AGENTS.md GOVERNANCE "Truth and verification"). Done when every claim in the problem has a source you have read.
3. Write the title and body under "Issue body" below. Done when the body has the four required sections in order and passes the outcome test below.
4. Show the draft, or post it when asked to open the issue, under AGENTS.md "GitHub issues and pull requests". Leave `ready-for-agent` and every other approval label to Hari (AGENTS.md "Skills"). Done when the draft is shown or the issue exists with no approval label you added.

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
