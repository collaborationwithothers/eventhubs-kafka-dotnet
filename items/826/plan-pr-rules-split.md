# pr-rules-split contract-grade plan

Split `docs/agents/pull-requests.md` (21,937 UTF-8 bytes on `origin/main` at `1130d926bdd3f0bc57b7c0f3bf8ab631215fb537`) by moving rules 1, 2, 4, and 11 to 13 (3,417 bytes of rule text) verbatim into a new file `docs/agents/session-rules.md`, while keeping pull-request rules 3 and 5 to 10 and `## Verification gates` in `docs/agents/pull-requests.md`. Update startup skill read sentences, documentation pointers, `scripts/review-reading.py` (with its unit test), and `docs/engineering/startup-budgets.md` so all 9 non-PR cells (`planning`, `plan-check`, and `control-session` across all 3 tools) drop by at least 15,000 bytes each and all 15 startup budgets match `scripts/startup-bytes.py measure --rev HEAD`. Because `CLAUDE.md` is updated to cite both files, also apply the two-sentence `omitClaudeMd` wording update adopted by `#893` decision `7668403439` in `CLAUDE.md` and `docs/agents/history.md`.

## Goal and authority

- **PR name:** `pr-rules-split`
- **Issue:** #826 (`https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826`)
- **Base commit:** `1130d926bdd3f0bc57b7c0f3bf8ab631215fb537` (`origin/main`)
- **Plan branch:** `antigravity/826-plan`
- **Goal:** Deliver Cut 2 of the unpaused #826 sequence by moving the six rules read by non-PR roles (rules 1, 2, 4, 11, 12, and 13) verbatim into `docs/agents/session-rules.md`, keeping rules 3 and 5 to 10 and `## Verification gates` in `docs/agents/pull-requests.md`, updating active citations and `scripts/review-reading.py`, applying `#893` decision `7668403439` to `CLAUDE.md` and `docs/agents/history.md`, and ratcheting all 15 cells of `docs/engineering/startup-budgets.md` to the new measured values.

### Authority chain (in creation order)

1. Issue #826 body: establishes the proposal baseline and the goal of lowering startup reads across roles.
2. [#826 decision 7580792334](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7580792334) (2026-12-10): sets UTF-8 bytes per role and tool as the target, whole-file counting (point 2), a failing CI budget ratchet in both directions with raises made in the same PR on a Hari-only path (point 5), repeating the tool loading probe when the documentation map's layout changes (point 8), and one PR per cut (point 9).
3. [#826 decision 7612631237](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7612631237) (2026-12-11): adopts the per-role split method and requires updating every link, anchor, and test found with `scripts/pin-search.py` in the same PR (point 2), and sets the `AGENTS.md` ceiling rule (point 3).
4. [#826 decision 7615491980](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7615491980) (2026-12-11): paused #826 until #873 telemetry landed (lifted by decision `7893906398`).
5. [#893 decision 7668403439](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/893#issuecomment-7668403439) (2026-12-13, linked on #826 by pointer [7668410272](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7668410272) and adopted for the next `CLAUDE.md` PR by decision `7893906398` point 2.3): requires the next PR that changes `CLAUDE.md` to update the two "not verified" `omitClaudeMd` sentences in `CLAUDE.md:43` and `docs/agents/history.md:42`.
6. [#826 decision 7893906398](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7893906398) (2026-12-20): unpaused #826 and set cut order 1 to 4, with Cut 2 splitting `docs/agents/pull-requests.md` so non-PR roles (`planning`, `plan-check`, `control-session`) stop loading PR-opening and verification-gate rules; one PR per cut (point 4).
7. [#826 approval 7895595476](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7895595476) (2026-12-20) and merged PR #960 (`1130d926bdd3f0bc57b7c0f3bf8ab631215fb537`, 2026-12-21): completed Cut 1 (`agents-tighten`), making Cut 2 (`pr-rules-split`) the earliest eligible unmerged pull request in the sequence.

Note on decision `7893906398` point 2.3: that point mentions the `omitClaudeMd` wording update with Cut 3 (`CLAUDE.md` slim), while `#893` decision `7668403439` point 1 explicitly requires the update in "the next pull request that changes `CLAUDE.md`". Because Cut 2 updates `CLAUDE.md:38` to cite `docs/agents/session-rules.md`, this PR is the next PR changing `CLAUDE.md` and includes those two sentences here rather than leaving them stale until Cut 3.

## Scope

### Files allowed to change (16 files)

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

### Paths that must not change

Every path outside the 16 files listed above, including `.github/workflows/`, `scripts/docs-rules.mjs`, `scripts/startup-bytes.py`, `scripts/codex-review-gate.py`, `scripts/record-cold-review.py`, `docs/engineering/documentation-checks.md`, `src/`, `tests/`, `infra/`, `scenarios/`, `results/`, `docs/blueprint.md`, `docs/adr/`, and historical `items/` files.

### Size estimate

Estimate, 2026-12-21, basis: 16 files (1 new, 15 modified) and roughly 180 to 260 changed lines across creating `docs/agents/session-rules.md` with 6 verbatim rule lines and a short intro, removing those 6 lines from `docs/agents/pull-requests.md`, updating pointer sentences in 10 governance and skill files, updating 2 lines plus 1 unit test in `scripts/review-reading.py` and `scripts/tests/test_review_reading.py`, and updating `reads` entries and 15 `budget` integers in `docs/engineering/startup-budgets.md`. Size is reported, not enforced.

## External contracts

- **`docs/agents/session-rules.md`:**
  - Level-1 heading: `# Session and verification rules`
  - Level-2 heading: `## Rules`
  - Contains verbatim rules `1.`, `2.`, `4.`, `11.`, `12.`, and `13.` of `AGENTS.md` "Before opening a pull request" (moved from `docs/agents/pull-requests.md` lines 13, 14, 16, 47, 48, and 49 on `origin/main`, original numbers preserved with no renumbering).
  - Intro states that this file holds rules 1, 2, 4, and 11 to 13 of `AGENTS.md` "Before opening a pull request", that rules 3 and 5 to 10 and verification-gate order live in `[pull-requests.md](pull-requests.md)`, that bare rule numbers remain those of `AGENTS.md` "Before opening a pull request", that section names with no file name sections of `AGENTS.md`, and that both files count as part of `AGENTS.md` where `AGENTS.md` says "this file" wins a conflict.
- **`docs/agents/pull-requests.md`:**
  - Preserves `# Before opening a pull request`, `## Rules` (keeping lines 9 and 11 and verbatim rules `3.`, `5.`, `6.`, `7.`, `8.`, `9.`, and `10.`), and `## Verification gates` (lines 51 to 63 verbatim).
  - Intro cites `[session-rules.md](session-rules.md)` for rules 1, 2, 4, and 11 to 13, preserves bare-rule-number semantics (rules 1 to 13 across the two files), and keeps the rule that both files count as part of `AGENTS.md`.
  - Preserves the external rule references in `scripts/codex-review-gate.py:58` (`docs/agents/pull-requests.md "Rules" rule 10`) and `scripts/record-cold-review.py:4` (`docs/agents/pull-requests.md rule 8`).
- **`AGENTS.md`:**
  - Preserves all 17 existing headings verbatim.
  - UTF-8 byte length MUST remain `<= 14085` bytes (`agentsMaxBytes` in `scripts/docs-rules.mjs:7`).
- **Skill read sentences (parsed by `scripts/startup-bytes.py` `READ_PATH_RE` at lines 46-48 and `extraction_text` at lines 290-315):**
  - `.agents/skills/plan-pr/SKILL.md:6` names `docs/agents/session-rules.md` and MUST NOT name `docs/agents/pull-requests.md`.
  - `.agents/skills/plan-check/SKILL.md:6` names `docs/agents/session-rules.md` and MUST NOT name `docs/agents/pull-requests.md`.
  - `.agents/skills/control-session/SKILL.md:6` names `docs/agents/session-rules.md` and MUST NOT name `docs/agents/pull-requests.md`.
  - `.agents/skills/implement-plan/SKILL.md:6` names both `docs/agents/session-rules.md` and `docs/agents/pull-requests.md`.
  - `.agents/skills/repo-review/SKILL.md:25` (`| anything |` row) names both `docs/agents/session-rules.md` and `docs/agents/pull-requests.md`.
- **`scripts/review-reading.py`:**
  - Line 322 `anything` row note names `AGENTS.md`, `docs/agents/session-rules.md`, and `docs/agents/pull-requests.md`.
  - Line 654 adds the `'"Before opening a pull request"'` grep key when `path in ("docs/agents/pull-requests.md", "docs/agents/session-rules.md") and cut == "Rules"`.
- **`docs/engineering/startup-budgets.md`:**
  - Preserves the version-1 JSON schema (`version`, `roles`, `tools`, `skills`, `cells`) enforced by `scripts/startup-bytes.py:168-227`.
  - All 9 non-PR cells (`planning`, `plan-check`, `control-session` across `claude-code`, `codex`, `antigravity`) replace `docs/agents/pull-requests.md` with `docs/agents/session-rules.md`.
  - All 6 PR and review cells (`implementation`, `cold-review` across `claude-code`, `codex`, `antigravity`) keep `docs/agents/pull-requests.md` and add `docs/agents/session-rules.md`.
  - Each `docs/agents/session-rules.md` entry sets `"loading": "verified"` for `claude-code` (whole-file `Read` tool under 2,000 lines and 25,000 tokens, matching the existing `claude-code` `basis` wording in `docs/engineering/startup-budgets.md:46`) and `"loading": "assumption"` for `codex` and `antigravity` (until the probe in `#826` decision `7580792334` point 8 repeats).
  - All 15 `budget` integers equal `python3 -I scripts/startup-bytes.py measure --rev HEAD`.

## Requirements

- **R1 (`docs/agents/session-rules.md` creation and `docs/agents/pull-requests.md` split):**
  - WHEN the split is performed, THEN:
    1. Rules `1.`, `2.`, `4.`, `11.`, `12.`, and `13.` move verbatim from `docs/agents/pull-requests.md` lines 13, 14, 16, 47, 48, and 49 (`3,417` UTF-8 bytes total, measured by script on `origin/main`) into `docs/agents/session-rules.md` under `## Rules`, keeping their original numbers unchanged.
    2. Lines 9 and 11, rules `3.`, `5.`, `6.`, `7.`, `8.`, `9.`, and `10.`, and `## Verification gates` (lines 51 to 63) stay verbatim in `docs/agents/pull-requests.md`.
    3. Both file intros cross-link each other and preserve bare-rule-number semantics and "counts as part of `AGENTS.md`" wording.
  - **Failure path:** If any rule line would be altered, dropped, or renumbered, stop and hand off under the stop rule.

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

- **R3 (`AGENTS.md` and `docs/agents/` pointer updates):**
  - WHEN documentation pointers are updated, THEN:
    1. `AGENTS.md:15` (`plan-pr`, `plan-check`) and `AGENTS.md:17` (`control-session`) replace `[pull-requests.md](docs/agents/pull-requests.md#rules) ...` with `[session-rules.md](docs/agents/session-rules.md)`.
    2. `AGENTS.md:16` (`implement-plan`) and `AGENTS.md:18` (`repo-review`) cite both `[session-rules.md](docs/agents/session-rules.md)` and `[pull-requests.md](docs/agents/pull-requests.md)`.
    3. `AGENTS.md:111` states that all roles read `[session-rules.md](docs/agents/session-rules.md)` (rules 1, 2, 4, 11-13) and PR work or cold review also reads `[pull-requests.md](docs/agents/pull-requests.md)` (rules 3, 5-10, verification gates), and that both count as part of `AGENTS.md`.
    4. `AGENTS.md` preserves all 17 existing headings verbatim and measures `<= 14085` UTF-8 bytes. (Draft wording checked on `origin/main` measures `14,083` bytes, 2 bytes under the ceiling.)
    5. `docs/agents/factory.md:81-82` replace `[pull-requests.md "Rules"](pull-requests.md#rules) (rules 1, 2, 4, and 11 to 13)` with `[session-rules.md](session-rules.md)`; `docs/agents/factory.md:83` cites both `[session-rules.md](session-rules.md)` and `[pull-requests.md](pull-requests.md)`.
    6. `docs/agents/antigravity.md:23` cites both `[docs/agents/session-rules.md](session-rules.md)` and `[docs/agents/pull-requests.md](pull-requests.md)` for rules 1 to 13.
    7. `docs/agents/factory-edge-cases.md:33` updates `docs/agents/pull-requests.md rule 4` to `docs/agents/session-rules.md rule 4`.
  - **Failure path:** If `AGENTS.md` exceeds `14085` UTF-8 bytes without weakening a rule, stop and hand off rather than editing `scripts/docs-rules.mjs`.

- **R4 (`CLAUDE.md` pointer update and `#893` decision `7668403439` `omitClaudeMd` wording):**
  - WHEN `CLAUDE.md` and `docs/agents/history.md` are updated, THEN:
    1. `CLAUDE.md:38` cites both `[docs/agents/session-rules.md](docs/agents/session-rules.md)` and `[docs/agents/pull-requests.md](docs/agents/pull-requests.md)` for rules 1 to 13.
    2. `CLAUDE.md:43` replaces the parenthetical `(not yet verified in this repository)` on `omitClaudeMd: true` with wording stating that `omitClaudeMd` took effect for `plan-checker` in the Claude desktop Code tab on 2026-12-13 (`#893` comment `7668367698`), without claiming the same for `repo-reviewer`, whose runs have not been captured.
    3. `docs/agents/history.md:42` replaces `whether it takes effect in this repository's sessions is not verified` with wording stating that `omitClaudeMd` took effect for `plan-checker` in the Claude desktop Code tab on 2026-12-13 (`#893` comment `7668367698`), without claiming the same for `repo-reviewer`, whose runs have not been captured.
  - **Failure path:** If wording claims `omitClaudeMd` is verified for `repo-reviewer`, fix it before proceeding.

- **R5 (`scripts/review-reading.py` and unit test):**
  - WHEN `scripts/review-reading.py` is updated, THEN:
    1. Line 322 changes the `anything` row detail note to `"AGENTS.md, docs/agents/session-rules.md, and docs/agents/pull-requests.md are in cold-review startup reads"`.
    2. Line 654 changes `if path == "docs/agents/pull-requests.md" and cut == "Rules":` to `if path in ("docs/agents/pull-requests.md", "docs/agents/session-rules.md") and cut == "Rules":`.
    3. `scripts/tests/test_review_reading.py` adds a unit test confirming that: (a) a touched line under `docs/agents/session-rules.md` `## Rules` emits the `'"Before opening a pull request"'` grep key, and (b) a touched line under a different `##` heading of `docs/agents/session-rules.md` does not emit that key.
  - **Failure path:** If any existing test fails because of the line 322 or line 654 change, follow the standing fixture rule under Invariants.

- **R6 (`docs/engineering/startup-budgets.md` manifest and ratchet):**
  - WHEN `docs/engineering/startup-budgets.md` is updated, THEN:
    1. The 9 non-PR cells replace `docs/agents/pull-requests.md` with `docs/agents/session-rules.md`, and the 6 PR and review cells keep `docs/agents/pull-requests.md` and add `docs/agents/session-rules.md`, with `loading` and `basis` set per External contracts.
    2. All 15 `budget` integers are set to the exact values reported by `python3 -I scripts/startup-bytes.py measure --rev HEAD`.
    3. Compared against the baseline on `origin/main` (`1130d926bdd3f0bc57b7c0f3bf8ab631215fb537`), every one of the 9 non-PR cells MUST decrease by at least `15,000` bytes (basis: `pull-requests.md` is `21,937` bytes and `3,417` bytes of rule text move to `session-rules.md`, so with a ~600-850 byte intro the expected non-PR drop is roughly `17,670` to `17,920` bytes per cell, an estimate as of 2026-12-21).
    4. The PR description records the full 15-cell before-and-after byte table, explicitly listing the small expected increase on the 6 PR and review cells (from the `session-rules.md` header/intro and dual-file citations) alongside the reductions on the 9 non-PR cells.
  - **Failure path:** If any non-PR cell decreases by fewer than `15,000` bytes or `python3 -I scripts/startup-bytes.py check --rev HEAD` exits nonzero, stop and hand off under the stop rule.

## Invariants and safety rules

- Every file in scope (all 16 files) is a Hari-only protected path under `.github/CODEOWNERS:5-19` (`/docs/`, `/.*/`, `/*.md`, `/scripts/`); Hari merges the PR.
- No binding rule is deleted or weakened, and original rule numbers 1 to 13 are preserved unchanged.
- No workflow files, Azure configuration, `scenarios/`, `results/`, `expected.yaml`, `src/`, or `tests/` files change.
- ASCII punctuation only; no em or en dashes.
- **Standing fixture rule (Plan rule 2):** When an existing test's fixture is rejected or changed by the widened path check in `scripts/review-reading.py:654`, the implementer does exactly one of: (a) changes the fixture so it passes the new check while keeping every assertion and the boundary the test exercises; (b) where invalid input or exact output is the test's purpose, keeps the input and updates the expected values to exactly what the plan's check produces. The rule never permits removing a case, loosening an assertion, or changing a check. Each change is listed in the PR implementation notes with the check that forces it.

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
| R2, R6 | `python3 -I scripts/startup-bytes.py check --rev HEAD` | Exit 0; stdout ends with `startup-bytes: PASS 15 cells` (0 `undeclared-read`, 0 `over-budget`, 0 `under-budget`). |
| R6 | `python3 -I scripts/startup-bytes.py measure --rev HEAD` + delta check vs `1130d926bdd3f0bc57b7c0f3bf8ab631215fb537` | Exit 0; every one of the 9 non-PR cells has `baseline - measured >= 15000`. |
| R6 | `python3 -I -m unittest discover -s scripts/tests -p test_startup_bytes.py -v` | Exit 0; all existing tests pass. |
| R5 | `python3 -I -m unittest discover -s scripts/tests -p test_review_reading.py -v` | Exit 0; all existing tests pass, plus the new test asserting `'"Before opening a pull request"'` grep key is emitted when a line under `docs/agents/session-rules.md` `## Rules` is touched and not emitted when another `##` heading in `docs/agents/session-rules.md` is touched. |
| R3, R4 | `npm run test:docs` and `npm run check:docs` | Both exit 0; `AGENTS.md` passes `agentsMaxBytes = 14085` (no `agents-size` warning); 0 new warnings (broken links, undefined IDs, or non-ASCII punctuation) in any changed file. |
| R2, R3, R4 | `python3 -I scripts/pin-search.py --rev HEAD docs/agents/pull-requests.md` | Manual check of non-historical hits confirming no active file points a non-PR role or moved rule (1, 2, 4, 11, 12, 13) to `docs/agents/pull-requests.md` without also citing `docs/agents/session-rules.md`. |

Note on `scripts/docs-rules.mjs` and `scripts/check-docs.mjs`: `docs/agents/session-rules.md` is tracked once staged before running `npm run check:docs`, matching `docs/engineering/documentation-checks.md:7`.

## Deployment assumptions

None. All checks run offline against git objects and the local working tree.

## Deferred work

- **Tool loading probe repeat for `docs/agents/session-rules.md` (Codex and Antigravity):**
  - Evidence: `docs/engineering/documentation-checks.md:64` and `#826` decision `7580792334` point 8 require repeating the tool loading probe when the documentation map's layout changes. Because `docs/agents/session-rules.md` is new and was not part of the 2026-12-10 probe, its `loading` value in `docs/engineering/startup-budgets.md` is marked `"assumption"` for Codex and Antigravity.
  - On verdict path: No (governance startup efficiency work; does not affect scenario verdicts).
  - Why deferral is permitted: `docs/engineering/documentation-checks.md:53` and `docs/engineering/documentation-checks.md:64` explicitly allow `"loading": "assumption"` until the probe repeats. Cuts 3 (`CLAUDE.md`) and 4 (`docs/agents/factory.md`) will change the documentation map further, so running one probe after the Cut 1 to 4 sequence avoids duplicate billed Codex sessions and manual Antigravity probes.
  - Responsible session and execution stage: Dedicated probe session after Cut 4 of #826 merges (or earlier if Hari directs), updating only `loading` and `basis` in `docs/engineering/startup-budgets.md`.
  - Gate blocked: None.

## Acceptance commands

1. Verbatim line comparison script (R1) -> exit 0.
2. `python3 -I scripts/startup-bytes.py check --rev HEAD` -> exit 0, `startup-bytes: PASS 15 cells`.
3. `python3 -I scripts/startup-bytes.py measure --rev HEAD` -> exit 0; verify all 9 non-PR cells drop by `>= 15,000` bytes from `1130d926bdd3f0bc57b7c0f3bf8ab631215fb537`.
4. `python3 -I -m unittest discover -s scripts/tests -p test_startup_bytes.py -v` -> exit 0.
5. `python3 -I -m unittest discover -s scripts/tests -p test_review_reading.py -v` -> exit 0.
6. `npm run test:docs && npm run check:docs` -> exit 0, 0 new warnings in changed files.
7. `python3 -I scripts/pin-search.py --rev HEAD docs/agents/pull-requests.md` -> inspected with no unupdated active reference to a moved rule or non-PR role.

## Plan-check questions

- **(a) Steps whose effort scales with a number unknown at planning time:** None. The PR changes a fixed 16 files, updates a fixed 15 startup-budget cells, and runs fixed unit and documentation test suites.
- **(b) Where the plan is stricter than its parent plan:** (1) Adds the `>= 15,000`-byte minimum reduction requirement on the 9 non-PR cells (based on measured `21,937`-byte `pull-requests.md` minus `3,417` moved rule bytes and ~600-850 bytes of intro); (2) keeps `AGENTS.md <= 14085` bytes so `scripts/docs-rules.mjs` stays unchanged; (3) includes `#893` decision `7668403439`'s two-sentence `omitClaudeMd` update in this PR because this PR is the next PR modifying `CLAUDE.md` (earlier than Cut 3 in decision `7893906398` point 2.3).
- **(c) Tests or checks depending on code, data, or behaviour neither on `main` nor in the PR:** None. Every check uses code and files already on `origin/main` or changed by this PR.
- **(d) Routes depended on (read on `origin/main` at `1130d926bdd3f0bc57b7c0f3bf8ab631215fb537`):**
  1. `Docs skip gate` (`scope-gate`, `.github/workflows/dotnet-verification.yml:15-34`, `scripts/docs-skip-gate.py:136-166`): because the PR modifies `.agents/skills/*` and `scripts/*`, `is_allowlisted_doc` returns `False`, so `docs_only=false` and the full `.NET verification` suite runs. Accepted; no `.NET` code changes.
  2. `Check startup read budgets` and `Test the startup read budget script` (`.github/workflows/dotnet-verification.yml:332-335`, `scripts/startup-bytes.py:46-48,290-355`): `READ_PATH_RE` matches `docs/agents/session-rules.md`; `undeclared_reads` and `budget_findings` pass once R2 and R6 update the 5 skill files and all 15 cells and budgets in `docs/engineering/startup-budgets.md`.
  3. `Test the cold review reading wrapper` (`.github/workflows/dotnet-verification.yml:316-317`, `scripts/review-reading.py:322,654`, `scripts/tests/test_review_reading.py`): accepts with R5's update and new unit test.
  4. `docs-advisory` workflow (`.github/workflows/docs-advisory.yml:1-23`, `scripts/docs-rules.mjs:7`, `scripts/check-docs.mjs:1-20`): runs `npm run test:docs` and `npm run check:docs`; accepts when `AGENTS.md <= 14085` bytes, all local Markdown links resolve, and all prose uses ASCII punctuation.
  5. `Build-file gate` (G4, `.github/workflows/dotnet-verification.yml:147-186`), `Mutation runtime qualification` (G3, `.github/workflows/dotnet-verification.yml:187-233`), `Check verifier tests against main` (G2, `.github/workflows/dotnet-verification.yml:262-265`), `Check Azure workflow triggers` (`.github/workflows/dotnet-verification.yml:281-293`), and `Codex review gate` (`.github/workflows/dotnet-verification.yml:423-441`): none of their target files are changed by this PR.
  6. `CODEOWNERS` / `main-protection` required reviewers (`.github/CODEOWNERS:5-19`): all 16 files fall under Hari-only paths (`/docs/`, `/.*/`, `/*.md`, `/scripts/`), so Hari's review and merge are required (judgement gate, noted for completeness).
- **(e) Inputs of each check added or changed:** One check is widened: `scripts/review-reading.py:654` checks whether the touched file path is in the fixed constant tuple `("docs/agents/pull-requests.md", "docs/agents/session-rules.md")` and the touched heading equals the fixed constant `"Rules"`, emitting the fixed constant grep key `'"Before opening a pull request"'`. Both the path allowlist, heading name, and emitted key are fixed constants independent of the diff being judged; no expected value or rule selection is read from the judged data.

## Sources

- `origin/main` commit `1130d926bdd3f0bc57b7c0f3bf8ab631215fb537` (merged PR #960, Cut 1 `agents-tighten`).
- Issue #826 body and comments: [7580792334](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7580792334), [7612631237](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7612631237), [7615491980](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7615491980), [7668410272](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7668410272), [7893906398](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7893906398), [7895595476](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7895595476).
- Issue #893 decision [7668403439](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/893#issuecomment-7668403439) (referencing `#893` comment `7668367698`).
- `scripts/startup-bytes.py` (`READ_PATH_RE`, `extraction_text`, `undeclared_reads`, `budget_findings`, `parse_manifest`).
- `scripts/review-reading.py:322,654` and `scripts/tests/test_review_reading.py:79`.
- `scripts/docs-rules.mjs:7` and `scripts/check-docs.mjs:1-20`.
- `scripts/docs-skip-gate.py:136-166`.
- `scripts/codex-review-gate.py:58` and `scripts/record-cold-review.py:4`.
- `.github/workflows/dotnet-verification.yml:15-34,147-186,187-233,262-265,281-293,316-317,332-335,423-441`.
- `.github/workflows/docs-advisory.yml:1-23`.
- `.github/CODEOWNERS:5-19`.
- `docs/engineering/documentation-checks.md:7,53,64`.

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
section docs/agents/pull-requests.md lines 1-16
section docs/agents/pull-requests.md lines 47-63
section AGENTS.md lines 15-18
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
section docs/engineering/documentation-checks.md line 53
section docs/engineering/documentation-checks.md line 64
section scripts/startup-bytes.py lines 46-48
section scripts/startup-bytes.py lines 168-227
section scripts/startup-bytes.py lines 290-355
section scripts/docs-rules.mjs lines 5-8
section scripts/check-docs.mjs lines 1-20
section scripts/docs-skip-gate.py lines 136-166
section scripts/codex-review-gate.py lines 56-60
section scripts/record-cold-review.py lines 1-6
section scripts/pin-search.py lines 1-20
section docs/blueprint.md lines 1-5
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
