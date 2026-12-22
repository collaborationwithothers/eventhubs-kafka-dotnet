# Contract-grade plan: review-reading-bound-pins (issue #948)

Revision 4. This follow-up plan bounds both top-level pin output and linked-plan output in `scripts/review-reading.py` so real cold reviews stay under `30000` bytes. In the three measured K03 reviews, every run passed `--plan items/946/plan-k03-run.md --plan-rev e31f98ba2479d5fb13921a86472429ca0f617771`, and `scripts/plan-reading.py` accounted for nearly all of the ~1.25 MB output (nested plan pins plus 72 reading-list sections). This revision replaces the `plan-reading.py` dump with a compact linked-plan index and puts a hard line and byte cap on top-level `== pins ==` (including hash hits), leaving `scripts/pin-search.py`, `scripts/plan-reading.py`, and `.agents/skills/repo-review/SKILL.md` unchanged.

Changes since Revision 3 (`16298d6fa632d5e738f5fb3895c6810c098beb7b`, from [comment 7950547192](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7950547192) and [Decision 7954630921](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7954630921)):
- Corrected the root-cause attribution: the earlier 94.8% to 97.1% share held only for runs without `--plan`; with `--plan`, `scripts/plan-reading.py` produced 1211947 B to 1246412 B (311222 B to 312894 B of reading-list sections and 900410 B to 933193 B of nested plan pins).
- Replaced calling `scripts/plan-reading.py` inside `scripts/review-reading.py` with a compact linked-plan index (E5): base commit, `touched`-only changed-since-base rows, and up to `100` Markdown headings with line numbers. Removed the dead `plan-reading.py` branch in `TrustedHelpers.run`.
- Made E4 a hard priority-ordered cap on both `--pin-total-lines` (default `60`) and `--pin-max-bytes` (default `6000`, valid `500` to `1000000`) covering all pin hit rows including `sha256` and `git-blob` hits, with `hash_omitted` reported in the truncation trailer when hash hits are cut.
- Removed the unreachable `if start == 0:` branch in E3.
- Updated `## Test map` with explicit replacements for `test_linked_plan_pass_and_fail` and `test_sibling_helpers_loaded_from_main_rev` (matching the new E5 contract) plus new tests T1 to T9.
- Added `--plan items/946/plan-k03-run.md --plan-rev e31f98ba2479d5fb13921a86472429ca0f617771` smoke runs and a `30000`-byte total output ceiling to `## Acceptance commands`.
- Updated `base` commit to `fd1084d1623f31835d7d8e13dc4f641b7911d38f`.

Earlier changes: Revision 3 excluded `"omitted"` alongside `"truncated"` in E3 (from [plan check 7949828473](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7949828473) and [Decision 7949933293](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7949933293)); Revision 2 aligned R2, question (a), and K03 simulations with E4 and addressed non-blocking findings 1 to 7 (from [plan check 7949658629](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7949658629)).

## Goal and authority

- **Issue:** #948. **Pull request name:** `review-reading-bound-pins` (single pull request).
- **Base commit:** `main` at `fd1084d1623f31835d7d8e13dc4f641b7911d38f`.
- **Authorities, in creation order** (catch-up by `python3 -I scripts/issue-context.py catchup --issue 948 --role planning --format compact` and refreshed on 2026-12-22; no thumbs-up required because no `parchwell-scenarios` workflow is involved):
  1. Issue #948 body (`haripraghash-bot`, `MEMBER`). Original proposal and initial cold-review baseline.
  2. `ready-for-agent` label (`event 40011135912`, applied by `haripraghash` at `2026-12-20T09:48:14Z`) and [comment 7884477894](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7884477894) (`haripraghash`, `MEMBER`, `2026-12-20T09:48:22Z`, 8 seconds after the label; confirmed in [Approval 7885401560](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7885401560)): `Tool: Antigravity`.
  3. [Decision 7884517977](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7884517977) (`haripraghash-bot`, `MEMBER`): initial scope and staging (cold reviews first, implementation sessions deferred).
  4. [Approval 7885401560](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7885401560) (`haripraghash-bot`, `MEMBER`): adopted the prior plan (`items/948/plan-cold-review-batched-reading.md` at `adf684df0d02f7f3c55a139d6016bf6b04ab4a34`) and pass-mark thresholds (below `40` API requests, `136096` newly cached tokens, and `3568287` cache-read tokens).
  5. [Decision 7887510813](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7887510813) (`haripraghash-bot`, `MEMBER`): trusted-helper loading from `origin/main` (already merged via pull requests #949 and #952).
  6. [Measurement report 7949264369](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7949264369) (`haripraghash-bot`, `MEMBER`, `2026-12-22T11:38:01Z`): all 3 measured comprehensive `repo-reviewer` cold reviews on `claude-opus-5-5` failed the pass mark:
     - K03 run-scenario, round 1 (`2026-12-20T22:11:56Z`): `53` requests / `218888` newly cached / `7292616` cache-read (fail all 3).
     - K03 run-workflow, round 1 (`2026-12-21T06:15:31Z`): `34` requests / `226720` newly cached / `5256846` cache-read (fail newly cached and cache-read).
     - K03 run-verifier, round 1 (`2026-12-21T08:53:58Z`): `65` requests / `324414` newly cached / `14433431` cache-read (fail all 3).
  7. [Decision 7949508259](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7949508259) (`haripraghash-bot`, `MEMBER`, `2026-12-22`): Hari's chat decision (`"yes draft the pln"`) directing not to revert pull requests 1 and 2 and to draft this follow-up plan.
  8. [Decision 7949933293](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7949933293) (`haripraghash-bot`, `MEMBER`, `2026-12-22`): Hari's chat decision authorizing Revision 3 and check 3.
  9. [Comment 7950547192](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7950547192) (`haripraghash-bot`, `MEMBER`, `2026-12-22`): Claude Code review of Revision 3 and correction to report `7949264369` showing that the saved K03 run-rehearsal wrapper output (`1268860` bytes) split into `5230` B before wrapper `== pins ==`, `17101` B wrapper `== pins ==`, `312912` B linked-plan reading-list sections, `933204` B linked-plan `== pins ==`, and `413` B trailer.
  10. [Decision 7954630921](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7954630921) (`haripraghash-bot`, `MEMBER`, `2026-12-22`): Hari's chat decision (`"yes"`) approving the Revision 4 design: compact linked-plan index replacing `scripts/plan-reading.py` inside `scripts/review-reading.py`, hard total line and byte budget on `== pins ==` including hash hits, `30000`-byte ceiling and `--plan` smoke runs in acceptance, and one fresh independent plan check on Revision 4.

- **Measured root cause (verified on 2026-12-22):**
  - **With `--plan` (how all three measured reviews ran, per comment `7950547192`):** `scripts/plan-reading.py` on `items/946/plan-k03-run.md` at `e31f98ba2479d5fb13921a86472429ca0f617771` (a `148115`-byte, `988`-line file with `72` reading-list sections and `64` `change` entries) printed:
    - At `4694d3ad^1` (default `--max-lines 200`): `1211947` B total (`5089` lines) = `311222` B reading-list sections + `900410` B nested `== pins ==` + `312` B footer (`unlisted` / `unresolved` / `summary`).
    - At `e4be2509` (reported in comment `7950547192`, default `--max-lines 200`): `1246412` B total = `312894` B reading-list sections + `933193` B nested `== pins ==` (`2039` lines).
  - **Without `--plan` (`scripts/review-reading.py`, `--main-rev <commit>^1`, default `--max-lines 200`):** top-level `== pins ==` dominated runs that lacked a linked plan:
    - K03 run-scenario (`4694d3ad` vs `4694d3ad^1`): `260180` B total (`790` lines); `== pins ==` was `246541` B (`554` lines, `94.8%`), max pin line `6047` chars, `419/554` over `200` chars.
    - K03 run-workflow (`a6666104` vs `a6666104^1`): `156746` B total (`554` lines); `== pins ==` was `150439` B (`391` lines, `96.0%`), max pin line `3449` chars, `237/391` over `200` chars.
    - K03 run-verifier (`e4be2509` vs `e4be2509^1`): `548520` B total (`1341` lines); `== pins ==` was `532722` B (`1075` lines, `97.1%`), max pin line `6050` chars, `902/1075` over `200` chars.
  - **Simulated Revision 4 output with `--pin-max-lines 10 --pin-total-lines 60 --pin-max-bytes 6000 --pin-snippet-chars 120` (measured 2026-12-22, `--main-rev <commit>^1`, with `--plan items/946/plan-k03-run.md --plan-rev e31f98ba2479d5fb13921a86472429ca0f617771`):**
    - K03 run-scenario: `22649` B with `--plan` (`20871` B without): `13639` B non-pin, `7232` B pins (`5925` B hits + `1307` B meta; `8` hash + `20` non-hash kept, `57` omitted, `0` hash omitted, `708` ambiguous basename hits suppressed), `1778` B linked-plan index.
    - K03 run-workflow: `16268` B with `--plan` (`14451` B without): `6307` B non-pin, `8144` B pins (`5849` B hits + `2295` B meta; `1` hash + `32` non-hash kept, `155` omitted, `0` hash omitted, `10` ambiguous basename hits suppressed), `1817` B linked-plan index.
    - K03 run-verifier: `28274` B with `--plan` (`26372` B without): `15798` B non-pin, `10574` B pins (`5894` B hits + `4680` B meta; `23` hash + `0` non-hash kept, `385` omitted, `52` hash omitted, `0` ambiguous basename hits suppressed), `1902` B linked-plan index.

All three simulated runs with `--plan` are strictly under the `30000`-byte ceiling.

## Scope

- **Allowed files to change:**
  - `scripts/review-reading.py`
  - `scripts/tests/test_review_reading.py`
- **Size estimate** (estimate, basis: new pin-bounding and linked-plan-index helpers, removing `plan-reading.py` call, updating 2 existing tests, and adding 9 unit tests, 2026-12-22): roughly 180 to 250 changed lines across 2 files.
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

Add four optional flags to `scripts/review-reading.py`:

| Flag | Type | Default | Valid range | Error behavior |
|---|---|---:|---|---|
| `--pin-max-lines N` | `int` | `10` | `1` to `10000` | exit `2`, empty stdout, single-line stderr starting with `review-reading: error: ` |
| `--pin-total-lines N` | `int` | `60` | `1` to `10000` | exit `2`, empty stdout, single-line stderr starting with `review-reading: error: ` |
| `--pin-max-bytes N` | `int` | `6000` | `500` to `1000000` | exit `2`, empty stdout, single-line stderr starting with `review-reading: error: ` |
| `--pin-snippet-chars N` | `int` | `120` | `20` to `2000` | exit `2`, empty stdout, single-line stderr starting with `review-reading: error: ` |

Existing `--max-lines` (default `200`, valid `1` to `10000`) continues to govern governance `git grep` lines only. It is no longer forwarded to `pin-search.py`. Update `EPILOG` (line 49) and the `--max-lines` help text (line 85) so `--help` reflects that `--max-lines` governs governance `git grep` and that the four `--pin-*` flags are validated with exit `2`.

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
5. Otherwise let `inner = limit - 6`, `start = max(0, pos - max(0, (inner - len(needle)) // 2))`, and `end = start + inner`.
6. If `end >= len(text)`: return `"..." + text[len(text) - (limit - 3):]`.
7. Otherwise return `"..." + text[start:end] + "..."`.

Invariant: `len(clipped) <= limit` for every clipped hit row.

### E4. Hard priority-ordered total pin budget

1. Metadata rows are always emitted and do not count against `--pin-total-lines` or `--pin-max-bytes`:
   - every non-suppressed `truncated` row returned by `pin-search.py`;
   - every `basename\tomitted` row produced by E2;
   - every `summary` row returned by `pin-search.py`;
   - the trailing `*\ttruncated\t` row produced by step 5 below.
2. Clip every candidate hit row (`path`, non-suppressed `basename`, `sha256`, `git-blob`) with E3 first so each row's exact UTF-8 byte length is known: `row_bytes = len(row.encode("utf-8")) + 1`.
3. Order all candidate hit rows by strict priority:
   - Priority 0: `sha256` and `git-blob` hits, in `touched` order then `pin-search.py` order.
   - Priority 1: `path` hits, in `touched` order then `pin-search.py` order.
   - Priority 2: non-suppressed `basename` hits, in `touched` order then `pin-search.py` order.
4. Admit candidates strictly in that order: keep a candidate if and only if no earlier candidate was dropped AND `kept_count < args.pin_total_lines` AND `kept_bytes + row_bytes <= args.pin_max_bytes`. Once the first candidate fails either check, stop admitting and drop that candidate and every later candidate. Let `omitted_total` be the count of dropped hit rows and `omitted_hash` be the count of dropped Priority 0 (`sha256` and `git-blob`) hit rows.
5. Emit per-file rows in `touched` order: for each file, its kept hit rows (in `pin-search.py` kind order `path`, `basename`, `sha256`, `git-blob`), then its non-suppressed `truncated` and `basename\tomitted` rows, then its `summary` row.
6. If `omitted_total > 0`, append one trailing row to `== pins ==`:
   - If `omitted_hash > 0`: `*\ttruncated\t<omitted_total>\tlimit <pin_total_lines> lines / <pin_max_bytes> bytes (hash_omitted <omitted_hash>)`
   - Else: `*\ttruncated\t<omitted_total>\tlimit <pin_total_lines> lines / <pin_max_bytes> bytes`

Hits suppressed by E2 (ambiguous basename) or capped by `--pin-max-lines` are not counted in `omitted_total`.

### E5. Compact linked-plan index

When `--plan` and `--plan-rev` are given, do NOT invoke `scripts/plan-reading.py`. Remove the dead `if script_name == "plan-reading.py":` branch from `TrustedHelpers.run` (lines 390-398 of `scripts/review-reading.py`). Instead build a compact index:

1. Resolve `plan_sha = commit_id(root, args.plan_rev)` and read `read_blob(root, f"{plan_sha}:{args.plan}")`. If `plan_sha is None` or the blob is absent, append `linked plan {args.plan} at {args.plan_rev}: <reason>` to `== warnings ==`, leave `== linked plan ==` empty, and exit `0`.
2. Scan for the first fenced block whose opening line is exactly `` ```reading-list `` and closing line is exactly `` ``` ``. Take its first non-empty line (right-stripped) and match `^base ([0-9a-f]{40})$`.
   - If found and `commit_id(root, base)` succeeds, set `base_label = base`. Compare blob IDs for every path in `touched` between `base` and `main_sha` using `git ls-tree -r -z --full-tree <rev> -- <touched>` (handling empty `touched` defensively). For each path whose blob ID differs, emit `<path>\tadded`, `<path>\tmodified`, or `<path>\tdeleted` (in `touched` order). If none differ, emit `(none)`.
   - If a 40-hex `base` is found but `commit_id(root, base)` fails, set `base_label = f"{base} (not in repo)"` and emit `(none)` under changed-since-base.
   - If no valid `base` is found, set `base_label = "(none)"` and emit `(none)` under changed-since-base.
3. Extract Markdown headings matching `^(#{1,3})[ \t]+(.+?)[ \t]*#*[ \t]*$` from the plan text while skipping lines inside `` ``` `` or `~~~` fenced code blocks. Format each heading as `L<lineno>\t<hashes> <heading>`. Keep at most `100` heading rows; if more exist, append `... truncated <N> headings`. If none exist, emit `(none)`.
4. Emit these lines under `== linked plan ==`:
   ```text
   == linked-plan-index: <plan> at <plan_sha>; main=<main_sha>; base=<base_label> ==
   -- changed since base (touched only) --
   <rows or (none)>
   -- headings --
   <heading rows or (none)>
   ```

### E6. Unchanged contracts

- Section headers and order (`== touched files ==`, `== rubric matches ==`, `== rubric documents ==`, optional `== governance grep ==`, `== pins ==`, optional `== linked plan ==`, `== warnings ==`, `== summary ==`) remain unchanged.
- Exit codes `0`, `1`, `2`, and `3` remain unchanged.
- `== summary ==` fields (`touched`, `rubric_rows`, `documents`, `grep_commands`, `pins`, `warnings`) and their definitions remain unchanged (`pins` remains `len(touched)`).
- Trusted sibling helper extraction and isolated execution (`python3 -I`) from `--main-rev` remain unchanged for `doc-section.py` and `pin-search.py`.

## Requirements

- **R1.** WHEN any of `--pin-max-lines` (outside `1` to `10000`), `--pin-total-lines` (outside `1` to `10000`), `--pin-max-bytes` (outside `500` to `1000000`), or `--pin-snippet-chars` (outside `20` to `2000`) is invalid, THEN `scripts/review-reading.py` exits `2` with empty stdout and a single-line stderr message starting with `review-reading: error: `.
- **R2.** WHEN `scripts/review-reading.py` runs with default flags, THEN it passes `--max-lines=10` to `pin-search.py`, keeps `--max-lines=200` for governance `git grep`, enforces a hard total budget of `60` hit rows and `6000` UTF-8 hit bytes on `== pins ==` (including hash hits), and clips hit snippets to `120` chars.
- **R3.** WHEN a touched file's basename occurs in more than one tracked file at `--main-rev`, THEN `== pins ==` suppresses all `basename` hit and `basename\ttruncated` rows for that file and emits `<PATH>\tbasename\tomitted\t<COUNT> hits (ambiguous basename; <N> tracked files)` when `<COUNT> > 0`, while leaving `path`, `sha256`, `git-blob`, and `summary` rows intact.
- **R4.** WHEN `git ls-tree` for basename counting fails, THEN `scripts/review-reading.py` exits `0`, appends a warning to `== warnings ==`, and treats all basenames as unique without suppressing any `basename` rows.
- **R5.** WHEN a pin hit row's text exceeds `--pin-snippet-chars`, THEN E3 clips it to at most `--pin-snippet-chars` chars, keeping the full match inside the window when `needle` is present and `len(needle) <= limit - 6` (or the prefix when `pos <= 0` or `pos + len(needle) <= limit - 3`), and prefix-clipping hash hits or unmatched text. E2's `basename\tomitted` metadata rows are never clipped.
- **R6.** WHEN total pin hit rows exceed `--pin-total-lines` or total pin hit bytes exceed `--pin-max-bytes`, THEN E4 admits hits strictly in Priority 0 (`sha256`, `git-blob`) > Priority 1 (`path`) > Priority 2 (`basename`) order until the first candidate fails either cap, stops admitting further candidates, keeps every metadata row (`summary`, `truncated`, `basename\tomitted`), and appends the exact trailer format including `(hash_omitted <N>)` whenever at least one hash hit was dropped.
- **R7.** WHEN `--plan` and `--plan-rev` are supplied, THEN `scripts/review-reading.py` does not invoke `scripts/plan-reading.py` and instead emits E5's compact `== linked-plan-index: ... ==` (or exits `0` with empty `== linked plan ==` and a warning when `--plan-rev` does not resolve or the plan blob is absent).
- **R8.** WHEN `scripts/review-reading.py` runs with existing invocations and no new flags, THEN all section headers, exit codes, absent-file warnings, `== summary ==` fields, and trusted helper loading from `--main-rev` for `doc-section.py` and `pin-search.py` behave identically to the base commit.

## Invariants and safety rules

- Read-only script using only the Python standard library and `git`.
- Sibling helpers (`doc-section.py`, `pin-search.py`) remain extracted and executed exclusively from `--main-rev`; `plan-reading.py` is no longer executed by `review-reading.py`.
- No network access, no Azure access, no writes inside the repository.
- Complies with `AGENTS.md` hard safety rules and writing standards.

## Test map

### Existing test updates (contract replacement for E5)

Two existing tests in `scripts/tests/test_review_reading.py` assert the old `== plan-reading:` header replaced by E5. Update only those header assertions (keep every other assertion and boundary intact):

- `test_linked_plan_pass_and_fail` (line 553): replace `self.assertIn("== plan-reading: items/948/plan.md", linked_text)` with assertions for `f"== linked-plan-index: items/948/plan.md at {plan_rev};"`, `"-- headings --"`, and `"L1\t# Plan"`.
- `test_sibling_helpers_loaded_from_main_rev` (lines 642 and 656): keep poisoning `doc-section.py`, `pin-search.py`, and `plan-reading.py` (confirming none executes, including `plan-reading.py`), and replace `== plan-reading: items/948/plan.md` with `f"== linked-plan-index: items/948/plan.md at {poisoned};"`.

All other existing tests in `scripts/tests/test_review_reading.py` remain unchanged and must pass.

### New tests (T1 to T9)

| ID | Test name | Inputs and setup | Literal expected output / assertion |
|---|---|---|---|
| T1 | `test_pin_cli_errors` | `--pin-max-lines 0`, `--pin-max-lines 10001`, `--pin-total-lines 0`, `--pin-total-lines 10001`, `--pin-max-bytes 499`, `--pin-max-bytes 1000001`, `--pin-snippet-chars 19`, `--pin-snippet-chars 2001` | exit `2`, empty stdout, 1-line stderr starting with `review-reading: error: ` |
| T2 | `test_pin_max_lines_independent_of_max_lines` | governance diff with >2 lines of grep hits plus a file with 4 path pin hits; `--max-lines 200 --pin-max-lines 2` | exit `0`; `== pins ==` shows 2 path hits plus `truncated\t2`; `== governance grep ==` is not truncated at 2 lines |
| T3 | `test_ambiguous_basename_suppression` | repo with `dir1/config.yaml` and `dir2/config.yaml` plus refs containing bare `config.yaml` (more than `--pin-max-lines`) and full `dir1/config.yaml`; `--pin-snippet-chars 20` | exit `0`; no `dir1/config.yaml\tbasename\t` hit or `truncated` row; full unclipped `dir1/config.yaml\tbasename\tomitted\t<total> hits (ambiguous basename; 2 tracked files)`; keeps `path` and `summary` rows |
| T4 | `test_snippet_clipping_boundaries` | hit lines covering: length `<= 20` (verbatim), match at start (`pos=0`), match in middle (`limit=30`), match at very end (`limit=30`), `sha256` hit longer than `limit=24`, and hit line containing a literal `\t` | every emitted hit text has `len(text) <= limit`; verbatim exact; `pos=0` and hash end with `...` without leading `...`; middle starts and ends with `...` and contains needle; end starts with `...` and contains needle; tabbed line is clipped |
| T5 | `test_total_pin_budget_lines_and_hash_cap` | 2 touched files with `sha256` hits (3 total), `path` hits (3 total), and unique `basename` hits (3 total); run with `--pin-total-lines 4 --pin-max-bytes 10000` and `--pin-total-lines 2 --pin-max-bytes 10000` | with `4`: keeps 3 hash + 1 `path` hit, drops 5 non-hash, trailer `*\ttruncated\t5\tlimit 4 lines / 10000 bytes`; with `2`: keeps 2 hash hits only, drops 1 hash + 6 non-hash, trailer `*\ttruncated\t7\tlimit 2 lines / 10000 bytes (hash_omitted 1)`; keeps all `summary` rows |
| T6 | `test_total_pin_budget_bytes_cap` | touched file with 10 long `path` hits (~140 B each); run with `--pin-total-lines 60 --pin-max-bytes 500 --pin-snippet-chars 120` | exit `0`; admitted hit bytes `<= 500`; drops remaining hits strictly after first failure; emits `*\ttruncated\t<omitted>\tlimit 60 lines / 500 bytes`; keeps `summary` row |
| T7 | `test_linked_plan_index_and_missing_plan` | plan with `reading-list` `base`, touched file modified since `base`, fenced code block holding `# not a heading`, and `#`/`##`/`###` headings (plus >100 headings variant); also missing plan path and invalid `--plan-rev` | valid plan: `== linked-plan-index:` header, `<touched>\tmodified`, ignores fenced `#` comment, lists `L<n>\t<hashes> <heading>` rows, truncates at `100` with `... truncated <N> headings`, contains no `== plan-reading:` or nested `== pins ==`; missing plan or bad `--plan-rev`: exit `0`, empty `== linked plan ==`, warning emitted |
| T8 | `test_basename_count_ls_tree_failure_warns` | mocked `git()` returning non-zero only for `ls-tree -r --name-only -z --full-tree` | exit `0`; warning appended to `== warnings ==`; `basename` hits are not suppressed |
| T9 | `test_unique_basename_kept_under_budget` | repo with unique `UniqueThing.cs` referenced by basename only; default flags | exit `0`; `UniqueThing.cs\tbasename\t` hit row is emitted and not suppressed |

## Plan-check questions (a) to (f)

- **(a) Effort scaling and caps:**
  - Per-file/per-kind pin search output is capped by `--pin-max-lines` (default `10`, max `10000`).
  - Total emitted pin hit rows in `== pins ==` (including `sha256` and `git-blob` hits) are hard-capped by both `--pin-total-lines` (default `60`, max `10000`) and `--pin-max-bytes` (default `6000`, max `1000000`).
  - Pin snippet text is capped by `--pin-snippet-chars` (default `120`, max `2000`).
  - Linked-plan headings are capped at `100` rows, and changed-since-base checks only `touched` files (no reading-list sections, no nested pins).
  - Unbounded metadata note: `summary`, `truncated`, and `basename\tomitted` rows scale with `len(touched)` (measured on the 33-file K03 run-verifier PR at `4680` B total); `git ls-tree` scans all tracked files once.
  - Governance `git grep` lines remain capped by `--max-lines` (default `200`, max `10000`).
  - Deferred pass-mark re-measurement is capped at 3 measurable comprehensive reviews, examining at most 6.
- **(b) Stricter than parent plan:** Replaces invoking `scripts/plan-reading.py` inside `scripts/review-reading.py` with the compact linked-plan index (E5) and adds hard defaults (`--pin-max-lines=10`, `--pin-total-lines=60`, `--pin-max-bytes=6000`, `--pin-snippet-chars=120`) to stay under `30000` bytes. Standalone `scripts/pin-search.py` and `scripts/plan-reading.py` defaults and behavior are unchanged.
- **(c) External dependencies not on `main` or in the PR:** None. Only Python standard library, `git`, and the existing `scripts/doc-section.py` and `scripts/pin-search.py` on `main`.
- **(d) Routes on `origin/main` at `fd1084d1623f31835d7d8e13dc4f641b7911d38f`:**
  1. `.github/workflows/dotnet-verification.yml` lines 316-317: runs `python3 -I -m unittest discover -s scripts/tests -p test_review_reading.py -v` directly; no workflow change needed.
  2. `scripts/docs-skip-gate.py` lines 136-138 and 164-165: classifies `scripts/` changes as `docs_only=false`, so full verification runs.
  3. `.agents/skills/repo-review/SKILL.md` line 14: invokes `git show origin/main:scripts/review-reading.py | python3 -I -` with optional `[--plan <plan path> --plan-rev <plan commit>]`; accepts the change with no skill edit. Note: its prose description still mentions "optional linked plan output" (accurate for the compact index; updating that sentence is optional follow-up cleanup outside this PR).
  4. `scripts/pin-search.py` lines 24, 33-36, 63-66, and 176-186: accepts `--max-lines` `1` to `10000` and emits the exact tab-separated row format parsed by E2 to E4.
  5. `scripts/plan-reading.py` lines 88-94 and 270-273: no longer invoked by `scripts/review-reading.py`; remains unchanged for standalone plan-check use.
  6. `scripts/startup-bytes.py` lines 29-46 and `docs/engineering/startup-budgets.md` lines 1-537: no startup file is modified or listed for `scripts/review-reading.py`, so startup budgets remain unchanged.
- **(e) Inputs of checks defined by the plan:** `none`. `scripts/review-reading.py` is a read helper that prints context; it does not judge data validity or gate merges.
- **(f) Rule text moved out of startup files:** `none`. Verified against `docs/engineering/startup-budgets.md` lines 1-537 at `fd1084d1623f31835d7d8e13dc4f641b7911d38f` (no startup file is changed or has text removed).

## Deployment assumptions

None. All changes run offline with Python standard library and `git`.

## Acceptance commands

Each result is recorded in the pull request description against the final head SHA:

- `python3 -I -m unittest discover -s scripts/tests -p test_review_reading.py -v`: all existing (with the 2 E5 header updates) and new tests (T1 to T9) pass.
- Smoke runs of `python3 -I scripts/review-reading.py` on all three measured K03 merged diffs (`4694d3ad`, `a6666104`, `e4be2509`, each compared against `^1` with `--main-rev` at `^1`), run **both** with `--plan items/946/plan-k03-run.md --plan-rev e31f98ba2479d5fb13921a86472429ca0f617771` **and** without `--plan`:
  - Every one of the 6 runs exits `0`.
  - **Byte ceiling:** every one of the 6 runs produces total stdout `<= 30000` bytes.
  - Record each run's exact byte size, `== summary ==` line, and `== pins ==` truncation trailer (if any).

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
base fd1084d1623f31835d7d8e13dc4f641b7911d38f
change scripts/review-reading.py
change scripts/tests/test_review_reading.py
section scripts/review-reading.py lines 24-30
section scripts/review-reading.py lines 44-55
section scripts/review-reading.py lines 80-96
section scripts/review-reading.py lines 364-412
section scripts/review-reading.py lines 755-830
section scripts/tests/test_review_reading.py lines 167-190
section scripts/tests/test_review_reading.py lines 517-660
section scripts/doc-section.py lines 1-20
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

- Issue #948 body, comments `7884477894`, `7884517977`, `7885401560`, `7887510813`, `7949264369`, `7949508259`, `7949658629`, `7949828473`, `7949933293`, `7950547192`, and `7954630921`.
- Repository files at `fd1084d1623f31835d7d8e13dc4f641b7911d38f` listed in `## Reading list`.
- Linked K03 plan `items/946/plan-k03-run.md` at `e31f98ba2479d5fb13921a86472429ca0f617771` and local profiling/simulation runs on 2026-12-22 against merged commits `4694d3ad`, `a6666104`, and `e4be2509`.

## Open questions for Hari

None.

## Stop rule

The implementer stops and hands off under `AGENTS.md` GOVERNANCE "Handoffs" when it needs to change a contract (E1 to E6), a requirement (R1 to R8), an invariant, or the scope above, including any file outside `scripts/review-reading.py` and `scripts/tests/test_review_reading.py`.
