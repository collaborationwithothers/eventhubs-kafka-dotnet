# Feature Specification: Re-judge published results from stored data

**Feature Branch**: `claude/344-grilling-spec-kit-e4f0a6`

**Created**: 2026-12-25

**Status**: Draft, waiting for Hari's approval

**Input**: Issue 344, as confirmed by Hari in [decision 8062986445](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/344#issuecomment-8062986445)

Today a published result can only be rechecked by running the scenario again, which gives a different run. This feature keeps the data a judge needs for as long as a result is published, and lets us run a corrected judge on that data. A re-judge reports what it finds to Hari and never changes a result.

**Words used here**

- **Judge**: the program that reads a run's data and decides what happened.
- **Judge input**: a stored file that a judge reads to reach its decision.
- **Message list**: the verifier's own record of the messages it read from Kafka in one repeat.
- **Old results**: the 11 published results whose run data is in the private archive today: C01, C02, C03, C04, C06, C07, C10, C14, C18, K02 and K03.
- **Repeat**: one of the five runs of a configuration inside a result.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep the judge inputs of published results (Priority: P1)

Hari wants the data behind a public claim to exist for as long as the claim does. The judge inputs of the 11 old results are kept before their automatic deletion, and the same happens for each covered result published later.

**Why this priority**: The data of the oldest result (C03) is due for deletion from 2027-02-17. Without the data, nothing else here can work for it.

**Independent Test**: Keep the inputs of one old result, then show that every kept file has the fingerprint the run's archive manifest recorded, and that no automatic deletion applies to it.

**Acceptance Scenarios**:

1. **Given** an old result whose run data is still archived, **When** its judge inputs are kept, **Then** each kept file matches its recorded SHA-256 fingerprint and has no automatic deletion date.
2. **Given** a judge input that holds a secret, tenant ID or subscription ID, **When** the inputs are kept, **Then** that file is not kept, the rest are, and Hari is told which file failed and why, without the value being shown.
3. **Given** a file whose fingerprint differs from the recorded one, or that is missing, **When** the inputs are kept, **Then** the result is reported as not fully kept, and the file is named.
4. **Given** run data that is not a judge input of a published result, **When** 90 days pass, **Then** it is still deleted automatically as today.

---

### User Story 2 - Re-judge an old result (Priority: P1)

Hari learns that a judge may have been wrong. He wants the corrected judge applied to the original data of an old result, and a report that says plainly what was rechecked and what was not.

**Why this priority**: This is the purpose of issue 344, applied to claims that are already public.

**Independent Test**: Re-judge all 11 old results with an unchanged judge and compare every rechecked value with the published one.

**Acceptance Scenarios**:

1. **Given** the kept inputs of an old result and an unchanged judge, **When** it is re-judged, **Then** each check that can be redone gives the published outcome, or the difference is listed for Hari.
2. **Given** an old result, whose message list was never archived, **When** it is re-judged, **Then** message counts are recounted from the producer's own list and labelled "rebuilt from the producer's list".
3. **Given** a check that cannot be redone from any kept input, **When** the result is re-judged, **Then** the report shows the original outcome labelled "carried over, not rechecked".
4. **Given** a corrected judge that gives a different value, **When** the result is re-judged, **Then** the report shows both values, both judge versions and the input fingerprints, and no result file changes.
5. **Given** C04, whose archive is marked incomplete, **When** it is re-judged, **Then** the report says so and names the recorded gaps.

---

### User Story 3 - Fully re-judge a future result (Priority: P2)

A future run of a covered kind stores everything its judge reads, so that every check can be redone later.

**Why this priority**: It closes the gap for good, but it gives no value until the next run.

**Independent Test**: Judge the stored inputs of one new run, with no Kafka connection, and compare the outcome with the judgement made during the run.

**Acceptance Scenarios**:

1. **Given** a new consumer run, **When** it ends, **Then** its archive holds the message list of every repeat, and a missing or partial list is recorded as an archive gap.
2. **Given** the stored inputs of a new covered run, **When** they are re-judged with the same judge version, **Then** every check is redone and the outcome equals the original.
3. **Given** a new K03 producer run (K03-producer), **When** it is re-judged, **Then** the K03 producer judge is used and the same rules hold.

---

### User Story 4 - Start a re-judge and trust its report (Priority: P2)

A re-judge is started by hand and leaves a public record of the code and data it used, without exposing the data.

**Why this priority**: A recheck of a public claim must itself be checkable.

**Independent Test**: Start one re-judge and confirm from its public record alone which judge version, scenario definition and input fingerprints were used.

**Acceptance Scenarios**:

1. **Given** an approved request, **When** someone starts the re-judge by hand from the main branch, **Then** it runs without a new scenario run and publishes a report.
2. **Given** a folder of judge inputs on a machine without Azure access, **When** the same judging command runs there, **Then** it gives the same outcome.
3. **Given** a result of a kind that is not covered, **When** a re-judge is requested, **Then** it is refused with a message that names the kind and the covered kinds.

### Edge Cases

- An input was changed or is missing: the re-judge stops for that result and names the file. It never judges data whose fingerprint does not match.
- The scenario's definition changed after the run: the re-judge uses the definition the run used, and the report names that version.
- C14 counts messages taken by a zombie member apart from messages nobody processed. The producer's list has no message positions, so a count that needs positions is "carried over, not rechecked" unless another kept input gives the position.
- The original verifier reported a lost, duplicate or unexpected message in a repeat: the producer's list then does not equal the message list, so that repeat is not recounted from it. No repeat of the 11 old results is in this state.
- A result is withdrawn: its kept inputs stay until Hari decides to delete them.
- The keeping work is not done by 2027-02-17: results whose data has gone are named to Hari as no longer re-judgeable.

## Requirements *(mandatory)*

### Functional Requirements

**Keeping the data**

- **FR-001**: The judge inputs of each old result MUST be kept, with the archive manifests that record their fingerprints, before the automatic deletion of that result's run data.
- **FR-002**: The judge inputs of each later published result of a covered kind MUST be kept in the same way, before the automatic deletion of its run data.
- **FR-003**: Kept inputs MUST have no automatic deletion. Only Hari decides to delete them.
- **FR-004**: All other run data MUST still be deleted automatically after 90 days.
- **FR-005**: Each kept file MUST be checked against its recorded fingerprint, and a mismatch or a missing file MUST be reported.
- **FR-006**: Each file MUST be checked for secrets, tenant IDs and subscription IDs before it is kept. A file that fails MUST NOT be kept, and the report MUST name the file and the kind of problem but never the value.
- **FR-007**: Kept inputs MUST stay private.

**Archiving future runs**

- **FR-008**: Future consumer runs MUST archive the message list of every repeat. A missing or partial list MUST count as an archive gap.
- **FR-009**: Every value the covered judges read during a future run, including values read live from Kafka, MUST be available from stored files afterwards.

**Judging again**

- **FR-010**: One repository command MUST judge a folder of kept inputs, with no connection to Azure or Kafka.
- **FR-011**: The command MUST cover the consumer judge and the K03 producer judge, and MUST refuse any other kind with a message that names it.
- **FR-012**: The command MUST use the same judging rules as a live run, not a copy of them.
- **FR-013**: The command MUST refuse inputs whose fingerprints do not match.
- **FR-014**: A re-judge MUST use the scenario definition that the original run used.
- **FR-015**: For old results, message counts MAY be recounted from the producer's own list, and every such value MUST be labelled "rebuilt from the producer's list".
- **FR-016**: A check that lacks its input MUST show the original outcome, labelled "carried over, not rechecked". It MUST never be shown as passed again.

**Reporting**

- **FR-017**: Each report MUST show, for every check and count, the published value, the new value and whether it was rechecked, rebuilt or carried over.
- **FR-018**: Each report MUST name the judge version, the scenario definition version, the run and the input fingerprints, and any gap recorded in the run's archive.
- **FR-019**: A report MUST hold only counts, check outcomes, versions, file names and fingerprints. It MUST NOT hold raw input data.
- **FR-020**: A re-judge MUST NOT change anything under `results/`, any expected outcome or any verdict. A difference goes to Hari.

**Running it**

- **FR-021**: A re-judge MUST be started by hand, only from the main branch, under the approval rules that already apply to runs with Azure access.
- **FR-022**: Before the re-judge is relied on, all 11 old results MUST be re-judged with an unchanged judge. Every rechecked or rebuilt value MUST equal the published one, or the difference MUST be explained to Hari.

### Key Entities

- **Kept input set**: the judge inputs of one published result, with the archive manifests that give their fingerprints.
- **Message list**: what the verifier read from Kafka in one repeat. Stored for future consumer runs. Missing for the old results.
- **Producer's list**: the producer's record of each send, its unique ID and whether Kafka confirmed it. It has no message positions.
- **Re-judge report**: the public record of one re-judge.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The judge inputs of all 11 old results are kept before 2027-02-17, or each missing one is named to Hari.
- **SC-002**: All 11 old results are re-judged with an unchanged judge, and 100% of rechecked and rebuilt values equal the published ones or have an explanation Hari has seen.
- **SC-003**: For the first covered run after this change, 100% of its judge's checks are redone from stored files and give the original outcome.
- **SC-004**: A reader can tell from the report alone which values were rechecked, rebuilt or carried over, with no value left unlabelled.
- **SC-005**: A re-judge needs no new scenario run and no Kafka connection.
- **SC-006**: No file under `results/` changes because of a re-judge.

## Assumptions

- "Published" means the result is on the main branch under `results/`.
- An "unchanged judge" for the old results is the judge on the main branch when the tool is first used. The judge has changed since the older runs, so some differences may need explaining.
- Recounting from the producer's list relies on the original verifier's finding that no message was lost, duplicated or unexpected. All 110 repeats of the 11 old results were published with those counts at zero. That finding itself cannot be rechecked.
- Hari applies any change to the permanent Azure resources himself, and approves each run that uses Azure access.
- The judge inputs of the 11 old results are about 360 MB in total, computed from the archive manifests on 2026-12-25.

## Out of Scope

- Publishing the raw data.
- Correcting any published result.
- Results whose runs came before the archive. Their data is gone.
- Other kinds of judge, until a new run of that kind is planned.
