# Feature Specification: Read the decision records that bear on a change

**Feature Branch**: `claude/1018-spec-kit-trial`

**Created**: 2026-12-25

**Status**: Waits for Hari's approval

**Input**: Issue 1018, "Cold review: read the decision records that bear on a change, and show which ones were read"

A cold review is a review by a fresh agent before a change is pushed. Its instructions tell it to read every architecture decision record for most kinds of change, but most reviews do not, and their reports do not say so. This feature gives one rule for which records a review must read, and makes each report show which ones it read and why.

## Clarifications

### Session 2026-12-25

- Q: How many test changes are reviewed for real under both rules? -> A: Ten: the five known omissions and five more picked by a fixed method before the first review.
- Q: Does the author's own re-read before a push use the same minimum set? -> A: Yes, the same set.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The review reads every record that bears on the change (Priority: P1)

An agent changes the service account in the Kubernetes chart. The reviewer reads the record on workload identity, because the rule names it for that change, and reports a conflict with it.

**Why this priority**: A missed record can let a change break a decision without anyone noticing. An earlier attempt at a shorter list missed exactly this record.

**Independent Test**: Give two readers the same change and the rule. Both name the same minimum set of records, and the set holds the workload identity record.

**Acceptance Scenarios**:

1. **Given** a change and the rule, **When** two readers each work out the records that must be read, **Then** both get the same minimum set.
2. **Given** a change under `charts/`, `scenarios/` or `.github/workflows/`, **When** the minimum set is worked out, **Then** it holds every record that finding 2 of plan check 7455395434 says the earlier attempt left out for that area.
3. **Given** a change that conflicts with one record, **When** it is reviewed under the new rule, **Then** the conflict is reported if a review under the current rule reports it.
4. **Given** it is unclear whether a record applies, **When** the author or the reviewer decides, **Then** they read it.
5. **Given** an author about to push a change, **When** the author works out which records to re-read, **Then** the minimum set is the same as the reviewer's.

---

### User Story 2 - The report shows what was read (Priority: P2)

Hari, or the author, opens a review report and sees which records the reviewer read and why each one applied.

**Why this priority**: Without it nobody can tell a review that read the right records from one that read none.

**Independent Test**: Read one report. It lists each record read with a reason, or says that none applied and why.

**Acceptance Scenarios**:

1. **Given** a finished cold review, **When** its report is read, **Then** it lists each record read and the reason for each.
2. **Given** a change to which no record applies, **When** the report is read, **Then** it says so and gives the reason.
3. **Given** a reviewer read a record beyond the minimum set, **When** the report is read, **Then** that record is listed with its own reason.

---

### User Story 3 - The review does not read records that do not matter (Priority: P3)

A reviewer of a small script change is not told to read long records about message ledgers that have nothing to do with it.

**Why this priority**: It saves reading, but a saving is worth nothing if a conflict is missed.

**Independent Test**: Compare the bytes of record text read for the same changes under the current rule and the new rule.

**Acceptance Scenarios**:

1. **Given** the same test changes, **When** they are reviewed under both rules, **Then** the bytes of record text read by each review are recorded.

### Edge Cases

- A change touches a file that the rule does not cover: the reviewer reads all records, because it is unclear what applies.
- A change touches only files of a kind for which the rule states that no record applies, such as some process documents: nothing has to be read, and the report gives that reason.
- A new record is added and nothing says yet which changes it bears on: every review reads it until something does.
- A change edits a record, or the rule itself: the review uses the version on `main`, so a change cannot shorten its own review.
- A record that is an option not taken up still bears on a change that would take it up.
- A change touches files of several kinds: the minimum set is the union.
- A focused review, which looks only at what changed since the last round: the rule applies to the files in that round's scope.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The review instructions MUST give one answer to the question "which records must this review read?", and the author's rule MUST point to the same answer. No other statement in them may contradict it.
- **FR-002**: The rule MUST give the same minimum set to any two readers of the same change.
- **FR-003**: The minimum set MUST hold every record that bears on the change. The basis for linking a kind of change to a record MUST be written down so that a reader can check it.
- **FR-004**: For changes under `charts/`, `scenarios/` and `.github/workflows/`, the minimum set MUST hold every record that finding 2 of plan check 7455395434 says was left out.
- **FR-005**: When it is unclear whether a record applies, including when the rule does not cover a file, the review or the author MUST read it. The rule MAY state that no record bears on a kind of change; it then gives the reason, and nothing has to be read for that kind.
- **FR-006**: A new or changed record MUST NOT be left out of reviews because nobody updated the rule.
- **FR-007**: A reviewer MUST be free to read records beyond the minimum set.
- **FR-008**: Each cold-review report MUST list the records read and the reason for each, or say that none applied and why.
- **FR-009**: The reviewer MUST take the rule and the records from `main` when the change under review edits them.
- **FR-010**: The rule MUST work the same for a reviewer in Claude Code, Codex and Antigravity.
- **FR-011**: The duty of an author to re-read a change against the records before every push MUST use the same minimum set as the review. The other parts of that duty stay as they are.
- **FR-012**: The feature MUST NOT remove a review, change a review budget, relax a severity rule, or change how plans are written or checked.

### Key Entities

- **Decision record**: one design decision with its context, options and consequences. There are 24, with 218,695 bytes of text, at `c76c1bca`. Two of them hold 97,484 of those bytes.
- **Minimum set**: the records a review of one change must read.
- **Test change**: a prepared change that conflicts with one record, used to compare the two rules.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Two readers who work apart get the same minimum set for every test change.
- **SC-002**: Every conflict in the test changes that reviews under the current rule report is also reported by reviews under the new rule. The set of test changes is fixed before the first review and holds the counter-examples of FR-004. There are ten: the five omissions of FR-004 and five more picked by a fixed method. Each is reviewed once under each rule. Where the new rule misses a conflict that the current rule reports, that pair is repeated before a conclusion is drawn.
- **SC-003**: For every record in use, a check without a review shows that the rule names that record for a sample change that conflicts with it.
- **SC-004**: Every report from those reviews lists the records read and a reason for each.
- **SC-005**: The bytes of record text read per review are recorded for both rules on the same test changes. No saving is claimed without that record.

## Assumptions

- "Cold review" means the reviews under docs/agents/pull-requests.md rule 8. The hosted Codex review of a pull request follows other instructions and is out of scope.
- The rule says what must be read. It does not try to prove that a reviewer understood it.
- Issues 825 and 943 may later drop some cold reviews. This feature does not wait for them.
- The review instructions are protected files, so only Hari merges this change.
