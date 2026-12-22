# Contract-grade plan: review-reading-bound-pins (issue #948)

Revision 3. Changes since Revision 2 (`cc0f4ddecb0d3e227bba9a27d15fd08721c8f7e8`, from [plan check 7949828473](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7949828473) and [Decision 7949933293](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7949933293)):
- Resolved blocking finding 1: excluded `"omitted"` alongside `"truncated"` in E3 so E2's `basename\tomitted` metadata row is never clipped at small `--pin-snippet-chars`.

Changes since Revision 1 (`c778018d617590c4887ff571496962fd67feb790`, from [plan check 7949658629](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7949658629)):
- Resolved blocking finding 1: aligned R2, plan-check question (a), and the K03 simulated measurements with E4 and T5 so hash hits (`sha256`, `git-blob`) are always emitted and count against `--pin-total-lines` (`remaining = max(0, pin_total_lines - hash_hits_emitted)`). Corrected the K03 run-verifier line to `75` hits (`75` hash + `0` non-hash, `333` non-hash hits omitted).
- Addressed non-blocking findings 1 to 7: specified `line.split("\t", 3)` in E3 and E5; avoided leading `...` when `pos == 0` or `start == 0` in E3 and clarified R5 for long needles (`len(needle) > limit - 6`); stated `--main-rev <commit>^1` and default `--max-lines 200` on baseline measurements; stated the all-3-pass rule explicitly in `## Deferred work`; noted the 8-second ordering between `ready-for-agent` and `Tool: Antigravity`; widened `docs/engineering/startup-budgets.md` in `## Reading list` to `lines 1-537`; and included updating `EPILOG` and `--max-lines` help text in E1.

This follow-up plan bounds the `== pins ==` section of `scripts/review-reading.py` after the first cold-review pass-mark measurement failed. On the three measured K03 pull requests, `== pins ==` accounted for 94.8% to 97.1% of the wrapper's output because it printed full Markdown paragraphs up to 6,050 characters long and repeated generic basename hits across files. The change leaves `scripts/pin-search.py`, `scripts/plan-reading.py`, and `.agents/skills/repo-review/SKILL.md` unchanged and keeps all rubric and governance reads intact.

## Goal and authority

- **Issue:** #948. **Pull request name:** `review-reading-bound-pins` (single pull request).
- **Base commit:** `main` at `3705a8f2ab8dc0f434364c31af5f1abb55d736d1`.
- **Authorities, in creation order** (catch-up by `python3 -I scripts/issue-context.py catchup --issue 948 --role planning --format compact` and refreshed after recording the chat decision on 2026-12-22; no thumbs-up required because no `parchwell-scenarios` workflow is involved):
  1. Issue #948 body (`haripraghash-bot`, `MEMBER`). Original proposal and initial cold-review baseline.
  2. `ready-for-agent` label (`event 40011135912`, applied by `haripraghash` at `2026-12-20T09:48:14Z`) and [comment 7884477894](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7884477894) (`haripraghash`, `MEMBER`, `2026-12-20T09:48:22Z`, 8 seconds after the label; confirmed in [Approval 7885401560](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7885401560)): `Tool: Antigravity`.
  3. [Decision 7884517977](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7884517977) (`haripraghash-bot`, `MEMBER`): initial scope and staging (cold reviews first, implementation sessions deferred).
  4. [Approval 7885401560](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7885401560) (`haripraghash-bot`, `MEMBER`): adopted the prior plan (`items/948/plan-cold-review-batched-reading.md` at `adf684df0d02f7f3c55a139d6016bf6b04ab4a34`) and pass-mark thresholds (below `40` API requests, `136096` newly cached tokens, and `3568287` cache-read tokens).
  5. [Decision 7887510813](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7887510813) (`haripraghash-bot`, `MEMBER`): trusted-helper loading from `origin/main` (already merged via pull requests #949 and #952).
  6. [Measurement report 7949264369](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7949264369) (`haripraghash-bot`, `MEMBER`, `2026-12-22T11:38:01Z`): all 3 measured comprehensive `repo-reviewer` cold reviews on `claude-opus-5-5` failed the pass mark:
     - K03 run-scenario, round 1 (`2026-12-20T22:11:56Z`): `53` requests / `218888` newly cached / `7292616` cache-read (fail all 3).
     - K03 run-workflow, round 1 (`2026-12-21T06:15:31Z`): `34` requests / `226720` newly cached / `5256846` cache-read (fail newly cached and cache-read).
     - K03 run-verifier, round 1 (`2026-12-21T08:53:58Z`): `65` requests / `324414` newly cached / `14433431` cache-read (fail all 3).
  7. [Decision 7949508259](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7949508259) (`haripraghash-bot`, `MEMBER`, `2026-12-22`): Hari's chat decision (`"yes draft the pln"`) directing not to revert pull requests 1 and 2 and to draft this follow-up plan to bound `== pins ==` in `scripts/review-reading.py` (and deduplicate/clip pins in `== linked plan ==`), then re-run the pass-mark measurement.
  8. [Decision 7949933293](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7949933293) (`haripraghash-bot`, `MEMBER`, `2026-12-22`): Hari's chat decision (`"make the changeand do another plan check"`) directing Revision 3 to apply the E3 finding from [plan check 7949828473](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7949828473) and authorizing one additional fresh independent plan check on Revision 3.

- **Measured root cause (verified on 2026-12-22 by running `scripts/review-reading.py` with `--main-rev <commit>^1` and default `--max-lines 200` against the merged diffs of the three measured pull requests):**
  - K03 run-scenario (merge `4694d3ad` vs `4694d3ad^1`): `260180` bytes total (`790` lines); `== pins ==` was `246541` bytes (`554` lines, `94.8%`), max pin line `6047` chars, `419/554` pin lines over `200` chars.
  - K03 run-workflow (merge `a6666104` vs `a6666104^1`): `156746` bytes total (`554` lines); `== pins ==` was `150439` bytes (`391` lines, `96.0%`), max pin line `3449` chars, `237/391` pin lines over `200` chars.
  - K03 run-verifier (merge `e4be2509` vs `e4be2509^1`): `548520` bytes total (`1341` lines); `== pins ==` was `532722` bytes (`1075` lines, `97.1%`), max pin line `6050` chars, `902/1075` pin lines over `200` chars.
  - Simulated output with the defaults in E1 to E4 (measured 2026-12-22 on those same three diffs, `--main-rev <commit>^1`, excluding any linked plan):
    - K03 run-scenario: `28440` bytes (`13639` non-pin, `14801` pins; `60` hits = `8` hash + `52` non-hash, `17` meta rows, `708` ambiguous basename hits suppressed, `25` non-hash hits omitted by total cap).
    - K03 run-workflow: `19793` bytes (`6307` non-pin, `13486` pins; `60` hits = `1` hash + `59` non-hash, `34` meta rows, `10` ambiguous basename hits suppressed, `128` non-hash hits omitted by total cap).
    - K03 run-verifier: `39168` bytes (`15798` non-pin, `23370` pins; `75` hits = `75` hash + `0` non-hash, `56` meta rows, `0` ambiguous basename hits suppressed, `333` non-hash hits omitted by total cap).

## Scope

- **Allowed files to change:**
  - `scripts/review-reading.py`
  - `scripts/tests/test_review_reading.py`
- **Size estimate** (estimate, basis: planned helper functions plus 8 unit tests, 2026-12-22): roughly 140 to 200 changed lines across 2 files.
- **Must not change:**
  - `scripts/pin-search.py`
  - `scripts/plan-reading.py`
  - `.agents/skills/repo-review/SKILL.md`
  - `docs/engineering/startup-budgets.md`
  - `.github/workflows/dotnet-verification.yml`
  - `results/`, `scenarios/`
  - Any file on `main` outside this pull request.

## External contracts

### E1. New CLI flags

Add three optional flags to `scripts/review-reading.py`:

| Flag | Type | Default | Valid range | Error behavior |
|---|---|---:|---|---|
| `--pin-max-lines N` | `int` | `10` | `1` to `10000` | exit `2`, empty stdout, single-line stderr starting with `review-reading: error: ` |
| `--pin-total-lines N` | `int` | `60` | `1` to `10000` | exit `2`, empty stdout, single-line stderr starting with `review-reading: error: ` |
| `--pin-snippet-chars N` | `int` | `120` | `20` to `2000` | exit `2`, empty stdout, single-line stderr starting with `review-reading: error: ` |

Existing `--max-lines` (default `200`, valid `1` to `10000`) continues to govern governance `git grep` lines only. It is no longer forwarded to `pin-search.py` or `plan-reading.py`. Update `EPILOG` (line 49) and the `--max-lines` help text (line 85) so `--help` reflects that `--max-lines` governs governance `git grep` and that the three `--pin-*` flags are validated with exit `2`.

### E2. Per-file pin search and ambiguous-basename suppression

1. Count tracked basenames at `<main_sha>` once per run using `git ls-tree -r --name-only -z --full-tree <main_sha>`. For each non-empty NUL-separated path, increment `basename_counts[posixpath.basename(path)]`. If `git ls-tree` exits non-zero, append a warning to `== warnings ==` and treat `basename_counts` as empty (all basenames treated as unique).
2. For each path in `touched`, run `pin-search.py` from `--main-rev` with `[f"--rev={main_sha}", f"--max-lines={args.pin_max_lines}", "--", path]`.
3. Keep existing handling for absent files (`\tsummary\tabsent\t` on exit `0` adds a warning) and non-zero exits (adds a warning).
4. When `basename_counts.get(posixpath.basename(path), 0) > 1`:
   - Suppress every `basename` hit row and every `basename\ttruncated` row for `<path>`.
   - Compute `suppressed_count` as the count of suppressed `basename` hit rows plus the integer count in any suppressed `basename\ttruncated\t<COUNT>` row.
   - If `suppressed_count > 0`, emit one metadata row for `<path>`:
     `<PATH>\tbasename\tomitted\t<suppressed_count> hits (ambiguous basename; <N> tracked files)`
     where `<N>` is `basename_counts[posixpath.basename(path)]`.

### E3. Snippet clipping

Parse each pin row with `line.split("\t", 3)` so literal tab characters inside `<TEXT>` stay intact. For every emitted 4-column pin hit row (`<PATH>\t<KIND>\t<LOC>\t<TEXT>`) where `<KIND>` is in `("path", "basename", "sha256", "git-blob")` and `<LOC>` is not `"truncated"` or `"omitted"`, clip `<TEXT>` to at most `limit = args.pin_snippet_chars` characters:

1. If `len(text) <= limit`: return `text` unchanged.
2. Let `needle` be `<PATH>` when `<KIND> == "path"`, `posixpath.basename(<PATH>)` when `<KIND> == "basename"`, or `None` when `<KIND>` is `"sha256"` or `"git-blob"`.
3. Let `pos = text.find(needle)` if `needle is not None` else `-1`.
4. If `needle is None`, `pos <= 0`, or `pos + len(needle) <= limit - 3`: return `text[:limit - 3] + "..."`.
5. Otherwise let `inner = limit - 6` and `start = max(0, pos - max(0, (inner - len(needle)) // 2))`.
6. If `start == 0`: return `text[:limit - 3] + "..."`.
7. Otherwise let `end = start + inner`. If `end >= len(text)`: return `"..." + text[len(text) - (limit - 3):]`.
8. Otherwise return `"..." + text[start:end] + "..."`.

Invariant: `len(clipped) <= limit` for every clipped hit row.

### E4. Priority-ordered total pin budget

1. Always emit:
   - every `sha256` and `git-blob` hit row returned by `pin-search.py` (already capped per file and kind by `--pin-max-lines`);
   - every non-suppressed `truncated` row returned by `pin-search.py`;
   - every `basename\tomitted` row produced by E2;
   - every `summary` row returned by `pin-search.py`.
2. Compute `remaining = max(0, args.pin_total_lines - hash_hits_emitted)` where `hash_hits_emitted` is the total number of `sha256` and `git-blob` hit rows across all touched files.
3. Allocate `remaining` across non-hash hit rows in priority order:
   - Priority 1: all `path` hit rows, in `touched` order and then `pin-search.py` order.
   - Priority 2: all non-suppressed `basename` hit rows, in `touched` order and then `pin-search.py` order.
   Any non-hash hit row beyond `remaining` is dropped; let `omitted` be the count of dropped non-hash hit rows.
4. Emit per-file rows in `touched` order: for each file, its kept hit rows (in `pin-search.py` kind order `path`, `basename`, `sha256`, `git-blob`), then its non-suppressed `truncated` and `basename\tomitted` rows, then its `summary` row.
5. If `omitted > 0`, append one trailing row to `== pins ==`:
   `*\ttruncated\t<omitted>\tlimit <pin_total_lines>`

Hits suppressed by E2 (ambiguous basename) or capped by `--pin-max-lines` are not counted in `omitted`.

### E5. Linked plan pin deduplication and clipping

1. When `--plan` and `--plan-rev` are given, invoke `plan-reading.py` from `--main-rev` with `[f"--plan-rev={args.plan_rev}", f"--rev={main_sha}", f"--max-lines={args.pin_max_lines}", "--", args.plan]`.
2. Post-process only the lines strictly after a line equal to `== pins ==` and before the next line starting with `== ` inside `plan-reading.py`'s stdout, parsing each line with `line.split("\t", 3)`:
   - For each line whose first tab-separated field equals a path in `touched`: suppress that line. For each unique deduplicated path, emit one line at its first-seen position: `<PATH>\tomitted\talready in == pins ==`.
   - For every remaining 4-column pin hit line (`kind` in `("path", "basename", "sha256", "git-blob")` and col 3 != `"truncated"`): clip col 4 using E3 with `limit = args.pin_snippet_chars`.
   - Leave all other lines (including lines outside `== pins ==`, `summary`, and `truncated` rows for non-touched paths) unchanged.

### E6. Unchanged contracts

- Section headers and order (`== touched files ==`, `== rubric matches ==`, `== rubric documents ==`, optional `== governance grep ==`, `== pins ==`, optional `== linked plan ==`, `== warnings ==`, `== summary ==`) remain unchanged.
- Exit codes `0`, `1`, `2`, and `3` remain unchanged.
- `== summary ==` fields (`touched`, `rubric_rows`, `documents`, `grep_commands`, `pins`, `warnings`) and their definitions remain unchanged (`pins` remains `len(touched)`).
- Trusted sibling helper extraction and isolated execution (`python3 -I`) from `--main-rev` remain unchanged.

## Requirements

- **R1.** WHEN any of `--pin-max-lines` (outside `1` to `10000`), `--pin-total-lines` (outside `1` to `10000`), or `--pin-snippet-chars` (outside `20` to `2000`) is invalid, THEN `scripts/review-reading.py` exits `2` with empty stdout and a single-line stderr message starting with `review-reading: error: `.
- **R2.** WHEN `scripts/review-reading.py` runs with default flags, THEN it passes `--max-lines=10` to `pin-search.py` and `plan-reading.py`, keeps `--max-lines=200` for governance `git grep`, applies a total pin-hit budget of `60` (hash hits always emitted and counted against the budget, so non-hash hits get `max(0, 60 - hash_hits_emitted)` slots), and clips hit snippets to `120` chars.
- **R3.** WHEN a touched file's basename occurs in more than one tracked file at `--main-rev`, THEN `== pins ==` suppresses all `basename` hit and `basename\ttruncated` rows for that file and emits `<PATH>\tbasename\tomitted\t<COUNT> hits (ambiguous basename; <N> tracked files)` when `<COUNT> > 0`, while leaving `path`, `sha256`, `git-blob`, and `summary` rows intact.
- **R4.** WHEN `git ls-tree` for basename counting fails, THEN `scripts/review-reading.py` exits `0`, appends a warning to `== warnings ==`, and treats all basenames as unique without suppressing any `basename` rows.
- **R5.** WHEN a pin hit row's text exceeds `--pin-snippet-chars`, THEN E3 clips it to at most `--pin-snippet-chars` chars, keeping the full match inside the window when `needle` is present and `len(needle) <= limit - 6` (or the prefix when `pos <= 0`, `pos + len(needle) <= limit - 3`, or `start == 0`), and prefix-clipping hash hits or unmatched text.
- **R6.** WHEN total pin hits exceed `--pin-total-lines`, THEN E4 keeps every `sha256` and `git-blob` hit row, allocates remaining budget to `path` hits before `basename` hits in `touched` order, keeps every `summary`, `truncated`, and `basename\tomitted` row, and appends `*\ttruncated\t<omitted>\tlimit <pin_total_lines>`.
- **R7.** WHEN `--plan` and `--plan-rev` are supplied and the linked plan's `== pins ==` subsection contains pins for a path in `touched` or long hit rows for another path, THEN E5 replaces each touched path's rows with one `<PATH>\tomitted\talready in == pins ==` line and clips the remaining pin hit rows with E3.
- **R8.** WHEN `scripts/review-reading.py` runs with existing invocations and no new flags, THEN all section headers, exit codes, absent-file warnings, `== summary ==` fields, and trusted helper loading from `--main-rev` behave identically to the base commit.

## Invariants and safety rules

- Read-only script using only the Python standard library and `git`.
- Sibling helpers (`doc-section.py`, `pin-search.py`, `plan-reading.py`) remain extracted and executed exclusively from `--main-rev`.
- No network access, no Azure access, no writes inside the repository.
- Complies with `AGENTS.md` hard safety rules and writing standards.

## Test map

All existing tests in `scripts/tests/test_review_reading.py` remain unchanged and must pass. Add these tests to `scripts/tests/test_review_reading.py`:

| ID | Test name | Inputs and setup | Literal expected output / assertion |
|---|---|---|---|
| T1 | `test_pin_cli_errors` | `--pin-max-lines 0`, `--pin-max-lines 10001`, `--pin-total-lines 0`, `--pin-total-lines 10001`, `--pin-snippet-chars 19`, `--pin-snippet-chars 2001` | exit `2`, empty stdout, 1-line stderr starting with `review-reading: error: ` |
| T2 | `test_pin_max_lines_independent_of_max_lines` | governance diff with >2 lines of grep hits plus a file with 4 path pin hits; `--max-lines 200 --pin-max-lines 2` | exit `0`; `== pins ==` shows 2 path hits plus `truncated\t2`; `== governance grep ==` is not truncated at 2 lines |
| T3 | `test_ambiguous_basename_suppression` | repo with `dir1/config.yaml` and `dir2/config.yaml` plus refs containing bare `config.yaml` (more than `--pin-max-lines`) and full `dir1/config.yaml` | exit `0`; no `dir1/config.yaml\tbasename\t` hit or `truncated` row; contains `dir1/config.yaml\tbasename\tomitted\t<total> hits (ambiguous basename; 2 tracked files)`; keeps `path` and `summary` rows |
| T4 | `test_snippet_clipping_boundaries` | hit lines covering: exact length `<= 20` (verbatim), match near start (`limit=24`), match in middle (`limit=30`), match at very end (`limit=30`), `sha256` hit line longer than `limit=24` | every emitted hit text has `len(text) <= limit`; verbatim case exact; start/hash cases end with `...` and match prefix; middle case starts and ends with `...` and contains needle; end case starts with `...` and contains needle |
| T5 | `test_total_pin_budget_priority_and_trailer` | 2 touched files with `sha256` hit (1), `path` hits (3), and unique `basename` hits (3); run with `--pin-total-lines 3` and `--pin-total-lines 1` | with `3`: keeps hash hit + 2 `path` hits, drops 1 `path` + 3 `basename` hits, ends with `*\ttruncated\t4\tlimit 3`, keeps all `summary` rows; with `1`: keeps hash hit only, ends with `*\ttruncated\t6\tlimit 1` |
| T6 | `test_linked_plan_pin_dedup_and_clipping` | linked plan with `change src/App.cs` (in `touched`) and `change src/Other.cs` (not in `touched`, long pin line >40 chars); `--pin-snippet-chars 40` | inside `== linked plan ==`: `src/App.cs` rows replaced by exactly one `src/App.cs\tomitted\talready in == pins ==`; `src/Other.cs` hit text clipped to `<= 40` chars; lines outside `== pins ==` unchanged |
| T7 | `test_basename_count_ls_tree_failure_warns` | commit where `git` wrapper or mocked `git()` returns non-zero only for `ls-tree -r --name-only -z --full-tree` | exit `0`; warning appended to `== warnings ==`; `basename` hits are not suppressed |
| T8 | `test_unique_basename_kept_under_budget` | repo with unique `UniqueThing.cs` referenced by basename only; default flags | exit `0`; `UniqueThing.cs\tbasename\t` hit row is emitted and not suppressed |

## Plan-check questions (a) to (f)

- **(a) Effort scaling and caps:** Per-file/per-kind pin output is capped by `--pin-max-lines` (default `10`, max `10000`). Total emitted pin hits share `--pin-total-lines` (default `60`, max `10000`): hash hits (`sha256`, `git-blob`, already capped per file and kind by `--pin-max-lines`) are always emitted and counted against the budget, leaving `max(0, pin_total_lines - hash_hits_emitted)` slots for non-hash hits. Pin snippet text is capped by `--pin-snippet-chars` (default `120`, max `2000`). Governance `git grep` lines remain capped by `--max-lines` (default `200`, max `10000`). The deferred pass-mark re-measurement is capped at 3 measurable comprehensive reviews, examining at most 6.
- **(b) Stricter than parent plan:** Narrower default bounds in `scripts/review-reading.py` only (`--pin-max-lines=10`, `--pin-total-lines=60`, `--pin-snippet-chars=120`) to keep total output readable in one call. Standalone `scripts/pin-search.py` and `scripts/plan-reading.py` defaults and behavior are unchanged.
- **(c) External dependencies not on `main` or in the PR:** None. Only Python standard library, `git`, and the existing sibling helpers on `main`.
- **(d) Routes on `origin/main` at `3705a8f2ab8dc0f434364c31af5f1abb55d736d1`:**
  1. `.github/workflows/dotnet-verification.yml` lines 316-317: runs `python3 -I -m unittest discover -s scripts/tests -p test_review_reading.py -v` directly; no workflow change needed.
  2. `scripts/docs-skip-gate.py` lines 136-138 and 164-165: classifies `scripts/` changes as `docs_only=false`, so full verification runs.
  3. `.agents/skills/repo-review/SKILL.md` line 14: invokes `git show origin/main:scripts/review-reading.py | python3 -I -` with no new flags required, so new optional defaults apply automatically.
  4. `scripts/pin-search.py` lines 24, 33-36, 63-66, and 176-186: accepts `--max-lines` `1` to `10000` and emits the exact tab-separated row format parsed by E2 to E4.
  5. `scripts/plan-reading.py` lines 88-94 and 270-273: accepts `--max-lines` `1` to `10000` and emits `== pins ==` followed by `== unlisted ==`, matching E5.
  6. `scripts/startup-bytes.py` lines 29-46: no file listed in `docs/engineering/startup-budgets.md` is modified, so startup budgets remain unchanged.
- **(e) Inputs of checks defined by the plan:** `none`. `scripts/review-reading.py` is a read helper that prints context; it does not judge data validity or gate merges.
- **(f) Rule text moved out of startup files:** `none`. Verified against `docs/engineering/startup-budgets.md` at `3705a8f2ab8dc0f434364c31af5f1abb55d736d1` (no startup file is changed or has text removed).

## Deployment assumptions

None. All changes run offline with Python standard library and `git`.

## Acceptance commands

Each result is recorded in the pull request description against the final head SHA:

- `python3 -I -m unittest discover -s scripts/tests -p test_review_reading.py -v`: all existing and new tests (T1 to T8) pass.
- Smoke runs of `python3 -I scripts/review-reading.py` on the merged diffs of the three measured K03 pull requests (`4694d3ad`, `a6666104`, `e4be2509`, each compared against `^1` with `--main-rev` at `^1`), recording exit code `0`, output byte sizes, and `== summary ==` lines.

## Deferred work

- **Re-run cold-review pass-mark measurement.** Not on the verdict path.
  - Who: the session Hari directs after `review-reading-bound-pins` merges.
  - Stage: after the first 3 measurable comprehensive `repo-reviewer` cold reviews on `claude-opus-5-5` posted after the merge commit time.
  - Thresholds and pass rule: same thresholds adopted in [Approval 7885401560](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7885401560) (below `40` API requests, `136096` newly cached tokens, and `3568287` cache-read tokens). Passes only when all 3 measured comprehensive cold reviews are below all three thresholds (matching [measurement report 7949264369](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7949264369)).
  - Cap and exhaustion: 3 measured reviews, examining at most 6 comprehensive reviews; exhaustion action is `record the gap and continue`.
  - Completion evidence: one comment on #948 with per-review aggregate numbers and pass or fail, no private paths or session IDs.
  - Gate it blocks: extension to implementation sessions.
- **Extension to implementation sessions.** Not on the verdict path. Prerequisite: passing cold-review pass-mark measurement above.

## Reading list

```reading-list
base 3705a8f2ab8dc0f434364c31af5f1abb55d736d1
change scripts/review-reading.py
change scripts/tests/test_review_reading.py
section scripts/review-reading.py lines 24-30
section scripts/review-reading.py lines 44-55
section scripts/review-reading.py lines 80-96
section scripts/review-reading.py lines 755-830
section scripts/tests/test_review_reading.py lines 167-190
section scripts/tests/test_review_reading.py lines 517-660
section scripts/pin-search.py lines 20-40
section scripts/pin-search.py lines 60-70
section scripts/pin-search.py lines 170-190
section scripts/plan-reading.py lines 85-96
section scripts/plan-reading.py lines 248-275
section .github/workflows/dotnet-verification.yml lines 310-320
section scripts/docs-skip-gate.py lines 133-168
section .agents/skills/repo-review/SKILL.md lines 12-16
section scripts/startup-bytes.py lines 29-48
section docs/engineering/startup-budgets.md lines 1-537
section AGENTS.md heading Hard safety rules
section scripts/issue-context.py lines 1-20
```

## Sources

- Issue #948 body, comments `7884477894`, `7884517977`, `7885401560`, `7887510813`, `7949264369`, `7949508259`, `7949658629`, `7949828473`, and `7949933293`.
- Repository files at `3705a8f2ab8dc0f434364c31af5f1abb55d736d1` listed in `## Reading list`.
- Local profiling and simulation runs on 2026-12-22 against merged commits `4694d3ad`, `a6666104`, and `e4be2509`.

## Open questions for Hari

None.

## Stop rule

The implementer stops and hands off under `AGENTS.md` GOVERNANCE "Handoffs" when it needs to change a contract (E1 to E6), a requirement (R1 to R8), an invariant, or the scope above, including any file outside `scripts/review-reading.py` and `scripts/tests/test_review_reading.py`.
