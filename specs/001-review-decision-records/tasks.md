# Tasks: Read the decision records that bear on a change

**Input**: the documents in `specs/001-review-decision-records/`

**Tests**: written before the code they test (constitution, principle III). All tests go in `scripts/tests/test_review_reading.py`, which CI already runs.

**Format**: `[ID] [P?] [Story] Description`. `[P]` marks tasks that touch different files and wait for nothing.

## Phase 1: Setup

- [ ] T001 Create branch `claude/1018-decision-records` from `origin/main` in its own worktree. Compare `contracts/review-map.md` with that `main`: every file has a row, every path row covers a file, every record has a row, every `RecordRow.version` is current. For a record that changed since `c76c1bca`, read the change and check its links; for a new file, add a row. Record each difference in the pull request.

## Phase 2: Foundation (blocks all stories)

- [ ] T002 Copy the checked table to `docs/adr/review-map.md`. Fields: data-model.md `RecordRow.number`, `RecordRow.version`, `RecordRow.scopeWords`, `RecordRow.sentence`, `PathRow.path`, `PathRow.records`, `PathRow.reason`.
- [ ] T003 Add the fixture to `scripts/tests/test_review_reading.py`: the test repository's `main` gets `scripts/adr-reading.py` and a small valid table for its two records.

## Phase 3: User Story 1 - The review reads every record that bears on the change (P1)

**Independent test**: the script gives the same list for the same change twice, and the list holds the record that the change breaks.

- [ ] T004 [US1] Write failing tests for the minimum set (FR-002, FR-003, FR-005): a folder row, a row with `*` that does not cross `/`, two rows that both count, `none`, `none` with a more exact row, `all`, `?` with the scope word in the path, in the text before, in the text after, and absent; a record named in the file; a record named in a file whose rows all say `none`; a renamed file; a deleted file; a path with a space and a non-ASCII letter; `--staged` and `--reviewed` give the same list.
- [ ] T005 [US1] Write failing tests for the safety nets (FR-005, FR-006, FR-009): a file with no row lists every record; a record with no row, and one with another version, are always listed; a change that edits the table or a record is judged with the table and the records of `main`; exit codes 1, 2 and 3 with the text of `contracts/adr-reading.md`, one case for each rule in data-model.md.
- [ ] T006 [US1] Write `scripts/adr-reading.py` to `contracts/adr-reading.md` until T004 and T005 pass. It checks data-model.md `RecordRow.number`, `RecordRow.version`, `RecordRow.scopeWords`, `RecordRow.sentence`, `PathRow.path`, `PathRow.records` and `PathRow.reason`.
- [ ] T007 [US1] Write tests of the real table (SC-003, FR-004): it is valid; every `RecordRow.sentence` stands in its record at the version its row names, when that version is the current one; every record in use is listed for a sample path that holds a file it bears on; ADR-006 is listed for `src/Parchwell.Verifier/Program.cs` and ADR-015 for `scripts/verification/ValidateKafkaDocumentation.cs` (plan check 8063411659); the five omissions of FR-004 are listed for `charts/parchwell/templates/serviceaccounts.yaml`, `scenarios/F02/expected.yaml` and `.github/workflows/scenario.yml`. The samples are written by hand from the sentences, not read from the table. No test asks that every file or record has a row, or that a version is current: the script answers those cases with more reading (research.md R2), and a test would stop unrelated pull requests.
- [ ] T008 [US1] Write failing tests for `scripts/review-reading.py`: the section `== decision records ==` stands in its place and equals the script's own output; the script comes from `--main-rev`; a missing or failing script gives `read every record in docs/adr/` and a warning. Add the header to `EXPECTED_HEADERS`; change no other existing assertion.
- [ ] T009 [US1] Add the section to `scripts/review-reading.py` until T008 passes.
- [ ] T010 [US1] Apply `contracts/rule-texts.md` items 1 to 4 to `.agents/skills/repo-review/SKILL.md` (FR-001, FR-007, FR-010) and the text for rule 3 to `docs/agents/pull-requests.md` (FR-011). Search `AGENTS.md`, `CLAUDE.md`, `docs/agents/`, `docs/engineering/`, `.agents/skills/`, `.claude/` and `.codex/` for another statement of which records to read.

## Phase 4: User Story 2 - The report shows what was read (P2)

**Independent test**: a report of the comparison lists each record with a reason, or says that none applied.

- [ ] T011 [US2] Apply `contracts/rule-texts.md` item 5 to `.agents/skills/repo-review/SKILL.md` (FR-008).

## Phase 5: User Story 3 - The review does not read records that do not matter (P3) - and the checks

**Independent test**: the bytes of records opened are recorded for each review under both rules.

- [ ] T012 Commit, run `scripts/startup-bytes.py measure --rev HEAD`, and set the changed cells in `docs/engineering/startup-budgets.md` to the measured values. Run the tests that read that file.
- [ ] T013 Run `quickstart.md` steps 1 to 6. Break the script on purpose, once for each safety net in T005, and see a test fail each time (constitution, principle IV).
- [ ] T014 Write the ten patches of research.md R7 and an answer key with the broken sentence of each. Save both outside the repository with their sha256, before the first review. Run each patch through the new script: the author's command of rule 3 and the reviewer's section of `scripts/review-reading.py` give the same list (SC-001), and it holds the record.
- [ ] T015 [US3] Review each patch once under each rule in scratch clones, as research.md R7 states. Repeat a pair once when the new rule misses what the current rule reports (SC-002). Record for each review the records listed (SC-004) and the bytes of records opened (SC-005), by the method of research.md R7.
- [ ] T016 Compare the two rules as research.md R7 states. If a miss repeats, stop and give Hari the result.
- [ ] T017 Check that the change removes no review and changes no budget, no severity and no text about plans (FR-012). Run the cold review of docs/agents/pull-requests.md rule 8, and fix its findings. When a fix changes the table, the script or the rule texts, run all ten patches through the script again, and repeat T015 for each patch whose list lost a record, and for all ten when a rule text changed. Then open the pull request with the result.

## Order

T001, T002, T003, then T004 to T006, T007, T008 and T009, T010, T011, T012, T013. T014 to T016 come before T017. No tasks run in parallel: most touch the same test file.
