# Contract-grade plan: cold-review-batched-reading (issue #948)

Revision 1.

This plan extends the batched-reading pattern from #827 (`scripts/plan-reading.py`) to cold reviews first, keeping implementation sessions deferred. Pull request 1 adds `scripts/review-reading.py` to print applicable rubric rules from `origin/main`, governance read-set greps, file pins, and optional linked plan output in one call. Pull request 2 updates `.agents/skills/repo-review/SKILL.md` so cold reviews start from that output and updates the three `cold-review` startup read budgets.

## Goal and authority

- **Issue:** #948. **Set name:** `cold-review-batched-reading`, an ordered set of two pull requests under `docs/agents/factory.md` "Item lifecycle" step 3 "Split by scope":
  1. `review-reading-wrapper`: `scripts/review-reading.py`, `scripts/tests/test_review_reading.py`, and its test step in `.github/workflows/dotnet-verification.yml`.
  2. `cold-review-reading-rule`: the starting-read rule in `.agents/skills/repo-review/SKILL.md` and the three `cold-review` cell budgets in `docs/engineering/startup-budgets.md`.
  Pull request 2 invokes `scripts/review-reading.py`, so it is built from `main` after pull request 1 merges. Pull request 1 depends on nothing.
- **Base commit:** `main` at `f8429459ebc10406601659f03ba65e60ffc581e0`.
- **Authorities, in creation order** (catch-up by `python3 -I scripts/issue-context.py catchup --issue 948 --role planning --format compact`, exit 0, on 2026-12-20; no thumbs-up required because no `parchwell-scenarios` run is involved):
  1. Issue #948 body (`haripraghash-bot`, `MEMBER`). Proposal and initial cold-review baseline only.
  2. [Comment 7884477894](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7884477894) (`haripraghash`, `MEMBER`, 2026-12-20): `Tool: Antigravity`, with `ready-for-agent` applied by `haripraghash` (`event 40011135912`).
  3. Parent origin on #827: [decision 7599410478](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/827#issuecomment-7599410478) point 4 (deferring extension to cold reviews, then implementation sessions) and [decision 7884394216](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/827#issuecomment-7884394216) (accepting the pass-mark gate reported in [comment 7884364102](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/827#issuecomment-7884364102), unblocking this extension).
  4. [Decision 7884517977](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7884517977) (`haripraghash-bot`, recording Hari's interactive chat approval `"yes to all"` on 2026-12-20): (1) bundle applicable rubric rule sections from `origin/main`, cross-references (`scripts/pin-search.py` and governance `git grep`), and linked approved plan reading list (via `scripts/plan-reading.py`) in one call; (2) set the pass mark from comprehensive cold reviews only; (3) ship cold reviews first with their own pass mark and keep implementation sessions deferred.

## Scope

### Pull request 1: `review-reading-wrapper`

- **Allowed files (3):**
  - `scripts/review-reading.py` (create)
  - `scripts/tests/test_review_reading.py` (create)
  - `.github/workflows/dotnet-verification.yml` (add 2 lines immediately after line 315: `- name: Test the cold review reading wrapper` and `run: python3 -I -m unittest discover -s scripts/tests -p test_review_reading.py -v`)
- **Forbidden paths:** every other file in the repository.
- **Hari-only paths:** all three files are under Hari-only paths (`/scripts/` and `/.*/` in `.github/CODEOWNERS`), so pull request 1 waits for Hari to merge.
- **Size estimate (estimate, 2026-12-20, basis: `scripts/plan-reading.py` is 288 lines):** 3 files, approximately 450 to 650 added lines.

### Pull request 2: `cold-review-reading-rule`

- **Allowed files (2):**
  - `.agents/skills/repo-review/SKILL.md` (insert the pinned paragraph R-1 in `## Steps`, immediately after step 1 and before step 2)
  - `docs/engineering/startup-budgets.md` (update only the three `cold-review` cell `budget` integers: `claude-code`, `codex`, and `antigravity`, matching B-1)
- **Forbidden paths:** every other file in the repository.
- **Hari-only paths:** both files are under Hari-only paths (`/.*/` and `/docs/` in `.github/CODEOWNERS`), so pull request 2 waits for Hari to merge.
- **Size estimate (estimate, 2026-12-20):** 2 files, approximately 15 to 25 changed lines.

## External contracts

### Pull request 1 (`scripts/review-reading.py`)

- **E1 (CLI):**
  `python3 -I scripts/review-reading.py --diff <DIFF_FILE> --comparison <REV> (--reviewed <REV> | --staged) [--main-rev <REV>] [--plan <PATH> --plan-rev <SHA>] [--max-lines <N>]`
  - Uses `argparse` with `allow_abbrev=False`.
  - `--diff` (required): path to a UTF-8 unified diff file (may be outside the repository).
  - `--comparison` (required): git revision of the comparison base.
  - Exactly one of `--reviewed <REV>` or `--staged` is required (mutually exclusive group).
  - `--main-rev` (optional, default `origin/main`): git revision used to read authoritative rule documents and baseline pin/grep searches.
  - `--plan <PATH>` and `--plan-rev <SHA>` (optional): must be supplied together; supplying only one is a usage error.
  - `--max-lines <N>` (optional, integer, default `200`, valid range `1` to `10000`): forwarded to `scripts/pin-search.py` and `scripts/plan-reading.py`.

- **E2 (Exit codes and stderr):**
  - `0`: success (including when warnings are emitted for missing `origin/main` files, unresolved rubric sections, or a failing linked-plan call).
  - `1`: `--diff` is empty or contains no `diff --git` file header.
  - `2`: usage error, `--max-lines` out of range, missing or conflicting `--reviewed`/`--staged`, only one of `--plan`/`--plan-rev` given, or `--comparison`, `--reviewed`, or `--main-rev` does not resolve to a commit.
  - `3`: not inside a git working tree, `--diff` cannot be opened or decoded as UTF-8, or an unexpected `git` command failure occurs while resolving required repository state.
  - On exit codes `1` to `3`, stdout is empty and stderr is one line starting with `review-reading: error: `.

- **E3 (Touched files):**
  - Parses every line starting with `diff --git ` in `--diff`, extracting both old and new repository-relative paths (handling `a/` and `b/` prefixes, renames, additions, deletions, and git C-quoted paths).
  - Produces a sorted, deduplicated list of touched paths (excluding `/dev/null`).
  - Prints them one per line under `== touched files ==`.

- **E4 (Rubric matching against `.agents/skills/repo-review/SKILL.md` lines 21-35):**
  Matches the touched file list against these deterministic rubric row identifiers:
  - `anything`: always matches (notes that `AGENTS.md` and `docs/agents/pull-requests.md` are already in cold-review startup reads and are not re-printed).
  - `governance`: any path equal to `AGENTS.md` or `CLAUDE.md`, or starting with `docs/agents/`, `.agents/skills/`, `.claude/`, or `.codex/`.
  - `items`: any path starting with `items/`. Adds `docs/agents/factory.md` sections `"Outcome responsibility"`, `"Authority reads"`, `"Decision log"`, `"Item lifecycle"`; `docs/agents/factory-planning.md`; `docs/agents/factory-control.md` `"Engineering choices"`; `docs/agents/factory-implementation.md` `"Standing approval"`; and `.agents/skills/plan-pr/SKILL.md` `"Plan rules"`.
  - `docs/engineering`: any path starting with `docs/engineering/`. Notes each changed document is read from the reviewed revision or diff.
  - `dotnet`: any path ending in `.cs`, `.csproj`, `.sln`, `.slnx`, or `Directory.Build.props` / `Directory.Packages.props`. Adds `docs/engineering/dotnet.md` and the ADR summary.
  - `terraform`: any path ending in `.tf`, `.tfvars`, or `.tftest.hcl`. Adds `docs/engineering/terraform.md`, `docs/adr/ADR-011.md`, and the ADR summary.
  - `scenarios`: any path starting with `scenarios/` or `results/`. Adds `AGENTS.md` verdict-integrity note and the ADR summary.
  - `workflows`: any path starting with `.github/workflows/`. Adds `AGENTS.md` safety rules 8 and 9 note and the ADR summary.
  - `scripts`: any path starting with `charts/`, `infra/scripts/`, or `scripts/`. Adds the ADR summary.
  - `adr`: any path starting with `docs/adr/`. Adds `docs/blueprint.md` section `4. Key decisions` (index) and notes changed ADR files.
  - `prose-retirement`: any path matching `scripts/*.py`, `scripts/*.mjs`, or under `tests/Parchwell.ArchitectureTests/`. Adds `.agents/skills/repo-review/SKILL.md` `"Prose retirement"` note.
  - For every rubric row naming `every ADR in docs/adr/`, the script prints `docs/blueprint.md` section `4. Key decisions` once (via `scripts/doc-section.py`) plus the sorted list of `docs/adr/ADR-*.md` paths at `--main-rev`, instead of dumping all 24 full ADR files (218,695 bytes on `origin/main`).
  - Rule documents and sections are read from `--main-rev` (using `git show` or `scripts/doc-section.py --rev <main_sha>`). If a requested document does not exist at `--main-rev`, the script emits a warning line in `== warnings ==` and reads it from `--reviewed` (or working tree/index when `--staged`) if available.
  - For every touched file, the script runs `scripts/pin-search.py --rev <main_sha> --max-lines <N> -- <path>` and prints stdout under `== pins ==`. If `pin-search.py` exits non-zero for a path (for example, a newly added file not yet at `--main-rev`), it records a warning line under `== warnings ==` and continues.

- **E5 (Governance read set, active when `governance` matches):**
  - Parses unified diff hunk headers (`@@ -old_start[,old_count] +new_start[,new_count] @@`) for touched governance files to locate changed line numbers on the comparison revision (removed lines) and reviewed revision (added lines).
  - For touched Markdown files under `docs/agents/`, locates each touched `## ` section (and its `### ` subsection headings) using the heading rules of `.agents/skills/repo-review/SKILL.md` line 45, and prints each touched section once from `--main-rev` under `== rubric documents ==` (falling back to the reviewed revision with a warning if new or if a section cannot be located).
  - For touched files under `.agents/skills/`, `.claude/`, or `.codex/`, prints the file from `--main-rev` (falling back with a warning if new). Note: files already printed once are not duplicated.
  - Computes search keys per `.agents/skills/repo-review/SKILL.md` line 45:
    - For each touched `## ` or `### ` heading (cut before the first ` (`): the double-quoted heading string and the lowercase hyphenated `#anchor`.
    - If a touched line lies in `AGENTS.md` `"Hard safety rules"`: adds `safety rule` (case-insensitive `-i`).
    - If a touched line lies in `docs/agents/pull-requests.md` `"Rules"`: adds `"Before opening a pull request"`.
    - For each touched file read in full under `.agents/skills/`, `.claude/`, or `.codex/`: adds its repo-relative path and (for a skill or agent definition) its directory/file base name.
  - Runs `git grep -n -F -e <key>` (plus `-i` for `safety rule`) against `docs/agents .agents/skills .claude .codex` twice per key: once at `<main_sha>` and once at `<reviewed_sha>` (or `--cached` when `--staged`).
  - Prints each executed command, its match count, and matching `file:line:text` lines under `== governance grep ==` (capped at `--max-lines` lines per command, noting truncation when capped).

- **E6 (Linked plan):**
  - When `--plan <PATH>` and `--plan-rev <SHA>` are provided, runs `python3 -I scripts/plan-reading.py <PATH> --plan-rev <SHA> --rev <main_sha> --max-lines <N>` (forwarding cwd as repo root).
  - On exit code `0`, prints stdout under `== linked plan ==`.
  - On non-zero exit code, omits the plan output, records the first stderr line in `== warnings ==`, and still exits `0`.

- **E7 (Output sections and summary):**
  Stdout uses these exact section headers in order:
  1. `== review-reading: diff=<diff>; comparison=<comp_sha>; reviewed=<rev_sha_or_staged>; main=<main_sha> ==`
  2. `== touched files ==`
  3. `== rubric matches ==`
  4. `== rubric documents ==`
  5. `== governance grep ==` (only when `governance` matched)
  6. `== pins ==`
  7. `== linked plan ==` (only when `--plan` and `--plan-rev` were supplied)
  8. `== warnings ==`
  9. `== summary ==`
  The single summary line is tab-separated:
  `touched <n>\trubric_rows <n>\tdocuments <n>\tgrep_commands <n>\tpins <n>\twarnings <n>`

### Pull request 2 (rule text and startup budgets)

- **R-1 (`.agents/skills/repo-review/SKILL.md`, inserted in `## Steps` immediately after step 1 and before step 2):**
  Exact text to insert (blank line before and after):
  > For a review with a frozen diff file, start step 2 with one run of `python3 -I scripts/review-reading.py --diff <diff file> --comparison <comparison revision> (--reviewed <reviewed revision> | --staged) [--plan <plan path> --plan-rev <plan commit>]`. That output is starting reading, not a ceiling: it covers the rubric rule documents, governance `git grep` hits, file pins and optional linked plan output it prints, and the reviewer opens any other file or section a finding needs. If the script fails, fall back to the manual reads in steps 2 to 4.
- **B-1 (`docs/engineering/startup-budgets.md`):**
  Update the `budget` integers of `cells.cold-review.claude-code`, `cells.cold-review.codex`, and `cells.cold-review.antigravity` to the exact values reported by `python3 -I scripts/startup-bytes.py measure --rev HEAD`. All other 12 cells, all `reads` arrays, and all `basis` strings stay unchanged.

## Requirements

- **P1.** WHEN `review-reading.py` is invoked with invalid arguments, missing/conflicting `--reviewed`/`--staged`, only one of `--plan`/`--plan-rev`, `--max-lines` outside `1..10000`, or an unresolvable commit ref, THEN it exits `2` with empty stdout and one stderr line starting with `review-reading: error: `.
- **P2.** WHEN `--diff` is unreadable, non-UTF-8, or invoked outside a git repository, THEN it exits `3` with empty stdout and one stderr line starting with `review-reading: error: `.
- **P3.** WHEN `--diff` is empty or has no `diff --git` headers, THEN it exits `1` with empty stdout and one stderr line starting with `review-reading: error: `.
- **P4.** WHEN `--diff` contains added, modified, deleted, renamed, or C-quoted paths, THEN `== touched files ==` lists each unique repo-relative path sorted, excluding `/dev/null`.
- **P5.** WHEN touched files match rubric rows in E4, THEN `== rubric matches ==` lists `anything` plus every matching row id, and `== rubric documents ==` prints each matched rule document/section from `--main-rev` without dumping all 24 ADR files.
- **P6.** WHEN a rule document named by a rubric row is absent at `--main-rev`, THEN the script warns in `== warnings ==`, falls back to the reviewed revision (or index for `--staged`) if present, and exits `0`.
- **P7.** WHEN `governance` matches, THEN the script computes search keys from touched sections/files per E5, runs `git grep -n -F -e <key>` (with `-i` for `safety rule`) against both `--main-rev` and `--reviewed`/`--cached`, and prints commands and match counts under `== governance grep ==`.
- **P8.** WHEN any touched file exists at `--main-rev`, THEN `== pins ==` includes the `scripts/pin-search.py` output for it; WHEN a touched file is absent at `--main-rev`, THEN a warning is appended under `== warnings ==` and the script exits `0`.
- **P9.** WHEN `--plan` and `--plan-rev` are both supplied, THEN `== linked plan ==` prints `scripts/plan-reading.py` output on exit `0`, or logs its first stderr line in `== warnings ==` on non-zero exit while exiting `0`.
- **P10.** WHEN `review-reading.py` succeeds, THEN stdout contains all required headers of E7 in fixed order and a `== summary ==` line whose six counts equal the emitted sections/items.

## Invariants and safety rules

- `scripts/review-reading.py` is strictly read-only, uses only Python standard library modules, never uses `shell=True`, always passes `--` before paths to `git` and sibling scripts, and performs no network calls.
- No change to `scripts/doc-section.py`, `scripts/pin-search.py`, or `scripts/plan-reading.py` is permitted.
- Authoritative rules are read from `--main-rev` first (default `origin/main`) so a branch diff cannot weaken the rules it is reviewed against.
- No workflow trigger is modified; `.github/workflows/dotnet-verification.yml` keeps its existing triggers unchanged.

## Test map

All tests live in `scripts/tests/test_review_reading.py`, using `unittest` and temporary git repositories (matching existing tests in `scripts/tests/`).

| Req | Named test | Inputs and boundary | Literal expected outcome |
|---|---|---|---|
| P1 | `test_cli_errors` | missing `--diff`, both `--reviewed` and `--staged`, neither, `--plan` without `--plan-rev`, `--max-lines 0`, `--max-lines 10001`, bad `--main-rev` | exit `2`, stdout `""`, stderr starts with `review-reading: error: ` |
| P2 | `test_environment_and_file_errors` | nonexistent `--diff`, invalid UTF-8 `--diff`, cwd outside git repo | exit `3`, stdout `""`, stderr starts with `review-reading: error: ` |
| P3 | `test_empty_diff` | empty file, and file containing only prose with no `diff --git` | exit `1`, stdout `""`, stderr starts with `review-reading: error: ` |
| P4 | `test_touched_files_parsing` | diff with add, delete, modify, rename, duplicate header, and quoted space path | exit `0`; `== touched files ==` has exact sorted unique paths, no `/dev/null` |
| P5 | `test_rubric_matching_and_adr_index` | diff touching `.cs`, `.tf`, `.github/workflows/x.yml`, `scripts/a.py` | exit `0`; `== rubric matches ==` includes `anything`, `dotnet`, `terraform`, `workflows`, `scripts`, `prose-retirement`; prints `docs/blueprint.md` section `4. Key decisions` and ADR path list, not full ADR contents |
| P6 | `test_main_rev_fallback_warning` | diff adding a new file under `docs/engineering/` absent on `--main-rev` | exit `0`; `== warnings ==` records fallback; reviewed/index content printed |
| P7 | `test_governance_read_set_grep` | diff modifying a `## ` section in `docs/agents/factory-planning.md` and a line in `AGENTS.md` `"Hard safety rules"` | exit `0`; `== governance grep ==` contains `git grep` lines for heading key, anchor key, and `-i -e "safety rule"` on both `--main-rev` and `--reviewed`/`--cached` |
| P8 | `test_pins_and_new_file_warning` | diff modifying an existing tracked file referenced by another file, plus adding a brand-new file | exit `0`; `== pins ==` lists reference hit for existing file; `== warnings ==` notes new file skipped/failed pin search |
| P9 | `test_linked_plan_pass_and_fail` | valid plan with reading-list block; and missing plan path | exit `0` both times; first prints `== linked plan ==` with `plan-reading` header; second omits section content and logs warning |
| P10 | `test_output_order_and_summary_counts` | multi-file diff exercising all sections | exit `0`; section headers appear strictly in E7 order; summary counts match exact emitted counts |

Standing fixture rule: Not applicable: no existing check or test fixture is tightened.

## Plan-check questions (a) to (e)

- **(a) Effort scaling with unknown runtime numbers and caps:** Pin search output per touched file and kind is capped by `--max-lines` (default `200`, max `10000`), matching `scripts/pin-search.py`. Governance `git grep` output per command is capped by `--max-lines`. ADR content is bounded to the `docs/blueprint.md` index plus sorted filenames rather than dumping all 24 ADR files (218,695 bytes).
- **(b) Stricter than parent plan:** Not stricter. It follows the same wrapper pattern and read-only contract as `scripts/plan-reading.py` (#827).
- **(c) External dependencies not on `main` or in the PR:** None. Pull request 1 uses only Python stdlib, `git`, and the existing `scripts/doc-section.py`, `scripts/pin-search.py`, and `scripts/plan-reading.py` on `main`. Pull request 2 depends only on pull request 1 merging first.
- **(d) Routes the plan depends on (on `main` at `f8429459ebc10406601659f03ba65e60ffc581e0`):**
  1. `.github/workflows/dotnet-verification.yml` lines 1-345 (required `.NET verification` check): runs unit tests added after line 315 and runs `python3 -I scripts/startup-bytes.py check --rev HEAD` at line 331.
  2. `scripts/startup-bytes.py` lines 29-46 and line 323: enforces that every cell budget in `docs/engineering/startup-budgets.md` matches the measured byte count and fails if a skill read sentence names an uncounted file in `AGENTS.md`, `CLAUDE.md`, or `docs/agents/*.md`. R-1 names no such file; B-1 updates the three `cold-review` cell budgets.
  3. `package.json` line 7 (`npm run check:docs`): advisory documentation link/markdown check.
  4. `.claude/agents/repo-reviewer.md` lines 4 and 9: grants `Bash` for read-only checks and directs following `.agents/skills/repo-review/SKILL.md` exactly.
  5. `docs/agents/antigravity.md` line 26: directs the Antigravity `research` subagent to follow `.agents/skills/repo-review/SKILL.md` exactly.
  6. Note: Codex hosted review and Hari's merge review are judgements, not routes.
- **(e) Inputs of checks defined by the plan:** `none`. `scripts/review-reading.py` is a read helper that prints context; it does not judge data validity or gate merges.

## Deployment assumptions

None. All behaviour is local Python and `git` verified offline by `unittest`.

## Acceptance commands

Each pull request records the command, its head SHA, and the result in its description.

- **Pull request 1 (`review-reading-wrapper`):**
  - `python3 -I -m unittest discover -s scripts/tests -p test_review_reading.py -v`: all tests pass.
  - `git diff origin/main -- .github/workflows/dotnet-verification.yml`: shows only the 2-line test step added after line 315.
  - Smoke run on a diff generated against `origin/main` (recorded in PR notes with exit code `0`, output byte size, and `== summary ==` line).
- **Pull request 2 (`cold-review-reading-rule`):**
  - `python3 -I scripts/startup-bytes.py check --rev HEAD`: `startup-bytes: PASS 15 cells`, recording the three updated `cold-review` budgets before and after.
  - `npm run check:docs`: no warning in `.agents/skills/repo-review/SKILL.md` or `docs/engineering/startup-budgets.md`.
  - `git diff origin/main -- .agents/skills/repo-review/SKILL.md`: shows only the exact R-1 paragraph.

## Deferred work

- **Pass-mark measurement (comprehensive cold reviews only; decision 7884517977 point 2).** Not on the verdict path.
  - Who: the session Hari directs after pull request 2 merges; pull request 2's implementing session names it in its completion comment.
  - Stage: after the first 3 measurable comprehensive cold reviews posted after pull request 2's merge time.
  - How: per comprehensive cold review, count API requests and sums of `cache_creation_input_tokens` and `cache_read_input_tokens` from local `repo-reviewer` transcripts (same aggregate-only script method as #827 comment `7596642894`), or from Braintrust once available.
  - Baseline (5 most recent comprehensive cold reviews measured locally on 2026-12-20; 2026-12-13 UTC):
    - `40` requests / `138613` newly cached / `3568287` cache-read
    - `43` requests / `170963` newly cached / `4759564` cache-read
    - `28` requests / `85006` newly cached / `1565301` cache-read
    - `38` requests / `136096` newly cached / `2954967` cache-read
    - `44` requests / `134297` newly cached / `3917964` cache-read
    - Medians: `40` requests, `136096` newly cached tokens, `3568287` cache-read tokens.
  - Pass mark: a comprehensive cold review passes when API requests are below `40`, `cache_creation_input_tokens` below `136096`, and `cache_read_input_tokens` below `3568287`. The rule passes when all 3 pass. Any failure is examined for its cause before anyone proposes a revert; a revert is Hari's decision.
  - Cap and exhaustion: 3 measured comprehensive cold reviews, examining at most 6 comprehensive cold reviews; skip any review that neither source can measure (Codex or Antigravity, or no transcript). If 6 are examined without 3 measured: `record the gap and continue`.
  - Completion evidence: one comment on #948 with per-review aggregate numbers and pass or fail, no private paths or session IDs.
  - Gate it blocks: extension to implementation sessions below.
- **Extension to implementation sessions (decision 7884517977 point 3).** Not on the verdict path. Who: a later plan on #948 or a new issue Hari names. Prerequisites: the cold-review pass-mark comment reports a pass, and before-numbers exist for implementation sessions. Completion evidence: that plan's approval. Gate: none in this set.

## Reading list

```reading-list
base f8429459ebc10406601659f03ba65e60ffc581e0
section .agents/skills/repo-review/SKILL.md heading Steps
section .agents/skills/repo-review/SKILL.md heading Rubric
section .agents/skills/repo-review/SKILL.md heading Governance read set
section .agents/skills/repo-review/SKILL.md heading Prose retirement
section docs/blueprint.md heading 4. Key decisions
section docs/engineering/startup-budgets.md lines 336-402
section .github/workflows/dotnet-verification.yml lines 308-334
section .claude/agents/repo-reviewer.md lines 1-11
section docs/agents/antigravity.md heading Before opening a pull request
section docs/agents/antigravity.md heading Plan check
section scripts/startup-bytes.py lines 1-46
section scripts/doc-section.py lines 1-38
section scripts/pin-search.py lines 1-40
section scripts/plan-reading.py lines 1-64
section package.json lines 1-18
section .github/CODEOWNERS lines 1-19
section Directory.Build.props lines 1-5
section Directory.Packages.props lines 1-5
section scripts/issue-context.py lines 1-20
section docs/agents/factory-planning.md heading Contract-grade plans and plan-check subagents
section docs/agents/factory.md heading Item lifecycle
section docs/agents/factory-control.md heading Engineering choices
section docs/agents/factory-implementation.md heading Standing approval
section .agents/skills/plan-pr/SKILL.md heading Plan rules
section docs/engineering/dotnet.md lines 1-10
section docs/engineering/terraform.md lines 1-10
section docs/adr/ADR-011.md lines 1-10
section docs/agents/pull-requests.md heading Rules
section AGENTS.md heading Hard safety rules
section CLAUDE.md lines 1-10
change scripts/review-reading.py
change scripts/tests/test_review_reading.py
change .github/workflows/dotnet-verification.yml
change .agents/skills/repo-review/SKILL.md
change docs/engineering/startup-budgets.md
```

## Sources

- Issue #948 body, comment `7884477894`, and decision `7884517977`.
- Issue #827 decision `7599410478` point 4, comment `7596642894` (measurement script), comment `7884364102`, and decision `7884394216`.
- Local `repo-reviewer` transcripts measured on 2026-12-20 (aggregate counts only).
- Repository files at `f8429459ebc10406601659f03ba65e60ffc581e0` listed in `## Reading list`.

## Open questions for Hari

None.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract (E1 to E7, R-1, B-1), a requirement (P1 to P10), an invariant, or the scope above, including any file outside its pull request's allowed list.
