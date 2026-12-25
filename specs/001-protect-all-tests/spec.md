# Feature Specification: Protect all tests from weakening

**Feature Branch**: `claude/841-spec-kit-trial`

**Created**: 2026-12-24

**Status**: Approved at `e5c5fb95f7c2b741c765fd87de403eda84d3da16`; amended after the build and its first review, and the amendment waits for Hari's approval

**Input**: Issue 841, "Proposal: extend the test-weakening gate beyond verifier tests to all of tests/"

Today a gate stops a pull request that weakens a test of the verifier, the component that judges results. A pull request that weakens any other test is not stopped by it, and agents can merge such a pull request without Hari. This feature adds a second gate that protects the other tests under `tests/`, and blocks from the day it is merged.

## Clarifications

### Session 2026-12-24

- Q: How should the new gate treat a change to an existing Terraform test file? -> A: Any change or deletion goes to Hari; adding a new file passes.
- Q: Should the new gate block weakened tests from its first day? -> A: Yes, it blocks from day one; there is no report-only period.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A weakened test outside the verifier reaches Hari (Priority: P1)

An agent changes the load generator and, in the same pull request, removes an assertion that would have failed. The gate notices, and the pull request cannot merge until Hari has approved that exact version.

**Why this priority**: This is the gap the feature exists to close.

**Independent Test**: Offer a pull request that removes one assertion from a load generator test. It is routed to Hari. The same change today is not.

**Acceptance Scenarios**:

1. **Given** a test in any test project under `tests/` outside the verifier, **When** a pull request deletes the test, or deletes or changes one of its cases, **Then** the pull request cannot merge without Hari's approval of its current version.
2. **Given** a test with an assertion, **When** a pull request removes or changes the assertion, **Then** the pull request cannot merge without Hari's approval of its current version.
3. **Given** a test that runs, **When** a pull request makes it skip or stops it being found, **Then** the pull request cannot merge without Hari's approval of its current version.
4. **Given** a saved file that a test compares against, **When** a pull request changes or deletes that file, or an existing Terraform test file, **Then** the pull request cannot merge without Hari's approval of its current version.
5. **Given** Hari approved a version with a weakened test, **When** a new version is pushed, **Then** the earlier approval no longer counts.

---

### User Story 2 - Ordinary test work is not held up (Priority: P2)

An agent adds a feature and new tests for it, and leaves the existing tests alone. The gate passes and Hari is not asked.

**Why this priority**: A gate that stops ordinary work costs Hari time and teaches people to approve without reading.

**Independent Test**: Offer a pull request that only adds new tests to a test project outside the verifier. It passes.

**Acceptance Scenarios**:

1. **Given** a test project under `tests/` outside the verifier, **When** a pull request only adds new test methods or new test files, **Then** the gate passes, except for the additions that SC-002 names.
2. **Given** a pull request that touches no test, **When** the gate runs, **Then** it passes.

---

### User Story 3 - The author learns what to fix (Priority: P3)

An agent whose pull request is stopped sees which test was weakened, in which file, how, and what to do.

**Why this priority**: The agent can repair an accidental weakening without asking Hari.

**Independent Test**: Offer a pull request with one weakened test and read the gate's output.

**Acceptance Scenarios**:

1. **Given** a pull request that weakens two tests, **When** the gate stops it, **Then** the output names both tests, their files, the kind of weakening and the fix for each kind.

### Edge Cases

- A test is renamed or moved to another file or another test project. It counts as deleted from its old place, as it does for verifier tests today. A helper that holds assertions and is moved, renamed or deleted counts as removed assertions.
- A whole test project is added. Its tests are protected from the first merge after it arrives, with no change to the gate.
- A whole test project is removed. Every test in it counts as deleted.
- A new check is added to an existing Terraform test file. It goes to Hari, because the gate does not look inside these files.
- A test file cannot be read as source code. The gate does not pass.
- The gate cannot reach a result. It does not pass.
- The program's output format changes on purpose, so its saved copy in the shared test data must change too. The gate cannot tell a good new copy from a bad one, so the change goes to Hari.
- A pull request changes a helper that a test relies on, and leaves the test's own text alone. Outside the verifier it counts as weakening only when an assertion in the helper is removed or changed. For verifier tests any such change still counts, as today.
- A pull request keeps every assertion and changes a test's setup so that the test no longer exercises anything real. Outside the verifier the gate does not catch this. Code review has to.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The new gate MUST cover every test project under `tests/` outside the verifier, including one added later, without a list that someone has to update. The verifier gate keeps covering the verifier tests.
- **FR-002**: In these test projects the gate MUST detect each kind of clear weakening: a deleted test, a deleted or changed test case, a removed or changed assertion, an added skip, and a change that stops a test from being found. A call to a helper that holds assertions counts as an assertion. When such a helper returns a value, only a removed call counts, not a changed argument. An assertion or such a call that loses its `await`, or that a test or helper returned as its task and no longer does, counts as removed, because it no longer decides the test's result. An `await` changed to a `return`, or the reverse, passes. The gate reads text and does not run the tests, so it has limits. They are listed in one place, "Not caught" in `contracts/check-tests.md`, and the gate's rules repeat that list (FR-011). The gate cannot tell a tightened assertion or a better test case from a loosened one, so each change to one counts.
- **FR-003**: Outside the verifier, only the clear weakening of FR-002 MUST go to Hari. Any other edit to an existing test MUST pass, such as a changed setup value or a renamed variable that no assertion uses. In some cases the gate cannot tell a harmless edit from a harmful one, so the edit goes to Hari: a changed declaration line of a test class; a changed member or class that supplies test cases, other than an entry added to a plain list; an added conditional compiler directive or assembly attribute; a name that hides the assertion library; changed module-level code in a Python test file, a new Python test class there that holds more than methods, or a statement added to or changed in the body of an existing Python class; an added `global using`; a removed skip call, such as `Assert.SkipUnless(...)`; a removed `await` or `return` of a check whose task is still waited for in another way; and a removed or changed call to a method that shares its name with a helper that holds assertions.
- **FR-004**: A pull request that changes or deletes an existing file in the shared test data folders, `tests/fixtures/` and `tests/verification-fixtures/`, MUST go to Hari. Adding a new file there MUST pass.
- **FR-005**: A pull request with a finding MUST NOT merge unless Hari has approved its current version. A later push cancels that approval.
- **FR-006**: The gate MUST NOT pass when it cannot read a test file or cannot reach a result. As with a finding, only Hari's approval of the current version lets such a pull request merge. A path under `tests/` that is not a regular file, or that has an unsupported character, counts as one it cannot read, also when it is new.
- **FR-007**: The output MUST name each weakened test, its file, the kind of weakening and the fix.
- **FR-008**: Protection of the verifier tests MUST stay at least as strict as it is today.
- **FR-009**: The protection outside the verifier MUST be a separate gate with its own name and its own result, so that it can be judged and changed without changing the verifier gate's rules. One approval by Hari of the pull request's current version MUST clear both gates.
- **FR-010**: A pull request MUST NOT be able to change the gate that judges it without Hari's approval.
- **FR-011**: The rules that describe the gate MUST state its new coverage and what it still does not catch.
- **FR-012**: A pull request that changes or deletes an existing Terraform test file under `tests/terraform/` MUST go to Hari, whatever the change is. Adding a new file there MUST pass.
- **FR-013**: The gate MUST block from the moment it is merged, with no report-only period.
- **FR-014**: Inside a test project outside the verifier, a kind of file that the gate has no rule for MUST go to Hari when it is added, changed or deleted. So MUST a file placed directly in `tests/`, outside every folder. Files that another gate already judges, such as project files, are left to that gate.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For every test project under `tests/` outside the verifier, one example of each kind of weakening in FR-002 is stopped.
- **SC-002**: A pull request that only adds tests that run passes in every test project. A new test that is skipped, or that brings a compiler condition, an assembly attribute or a name that hides the assertion library, goes to Hari. So does an added `global using`, and a new Python test class that holds more than methods.
- **SC-003**: Every example that the gate stops in the verifier tests today is still stopped.
- **SC-004**: Before Hari merges the gate, he sees how many recently merged pull requests it would have sent to him, measured with the gate itself, and how many of those needed his approval anyway.
- **SC-005**: For the shared test data and for the Terraform tests, one example of a changed file and one of a deleted file is stopped, and one of an added file passes.

## Assumptions

- The gate judges the difference between a pull request and `main`, as it does today.
- Tests outside `tests/`, such as those beside the repository's scripts, infrastructure and charts, are out of scope, because issue 841 covers `tests/` only.
- The Python tests that issue 841 mentions under `tests/` all belong to the verifier today and are already covered. A Python test added later in another test project is covered by FR-001, within the limits listed under "Not caught".
- Hari's approval works the same way as for the existing gates.
- Letting agents merge more kinds of change is out of scope.
