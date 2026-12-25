# Tasks: Protect all tests from weakening

**Input**: Design documents from `/specs/001-protect-all-tests/`

**Prerequisites**: plan.md and spec.md, both approved by Hari at the same commit before T001, research.md, data-model.md, contracts/check-tests.md, quickstart.md

**Tests**: Included. The spec's success criteria ask for one example of each kind of weakening. For each new rule, write its test first and see it fail. Tests of reused rules and of what must pass can pass at once.

**Organization**: Tasks are grouped by user story. The change is built on its own branch and merged as one pull request.

## Phase 1: Setup

- [ ] T001 Create the implementation branch `claude/841-wider-test-gate` from `origin/main`, without any Spec Kit file. Read these design documents from the trial branch
- [ ] T002 Run the gate tests that exist today (`scripts/tests/test_check_verifier_tests.py`, `scripts/tests/test_gate_route.py`, `infra/scripts/phase/tests/test_workflow.py`) and record that they pass before any edit

---

## Phase 2: Foundational (blocks all user stories)

- [ ] T003 Create `scripts/check-tests.py` with the arguments, exit statuses and output of contracts/check-tests.md, holding each code's rule in a `RULE_POINTERS` table as the other gate scripts do. Load `scripts/check-verifier-tests.py` from the script's own resolved folder and use its git access. Do not edit that file
- [ ] T004 Implement the path classes of data-model.md "Path classes" in `scripts/check-tests.py`, citing `Changed file.path` and `Path class.kind` as defined there, and deciding by path only, so that a new folder under `tests/` is a test project with no list to update
- [ ] T005 Create `scripts/tests/test_check_tests.py` with a helper that builds a temporary git repository holding a base and a head commit. The tests must run on Linux and macOS

**Checkpoint**: the script runs on two commits and reports `check-tests: 0 findings` for an unchanged tree

---

## Phase 3: User Story 1 - A weakened test outside the verifier reaches Hari (Priority: P1)

**Goal**: Each kind of weakening is found, and the pull request waits for Hari.

**Independent Test**: A commit that removes one assertion from a load generator test gives a finding and exit status 1.

### Tests for User Story 1

- [ ] T006 [US1] In `scripts/tests/test_check_tests.py`, add one test for each reused code and each of its triggers in contracts/check-tests.md "Codes" in a C# file (including an added directive, an added assembly attribute, and a skip removed from one test while another existing test, a new test or a helper gains one), one each for a deleted test, a removed assertion, a changed assertion, an added skip, a skip moved between two tests, a changed class line, changed module-level code and a lost `test` name in a Python file, and SC-001's examples in each of the five existing test projects
- [ ] T007 [US1] In `scripts/tests/test_check_tests.py`, add tests for checking helpers: a removed call, a changed argument to a helper that returns nothing, a changed argument to a helper that returns a value (passes), and a helper that reaches an assertion only through another helper, two members with the same name, and a helper with assertions that is moved to another file
- [ ] T008 [US1] In `scripts/tests/test_check_tests.py`, add tests for case sources: a removed entry, a changed entry, an added entry (passes), a changed member without a collection initialiser, a changed `ClassData` class, an inherited source, one named through `MemberType`, one named as text, and a pull request that changes only the file holding the source
- [ ] T009 [US1] In `scripts/tests/test_check_tests.py`, add tests for a test method, and for a test class, that gains `abstract` or loses `public`
- [ ] T010 [US1] In `scripts/tests/test_check_tests.py`, add tests for `tests/fixtures/`, `tests/verification-fixtures/` and `tests/terraform/` (changed, deleted, and added, which passes), for a loose file, for an added symbolic link in shared data, and for an unknown kind of file added, changed and deleted
- [ ] T011 [US1] In `scripts/tests/test_check_tests.py`, add tests for the edge cases of spec.md: a renamed test, a moved test, a new test project whose tests are protected by the next change, a removed test project, an unreadable C# file, an unreadable Python file, a new file and a new test in an existing file that each bring a skip, a conditional directive, an assembly attribute or a hiding name, and the three errors `usage`, `missing-base` and `git-failed` (exit status 2)

### Implementation for User Story 1

- [ ] T012 [US1] In `scripts/check-tests.py`, run the reused C# and Python rules on the changed files of test projects, compare skips by test and helper, and drop `changed-test-body`, `changed-test-attribute` and `changed-test-dependency`
- [ ] T013 [US1] In `scripts/check-tests.py`, implement contracts/check-tests.md "Checking helpers" with the definition in data-model.md
- [ ] T014 [US1] In `scripts/check-tests.py`, implement contracts/check-tests.md "Case sources"
- [ ] T015 [US1] In `scripts/check-tests.py`, report `changed-test-discovery` when an existing test method gains `abstract` or loses `public`
- [ ] T016 [US1] In `scripts/check-tests.py`, report `changed-test-data`, `changed-terraform-test` and `unchecked-file` by path class and file kind
- [ ] T017 [US1] Add `G5` to the gate list, usage text and messages of `scripts/gate-route.py`, and change nothing else there
- [ ] T018 [US1] Update `scripts/tests/test_gate_route.py`: `G5` in the literal messages, the script and code lists, `GATE_TEST_FILES` and `REQUIRED_GATES`; a mutant without the G5 step; a test that a failing G5 passes only with Hari's approval of the head commit; a test that one such approval clears G2 and G5 together; and a test that an approval of an older commit clears neither. Write these tests before T017
- [ ] T019 [US1] In `.github/workflows/dotnet-verification.yml`, add the G5 gate step directly after "Check verifier tests against main" and the step that runs `scripts/tests/test_check_tests.py` directly after "Test the verifier test gate". Change no trigger
- [ ] T020 [US1] Update the pinned hash of that workflow in `infra/scripts/phase/tests/test_workflow.py`, and run that test

**Checkpoint**: a weakened test fails the gate, and only Hari's approval clears it

---

## Phase 4: User Story 2 - Ordinary test work is not held up (Priority: P2)

**Goal**: Work that weakens nothing passes.

**Independent Test**: A commit that only adds tests gives 0 findings.

- [ ] T021 [US2] In `scripts/tests/test_check_tests.py`, add tests that pass: an added assertion and an added `InlineData` on an existing test, a new test in an existing file of each of the five test projects, a new test file, a new test project, a change outside `tests/`, a changed verifier test, a changed project file, a renamed variable that no assertion uses, a changed setup value, an added `#pragma`, a changed `Trait("Tier", ...)`, and a changed helper that keeps its assertions
- [ ] T022 [US2] In `scripts/tests/test_check_tests.py`, add a test that a renamed variable used in an assertion is a finding, which is the exception Hari approved with the plan
- [ ] T023 [US2] Correct `scripts/check-tests.py` where a test of T021 fails

---

## Phase 5: User Story 3 - The author learns what to fix (Priority: P3)

**Goal**: The output says what was weakened, where, how, and what to do.

**Independent Test**: Two weakened tests give two named findings and a fix for each kind.

- [ ] T024 [US3] In `scripts/tests/test_check_tests.py`, add a test that compares the whole output for two weakened tests of different kinds with contracts/check-tests.md "Output", and a test that every code has a rule and a fix text
- [ ] T025 [US3] In `scripts/check-tests.py`, write a fix text for every code, and correct the output where T024 fails

---

## Phase 6: Polish and proof

- [ ] T026 [P] In `docs/agents/factory-merge-autonomy.md`, add the G5 row, name G5 in "Gate routing", and state what the gate does not catch (contracts/check-tests.md "Not caught")
- [ ] T027 [P] In `docs/agents/factory-implementation.md` line 15, correct the statement that only `tests/Parchwell.Verifier*/` is protected
- [ ] T028 [P] In `docs/engineering/dotnet-verification.md`, describe the G5 step, also for docs-only runs
- [ ] T029 Update the byte budgets in `docs/engineering/startup-budgets.md` for the changed startup read, and run `python3 -I scripts/startup-bytes.py check --rev HEAD`
- [ ] T030 Run steps 1 to 4 of quickstart.md, including the unedited verifier gate (FR-008, SC-003), and record the results. Read the `main-protection` ruleset and record that it covers every file that decides the gate's result (FR-010)
- [ ] T031 Run the replay of quickstart.md step 5 with the finished gate over the 30 days before the pull request, and put the counts and the command in the pull request (SC-004)
- [ ] T032 Run the cold review, open the pull request, get the Codex review, record the G5 step's time from the pull request's CI run against the plan's target, and hand the pull request to Hari to merge

---

## Dependencies & Execution Order

- T001 and T002 come first. T003 to T005 block every story.
- User Story 1: T006 to T011 before T012 to T016. The tests of T018 before T017, and T017 before T019. T019 before T020.
- User Story 2 and User Story 3 need T012 to T016.
- T026 to T028 can run at the same time. T029 needs T027. T030 and T031 need T003 to T025. The counts of T031 go in the description of the pull request that T032 opens.

## Parallel Example

```text
T026, T027 and T028 edit three different documents and can run together.
Almost all other tasks edit the same two files, so they run in order.
```

## Implementation Strategy

User Story 1 is the smallest useful version. All three stories ship in one pull request, because the gate blocks from its first day and must not hold up ordinary work.

## Phase 7: Convergence

- [X] T033 In `scripts/check-tests.py`, report `shadowed-assert` when a pull request adds a member or local variable named `Assert`, such as `private static Fake Assert => new();`, and add tests for it to `scripts/tests/test_check_tests.py`; or add this gap to both "Not caught" lists, per contracts/check-tests.md "Codes" `shadowed-assert` and FR-011 (partial)
- [X] T034 Make the definition of a checking helper agree between `names_a_helper` in `scripts/check-tests.py`, which does not follow a call on another object such as `checker.Verify(v)`, and data-model.md "Checking helper", which counts any member that calls another checking helper; if the narrower rule stays, take the document amendment to Hari, per FR-002 and T013 (contradicts)
- [X] T035 Make the two "Not caught" lists agree: `docs/agents/factory-merge-autonomy.md` "What G5 does not catch" names six limits that contracts/check-tests.md "Not caught" does not (some removed `await`s, a helper passed by name, a changed object that a helper is called on, a helper reached through another object, a new member that hides an inherited case source, and a class that only inherits its tests), per FR-002 and FR-011 (contradicts)
- [X] T036 In `scripts/check-tests.py`, let a new Python test class with a docstring or a class attribute pass when it is added to an existing test file, and add tests for both to `scripts/tests/test_check_tests.py`, per US2/AC1 and SC-002 (partial)
- [X] T037 In `scripts/check-tests.py`, let an added `global using` that does not hide the assertion library pass, such as `global using System.Text;`, with a test in `scripts/tests/test_check_tests.py`; or state in the gate's rules that every added `global using` goes to Hari, per FR-003 and US2/AC1 (contradicts)
- [X] T038 Justify or remove the lost-`await` rule in `checks` of `scripts/check-tests.py`, which no design document asks for and which also reports `await CheckAsync();` rewritten as `await Task.WhenAll(CheckAsync());`; if it stays, name it in the G5 row and among the harmless edits that go to Hari in `docs/agents/factory-merge-autonomy.md`, per FR-003 and FR-011 (unrequested)

## Phase 8: Convergence

- [ ] T039 Add to both "Not caught" lists (contracts/check-tests.md and "What G5 does not catch" in `docs/agents/factory-merge-autonomy.md`) that G5 passes a task which a test returned and then drops, such as `=> CheckAsync();` changed to `{ _ = CheckAsync(); return Task.CompletedTask; }`, and a removed `.Wait()` or `.GetAwaiter().GetResult()`; or report them as `removed-assertion` in `scripts/check-tests.py` with tests, per FR-002 and FR-011 (partial)
- [ ] T040 Make the approved documents agree on additions that go to Hari: SC-002 and contracts/check-tests.md "Added files and added tests" do not name an added `global using` or a new Python test class that holds more than methods, which FR-003 sends to Hari, and FR-003 does not name a statement added to or changed in the body of an existing Python class, which G5 also reports; then add tests for these three to `scripts/tests/test_check_tests.py`, per SC-002, US2/AC1 and FR-003 (contradicts)
- [ ] T041 Add to both "Not caught" lists the other forms that pass today and are in neither: a removed use of a property, or of a constructor called as `new(...)`, that holds assertions; a changed `SkipUnless` or `SkipWhen` target or condition in an attribute; a removed or changed custom data attribute whose name does not end in `Data`, or changed rows inside any custom data attribute class; an assertion called without `Assert.` through `using static`; a check made by throwing an exception; and a new overload that takes over calls to a checking helper, per FR-011 (partial)
