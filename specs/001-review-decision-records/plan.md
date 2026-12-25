# Implementation Plan: Read the decision records that bear on a change

**Branch**: `claude/1018-spec-kit-trial` (planning only); the build uses `claude/1018-decision-records` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

## Summary

One table in the repository links each decision record to the files it bears on. One script reads the table and prints the records that a change must be read against. The author runs it before a push, and the reviewer gets the same list. When a file or a record is not covered, the script says to read more, never less.

The gain is one checkable answer, not less reading in total. A replay of 200 merges asks for 95 percent of the text that today's rule asks for ([research.md](./research.md) R6). It asks for less on code changes and for more on document changes, for which today's rule names no record.

## Technical Context

**Language/Version**: Python 3, standard library only, run with `python3 -I`, like the scripts beside it

**Primary Dependencies**: git

**Storage**: one Markdown file, `docs/adr/review-map.md`

**Testing**: `unittest`, in `scripts/tests/test_review_reading.py`, which `.github/workflows/dotnet-verification.yml` line 317 already runs. No workflow changes.

**Target Platform**: macOS and Linux shells of Claude Code, Codex and Antigravity

**Project Type**: command-line script and review instructions

**Performance Goals**: none stated; the prototype answers for 200 merges in under a minute

**Constraints**: the table, the script and the records are read from `origin/main`; the script writes no file; no network

**Scale/Scope**: 24 records with 218,695 bytes at `c76c1bca`; about 200 table rows that cover every file in the repository

## Constitution Check

| Principle | Result |
|---|---|
| I. Safety First | Pass. No Azure, no secret, no workflow change. |
| II. Verdict Integrity | Pass. No `results/` or `expected.yaml` file changes. The test changes of the comparison stay in scratch clones and are never pushed. |
| III. Tests Are Not Weakened | Pass. Tests are added. Existing assertions stay; the list of expected output headers gains one entry. |
| IV. Gates Judge Independently | Pass. Script, table and records come from `origin/main`, so a change cannot shorten its own reading. Tests show that a missing row, a changed record and a broken table each lead to more reading. |
| V. Verified Claims Only | Pass. Every number here names its measurement in research.md. |

Checked again after the design: no change.

## Design

1. **The table**: [contracts/review-map.md](./contracts/review-map.md) is the exact first content of `docs/adr/review-map.md`. Its own text states how the links work. Fields and rules are in [data-model.md](./data-model.md).
2. **The script**: `scripts/adr-reading.py`, as [contracts/adr-reading.md](./contracts/adr-reading.md) states.
3. **The reviewer's input**: `scripts/review-reading.py` runs the script from `origin/main` and prints its output in a new section, `== decision records ==`.
4. **The rule texts**: [contracts/rule-texts.md](./contracts/rule-texts.md) gives the exact replacements in `.agents/skills/repo-review/SKILL.md` and `docs/agents/pull-requests.md` rule 3.
5. **Startup byte budgets**: `docs/engineering/startup-budgets.md` holds the size of files that sessions read at the start. The build sets the cells that change to the values that `scripts/startup-bytes.py` measures, and says so in the pull request.

## Order of delivery

One pull request holds the table, the script, the tests and the rule texts. Until it is on `main`, `origin/main` has no script, so its own reviews read every record. Only Hari merges it.

The comparison of ten test changes ([research.md](./research.md) R7) runs before the pull request opens. When a review finding then changes the table, the script or the rule texts, the comparison is repeated for the changes that it affects. If the new rule misses a conflict that the current rule reports, and misses it again on the repeat, the pull request does not open and Hari gets the result.

## Limits

- The script says what to read. It cannot show that a reviewer read it. The report's list is the evidence, and no script enforces that list.
- The links are judgements. Two readers made them apart for the kinds of file that today's rule covers, and one for other documents. Both missed links that the plan check and a search then found (research.md R3), so more can be missing. A wrong `none` is the most harmful error, because nothing makes a reviewer look again.
- A changed record is read in every review until someone checks its links and updates its version. If nobody does, reading grows back toward today's rule.
- Scope words are plain text searches. Shared code that serves B10 or the consumer items without naming them is covered by path rows instead; a new shared file outside those paths is not.
- The hosted Codex review does not use this rule.

## Project Structure

### Documentation (this feature)

```text
specs/001-review-decision-records/
  spec.md  plan.md  research.md  data-model.md  quickstart.md  tasks.md
  contracts/review-map.md  contracts/adr-reading.md  contracts/rule-texts.md
```

### Source Code (repository root)

```text
docs/adr/review-map.md                      new
scripts/adr-reading.py                      new
scripts/review-reading.py                   one new section
scripts/tests/test_review_reading.py        new tests, one new header
.agents/skills/repo-review/SKILL.md         rule texts
docs/agents/pull-requests.md                rule 3
docs/engineering/startup-budgets.md         measured sizes
```

**Structure Decision**: the script is a separate file because the author runs it without a review, and `review-reading.py` already runs its helpers from `origin/main` in this way.
