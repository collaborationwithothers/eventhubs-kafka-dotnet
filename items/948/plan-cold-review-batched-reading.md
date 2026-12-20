# Contract-grade plan: cold-review-batched-reading (issue #948)

Revision 2. Changes since Revision 1 (from [plan check 7884577568](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7884577568)):
- Added `infra/scripts/phase/tests/test_workflow.py` (`BASE_WORKFLOWS` SHA-256 update and comment line) to PR 1 scope, size estimate, question (d), acceptance commands, and reading list (finding 1).
- Fixed `E4`, `P8`, and `test_pins_and_new_file_warning` to detect absent files from `scripts/pin-search.py`'s `\tsummary\tabsent\t` row on exit `0` while still warning on non-zero exit (finding 2).
- Added `CLAUDE.md` printing to E4 `governance`, aligned E5 touched-heading/anchor/comparison-vs-reviewed lookup with `.agents/skills/repo-review/SKILL.md` lines 41 and 45 (noting `Cited sections` stays manual), and specified `git grep` exit `1` vs `>=2` handling (finding 3).
- Moved the pass-mark rule choice (median vs lowest-before-check) and confirmation of the 5-review comprehensive baseline sample (adding exact timestamp `2026-12-13T08:07:43Z` for the 5th row) into `## Open questions for Hari` (finding 4).
- Clarified `R-1` and `## Deployment assumptions` for Antigravity's `research` subagent (whose tool metadata in `docs/agents/antigravity.md` line 26 does not confirm shell execution): caller runs `review-reading.py` before invoking the subagent or falls back to manual reads (finding 5).
- Recorded the 8-second ordering between `ready-for-agent` (`2026-12-20T09:48:14Z`) and `Tool: Antigravity` (`2026-12-20T09:48:22Z`) and asked Hari to confirm in `## Open questions for Hari` (finding 6).
- Applied all non-blocking reading-list, CommonMark indentation, `E7` counter definitions, `E4` glob (`Directory.*.props`, `prose-retirement`), and `P5` test-map refinements.

This plan extends the batched-reading pattern from #827 (`scripts/plan-reading.py`) to cold reviews first, keeping implementation sessions deferred. Pull request 1 adds `scripts/review-reading.py` to print applicable rubric rules from `origin/main`, governance read-set greps, file pins, and optional linked plan output in one call. Pull request 2 updates `.agents/skills/repo-review/SKILL.md` so cold reviews start from that output and updates the three `cold-review` startup read budgets.

## Goal and authority

- **Issue:** #948. **Set name:** `cold-review-batched-reading`, an ordered set of two pull requests under `docs/agents/factory.md` "Item lifecycle" step 3 "Split by scope":
  1. `review-reading-wrapper`: `scripts/review-reading.py`, `scripts/tests/test_review_reading.py`, `.github/workflows/dotnet-verification.yml`, and `infra/scripts/phase/tests/test_workflow.py`.
  2. `cold-review-reading-rule`: the starting-read instruction in `.agents/skills/repo-review/SKILL.md` and the three `cold-review` cell budgets in `docs/engineering/startup-budgets.md`.
  Pull request 2 invokes `scripts/review-reading.py`, so it is built from `main` after pull request 1 merges. Pull request 1 depends on nothing.
- **Base commit:** `main` at `f8429459ebc10406601659f03ba65e60ffc581e0`.
- **Authorities, in creation order** (catch-up by `python3 -I scripts/issue-context.py catchup --issue 948 --role planning --format compact`, exit 0, on 2026-12-20; no thumbs-up required because no `parchwell-scenarios` run is involved):
  1. Issue #948 body (`haripraghash-bot`, `MEMBER`). Proposal and initial cold-review baseline only.
  2. `ready-for-agent` label (`event 40011135912`, applied by `haripraghash` at `2026-12-20T09:48:14Z`) and [comment 7884477894](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7884477894) (`haripraghash`, `MEMBER`, posted at `2026-12-20T09:48:22Z`, 8 seconds after the label): `Tool: Antigravity`. See `## Open questions for Hari` item 3 for confirmation.
  3. Parent origin on #827: [decision 7599410478](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/827#issuecomment-7599410478) point 4 (deferring extension to cold reviews, then implementation sessions) and [decision 7884394216](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/827#issuecomment-7884394216) (accepting the pass-mark gate reported in [comment 7884364102](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/827#issuecomment-7884364102), unblocking this extension).
  4. [Decision 7884517977](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7884517977) (`haripraghash-bot`, recording Hari's interactive chat approval `"yes to all"` on 2026-12-20): (1) bundle applicable rubric rule sections from `origin/main`, cross-references (`scripts/pin-search.py` and governance `git grep`), and linked approved plan reading list (via `scripts/plan-reading.py`) in one call; (2) set the pass mark from comprehensive cold reviews only; (3) ship cold reviews first with their own pass mark and keep implementation sessions deferred.

## Scope

### Pull request 1: `review-reading-wrapper`

- **Allowed files (4):**
  - `scripts/review-reading.py` (create)
  - `scripts/tests/test_review_reading.py` (create)
  - `.github/workflows/dotnet-verification.yml` (add 2 lines immediately after line 315: `- name: Test the cold review reading wrapper` and `run: python3 -I -m unittest discover -s scripts/tests -p test_review_reading.py -v`)
  - `infra/scripts/phase/tests/test_workflow.py` (update only `BASE_WORKFLOWS['.github/workflows/dotnet-verification.yml']` at line 870 to the new SHA-256 of `.github/workflows/dotnet-verification.yml`, and append `, and the cold review reading wrapper tests of issue #948` before the trailing period of line 865)
- **Forbidden paths:** every other file in the repository.
- **Hari-only paths:** `.github/workflows/dotnet-verification.yml` (`/.*/`), `scripts/review-reading.py`, and `scripts/tests/test_review_reading.py` (`/scripts/`) are under Hari-only paths in `.github/CODEOWNERS`, so pull request 1 waits for Hari to merge.
- **Size estimate (estimate, 2026-12-20, basis: `scripts/plan-reading.py` is 288 lines):** 4 files, approximately 460 to 660 changed/added lines.

### Pull request 2: `cold-review-reading-rule`

- **Allowed files (2):**
  - `.agents/skills/repo-review/SKILL.md` (insert the indented paragraph R-1 inside step 1 of `## Steps`, immediately after line 12 and before line 13)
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
  - `--max-lines <N>` (optional, integer, default `200`, valid range `1` to `10000`): forwarded to `scripts/pin-search.py` and `scripts/plan-reading.py`, and caps each `git grep` command's emitted match lines in E5.

- **E2 (Exit codes and stderr):**
  - `0`: success (including when warnings are emitted for missing `origin/main` files, absent pin-search targets, failing `git grep` exit `>=2`, or a failing linked-plan call).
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
  - `governance`: any path equal to `AGENTS.md` or `CLAUDE.md`, or starting with `docs/agents/`, `.agents/skills/`, `.claude/`, or `.codex/`. Prints `CLAUDE.md` in full from `--main-rev` (since `CLAUDE.md` is not in the three `cold-review` startup read cells in `docs/engineering/startup-budgets.md` lines 336-402), and triggers E5.
  - `items`: any path starting with `items/`. Prints `docs/agents/factory.md` sections `"Outcome responsibility"`, `"Authority reads"`, `"Decision log"`, `"Item lifecycle"`; `docs/agents/factory-planning.md`; `docs/agents/factory-control.md` `"Engineering choices"`; `docs/agents/factory-implementation.md` `"Standing approval"`; and `.agents/skills/plan-pr/SKILL.md` `"Plan rules"`.
  - `docs/engineering`: any path starting with `docs/engineering/`. Notes each changed document is read from the reviewed revision or diff.
  - `dotnet`: any path ending in `.cs`, `.csproj`, `.sln`, `.slnx`, or matching `Directory.*.props` (via `fnmatch` on the basename). Prints `docs/engineering/dotnet.md` and the ADR summary.
  - `terraform`: any path ending in `.tf`, `.tfvars`, or `.tftest.hcl`. Prints `docs/engineering/terraform.md`, `docs/adr/ADR-011.md`, and the ADR summary.
  - `scenarios`: any path starting with `scenarios/` or `results/`. Prints an `AGENTS.md` verdict-integrity note and the ADR summary.
  - `workflows`: any path starting with `.github/workflows/`. Prints an `AGENTS.md` safety rules 8 and 9 note and the ADR summary.
  - `scripts`: any path starting with `charts/`, `infra/scripts/`, or `scripts/`. Prints the ADR summary.
  - `adr`: any path starting with `docs/adr/`. Prints `docs/blueprint.md` section `4. Key decisions` (index) and notes changed ADR files.
  - `prose-retirement`: any path matching `scripts/**/*.py`, `scripts/**/*.mjs`, `tests/Parchwell.ArchitectureTests/**`, or `.editorconfig` (note: analyzer rules in `Directory.*.props` also match `dotnet` and carry a note to check `.agents/skills/repo-review/SKILL.md` `"Prose retirement"` manually if an analyzer rule is added or widened).
  - For every rubric row naming `every ADR in docs/adr/`, the script prints `docs/blueprint.md` section `4. Key decisions` once (via `scripts/doc-section.py`) as one document entry and the sorted list of `docs/adr/ADR-*.md` paths at `--main-rev` as one document entry, instead of dumping all 24 full ADR files (218,695 bytes on `origin/main`).
  - Rule documents and sections are read from `--main-rev` (using `git show` or `scripts/doc-section.py --rev <main_sha>`). If a requested document does not exist at `--main-rev`, the script emits a warning line in `== warnings ==` and reads it from `--reviewed` (or index/working tree when `--staged`) if available.
  - For every touched file, the script runs `scripts/pin-search.py --rev <main_sha> --max-lines <N> -- <path>` and prints stdout under `== pins ==`. Because `scripts/pin-search.py` lines 146-201 exit `0` for absent paths and emit `<path>\tsummary\tabsent\t0 files\t0 hits`, `review-reading.py` detects absent files by checking for a `\tsummary\tabsent\t` line in stdout and records a warning line in `== warnings ==` (e.g., `<path>: absent at <main_sha> (pin-search reported absent)`). If `pin-search.py` exits non-zero (exit `2` or `3`), it also records a warning line under `== warnings ==` with the first stderr line and continues.

- **E5 (Governance read set, active when `governance` matches):**
  - Parses unified diff hunk headers (`@@ -old_start[,old_count] +new_start[,new_count] @@`) for touched files in `AGENTS.md`, `CLAUDE.md`, and Markdown files under `docs/agents/` to locate removed/changed line numbers on `--comparison` and added/changed line numbers on `--reviewed` (or working tree/index when `--staged`).
  - For touched Markdown files under `docs/agents/`, locates each touched `## ` section (and any touched `### ` subsection headings) on `--comparison` and `--reviewed`/`--staged`, and prints each touched section once from `--main-rev` under `== rubric documents ==` (falling back to the reviewed revision/index with a warning if new or if a section cannot be located).
  - For touched files under `.agents/skills/`, `.claude/`, or `.codex/`, prints the file from `--main-rev` (falling back with a warning if new). Files already printed once are not duplicated.
  - Computes search keys per `.agents/skills/repo-review/SKILL.md` line 45:
    - For each touched `## ` or `### ` heading in `AGENTS.md`, `CLAUDE.md`, or `docs/agents/*.md` (taken on `--comparison` and `--reviewed`/`--staged`, cut before the first ` (`): the double-quoted heading string, and the `#anchor` key formed by lowercasing, replacing each space with `-`, and removing every character other than ASCII letters, digits, or `-`.
    - If a touched line lies in `AGENTS.md` `"Hard safety rules"`: adds `safety rule` (case-insensitive `-i`).
    - If a touched line lies in `docs/agents/pull-requests.md` `"Rules"`: adds `"Before opening a pull request"`.
    - For each touched file read in full under `.agents/skills/`, `.claude/`, or `.codex/`: adds its repo-relative path and (for a skill or agent definition) its directory/file base name.
  - Explicitly leaves `.agents/skills/repo-review/SKILL.md` line 42 item 2 (`Cited sections`) as a manual read step (not automated by `review-reading.py`).
  - Runs `git grep -n -F -e <key>` (plus `-i` for `safety rule`) against `docs/agents .agents/skills .claude .codex` twice per key: once at `<main_sha>` and once at `<reviewed_sha>` (or `--cached` when `--staged`).
  - Exit code handling for each `git grep`:
    - `0`: matches found; emit command, total match count, and matching `file:line:text` lines (capped at `--max-lines`, noting truncation if capped).
    - `1`: zero matches (normal outcome); emit command and `0 matches` with no warning.
    - `>=2`: `git grep` error; emit command and first stderr line, append a warning under `== warnings ==` noting that `.agents/skills/repo-review/SKILL.md` line 47's full read-set fallback applies if needed, and exit `0`.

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
  Counter definitions:
  - `touched`: number of unique paths emitted under `== touched files ==`.
  - `rubric_rows`: number of row IDs emitted under `== rubric matches ==` (always includes `anything`).
  - `documents`: number of emitted document/section/index/list blocks under `== rubric documents ==` (the `docs/blueprint.md` ADR index block and the sorted `docs/adr/ADR-*.md` path-list block count as 2 separate entries when emitted).
  - `grep_commands`: number of `git grep` commands executed under `== governance grep ==` (`0` when omitted).
  - `pins`: number of touched paths for which `scripts/pin-search.py` was invoked under `== pins ==`.
  - `warnings`: number of warning lines emitted under `== warnings ==`.

### Pull request 2 (rule text and startup budgets)

- **R-1 (`.agents/skills/repo-review/SKILL.md`, inserted inside step 1 of `## Steps`, immediately after line 12 and before line 13, indented 3 spaces to keep the CommonMark ordered list intact):**
  Exact text to insert (with one blank line before it and no extra blank line breaking the list after it):
  ```markdown
     For a review with a frozen diff file, start step 2 with one run of `python3 -I scripts/review-reading.py --diff <diff file> --comparison <comparison revision> (--reviewed <reviewed revision> | --staged) [--plan <plan path> --plan-rev <plan commit>]` (when the reviewing subagent has no shell tool, the calling session runs this first and passes its output file). That output is starting reading, not a ceiling: it covers the rubric sections, `CLAUDE.md` when `governance` matches, the ADR index plus filename list (not full ADR texts), touched-section governance `git grep` hits, file pins, and optional linked plan output it prints; `Cited sections` in "Governance read set" item 2 stays a manual read, and the reviewer opens any other file, ADR, or section a finding needs. If the script fails, fall back to the manual reads in steps 2 to 4.
  ```
- **B-1 (`docs/engineering/startup-budgets.md`):**
  Update the `budget` integers of `cells.cold-review.claude-code`, `cells.cold-review.codex`, and `cells.cold-review.antigravity` to the exact values reported by `python3 -I scripts/startup-bytes.py measure --rev HEAD`. All other 12 cells, all `reads` arrays, and all `basis` strings stay unchanged.

## Requirements

- **P1.** WHEN `review-reading.py` is invoked with invalid arguments, missing/conflicting `--reviewed`/`--staged`, only one of `--plan`/`--plan-rev`, `--max-lines` outside `1..10000`, or an unresolvable commit ref, THEN it exits `2` with empty stdout and one stderr line starting with `review-reading: error: `.
- **P2.** WHEN `--diff` is unreadable, non-UTF-8, or invoked outside a git repository, THEN it exits `3` with empty stdout and one stderr line starting with `review-reading: error: `.
- **P3.** WHEN `--diff` is empty or has no `diff --git` headers, THEN it exits `1` with empty stdout and one stderr line starting with `review-reading: error: `.
- **P4.** WHEN `--diff` contains added, modified, deleted, renamed, or C-quoted paths, THEN `== touched files ==` lists each unique repo-relative path sorted, excluding `/dev/null`.
- **P5.** WHEN touched files match rubric rows in E4, THEN `== rubric matches ==` lists `anything` plus every matching row id, and `== rubric documents ==` prints `CLAUDE.md` for `governance`, each matched rule document/section from `--main-rev`, and the ADR index plus sorted filename list without dumping all 24 ADR files.
- **P6.** WHEN a rule document named by a rubric row is absent at `--main-rev`, THEN the script warns in `== warnings ==`, falls back to the reviewed revision (or index/working tree for `--staged`) if present, and exits `0`.
- **P7.** WHEN `governance` matches, THEN the script extracts touched headings/subsections across `AGENTS.md`, `CLAUDE.md`, and `docs/agents/*.md` on `--comparison` and `--reviewed`/`--staged`, builds exact E5 search keys (including stripped `#anchor` keys), runs `git grep -n -F -e <key>` (with `-i` for `safety rule`) on both `--main-rev` and `--reviewed`/`--cached`, treats exit `1` as zero matches with no warning, and warns while exiting `0` on exit `>=2`.
- **P8.** WHEN any touched file is checked under `== pins ==`, THEN `scripts/pin-search.py` stdout is included; WHEN `pin-search.py` reports `\tsummary\tabsent\t` (exit `0`) or exits non-zero, THEN a warning is appended under `== warnings ==` and the script exits `0`.
- **P9.** WHEN `--plan` and `--plan-rev` are both supplied, THEN `== linked plan ==` prints `scripts/plan-reading.py` output on exit `0`, or logs its first stderr line in `== warnings ==` on non-zero exit while exiting `0`.
- **P10.** WHEN `review-reading.py` succeeds, THEN stdout contains all required headers of E7 in fixed order and a `== summary ==` line whose six counts match E7's definitions.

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
| P5 | `test_rubric_matching_and_adr_index` | diff touching `.cs`, `Directory.Custom.props`, `.tf`, `.github/workflows/x.yml`, `scripts/sub/a.py`, `items/1/p.md`, `docs/engineering/x.md`, `scenarios/S1/a.yaml`, `docs/adr/ADR-001.md` | exit `0`; `== rubric matches ==` includes `anything`, `dotnet`, `terraform`, `workflows`, `scripts`, `prose-retirement`, `items`, `docs/engineering`, `scenarios`, `adr`; prints `docs/blueprint.md` section `4. Key decisions` and ADR path list, not full ADR contents |
| P6 | `test_main_rev_fallback_warning` | diff adding a new file under `docs/engineering/` absent on `--main-rev` | exit `0`; `== warnings ==` records fallback; reviewed/index content printed |
| P7 | `test_governance_read_set_grep` | diff modifying a `## ` section in `docs/agents/factory-planning.md`, a punctuation-containing heading in `CLAUDE.md`, and a line in `AGENTS.md` `"Hard safety rules"`, plus one zero-match key | exit `0`; `CLAUDE.md` printed under `== rubric documents ==`; `== governance grep ==` contains `git grep` lines for quoted heading, stripped `#anchor`, and `-i -e "safety rule"` on both `--main-rev` and `--reviewed`/`--cached`; zero-match key produces `0 matches` with no warning |
| P7 | `test_governance_grep_error_warning` | mocked/invalid grep failure returning exit `2` | exit `0`; warning appended under `== warnings ==` mentioning line 47 fallback |
| P8 | `test_pins_and_new_file_warning` | diff modifying an existing tracked file referenced by another file, plus adding a brand-new file absent at `--main-rev` | exit `0`; `== pins ==` lists reference hit for existing file and `\tsummary\tabsent\t` for new file; `== warnings ==` notes new file absent at `--main-rev` |
| P9 | `test_linked_plan_pass_and_fail` | valid plan with reading-list block; and missing plan path | exit `0` both times; first prints `== linked plan ==` with `plan-reading` header; second omits section content and logs warning |
| P10 | `test_output_order_and_summary_counts` | multi-file diff exercising all sections | exit `0`; section headers appear strictly in E7 order; summary counts match exact E7 definitions |

Standing fixture rule (PR 1 `infra/scripts/phase/tests/test_workflow.py`): no existing check is tightened; updating `BASE_WORKFLOWS['.github/workflows/dotnet-verification.yml']` (line 870) and the exception comment line (line 865) updates the pinned workflow hash to match PR 1's 2-line test-step addition, following the precedent of #441, #452, #821, #827, and #922.

## Plan-check questions (a) to (e)

- **(a) Effort scaling with unknown runtime numbers and caps:** Pin search output per touched file and kind is capped by `--max-lines` (default `200`, max `10000`), matching `scripts/pin-search.py` line 24. Governance `git grep` output per command is capped by `--max-lines`. ADR content is bounded to the `docs/blueprint.md` index plus sorted filenames rather than dumping all 24 ADR files (218,695 bytes). The deferred pass-mark measurement is capped at 3 measured comprehensive cold reviews, examining at most 6.
- **(b) Stricter than parent plan:** Not stricter on runtime contract (same read-only stdlib wrapper pattern as `scripts/plan-reading.py`, #827). On the pass-mark rule, see `## Open questions for Hari` item 1 (median vs lowest-before-check).
- **(c) External dependencies not on `main` or in the PR:** None. Pull request 1 uses only Python stdlib, `git`, and the existing `scripts/doc-section.py`, `scripts/pin-search.py`, and `scripts/plan-reading.py` on `main`. Pull request 2 depends only on pull request 1 merging first.
- **(d) Routes the plan depends on (`origin/main` at `f8429459ebc10406601659f03ba65e60ffc581e0`):**
  1. `.github/workflows/dotnet-verification.yml` lines 1-345 (`dotnet-verification` job, required `.NET verification` check): accepts adding 2 lines after line 315; line 331 runs `python3 -I scripts/startup-bytes.py check --rev HEAD`.
  2. `.github/workflows/dotnet-verification.yml` lines 346-420 (`lifecycle-verification` job) line 408 -> `infra/scripts/tests/test_phase_bridge.py` line 9 -> `infra/scripts/phase/tests/test_workflow.py` lines 870 and 1001-1003 (`test_all_preexisting_workflows_unchanged`): PR 1 updates `BASE_WORKFLOWS['.github/workflows/dotnet-verification.yml']` and line 865 so this route accepts PR 1.
  3. `infra/scripts/lifecycle/check-offline.sh` line 89 (invoked by `lifecycle-verification` line 416): accepts PR 1 because workflow triggers are unchanged.
  4. `scripts/docs-skip-gate.py` lines 136-138 and 164-165: classifies both PR 1 (`scripts/`, `.github/workflows/`) and PR 2 (`.agents/skills/`) as `docs_only=false` (`non_doc_path`), so full verification including `lifecycle-verification` runs on both PRs.
  5. Workflow-wiring tests reading `.github/workflows/dotnet-verification.yml`: `scripts/tests/test_docs_skip_gate.py` lines 286-295, `scripts/tests/test_check_verifier_tests.py` lines 667-680, `scripts/tests/test_gate_route.py` lines 398-411, `scripts/tests/test_mutation_gate_inputs.py` lines 625-645, `scripts/tests/test_azure_trigger_gate.py` lines 489-496, `scripts/tests/test_run_mutation_tests.py` lines 232-238, and `scripts/tests/test_codex_review_gate.py` lines 1288-1315. None pins the step immediately after line 315.
  6. `scripts/startup-bytes.py` lines 29-46, 290-315, 318-333 (`undeclared_reads`), and 336-355 (`budget_findings`): accepts PR 2 because R-1 sits inside step 1 (not a `READ_PATH_RE` match to an uncounted rule file) and B-1 updates all three `cold-review` budgets.
  7. `scripts/doc-section.py` (line 68 `--rev`), `scripts/pin-search.py` (lines 146-201), and `scripts/plan-reading.py` (lines 77-95): all accept the calls specified in E4 and E6; E4 checks `\tsummary\tabsent\t` on exit `0` matching `scripts/pin-search.py`.
  8. `package.json` line 7 (`npm run check:docs`): advisory documentation check.
  9. `.claude/agents/repo-reviewer.md` lines 4 and 9: grants `Bash` for read-only checks and directs following `.agents/skills/repo-review/SKILL.md`.
  10. `docs/agents/antigravity.md` line 26: tool metadata does not confirm shell execution inside Antigravity's `research` subagent; handled by caller-side execution in R-1 (see `## Deployment assumptions`).
- **(e) Inputs of checks defined by the plan:** `none`. `scripts/review-reading.py` is a read helper that prints context; it does not judge data validity or gate merges.

## Deployment assumptions

- **Antigravity `research` subagent shell execution (unverified runtime behaviour).** `docs/agents/antigravity.md` line 26 quotes tool metadata describing the `research` subagent as read-only with no network access and does not confirm whether it can run `python3 -I scripts/review-reading.py`. Evidence basis: metadata quote read from repository file, not tested on an active or fresh connection. Mitigation in R-1: when the reviewing subagent lacks a shell tool, the calling session runs `scripts/review-reading.py` first and passes the output file path to the subagent.

## Acceptance commands

Each pull request records the command, its head SHA, and the result in its description.

- **Pull request 1 (`review-reading-wrapper`):**
  - `python3 -I -m unittest discover -s scripts/tests -p test_review_reading.py -v`: all tests pass.
  - `python3 -m unittest infra/scripts/phase/tests/test_workflow.py` (needs PyYAML): passes with updated SHA-256.
  - `git diff origin/main -- .github/workflows/dotnet-verification.yml`: shows only the 2-line test step added after line 315.
  - Smoke run on a diff generated against `origin/main` (recorded in PR notes with exit code `0`, output byte size, and `== summary ==` line).
- **Pull request 2 (`cold-review-reading-rule`):**
  - `python3 -I scripts/startup-bytes.py check --rev HEAD`: `startup-bytes: PASS 15 cells`, recording the three updated `cold-review` budgets before and after.
  - `npm run check:docs`: no warning in `.agents/skills/repo-review/SKILL.md` or `docs/engineering/startup-budgets.md`.
  - `git diff origin/main -- .agents/skills/repo-review/SKILL.md`: shows only the exact R-1 indented paragraph.

## Deferred work

- **Pass-mark measurement (comprehensive cold reviews only; decision 7884517977 point 2).** Not on the verdict path.
  - Who: the session Hari directs after pull request 2 merges; pull request 2's implementing session names it in its completion comment.
  - Stage: after the first 3 measurable comprehensive cold reviews posted after pull request 2's merge time.
  - How: per comprehensive cold review, count API requests and sums of `cache_creation_input_tokens` and `cache_read_input_tokens` from local `repo-reviewer` transcripts (same aggregate-only script method as #827 comment `7596642894`), or from Braintrust once available.
  - Baseline (5 most recent comprehensive cold reviews measured locally on 2026-12-20; 2026-12-13 UTC):
    - `2026-12-13T21:05:33Z`: `40` requests / `138613` newly cached / `3568287` cache-read (also in issue #948 body table)
    - `2026-12-13T20:48:11Z`: `43` requests / `170963` newly cached / `4759564` cache-read (also in issue #948 body table)
    - `2026-12-13T14:14:29Z`: `28` requests / `85006` newly cached / `1565301` cache-read (also in issue #948 body table)
    - `2026-12-13T08:08:49Z`: `38` requests / `136096` newly cached / `2954967` cache-read (also in issue #948 body table)
    - `2026-12-13T08:07:43Z`: `44` requests / `134297` newly cached / `3917964` cache-read (immediately precedes the 12-row issue #948 body window)
  - Thresholds awaiting Hari's decision (`## Open questions for Hari` items 1 and 2):
    - Option A (medians of 5): below `40` requests, `136096` newly cached, `3568287` cache-read.
    - Option B (lowest of 5, matching #827 decision `7599410478` point 5): below `28` requests, `85006` newly cached, `1565301` cache-read.
  - Rule passes when all 3 measured reviews pass. Any failure is examined for its cause before anyone proposes a revert; a revert is Hari's decision.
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
section .github/workflows/dotnet-verification.yml lines 1-420
section infra/scripts/phase/tests/test_workflow.py lines 862-875
section infra/scripts/phase/tests/test_workflow.py lines 1000-1005
section infra/scripts/tests/test_phase_bridge.py lines 1-9
section scripts/docs-skip-gate.py lines 133-168
section infra/scripts/lifecycle/check-offline.sh lines 85-95
section scripts/tests/test_docs_skip_gate.py lines 286-295
section scripts/tests/test_check_verifier_tests.py lines 667-680
section scripts/tests/test_gate_route.py lines 398-411
section scripts/tests/test_mutation_gate_inputs.py lines 625-645
section scripts/tests/test_azure_trigger_gate.py lines 489-496
section scripts/tests/test_run_mutation_tests.py lines 232-238
section scripts/tests/test_codex_review_gate.py lines 1288-1315
section .claude/agents/repo-reviewer.md lines 1-11
section docs/agents/antigravity.md heading Before opening a pull request
section docs/agents/antigravity.md heading Plan check
section scripts/startup-bytes.py lines 1-46
section scripts/startup-bytes.py lines 290-355
section scripts/doc-section.py lines 1-70
section scripts/pin-search.py lines 1-40
section scripts/pin-search.py lines 145-201
section scripts/plan-reading.py lines 1-95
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
section docs/adr/ADR-001.md lines 1-10
section .editorconfig lines 1-10
section docs/agents/pull-requests.md heading Rules
section AGENTS.md heading Hard safety rules
section CLAUDE.md lines 1-10
change scripts/review-reading.py
change scripts/tests/test_review_reading.py
change .github/workflows/dotnet-verification.yml
change infra/scripts/phase/tests/test_workflow.py
change .agents/skills/repo-review/SKILL.md
change docs/engineering/startup-budgets.md
```

## Sources

- Issue #948 body, comment `7884477894`, decision `7884517977`, and plan check `7884577568`.
- Issue #827 decision `7599410478` point 4, comment `7596642894` (measurement script), comment `7884364102`, and decision `7884394216`.
- Local `repo-reviewer` transcripts measured on 2026-12-20 (aggregate counts only).
- Repository files at `f8429459ebc10406601659f03ba65e60ffc581e0` listed in `## Reading list`.

## Open questions for Hari

1. **Pass-mark threshold rule (`## Deferred work`):** Decision `7884517977` approved using comprehensive cold reviews only, not the statistic. Should the pass mark use (A) the **medians** of the 5 baseline comprehensive reviews (below `40` requests, `136096` newly cached, `3568287` cache-read), or (B) the **lowest** of the 5 (below `28` requests, `85006` newly cached, `1565301` cache-read, matching #827 decision `7599410478` point 5)?
2. **Baseline sample confirmation (`## Deferred work`):** Confirm the 5-review comprehensive baseline sample (4 rows from the issue #948 body table plus `2026-12-13T08:07:43Z`: `44` / `134297` / `3917964`), or limit to the 4 rows in the issue body.
3. **Tool assignment confirmation:** `ready-for-agent` (`event 40011135912`, `2026-12-20T09:48:14Z`) preceded `Tool: Antigravity` (`comment 7884477894`, `2026-12-20T09:48:22Z`) by 8 seconds. Confirm `Tool: Antigravity` in your `## Approval`.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract (E1 to E7, R-1, B-1), a requirement (P1 to P10), an invariant, or the scope above, including any file outside its pull request's allowed list.
