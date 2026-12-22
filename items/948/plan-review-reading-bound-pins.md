# Contract-grade plan: review-reading-bound-pins (issue #948)

Revision 7. This plan strips `scripts/review-reading.py` down to what cold reviews actually benefit from: matched rubric rules, byte-bounded rubric documents and governance `git grep` output, one per-file pin-count summary line split by kind (`hash`, `path`, `basename`), and a runtime warning whenever total output exceeds `30000` bytes. It removes `scripts/plan-reading.py` integration completely (no heading-index replacement) and drops full pin hit dumps, while keeping `scripts/pin-search.py` and `scripts/plan-reading.py` unchanged for standalone use. It also updates `.agents/skills/repo-review/SKILL.md` line 14 (invoking `pin-search.py` from `origin/main` per Decision `7887510813`) and the three `cold-review` startup budgets in `docs/engineering/startup-budgets.md` in the same pull request, and replaces the deferred cold-review pass-mark gate with a post-merge record while unblocking planning for implementation sessions under a startup-read metric.

Changes since Revision 6 (`2ef4912fbce5dff6ede51ee325b4922f8054cee0`, from [comment 7955847074](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7955847074) and [Decision 7956141517](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7956141517)):
- Replaced the like-for-like pass-mark gate in `## Deferred work` with a post-merge record of the next 3 eligible comprehensive `repo-reviewer` reviews on `claude-opus-5-5` (requests, newly cached, cache-read, tool calls, and tool calls reading the wrapper output), with no pass or fail.
- Removed the cold-review pass prerequisite for extending to implementation sessions; its own plan must define before-numbers using startup-read tool calls (calls to `docs/agents/`, `.agents/`, `AGENTS.md`, `CLAUDE.md`), not total requests.
- Superseded the pass-mark rule of [Approval 7885401560](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7885401560) and point 4 of [Decision 7955183948](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7955183948). No contract, scope, test, or acceptance changes.

Earlier changes: Revision 6 (`2ef4912f`) resolved Plan check 5 findings and added E3.3/R9/T6 (Decision `7955574911`); Revision 5 (`5f1e6d32`) stripped down the wrapper (Decision `7955183948`); Revision 4 (`05abdb10`) corrected linked-plan attribution (comment `7950547192`); Revision 3 (`16298d6f`) excluded `"omitted"` in E3 (plan check `7949828473`); Revision 2 (`cc0f4dde`) aligned E4/R2/simulations (plan check `7949658629`).

## Goal and authority

- **Issue:** #948. **Pull request name:** `review-reading-bound-pins` (single pull request).
- **Base commit:** `main` at `fd1084d1623f31835d7d8e13dc4f641b7911d38f`.
- **Authorities, in creation order** (catch-up by `python3 -I scripts/issue-context.py catchup --issue 948 --role planning --format compact` and refreshed on 2026-12-22; no thumbs-up required because no `parchwell-scenarios` workflow is involved):
  1. Issue #948 body (`haripraghash-bot`, `MEMBER`). Original proposal and initial cold-review baseline.
  2. `ready-for-agent` label (`event 40011135912`, applied by `haripraghash` at `2026-12-20T09:48:14Z`) and [comment 7884477894](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7884477894) (`haripraghash`, `MEMBER`, `2026-12-20T09:48:22Z`, 8 seconds after the label; confirmed in [Approval 7885401560](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7885401560)): `Tool: Antigravity`.
  3. [Decision 7884517977](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7884517977) (`haripraghash-bot`, `MEMBER`): initial scope and staging (point 1 amended by Decision `7955183948`).
  4. [Approval 7885401560](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7885401560) (`haripraghash-bot`, `MEMBER`): adopted the prior plan (`items/948/plan-cold-review-batched-reading.md` at `adf684df0d02f7f3c55a139d6016bf6b04ab4a34`) and pass-mark thresholds (below `40` API requests, `136096` newly cached tokens, and `3568287` cache-read tokens).
  5. [Decision 7887510813](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7887510813) (`haripraghash-bot`, `MEMBER`): trusted-helper loading from `origin/main` (already merged via pull requests #949 and #952).
  6. [Measurement report 7949264369](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7949264369) (`haripraghash-bot`, `MEMBER`, `2026-12-22T11:38:01Z`): all 3 measured K03 comprehensive `repo-reviewer` cold reviews on `claude-opus-5-5` failed the pass mark.
  7. [Decision 7949508259](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7949508259) (`haripraghash-bot`, `MEMBER`, `2026-12-22`): do not revert pull requests 1 and 2; draft follow-up plan.
  8. [Decision 7949933293](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7949933293) (`haripraghash-bot`, `MEMBER`, `2026-12-22`): authorized Revision 3 and check 3.
  9. [Comment 7950547192](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7950547192) (`haripraghash-bot`, `MEMBER`, `2026-12-22`): corrected report `7949264369` attribution (linked-plan output was ~1.21 MB to 1.25 MB across all three measured reviews).
  10. [Decision 7954630921](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7954630921) (`haripraghash-bot`, `MEMBER`, `2026-12-22`): earlier Revision 4 direction (point 1 superseded by Decision `7955183948`).
  11. [Comment 7954870103](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7954870103) (`haripraghash-bot`, `MEMBER`, `2026-12-22`): showed output reading was only 3 to 9 tool calls in the three K03 code reviews, and baseline reviews were factory/docs/governance pull requests.
  12. [Decision 7955183948](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7955183948) (`haripraghash-bot`, `MEMBER`, `2026-12-22`): Hari's chat decision (`"ok"`) amending Decision `7884517977` point 1 and superseding Decision `7954630921` point 1: drop `scripts/plan-reading.py` integration completely, print one pin-count row per touched file by kind (`hash`, `path`, `basename`), add combined `--max-bytes` budget (default `25000`) across `== rubric documents ==` and `== governance grep ==` verified on PR #952 and the 3 K03 pull requests, update `.agents/skills/repo-review/SKILL.md` line 14 and `docs/engineering/startup-budgets.md`, re-measure like for like on 3 factory/docs/governance pull requests, and authorize one fresh independent plan check on Revision 5.
  13. [Comment 7955495721](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7955495721) (`haripraghash-bot`, `MEMBER`, `2026-12-22`): Claude Code review of Revision 5 confirming both blocking findings of [Plan check 5](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7955359561), noting the `30000`-byte ceiling lacked runtime enforcement, and noting one passing factory review on `claude-opus-5-5`.
  14. [Decision 7955574911](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7955574911) (`haripraghash-bot`, `MEMBER`, `2026-12-22`): Hari's chat decision (`"A"`) directing Revision 6 to fix both blocking findings of Plan check 5, add a runtime warning over `30000` bytes, address the non-blocking reading-list/citation/test notes, and authorize one fresh independent plan check on Revision 6.
  15. [Comment 7955847074](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7955847074) (`haripraghash-bot`, `MEMBER`, `2026-12-22`): showed the Revision 6 all-files allowlist excluded 3 of the 5 baseline reviews used for the `Approval 7885401560` thresholds.
  16. [Decision 7956141517](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7956141517) (`haripraghash-bot`, `MEMBER`, `2026-12-22`): Hari's chat decision superseding the pass-mark rule of `Approval 7885401560` and point 4 of `Decision 7955183948`, replacing the pass-mark gate with a post-merge record of the next 3 eligible comprehensive `repo-reviewer` reviews on `claude-opus-5-5`, and removing the cold-review pass prerequisite for implementation sessions (whose own plan must define before-numbers using startup-read tool calls).

- **Measured before and simulated after (2026-12-22, `--main-rev <commit>^1`, no `--plan`):**

| Pull request | Before (current wrapper) | Simulated after (Rev 5, `--max-bytes 25000`) | Docs | Grep | Pins |
|---|---:|---:|---:|---:|---:|
| PR #952 (governance, `8d91138a`) | `98381` B | `25619` B | `21011` B (`1` fallback) | `3516` B (`0` truncated) | `175` B |
| K03 run-scenario (`4694d3ad`) | `260180` B | `14444` B | `12476` B (`0` fallback) | `0` B | `805` B |
| K03 run-workflow (`a6666104`) | `156746` B | `8443` B | `4712` B (`0` fallback) | `0` B | `2136` B |
| K03 run-verifier (`e4be2509`) | `548520` B | `19384` B | `12476` B (`0` fallback) | `0` B | `3586` B |

All four simulated runs stay under `30000` bytes (maximum `25619` B on governance PR #952). Prior runs with `--plan items/946/plan-k03-run.md --plan-rev e31f98ba2479d5fb13921a86472429ca0f617771` produced ~1.21 MB to 1.25 MB (comment `7950547192`); removing `--plan` eliminates that entire section.

## Scope

- **Allowed files to change (4 files):**
  - `scripts/review-reading.py`
  - `scripts/tests/test_review_reading.py`
  - `.agents/skills/repo-review/SKILL.md` (line 14 only)
  - `docs/engineering/startup-budgets.md` (lines 380, 405, and 430 only)
- **Size estimate** (estimate, basis: removing linked-plan/pin-dump logic, adding compact kind-count + `--max-bytes` helpers, updating 2 doc files, updating existing tests, and adding 5 new tests, 2026-12-22): roughly 120 to 180 changed lines across 4 files (net smaller `scripts/review-reading.py` than Revision 4).
- **Must not change:**
  - `scripts/pin-search.py`
  - `scripts/plan-reading.py`
  - `.github/workflows/dotnet-verification.yml`
  - `results/`, `scenarios/`
  - Any file on `main` outside this pull request.

## External contracts

### E1. CLI and removed linked-plan section

1. Remove `--plan`, `--plan-rev`, the `if script_name == "plan-reading.py":` branch in `TrustedHelpers.run` (lines 390-398), and the `== linked plan ==` output section. Passing `--plan` or `--plan-rev` is rejected by `argparse` with exit `2`, empty stdout, and a single-line stderr starting with `review-reading: error: `.
2. Add one optional flag:
   - `--max-bytes N` (`int`, default `25000`, valid `1000` to `1000000`; exit `2`, empty stdout, single-line stderr starting with `review-reading: error: ` otherwise).
3. Keep `--max-lines` (default `200`, valid `1` to `10000`) for governance `git grep` lines per command only. It is no longer forwarded to `pin-search.py`.
4. Update `EPILOG` (lines 46-50) and the `--max-lines` help text (line 85) so `--help` reflects the removed `--plan`/`--plan-rev` flags, `--max-bytes`, and `--max-lines` governing governance `git grep` only.

### E2. Per-file pin counts by kind

1. For each `path` in `touched`, invoke `pin-search.py` from `--main-rev` with `[f"--rev={main_sha}", "--max-lines=1", "--", path]`.
2. If `pin-search.py` exits non-zero, append a warning to `== warnings ==` and emit no row for that file (matching existing error handling).
3. On exit `0`, parse each stdout line with `line.split("\t", 3)`:
   - For `<PATH>\t<KIND>\ttruncated\t<COUNT>`: add `int(<COUNT>)` to `hash_count` if `<KIND>` in `("sha256", "git-blob")`, `path_count` if `<KIND> == "path"`, or `basename_count` if `<KIND> == "basename"`.
   - For `<PATH>\t<KIND>\t<LOC>\t<TEXT>` (where `<LOC> != "truncated"` and `<KIND> != "summary"`): add `1` to the corresponding kind counter above.
   - For `<PATH>\tsummary\t<state>\t<N> files\t<M> hits`: read `state`, `<N> files`, and `<M> hits` (splitting that line with `line.split("\t")`). If `state == "absent"`, append the existing warning `{path}: absent at {main_sha} (pin-search reported absent)`.
4. Emit exactly one line per touched file (when `pin-search.py` exited `0`) under `== pins ==`:
   `<PATH>\t<state>\thash <H>\tpath <P>\tbasename <B>\t<N> files\t<M> hits`

### E3. Combined `--max-bytes` budget across `== rubric documents ==` and `== governance grep ==`

Initialize `remaining = args.max_bytes` (shared across both sections in output order).

1. **Rubric documents (`docs.blocks` in order):**
   - Let `block_bytes = len(block.encode("utf-8")) + 1`.
   - If `block_bytes <= remaining`: emit `block` verbatim and set `remaining -= block_bytes`.
   - Else: build a heading-list fallback:
     - Keep `block`'s first line (its `--- ... ---` or `== ... ==` header).
     - Scan `block.splitlines()[1:]`, stripping any leading `<digits>\t` prefix (`^\d+\t`, emitted by `scripts/doc-section.py`). Skip lines inside `` ``` `` or `~~~` fenced code blocks. Match headings with `^(#{1,3})[ \t]+(.+?)[ \t]*#*[ \t]*$` and format each as `  <hashes> <heading>`.
     - Emit up to `50` headings (or `  (no headings)` if none exist), plus `  ... truncated <N> headings` if more than `50` exist.
     - Append `  [omitted: <block_bytes> bytes exceeds remaining --max-bytes budget (<remaining> bytes left); read directly if needed]`.
     - Set `remaining = max(0, remaining - (len(fallback.encode("utf-8")) + 1))`.

2. **Governance grep (`grep_blocks` in order, when `governance` matches):**
   - Always emit the block's first 2 lines (the `git grep ...` command line and `matches: N` / `0 matches` / `error: ...`) and deduct their UTF-8 byte lengths (each `+ 1`) from `remaining` (clamped at `0`).
   - Separate any trailing `... truncated <K> lines` line produced by `--max-lines` into `tail_trunc = int(<K>)` (default `0`).
   - Clip every remaining match line to at most `160` characters (`line[:157] + "..."` when `len(line) > 160`).
   - Emit match lines in order while `line_bytes = len(line.encode("utf-8")) + 1 <= remaining` (deducting `line_bytes` each time). On the first line where `line_bytes > remaining`, stop admitting lines for that block, set `remaining = 0`, and append `... truncated <omitted> lines (--max-bytes budget)` where `<omitted>` is the count of remaining unemitted match lines plus `tail_trunc`.
   - If every match line fit and `tail_trunc > 0`, emit `... truncated <tail_trunc> lines` and deduct its bytes (clamped at `0`).

3. **Runtime output ceiling warning:**
   - After assembling the output lines, compute `total_bytes = len(("\n".join(lines) + "\n").encode("utf-8", "replace"))`.
   - If `total_bytes > 30000`, append `f"output size {total_bytes} bytes exceeds 30000-byte target ceiling"` to `warnings`, rebuild `== warnings ==` and `== summary ==` once (so `== summary ==` `warnings` equals `len(warnings)`), and return the rebuilt output.

### E4. Unchanged contracts

- Section order (`== touched files ==`, `== rubric matches ==`, `== rubric documents ==`, optional `== governance grep ==`, `== pins ==`, `== warnings ==`, `== summary ==`) remains unchanged except for removing `== linked plan ==`.
- Exit codes `0`, `1`, `2`, and `3` remain unchanged.
- `== summary ==` fields (`touched`, `rubric_rows`, `documents`, `grep_commands`, `pins`, `warnings`) and their definitions remain unchanged (`pins` remains `len(touched)`).
- Trusted sibling helper extraction and isolated execution (`python3 -I`) from `--main-rev` remain unchanged for `doc-section.py` and `pin-search.py`.

### R-1. `.agents/skills/repo-review/SKILL.md` line 14

Replace line 14 verbatim with:

```text
   For a review with a frozen diff file, start step 2 with one run of `git show origin/main:scripts/review-reading.py | python3 -I - --diff <diff file> --comparison <comparison revision> (--reviewed <reviewed revision> | --staged)` (when the reviewing subagent has no shell tool, the calling session runs this first and passes its output file). That output is starting reading, not a ceiling: it covers the rubric sections, `CLAUDE.md` and `docs/agents/claude-operations.md` when `governance` matches, the ADR index plus filename list (not full ADR texts), touched-section governance `git grep` hits (bounded with rubric documents by `--max-bytes`, falling back to a heading list for documents that do not fit), and per-file pin counts by kind (run `git show origin/main:scripts/pin-search.py | python3 -I - --rev origin/main -- <path>` on files with `hash` or `path` hits; `basename`-only hits are skipped by default); `Cited sections` in "Governance read set" item 2 stays a manual read, and the reviewer opens the linked plan and any other file, ADR, or section a finding needs. If the script fails, fall back to the manual reads in steps 2 to 4.
```

Verified UTF-8 byte delta on `fd1084d1623f31835d7d8e13dc4f641b7911d38f`: `910` B -> `1149` B (`+239` B). Verified `scripts/startup-bytes.py` `READ_PATH_RE` matches are unchanged (`['CLAUDE.md', 'docs/agents/claude-operations.md']`).

### B-1. `docs/engineering/startup-budgets.md` (`cold-review` budgets)

Update the three `cold-review` cell budgets by `+239` B:

- Line 380 (`claude-code`): `50920` -> `51159`
- Line 405 (`codex`): `50114` -> `50353`
- Line 430 (`antigravity`): `50114` -> `50353`

## Requirements

- **R1.** WHEN `--plan` or `--plan-rev` is passed, or `--max-bytes` is outside `1000` to `1000000`, THEN `scripts/review-reading.py` exits `2` with empty stdout and a single-line stderr message starting with `review-reading: error: `.
- **R2.** WHEN `scripts/review-reading.py` runs with default flags, THEN it uses `--max-bytes=25000` across `== rubric documents ==` and `== governance grep ==`, keeps `--max-lines=200` for governance `git grep`, calls `pin-search.py` with `--max-lines=1`, and emits no `== linked plan ==` section.
- **R3.** WHEN `pin-search.py` exits `0` for a touched file, THEN `== pins ==` emits exactly one line `<PATH>\t<state>\thash <H>\tpath <P>\tbasename <B>\t<N> files\t<M> hits` summing emitted hits and `truncated` counts per kind, and emits the absent-file warning when `state == "absent"`.
- **R4.** WHEN a rubric document block exceeds the remaining `--max-bytes` budget, THEN E3 replaces its body with its header, up to `50` Markdown headings (stripping `<digits>\t` prefixes from `doc-section.py` output and skipping fenced code blocks), and the `[omitted: ...]` notice.
- **R5.** WHEN a governance `git grep` block's match lines exceed `160` chars or exhaust the remaining `--max-bytes` budget, THEN E3 clips lines to `160` chars, preserves the 2-line header, and stops admitting lines with `... truncated <omitted> lines (--max-bytes budget)`.
- **R6.** WHEN `.agents/skills/repo-review/SKILL.md` line 14 is updated per R-1 and `docs/engineering/startup-budgets.md` per B-1, THEN `python3 -I scripts/startup-bytes.py check --rev HEAD` reports `startup-bytes: PASS 15 cells`.
- **R7.** WHEN `scripts/review-reading.py` runs on existing non-`--plan` invocations, THEN section order (minus `== linked plan ==`), exit codes, `== summary ==` fields, and trusted helper loading from `--main-rev` for `doc-section.py` and `pin-search.py` remain unchanged.
- **R8.** WHEN `scripts/review-reading.py` runs on governance PR #952 (`8d91138a`) and the three K03 code PRs (`4694d3ad`, `a6666104`, `e4be2509`), THEN every run exits `0` and produces total stdout `<= 30000` bytes.
- **R9.** WHEN the assembled stdout of `scripts/review-reading.py` exceeds `30000` bytes, THEN E3.3 appends `output size <total_bytes> bytes exceeds 30000-byte target ceiling` to `== warnings ==` and rebuilds `== summary ==` once so `warnings` equals `len(warnings)`.

## Invariants and safety rules

- Read-only script using only the Python standard library and `git`.
- Sibling helpers (`doc-section.py`, `pin-search.py`) remain extracted and executed exclusively from `--main-rev`; `plan-reading.py` is no longer executed by `review-reading.py`.
- No network access, no Azure access, no writes inside the repository.
- Protected paths (`.agents/skills/repo-review/SKILL.md`, `scripts/`, `docs/engineering/startup-budgets.md`) require Hari's merge under `AGENTS.md` GOVERNANCE "Merge rule".

## Test map

### Existing test updates (contract changes for E1 and E2)

- `EXPECTED_HEADERS` (lines 22-31): remove `"== linked plan =="`.
- `test_cli_errors` (lines 167-187): replace the two missing-pair `--plan`/`--plan-rev` cases with `--max-bytes 999`, `--max-bytes 1000001`, `--plan items/1/p.md`, and `--plan-rev <base>`.
- `test_pins_and_new_file_warning` (lines 517-532): replace `refs/pin.txt:1` and `src/BrandNew.cs\tsummary\tabsent\t` assertions with exact E2 rows `src/App.cs\tpresent\thash 0\tpath 1\tbasename 0\t1 files\t1 hits` and `src/BrandNew.cs\tabsent\thash 0\tpath 0\tbasename 0\t0 files\t0 hits` (keeping the absent warning assertion).
- `test_linked_plan_pass_and_fail` (lines 533-563): remove (superseded by `--plan` / `--plan-rev` exit-`2` rejection in `test_cli_errors` and `T5`).
- `test_output_order_and_summary_counts` (lines 564-599): remove `--plan` and `--plan-rev` arguments; keep header-order and summary assertions.
- `test_sibling_helpers_loaded_from_main_rev` (lines 600-657): remove `--plan`/`--plan-rev` arguments and `== linked plan ==` assertions; keep poisoning `doc-section.py`, `pin-search.py`, and `plan-reading.py` and assert `src/App.cs\tpresent\thash 0\tpath 1\tbasename 0\t1 files\t1 hits` in `== pins ==`.

All other existing tests in `scripts/tests/test_review_reading.py` remain unchanged and must pass.

### New tests (T1 to T6)

| ID | Test name | Inputs and setup | Literal expected output / assertion |
|---|---|---|---|
| T1 | `test_pin_counts_by_kind_with_truncation` | touched file with 1 `sha256` hit, 1 `git-blob` hit, 3 `path` hits, and 4 `basename` hits across 3 distinct files (exceeding `--max-lines=1` passed to `pin-search.py`) | exit `0`; exact single row `<path>\tpresent\thash 2\tpath 3\tbasename 4\t3 files\t9 hits` in `== pins ==` |
| T2 | `test_rubric_docs_max_bytes_heading_fallback` | governance diff with (a) a rubric doc exceeding `--max-bytes 1500` containing fenced `#` comments, (b) a doc with no headings exceeding `--max-bytes`, and (c) a doc with `55` headings exceeding `--max-bytes` | exit `0`; (a) emits header + indented headings skipping fenced `#` + `[omitted: ... bytes exceeds remaining --max-bytes budget (...) bytes left; read directly if needed]`; (b) emits `  (no headings)`; (c) emits `50` headings plus `  ... truncated 5 headings` |
| T3 | `test_governance_grep_max_bytes_and_line_clipping` | governance diff with a `160`-char grep match line, a `161`-char grep match line, and enough hits to trigger both `--max-lines` (`tail_trunc > 0`) and `--max-bytes` | exit `0`; keeps 2-line header; `160`-char line unclipped; `161`-char line clipped to `157` chars + `...`; combined truncation emits `... truncated <remaining + tail_trunc> lines (--max-bytes budget)` |
| T4 | `test_doc_section_heading_extraction_in_fallback` | `doc-section.py` block (lines prefixed with `<digits>\t`) exceeding remaining `--max-bytes` | exit `0`; fallback strips `<digits>\t` before matching headings and emits indented `##` / `###` heading lines |
| T5 | `test_plan_flags_rejected` | `--plan items/948/plan.md --plan-rev <base>` | exit `2`, empty stdout, single-line stderr starting with `review-reading: error: ` |
| T6 | `test_runtime_output_ceiling_warning` | diff whose rubric document exceeds `30000` bytes run with `--max-bytes 40000` | exit `0`; `== warnings ==` contains `exceeds 30000-byte target ceiling`; `== summary ==` `warnings` equals `len(found["== warnings =="])` |

## Plan-check questions (a) to (f)

- **(a) Effort scaling and caps:**
  - `== rubric documents ==` and `== governance grep ==` share `--max-bytes` (default `25000`, max `1000000`).
  - Document heading fallbacks cap at `50` headings per document; grep match lines clip to `160` chars; `git grep` lines remain capped per command by `--max-lines` (default `200`, max `10000`).
  - `== pins ==` emits exactly `1` row per touched file (scales cleanly with `len(touched)`; `3586` B for the 33-file K03 verifier PR).
  - `== linked plan ==` is removed completely.
  - Deferred post-merge record is capped at 3 measurable eligible comprehensive reviews, examining at most 6.
- **(b) Stricter than parent plan:** Removes linked-plan output and full pin hit dumps (under Decision `7955183948`, amending Decision `7884517977` point 1) and bounds rubric documents and governance grep by `--max-bytes=25000`. Standalone `scripts/pin-search.py` and `scripts/plan-reading.py` are unchanged.
- **(c) External dependencies not on `main` or in the PR:** None. Only Python standard library, `git`, and the existing `scripts/doc-section.py` and `scripts/pin-search.py` on `main`.
- **(d) Routes on `origin/main` at `fd1084d1623f31835d7d8e13dc4f641b7911d38f`:**
  1. `.github/workflows/dotnet-verification.yml` lines 316-317: runs `python3 -I -m unittest discover -s scripts/tests -p test_review_reading.py -v` directly; accepts the change.
  2. `.github/workflows/dotnet-verification.yml` line 333: runs `python3 -I scripts/startup-bytes.py check --rev HEAD`; accepts the change because B-1 updates all three `cold-review` budgets by exact `+239` B delta.
  3. `scripts/docs-skip-gate.py` lines 136-138 and 164-165: classifies `scripts/` and `.agents/` changes as `docs_only=false`, so full verification runs.
  4. `.agents/skills/repo-review/SKILL.md` line 14: updated in this PR (R-1) to remove `[--plan <plan path> --plan-rev <plan commit>]` and match the stripped-down output.
  5. `scripts/pin-search.py` lines 24, 33-36, 63-66, and 176-186: accepts `--max-lines=1` and emits the exact tab-separated rows parsed by E2.
  6. `scripts/plan-reading.py` lines 88-94 and 270-273: no longer invoked by `scripts/review-reading.py`; remains unchanged for standalone plan-check use.
  7. `scripts/startup-bytes.py` lines 29-48, 290-315 (`extraction_text`), 318-333 (`undeclared_reads`), and 336-355 (`budget_findings`), plus `docs/engineering/startup-budgets.md` lines 355-431: `READ_PATH_RE` matches on the new line 14 are unchanged (`CLAUDE.md`, `docs/agents/claude-operations.md`), and all three `cold-review` budgets are updated in B-1.
  8. `package.json` lines 1-18 and `scripts/check-docs.mjs` lines 1-50: back `npm run check:docs` in `## Acceptance commands`.
- **(e) Inputs of checks defined by the plan:** `none`. `scripts/review-reading.py` is a read helper that prints context; it does not judge data validity or gate merges.
- **(f) Rule text moved out of startup files:** `none`. `.agents/skills/repo-review/SKILL.md` line 14 is updated in place to match the stripped-down wrapper; no rule text is deleted from a startup file and moved to an uncounted file.

## Deployment assumptions

None. All changes run offline with Python standard library, `git`, and existing repo checks.

## Acceptance commands

Each result is recorded in the pull request description against the final head SHA:

- `python3 -I -m unittest discover -s scripts/tests -p test_review_reading.py -v`: all updated existing tests and new tests (T1 to T6) pass.
- `python3 -I scripts/startup-bytes.py check --rev HEAD`: `startup-bytes: PASS 15 cells`.
- `npm run check:docs`: 0 warnings in changed files.
- Smoke runs of `python3 -I scripts/review-reading.py` on governance PR #952 (`8d91138a`) and the three K03 code PRs (`4694d3ad`, `a6666104`, `e4be2509`), each compared against `^1` with `--main-rev` at `^1`:
  - Every one of the 4 runs exits `0`.
  - Every one of the 4 runs produces total stdout `<= 30000` bytes.
  - Record each run's exact byte size, fallback/truncation counts, and `== summary ==` line.

## Deferred work

- **Post-merge cold-review record (no pass/fail gate).** Not on the verdict path.
  - Who: the session Hari directs after `review-reading-bound-pins` merges.
  - Stage: after the next 3 measurable eligible comprehensive `repo-reviewer` cold reviews on `claude-opus-5-5` (the model pinned by `.claude/agents/repo-reviewer.md` line 5 when spawned without a model override), posted after the merge commit time. A pull request is eligible if and only if **every** file it touches matches: `AGENTS.md`, `CLAUDE.md`, `docs/` excluding `docs/operations/`, `.agents/`, `.claude/`, `.codex/`, `scripts/`, `items/`, or `.github/ISSUE_TEMPLATE/`. Verified on 2026-12-22: excludes `4694d3ad` (K03 run-scenario), `a6666104` (K03 run-workflow), and `e4be2509` (K03 run-verifier); includes `8d91138a` (PR #952) and `98de1552` (PR #971, issue 968).
  - Metrics recorded (report only, no pass or fail): API requests, `cache_creation_input_tokens` sum, `cache_read_input_tokens` sum, total tool calls, and tool calls reading the wrapper output (aggregate-only, no private paths or session IDs).
  - Cap and exhaustion: 3 measured eligible reviews, examining at most 6 eligible comprehensive reviews; exhaustion action is `record the gap and continue`.
  - Completion evidence: one comment on #948 with those per-review aggregate numbers.
  - Gate it blocks: none (supersedes the pass-mark rule of [Approval 7885401560](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7885401560) and point 4 of [Decision 7955183948](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/948#issuecomment-7955183948)).
- **Extension to implementation sessions.** Not on the verdict path. Does not depend on a cold-review pass. Prerequisite: its own plan must define before-numbers using startup-read tool calls (calls to `docs/agents/`, `.agents/`, `AGENTS.md`, `CLAUDE.md`), not total requests. Gate it blocks: none.

## Reading list

```reading-list
base fd1084d1623f31835d7d8e13dc4f641b7911d38f
change scripts/review-reading.py
change scripts/tests/test_review_reading.py
change .agents/skills/repo-review/SKILL.md
change docs/engineering/startup-budgets.md
section scripts/review-reading.py lines 24-30
section scripts/review-reading.py lines 44-55
section scripts/review-reading.py lines 80-96
section scripts/review-reading.py lines 364-412
section scripts/review-reading.py lines 755-830
section scripts/tests/test_review_reading.py lines 20-35
section scripts/tests/test_review_reading.py lines 58-100
section scripts/tests/test_review_reading.py lines 167-190
section scripts/tests/test_review_reading.py lines 517-660
section scripts/doc-section.py lines 1-20
section scripts/doc-section.py lines 250-270
section scripts/pin-search.py lines 20-40
section scripts/pin-search.py lines 60-70
section scripts/pin-search.py lines 170-190
section scripts/plan-reading.py lines 85-96
section scripts/plan-reading.py lines 248-275
section .github/workflows/dotnet-verification.yml lines 310-335
section scripts/docs-skip-gate.py lines 133-168
section .agents/skills/repo-review/SKILL.md lines 12-16
section scripts/startup-bytes.py lines 29-48
section scripts/startup-bytes.py lines 290-355
section docs/engineering/startup-budgets.md lines 355-431
section AGENTS.md heading Hard safety rules
section AGENTS.md heading Merge rule
section AGENTS.md heading Handoffs
section CLAUDE.md lines 1-20
section .claude/agents/repo-reviewer.md lines 1-11
section docs/agents/claude-operations.md lines 1-10
section package.json lines 1-18
section scripts/check-docs.mjs lines 1-50
section scripts/issue-context.py lines 1-20
```

## Sources

- Issue #948 body, comments `7884477894`, `7884517977`, `7885401560`, `7887510813`, `7949264369`, `7949508259`, `7949658629`, `7949828473`, `7949933293`, `7950547192`, `7954630921`, `7954870103`, `7955183948`, `7955359561`, `7955495721`, `7955574911`, `7955847074`, and `7956141517`.
- Repository files at `fd1084d1623f31835d7d8e13dc4f641b7911d38f` listed in `## Reading list`.
- Local profiling and simulation runs on 2026-12-22 against merged commits `8d91138a`, `4694d3ad`, `a6666104`, and `e4be2509`.

## Open questions for Hari

None.

## Stop rule

The implementer stops and hands off under `AGENTS.md` GOVERNANCE "Handoffs" when it needs to change a contract (E1 to E4, R-1, B-1), a requirement (R1 to R9), an invariant, or the scope above, including any file outside the four allowed files.
