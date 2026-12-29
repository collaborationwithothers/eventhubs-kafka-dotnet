# antigravity-models contract-grade plan (issue 964)

Revision r3. Base commit `e4161825164f2c14d645edc1de8c592b16712e9f`.

One documentation pull request gives Antigravity a table of models per role and makes its cold review run on `Gemini Neon (High)`. When Antigravity refuses a named model, the session uses no substitute and hands off, as Hari decided on 2026-12-29. Two small questions wait for him; the contract text already holds the recommended answers, so agreeing needs no new revision.

Changes since r2 (`9da1b831c09758b1236ec89c2922648af5541a0e`):

- The record of a plan check's model moves from the plan comment to the session's handoff comment. The plan comment is posted before the check runs.
- The guide now says what counts as proof of the model that ran, and what to do when a cold review fails before a pull request exists.
- A session that starts a planning subagent passes the planning model.
- The guide states that the table is Hari's explicit request for a named model, because the tool's description asks for one.
- The condition for Hari's `## Approval` of a plan checked in Antigravity keeps its words. The documentation's statement on fresh context is added before it.
- A corrected statement in the history line, a corrected source reference, and tests that compare every contract word by script.

## Goal and authority

The issue body has no `Outcome` section. Its `Acceptance criteria` section reads:

> - `docs/agents/antigravity.md:28` states clearly how Antigravity satisfies `.agents/skills/implement-plan/SKILL.md:19`'s high-effort cold-review requirement (and what to record if it cannot).
> - Verified with `npm run check:docs` and `python3 -I scripts/startup-bytes.py check --rev HEAD` (updating `docs/engineering/startup-budgets.md` in the same PR if byte counts change).

Authority, in creation order:

1. [decision 7986439712](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/964#issuecomment-7986439712): six gaps in scope; tests before choosing models. Later decisions replace the tests and remove gap 2.
2. [decision 7986649760](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/964#issuecomment-7986649760): a third setting in the implementation test. Replaced by item 6.
3. [decision 7987426825](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/964#issuecomment-7987426825): Claude Code plans and implements.
4. [decision 8178723151](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/964#issuecomment-8178723151): plan check on `Gemini Neon (High)`.
5. [decision 8196888023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/964#issuecomment-8196888023): cold review on `Gemini Neon (High)` now, with no test of Medium.
6. [decision 8197012414](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/964#issuecomment-8197012414): planning on `Gemini Neon (High)`, implementation on `Gemini Helium (High)`, both without a test.
7. [decision 8197065019](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/964#issuecomment-8197065019): no comment guard for Antigravity; the written rule stays.
8. [decision 8199858492](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/964#issuecomment-8199858492): no substitute and a handoff when Antigravity refuses the model for a plan check or a cold review; r3 fixes the other defects.

| Gap of decision 1 | Disposition |
|---|---|
| 1. Cold review inherits the session's effort | R1, R2 |
| 2. The comment guard does not run in Antigravity | Out of scope (item 7). R6 removes the pointer to closed issue 726 |
| 3. Plan check names no model | On `main` since commit `b662e603`; R2 moves the name to the table |
| 4. No table of models | R1 |
| 5. Plan check is read-only by instruction only | The guide already says so; R5 keeps Hari's `## Approval` required |
| 6. Fresh context is called unverified | R5 adds what the documentation says |

### Objections to r2

[Control action 8199764634](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/964#issuecomment-8199764634) lists nine objections. The [plan check of r2](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/964#issuecomment-8197348342) lists three P2 findings. Each was checked against its source on the base commit.

| Point | Result |
|---|---|
| Objection 1: "the tool shows" is undefined | Holds. C1 "Record" defines it |
| Objection 2, P2 finding 3: no pull request yet, and no backup push | Holds. C1 "No substitute" covers both. The review budget stays as docs/agents/pull-requests.md rule 8 sets it |
| Objection 3: the plan comment comes before the check | Holds (docs/agents/factory-planning.md, "It posts or edits the plan comment before it spawns the plan check"). C1 "Record" uses the handoff comment |
| Objection 4: a proposal beside "Open questions: None" | Settled for a refused model by item 8. What no decision covers is under "Open questions for Hari" |
| Objection 5: the tool's own instruction, the history claim, `define_subagent` | Holds. C1 "Subagents", C2 item 4 and C3 |
| Objection 6: the approval reason contradicts docs/agents/factory-planning.md | Holds. C2 item 5 keeps the condition's words |
| Objection 7, P2 finding 2: a planning subagent takes the wrong model | Holds. C1 "Subagents" |
| Objection 8, P2 finding 1: weak or mistyped tests | Holds. The test map is new |
| Objection 9: dangling source, and a session that cannot see its model | Holds. C2 item 2 and C1 "Sessions" |

## Scope

One pull request, `antigravity-models`. Size: 3 files, 23 lines added, 6 removed (counted from a trial edit on the base commit, an estimate for the final diff, 2026-12-29).

- **Files allowed to change:** `docs/agents/antigravity.md`, `docs/agents/history.md`, `docs/engineering/startup-budgets.md`.
- **Must not change:** every other file, `AGENTS.md`, `CLAUDE.md`, `.agents/`, `.claude/`, `.codex/` and `scripts/` included. The Claude Code and Codex procedures stay as they are.
- **Not covered:** a model for lookups (issue 823), and a model for an Antigravity control session, which no decision names.
- **Merge:** Hari. `/docs/agents/` and `/docs/engineering/` are in row H2 of docs/agents/factory-merge-autonomy.md "Merge autonomy".

## External contracts

Agents of every later Antigravity session read this text, so it is pinned word for word. Test T1 reads the blocks below from this file. A block's content is the text between its fences without the last line break.

### C1. New section in `docs/agents/antigravity.md`, between "Identity" and "Attribution"

````c1
## Model bindings

| Role | Model |
|---|---|
| Planning | `Gemini Neon (High)` |
| Plan check | `Gemini Neon (High)` |
| Cold review | `Gemini Neon (High)` |
| Implementation | `Gemini Helium (High)` |

Hari chose these models; no test on Gemini compared them with others ([history.md](history.md), "Antigravity models per role").

- **Sessions.** Hari starts a planning or implementing session on the model of its row. A session that runs on another model, or cannot see its own, records that and goes on: a planning session in its handoff comment, an implementing session on the pull request's "Models" line.
- **Subagents.** A session that starts a planning, plan check or cold review subagent passes the model of that row as `Model` in the `invoke_subagent` call, never `inherit`, which takes the calling session's model and effort. This table is Hari's explicit request for that model; the tool's description tells an agent to name a model only on such a request.
- **Record.** The calling session records the model it requested and the model that ran: for a cold review on the pull request's "Models" line, for a planning or plan check subagent in its own handoff comment. Only the tool's output or the tool's local record of the call shows which model ran, not what the subagent says about itself. When neither shows it, the session writes `model not shown` and goes on.
- **No substitute.** When Antigravity refuses the model, or the tool shows that another model ran, the calling session starts no subagent on another model and does not rely on a result it got. It records this and hands off under AGENTS.md GOVERNANCE "Handoffs". When this stops a cold review before the pull request exists, the session pushes its work only as a backup under [session-rules.md](session-rules.md) rule 12 and puts the record in the handoff comment.
````

### C2. Replacements in `docs/agents/antigravity.md`

Each old text occurs exactly once on the base commit. The text around it stays.

1. "Before opening a pull request", item 1, third bullet: the model.

````old-1
with `Model: "inherit"`, giving
````

````new-1
with the cold review model of [Model bindings](#model-bindings) as `Model`, giving
````

2. The same bullet: the source reference, which no longer rests on the `invoke_subagent` description.

````old-2
Source: the `invoke_subagent` and `research` descriptions as they appeared in one Antigravity session
````

````new-2
Source: the `research` description as it appeared in one Antigravity session
````

3. The same bullet: the quotation of the removed setting.

````old-3
runs in a read-only sandbox with no network access"; `Model: "inherit"` uses the calling agent's model)
````

````new-3
runs in a read-only sandbox with no network access")
````

4. "Plan check": the model.

````old-4
Pass `Model: "Gemini Neon (High)"`, not `inherit`, which takes the calling session's effort.
````

````new-4
Pass the plan check model of [Model bindings](#model-bindings) as `Model` in the `invoke_subagent` call.
````

5. "Plan check", last sentence: one sentence is added before it. Its own words stay.

````old-5
Until fresh-context isolation and read-only enforcement are independently verified
````

````new-5
The documentation says that each subagent runs "with a clean context window instead of inheriting the parent's conversation history" (https://antigravity.google/docs/subagents, read 2026-12-29); no test in this repository has confirmed it. Until fresh-context isolation and read-only enforcement are independently verified
````

6. "Hooks": the pointer to a closed issue.

````old-6
Until harness-neutral enforcement lands (proposed in [#726](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/726)), Antigravity sessions check
````

````new-6
No guard is built for them, so Antigravity sessions check
````

### C3. New line in `docs/agents/history.md`, directly after the line that starts "- Antigravity plan check model (issue #964)"

````c3
- Antigravity models per role (issue #964): `docs/agents/antigravity.md` "Model bindings" holds one table. Basis: plan check, the line above; cold review, [decision 8196888023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/964#issuecomment-8196888023); planning and implementation, [decision 8197012414](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/964#issuecomment-8197012414); no substitute for a refused model, [decision 8199858492](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/964#issuecomment-8199858492). Hari dropped the tests that [decision 7986439712](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/964#issuecomment-7986439712) points 1 and 2 and [decision 7986649760](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/964#issuecomment-7986649760) asked for, so no measurement here compares these models with others on Gemini. No hook guards comments in Antigravity ([decision 8197065019](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/964#issuecomment-8197065019)). For the desktop app, the changelog of v2.43.0 says: "Enabled asking a Gemini agent to run a subagent on a specific Gemini model from your model selector, in addition to standard model tiers, on personal Google Accounts in the desktop app" (https://antigravity.google/docs/changelog, read 2026-12-29). For the CLI, a named model is observed only, as the line above records.
````

### C4. Budgets in `docs/engineering/startup-budgets.md`

The `antigravity` budgets of three roles change to the values that `python3 -I scripts/startup-bytes.py measure --rev HEAD` prints after the commit. On the base commit with C1 and C2 applied they are:

| Role | Now | After |
|---|---|---|
| planning | 90167 | 92129 |
| implementation | 101594 | 103556 |
| control-session | 88892 | 90854 |

If `main` has changed a counted file since, the measured values win.

## Requirements

- **R1.** WHEN an Antigravity session needs the model of one of the four roles, THEN the guide gives it in the table of C1 and names no model anywhere else.
- **R2.** WHEN an Antigravity session starts a planning, plan check or cold review subagent, THEN the guide tells it to pass the model of that row by name in the `invoke_subagent` call, never `inherit`.
- **R3.** WHEN such a subagent has run, THEN the guide says where to record the requested model and the model that ran, and what counts as proof of the second.
- **R4.** WHEN Antigravity refuses the model or shows that another one ran, THEN the guide tells the session to use no substitute, record it and hand off, with a backup push when a cold review stops before a pull request exists.
- **R5.** WHEN a plan was checked by an Antigravity subagent, THEN Hari's `## Approval` is still required, on the same condition as before, and the guide quotes what the documentation says on fresh context.
- **R6.** WHEN an Antigravity session posts a comment, THEN the guide still tells it to check AGENTS.md hard safety rule 10 and GOVERNANCE "Handoffs" itself, and points to no planned guard.

Failure paths, each with one result:

| Case | Result |
|---|---|
| The model for a plan check or cold review is refused | No substitute, record, hand off (item 8) |
| The model for a planning subagent is refused | The same (open question 2) |
| The tool shows that another model ran | The same. A cold review that ran still counts as a round, because docs/agents/pull-requests.md rule 8 is unchanged; a refused one never ran |
| A plan check on another model has already posted its comment | The comment stays. The handoff tells Hari not to rely on it; his `## Approval` is required anyway |
| Nothing shows which model ran | `model not shown`, and go on (open question 1) |
| The subagent names a model, the tool shows none | `model not shown`; its own statement is no proof |
| A planning or implementing session runs on another model than its row, or cannot see it | Record, and go on; Hari started it and can restart it |

## Invariants and safety rules

- No gate, cap or approval is relaxed. The condition for Hari's `## Approval` keeps its words, so it still agrees with docs/agents/factory-planning.md "Contract-grade plans and plan-check subagents".
- No document states that these models are better or cheaper than others. No measurement here shows it (AGENTS.md hard safety rule 11).
- The plan starts no model run.

## Test map

The pull request has no code, so each test is a command on its head. All ran on a trial edit of the base commit on 2026-12-29 with the results shown. `<sha>` is the plan commit that the approval names.

T1 is this script. Save it outside the repository and run it from the repository root as `python3 -I <file> <sha>`:

```python
import re, subprocess, sys
plan = subprocess.run(["git", "show", sys.argv[1] + ":items/964/plan-antigravity-models.md"],
                      check=True, capture_output=True, text=True, encoding="utf-8").stdout
blocks = dict(re.findall(r"^````(c1|c3|old-\d|new-\d)\n(.*?)\n````$", plan, re.M | re.S))
assert len(blocks) == 14, len(blocks)
base = re.search(r"^base ([0-9a-f]{40})$", plan, re.M).group(1)

def before(path):
    return subprocess.run(["git", "show", base + ":" + path], check=True,
                          capture_output=True, text=True, encoding="utf-8").stdout

def swap(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)

guide = before("docs/agents/antigravity.md")
for n in "123456":
    guide = swap(guide, blocks["old-" + n], blocks["new-" + n])
guide = swap(guide, "\n## Attribution\n", "\n" + blocks["c1"] + "\n\n## Attribution\n")
history = before("docs/agents/history.md")
line = re.search(r"^- Antigravity plan check model \(issue #964\).*$", history, re.M).group(0)
history = swap(history, line, line + "\n" + blocks["c3"])
for path, want in (("docs/agents/antigravity.md", guide), ("docs/agents/history.md", history)):
    assert open(path, encoding="utf-8").read() == want, path
print("contract text: PASS")
```

| Test | Command | Expected | Rejects |
|---|---|---|---|
| T1 (R1 to R6, C1 to C3) | the script above | `contract text: PASS` | the table added but a bullet, a replacement or the history line dropped or reworded |
| T2 (R1, R2) | `grep -cE 'Gemini [NH]' docs/agents/antigravity.md` | `4`, the table rows | a model still named outside the table |
| T3 (R2) | `grep -c 'inherit' docs/agents/antigravity.md` | `2`: the ban in C1 and the word "inheriting" in C2 item 5 | the old `inherit` instruction kept |
| T4 (C4) | `python3 -I scripts/startup-bytes.py check --rev HEAD`, after the commit | `startup-bytes: PASS 15 cells` | budgets not updated |

When another merged change has edited either file since the base commit, T1 stops on that file; the implementer then compares the difference by hand and states it in the PR implementation notes.

## Deployment assumptions

None that the plan rests on. What was read, and what stays unknown:

- **The model names exist.** `agy models` on version 1.6.5 listed `Gemini Neon (High)` and `Gemini Helium (High)` on 2026-12-29, as [control action 8199764634](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/964#issuecomment-8199764634) records. This session has no Antigravity and did not repeat it.
- **A subagent call takes a model by name.** In the CLI this was observed, once each for `research` and for a custom subagent (docs/agents/history.md, "Antigravity plan check model"). For the desktop app, the changelog documents it on personal Google Accounts. No run in the app was made.
- **The tool's description asks for an explicit request.** This is the tested model's own report of its tool, in control action 8199764634. If it is wrong, the sentence in C1 does no harm.
- **A model can be missing or replaced.** C1 gives a result for each case, so the plan does not rest on it.

## Plan-check questions

- **(a)** No step scales with a number unknown now.
- **(b)** Neither stricter nor broader than the authority. The rule for a refused model is item 8. The two results that no decision covers are open questions 1 and 2. Passing the planning model to a planning subagent applies item 6. The backup push applies docs/agents/session-rules.md rule 12.
- **(c)** None. The observed tool facts are under "Deployment assumptions".
- **(d)** Routes, at the base commit:
  - `.NET verification` runs `scripts/startup-bytes.py check --rev HEAD` and its tests for documentation-only changes too (`.github/workflows/dotnet-verification.yml` lines 356 to 359). It accepts the change with C4; on the trial edit the check printed `PASS 15 cells`.
  - `Lifecycle verification` reports a skip and passes for a change of only documentation files (the same workflow, lines 381 to 398; `scripts/docs-skip-gate.py`, `is_allowlisted_doc`).
  - `Codex review gate` judges a completed Codex review of the head, not paths (`scripts/codex-review-gate.py` lines 4 to 18).
  - `npm run check:docs` is advisory (docs/engineering/documentation-checks.md). On the trial edit its output was the same as on the base commit.
- **(e)** None. The plan defines no check.
- **(f)** None. The plan deletes text from `docs/agents/antigravity.md`, a counted file, but every rule in it is stated again in the same file. The pointer to issue 726 is not a rule.

## Acceptance commands

| Command | Evidence |
|---|---|
| T1 to T4 | the results in the test map |
| `npm run check:docs`, before and after the change | no new warning in the three changed files |
| `git diff --stat origin/main...HEAD` | only the three files in scope |

## Sources

Read on 2026-12-29 with the web-fetch agent, and again as the pages' own Markdown files with `curl`. Quotations use ASCII apostrophes.

- https://antigravity.google/docs/subagents: the quoted sentence; `model` takes `inherit`, `flash` or `pro`; no effort field; nothing on whether `research` is read-only.
- https://antigravity.google/docs/hooks: `invoke_subagent` lists `Prompt`, `Role`, `TypeName` and `Workspace` per subagent, and no model.
- https://antigravity.google/docs/changelog: App v2.43.0, December 22, 2026, the bullet quoted in C3. CLI v1.5.3, November 7, 2026: the terminal shows each subagent's model, with "the full model and effort in a subagent's detail view". That view is for a person; the page does not say that the calling agent sees it.
- https://antigravity.google/docs/models: `Gemini Neon` and `Gemini Helium` both offer a `High` level. The page does not say what happens when an ordinary model is not available.
- docs/agents/codex.md "Codex Cloud": the precedent for `model not shown` and going on.

## Reading list

```reading-list
base e4161825164f2c14d645edc1de8c592b16712e9f
change docs/agents/antigravity.md
change docs/agents/history.md
change docs/engineering/startup-budgets.md
section docs/agents/antigravity.md heading Identity
section docs/agents/antigravity.md heading Before opening a pull request
section docs/agents/antigravity.md heading Plan check
section docs/agents/antigravity.md heading Hooks
section docs/agents/history.md lines 49-51
section docs/engineering/startup-budgets.md lines 96-130
section docs/engineering/startup-budgets.md lines 310-349
section docs/engineering/startup-budgets.md lines 499-533
section docs/engineering/documentation-checks.md heading Documentation checks
section docs/agents/codex.md heading Codex Cloud
section docs/agents/session-rules.md heading Rules
section docs/agents/pull-requests.md heading Rules
section docs/agents/factory-planning.md heading Contract-grade plans and plan-check subagents
section docs/agents/factory-implementation.md heading Standing approval
section docs/agents/factory-merge-autonomy.md lines 60-72
section .agents/skills/implement-plan/SKILL.md heading Steps
section .github/workflows/dotnet-verification.yml lines 350-398
section scripts/docs-skip-gate.py symbol is_allowlisted_doc
section scripts/codex-review-gate.py lines 1-20
section scripts/startup-bytes.py lines 1-40
section AGENTS.md heading Handoffs
```

## Open questions for Hari

C1 already holds the recommended answer to each. An `## Approval` that accepts them needs no new revision.

1. **When nothing shows which model ran, does the session go on?** Recommended: yes, and it writes `model not shown`. Codex Cloud sessions already do this. Against it: a silent swap to another model would pass unseen. Stopping instead could halt many sessions, because no source says that the calling agent is told which model ran.
2. **When Antigravity refuses the planning model for a planning subagent, does the session also hand off?** Recommended: yes, the same rule as for a plan check and a cold review. Decision 8199858492 names only those two. Against it: a planning session that Hari starts himself on another model goes on.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope.
