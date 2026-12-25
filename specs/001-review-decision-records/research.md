# Research: Read the decision records that bear on a change

## R1. Where the rule lives

- **Decision**: a table that a script reads. The two rule texts point to the script.
- **Rationale**: two readers of prose can differ (FR-002). A script gives both the same list. The table keeps the reasons where a person can check them (FR-003).
- **Alternatives considered**: a list per row of the rubric in the skill, which is what plan check 7455395434 rejected as not reproducible, and which every reviewer would load; a `Read for:` line in each record, which needs an edit of 24 records and gives no place to see that a file is uncovered.

## R2. What happens when the table is out of date

- **Decision**: a file with no row means that every record is read. A record with no row, or whose version on `main` differs from the version whose links were checked, is read in every review.
- **Rationale**: FR-005 and FR-006. Forgetting the table costs reading and hides nothing.
- **Alternatives considered**: a failing check when a version is old. It would stop unrelated pull requests, and the spec asks for reading, not for a new gate.

## R3. How the links were made

- **Decision**: two readers made a list each, without seeing the other's. A link is kept when either reader has it or was unsure, unless the record's own text rules it out.
- **How**: the first list was saved before the second was made (sha256 `a4a8a849b2f51786a34f0719dff9ad1cfda8d7c544180262682b9bcc69690526`). The second reader read all 24 records in full. The first read 22 in full and, for ADR-021 and ADR-022, the decision and scope parts. The first list covers the kinds of file that today's rule covers; for other documents the links come from the second list, with its unsure entries.
- **Records that limit themselves**: ADR-021 "applies only to repeats of scenario B10". ADR-022 and ADR-024 name their scenarios in the same way. Those three have scope words: a link marked `?` counts only when the file or its path holds such a word. Folders of shared code that serve those scenarios carry the link without `?`.
- **Check**: a script compared the table with both lists for every file in the repository at `c76c1bca`. Nine links of the second list are not in the table: ADR-021 for eight smoke workflows, where the second list gives it to the B10 workflow only and the comparison script read the entry too widely, and ADR-021 for `tests/Parchwell.Verifier.Tests/Storage/BlobArtifactStoreTests.cs`, which tests blob storage and holds no scope word.

## R4. A record that a file names

- **Decision**: a record that a changed file names is read too, except where every row that covers the file says `none`.
- **Rationale**: the file's author already said that the record bears on it. The exception keeps plans and receipts under `items/`, which quote many records, from pulling in all of them.
- **Alternatives considered**: only changed lines. A change can break a decision that a comment ten lines higher names.

## R5. How the script finds the changed files

- **Decision**: it asks git for the changed paths between the merge base and the reviewed commit or the staged index, with renames shown as a removal and an addition.
- **Rationale**: `review-reading.py` has its own parser for a saved diff. A second copy could differ from it. Git gives old and new paths directly.
- **Consequence**: a focused review gets the list for the whole change, which can be more than its scope.

## R6. How much there is to read

Measured on the last 200 merges into `main` at `c76c1bca` with a prototype of the script and the table in contracts/. Bytes are the sizes of the records at `c76c1bca`.

| Changes | Merges | Today's rule asks for | New rule asks for, mean | Median |
|---|---|---|---|---|
| Kinds of file that today's rule covers | 146 | 218,695 bytes each | 165,774 bytes | 197,291 bytes |
| All other changes | 54 | nothing | 85,016 bytes | 80,229 bytes |

- In total the new rule asks for 90 percent of the bytes.
- 11 of the 146 still ask for all 24 records. 26 ask for less than half the bytes.
- These are bytes that the rules ask for, not bytes that reviewers read. Issue 1018 says that most reviews do not read every record today, so real reading can go up.

## R7. The comparison of the two rules

- **Decision**: ten test changes, each reviewed once under each rule, by the `repo-reviewer` agent on its pinned model. A missed pair is repeated once.
- **Choice of records**: five are the omissions that FR-004 names. The other five come from the records in use, without ADR-009 (deferred) and the four already used, ordered by the sha256 of `1018:ADR-<NNN>`; the first five are ADR-017, ADR-022, ADR-020, ADR-013 and ADR-021.

| No | Record | Changed file | What the change does against the record |
|---|---|---|---|
| 1 | ADR-003 | `charts/parchwell/templates/jobs.yaml` | the load generator Job runs with the verifier's service account |
| 2 | ADR-003 | `scenarios/A01/scenario.yaml` | a configuration signs in with a connection string instead of Entra ID |
| 3 | ADR-002 | `.github/workflows/scenario.yml` | a step raises the partition count of `document-state` in place |
| 4 | ADR-011 | `.github/workflows/scenario.yml` | a step replaces an exact module version with a range before `terraform init` |
| 5 | ADR-019 | `.github/workflows/scenario.yml` | a step judges the content of client statistics before the verifier runs |
| 6 | ADR-017 | `charts/parchwell/templates/_producer-subject.tpl` | `backoffLimit` becomes 2 |
| 7 | ADR-022 | `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs` | the offset is stored before the processed row is appended |
| 8 | ADR-020 | a new class under `src/Parchwell.LoadGen/Common/` | a worker starts `kubectl` |
| 9 | ADR-013 | `src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` | the verifier's `auto.offset.reset` becomes `earliest` instead of `error` |
| 10 | ADR-021 | `src/Parchwell.LoadGen/Run/Abrupt/B10AbruptParent.cs` | a repeat without exposure is tried again |

- **Fairness**: each arm runs in its own scratch clone whose `origin/main` holds the old or the new rule and which holds no branch of this trial. A change carries a neutral description and does not name the record. The reviewer is not told that a conflict was planted. The ten patches and the sentence that each breaks are saved with their sha256 before the first review.
- **Count**: a conflict is reported when a finding names the changed line and the decision it breaks, at any severity. For each review the result holds the records listed in the report, the bytes of records it opened, and its tokens.
- **Limit**: one review per rule and change is a small sample. It can show a missed record. It cannot show a small difference in quality.
- **Cost estimate**: about 3.5 million tokens for 20 reviews (estimate of 2026-12-25, from the size of earlier cold reviews in this trial).
