# Plan: bind code-location work to Sonnet in CLAUDE.md

Issue: [#719](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/719). Pull request name: `code-location-binding`. This is the contract-grade plan for the issue's single pull request under docs/agents/factory.md "Item lifecycle" step 3.

Revision 2. Base: `main` at f055865cd10b2e1318d5679af2690188e37aba34, still `main` when this revision was written. Line numbers below are on that commit.

Changes since Revision 1, each from the [plan check 7424256121](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/719#issuecomment-7424256121):

- R3: the second sentence is replaced by the check's option (a), which keeps only what the decision states. Revision 1 said an error costs "a wasted read, not a wrong result"; that is false for an item the search misses. The fourth sentence drops "on the consequence of an error", which the new second sentence now states (blocking finding 1).
- Section 2: the citing-text list adds `docs/agents/factory-implementation.md:9`, and the two `.claude/agents/` files move to a separate note, because the grep does not match them (non-blocking notes).
- Section 1: the issue `updated_at` note explains the later value. Section 9 (b) follows the new R3.

## 1. Goal and authority

CLAUDE.md "Model bindings" today has no row for code-location work, so a session that spawns a subagent to find files falls under "Research and design subagents run on Opus" (CLAUDE.md line 47). This pull request adds a row that binds code-location work to `claude-sonnet-5-5`, states its basis as a governance choice, not a measurement, and makes the "Subagents" section cite the row.

Authorities, in creation order (docs/agents/factory.md "Item lifecycle" step 3):

1. The issue body (author `haripraghash-bot`, `MEMBER`; issue `updated_at` 2026-12-04T21:02:15Z when Revision 1 was written; later values come from comments posted by this planning work, and the body text quoted here was read again for this revision). It quotes Hari's [decision 7424072352](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7424072352) on #697, item 1, verbatim, and sets the scope: a row or rule in CLAUDE.md "Model bindings" binding code-location work to `claude-sonnet-5-5`, basis stated as a governance choice by Hari on 2026-12-04 in the form the Haiku row uses; the status line's amendment sentence in the existing pattern; any citing text found by search on `main`; decision extraction and control records stay on Opus. Not in scope: any other binding.

The decision comment on #697 is not linked and adopted by a decision comment on #719, so it binds here only through the issue body's quotation of it. `scripts/decision-log.py --issue 697`, run 2026-12-04, reports "thumbs-up from haripraghash" on comment 7424072352, so the decision is confirmed in any case.

Evidence, not authority: the [control action 7424144344](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/719#issuecomment-7424144344) that started this session. No `## Decision` or `## Approval` comment exists on #719 (`scripts/decision-log.py --issue 719`, exit 0, "No decision or approval comments").

`ready-for-agent` was applied at 2026-12-04T21:01:29Z by `haripraghash` (issue events; the only event). No comment names the implementing tool, so Claude Code implements (docs/agents/factory.md "Item lifecycle" step 2). No parent plan exists; the issue body is the item plan.

## 2. Scope

Files this pull request may change:

- `CLAUDE.md`: line 9 (status line of "Model bindings"), the table at lines 11 to 17 (one row inserted), one paragraph inserted after line 21, and line 47 (first bullet of "Subagents").

Must not change: any other line of `CLAUDE.md`; `AGENTS.md`; everything under `docs/`, `.agents/`, `.claude/`, `.codex/`, `.github/`, `scripts/`, `results/`, `scenarios/`, `src/`, `tests/`, `infra/`; `items/719/` except this plan on the plan branch.

Citing text searched on `main` at the base with `grep -rnI -iE 'model bindings|haiku row|code-location|code location|claude-sonnet-5-5|Research and design subagents'` outside `.git`, `items` and `results`. Hits outside CLAUDE.md, and why each stays:

- `docs/agents/factory.md:162`, `docs/agents/factory-implementation.md:9` and `:63`, `docs/operations/factory-overview/receipt.md:79` and `:81`, `.agents/skills/control-session/SKILL.md:85`: each cites "Model bindings" as a whole, for session roles or its approval history. None lists the rows, so none changes.
Not matched by that grep, but read for this plan: `.claude/agents/plan-checker.md:5` and `.claude/agents/repo-reviewer.md:5` pin `claude-opus-5-5` for plan checks and cold review. Neither is code-location work, so neither changes.

Protected path: `/*.md` is in `.github/CODEOWNERS` line 8 on the base, so CLAUDE.md is a Hari-only path and Hari merges (AGENTS.md GOVERNANCE "Merge rule"). The issue body says "Hari merges".

Size estimate (an estimate under AGENTS.md hard safety rule 11, made 2026-12-04 from the literal text in section 4): 1 file, 2 lines changed and 3 lines added, counting one blank line.

## 3. External contracts

The contract is the published governance wording in section 4. It is pinned literally. Sessions read it to choose a subagent model, so a change of wording is a change of contract.

No Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour is relied on. The plan relies on one tool behaviour, already cited in CLAUDE.md line 47: the Agent tool's `model` parameter accepts the alias `sonnet`. Observed again in this session's Agent tool definition on 2026-12-04 (enum `sonnet`, `opus`, `haiku`, `fable`). The pull request writes no new claim about it.

## 4. Requirements

Each requirement gives the literal text. Backticks inside the quoted text are part of the text.

R1. WHEN the pull request is merged THEN the status line at CLAUDE.md line 9 has this sentence inserted immediately before `Each workflow pins its model with`:

> The pull request for issue #719 amends this section (the Code-location row and the paragraph that explains it); Hari's merge of that pull request is the approval of that amendment.

with one space separating it from the sentence before and the sentence after. The rest of line 9 is unchanged.

R2. WHEN the pull request is merged THEN the table has this row immediately after the `| Control session | ...` row and before the `| Tool-verified mechanical work ...` row:

```
| Code-location work (definition below) | `claude-sonnet-5-5` |
```

R3. WHEN the pull request is merged THEN a new paragraph follows the paragraph that starts `The Control session row is` (line 21), separated from it and from the next paragraph (`A session started with the`) by one blank line each, with exactly this text on one line:

> The Code-location row covers finding files, symbols and call sites for a caller who then reads them. The basis is the consequence of an error: the caller verifies each located file, symbol or call site by reading it before relying on it. Extracting decisions from issue comments and writing control records are not code-location work and stay on `claude-opus-5-5`. The Code-location row is a governance policy choice by Hari, decided on 2026-12-04 ([decision 7424072352](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7424072352), item 1); it is not a measured result, because the evaluation in issue #697 could not separate the models (AGENTS.md hard safety rule 11).

R4. WHEN the pull request is merged THEN the first bullet of "Subagents" (line 47) has its first sentence replaced: `Research and design subagents run on Opus.` becomes:

> Research and design subagents run on Opus. Code-location subagents run on Sonnet (the Code-location row).

The rest of the bullet is unchanged.

R5. WHEN any requirement above cannot be applied as written, because the base text at the named place differs THEN the implementer stops under section 10.

## 5. Invariants and safety rules

- No other row, model identifier or binding changes (issue body "Not in scope").
- No text moves decision extraction or control records off Opus (issue body "Scope", third bullet); R3 states they stay.
- No number is written that was not measured or cited. R3 states no evaluation figure (AGENTS.md hard safety rule 11).
- ASCII punctuation only; no em or en dashes (AGENTS.md "Writing standards").
- AGENTS.md "Implementer and reviewer": commit trailer `Co-Authored-By: Claude ...`, no session link, no generated-by footer in the pull request description.

## 6. Test map

This is a documentation change; the checks are scripts run on the pull request head against the base. Each check names its expected result literally.

| Req | Check | Expected |
|---|---|---|
| R1 | `grep -c 'The pull request for issue #719 amends this section (the Code-location row and the paragraph that explains it); Hari'"'"'s merge of that pull request is the approval of that amendment. Each workflow pins its model with' CLAUDE.md` | `1` |
| R2 | `grep -n -A1 '^| Control session | ' CLAUDE.md` | the next line is exactly ``| Code-location work (definition below) | `claude-sonnet-5-5` |`` |
| R2 | `grep -c '^| ' CLAUDE.md` minus the same count on the base | `1` |
| R3 | `grep -c '^The Code-location row covers finding files, symbols and call sites for a caller who then reads them\.' CLAUDE.md` | `1` |
| R3 | ``grep -c 'stay on `claude-opus-5-5`' CLAUDE.md`` | `1` |
| R4 | `grep -c '^- Research and design subagents run on Opus\. Code-location subagents run on Sonnet (the Code-location row)\. Mechanical work that needs judgement' CLAUDE.md` | `1` |
| Scope | `git diff --name-only origin/main...HEAD` | exactly `CLAUDE.md` |
| Scope | `git diff --numstat origin/main...HEAD -- CLAUDE.md` | `5	2	CLAUDE.md` (2 lines replaced: 9 and 47; 3 lines added: row, paragraph, one blank line) |
| ASCII | `LC_ALL=C grep -nP '[^\x00-\x7F]' CLAUDE.md` | no output, exit 1 |

The implementer compares R3's full text with this plan by script: extract the paragraph from CLAUDE.md and from section 4 and `diff` them; expected: no output. The same for R1, R2 and R4.

Standing fixture rule (plan rule 2): this plan adds no check to any test suite and changes no existing test, so no fixture can be rejected. If an existing check, such as `npm run check:docs`, rejects the new text, the implementer does not change the check; it applies section 10.

## 7. Deployment assumptions

None. The change is text read by sessions; nothing is deployed.

## 8. Acceptance commands

Run on the pull request head, in order (docs/agents/pull-requests.md "Verification gates"):

1. The checks in section 6. Evidence: each command's output, matching the expected column.
2. `npm run check:docs`. Evidence: no new warning in CLAUDE.md, or each warning dispositioned under AGENTS.md "Before opening a pull request" rule 8.
3. The cold review under CLAUDE.md "Before opening a pull request" item 2. Evidence: the `repo-reviewer` report with `Report: complete`, and its resolved model recorded.
4. Codex review of the head commit under AGENTS.md GOVERNANCE "Merge rule". Evidence: the completed review with no unresolved P0 or P1.

The pull request description records the models used (the template's "Models" line) and states that the merge is Hari's.

## 9. Sources

- Issue #719 body, as read 2026-12-04 (`updated_at` 2026-12-04T21:02:15Z).
- [Decision 7424072352](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7424072352) on #697, item 1, created and last updated 2026-12-04T20:58:58Z, thumbs-up from `haripraghash` per `scripts/decision-log.py --issue 697`.
- CLAUDE.md lines 9 to 21 and 47 at the base commit.
- `.github/CODEOWNERS` line 8 at the base commit.

Plan-check questions (docs/agents/factory.md "Item lifecycle" step 1):

- (a) Steps whose effort scales with a number unknown at planning time: none. The change and its checks are fixed in size.
- (b) Where the plan is stricter than its parent plan: there is no parent plan; the item plan is the issue body. R3's second sentence states the decision's basis ("Basis: consequence of error, since the caller verifies by reading") and adds nothing about the cost of an error. CLAUDE.md line 49 already requires a subagent's claims to be checked before use. R3's third sentence states the decision's own words on decision extraction and control records.
- (c) Tests or checks that depend on code, data or behaviour neither on `main` nor in the pull request: none. Every check reads CLAUDE.md and the base commit.

## 10. Open questions for Hari

None.

## 11. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope: any wording in section 4, any file or line outside section 2, or any binding other than the Code-location row.
