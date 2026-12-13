# Contract-grade plan: planning-brief (issue #902)

Revision 2. Base commit: `6e86c9779601b833f6cdada347bc56225400eb28` (`main` on 2026-12-13).

This plan builds the planning redesign that issue #902 and Hari's six decisions on it set: a short brief, agreed with Hari in an interview, comes before each contract-grade plan; the brief becomes the one current place for an item's agreed requirements; the detailed plan shrinks to the implementation contract; a clean independent check, not Hari, approves the detailed plan; and the control session may agree a brief that touches nothing reserved. It lands as four ordered pull requests, in the order Hari chose. Nothing is left open for Hari.

## Goal and authority

- Issue #902 body (author `haripraghash-bot`, `MEMBER`, created 2026-12-13T10:03:13Z). It restates [decision 7670219232 on #701](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/701#issuecomment-7670219232); where they differ, that decision wins. Its "Done when": Hari approves a plan, its pull requests merge, and the freeze lifts.
- Decision 7670219232 on #701 (adopted by the #902 body's "Basis" link): points 2 to 8. Point 2 (freeze) lifts when this plan is approved, not when its pull requests merge.
- Decision 7668902058 on #701: input to the redesign, not a plan to build (decision 7670219232 point 1). Its points are not built here.
- Hari's eight chat decisions on #902, recorded in this planning session on 2026-12-13 under the `implement-plan` skill's "Decisions given in chat", in creation order:
  - [7670747711](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/902#issuecomment-7670747711): own skills; no Spec Kit or OpenSpec install.
  - [7670769283](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/902#issuecomment-7670769283): the brief is `items/<issue>/brief.md` on the plan branch, with a pointer comment naming the commit.
  - [7670795600](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/902#issuecomment-7670795600): no separate action by Hari shows agreement to a reserved brief; a recorded and read-back chat agreement is enough; risk accepted by name. Replaces the last sentence of point 5 of decision 7670219232. Azure-run thumbs-up unchanged.
  - [7670818921](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/902#issuecomment-7670818921): the plan is the implementation contract only; no goal and authority restatement and no open-questions section; later decisions change the brief.
  - [7670840879](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/902#issuecomment-7670840879): order brief, authority, plan cut, delegation.
  - [7670849553](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/902#issuecomment-7670849553): at most 500 words outside the reserved section and 500 inside it.
  - [7671138339](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/902#issuecomment-7671138339): a brief is required only before contract-grade plans; a brief under an approved item plan restates the reserved points it carries from it.
  - [7671150340](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/902#issuecomment-7671150340): for a plan under a brief, the thumbs-up on the brief agreement is the gate for a `parchwell-scenarios` run, and the check approves the plan only when its runs match the brief exactly; risk accepted by name.
- Decision 7670219232 point 5, "A clean independent check approves the detailed plan", is built in PR 1 (C1-1 "Approval by check"; [plan check 7671013626](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/902#issuecomment-7671013626) finding 1).
- Evidence, not authority: comments 7670591689 and 7670701780 on #902 (tool evaluations by `haripraghash-bot`, not adopted by a decision). Patterns borrowed from them are stated below as this repository's own rules, as decision 7670747711 permits.
- Goal: the four pull requests below reach `main`, each through Hari's merge (every changed file is on a Hari-only path: `docs/` outside `docs/operations/`, `.agents/`, `.github/`, `scripts/`; factory.md "Modes of work").

## Scope

Split by scope (factory.md "Item lifecycle" step 3 "Split by scope"): four pull requests, merged in this order. Each depends on the one before it and is planned against `main` after its predecessor merges.

| PR | Short name | Files allowed to change |
|---|---|---|
| 1 | `brief` | `docs/agents/factory-planning.md`, `docs/agents/factory.md`, `docs/agents/factory-implementation.md`, `docs/agents/factory-control.md`, `.agents/skills/plan-pr/SKILL.md`, `.agents/skills/plan-check/SKILL.md`, `scripts/brief-check.py` (new), `scripts/tests/test_brief_check.py` (new), `.github/workflows/dotnet-verification.yml`, `docs/engineering/startup-budgets.md` |
| 2 | `brief-authority` | `docs/agents/factory.md`, `scripts/decision-log.py`, `scripts/tests/test_decision_log.py`, `docs/engineering/startup-budgets.md` |
| 3 | `plan-cut` | `docs/agents/factory-planning.md`, `docs/agents/factory.md`, `docs/agents/factory-implementation.md`, `docs/agents/factory-edge-cases.md`, `docs/agents/factory-control.md`, `.agents/skills/plan-pr/SKILL.md`, `docs/engineering/startup-budgets.md` |
| 4 | `brief-delegation` | `docs/agents/factory-control.md`, `docs/agents/factory.md`, `docs/agents/factory-planning.md`, `.agents/skills/control-session/SKILL.md`, `scripts/decision-log.py`, `scripts/tests/test_decision_log.py`, `docs/engineering/startup-budgets.md` |

Must not change, in any of the four: `AGENTS.md`, `CLAUDE.md`, `.claude/`, `.codex/`, `docs/agents/antigravity.md`, `docs/agents/pull-requests.md`, `docs/agents/merge-procedure.md`, `.agents/skills/grilling/`, `.agents/skills/implement-plan/`, `skills-lock.json`, `src/`, `tests/`, `scenarios/`, `results/`, `infra/`, every workflow except the one step PR 1 adds, and every workflow trigger.

Branches: `claude/902-brief`, `claude/902-brief-authority`, `claude/902-plan-cut`, `claude/902-brief-delegation`.

Not built: decision 7668902058's sketch, channel and precedence points (superseded); the measurement of decision 7670219232 point 8 and the optional `scripts/issue-context.py` marker (see "Deferred work"); any change to the review stage.

## External contracts

"Replace X with Y" means the literal text X, which occurs exactly once in the named file at the base commit (or at the merged predecessor for PRs 2 to 4), becomes Y. "Insert" gives the anchor and the literal text.

### PR 1: brief

C1-1. `docs/agents/factory-planning.md`: insert, immediately before the line `## Contract-grade plans and plan-check subagents`, this section followed by one empty line:

> ## Brief
>
> A brief is the short record of what Hari agrees for an item before its contract-grade plan is written. It is the one current place for the item's problem, goal, outcomes, scope and reserved points. Basis: [#902](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/902) and its decisions, under [decision 7670219232 on #701](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/701#issuecomment-7670219232).
>
> - **When.** A planning session writes a brief before the first revision of each contract-grade plan whose plan comment is first posted after the pull request that added this section merged. An item plan under [factory.md "Item lifecycle"](factory.md#item-lifecycle) step 2 needs no brief; a brief under an approved item plan states in `## Reserved` each reserved point it carries from that item plan. A plan whose plan comment was posted before then keeps the rules in force when it was posted, for every revision.
> - **File.** The brief is `items/<issue>/brief.md` on the plan branch of "Contract-grade plans and plan-check subagents". Each change is a new commit. Its level-two headings, in this order and each once: `## Problem`; `## Goal`; `## Outcomes`, numbered `O1.`, `O2.` and so on, each with one line that starts `Example:` and gives one concrete case; `## Out of scope`; `## Decisions`, each answered question with Hari's words and a link to the comment that records it; `## Paths`, one line `` - `<path>` `` for each repository file or folder the work is expected to change; and, only when the item touches anything below, `## Reserved`. The reserved section states in plain words each Hari-only path and why it changes, each Azure run with its workflow, inputs and number of runs, each hypothesis and decision rule, and each gate or cap value, old and new. A brief has at most 500 words outside `## Reserved` and at most 500 inside it. `python3 -I scripts/brief-check.py <path> --rev <commit>` checks the headings, outcomes, paths and word counts; a brief it fails cannot be agreed.
> - **Interview.** With Hari in its chat, the planning session writes the brief from an interview. It asks one question at a time, gives options and its recommendation for each, and looks facts up instead of asking them. It asks only what changes an outcome, the scope or a reserved point, and says when it is done. The `grilling` skill's rounds do not apply. It records each answer under the `implement-plan` skill's "Decisions given in chat" when it is given.
> - **No chat.** A session with no chat with Hari writes no plan for an item without an agreed brief. It pushes a draft brief whose `## Decisions` lists each open question with options and a recommendation, posts the brief comment, and ends with its one handoff under AGENTS.md GOVERNANCE "Handoffs", asking Hari to agree the brief or answer its questions. A planning subagent under [factory-implementation.md "Standing approval"](factory-implementation.md#standing-approval) returns the draft brief's link to the calling session instead, which hands off.
> - **Brief comment.** The issue holds one brief comment, whose first line is `## Brief`, posted by the planning session. It gives the file path, the commit SHA, a link to the file at that commit, and the brief's full text. A change edits that comment to the new commit and text. After posting or editing it, the session reads it back and checks the path, the SHA and the text against the file by script. It is not a plan comment; candidate selection under [factory.md "Item lifecycle"](factory.md#item-lifecycle) step 3 never selects it.
> - **Agreement.** A brief is agreed when a `## Decision` comment, recognized under [factory.md "Item lifecycle"](factory.md#item-lifecycle) step 3, records Hari's agreement and carries the line `Brief agreed: <commit SHA>` on its own line with the full SHA of the brief commit. Agreement Hari gives in chat, recorded and read back under the `implement-plan` skill's "Decisions given in chat", needs no further action by him ([decision 7670795600](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/902#issuecomment-7670795600)). A comment that agrees a brief naming a run of a workflow with a job that uses the `parchwell-scenarios` environment still needs the thumbs-up of that step. The newest such comment names the current agreed brief.
> - **Plan against the brief.** The plan names the commit of the current agreed brief. Each requirement names the outcome it serves (`O1` and so on), and each outcome is served by at least one requirement. The plan changes no path outside the brief's `## Paths` and states each reserved point exactly as the brief does. When planning finds that an outcome, the scope or a reserved point must change, the session changes the brief and gets it agreed again before it goes on with the plan. A plan that names an earlier brief commit than the current agreement needs a revision before approval; an implementing session that finds its approved plan in that state hands off.
> - **Check.** A plan check of a plan under this section runs `brief-check.py` on the brief commit the plan names and checks the previous paragraph. A failing brief, a plan that names no agreed brief or an earlier one, a requirement with no outcome, an outcome with no requirement, a path outside `## Paths`, a reserved point that differs from the brief, and a reserved point in the plan that the brief does not state are blocking findings. Text under `## Reserved` that states none of the four kinds of reserved point is listed under `Non-blocking plan findings:`.
> - **Approval by check.** A contract-grade plan revision under this section is approved, with no `## Approval` and no `## Control action` under [factory-control.md "Plan approval"](factory-control.md#plan-approval), when all of these hold: the newest `## Plan check` names the commit SHA that the plan comment currently names, came from the Claude Code `plan-checker` agent spawned under [factory.md "Item lifecycle"](factory.md#item-lifecycle) step 3 or from the check subagent of [factory-implementation.md "Standing approval"](factory-implementation.md#standing-approval), shown by a plan branch whose name starts `claude/`, and states `Blocking findings: none`; and the plan names the commit of the current agreed brief. A check by a Codex or Antigravity subagent does not approve; that plan needs Hari's `## Approval`. So does a model evaluation under [factory-edge-cases.md "Model evaluation sample size"](factory-edge-cases.md#model-evaluation-sample-size), and every plan of an issue where a `## Decision` or `## Approval` states that Hari approves its plans, or that plan. For a run of a workflow with a job that uses the `parchwell-scenarios` environment that the plan names, its `Deferred work` included, the confirmation is Hari's thumbs-up on the brief agreement that names the run, and the check approves the plan only when each such run matches the brief exactly in workflow, inputs and number of runs ([decision 7671150340](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/902#issuecomment-7671150340)). A revision of an approved plan is approved again only this way. Hari's merge stays final on Hari-only paths. Basis: decision 7670219232 point 5.

C1-2. `docs/agents/factory.md`, "Authority reads": insert, immediately before the line that starts `**Catch-up.**`, this paragraph followed by one empty line:

> For an item with an agreed brief under [factory-planning.md "Brief"](factory-planning.md#brief), the planning, plan-check and implementation rows also read the brief file at the commit that its newest agreement names.

C1-3. `.agents/skills/plan-pr/SKILL.md`, step 1. Replace `and candidate selection under factory.md "Item lifecycle" step 3 is complete.` (in step 1) with `and candidate selection under factory.md "Item lifecycle" step 3 is complete. Where docs/agents/factory-planning.md "Brief" applies, step 1 also needs the brief agreed at its current commit, or, with no chat, the draft brief and its handoff posted.`

C1-4. `.agents/skills/plan-pr/SKILL.md`, step 3. Replace `each plan-check question in factory-planning.md step 1 has an answer,` with `each plan-check question in factory-planning.md step 1 has an answer, the plan meets factory-planning.md "Brief" where it applies,`.

C1-5. `.agents/skills/plan-check/SKILL.md`, step 3. Replace `Check every claim against its source. The rules 1, 2 and 4` with `Check every claim against its source. Where docs/agents/factory-planning.md "Brief" applies, check the plan against its brief as that section's "Check" paragraph sets. The rules 1, 2 and 4`.

C1-5a. `docs/agents/factory-planning.md`, step 1 item 1. Replace `Running `scripts/plan-reading.py`, `scripts/doc-section.py` or `scripts/pin-search.py` is a read, not a run of code.` with `Running `scripts/plan-reading.py`, `scripts/doc-section.py`, `scripts/pin-search.py` or `scripts/brief-check.py` is a read, not a run of code.` (finding 3: the plan-check skill's step 2 and the checker definitions follow this list unchanged.)

C1-5b. `docs/agents/factory-implementation.md`, "Standing approval". Replace `selected as CLAUDE.md "Subagents" describes. It then spawns` with `selected as CLAUDE.md "Subagents" describes. When that subagent returns a draft brief under docs/agents/factory-planning.md "Brief" instead of a plan, the session spawns no check and hands off under AGENTS.md GOVERNANCE "Handoffs", asking Hari to agree the brief or answer its questions. Otherwise it then spawns`.

C1-5c. `docs/agents/factory.md`, step 3, approval bullet. Replace `or the plan is approved under docs/agents/factory-implementation.md "Standing approval", a session implements that plan` with `or the plan is approved under docs/agents/factory-implementation.md "Standing approval" or by its check under docs/agents/factory-planning.md "Brief", a session implements that plan`. Replace `Under Hari's approval or the control session's it is a fresh session` with `Under Hari's approval, the control session's or its check's under "Brief" it is a fresh session`. Replace `or raises the plan's cap on such runs.` with `or raises the plan's cap on such runs. So does a `## Decision` that agrees a brief under docs/agents/factory-planning.md "Brief" that names such a run; for a plan approved by its check under that section, it is the confirmation for each run the plan names that matches the brief.` Replace `or for standing approval the plan check,` with `or for standing approval or approval by check under docs/agents/factory-planning.md "Brief" the plan check,`.

C1-5d. `docs/agents/factory-control.md`, "Plan approval", first paragraph. Replace `Hari's approval of the item plan with `ready-for-agent` ("Item lifecycle" step 2) is unchanged.` with `Hari's approval of the item plan with `ready-for-agent` ("Item lifecycle" step 2) is unchanged. A plan under docs/agents/factory-planning.md "Brief" is approved by its check under that section, not under this one.`

C1-6. `scripts/brief-check.py` (new, standard library only, reads files only through `git show <rev>:<path>`):
- Usage: `python3 -I scripts/brief-check.py PATH --rev REV [--paths]`.
- Headings: the lines that start `## `. The required ones are exactly `## Problem`, `## Goal`, `## Outcomes`, `## Out of scope`, `## Decisions`, `## Paths`, each once, in that order; `## Reserved` is optional, at most once, and last. Lines before `## Problem` count as outside words.
- Outcomes: under `## Outcomes`, an outcome line matches `^O([1-9][0-9]*)\. \S`. Outcomes are numbered from 1 with no gap. Each outcome's block (to the next outcome line or heading) holds a line whose text, after leading whitespace, matches `^Example: \S`.
- Paths: under `## Paths`, a path line matches ``^- `([^`\s]+)`\s*$``.
- Words: the count of `str.split()` tokens over all lines outside the `## Reserved` section (`words`), and over the `## Reserved` heading line and every line after it (`reserved`).
- Output on success, exit 0: `brief-check: PASS words=<words> reserved=<reserved or none>`; with `--paths`, then one line `path <path>` per path line, in file order.
- Output on failure, exit 1: one line per finding, in this order, `brief-check: FAIL <code>`: `missing-section <heading>`, `duplicate-section <heading>`, `unknown-section <heading>`, `section-order`, `no-outcomes`, `outcome-numbering O<n>` (the first outcome whose number is out of sequence), `outcome-example O<n>` (each outcome without an example), `no-paths`, `empty-reserved` (no word after the heading), `words <words>` (above 500), `reserved-words <reserved>` (above 500).
- Exit 2, stdout empty, one line on stderr starting `brief-check: ERROR`: a usage error, a `--rev` that names no commit, or a path absent at that commit.

C1-7. `.github/workflows/dotnet-verification.yml`: insert, immediately after the two lines of the step `Test the plan reading wrapper`, this step at the same indentation:

```yaml
      - name: Test the brief check
        run: python3 -I -m unittest discover -s scripts/tests -p test_brief_check.py -v
```

C1-8. `docs/engineering/startup-budgets.md`: every cell whose value `python3 -I scripts/startup-bytes.py measure --rev HEAD` changes takes the measured value at the pull request's head. No read entry changes (no skill's first body line changes).

### PR 2: brief-authority

C2-1. `docs/agents/factory.md`, "Item lifecycle" step 3, authority bullet. Replace `Apply those comments in creation order; a later one wins where they differ.` with `Apply those comments in creation order; a later one wins where they differ. For an item with an agreed brief under [factory-planning.md "Brief"](factory-planning.md#brief), the brief at the commit its newest agreement names is the item's problem, goal, outcomes, scope and reserved points. A decision that changes any of them takes effect only when a brief commit that carries it is agreed, and an earlier decision on them binds only as that brief states it. A decision or approval that carries the line `Confirmation: thumbs-up required` is outside this rule and binds as the thumbs-up rule below sets.`

C2-2. `docs/agents/factory.md`, "Authority reads", catch-up. Replace `- the comments its row in the table above names.` with `- the comments its row in the table above names.`, followed by a new line and this paragraph:

> For an item with an agreed brief, a decision, approval or control action created before the newest brief agreement is read by its heading and metadata only, unless it carries the line `Confirmation: thumbs-up required`, the brief's `## Decisions` links it, or a later comment the catch-up selects links and adopts it. `python3 scripts/decision-log.py --issue <issue> --after-brief` prints the log in that form.

C2-3. `scripts/decision-log.py`: new flag `--after-brief`. Without it, output is byte-for-byte unchanged. With it:
- For each issue given, the cutoff is the newest printed entry of that issue (by `created_at`, then `id`) whose body has a line that, stripped, matches `^Brief agreed: [0-9a-f]{40}$`.
- The header gains, after the `Read N comments.` line, one line per issue: `Brief cutoff: #<issue> comment <id>`, or `Brief cutoff: #<issue> none`.
- An entry of that issue created before its cutoff, except one whose body has a line that, stripped, equals `Confirmation: thumbs-up required`, prints its `###` line, its metadata line and its confirmation status line where it has one, then the line `Body not printed: created before the newest brief agreement.` Its body is not printed and its links are not followed.
- The cutoff entry and every later entry print as without the flag. An issue with no cutoff prints as without the flag.
- Exit status rules are unchanged.

C2-4. `docs/engineering/startup-budgets.md`: as C1-8.

### PR 3: plan-cut

C3-1. `docs/agents/factory-planning.md`, "Contract-grade plans and plan-check subagents". Replace `goal and authority; scope,` with `the brief: the path and commit of the current agreed brief under "Brief", or, for a plan "Brief" does not apply to, goal and authority; scope,`.

C3-2. Same paragraph. Replace `or listed under "Open questions for Hari" until a decision or approval by Hari accepts that risk by name, after which a revision that is not design-changing moves it back to this section with a link to that decision;` with `or, until Hari accepts that risk by name, put to Hari as a question of the brief under "Brief", or, for a plan "Brief" does not apply to, listed under "Open questions for Hari" until a decision or approval by Hari accepts that risk by name, after which a revision that is not design-changing moves it back to this section with a link to that decision;`.

C3-3. Same paragraph. Replace `the reading list; open questions; and the stop rule.` with `the reading list; and the stop rule. A plan "Brief" does not apply to also has open questions.`

C3-4. Same paragraph. Replace `It lists under "Open questions for Hari" everything its authorities leave open, and decides none of them.` with `A point its authorities leave open that changes an outcome, the scope or a reserved point goes into the brief under "Brief", and the plan decides none of them; a plan "Brief" does not apply to lists such points under "Open questions for Hari". An ordinary reversible choice follows [factory.md "Act or ask"](factory.md#act-or-ask).`

C3-5. Same file, step 1 item 1. Replace `An open question in the plan is a finding that requires a decision by Hari,` with `A point the plan leaves for Hari, as a question of the brief or, where "Brief" does not apply, an open question, is a finding that requires a decision by Hari,`.

C3-6. Same paragraph. Replace `and adds, removes or answers no open question.` with `and adds, removes or answers no open question and changes no point of the brief.`

C3-7. Same file, "Live facts". Replace `raises it as an open question,` with `raises it as an open question or a question of the brief,`.

C3-8. `docs/agents/factory.md`, step 3. Replace `An open question that affects the pull request and has no answer blocks it, and the session hands off.` with `An open question, or a question of the brief, that affects the pull request and has no answer blocks it, and the session hands off.`

C3-9. `.agents/skills/plan-pr/SKILL.md`, step 3. Replace `and every point the authorities leave open is under "Open questions for Hari", which states `None` when nothing is open.` with `and every point the authorities leave open is in the brief under factory-planning.md "Brief", or, where that section does not apply, under "Open questions for Hari", which states `None` when nothing is open.`

C3-10. `docs/agents/factory-control.md`, "Plan approval", condition 2; `docs/agents/factory-edge-cases.md`, "Check cap extension", condition 3. In each, replace `The plan's "Open questions for Hari" states `None`, and` with `The plan names the commit of the current agreed brief under docs/agents/factory-planning.md "Brief", or, where that section does not apply, its "Open questions for Hari" states `None`; and`.

C3-11. `docs/agents/factory-implementation.md`, "Standing approval". Replace both occurrences of `the plan's "Open questions for Hari" states `None`` with `the plan names the commit of the current agreed brief under docs/agents/factory-planning.md "Brief", or, where that section does not apply, its "Open questions for Hari" states `None``. Replace `an open question remains,` with `an open question remains or the brief must change,`.

C3-12. `.agents/skills/plan-pr/SKILL.md`, "Plan rules" rule 1. Replace `With no documentation tool, list each such behaviour under "Open questions for Hari" as unverified.` with `With no documentation tool, list each such behaviour under "Open questions for Hari" as unverified, or, where docs/agents/factory-planning.md "Brief" applies, put it to Hari as a question of the brief.` `docs/agents/factory-edge-cases.md`, "Model evaluation sample size". Replace `lists the choice under "Open questions for Hari".` with `lists the choice under "Open questions for Hari", or, where docs/agents/factory-planning.md "Brief" applies, puts it to Hari as a question of the brief.`

C3-12a. Unchanged by PR 3, because each still reads correctly for both kinds of plan: `.agents/skills/plan-pr/SKILL.md` steps 5 and 6 and "Plan rules" rule 8 (each "open question" there covers a question of the brief by C3-5), `.agents/skills/plan-check/SKILL.md` step 3 (by C3-7), `.agents/skills/control-session/SKILL.md` lines 24 and 32, and `docs/agents/factory-edge-cases.md` line 20.

C3-13. `docs/engineering/startup-budgets.md`: as C1-8.

### PR 4: brief-delegation

C4-1. `docs/agents/factory-control.md`: insert, immediately before the line `### Plan revisions`, this section followed by one empty line:

> ### Brief agreement
>
> The control session of an issue may agree a brief under [factory-planning.md "Brief"](factory-planning.md#brief) in place of Hari when the brief has no `## Reserved` section and every condition below holds. A brief with a `## Reserved` section waits for Hari. Basis: [decision 7670219232 on #701](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/701#issuecomment-7670219232) point 6.
>
> 1. `python3 -I scripts/brief-check.py items/<issue>/brief.md --rev <commit> --paths` exits 0 and prints `reserved=none`.
> 2. None of reserved items 1, 3, 7 and 9 of "Plan approval" holds for the issue, and the brief describes no run of a workflow that reaches Azure, no model evaluation and no change to a gate, cap, ruleset, environment protection or stop.
> 3. Each path the script prints under condition 1 is checked by the method of "Plan approval" condition 5, against the same three pattern files, and none is reserved under item 2.
> 4. The control session wrote no revision of the brief and asked none of its questions.
> 5. No `## Decision` or `## Approval` on the issue states that Hari agrees the briefs of the issue himself.
>
> The agreement is one comment headed `## Control action`, carrying on their own lines `Brief agreement: decided by the control session` and `Brief agreed: <commit SHA>`. It links the brief comment, gives the evidence for each condition with each command and its output, and states that Hari has not seen the brief. It needs no thumbs-up. A later `## Decision` or `## Approval` that differs wins. A plan check verifies that every path a plan changes is in the brief's `## Paths` ("Brief", "Check"), so a plan that needs a reserved path sends the brief back for agreement.

C4-2. `docs/agents/factory.md`, step 3, authority bullet. Replace `for the approval of the plan revision it names only.` with `for the approval of the plan revision it names only. So does a `## Control action` comment that carries the line `Brief agreement: decided by the control session`, under docs/agents/factory-control.md "Brief agreement", for the agreement of the brief commit it names only.`

C4-3. `docs/agents/factory.md`, catch-up. Replace `or the line `Plan approval: decided by the control session`, and every decision` with `the line `Plan approval: decided by the control session` or the line `Brief agreement: decided by the control session`, and every decision`.

C4-4. `docs/agents/factory-planning.md`, "Brief", "Agreement". Replace `The newest such comment names the current agreed brief.` with `So does a `## Control action` under [factory-control.md "Brief agreement"](factory-control.md#brief-agreement). The newest such comment names the current agreed brief.`

C4-5. `scripts/decision-log.py`: a comment from `DECISION_ACCOUNTS` whose first non-empty line starts `## Control action` and that has a line, stripped, equal to `Brief agreement: decided by the control session` is printed with kind `Control decision`, as an engineering-choice control action is. `--after-brief` recognizes its `Brief agreed:` line as C2-3 sets.

C4-6. `docs/engineering/startup-budgets.md`: as C1-8.

C4-7. `.agents/skills/control-session/SKILL.md`, "Act or ask" condition 1. Replace `approves a plan under docs/agents/factory-control.md "Plan approval",` with `approves a plan under docs/agents/factory-control.md "Plan approval", agrees a brief under its "Brief agreement",`. Same file, ask-list paragraph. Replace `An extension that docs/agents/factory-edge-cases.md "Check cap extension" allows is not on the ask list, either as a change to the cap it extends or as the scope narrowing it applies; every other item stays on it.` with `An extension that docs/agents/factory-edge-cases.md "Check cap extension" allows is not on the ask list, either as a change to the cap it extends or as the scope narrowing it applies; every other item stays on it. A brief agreement that docs/agents/factory-control.md "Brief agreement" allows is not on the ask list as a scope decision; every brief with a `## Reserved` section stays on it.` Same file, next paragraph. Replace `except as docs/agents/factory-control.md "Engineering choices" and "Plan approval" set` with `except as docs/agents/factory-control.md "Engineering choices", "Plan approval" and "Brief agreement" set`.

## Requirements

Each requirement names the brief outcome it serves. This issue has no brief (it predates "Brief"); the outcome labels below are the decisions that set each one.

- R1-1 (7670769283, 7670849553, 7671138339). WHEN PR 1 merges THEN `docs/agents/factory-planning.md` holds the C1-1 section once, before "Contract-grade plans and plan-check subagents", and C1-5a, and every other line of the file is unchanged.
- R1-2 (7670818921 point 1). WHEN PR 1 merges THEN plan-pr step 1 and step 3 and plan-check step 3 hold C1-3, C1-4 and C1-5, and no other line of either skill changes.
- R1-3 (7670849553). WHEN `brief-check.py` reads a brief with 500 outside words and 500 reserved words THEN it passes; WHEN either count is 501 THEN it fails with the matching code.
- R1-4. WHEN a required heading is missing, repeated, unknown or out of order, an outcome is misnumbered or lacks an example, no path is listed, or `## Reserved` is empty THEN `brief-check.py` exits 1 with each matching code of C1-6, in C1-6's order.
- R1-5. WHEN `--rev` names no commit or the path is absent at it THEN `brief-check.py` exits 2 with stdout empty.
- R1-6 (7670795600 point 3, 7671150340). WHEN PR 1 merges THEN the thumbs-up rule of factory.md step 3 keeps every existing case and gains only the brief-agreement case of C1-5c.
- R1-7 (7670219232 point 5, 7671150340). WHEN PR 1 merges THEN C1-5a to C1-5d are present: the check may run `brief-check.py`, standing approval hands off on a draft brief, a plan under a brief is approved by its clean Claude Code check, and "Plan approval" does not apply to it.
- R2-1 (7670818921 point 3). WHEN PR 2 merges THEN the authority bullet holds C2-1 and the catch-up holds C2-2.
- R2-2. WHEN `decision-log.py` runs without `--after-brief` THEN its output equals the output at the base commit for every existing test fixture.
- R2-3. WHEN `--after-brief` is given and an issue holds a `Brief agreed:` entry THEN earlier entries of that issue print without bodies as C2-3 sets, and the cutoff entry and later entries print in full.
- R2-4. WHEN two entries carry `Brief agreed:` lines THEN the newer one is the cutoff; WHEN the line's SHA is not 40 lowercase hex THEN it is not a cutoff.
- R2-5 (7670795600 point 3; AGENTS.md hard safety rule 8). WHEN an entry before the cutoff carries `Confirmation: thumbs-up required` THEN it prints in full with its confirmation status, and C2-1 and C2-2 leave its authority unchanged.
- R3-1 (7670818921 points 1 and 2). WHEN PR 3 merges THEN each C3 replacement is present once and no replaced text remains.
- R3-2. WHEN PR 3 merges THEN a plan "Brief" does not apply to keeps every rule it had (each C3 replacement keeps the old wording for such a plan).
- R4-1 (7670219232 point 6). WHEN PR 4 merges THEN factory-control.md holds C4-1 once, before "Plan revisions", and factory.md and factory-planning.md hold C4-2, C4-3 and C4-4.
- R4-3 (7670219232 point 6; check finding 2). WHEN PR 4 merges THEN the control-session skill holds the three C4-7 replacements once each, and no old text of them remains.
- R4-2. WHEN a `## Control action` by an account in `DECISION_ACCOUNTS` carries the `Brief agreement` line THEN `decision-log.py` prints it as `Control decision`; WHEN the author is another account THEN it is not printed.
- R-ALL1. Every added line is ASCII.
- R-ALL2. WHEN each pull request's head is checked THEN `python3 -I scripts/startup-bytes.py check --rev HEAD` prints `startup-bytes: PASS 15 cells`.

## Invariants and safety rules

- AGENTS.md hard safety rules, verdict integrity and the merge rule are unchanged; no pull request touches AGENTS.md (decision 7670219232 point 7).
- The thumbs-up for decisions naming a `parchwell-scenarios` run is unchanged; a brief agreement naming such a run needs it (C1-1 "Agreement").
- Tool neutrality: every changed rule is in a file all three tools read (`docs/agents/`, `.agents/skills/`). No Claude-only path changes. The plan-checker definitions in `.claude/agents/` and `.codex/agents/` and `docs/agents/antigravity.md` "Plan check" receive the same three inputs as today.
- An independent fresh-context check before approval stays: the plan check is unchanged in who runs it; it gains the brief duties and, for a plan under a brief, approves it (decision 7670219232 point 5). Only a Claude Code check approves, because fresh context is not verified for Codex or Antigravity subagents (factory-planning.md "Contract-grade plans and plan-check subagents").
- No workflow trigger changes (hard safety rule 8). PR 1 adds one unit-test step to `dotnet-verification.yml`, which reaches no Azure resource.
- No `@codex` text in any issue comment (hard safety rule 10).
- Each rule is stated once, in the file that owns it: the brief rules in factory-planning.md, delegation in factory-control.md (finding 3 carried from #701), authority in factory.md; skills cite them.

How the six findings carried from #701 are met:
1. No plan comment exists while a brief waits; the brief comment's first line is `## Brief`, which no candidate selection picks.
2. The brief is written in step 1 of `plan-pr`, as requirements, not a design sketch; nothing goes into `factory-edge-cases.md`.
3. The control-session rule is in `factory-control.md` "Brief agreement".
4. Chat questions are asked in chat; without chat, the questions go in the session's one handoff (C1-1 "No chat").
5. C1-1 "Interview" states its own method and excludes the `grilling` skill's rounds; the pinned skill is not edited.
6. The authority change is in factory.md step 3 itself (C2-1), which every session reads.

## Test map

Rule-text changes are tested by deterministic commands with literal expected results, run at each pull request's head. Script changes are tested by `unittest` cases with literal inputs and outputs.

| Req | Test | Input | Expected |
|---|---|---|---|
| R1-1 | `git show HEAD:docs/agents/factory-planning.md \| grep -c -x '## Brief'` | PR 1 head | `1` |
| R1-1 | `git diff --numstat <base> HEAD -- docs/agents/factory-planning.md` | PR 1 head | deletions `1` (the C1-5a line) |
| R1-7 | `git show HEAD:<file> \| grep -c -F <new text>` for C1-5a, C1-5b, the four C1-5c replacements and C1-5d | PR 1 head | `1` each; old text of C1-5a and C1-5d `0` |
| R1-2 | `git show HEAD:<skill> \| grep -c -F 'factory-planning.md "Brief"'` for plan-pr and plan-check | PR 1 head | `2` and `1` |
| R1-3 | `test_brief_check.BriefCheckTest.test_word_limits_at_boundary` | outside 500 / reserved 500; outside 501; reserved 501 | `PASS words=500 reserved=500`, exit 0; `FAIL words 501`, exit 1; `FAIL reserved-words 501`, exit 1 |
| R1-3 | `test_no_reserved_section` | valid brief, no `## Reserved` | `PASS words=<n> reserved=none` |
| R1-4 | `test_missing_section`, `test_duplicate_section`, `test_unknown_section`, `test_section_order` | `## Goal` removed; `## Goal` twice; `## Notes` added; `## Goal` before `## Problem` | `FAIL missing-section ## Goal`; `FAIL duplicate-section ## Goal`; `FAIL unknown-section ## Notes`; `FAIL section-order` |
| R1-4 | `test_outcome_numbering`, `test_outcome_example`, `test_no_outcomes` | `O1.`, `O3.`; `O2.` without `Example:`; no outcome line | `FAIL outcome-numbering O3`; `FAIL outcome-example O2`; `FAIL no-outcomes` |
| R1-4 | `test_no_paths`, `test_empty_reserved`, `test_failure_order` | no path line; `## Reserved` last with no words; brief with `no-paths` and `words 501` | `FAIL no-paths`; `FAIL empty-reserved`; the two lines in C1-6 order |
| R1-4 | `test_ordinary_text_in_reserved_passes` | 400 ordinary words moved under `## Reserved` | exit 0 (the script does not judge content; the plan check does) |
| R1-3 | `test_paths_output` | two path lines | PASS line, then `path docs/a.md`, `path scripts/` |
| R1-5 | `test_bad_rev`, `test_missing_path` | `--rev deadbeef`; absent path | exit 2, stdout empty, stderr starts `brief-check: ERROR` |
| R1-6 | `git diff <base> HEAD -- docs/agents/factory.md \| grep '^-' \| grep -c 'thumbs-up'` | PR 1 head | `0` (no line that names the thumbs-up is removed) |
| R2-1 | `git show HEAD:docs/agents/factory.md \| grep -c -F 'takes effect only when a brief commit that carries it is agreed'` | PR 2 head | `1` |
| R2-2 | every existing test in `scripts/tests/test_decision_log.py` | unchanged fixtures | passes unchanged |
| R2-3 | `test_after_brief_cutoff` | entries D1, D2 (body `Brief agreed: ` + 40 hex), D3 | header `Brief cutoff: #N comment <D2 id>`; D1 shows `Body not printed: created before the newest brief agreement.`; D2 and D3 bodies in full |
| R2-3 | `test_after_brief_none` | no `Brief agreed:` line | header `Brief cutoff: #N none`; every body printed |
| R2-4 | `test_after_brief_newest_wins`, `test_after_brief_bad_sha` | two agreements; SHA of 39 hex | cutoff is the newer; no cutoff |
| R2-5 | `test_after_brief_keeps_thumbs_up_decision` | entry D1 with `Confirmation: thumbs-up required` and a recorded reaction, then D2 with `Brief agreed:` | D1 body printed in full with its confirmation status line; no `Body not printed` line for D1 |
| R3-1 | for each C3 replacement, `grep -c -F` of its new text and of its old text at PR 3 head | PR 3 head | `1` new; `0` old, except C3-1 old text `1`, because C3-1's new text contains it (C3-11 new text: `2`) |
| R4-1 | `git show HEAD:docs/agents/factory-control.md \| grep -c -x '### Brief agreement'` | PR 4 head | `1` |
| R4-3 | `git show HEAD:.agents/skills/control-session/SKILL.md \| grep -c -F` with `agrees a brief under its "Brief agreement"`, `A brief agreement that docs/agents/factory-control.md "Brief agreement" allows`, `"Plan approval" and "Brief agreement" set` | PR 4 head | `1` each |
| R4-2 | `test_brief_agreement_control_action`, `test_brief_agreement_other_author` | control action by `haripraghash-bot`; by `someone` | printed as `Control decision`; not printed |
| R-ALL1 | `git diff <base> HEAD \| grep '^+' \| LC_ALL=C grep -c -P '[^\x00-\x7F]'` | each head | `0` |
| R-ALL2 | `python3 -I scripts/startup-bytes.py check --rev HEAD` | each head | `startup-bytes: PASS 15 cells`, exit 0 |

Standing fixture rule (plan-pr "Plan rules" rule 2): PR 2 and PR 4 change `decision-log.py`. When an existing fixture of `test_decision_log.py` is rejected by the change, the implementer does exactly one of: (a) changes the fixture so it passes, keeping every assertion and the boundary it exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the changed script produces. Never remove a case, loosen an assertion or change a check. The implementation notes list each change with the check that forces it; the cold review and Codex review check each one. Model: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2.

## Deployment assumptions

None. No pull request relies on a deployed container, image, chart or runtime, and no live fact is stated.

## Plan-check questions

- (a) Effort that scales with an unknown number: none. Each pull request changes a fixed file list; `startup-bytes.py measure` runs once per head and once per rebase.
- (b) Stricter than a parent plan: no parent plan. C1-1 "Check" lists reserved-section padding as non-blocking, the guard decision 7670849553 point 2 left to this plan.
- (c) Tests or checks that depend on code or data neither on `main` nor in the pull request: none. The `decision-log.py` tests use offline fixtures (`--offline`, `scripts/decision-log.py` line 216 at the base commit).
- (d) Routes:
  - `.NET verification`, step `Check startup read budgets` (`.github/workflows/dotnet-verification.yml` lines 330 to 331 at the base commit): rejects a counted file change without matching budgets; C1-8, C2-4, C3-13 and C4-6 set them. `startup-bytes.py` line 306 reads only a skill's first body line for read sentences; no change touches that line, so no `undeclared-read` failure arises.
  - `.NET verification`, step `Test the decision log` (lines 302 to 303): runs `test_decision_log.py`, which PRs 2 and 4 extend.
  - The new step of C1-7 runs `test_brief_check.py` in the same job; it carries no `if:`, as its neighbours at lines 314 to 315.
  - `scope-gate` (`scripts/docs-skip-gate.py` `is_allowlisted_doc`, lines 136 to 138 at the base commit: only `docs/**/*.md` and root docs are documentation): PRs 1, 2 and 4 change `scripts/` or `.github/`, so `docs_only=false` and the full suite runs; PR 3 changes `.agents/`, so the same. The suite's .NET result does not depend on these changes.
  - Azure trigger gate (lines 281 to 297): checks workflow triggers; C1-7 adds no trigger.
  - Codex review gate and merge queue: unchanged; the merge is Hari's.
  - Later steps the goal depends on: planning and plan-check sessions read `factory-planning.md` and their skills at the revision they run (factory.md "Authority reads"); control sessions read `factory-control.md` (control-session skill first line).
- (e) Checks the plan defines, and where each input comes from:
  - `brief-check.py`. Required headings, the outcome and path patterns and the two limits of 500 are constants in the script, fixed by this plan, independent of the brief. Which words count as reserved is read from the brief itself (the `## Reserved` heading). A wrongly formed brief can use that only to move words into the second allowance; the total stays at most 1,000, and the plan check judges the reserved text against the four kinds (C1-1 "Check"). `test_ordinary_text_in_reserved_passes` shows the script's limit.
  - The control session's path check (C4-1 condition 3) takes its paths from the brief. A brief that omits a path cannot hide it: the plan check of C1-1 "Check" makes every planned path outside `## Paths` a blocking finding, which returns the brief for agreement. A brief that leaves out a non-path reserved point (an Azure run, a hypothesis or decision rule, or a gate or cap value) cannot hide it either: C4-1 condition 2 has the control session read the brief and the issue for those points, and C1-1 "Check" makes a reserved point in the plan that the brief does not state a blocking finding, which sends the brief back with a `## Reserved` section to Hari. Both are rule text, so no unit test shows them.
  - C1-1 "Approval by check" selects approval from the newest check, the plan comment and the brief agreement. The check is spawned with only the issue number, plan path and SHA (factory-planning.md "Contract-grade plans and plan-check subagents"), so the plan's text cannot choose its checker; the `claude/` branch prefix and the SHA match are read from GitHub, not from the plan.
  - `decision-log.py --after-brief` selects its cutoff from the comments it prints. Only comments from `DECISION_ACCOUNTS` are entries (`kind()`, lines 58 to 68 at the base commit), so a comment from another author cannot set a cutoff; `test_brief_agreement_other_author` shows it for PR 4's control action.

## Deferred work

- Measurement of decision 7670219232 point 8 and decision 7668902058 point 14. Not on the verdict path; deferral is set by those decisions ("follow-up, not in this change"). Responsible: a follow-up session on #687 after five contract-grade plans have used the brief. Prerequisite: PR 1 merged and five such plans approved. Completion evidence: a report on #687, labelled an observation. Gate blocked: none.
- `scripts/issue-context.py` `CONTROL_MARKERS` (lines 32 to 36 at the base commit) does not list the `Brief agreement` line of PR 4. Optional improvement, not on the verdict path: the helper is optional and decides no authority (factory.md "Authority reads"). Responsible: any later governance pull request after the freeze lifts. Gate blocked: none.

## Acceptance commands

Run at each pull request's head, after `git fetch origin main`:

1. Each test-map command for that pull request, with its expected result.
2. `python3 -I -m unittest discover -s scripts/tests -p test_brief_check.py -v` (PR 1) and `python3 -m unittest discover -s scripts/tests -p test_decision_log.py -v` (PRs 2 and 4): all pass.
3. `python3 -I scripts/startup-bytes.py check --rev HEAD`: `startup-bytes: PASS 15 cells`.
4. `npm run check:docs`: no warning in a changed file, or each explained in the pull request.
5. The cold review under pull-requests.md rule 8, with this plan, revision and commit as its specification.

## Size estimate

Estimates of 2026-12-13, from the pinned text above, not measured: PR 1, 10 files, about 420 changed lines (script about 150, tests about 200); PR 2, 4 files, about 130 lines; PR 3, 7 files, about 40 lines; PR 4, 7 files, about 85 lines.

## Reading list

```reading-list
base 6e86c9779601b833f6cdada347bc56225400eb28
change docs/agents/factory-planning.md
change docs/agents/factory.md
change .agents/skills/plan-pr/SKILL.md
change .agents/skills/plan-check/SKILL.md
change scripts/brief-check.py
change scripts/tests/test_brief_check.py
change .github/workflows/dotnet-verification.yml
change docs/engineering/startup-budgets.md
change scripts/decision-log.py
change scripts/tests/test_decision_log.py
change docs/agents/factory-implementation.md
change docs/agents/factory-edge-cases.md
change docs/agents/factory-control.md
change .agents/skills/control-session/SKILL.md
section docs/agents/factory-planning.md heading Item lifecycle step 1: Plan and plan check
section docs/agents/factory-planning.md heading Contract-grade plans and plan-check subagents
section docs/agents/factory.md heading Authority reads
section docs/agents/factory.md heading Item lifecycle
section docs/agents/factory.md heading Act or ask
section .agents/skills/plan-pr/SKILL.md heading Steps
section .agents/skills/plan-pr/SKILL.md heading Plan rules
section .agents/skills/plan-check/SKILL.md heading Steps
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-edge-cases.md heading Check cap extension
section docs/agents/factory-edge-cases.md heading Model evaluation sample size
section docs/agents/factory-implementation.md lines 7-7
section .agents/skills/control-session/SKILL.md lines 32-32
section .agents/skills/grilling/SKILL.md lines 6-8
section .agents/skills/implement-plan/SKILL.md heading Decisions given in chat
section docs/engineering/documentation-checks.md heading Startup read budgets
section scripts/startup-bytes.py lines 42-50
section scripts/startup-bytes.py lines 300-330
section scripts/decision-log.py lines 1-76
section scripts/decision-log.py lines 150-238
section .github/workflows/dotnet-verification.yml lines 281-335
section scripts/docs-skip-gate.py lines 136-138
section AGENTS.md heading Skills
section .claude/agents/plan-checker.md lines 1-40
section .codex/agents/plan-checker.toml lines 1-40
section docs/agents/antigravity.md heading Plan check
section docs/agents/factory-control.md heading Plan revisions
section docs/agents/factory.md heading Decision log
section .agents/skills/control-session/SKILL.md heading Act or ask
section docs/agents/factory-implementation.md heading Standing approval
section scripts/issue-context.py lines 30-40
section docs/agents/merge-procedure.md lines 8-12
```

## Sources

- Issue #902 body and comments 7670591689, 7670701780, 7670747711, 7670769283, 7670795600, 7670818921, 7670840879, 7670849553 (read 2026-12-13 through the GitHub REST API).
- Decisions 7668902058 and 7670219232 on #701 (read 2026-12-13).
- Word counts in decision 7670849553: `wc -w` on 2026-12-13.
- No Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour is relied on ("Plan rules" rule 1 does not apply).

## Open questions for Hari

None. The open question of revision 1 is answered by [decision 7671138339](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/902#issuecomment-7671138339).

## Changes since revision 1

All from [plan check 7671013626](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/902#issuecomment-7671013626) and Hari's decisions 7671138339 and 7671150340.
- Finding 1: C1-1 "Approval by check", C1-5c, C1-5d, R1-7; PR 1 scope adds `factory-control.md` and `factory-implementation.md`.
- Finding 2: C4-7 and R4-3; the control-session skill moves from PR 3 to PR 4.
- Finding 3: C1-5a; R1-1's deletion count.
- Finding 4: C1-5b.
- Finding 5: C3-2 keeps the old clause for plans without a brief.
- Finding 6: C3-12 routes "Plan rules" rule 1 and the model-evaluation shortfall to the brief; C3-12a lists what stays.
- Finding 7: C2-1, C2-2 and C2-3 exempt decisions that carry `Confirmation: thumbs-up required`; R2-5.
- Findings 8, 9 and 11: applied as the check gave them, with finding 9 restated for "Approval by check".
- Finding 10: answered by decision 7671138339; C1-1 "When".
- Non-blocking: the reading list adds the cited sources.
- C1-1 "Check" also blocks a reserved point in the plan that the brief does not state.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract (any pinned text or script contract above), a requirement or the scope, including a file outside its pull request's row in "Scope".
