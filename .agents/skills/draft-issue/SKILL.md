---
name: draft-issue
description: Drafts a new issue for this repository in the shape of .github/ISSUE_TEMPLATE/issue.md (Why, Outcome, Acceptance criteria). Use when drafting, writing or opening an issue.
---

You draft one issue in the shape that `.github/ISSUE_TEMPLATE/issue.md` sets, the template GitHub offers a human who opens an issue, so agents and humans write the same three parts. A planner treats only the `Outcome` and `Acceptance criteria` sections as binding and the rest as context (docs/agents/factory.md "Item lifecycle" step 3); the plan, not the issue, decides what changes.

## Steps

1. Check the work against AGENTS.md GOVERNANCE "Scope". Where docs/agents/factory.md, or a file that counts as part of it, sets lines an issue body holds, as for a child issue of a split (docs/agents/factory.md "Item lifecycle" step 3) or a `Retrospective:` issue (docs/agents/factory-control.md "Plan approval", "Failure review"), that rule wins and this skill fills what it leaves open. Done when the work is in scope and you know which rule, if any, sets lines of the body.
2. Read `.github/ISSUE_TEMPLATE/issue.md` on `main`. Write the body under its three headings, in its order, replacing each comment with text. Put the problem and its evidence, with any files, lines, runs and options, under `Why`, each read in this session (AGENTS.md GOVERNANCE "Truth and verification"). Done when `Outcome` and `Acceptance criteria` name no file, line or code change as the work, and every claim under `Why` has a source you have read.
3. Show the draft, or post it when asked to open the issue, under AGENTS.md "GitHub issues and pull requests". Leave `ready-for-agent` and every other approval label to Hari (AGENTS.md "Skills"). Rewrite no existing issue into this shape. Done when the draft is shown or the issue exists with no approval label you added.
