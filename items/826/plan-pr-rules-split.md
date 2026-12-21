# pr-rules-split contract-grade plan

Split `docs/agents/pull-requests.md` (21,937 UTF-8 bytes on `origin/main` at `1130d926bdd3f0bc57b7c0f3bf8ab631215fb537`) by moving rules 1, 2, 4, and 11 to 13 (3,417 bytes of rule text) verbatim into a new file `docs/agents/session-rules.md`, while keeping pull-request rules 3 and 5 to 10 and `## Verification gates` in `docs/agents/pull-requests.md`. Insert HTML comment list breaks (`<!-- -->`) between skipped rule runs in `docs/agents/session-rules.md`, `docs/agents/pull-requests.md`, and `AGENTS.md` (`### Hard safety rules`) so CommonMark renders every rule number accurately, and add a deterministic `ordered-list-numbering` check to `scripts/docs-rules.mjs` (with contract doc and tests) to catch future mismatches mechanically. Update startup skill read sentences, documentation pointers (leaving headroom below `AGENTS.md`'s 14,085-byte limit), `scripts/review-reading.py` (with its unit test), the two `omitClaudeMd` sentences required by `#893` decision `7668403439`, and all 15 startup budgets in `docs/engineering/startup-budgets.md`.

## Goal and authority

- **PR name:** `pr-rules-split`
- **Revision:** `r3`
- **Issue:** #826 (`https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826`)
- **Base commit:** `1130d926bdd3f0bc57b7c0f3bf8ab631215fb537` (`origin/main`)
- **Plan branch:** `antigravity/826-plan`
- **Goal:** Deliver Cut 2 of the unpaused #826 sequence by moving rules 1, 2, 4, 11, 12, and 13 verbatim into `docs/agents/session-rules.md` with accurate CommonMark list numbering, keeping rules 3 and 5 to 10 and `## Verification gates` in `docs/agents/pull-requests.md` with accurate list numbering, fixing `AGENTS.md` `### Hard safety rules` list numbering while leaving headroom below `agentsMaxBytes = 14085`, adding the advisory `ordered-list-numbering` check to `scripts/docs-rules.mjs`, updating active citations and `scripts/review-reading.py`, applying `#893` decision `7668403439` to `CLAUDE.md` and `docs/agents/history.md`, and ratcheting all 15 cells of `docs/engineering/startup-budgets.md` to the new measured values.

### Authority chain (in creation order)

1. Issue #826 body: establishes the proposal baseline and the goal of lowering startup reads across roles.
2. [#826 decision 7580792334](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7580792334) (2026-12-10): sets UTF-8 bytes per role and tool as the target, whole-file counting (point 2), a failing CI budget ratchet in both directions with raises made in the same PR on a Hari-only path (point 5), repeating the tool loading probe when the documentation map's layout changes (point 8), and one PR per cut (point 9).
3. [#826 decision 7612631237](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7612631237) (2026-12-11): adopts the per-role split method and requires updating every link, anchor, and test found with `scripts/pin-search.py` in the same PR (point 2), and sets the `AGENTS.md` ceiling rule (point 3, amended by decision `7904021856`).
4. [#826 decision 7615491980](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7615491980) (2026-12-11): paused #826 until #873 telemetry landed (lifted by decision `7893906398`).
5. [#893 decision 7668403439](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/893#issuecomment-7668403439) (2026-12-13, linked on #826 by pointer [7668410272](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7668410272) and adopted for the next `CLAUDE.md` PR by decision `7893906398` point 2.3): requires the next PR that changes `CLAUDE.md` to update the two "not verified" `omitClaudeMd` sentences in `CLAUDE.md:43` and `docs/agents/history.md:42`.
6. [#826 decision 7893906398](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7893906398) (2026-12-20): unpaused #826 and set cut order 1 to 4, with Cut 2 splitting `docs/agents/pull-requests.md` so non-PR roles (`planning`, `plan-check`, `control-session`) stop loading PR-opening and verification-gate rules; one PR per cut (point 4).
7. [#826 approval 7895595476](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7895595476) (2026-12-20) and merged PR #960 (`1130d926bdd3f0bc57b7c0f3bf8ab631215fb537`, 2026-12-21): completed Cut 1 (`agents-tighten`), making Cut 2 (`pr-rules-split`) the earliest eligible unmerged pull request in the sequence.
8. [#826 decision 7904021856](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7904021856) (2026-12-21): (1) scopes lowering `agentsMaxBytes` in `scripts/docs-rules.mjs` to cuts meant to shrink `AGENTS.md` (amending decision `7612631237` point 3), keeping `agentsMaxBytes = 14085` in Cut 2 while leaving headroom below `14085` for review edits; (2) authorizes adding the `ordered-list-numbering` advisory check (`scripts/docs-rules.mjs`, `docs/engineering/documentation-checks.md`, `scripts/tests/docs-check.test.mjs`), HTML comment list breaks in `docs/agents/session-rules.md`, `docs/agents/pull-requests.md`, and `AGENTS.md` (`### Hard safety rules`), and `remark` list-start verification as an exception to decision `7893906398` point 4; (3) sets `# Session rules` and a concise two-sentence intro for `docs/agents/session-rules.md`, and replaces manual stale-pointer inspection with a recorded `git grep` check.

Note on decision `7893906398` point 2.3: that point mentions the `omitClaudeMd` wording update with Cut 3 (`CLAUDE.md` slim), while `#893` decision `7668403439` point 1 explicitly requires the update in "the next pull request that changes `CLAUDE.md`". Because Cut 2 updates `CLAUDE.md:38` to cite `docs/agents/session-rules.md`, this PR is the next PR changing `CLAUDE.md` and includes those two sentences here rather than leaving them stale until Cut 3.

## Scope

### Files allowed to change (19 files)

1. `docs/agents/session-rules.md` (new file)
2. `docs/agents/pull-requests.md`
3. `AGENTS.md`
4. `docs/agents/factory.md`
5. `.agents/skills/plan-pr/SKILL.md`
6. `.agents/skills/plan-check/SKILL.md`
7. `.agents/skills/control-session/SKILL.md`
8. `.agents/skills/implement-plan/SKILL.md`
9. `.agents/skills/repo-review/SKILL.md`
10. `CLAUDE.md`
11. `docs/agents/history.md`
12. `docs/agents/antigravity.md`
13. `docs/agents/factory-edge-cases.md`
14. `scripts/review-reading.py`
15. `scripts/tests/test_review_reading.py`
16. `docs/engineering/startup-budgets.md`
17. `scripts/docs-rules.mjs`
18. `scripts/tests/docs-check.test.mjs`
19. `docs/engineering/documentation-checks.md`

### Paths that must not change

Every path outside the 19 files listed above, including `.github/workflows/`, `scripts/startup-bytes.py`, `scripts/codex-review-gate.py`, `scripts/record-cold-review.py`, `src/`, `tests/`, `infra/`, `scenarios/`, `results/`, `docs/blueprint.md`, `docs/adr/`, and historical `items/` files.

### Size estimate

Estimate, 2026-12-21, basis: 19 files (1 new, 18 modified) and roughly 240 to 330 changed lines across creating `docs/agents/session-rules.md` with 6 verbatim rule lines, HTML comment list breaks, and a two-sentence intro; removing those 6 lines and adding one list break in `docs/agents/pull-requests.md`; adding one list break and shortened pointers in `AGENTS.md`; updating pointer sentences in 9 other governance and skill files; updating 2 lines plus 1 unit test in `scripts/review-reading.py` and `scripts/tests/test_review_reading.py`; adding the `ordered-list-numbering` check, contract row, and tests in `scripts/docs-rules.mjs`, `docs/engineering/documentation-checks.md`, and `scripts/tests/docs-check.test.mjs`; and updating `reads` entries and 15 `budget` integers in `docs/engineering/startup-budgets.md`. Size is reported, not enforced.

## External contracts

- **`docs/agents/session-rules.md`:**
  - Level-1 heading: `# Session rules`.
  - Concise two-sentence intro (aiming for roughly 220 to 280 bytes so growth on the 6 PR and review cells stays close to zero) stating that this file holds rules 1, 2, 4, and 11 to 13 of `AGENTS.md` "Before opening a pull request" (with rules 3 and 5 to 10 and verification gates in `[pull-requests.md](pull-requests.md)`), and that bare rule numbers keep their `AGENTS.md` numbering and both files count as part of `AGENTS.md`.
  - Level-2 heading: `## Rules`.
  - Contains verbatim rules `1.`, `2.`, `4.`, `11.`, `12.`, and `13.` of `AGENTS.md` "Before opening a pull request" (moved from `docs/agents/pull-requests.md` lines 13, 14, 16, 47, 48, and 49 on `origin/main`, original numbers preserved with no renumbering).
  - CommonMark ordered-list breaks: `<!-- -->` on its own line separated by blank lines sits between rule `2.` and rule `4.`, and between rule `4.` and rule `11.`, so `remark` + `remark-gfm` parses three ordered lists with `(start, itemCount)` pairs `[(1, 2), (4, 1), (11, 3)]`.
- **`docs/agents/pull-requests.md`:**
  - Preserves `# Before opening a pull request`, `## Rules` (keeping lines 9 and 11 and verbatim rules `3.`, `5.`, `6.`, `7.`, `8.`, `9.`, and `10.`), and `## Verification gates` (lines 51 to 63 verbatim).
  - Intro cites `[session-rules.md](session-rules.md)` for rules 1, 2, 4, and 11 to 13, preserves bare-rule-number semantics (rules 1 to 13 across the two files), and keeps the rule that both files count as part of `AGENTS.md`.
  - CommonMark ordered-list break: `<!-- -->` on its own line separated by blank lines sits between rule `3.` and rule `5.`, so `remark` + `remark-gfm` parses two ordered lists under `## Rules` with `(start, itemCount)` pairs `[(3, 1), (5, 6)]`, plus the unchanged `(1, 3)` ordered list under `## Verification gates` (lines 55 to 57), giving full-file tuples `[(3, 1), (5, 6), (1, 3)]`.
  - Preserves the external rule references in `scripts/codex-review-gate.py:58` (`docs/agents/pull-requests.md "Rules" rule 10`) and `scripts/record-cold-review.py:4` (`docs/agents/pull-requests.md rule 8`).
- **`AGENTS.md`:**
  - Preserves all 17 existing headings verbatim.
  - `### Hard safety rules` (lines 38 to 50) places `<!-- -->` on its own line separated by blank lines between rule `3.` and rule `5.` (lines 42 and 43 on `origin/main`), so `remark` + `remark-gfm` parses two ordered lists with `(start, itemCount)` pairs `[(1, 3), (5, 8)]`.
  - Total UTF-8 byte length MUST be `<= 14060` bytes (at least 25 bytes of headroom below `agentsMaxBytes = 14085` in `scripts/docs-rules.mjs:7`).
- **Skill read sentences (parsed by `scripts/startup-bytes.py` `READ_PATH_RE` at lines 46-48 and `extraction_text` at lines 290-315):**
  - `.agents/skills/plan-pr/SKILL.md:6` names `docs/agents/session-rules.md` and MUST NOT name `docs/agents/pull-requests.md`.
  - `.agents/skills/plan-check/SKILL.md:6` names `docs/agents/session-rules.md` and MUST NOT name `docs/agents/pull-requests.md`.
  - `.agents/skills/control-session/SKILL.md:6` names `docs/agents/session-rules.md` and MUST NOT name `docs/agents/pull-requests.md`.
  - `.agents/skills/implement-plan/SKILL.md:6` names both `docs/agents/session-rules.md` and `docs/agents/pull-requests.md`.
  - `.agents/skills/repo-review/SKILL.md:25` (`| anything |` row) names both `docs/agents/session-rules.md` and `docs/agents/pull-requests.md`.
- **`scripts/review-reading.py`:**
  - Line 322 `anything` row detail note mentions `docs/agents/session-rules.md` alongside `AGENTS.md` and `docs/agents/pull-requests.md` (exact prose is left to the implementer).
  - Line 654 adds the `'"Before opening a pull request"'` grep key when `path in ("docs/agents/pull-requests.md", "docs/agents/session-rules.md") and cut == "Rules"`.
- **`scripts/docs-rules.mjs`:**
  - `agentsMaxBytes` remains `14085` (unchanged, per decision `7904021856` point 1).
  - Exports `rulePointers` with exactly 8 keys: `'agents-size'`, `'duplicate-id'`, `'missing-file'`, `'missing-heading'`, `'missing-heading-in-file'`, `'ordered-list-numbering'`, `'punctuation'`, and `'undefined-id'`.
  - The `'ordered-list-numbering'` entry points to `docs/engineering/documentation-checks.md` `"Contract"` with fix text `'start a new list with an HTML comment (<!-- -->) before a skipped item number, or renumber items sequentially'`.
  - Advisory rule `docs:ordered-list-numbering`: visits every `list` node with `node.ordered && node.start != null`, iterates `node.children` with zero-based `index`, reads the source text at `item.position?.start?.offset` via `/^(\d+)[.)]/`, parses `written`, computes `rendered = node.start + index`, and when `written !== rendered` reports ``Ordered list item is numbered ${written} in source but renders as ${rendered}`` via `report(..., item, 'ordered-list-numbering')`.
- **`docs/engineering/documentation-checks.md`:**
  - Adds one row to the `## Contract` table (lines 9 to 17) for `Ordered list numbering`: Supported input `Ordered Markdown lists in prose`, Finding `An item's source number differs from its CommonMark rendered number (start plus zero-based index)`.
- **`docs/engineering/startup-budgets.md`:**
  - Preserves the version-1 JSON schema (`version`, `roles`, `tools`, `skills`, `cells`) enforced by `scripts/startup-bytes.py:168-227`.
  - All 9 non-PR cells (`planning`, `plan-check`, `control-session` across `claude-code`, `codex`, `antigravity`) replace `docs/agents/pull-requests.md` with `docs/agents/session-rules.md`.
  - All 6 PR and review cells (`implementation`, `cold-review` across `claude-code`, `codex`, `antigravity`) keep `docs/agents/pull-requests.md` and add `docs/agents/session-rules.md`.
  - Each `docs/agents/session-rules.md` entry sets `"loading": "verified"` for `claude-code` (whole-file `Read` tool under 2,000 lines and 25,000 tokens, matching the existing `claude-code` `basis` wording in `docs/engineering/startup-budgets.md:46`) and `"loading": "assumption"` for `codex` and `antigravity` (until the probe in `#826` decision `7580792334` point 8 repeats).
  - All 15 `budget` integers equal `python3 -I scripts/startup-bytes.py measure --rev HEAD`.

## Requirements

- **R1 (`docs/agents/session-rules.md` creation and `docs/agents/pull-requests.md` split):**
  - WHEN the split is performed, THEN:
    1. `docs/agents/session-rules.md` uses `# Session rules` as its level-1 heading, a concise two-sentence intro (External contracts), and `## Rules`.
    2. Rules `1.`, `2.`, `4.`, `11.`, `12.`, and `13.` move verbatim from `docs/agents/pull-requests.md` lines 13, 14, 16, 47, 48, and 49 (`3,417` UTF-8 bytes total, measured by script on `origin/main`) into `docs/agents/session-rules.md` under `## Rules`, keeping their original numbers unchanged, with `<!-- -->` on its own line separated by blank lines between `2.` and `4.` and between `4.` and `11.` (`[(1, 2), (4, 1), (11, 3)]`).
    3. Lines 9 and 11, rules `3.`, `5.`, `6.`, `7.`, `8.`, `9.`, and `10.`, and `## Verification gates` (lines 51 to 63, keeping its `(1, 3)` ordered list) stay verbatim in `docs/agents/pull-requests.md`, with `<!-- -->` on its own line separated by blank lines between `3.` and `5.` (full-file ordered lists `[(3, 1), (5, 6), (1, 3)]`).
    4. Both file intros cross-link each other and preserve bare-rule-number semantics and "counts as part of `AGENTS.md`" wording.
  - **Failure path:** If any rule line would be altered, dropped, or renumbered, or if `remark` parses any ordered list with a wrong `(start, itemCount)` tuple, stop and hand off under the stop rule.

- **R2 (Skill read sentences and citations):**
  - WHEN the five skill files under `.agents/skills/` are updated, THEN:
    1. First body lines (`:6`) of `.agents/skills/plan-pr/SKILL.md`, `.agents/skills/plan-check/SKILL.md`, and `.agents/skills/control-session/SKILL.md` name `docs/agents/session-rules.md` and do not name `docs/agents/pull-requests.md`.
    2. `.agents/skills/implement-plan/SKILL.md:6` and `.agents/skills/repo-review/SKILL.md:25` (`| anything |` row) name both `docs/agents/session-rules.md` and `docs/agents/pull-requests.md`.
    3. In-body citations to moved rules are updated:
       - `.agents/skills/plan-pr/SKILL.md:20`: `docs/agents/session-rules.md` rules 1, 2 and 4.
       - `.agents/skills/plan-check/SKILL.md:20`: `docs/agents/session-rules.md` for rules 1, 2 and 4 (and rule 4 for model-evaluation recomputation).
       - `.agents/skills/control-session/SKILL.md:26`: `docs/agents/pull-requests.md` rule 8 and `docs/agents/session-rules.md` rule 11.
       - `.agents/skills/implement-plan/SKILL.md:19`: `docs/agents/session-rules.md` rule 13 (long commands) and rule 11 (cap exhaustion); rule 8 and `## Verification gates` remain `docs/agents/pull-requests.md`.
       - `.agents/skills/repo-review/SKILL.md:47`: a touched line in `docs/agents/pull-requests.md` `"Rules"` or `docs/agents/session-rules.md` `"Rules"` adds the key `'"Before opening a pull request"'`.
  - **Failure path:** If `scripts/startup-bytes.py check --rev HEAD` reports `undeclared-read` or line 6 of any non-PR skill matches `docs/agents/pull-requests.md`, fix the read sentence or manifest entry before proceeding.

- **R3 (`AGENTS.md` and `docs/agents/` pointer updates and list break):**
  - WHEN documentation pointers are updated, THEN:
    1. `AGENTS.md:15` (`plan-pr`, `plan-check`) and `AGENTS.md:17` (`control-session`) replace `[pull-requests.md](docs/agents/pull-requests.md#rules) ...` with `[session-rules.md](docs/agents/session-rules.md)`.
    2. `AGENTS.md:16` (`implement-plan`) and `AGENTS.md:18` (`repo-review`) cite both `[session-rules.md](docs/agents/session-rules.md)` and `[pull-requests.md](docs/agents/pull-requests.md)`.
    3. `AGENTS.md:111` is shortened to state that all roles read `[session-rules.md](docs/agents/session-rules.md)` (rules 1, 2, 4, 11-13) and PR work or cold review also reads `[pull-requests.md](docs/agents/pull-requests.md)`, and that both count as part of `AGENTS.md`.
    4. `AGENTS.md` inserts `<!-- -->` on its own line separated by blank lines between hard safety rules `3.` and `5.` (lines 42-43 on `origin/main`), so `### Hard safety rules` renders `[(1, 3), (5, 8)]`.
    5. `AGENTS.md` preserves all 17 existing headings verbatim and measures `<= 14060` UTF-8 bytes (at least 25 bytes headroom below `14085`). Draft math on `origin/main` with the shortened line 111 and the 11-byte list break is `14,058` bytes (27 bytes headroom); omitting ` (rules 1, 2, 4, 11-13)` (23 bytes) yields `14,035` bytes (50 bytes headroom).
    6. `docs/agents/factory.md:81-82` replace `[pull-requests.md "Rules"](pull-requests.md#rules) (rules 1, 2, 4, and 11 to 13)` with `[session-rules.md](session-rules.md)`; `docs/agents/factory.md:83` cites both `[session-rules.md](session-rules.md)` and `[pull-requests.md](pull-requests.md)`.
    7. `docs/agents/antigravity.md:23` cites `[docs/agents/session-rules.md](session-rules.md)` for rules 1, 2, 4, and 11 to 13 and `[docs/agents/pull-requests.md](pull-requests.md)` for rules 3 and 5 to 10 (listing `session-rules.md` before `pull-requests.md`, with each file paired with its own rule range).
    8. `docs/agents/factory-edge-cases.md:33` updates `docs/agents/pull-requests.md rule 4` to `docs/agents/session-rules.md rule 4`.
  - **Failure path:** If `AGENTS.md` exceeds `14060` UTF-8 bytes without weakening a rule, stop and hand off rather than changing `agentsMaxBytes`.

- **R4 (`CLAUDE.md` pointer update and `#893` decision `7668403439` `omitClaudeMd` wording):**
  - WHEN `CLAUDE.md` and `docs/agents/history.md` are updated, THEN:
    1. `CLAUDE.md:38` cites `[docs/agents/session-rules.md](docs/agents/session-rules.md)` for rules 1, 2, 4, and 11 to 13 and `[docs/agents/pull-requests.md](docs/agents/pull-requests.md)` for rules 3 and 5 to 10 (listing `session-rules.md` before `pull-requests.md`, with each file paired with its own rule range).
    2. `CLAUDE.md:43` replaces the parenthetical `(not yet verified in this repository)` on `omitClaudeMd: true` with wording stating that `omitClaudeMd` took effect for `plan-checker` in the Claude desktop Code tab on 2026-12-13 (`#893` comment `7668367698`), without claiming the same for `repo-reviewer`, whose runs have not been captured.
    3. `docs/agents/history.md:42` replaces `whether it takes effect in this repository's sessions is not verified` with wording stating that `omitClaudeMd` took effect for `plan-checker` in the Claude desktop Code tab on 2026-12-13 (`#893` comment `7668367698`), without claiming the same for `repo-reviewer`, whose runs have not been captured.
  - **Failure path:** If wording claims `omitClaudeMd` is verified for `repo-reviewer`, fix it before proceeding.

- **R5 (`scripts/review-reading.py` and unit test):**
  - WHEN `scripts/review-reading.py` is updated, THEN:
    1. Line 322 updates the `anything` row detail note to mention `docs/agents/session-rules.md` alongside `AGENTS.md` and `docs/agents/pull-requests.md`.
    2. Line 654 changes `if path == "docs/agents/pull-requests.md" and cut == "Rules":` to `if path in ("docs/agents/pull-requests.md", "docs/agents/session-rules.md") and cut == "Rules":`.
    3. `scripts/tests/test_review_reading.py` adds a unit test confirming that: (a) a touched line under `docs/agents/session-rules.md` `## Rules` emits the `'"Before opening a pull request"'` grep key, and (b) a touched line under a different `##` heading of `docs/agents/session-rules.md` does not emit that key.
  - **Failure path:** If any existing test fails because of the line 322 or line 654 change, follow the standing fixture rule under Invariants.

- **R6 (`docs/engineering/startup-budgets.md` manifest and ratchet):**
  - WHEN `docs/engineering/startup-budgets.md` is updated, THEN:
    1. The 9 non-PR cells replace `docs/agents/pull-requests.md` with `docs/agents/session-rules.md`, and the 6 PR and review cells keep `docs/agents/pull-requests.md` and add `docs/agents/session-rules.md`, with `loading` and `basis` set per External contracts.
    2. All 15 `budget` integers are set to the exact values reported by `python3 -I scripts/startup-bytes.py measure --rev HEAD`.
    3. Compared against the baseline on `origin/main` (`1130d926bdd3f0bc57b7c0f3bf8ab631215fb537`), every one of the 9 non-PR cells MUST decrease by at least `15,000` bytes (basis: `pull-requests.md` is `21,937` bytes and `3,417` bytes of rule text move to `session-rules.md`, so with a concise ~220-350 byte intro and list breaks the expected non-PR drop is roughly `18,150` to `18,300` bytes per cell, an estimate as of 2026-12-21).
    4. The PR description records the full 15-cell before-and-after byte table, explicitly listing the small expected increase on the 6 PR and review cells (kept minimal by the concise two-sentence intro) alongside the reductions on the 9 non-PR cells.
  - **Failure path:** If any non-PR cell decreases by fewer than `15,000` bytes or `python3 -I scripts/startup-bytes.py check --rev HEAD` exits nonzero, stop and hand off under the stop rule.

- **R7 (`ordered-list-numbering` check, contract doc, and tests):**
  - WHEN the mechanical list-numbering guard is added, THEN:
    1. `scripts/docs-rules.mjs` adds the `'ordered-list-numbering'` entry to `rulePointers` (8 keys total) and implements the `docs:ordered-list-numbering` rule as specified in External contracts, while keeping `agentsMaxBytes = 14085` unchanged.
    2. `docs/engineering/documentation-checks.md` adds the `Ordered list numbering` row to `## Contract` (External contracts).
    3. `scripts/tests/docs-check.test.mjs` updates the `rulePointers` key-list assertion (lines 88-92) to the 8 sorted keys and adds tests verifying:
       - (a) a contiguous ordered list (`1.`, `2.`, `3.`) emits 0 `ordered-list-numbering` warnings;
       - (b) a skipped number inside one ordered list (`1.`, `2.`, `4.`) emits `Ordered list item is numbered 4 in source but renders as 3` with `check-docs: rule ordered-list-numbering` and `check-docs: fix ordered-list-numbering`;
       - (c) skipped runs separated by `<!-- -->` (`1.`, `2.` / `4.` / `11.`, `12.`, `13.`) emit 0 `ordered-list-numbering` warnings;
       - (d) `)` delimiters are checked consistently (`1)`, `3)` warns `numbered 3 in source but renders as 2`) and unordered lists (`-`, `*`) are ignored;
       - (e) parsing the repository's actual `docs/agents/session-rules.md`, `docs/agents/pull-requests.md`, and `AGENTS.md` with `remark` + `remark-gfm` yields ordered-list `(start, itemCount)` tuples `[(1, 2), (4, 1), (11, 3)]` in `docs/agents/session-rules.md`, `[(3, 1), (5, 6), (1, 3)]` across the full `docs/agents/pull-requests.md` (`[(3, 1), (5, 6)]` under `## Rules` plus `(1, 3)` under `## Verification gates`), and `[(1, 3), (5, 8)]` under `### Hard safety rules` in `AGENTS.md`.
  - **Failure path:** If `npm run check:docs` reports `ordered-list-numbering` warnings in unchanged files outside the 19 allowed files, leave those unchanged files untouched and record one blanket line in the PR description under `docs/agents/pull-requests.md` rule 8.

## Invariants and safety rules

- Every file in scope (all 19 files) is a Hari-only protected path under `.github/CODEOWNERS:5-19` (`/docs/`, `/.*/`, `/*.md`, `/scripts/`); Hari merges the PR.
- No binding rule is deleted or weakened, and original rule numbers 1 to 13 (and `AGENTS.md` hard safety rules 1-3, 5-12) are preserved unchanged and render with matching CommonMark numbers.
- No workflow files, Azure configuration, `scenarios/`, `results/`, `expected.yaml`, `src/`, or `tests/` files change.
- `agentsMaxBytes` remains `14085` in `scripts/docs-rules.mjs:7`.
- ASCII punctuation only; no em or en dashes.
- **Standing fixture rule (Plan rule 2):** When an existing test's fixture is rejected or changed by the widened path check in `scripts/review-reading.py:654` or the new `ordered-list-numbering` check in `scripts/docs-rules.mjs`, the implementer does exactly one of: (a) changes the fixture so it passes the new check while keeping every assertion and the boundary the test exercises; (b) where invalid input or exact output is the test's purpose, keeps the input and updates the expected values to exactly what the plan's check produces. The rule never permits removing a case, loosening an assertion, or changing a check. Each change is listed in the PR implementation notes with the check that forces it.

## Baseline on `origin/main` (`1130d926bdd3f0bc57b7c0f3bf8ab631215fb537`)

Measured with `python3 -I scripts/startup-bytes.py measure --rev origin/main`:

| Role | Tool | Baseline bytes |
|---|---|---:|
| planning | claude-code | 113580 |
| planning | codex | 105128 |
| planning | antigravity | 110694 |
| plan-check | claude-code | 103338 |
| plan-check | codex | 103490 |
| plan-check | antigravity | 102291 |
| implementation | claude-code | 104447 |
| implementation | codex | 95995 |
| implementation | antigravity | 101561 |
| cold-review | claude-code | 50360 |
| cold-review | codex | 49554 |
| cold-review | antigravity | 49554 |
| control-session | claude-code | 105913 |
| control-session | codex | 97461 |
| control-session | antigravity | 103027 |

## Test map

| Requirement | Test / Command | Inputs and literal expected result / boundary |
|---|---|---|
| R1 | Verbatim move check (Python script comparing `origin/main:docs/agents/pull-requests.md` lines 13, 14, 16, 47, 48, 49 against `docs/agents/session-rules.md`, and lines 9, 11, 15, 17-44, 51-63 against `docs/agents/pull-requests.md`) | Every moved rule line appears byte-for-byte in `docs/agents/session-rules.md`; every kept rule line and `## Verification gates` line appears byte-for-byte in `docs/agents/pull-requests.md`; exit 0. |
| R1, R3, R7 | `npm run test:docs` | Exit 0; all existing tests pass with the 8-key `rulePointers` list; new tests cover contiguous lists (0 warnings), skipped list (`1., 2., 4.` -> `numbered 4 in source but renders as 3` + pointer block), `<!-- -->`-separated runs (0 warnings), `)` delimiter (`1), 3)` -> `numbered 3 in source but renders as 2`), unordered lists ignored, and live `remark` + `remark-gfm` AST checks for `session-rules.md` (`[(1, 2), (4, 1), (11, 3)]`), `pull-requests.md` full file (`[(3, 1), (5, 6), (1, 3)]`), and `AGENTS.md` Hard safety rules (`[(1, 3), (5, 8)]`). |
| R2, R6 | `python3 -I scripts/startup-bytes.py check --rev HEAD` | Exit 0; stdout ends with `startup-bytes: PASS 15 cells` (0 `undeclared-read`, 0 `over-budget`, 0 `under-budget`). |
| R6 | `python3 -I scripts/startup-bytes.py measure --rev HEAD` + delta check vs `1130d926bdd3f0bc57b7c0f3bf8ab631215fb537` | Exit 0; every one of the 9 non-PR cells has `baseline - measured >= 15000`. |
| R6 | `python3 -I -m unittest discover -s scripts/tests -p test_startup_bytes.py -v` | Exit 0; all existing tests pass. |
| R5 | `python3 -I -m unittest discover -s scripts/tests -p test_review_reading.py -v` | Exit 0; all existing tests pass, plus the new test asserting `'"Before opening a pull request"'` grep key is emitted when a line under `docs/agents/session-rules.md` `## Rules` is touched and not emitted when another `##` heading in `docs/agents/session-rules.md` is touched. |
| R3, R4, R7 | `npm run check:docs` (with `docs/agents/session-rules.md` staged) and `wc -c AGENTS.md` | Exit 0; `AGENTS.md` is `<= 14060` bytes (no `agents-size` warning); 0 new warnings (`ordered-list-numbering`, broken links, undefined IDs, or non-ASCII punctuation) in any of the 19 changed files. Unchanged-file warnings, if any, take one blanket line in the PR description. |
| R2, R3, R4 | `git grep -n -E 'pull-requests\.md' HEAD -- AGENTS.md CLAUDE.md docs/agents/ .agents/skills/ .claude/ .codex/ scripts/ ':!docs/agents/history.md' \| python3 -c 'import re,sys; p=re.compile(r"pull-requests\.md(?:(?!session-rules\.md)[^;])*?\brules?\s+(?:(?:[0-9, ]\|and \|to \|-)*\b(?:1\|2\|4\|11\|12\|13)\b)"); hits=[l.rstrip() for l in sys.stdin if p.search(l)]; print(f"stale_hits={len(hits)}"); print("\n".join(hits)) if hits else None; sys.exit(1 if hits else 0)'` | Exit 0; stdout is `stale_hits=0`. (Baseline on `origin/main` exits 1 with `stale_hits=16`, catching cross-period references such as `AGENTS.md:111` and multi-rule clauses such as `control-session/SKILL.md:26`.) |
| R2, R3, R4 | `python3 -I scripts/pin-search.py --rev HEAD docs/agents/pull-requests.md` | Recorded output confirms no remaining active non-historical reference sends a non-PR role to `docs/agents/pull-requests.md`. |

Note on `scripts/docs-rules.mjs` and `scripts/check-docs.mjs`: `docs/agents/session-rules.md` is tracked once staged before running `npm run check:docs`, matching `docs/engineering/documentation-checks.md:7`.

## Deployment assumptions

None. All checks run offline against git objects and the local working tree.

## Deferred work

- **Tool loading probe repeat for `docs/agents/session-rules.md` (Codex and Antigravity):**
  - Evidence: `docs/engineering/documentation-checks.md:64` and `#826` decision `7580792334` point 8 require repeating the tool loading probe when the documentation map's layout changes. Because `docs/agents/session-rules.md` is new and was not part of the 2026-12-10 probe, its `loading` value in `docs/engineering/startup-budgets.md` is marked `"assumption"` for Codex and Antigravity.
  - On verdict path: No (governance startup efficiency work; does not affect scenario verdicts).
  - Why deferral is permitted: `docs/engineering/documentation-checks.md:53` and `docs/engineering/documentation-checks.md:64` explicitly allow `"loading": "assumption"` until the probe repeats. Cuts 3 (`CLAUDE.md`) and 4 (`docs/agents/factory.md`) will change the documentation map further, so running one probe after the Cut 1 to 4 sequence avoids duplicate billed Codex sessions and manual Antigravity probes.
  - Responsible session and execution stage: Dedicated probe session after Cut 4 of #826 merges (or earlier if Hari directs), updating only `loading` and `basis` in `docs/engineering/startup-budgets.md`.
  - Prerequisites: Cut 4 of #826 merged to `main` (and Hari's authorization for the billed local Codex probe under `#826` decision `7580792334` point 8).
  - Completion evidence: Recorded probe output for Codex and Antigravity and merged PR updating `loading` and `basis` in `docs/engineering/startup-budgets.md` with `scripts/startup-bytes.py check --rev HEAD` passing.
  - Gate blocked: None.

## Acceptance commands

1. Verbatim line comparison script (R1) -> exit 0.
2. `npm run test:docs` -> exit 0 (includes `ordered-list-numbering` unit tests and live `remark` AST checks for `session-rules.md`, `pull-requests.md`, and `AGENTS.md`).
3. `npm run check:docs` (after staging `docs/agents/session-rules.md`) -> exit 0, 0 new warnings in any of the 19 changed files.
4. `wc -c AGENTS.md` -> `<= 14060` bytes (at least 25 bytes below `agentsMaxBytes = 14085`).
5. `python3 -I scripts/startup-bytes.py check --rev HEAD` -> exit 0, `startup-bytes: PASS 15 cells`.
6. `python3 -I scripts/startup-bytes.py measure --rev HEAD` -> exit 0; verify all 9 non-PR cells drop by `>= 15,000` bytes from `1130d926bdd3f0bc57b7c0f3bf8ab631215fb537`.
7. `python3 -I -m unittest discover -s scripts/tests -p test_startup_bytes.py -v` -> exit 0.
8. `python3 -I -m unittest discover -s scripts/tests -p test_review_reading.py -v` -> exit 0.
9. `git grep -n -E 'pull-requests\.md' HEAD -- AGENTS.md CLAUDE.md docs/agents/ .agents/skills/ .claude/ .codex/ scripts/ ':!docs/agents/history.md' | python3 -c 'import re,sys; p=re.compile(r"pull-requests\.md(?:(?!session-rules\.md)[^;])*?\brules?\s+(?:(?:[0-9, ]|and |to |-)*\b(?:1|2|4|11|12|13)\b)"); hits=[l.rstrip() for l in sys.stdin if p.search(l)]; print(f"stale_hits={len(hits)}"); print("\n".join(hits)) if hits else None; sys.exit(1 if hits else 0)'` -> exit 0, `stale_hits=0`.
10. `python3 -I scripts/pin-search.py --rev HEAD docs/agents/pull-requests.md` -> recorded output inspected.

## Plan-check questions

- **(a) Steps whose effort scales with a number unknown at planning time:** None. The PR changes a fixed 19 files, updates a fixed 15 startup-budget cells, and runs fixed unit and documentation test suites.
- **(b) Where the plan is stricter than its parent plan:** (1) Adds the `>= 15,000`-byte minimum reduction requirement on the 9 non-PR cells; (2) requires `AGENTS.md <= 14060` bytes (at least 25 bytes headroom under `14085`, per decision `7904021856` point 1); (3) includes `#893` decision `7668403439`'s two-sentence `omitClaudeMd` update in this PR because this PR is the next PR modifying `CLAUDE.md`; (4) adds HTML comment list breaks and the `ordered-list-numbering` check to `scripts/docs-rules.mjs` (authorized by decision `7904021856` point 2).
- **(c) Tests or checks depending on code, data, or behaviour neither on `main` nor in the PR:** None. Every check uses code and files already on `origin/main` or changed by this PR (including `remark` and `remark-gfm` already installed via `package.json` / `package-lock.json`).
- **(d) Routes depended on (read on `origin/main` at `1130d926bdd3f0bc57b7c0f3bf8ab631215fb537`):**
  1. `Docs skip gate` (`scope-gate`, `.github/workflows/dotnet-verification.yml:15-34`, `scripts/docs-skip-gate.py:136-166`): because the PR modifies `.agents/skills/*` and `scripts/*`, `is_allowlisted_doc` returns `False`, so `docs_only=false` and the full `.NET verification` suite runs. Accepted; no `.NET` code changes.
  2. `Check startup read budgets` and `Test the startup read budget script` (`.github/workflows/dotnet-verification.yml:332-335`, `scripts/startup-bytes.py:46-48,290-355`): `READ_PATH_RE` matches `docs/agents/session-rules.md`; `undeclared_reads` and `budget_findings` pass once R2 and R6 update the 5 skill files and all 15 cells and budgets in `docs/engineering/startup-budgets.md`.
  3. `Test the cold review reading wrapper` (`.github/workflows/dotnet-verification.yml:316-317`, `scripts/review-reading.py:322,654`, `scripts/tests/test_review_reading.py`): accepts with R5's update and new unit test.
  4. `docs-advisory` workflow (`.github/workflows/docs-advisory.yml:1-23`, `scripts/docs-rules.mjs:7`, `scripts/check-docs.mjs:1-20`): runs `npm run test:docs` and `npm run check:docs`; accepts with R7's updated 8-key `rulePointers` assertion, new `ordered-list-numbering` tests, `AGENTS.md <= 14060` bytes, resolved local links, and ASCII prose.
  5. `Build-file gate` (G4, `.github/workflows/dotnet-verification.yml:147-186`), `Mutation runtime qualification` (G3, `.github/workflows/dotnet-verification.yml:187-233`), `Check verifier tests against main` (G2, `.github/workflows/dotnet-verification.yml:262-265`), `Check Azure workflow triggers` (`.github/workflows/dotnet-verification.yml:281-293`), and `Codex review gate` (`.github/workflows/dotnet-verification.yml:423-441`): none of their target files are changed by this PR.
  6. `CODEOWNERS` / `main-protection` required reviewers (`.github/CODEOWNERS:5-19`): all 19 files fall under Hari-only paths (`/docs/`, `/.*/`, `/*.md`, `/scripts/`), so Hari's review and merge are required (judgement gate, noted for completeness).
- **(e) Inputs of each check added or changed:**
  1. `scripts/review-reading.py:654`: checks whether the touched file path is in the fixed constant tuple `("docs/agents/pull-requests.md", "docs/agents/session-rules.md")` and the touched heading equals the fixed constant `"Rules"`, emitting the fixed constant grep key `'"Before opening a pull request"'`. All expected values are fixed constants independent of the diff being judged.
  2. `scripts/docs-rules.mjs` (`ordered-list-numbering`): for each ordered `list` node with `node.start != null` and each `listItem` at zero-based `index`, reads the written marker integer (`/^(\d+)[.)]/` at `item.position.start.offset`) from the file being checked and compares it against the CommonMark rendered integer `node.start + index`. The rendered integer is fixed by the CommonMark ordered-list rule from the list's starting item and position, independent of the later item's marker, so a skipped item cannot select a rule that accepts itself.

## Sources

- `origin/main` commit `1130d926bdd3f0bc57b7c0f3bf8ab631215fb537` (merged PR #960, Cut 1 `agents-tighten`).
- Issue #826 body and comments: [7580792334](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7580792334), [7612631237](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7612631237), [7615491980](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7615491980), [7668410272](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7668410272), [7893906398](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7893906398), [7895595476](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7895595476), [7904021856](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7904021856).
- Issue #893 decision [7668403439](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/893#issuecomment-7668403439) (referencing `#893` comment `7668367698`).
- `scripts/startup-bytes.py` (`READ_PATH_RE`, `extraction_text`, `undeclared_reads`, `budget_findings`, `parse_manifest`).
- `scripts/review-reading.py:322,654` and `scripts/tests/test_review_reading.py:79`.
- `scripts/docs-rules.mjs:7,9-22,73-113`, `scripts/tests/docs-check.test.mjs:88-92`, and `scripts/check-docs.mjs:1-20`.
- `package.json` and `package-lock.json` (pinned `remark` and `remark-gfm` dependencies).
- `scripts/docs-skip-gate.py:136-166`.
- `scripts/codex-review-gate.py:58` and `scripts/record-cold-review.py:4`.
- `.github/workflows/dotnet-verification.yml:15-34,147-186,187-233,262-265,281-293,316-317,332-335,423-441`.
- `.github/workflows/docs-advisory.yml:1-23`.
- `.github/CODEOWNERS:5-19`.
- `docs/engineering/documentation-checks.md:7,9-18,53,64`.

## Reading list

```reading-list
base 1130d926bdd3f0bc57b7c0f3bf8ab631215fb537
change docs/agents/session-rules.md
change docs/agents/pull-requests.md
change AGENTS.md
change docs/agents/factory.md
change .agents/skills/plan-pr/SKILL.md
change .agents/skills/plan-check/SKILL.md
change .agents/skills/control-session/SKILL.md
change .agents/skills/implement-plan/SKILL.md
change .agents/skills/repo-review/SKILL.md
change CLAUDE.md
change docs/agents/history.md
change docs/agents/antigravity.md
change docs/agents/factory-edge-cases.md
change scripts/review-reading.py
change scripts/tests/test_review_reading.py
change docs/engineering/startup-budgets.md
change scripts/docs-rules.mjs
change scripts/tests/docs-check.test.mjs
change docs/engineering/documentation-checks.md
section docs/agents/pull-requests.md lines 1-16
section docs/agents/pull-requests.md lines 47-63
section AGENTS.md lines 15-18
section AGENTS.md lines 38-50
section AGENTS.md line 111
section docs/agents/factory.md lines 79-85
section .agents/skills/plan-pr/SKILL.md line 6
section .agents/skills/plan-pr/SKILL.md line 20
section .agents/skills/plan-check/SKILL.md line 6
section .agents/skills/plan-check/SKILL.md line 20
section .agents/skills/control-session/SKILL.md line 6
section .agents/skills/control-session/SKILL.md line 26
section .agents/skills/implement-plan/SKILL.md line 6
section .agents/skills/implement-plan/SKILL.md line 19
section .agents/skills/repo-review/SKILL.md line 25
section .agents/skills/repo-review/SKILL.md line 47
section CLAUDE.md lines 38-43
section docs/agents/history.md line 42
section docs/agents/antigravity.md line 23
section docs/agents/factory-edge-cases.md line 33
section scripts/review-reading.py line 322
section scripts/review-reading.py line 654
section scripts/tests/test_review_reading.py line 79
section docs/engineering/startup-budgets.md lines 1-6
section docs/engineering/startup-budgets.md line 46
section docs/engineering/documentation-checks.md line 7
section docs/engineering/documentation-checks.md lines 9-18
section docs/engineering/documentation-checks.md line 53
section docs/engineering/documentation-checks.md line 64
section scripts/docs-rules.mjs lines 5-22
section scripts/docs-rules.mjs lines 73-113
section scripts/tests/docs-check.test.mjs lines 88-92
section scripts/startup-bytes.py lines 46-48
section scripts/startup-bytes.py lines 168-227
section scripts/startup-bytes.py lines 290-355
section scripts/check-docs.mjs lines 1-20
section scripts/docs-skip-gate.py lines 136-166
section scripts/codex-review-gate.py lines 56-60
section scripts/record-cold-review.py lines 1-6
section scripts/pin-search.py lines 1-20
section docs/blueprint.md lines 1-5
section package.json lines 1-18
section package-lock.json lines 1-20
section .github/workflows/dotnet-verification.yml lines 15-34
section .github/workflows/dotnet-verification.yml lines 147-186
section .github/workflows/dotnet-verification.yml lines 187-233
section .github/workflows/dotnet-verification.yml lines 262-265
section .github/workflows/dotnet-verification.yml lines 281-293
section .github/workflows/dotnet-verification.yml lines 316-317
section .github/workflows/dotnet-verification.yml lines 332-335
section .github/workflows/dotnet-verification.yml lines 423-441
section .github/workflows/docs-advisory.yml lines 1-23
section .github/CODEOWNERS lines 5-19
```

## Open questions for Hari

None

## Stop rule

The implementer stops and hands off under `AGENTS.md` GOVERNANCE "Handoffs" when it needs to change a contract, a requirement, or the scope.
