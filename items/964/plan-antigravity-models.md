# antigravity-models contract-grade plan (issue 964)

Revision r2. Base commit `93b8c55b5cd6c112825aefeb7e91d738193b9215`.

One documentation pull request gives Antigravity a table of models per role and makes its cold review run on `Gemini Neon (High)`. It has no evaluation, no script and no hook, because Hari dropped all three on 2026-12-29. Nothing is left open for him except the approval and the merge.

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

| Gap of decision 1 | Disposition |
|---|---|
| 1. Cold review inherits the session's effort | R1, R2 |
| 2. The comment guard does not run in Antigravity | Out of scope (item 7). R5 removes the pointer to closed issue 726 |
| 3. Plan check names no model | On `main` since commit `b662e603`; R3 moves the name to the table |
| 4. No table of models | R1 |
| 5. Plan check is read-only by instruction only | R4 states it as the reason that Hari's `## Approval` stays required |
| 6. Fresh context is called unverified | R4 states what the documentation says |

## Scope

One pull request, `antigravity-models`. Size (counted from a trial edit on the base commit, still an estimate for the final diff, 2026-12-29): 3 files, 21 lines added, 6 removed.

- **Files allowed to change:** `docs/agents/antigravity.md`, `docs/agents/history.md`, `docs/engineering/startup-budgets.md`.
- **Must not change:** every other file, `AGENTS.md`, `CLAUDE.md`, `.agents/`, `.claude/`, `.codex/` and `scripts/` included. The Claude Code and Codex procedures stay as they are.
- **Not covered:** a model for lookups (issue 823), and a model for an Antigravity control session, which no decision names.
- **Merge:** Hari. `/docs/` is a protected path (docs/agents/factory-implementation.md "Ruleset", row "Required reviewers").

## External contracts

The rule text below is the contract. Agents of every later Antigravity session read it.

### C1. New section in `docs/agents/antigravity.md`, between "Identity" and "Attribution"

```markdown
## Model bindings

| Role | Model |
|---|---|
| Planning | `Gemini Neon (High)` |
| Plan check | `Gemini Neon (High)` |
| Cold review | `Gemini Neon (High)` |
| Implementation | `Gemini Helium (High)` |

Hari chose these models; no test on Gemini compared them with others ([history.md](history.md), "Antigravity models per role").

- **Planning and implementation.** Hari starts the session on the model of its row. A session that sees it runs on another model records that in its plan comment or on the pull request's "Models" line, and goes on.
- **Plan check and cold review.** The calling session passes the model of the row as `Model`, never `inherit`, which takes the calling session's effort. It records the model requested and the model that ran, or that the tool does not show which model ran: for a plan check in the plan comment, for a cold review on the pull request's "Models" line. If the requested model is not available, or the tool shows that another model ran, the calling session records that too, uses no substitute and hands off under AGENTS.md GOVERNANCE "Handoffs".
```

### C2. Replacements in `docs/agents/antigravity.md`

Each old text occurs exactly once on the base commit. The text around it stays.

1. "Before opening a pull request", item 1, third bullet.
   - Old: ``with `Model: "inherit"`, giving``
   - New: ``with the cold review model of [Model bindings](#model-bindings) as `Model`, giving``
2. The same bullet, inside the parentheses that quote the tool description. Delete: ``; `Model: "inherit"` uses the calling agent's model``
3. "Plan check".
   - Old: ``Pass `Model: "Gemini Neon (High)"`, not `inherit`, which takes the calling session's effort.``
   - New: ``Pass the plan check model of [Model bindings](#model-bindings) as `Model`.``
4. "Plan check", last sentence.
   - Old: `Until fresh-context isolation and read-only enforcement are independently verified for Antigravity plan-check subagents, a plan checked by an Antigravity subagent follows`
   - New: `The documentation says that each subagent runs "with a clean context window instead of inheriting the parent's conversation history" (https://antigravity.google/docs/subagents, read 2026-12-29). Read-only is still by instruction only, so a plan checked by an Antigravity subagent follows`
5. "Hooks".
   - Old: `Until harness-neutral enforcement lands (proposed in [#726](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/726)), Antigravity sessions check`
   - New: `No guard is built for them, so Antigravity sessions check`

### C3. New line in `docs/agents/history.md`, directly after the line that starts "- Antigravity plan check model (issue #964)"

```markdown
- Antigravity models per role (issue #964): `docs/agents/antigravity.md` "Model bindings" holds one table. Basis: plan check, the line above; cold review, [decision 8196888023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/964#issuecomment-8196888023); planning and implementation, [decision 8197012414](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/964#issuecomment-8197012414). Hari dropped the tests that [decision 7986439712](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/964#issuecomment-7986439712) points 1 and 2 and [decision 7986649760](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/964#issuecomment-7986649760) asked for, so no measurement here compares these models with others on Gemini. No hook guards comments in Antigravity ([decision 8197065019](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/964#issuecomment-8197065019)). The documentation lists no `Model` argument for `invoke_subagent` (https://antigravity.google/docs/hooks, read 2026-12-29); that a call accepts one is observed only, as the line above records.
```

### C4. Budgets in `docs/engineering/startup-budgets.md`

The `antigravity` budgets of three roles change to the values that `python3 -I scripts/startup-bytes.py measure --rev HEAD` prints. On the base commit with C1 and C2 applied they are:

| Role | Now | After |
|---|---|---|
| planning | 90167 | 91248 |
| implementation | 101594 | 102675 |
| control-session | 88892 | 89973 |

If `main` has changed a counted file since, the measured values win.

## Requirements

- **R1.** WHEN an Antigravity session needs the model of one of the four roles, THEN the guide gives it in the table of C1 and nowhere else in the file.
- **R2.** WHEN an Antigravity session starts a cold review, THEN the guide tells it to pass the cold review model by name, never `inherit`, and to record the model requested and the one that ran on the pull request's "Models" line.
- **R3.** WHEN an Antigravity session starts a plan check, THEN the guide tells it to pass the plan check model by name, never `inherit`, and to record both models in the plan comment. The plan comment is the place because the checker posts the check comment itself and is given only the issue number, path and SHA.
- **R4.** WHEN a plan was checked by an Antigravity subagent, THEN Hari's `## Approval` is still required, and the reason given is that read-only is by instruction only.
- **R5.** WHEN an Antigravity session posts a comment, THEN the guide still tells it to check AGENTS.md hard safety rule 10 and GOVERNANCE "Handoffs" itself, and points to no planned guard.

Failure paths, each with one result in C1:

| Case | Result |
|---|---|
| The model asked for a plan check or cold review is not available | Record it, use no substitute, hand off |
| The tool shows that another model ran | The same |
| The tool does not show which model ran | Record that, and go on |
| A planning or implementing session sees it runs on another model than its row | Record that, and go on; Hari started it and can restart it |

## Invariants and safety rules

- No gate, cap or approval is relaxed. docs/agents/factory-planning.md "Contract-grade plans and plan-check subagents" ties the approval of Antigravity-checked plans to an unverified fresh context. For Antigravity, R4 gives a second reason that stands without the first, so the approval stays required and that file needs no change.
- No document states that these models are better or cheaper than others. No measurement here shows it (AGENTS.md hard safety rule 11).
- The plan starts no model run and spends no test budget.

## Test map

The pull request has no code, so each test is a command on its head. All ran on a trial edit of the base commit on 2026-12-29 with the results shown.

| Test | Command | Expected | Rejects |
|---|---|---|---|
| T1 (R1) | `grep '^\| .* \| .Gemini' docs/agents/antigravity.md` | exactly the four rows of C1, in that order | Helium on the wrong row, or a missing role |
| T2 (R1, R2, R3) | `grep -nF 'Model: "' docs/agents/antigravity.md` | no output | a model or `inherit` still named outside the table |
| T3 (R2, R3) | `grep -cF '(#model-bindings)' docs/agents/antigravity.md` | `2` | only one of the two procedures points to the table |
| T4 (R4) | `grep -cF "Read-only is still by instruction only, so a plan checked by an Antigravity subagent follows" docs/agents/antigravity.md` | `1` | the approval dropped with the old sentence |
| T5 (R5) | `grep -cE 'issues/726\)\), Antigravity\|harness-neutral' docs/agents/antigravity.md` | `0` | the pointer to the closed issue kept |
| T6 (C4) | `python3 -I scripts/startup-bytes.py check --rev HEAD`, after the commit | `startup-bytes: PASS 15 cells` | budgets not updated |

The cold review compares the final text with C1 to C3 word for word.

## Deployment assumptions

None that the plan rests on. What was read, and what stays unknown:

- **The model names exist.** `agy models` on version 1.6.5 listed `Gemini Neon (High)` and `Gemini Helium (High)` on 2026-12-29.
- **A subagent call takes a model by name.** Observed once for `research` on 2026-12-29 in version 1.6.5, recorded in [decision 8178723151](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/964#issuecomment-8178723151). The documentation lists no such argument.
- **The desktop app was not checked.** The guide does not claim that it works there: C1 says what to record and do when the model is not available or not shown.

## Plan-check questions

- **(a)** No step scales with a number unknown now.
- **(b)** Neither stricter nor broader than the authority, with one addition: the four failure paths above. The issue asks "what to record if it cannot"; using no substitute and handing off is this plan's proposal, for approval to confirm.
- **(c)** None. The two observed tool facts are under "Deployment assumptions".
- **(d)** Routes, at `93b8c55b`:
  - `.NET verification` runs `scripts/startup-bytes.py check --rev HEAD` and `scripts/tests/test_startup_bytes.py` for docs-only changes too (`.github/workflows/dotnet-verification.yml` lines 356 to 359). It accepts the change with C4; on the trial edit the check printed `PASS 15 cells` and the tests passed.
  - `Lifecycle verification` and `Codex review gate` are the other two required checks (docs/agents/factory-implementation.md "Ruleset"). The first skips its tests for a change of only `docs/` Markdown files and passes (`scripts/docs-skip-gate.py` lines 136 to 138; the workflow, lines 381 to 398). The second judges a completed Codex review of the head, not paths.
  - `npm run check:docs` is advisory. The trial gave the same warnings as the base commit.
- **(e)** None. The plan defines no check.
- **(f)** None. The plan deletes text from `docs/agents/antigravity.md`, a counted file, but every rule in it is stated again in the same file. The pointer to issue 726 is not a rule.

## Acceptance commands

| Command | Evidence |
|---|---|
| T1 to T6 | the results in the test map |
| `npm run check:docs`, before and after the change | no new warning in the three changed files |
| `git diff --stat origin/main...HEAD` | only the three files in scope |

## Sources

- https://antigravity.google/docs/subagents: the quoted sentence; `model` takes `inherit`, `flash` or `pro`; no effort field; nothing on whether `research` is read-only. Read 2026-12-29 with the web-fetch agent.
- https://antigravity.google/docs/hooks: `invoke_subagent` lists `Prompt`, `Role`, `TypeName` and `Workspace` per subagent, and no model. Same date and tool.
- https://antigravity.google/docs/models: `Gemini Neon` and `Gemini Helium` both offer a `High` level. Same date and tool.
- The [plan check of r1](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/964#issuecomment-8196760876). Its findings 1 to 4 and 6 concerned the dropped evaluation, finding 5 is answered by items 5 to 7, and R4 takes in its point on the unverified fresh context.

## Reading list

```reading-list
base 93b8c55b5cd6c112825aefeb7e91d738193b9215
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
section .agents/skills/implement-plan/SKILL.md heading Steps
section docs/agents/factory-planning.md heading Contract-grade plans and plan-check subagents
section docs/agents/factory-implementation.md heading Ruleset
section .github/workflows/dotnet-verification.yml lines 350-398
section scripts/docs-skip-gate.py symbol is_allowlisted_doc
section scripts/startup-bytes.py lines 1-40
section scripts/tests/test_startup_bytes.py lines 1-30
section CLAUDE.md heading Model bindings
section AGENTS.md heading Handoffs
```

## Open questions for Hari

None

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope.
