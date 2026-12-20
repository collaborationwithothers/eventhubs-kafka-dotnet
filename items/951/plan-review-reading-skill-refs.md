# Contract-grade plan: review-reading-skill-refs (issue #951)

Revision 1.

This plan replaces the hard-coded `.agents/skills/repo-review/SKILL.md` line-number references in `scripts/review-reading.py` and `scripts/tests/test_review_reading.py` with section and step citations (`"Steps" step 2` and `"Governance read set"`). After PR #952 inserted two lines into `.agents/skills/repo-review/SKILL.md`, lines 13, 45, and 47 shifted to 15, 47, and 49, making those references stale. Citing headings and steps matches the existing `"Prose retirement"` citations in `scripts/review-reading.py` so future edits to `.agents/skills/repo-review/SKILL.md` do not invalidate warning text.

## Goal and authority

- **Issue:** #951. **Pull request name:** `review-reading-skill-refs` (single pull request, no split needed).
- **Base commit:** `main` at `8d91138a3ae8036c15d27a033f8b156a2cd71c44` (merge commit of PR #952).
- **Authorities, in creation order** (catch-up by `python3 scripts/issue-context.py catchup --issue 951 --role planning --format compact`, exit 0, on 2026-12-20; no thumbs-up required because no `parchwell-scenarios` run is involved):
  1. Issue #951 body (`haripraghash-bot`, `MEMBER`). Follow-up proposal from PR #952 round 1 cold review (`docs/agents/pull-requests.md` rule 8), listing all seven stale references verified at `8aa89ba3dd30d22aee6deea425f42426971d271d` and suggesting section/step citations.
  2. [Decision 7891046422](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/951#issuecomment-7891046422) (`haripraghash-bot`, recording Hari's interactive chat decision `"A"` on 2026-12-20): Option A, replace the hard-coded `.agents/skills/repo-review/SKILL.md` line-number references in `scripts/review-reading.py` and `scripts/tests/test_review_reading.py` with section/step citations (`"Steps" step 2` and `"Governance read set"`), matching existing `"Prose retirement"` citations at `scripts/review-reading.py:338` and `scripts/review-reading.py:356`.
- **Missing prerequisites before implementation (see `## Open questions for Hari`):** Issue #951 has no `Tool:` comment and no `ready-for-agent` label yet. Under `AGENTS.md` "Implementer and reviewer", Hari names the tool before applying `ready-for-agent`.

## Scope

- **Allowed files to change (2 files; both sit under Hari-only protected path `/scripts/` in `.github/CODEOWNERS`):**
  - `scripts/review-reading.py`
  - `scripts/tests/test_review_reading.py`
- **Paths that must not change:** everything else, including `.agents/skills/repo-review/SKILL.md`, `.github/workflows/dotnet-verification.yml`, `docs/`, `scripts/doc-section.py`, `scripts/pin-search.py`, and `scripts/plan-reading.py`.
- **Size estimate:** estimate, 2 files, roughly +25 / -7 lines (basis: 5 single-line replacements in `scripts/review-reading.py`, 2 assertion updates plus 1 assertion line and 1 small preamble-warning test method in `scripts/tests/test_review_reading.py`, measured 2026-12-20). Size is reported, not enforced.
- **No `Deferred work` section needed:** all work completes in this single pull request.

## External contracts

Exact replacement strings in `scripts/review-reading.py` (relative to `8d91138a3ae8036c15d27a033f8b156a2cd71c44`):

| Line | Current text | Replacement text |
|---:|---|---|
| 525 | `"(.agents/skills/repo-review/SKILL.md line 13)"` | `'(.agents/skills/repo-review/SKILL.md "Steps" step 2)'` |
| 553 | `"(.agents/skills/repo-review/SKILL.md line 47)"` | `'(.agents/skills/repo-review/SKILL.md "Governance read set")'` |
| 637 | `"(.agents/skills/repo-review/SKILL.md line 47)"` | `'(.agents/skills/repo-review/SKILL.md "Governance read set")'` |
| 643 | `# Search keys per .agents/skills/repo-review/SKILL.md line 45 (preambles have none).` | `# Search keys per .agents/skills/repo-review/SKILL.md "Governance read set" (preambles have none).` |
| 691 | `".agents/skills/repo-review/SKILL.md line 47 full read-set fallback applies"` | `'.agents/skills/repo-review/SKILL.md "Governance read set" full read-set fallback applies'` |

Exact test assertion updates and additions in `scripts/tests/test_review_reading.py`:

- Line 373 (`test_governance_read_set_grep`): `self.assertIn("SKILL.md line 47", warnings_text)` -> `self.assertIn('SKILL.md "Governance read set"', warnings_text)`
- Line 418 (`test_governance_grep_error_warning`): `self.assertIn("SKILL.md line 47", warnings_text)` -> `self.assertIn('SKILL.md "Governance read set"', warnings_text)`
- `test_main_rev_fallback_warning` (after line 336): add `self.assertIn('SKILL.md "Steps" step 2', warnings_text)`
- New test method `test_governance_preamble_fallback_warning` in `scripts/tests/test_review_reading.py`: exercises modifying a preamble line in a `docs/agents/*.md` file that exists at `--main-rev` and asserts the warning cites `SKILL.md "Governance read set"`.

No CLI flag, exit code, output section header, or summary count changes.

## Requirements

- **R1.** WHEN a rubric or governance document is absent at `--main-rev` and falls back to the reviewed revision or staged index (`scripts/review-reading.py:525`), THEN the warning cites `.agents/skills/repo-review/SKILL.md "Steps" step 2` with no raw line number.
- **R2.** WHEN a touched `##` section cannot be located at `--main-rev`, a `docs/agents/*.md` preamble is touched at `--main-rev`, or `git grep` exits `>= 2` (`scripts/review-reading.py:553,637,691`), THEN the warning cites `.agents/skills/repo-review/SKILL.md "Governance read set"` with no raw line number.
- **R3.** WHEN `scripts/review-reading.py` documents search-key rules in its inline comment (`scripts/review-reading.py:643`), THEN the comment cites `.agents/skills/repo-review/SKILL.md "Governance read set"` with no raw line number.
- **R4.** WHEN `scripts/review-reading.py` and `scripts/tests/test_review_reading.py` are searched for `SKILL.md line `, THEN zero matches remain.

## Invariants and safety rules

- No behavioral change to `scripts/review-reading.py`: exit codes, stdout section order, summary counts, fallback selection, and read-only stdlib-only execution stay identical.
- No existing test assertion is loosened, deleted, or skipped; the two assertions in `scripts/tests/test_review_reading.py` change solely to match the approved Option A wording (Decision `7891046422`), and two assertions/tests are added.
- Only `scripts/review-reading.py` and `scripts/tests/test_review_reading.py` may be modified.

## Test map

All tests live in `scripts/tests/test_review_reading.py` (`unittest`).

| Req | Named test | Inputs and boundary | Literal expected outcome |
|---|---|---|---|
| R1 | `test_main_rev_fallback_warning` | Stage a brand-new `docs/engineering/new-doc.md` absent at `self.base` with `--staged` | exit `0`; `warnings_text` contains `SKILL.md "Steps" step 2` and `staged index` |
| R2 | `test_governance_read_set_grep` | Branch adds `## Brand new heading` (absent at `self.base`) to existing `docs/agents/factory-planning.md` | exit `0`; `warnings_text` contains `SKILL.md "Governance read set"` and prints full file from `self.base` |
| R2 | `test_governance_preamble_fallback_warning` | Branch modifies preamble text before the first `## ` heading in `docs/agents/factory-planning.md` (exists at `self.base`) | exit `0`; `warnings_text` contains `preamble touched` and `SKILL.md "Governance read set"`, and prints full file from `self.base` |
| R2 | `test_governance_grep_error_warning` | Shim `git grep` returning exit `2` on a `CLAUDE.md` heading change | exit `0`; `warnings_text` contains `git grep failed (exit 2)` and `SKILL.md "Governance read set"` |
| R3, R4 | Acceptance grep command | `git grep -n 'SKILL\.md line ' -- scripts/review-reading.py scripts/tests/test_review_reading.py` | exit `1` (0 matches) |

Standing fixture rule: no check is tightened and no fixture is changed except the two updated warning-string assertions above per Decision `7891046422`.

## Plan-check questions (a) to (e)

- **(a) Effort scaling with unknown runtime numbers and caps:** None. Fixed 5 replacements in `scripts/review-reading.py` and fixed test updates in `scripts/tests/test_review_reading.py`.
- **(b) Stricter than parent plan:** Not stricter. Replaces stale line-number literals in existing warning strings and comment with section/step citations (Decision `7891046422`).
- **(c) External dependencies not on `main` or in the PR:** None. Uses only Python stdlib, `git`, and files already on `main` at `8d91138a3ae8036c15d27a033f8b156a2cd71c44`.
- **(d) Routes the plan depends on (`origin/main` at `8d91138a3ae8036c15d27a033f8b156a2cd71c44`):**
  1. `.github/workflows/dotnet-verification.yml` lines 316-317 (`Test the cold review reading wrapper`): runs `python3 -I -m unittest discover -s scripts/tests -p test_review_reading.py -v`, which executes all tests in `scripts/tests/test_review_reading.py` and passes when R1-R2 hold.
  2. `scripts/docs-skip-gate.py` lines 136-166: classifies changes under `scripts/` as `docs_only=false` (`non_doc_path`), so full `.NET verification` runs.
  3. `scripts/startup-bytes.py` lines 29-48: neither `scripts/review-reading.py` nor `scripts/tests/test_review_reading.py` is counted in any startup budget cell, so `startup-bytes.py check --rev HEAD` is unaffected.
  4. `package.json` line 7 (`npm run check:docs`): scans tracked Markdown files only; unaffected by Python-only changes.
  5. `.github/CODEOWNERS` line 1-19: `/scripts/` is a Hari-only protected path, so the pull request waits for Hari to approve and merge.
- **(e) Inputs of checks defined by the plan:** `none`. This plan changes warning strings, one comment, and tests; it adds or changes no check, validator, or gate.

## Deployment assumptions

None.

## Acceptance commands

Record each command, its head SHA, and the result in the pull request description:

- `python3 -I -m unittest discover -s scripts/tests -p test_review_reading.py -v`: all tests pass (including `test_governance_preamble_fallback_warning` and updated assertions).
- `git grep -n 'SKILL\.md line ' -- scripts/review-reading.py scripts/tests/test_review_reading.py`: exit `1` (0 matches).
- `git diff origin/main --stat`: lists only `scripts/review-reading.py` and `scripts/tests/test_review_reading.py`.

## Reading list

```reading-list
base 8d91138a3ae8036c15d27a033f8b156a2cd71c44
section scripts/review-reading.py lines 335-358
section scripts/review-reading.py lines 515-560
section scripts/review-reading.py lines 625-646
section scripts/review-reading.py lines 680-694
section scripts/tests/test_review_reading.py lines 318-385
section scripts/tests/test_review_reading.py lines 405-420
section .agents/skills/repo-review/SKILL.md heading Steps
section .agents/skills/repo-review/SKILL.md heading Governance read set
section .github/workflows/dotnet-verification.yml lines 310-320
section scripts/docs-skip-gate.py lines 133-168
section scripts/startup-bytes.py lines 29-48
section package.json lines 1-18
section .github/CODEOWNERS lines 1-19
section AGENTS.md heading Implementer and reviewer
section CLAUDE.md lines 1-10
section docs/agents/factory-planning.md heading Item lifecycle step 1: Plan and plan check
section docs/agents/pull-requests.md heading Rules
section scripts/doc-section.py lines 1-20
section scripts/issue-context.py lines 1-20
section scripts/pin-search.py lines 1-20
section scripts/plan-reading.py lines 1-20
change scripts/review-reading.py
change scripts/tests/test_review_reading.py
```

## Sources

- Issue #951 body and [Decision 7891046422](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/951#issuecomment-7891046422).
- PR #952 (`8d91138a3ae8036c15d27a033f8b156a2cd71c44`), which inserted two lines after line 12 of `.agents/skills/repo-review/SKILL.md`.
- Repository files at `8d91138a3ae8036c15d27a033f8b156a2cd71c44` listed in `## Reading list`.

## Open questions for Hari

1. **Tool assignment and `ready-for-agent`:** Issue #951 currently has no `Tool:` comment and no `ready-for-agent` label. Before implementation starts, confirm the implementing tool by posting `Tool: Antigravity` (or another tool) on issue #951, then apply `ready-for-agent`.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change any replacement string in `## External contracts`, any requirement (R1 to R4), an invariant, or the 2-file scope above.
